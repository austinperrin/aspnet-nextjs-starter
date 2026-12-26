using System.ComponentModel.DataAnnotations;
using Microsoft.EntityFrameworkCore;

namespace Backend.Api.Identity;

public enum AdministratorProvisioningStatus
{
  Created,
  InvalidPassword,
  PasswordScreeningUnavailable,
  DefaultRoleUnavailable,
  SuperuserAlreadyExists,
}

public sealed record AdministratorProvisioningResult(AdministratorProvisioningStatus Status, Guid? AccountId = null);

/// <summary>Creates the first superuser without bypassing password or role policy.</summary>
/// <remarks>
/// Use a dedicated context and dispose it after a failed database operation. The
/// caller must protect credential input and must not log the password or lookup.
/// This does not verify email, enable sign-in, or expose a command or API.
/// </remarks>
public sealed class AdministratorProvisioner(IdentityContext db, PasswordScreening screening)
{
  public async Task<AdministratorProvisioningResult> CreateFirstAsync(
    string email, string password, CancellationToken cancellationToken = default)
  {
    if (db.ChangeTracker.HasChanges())
      throw new InvalidOperationException("Administrator provisioning requires a context without pending changes.");

    var address = email?.Trim();
    if (string.IsNullOrWhiteSpace(address) || address.Length > 254 ||
        !new EmailAddressAttribute().IsValid(address))
      throw new ArgumentException("A valid email address is required.", nameof(email));

    var result = await screening.CheckAsync(password, cancellationToken);
    if (result == PasswordScreeningResult.Unavailable)
      return new(AdministratorProvisioningStatus.PasswordScreeningUnavailable);
    if (result != PasswordScreeningResult.Accepted)
      return new(AdministratorProvisioningStatus.InvalidPassword);

    var account = new Account
    {
      Email = address,
      NormalizedEmail = address.ToUpperInvariant(),
      IsSuperuser = true,
      SecurityStamp = Guid.NewGuid().ToString(),
    };
    account.PasswordHash = PasswordHashing.Create().HashPassword(account, password);

    await using var transaction = await db.Database.BeginTransactionAsync(cancellationToken);
    // Every first-superuser attempt uses this transaction-scoped lock.
    await db.Database.ExecuteSqlRawAsync(
      "SELECT pg_advisory_xact_lock(1229210958, 1094995278)", cancellationToken);
    if (await db.Users.AnyAsync(user => user.IsSuperuser, cancellationToken))
      return new(AdministratorProvisioningStatus.SuperuserAlreadyExists);

    var roles = await db.Roles.FromSqlRaw(
      "SELECT * FROM \"AspNetRoles\" WHERE \"IsDefault\" = TRUE FOR UPDATE")
      .AsNoTracking().ToListAsync(cancellationToken);
    if (roles.Count != 1)
      return new(AdministratorProvisioningStatus.DefaultRoleUnavailable);

    db.Users.Add(account);
    await db.SaveChangesAsync(cancellationToken);
    db.UserRoles.Add(new RoleAssignment { UserId = account.Id, RoleId = roles[0].Id });
    await db.SaveChangesAsync(cancellationToken);
    await transaction.CommitAsync(cancellationToken);
    return new(AdministratorProvisioningStatus.Created, account.Id);
  }
}
