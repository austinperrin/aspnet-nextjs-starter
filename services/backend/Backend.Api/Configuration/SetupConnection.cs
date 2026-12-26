using System.Text.Json;
using Npgsql;

namespace Backend.Api.Configuration;

/// <summary>Loads the database connection delivered to setup in a private runtime file.</summary>
public static class SetupConnection
{
  public static string Load(string? path)
  {
    using var document = Read(path);
    return GetConnection(document.RootElement);
  }

  internal static JsonDocument Read(string? path)
  {
    if (OperatingSystem.IsWindows() || string.IsNullOrWhiteSpace(path) || !Path.IsPathFullyQualified(path))
      throw new InvalidOperationException("An absolute private runtime file is required on a supported Unix host.");

    var fullPath = Path.GetFullPath(path);
    var current = Path.GetPathRoot(fullPath)!;
    foreach (var component in fullPath[current.Length..].Split(Path.DirectorySeparatorChar))
    {
      current = Path.Combine(current, component);
      var info = Directory.Exists(current) ? (FileSystemInfo)new DirectoryInfo(current) : new FileInfo(current);
      if (info.LinkTarget is not null)
        throw new InvalidOperationException("The runtime file path must not contain symbolic links.");
    }

    foreach (var start in new[] { Environment.CurrentDirectory, AppContext.BaseDirectory })
    {
      for (var directory = new DirectoryInfo(start); directory is not null; directory = directory.Parent)
      {
        if ((Directory.Exists(Path.Combine(directory.FullName, ".git")) ||
             File.Exists(Path.Combine(directory.FullName, ".git"))) &&
            Path.GetRelativePath(directory.FullName, fullPath) is var relative &&
            relative != ".." && !relative.StartsWith(".." + Path.DirectorySeparatorChar, StringComparison.Ordinal) &&
            !Path.IsPathFullyQualified(relative))
          throw new InvalidOperationException("The runtime file must be outside the repository.");
      }
    }

    using var stream = File.OpenRead(fullPath);
    var mode = File.GetUnixFileMode(stream.SafeFileHandle);
    const UnixFileMode forbidden = UnixFileMode.GroupRead | UnixFileMode.GroupWrite | UnixFileMode.GroupExecute |
      UnixFileMode.OtherRead | UnixFileMode.OtherWrite | UnixFileMode.OtherExecute;
    if ((mode & forbidden) != 0 || stream.Length > 32768 || stream.Length == 0)
      throw new InvalidOperationException("The runtime file must be private and contain valid configuration.");

    var bytes = new byte[32769];
    var length = 0;
    int read;
    while (length < bytes.Length && (read = stream.Read(bytes, length, bytes.Length - length)) != 0)
      length += read;
    if (length > 32768) throw new InvalidOperationException("The runtime file is too large.");
    var document = JsonDocument.Parse(bytes.AsMemory(0, length));
    if (document.RootElement.ValueKind != JsonValueKind.Object)
    {
      document.Dispose();
      throw new InvalidOperationException("The runtime file must contain valid configuration.");
    }
    return document;
  }

  internal static string GetConnection(JsonElement root)
  {
    var connections = root.EnumerateObject().Where(item => item.NameEquals("databaseConnection")).ToArray();
    if (connections.Length != 1 || connections[0].Value.ValueKind != JsonValueKind.String ||
        string.IsNullOrWhiteSpace(connections[0].Value.GetString()))
      throw new InvalidOperationException("The runtime file must contain one database connection.");
    var connection = connections[0].Value.GetString()!;
    var parsed = new NpgsqlConnectionStringBuilder(connection);
    if (string.IsNullOrWhiteSpace(parsed.Host) || string.IsNullOrWhiteSpace(parsed.Database) ||
        string.IsNullOrWhiteSpace(parsed.Username))
      throw new InvalidOperationException("The database connection is incomplete.");
    return connection;
  }
}
