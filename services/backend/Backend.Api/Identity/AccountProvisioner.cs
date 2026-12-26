using System.ComponentModel.DataAnnotations;
using Microsoft.EntityFrameworkCore;

namespace Backend.Api.Identity;

/// <summary>Creates a pending, passwordless account with its default role.</summary>
/// <remarks>
/// Use a dedicated context and dispose it after a failed operation. Callers must
/// enforce authorization, request limits, and invitation delivery separately;
/// expose only a reviewed response rather than serializing the Identity entity.
/// </remarks>
public sealed class AccountProvisioner(IdentityContext db)
{
  public async Task<Account> CreateClaimableAccountAsync(
    string email, string? username, CancellationToken cancellationToken = default)
  {
    if (db.ChangeTracker.HasChanges())
    {
      throw new InvalidOperationException("Account provisioning requires a context without pending changes.");
    }

    var address = email?.Trim();
    if (string.IsNullOrWhiteSpace(address) || address.Length > 254 ||
        !new EmailAddressAttribute().IsValid(address))
    {
      throw new ArgumentException("A valid email address is required.", nameof(email));
    }

    var handle = username?.Trim();
    if (string.IsNullOrEmpty(handle))
    {
      handle = null;
    }
    else if (handle.Length > 150)
    {
      throw new ArgumentException("The username is too long.", nameof(username));
    }

    await using var transaction = await db.Database.BeginTransactionAsync(cancellationToken);
    var roles = await db.Roles.FromSqlRaw(
      "SELECT * FROM \"AspNetRoles\" WHERE \"IsDefault\" = TRUE FOR UPDATE")
      .AsNoTracking().ToListAsync(cancellationToken);
    if (roles.Count != 1)
    {
      throw new InvalidOperationException("Exactly one default role is required before creating an account.");
    }

    var account = new Account
    {
      Email = address,
      NormalizedEmail = address.ToUpperInvariant(),
      UserName = handle,
      NormalizedUserName = handle?.ToUpperInvariant(),
      Claimable = true,
      SecurityStamp = Guid.NewGuid().ToString(),
    };
    db.Users.Add(account);
    await db.SaveChangesAsync(cancellationToken);
    db.UserRoles.Add(new RoleAssignment { UserId = account.Id, RoleId = roles[0].Id });
    await db.SaveChangesAsync(cancellationToken);
    await transaction.CommitAsync(cancellationToken);
    return account;
  }
}
