using Backend.Api.Identity;
using Microsoft.EntityFrameworkCore;
using Npgsql;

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
await using (var db = new IdentityContext(options))
{
  await db.Database.MigrateAsync();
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
var defaultRole = new Role { Name = "Viewer", NormalizedName = "VIEWER", IsDefault = true };
await using (var db = new IdentityContext(options))
{
  db.Users.AddRange(account, new Account(), new Account(),
    new Account { UserName = "Owner", NormalizedUserName = "OWNER" });
  db.Roles.AddRange(defaultRole, new Role { Name = "viewer", NormalizedName = "VIEWER" });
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

Console.WriteLine("PostgreSQL migration and identity constraints passed.");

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
