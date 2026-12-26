using Microsoft.EntityFrameworkCore;

namespace Backend.Api.Identity;

/// <summary>Provisions the required default role and optional permission-free examples.</summary>
/// <remarks>Use a dedicated context and dispose it after a failed operation.</remarks>
public sealed class RoleProvisioner(IdentityContext db)
{
  private static readonly string[] ExampleNames =
    ["Viewer", "Contributor", "Manager", "System Administrator"];

  public async Task EnsureDefaultRoleAsync(CancellationToken cancellationToken = default)
  {
    RequireCleanContext();
    await using var transaction = await db.Database.BeginTransactionAsync(cancellationToken);
    await LockProvisioningAsync(cancellationToken);
    await EnsureDefaultUnderLockAsync(cancellationToken);
    await transaction.CommitAsync(cancellationToken);
  }

  public async Task EnsureExampleRolesAsync(CancellationToken cancellationToken = default)
  {
    RequireCleanContext();
    await using var transaction = await db.Database.BeginTransactionAsync(cancellationToken);
    await LockProvisioningAsync(cancellationToken);
    await EnsureDefaultUnderLockAsync(cancellationToken);

    foreach (var name in ExampleNames)
    {
      if (!await db.Roles.AnyAsync(role => role.Name == name, cancellationToken))
      {
        db.Roles.Add(NewRole(name));
      }
    }

    await db.SaveChangesAsync(cancellationToken);
    await transaction.CommitAsync(cancellationToken);
  }

  private void RequireCleanContext()
  {
    if (db.ChangeTracker.HasChanges())
    {
      throw new InvalidOperationException("Role provisioning requires a context without pending changes.");
    }
  }

  private async Task LockProvisioningAsync(CancellationToken cancellationToken)
  {
    // The transaction-scoped lock serializes this project's provisioning commands.
    await db.Database.ExecuteSqlRawAsync(
      "SELECT pg_advisory_xact_lock(1229210958, 1380928581)", cancellationToken);
  }

  private async Task EnsureDefaultUnderLockAsync(CancellationToken cancellationToken)
  {
    if (await db.Roles.AnyAsync(role => role.IsDefault, cancellationToken))
    {
      return;
    }

    var viewer = await db.Roles.SingleOrDefaultAsync(role => role.Name == "Viewer", cancellationToken);
    if (viewer is null)
    {
      viewer = NewRole("Viewer");
      db.Roles.Add(viewer);
    }
    viewer.IsDefault = true;
    await db.SaveChangesAsync(cancellationToken);
  }

  private static Role NewRole(string name) => new()
  {
    Name = name,
    NormalizedName = name.ToUpperInvariant(),
  };
}
