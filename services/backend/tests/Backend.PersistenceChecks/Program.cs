using Backend.Api.Configuration;
using Backend.Api.Identity;
using Backend.Api.Operations;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.DataProtection.KeyManagement;
using Microsoft.AspNetCore.Identity;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Npgsql;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Net;

var connectionString = Environment.GetEnvironmentVariable("BACKEND_TEST_CONNECTION");
if (string.IsNullOrWhiteSpace(connectionString))
{
  throw new InvalidOperationException("Set BACKEND_TEST_CONNECTION for a disposable test database.");
}

var connection = new NpgsqlConnectionStringBuilder(connectionString);
const string databasePrefix = "backend_test_";
if (connection.Database is null || !connection.Database.StartsWith(databasePrefix, StringComparison.Ordinal) ||
    connection.Database.Length == databasePrefix.Length)
{
  throw new InvalidOperationException("The disposable database name must start with backend_test_ and have a suffix.");
}

if (args.Length == 2 && args[0] == "--key-ring-child")
{
  Environment.ExitCode = KeyRingProcessChecks.RunChild(args[1], connectionString);
  return;
}
if (args.Length != 0) throw new InvalidOperationException("Unexpected persistence-check arguments.");

await using (var probe = new NpgsqlConnection(connectionString))
{
  await probe.OpenAsync();
  await using var query = new NpgsqlCommand(
    "SELECT COUNT(*) FROM pg_catalog.pg_tables WHERE schemaname = 'public'", probe);
  if ((long)(await query.ExecuteScalarAsync())! != 0)
  {
    throw new InvalidOperationException("The disposable test database must not contain public tables.");
  }
}

var options = new DbContextOptionsBuilder<IdentityContext>().UseNpgsql(connectionString).Options;
using (var client = new HttpClient(new SyntheticScreeningHandler(HttpStatusCode.OK)))
await using (var db = new IdentityContext(options))
{
  if (await SetupCommands.RunAsync("migrate", db, TextWriter.Null,
      () => Task.FromResult<(string, string)?>(null), new PasswordScreening(client)) != 0)
    throw new InvalidOperationException("The setup migration failed.");
}

using var originalCertificate = CreateTestCertificate("original");
using var replacementCertificate = CreateTestCertificate("replacement");
using var publicOnlyCertificate = X509CertificateLoader.LoadCertificate(
  originalCertificate.Export(X509ContentType.Cert));
try
{
  new ServiceCollection().AddBackendDataProtection("test-project", publicOnlyCertificate);
  throw new InvalidOperationException("A certificate without a private key was accepted.");
}
catch (ArgumentException)
{
  // Key-ring protection requires a usable private key.
}

string protectedValue;
using (var provider = BuildProtectionProvider("test-project", originalCertificate))
{
  protectedValue = provider.GetRequiredService<IDataProtectionProvider>()
    .CreateProtector("test-purpose").Protect("synthetic-data");
}

using (var provider = BuildProtectionProvider("test-project", replacementCertificate, originalCertificate))
{
  var protector = provider.GetRequiredService<IDataProtectionProvider>().CreateProtector("test-purpose");
  if (protector.Unprotect(protectedValue) != "synthetic-data")
  {
    throw new InvalidOperationException("The replacement certificate could not use an earlier key.");
  }
  provider.GetRequiredService<IKeyManager>().CreateNewKey(
    DateTimeOffset.UtcNow.AddSeconds(1), DateTimeOffset.UtcNow.AddDays(30));
}
await Task.Delay(TimeSpan.FromSeconds(2));

using (var provider = BuildProtectionProvider("different-project", replacementCertificate, originalCertificate))
{
  try
  {
    provider.GetRequiredService<IDataProtectionProvider>()
      .CreateProtector("test-purpose").Unprotect(protectedValue);
    throw new InvalidOperationException("Another application name could read protected data.");
  }
  catch (CryptographicException)
  {
    // The application name isolates protected payloads even when the key ring is shared.
  }
}

using (var provider = BuildProtectionProvider("test-project", replacementCertificate))
{
  try
  {
    provider.GetRequiredService<IDataProtectionProvider>()
      .CreateProtector("test-purpose").Unprotect(protectedValue);
    throw new InvalidOperationException("The earlier key was available without its certificate.");
  }
  catch (CryptographicException)
  {
    // The earlier key remains inaccessible without its protection certificate.
  }
}

await using (var db = new IdentityContext(options))
{
  var records = await db.DataProtectionKeys.Select(item => item.Xml).ToListAsync();
  if (records.Count < 2 || records.Any(xml => xml is null || !xml.Contains("encryptedSecret")))
  {
    throw new InvalidOperationException("The persisted key ring must contain protected key records.");
  }
}

await KeyRingProcessChecks.VerifyAsync(options, connectionString, originalCertificate, replacementCertificate, protectedValue);

await using (var db = new IdentityContext(options))
{
  var provisioner = new AccountProvisioner(db);
  foreach (var invalidAddress in new[] { "", "not-an-address" })
  {
    try
    {
      await provisioner.CreateClaimableAccountAsync(invalidAddress, null);
      throw new InvalidOperationException("Invalid email was accepted.");
    }
    catch (ArgumentException)
    {
      // Invalid input must be rejected before account creation.
    }
  }
  try
  {
    await provisioner.CreateClaimableAccountAsync("valid@example.test", new string('x', 151));
    throw new InvalidOperationException("An oversized username was accepted.");
  }
  catch (ArgumentException)
  {
    // An oversized username must not reach the database.
  }
}

await using (var db = new IdentityContext(options))
{
  try
  {
    await new AccountProvisioner(db).CreateClaimableAccountAsync("pending@example.test", null);
    throw new InvalidOperationException("Account provisioning accepted a missing default role.");
  }
  catch (InvalidOperationException exception) when (exception.Message.Contains("default role is required"))
  {
    // Account creation must fail before saving any account.
  }
}

using var screeningClient = new HttpClient(new SyntheticScreeningHandler(HttpStatusCode.OK));
using var unavailableClient = new HttpClient(new SyntheticScreeningHandler(HttpStatusCode.ServiceUnavailable));
const string administratorPassword = "synthetic administrator passphrase";
var compromisedSuffix = Convert.ToHexString(SHA1.HashData(
  System.Text.Encoding.UTF8.GetBytes(administratorPassword)))[5..];
using var compromisedClient = new HttpClient(new SyntheticScreeningHandler(HttpStatusCode.OK, compromisedSuffix));
await using (var db = new IdentityContext(options))
{
  var provisioner = new AdministratorProvisioner(db, new PasswordScreening(screeningClient));
  if ((await provisioner.CreateFirstAsync("admin@example.test", "short")).Status !=
      AdministratorProvisioningStatus.InvalidPassword ||
      (await provisioner.CreateFirstAsync("admin@example.test", administratorPassword)).Status !=
      AdministratorProvisioningStatus.DefaultRoleUnavailable)
    throw new InvalidOperationException("Administrator provisioning accepted invalid prerequisites.");
  var unavailable = new AdministratorProvisioner(db, new PasswordScreening(unavailableClient));
  if ((await unavailable.CreateFirstAsync("admin@example.test", administratorPassword)).Status !=
      AdministratorProvisioningStatus.PasswordScreeningUnavailable)
    throw new InvalidOperationException("Administrator provisioning ignored a screening outage.");
  var compromised = new AdministratorProvisioner(db, new PasswordScreening(compromisedClient));
  if ((await compromised.CreateFirstAsync("admin@example.test", administratorPassword)).Status !=
      AdministratorProvisioningStatus.InvalidPassword)
    throw new InvalidOperationException("Administrator provisioning accepted a compromised password.");
}

await using (var db = new IdentityContext(options))
{
  db.Users.Add(new Account { Email = "unsaved@example.test" });
  try
  {
    await new RoleProvisioner(db).EnsureDefaultRoleAsync();
    throw new InvalidOperationException("Provisioning accepted a context with pending changes.");
  }
  catch (InvalidOperationException exception) when (exception.Message.Contains("without pending changes"))
  {
    // The unrelated account must remain unsaved.
  }
  try
  {
    await new AccountProvisioner(db).CreateClaimableAccountAsync("invited@example.test", null);
    throw new InvalidOperationException("Account provisioning accepted a context with pending changes.");
  }
  catch (InvalidOperationException exception) when (exception.Message.Contains("without pending changes"))
  {
    // The unrelated account must remain unsaved.
  }
}

await using (var db = new IdentityContext(options))
{
  if (await db.Users.AnyAsync())
  {
    throw new InvalidOperationException("Provisioning saved an unrelated account.");
  }
}

await Task.WhenAll(Enumerable.Range(0, 3).Select(async _ =>
{
  await using var db = new IdentityContext(options);
  if (await SetupCommands.RunAsync("roles", db, TextWriter.Null,
      () => Task.FromResult<(string, string)?>(null), new PasswordScreening(screeningClient)) != 0)
    throw new InvalidOperationException("Default role setup failed.");
}));

await Task.WhenAll(Enumerable.Range(0, 3).Select(async _ =>
{
  await using var db = new IdentityContext(options);
  if (await SetupCommands.RunAsync("example-roles", db, TextWriter.Null,
      () => Task.FromResult<(string, string)?>(null), new PasswordScreening(screeningClient)) != 0)
    throw new InvalidOperationException("Example role setup failed.");
}));

Role defaultRole;
await using (var db = new IdentityContext(options))
{
  var names = await db.Roles.OrderBy(role => role.Name).Select(role => role.Name).ToListAsync();
  var expected = new[] { "Contributor", "Manager", "System Administrator", "Viewer" };
  if (!names.SequenceEqual(expected) || await db.Roles.CountAsync(role => role.IsDefault) != 1 ||
      await db.RoleClaims.AnyAsync() || await db.Roles.AnyAsync(role => role.RequiresMfa))
  {
    throw new InvalidOperationException("Concurrent provisioning did not create the expected baseline roles.");
  }
  defaultRole = await db.Roles.SingleAsync(role => role.IsDefault && role.Name == "Viewer");
  defaultRole.RequiresMfa = true;
  db.RoleClaims.Add(new IdentityRoleClaim<Guid>
  {
    RoleId = defaultRole.Id,
    ClaimType = "permission",
    ClaimValue = "example.read",
  });
  await db.SaveChangesAsync();
}

await using (var db = new IdentityContext(options))
{
  var provisioner = new RoleProvisioner(db);
  await provisioner.EnsureExampleRolesAsync();
  await provisioner.EnsureExampleRolesAsync();
  var viewer = await db.Roles.SingleAsync(role => role.Id == defaultRole.Id);
  if (!viewer.IsDefault || !viewer.RequiresMfa || await db.Roles.CountAsync() != 4 ||
      await db.RoleClaims.CountAsync(claim => claim.RoleId == viewer.Id &&
        claim.ClaimType == "permission" && claim.ClaimValue == "example.read") != 1)
  {
    throw new InvalidOperationException("Repeated provisioning changed an existing role or its grants.");
  }
}

Account invited;
await using (var db = new IdentityContext(options))
{
  invited = await new AccountProvisioner(db).CreateClaimableAccountAsync(
    "  invited@example.test  ", "  invited  ");
}

await using (var db = new IdentityContext(options))
{
  var saved = await db.Users.SingleAsync(item => item.Id == invited.Id);
  if (saved.Email != "invited@example.test" || saved.UserName != "invited" ||
      saved.State != Account.PendingVerification || !saved.Claimable ||
      saved.EmailVerifiedAt is not null || saved.PasswordHash is not null || saved.IsSuperuser ||
      string.IsNullOrEmpty(saved.SecurityStamp) ||
      await db.UserRoles.CountAsync(item => item.UserId == saved.Id &&
        item.RoleId == defaultRole.Id && item.Enabled) != 1)
  {
    throw new InvalidOperationException("Claimable account provisioning did not preserve the baseline invariants.");
  }
}

await using (var db = new IdentityContext(options))
{
  try
  {
    await new AccountProvisioner(db).CreateClaimableAccountAsync("other@example.test", "invited");
    throw new InvalidOperationException("Duplicate usernames must not create an account.");
  }
  catch (DbUpdateException exception) when (exception.InnerException is PostgresException postgres &&
                                             postgres.SqlState == "23505")
  {
    // A duplicate username must fail without creating an account.
  }
}

await using (var db = new IdentityContext(options))
{
  if (await db.Users.AnyAsync(item => item.Email == "other@example.test"))
  {
    throw new InvalidOperationException("A rejected username left an account behind.");
  }
}

var attempts = await Task.WhenAll(Enumerable.Range(0, 3).Select(async _ =>
{
  await using var db = new IdentityContext(options);
  try
  {
    await new AccountProvisioner(db).CreateClaimableAccountAsync("race@example.test", null);
    return true;
  }
  catch (DbUpdateException exception) when (exception.InnerException is PostgresException postgres &&
                                             postgres.SqlState == "23505")
  {
    return false;
  }
}));
if (attempts.Count(success => success) != 1)
{
  throw new InvalidOperationException("Concurrent account creation must admit only one email.");
}

await using (var db = new IdentityContext(options))
{
  var racingAccount = await db.Users.SingleAsync(item => item.Email == "race@example.test");
  if (await db.UserRoles.CountAsync(item => item.UserId == racingAccount.Id && item.Enabled) != 1)
  {
    throw new InvalidOperationException("The surviving account must have one enabled default role.");
  }
  await db.Database.ExecuteSqlRawAsync("""
    CREATE FUNCTION test_reject_role_assignment() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      RAISE EXCEPTION 'synthetic role assignment failure' USING ERRCODE = '23514';
    END;
    $$;
    CREATE TRIGGER test_reject_role_assignment BEFORE INSERT ON "AspNetUserRoles"
      FOR EACH ROW EXECUTE FUNCTION test_reject_role_assignment();
    """);
}

try
{
  await using var db = new IdentityContext(options);
  try
  {
    await new AccountProvisioner(db).CreateClaimableAccountAsync("rollback@example.test", null);
    throw new InvalidOperationException("The synthetic assignment failure did not occur.");
  }
  catch (DbUpdateException exception) when (exception.InnerException is PostgresException postgres &&
                                             postgres.SqlState == "23514")
  {
    // The database transaction must roll back the account insert.
  }
  await using var adminDb = new IdentityContext(options);
  try
  {
    await new AdministratorProvisioner(adminDb, new PasswordScreening(screeningClient))
      .CreateFirstAsync("admin-rollback@example.test", administratorPassword);
    throw new InvalidOperationException("The synthetic administrator assignment failure did not occur.");
  }
  catch (DbUpdateException exception) when (exception.InnerException is PostgresException postgres &&
                                             postgres.SqlState == "23514")
  {
    // The administrator insert must roll back with its assignment.
  }
}
finally
{
  await using var db = new IdentityContext(options);
  await db.Database.ExecuteSqlRawAsync("""
    DROP TRIGGER IF EXISTS test_reject_role_assignment ON "AspNetUserRoles";
    DROP FUNCTION IF EXISTS test_reject_role_assignment();
    """);
}

await using (var db = new IdentityContext(options))
{
  if (await db.Users.AnyAsync(item => item.Email == "rollback@example.test" ||
      item.Email == "admin-rollback@example.test"))
  {
    throw new InvalidOperationException("Account creation was not rolled back after assignment failure.");
  }
}

var adminAttempts = await Task.WhenAll(Enumerable.Range(0, 3).Select(async index =>
{
  await using var db = new IdentityContext(options);
  return await SetupCommands.RunAsync("administrator", db, TextWriter.Null,
    () => Task.FromResult<(string, string)?>(($"admin-{index}@example.test", administratorPassword)),
    new PasswordScreening(screeningClient));
}));
if (adminAttempts.Count(item => item == 0) != 1 || adminAttempts.Count(item => item == 1) != 2)
  throw new InvalidOperationException("Concurrent bootstrap must create exactly one superuser.");

await using (var db = new IdentityContext(options))
{
  var admin = await db.Users.SingleAsync(item => item.IsSuperuser);
  if (admin.State != Account.PendingVerification || admin.EmailVerifiedAt is not null || admin.Claimable ||
      admin.PasswordHash is null ||
      PasswordHashing.Create().VerifyHashedPassword(admin, admin.PasswordHash, administratorPassword) ==
        PasswordVerificationResult.Failed ||
      await db.UserRoles.CountAsync(item => item.UserId == admin.Id && item.RoleId == defaultRole.Id && item.Enabled) != 1)
    throw new InvalidOperationException("The first administrator did not preserve the required account invariants.");
}

var confirmation = new Account();
if (confirmation.EmailConfirmed || confirmation.EmailVerifiedAt is not null)
{
  throw new InvalidOperationException("New accounts must begin unverified.");
}
confirmation.EmailConfirmed = true;
var firstConfirmation = confirmation.EmailVerifiedAt;
confirmation.EmailConfirmed = true;
if (firstConfirmation is null || confirmation.EmailVerifiedAt != firstConfirmation)
{
  throw new InvalidOperationException("Repeated confirmation must preserve the verification time.");
}
confirmation.EmailConfirmed = false;
if (confirmation.EmailVerifiedAt is not null)
{
  throw new InvalidOperationException("Removing confirmation must clear the verification time.");
}

var account = new Account
{
  Email = "Owner@Example.test",
  UserName = "owner",
  NormalizedUserName = "OWNER",
  EmailVerifiedAt = new DateTimeOffset(2026, 1, 1, 0, 0, 0, TimeSpan.Zero),
};
account.EmailConfirmed = true;
var verifiedAt = account.EmailVerifiedAt;
if (!account.EmailConfirmed || verifiedAt is null)
{
  throw new InvalidOperationException("Identity confirmation must use the verification timestamp.");
}
await using (var db = new IdentityContext(options))
{
  db.Users.AddRange(account, new Account(), new Account(),
    new Account { UserName = "Owner", NormalizedUserName = "OWNER" });
  db.Roles.Add(new Role { Name = "viewer", NormalizedName = "VIEWER" });
  await db.SaveChangesAsync();
  db.UserRoles.Add(new RoleAssignment { UserId = account.Id, RoleId = defaultRole.Id });
  await db.SaveChangesAsync();
}

await using (var db = new IdentityContext(options))
{
  var loaded = await db.Users.SingleAsync(item => item.Id == account.Id);
  if (loaded.Email != "Owner@Example.test" || loaded.EmailKey != "owner@example.test" ||
      !loaded.EmailConfirmed || loaded.EmailVerifiedAt != verifiedAt)
  {
    throw new InvalidOperationException("Account identity did not round-trip correctly.");
  }
  if (await db.Users.CountAsync(item => item.Email == null) != 3)
  {
    throw new InvalidOperationException("Accounts without email must remain supported.");
  }
  if (!await db.UserRoles.AnyAsync(item => item.UserId == account.Id && item.Enabled))
  {
    throw new InvalidOperationException("The saved role assignment should be enabled.");
  }
}

await ExpectDatabaseError("23505", db => db.Users.Add(new Account { Email = "owner@example.test" }));
await ExpectDatabaseError("23505", db => db.Users.Add(new Account { UserName = "owner" }));
await ExpectDatabaseError("23505", db => db.Roles.Add(new Role { Name = "Viewer" }));
await ExpectDatabaseError("23505", db => db.Roles.Add(new Role { Name = "Other", IsDefault = true }));
await ExpectDatabaseError("23505", db => db.UserRoles.Add(
  new RoleAssignment { UserId = account.Id, RoleId = defaultRole.Id }));
await ExpectDatabaseError("23514", db => db.Users.Add(new Account { State = "invalid" }));
await ExpectDatabaseError("23001", db =>
  db.Roles.Remove(db.Roles.Single(item => item.Id == defaultRole.Id)));

await using (var db = new IdentityContext(options))
{
  var viewer = await db.Roles.SingleAsync(role => role.Id == defaultRole.Id);
  viewer.IsDefault = false;
  await db.SaveChangesAsync();
  db.Roles.Add(new Role { Name = "Custom", NormalizedName = "CUSTOM", IsDefault = true });
  await db.SaveChangesAsync();
}

await using (var db = new IdentityContext(options))
{
  await new RoleProvisioner(db).EnsureExampleRolesAsync();
  if (!await db.Roles.AnyAsync(role => role.Name == "Custom" && role.IsDefault) ||
      await db.Roles.AnyAsync(role => role.Name == "Viewer" && role.IsDefault))
  {
    throw new InvalidOperationException("Provisioning replaced an existing default role.");
  }
}

await using (var db = new IdentityContext(options))
{
  var custom = await db.Roles.SingleAsync(role => role.Name == "Custom");
  custom.IsDefault = false;
  await db.SaveChangesAsync();
  await new RoleProvisioner(db).EnsureDefaultRoleAsync();
  if (!await db.Roles.AnyAsync(role => role.Name == "Viewer" && role.IsDefault))
  {
    throw new InvalidOperationException("Provisioning did not reuse the existing Viewer role.");
  }
}

Console.WriteLine("PostgreSQL identity, provisioning, and data protection checks passed.");

async Task ExpectDatabaseError(string code, Action<IdentityContext> arrange)
{
  await using var db = new IdentityContext(options);
  arrange(db);
  try
  {
    await db.SaveChangesAsync();
  }
  catch (DbUpdateException exception) when (exception.InnerException is PostgresException postgres &&
                                             postgres.SqlState == code)
  {
    return;
  }
  throw new InvalidOperationException($"Expected PostgreSQL constraint failure {code}.");
}

ServiceProvider BuildProtectionProvider(
  string applicationName, X509Certificate2 certificate, params X509Certificate2[] previous)
{
  var services = new ServiceCollection();
  services.AddLogging();
  services.AddDbContext<IdentityContext>(builder => builder.UseNpgsql(connectionString));
  services.AddBackendDataProtection(applicationName, certificate, previous);
  return services.BuildServiceProvider();
}

static X509Certificate2 CreateTestCertificate(string name)
{
  using var key = RSA.Create(2048);
  var request = new CertificateRequest($"CN={name}", key, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1);
  using var generated = request.CreateSelfSigned(DateTimeOffset.UtcNow.AddDays(-1), DateTimeOffset.UtcNow.AddDays(1));
  return X509CertificateLoader.LoadPkcs12(generated.Export(X509ContentType.Pkcs12), null);
}

sealed class SyntheticScreeningHandler(HttpStatusCode status, string? compromisedSuffix = null) : HttpMessageHandler
{
  protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
  {
    var line = compromisedSuffix is null ? new string('0', 35) + ":0\r\n" : compromisedSuffix + ":1\r\n";
    return Task.FromResult(new HttpResponseMessage(status)
    {
      Content = new StringContent(string.Concat(Enumerable.Repeat(line, 800))),
    });
  }
}
