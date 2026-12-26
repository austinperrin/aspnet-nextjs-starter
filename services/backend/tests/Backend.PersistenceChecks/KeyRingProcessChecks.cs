using System.Diagnostics;
using System.Reflection;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;
using Backend.Api.Configuration;
using Backend.Api.Identity;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.DataProtection.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Npgsql;

internal static class KeyRingProcessChecks
{
  private const string DirectoryVariable = "BACKEND_TEST_KEYRING_DIRECTORY";
  private const string GuardVariable = "BACKEND_TEST_KEYRING_GUARD";

  public static async Task VerifyAsync(DbContextOptions<IdentityContext> options, string connection,
    X509Certificate2 original, X509Certificate2 replacement, string oldPayload)
  {
    var tempRoot = OperatingSystem.IsMacOS() ? "/private/tmp" : Path.GetTempPath();
    var directory = Path.Combine(tempRoot, "backend-keyring-" + Guid.NewGuid().ToString("N"));
    Directory.CreateDirectory(directory);
    if (!OperatingSystem.IsWindows()) File.SetUnixFileMode(directory, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
    var guardValue = RandomNumberGenerator.GetInt32(1, int.MaxValue);
    try
    {
      // A live parent holds this database-scoped guard while child checks run.
      await using var guard = new NpgsqlConnection(connection);
      await guard.OpenAsync();
      await using var guardTransaction = await guard.BeginTransactionAsync();
      await using (var command = new NpgsqlCommand("SELECT pg_advisory_xact_lock(1420070484, @guard)", guard, guardTransaction))
      {
        command.Parameters.AddWithValue("guard", guardValue);
        await command.ExecuteNonQueryAsync();
      }
      var originalPfx = Convert.ToBase64String(original.Export(X509ContentType.Pkcs12));
      var replacementPfx = Convert.ToBase64String(replacement.Export(X509ContentType.Pkcs12));
      WritePrivate(Path.Combine(directory, "shared.json"), Configuration(connection, "test-project", replacementPfx, originalPfx));
      WritePrivate(Path.Combine(directory, "replacement.json"), Configuration(connection, "test-project", replacementPfx, null));
      WritePrivate(Path.Combine(directory, "original.json"), Configuration(connection, "test-project", originalPfx, null));
      WritePrivate(Path.Combine(directory, "different.json"), Configuration(connection, "other-project", replacementPfx, originalPfx));
      WritePrivate(Path.Combine(directory, "old.payload"), oldPayload);

      await RunProcessAsync(directory, guardValue, "write-new");
      await RunProcessAsync(directory, guardValue == 1 ? 2 : 1, "read-old", expectSuccess: false);
      await Task.WhenAll(RunProcessAsync(directory, guardValue, "read-old"), RunProcessAsync(directory, guardValue, "read-new"),
        RunProcessAsync(directory, guardValue, "deny-old"), RunProcessAsync(directory, guardValue, "deny-new"), RunProcessAsync(directory, guardValue, "deny-other"));

      // Restore the encrypted rows only in the already-guarded disposable test database.
      await using (var db = new IdentityContext(options))
      {
        var backup = await db.DataProtectionKeys.AsNoTracking()
          .Select(key => new DataProtectionKey { FriendlyName = key.FriendlyName, Xml = key.Xml }).ToListAsync();
        if (backup.Count < 2) throw new InvalidOperationException("The test key ring was not populated.");
        await db.DataProtectionKeys.ExecuteDeleteAsync();
        await db.DataProtectionKeys.AddRangeAsync(backup);
        await db.SaveChangesAsync();
      }
      await Task.WhenAll(RunProcessAsync(directory, guardValue, "read-old"), RunProcessAsync(directory, guardValue, "read-new"));
    }
    finally
    {
      Directory.Delete(directory, recursive: true);
    }
  }

  public static int RunChild(string operation, string guardedConnection)
  {
    var directory = Environment.GetEnvironmentVariable(DirectoryVariable);
    if (string.IsNullOrWhiteSpace(directory) ||
        !int.TryParse(Environment.GetEnvironmentVariable(GuardVariable), out var guardValue) || guardValue <= 0) return 1;
    var configuration = operation switch
    {
      "write-new" or "read-old" => "shared.json",
      "read-new" or "deny-old" => "replacement.json",
      "deny-new" => "original.json",
      "deny-other" => "different.json",
      _ => null,
    };
    if (configuration is null) return 1;
    try
    {
      using var runtime = RuntimeConfiguration.Load(Path.Combine(directory, configuration));
      if (!string.Equals(runtime.DatabaseConnection, guardedConnection, StringComparison.Ordinal)) return 1;
      using (var guard = new NpgsqlConnection(guardedConnection))
      {
        guard.Open();
        using var command = new NpgsqlCommand("SELECT pg_try_advisory_xact_lock(1420070484, @guard)", guard);
        command.Parameters.AddWithValue("guard", guardValue);
        if (command.ExecuteScalar() is not false) return 1;
      }
      var services = new ServiceCollection();
      services.AddLogging();
      services.AddDbContext<IdentityContext>(builder => builder.UseNpgsql(runtime.DatabaseConnection));
      services.AddBackendDataProtection(runtime.ApplicationName, runtime.CurrentCertificate, runtime.PreviousCertificates);
      using var provider = services.BuildServiceProvider();
      var protector = provider.GetRequiredService<IDataProtectionProvider>().CreateProtector("test-purpose");
      var filename = operation is "read-new" or "deny-new" ? "new.payload" : "old.payload";
      var payload = File.ReadAllText(Path.Combine(directory, filename));
      if (operation.StartsWith("deny-", StringComparison.Ordinal))
      {
        try { protector.Unprotect(payload); return 1; }
        catch (CryptographicException) { return 0; }
      }
      var expected = operation == "read-new" ? "synthetic-rotation" : "synthetic-data";
      if (protector.Unprotect(payload) != expected) return 1;
      if (operation == "write-new")
        WritePrivate(Path.Combine(directory, "new.payload"), protector.Protect("synthetic-rotation"));
      return 0;
    }
    catch (Exception)
    {
      return 1;
    }
  }

  private static string Configuration(string connection, string application, string current, string? previous) =>
    JsonSerializer.Serialize(new
    {
      databaseConnection = connection,
      protectionApplication = application,
      protectionCertificatePfx = current,
      protectionCertificatePassword = "",
      previousCertificates = previous is null ? Array.Empty<object>() :
        new object[] { new { protectionCertificatePfx = previous, protectionCertificatePassword = "" } },
    });

  private static void WritePrivate(string path, string value)
  {
    File.WriteAllText(path, value);
    if (!OperatingSystem.IsWindows()) File.SetUnixFileMode(path, UnixFileMode.UserRead | UnixFileMode.UserWrite);
  }

  private static async Task RunProcessAsync(string directory, int guardValue, string operation, bool expectSuccess = true)
  {
    var executable = Environment.ProcessPath ?? throw new InvalidOperationException("Test process path is unavailable.");
    var start = new ProcessStartInfo(executable)
    {
      UseShellExecute = false,
      RedirectStandardOutput = true,
      RedirectStandardError = true,
    };
    if (Path.GetFileNameWithoutExtension(executable).Equals("dotnet", StringComparison.OrdinalIgnoreCase))
      start.ArgumentList.Add(Assembly.GetExecutingAssembly().Location);
    start.ArgumentList.Add("--key-ring-child");
    start.ArgumentList.Add(operation);
    start.Environment[DirectoryVariable] = directory;
    start.Environment[GuardVariable] = guardValue.ToString(System.Globalization.CultureInfo.InvariantCulture);
    using var process = Process.Start(start) ?? throw new InvalidOperationException("Could not start the key-ring check.");
    var stdout = process.StandardOutput.ReadToEndAsync();
    var stderr = process.StandardError.ReadToEndAsync();
    using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(30));
    try
    {
      await process.WaitForExitAsync(timeout.Token);
    }
    catch (OperationCanceledException)
    {
      process.Kill(entireProcessTree: true);
      await process.WaitForExitAsync();
      throw new InvalidOperationException("A key-ring check timed out.");
    }
    await Task.WhenAll(stdout, stderr);
    if ((process.ExitCode == 0) != expectSuccess)
      throw new InvalidOperationException($"Key-ring process check failed: {operation}.");
  }
}
