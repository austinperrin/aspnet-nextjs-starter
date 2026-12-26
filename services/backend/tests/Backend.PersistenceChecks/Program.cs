using Backend.Api.Identity;
using Microsoft.AspNetCore.Identity;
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
  await new RoleProvisioner(db).EnsureDefaultRoleAsync();
}));

await Task.WhenAll(Enumerable.Range(0, 3).Select(async _ =>
{
  await using var db = new IdentityContext(options);
  await new RoleProvisioner(db).EnsureExampleRolesAsync();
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

Console.WriteLine("PostgreSQL migration, identity constraints, and role provisioning passed.");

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
