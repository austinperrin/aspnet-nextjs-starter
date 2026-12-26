using Microsoft.AspNetCore.DataProtection.EntityFrameworkCore;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Identity.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore;

namespace Backend.Api.Identity;

public sealed class IdentityContext(DbContextOptions<IdentityContext> options)
  : IdentityDbContext<Account, Role, Guid, IdentityUserClaim<Guid>, RoleAssignment,
      IdentityUserLogin<Guid>, IdentityRoleClaim<Guid>, IdentityUserToken<Guid>>(options),
    IDataProtectionKeyContext
{
  public DbSet<DataProtectionKey> DataProtectionKeys { get; set; } = null!;

  protected override void OnModelCreating(ModelBuilder builder)
  {
    base.OnModelCreating(builder);

    builder.Entity<Account>(account =>
    {
      account.Ignore(item => item.EmailConfirmed);
      account.Property(item => item.State).HasMaxLength(24).IsRequired();
      account.Property(item => item.Email).HasMaxLength(254);
      account.Property(item => item.UserName).HasMaxLength(150);
      account.Property(item => item.EmailKey)
        .HasComputedColumnSql("lower(\"Email\")", stored: true);
      account.HasIndex(item => item.EmailKey).IsUnique();
      account.HasIndex(item => item.UserName).IsUnique();
      account.HasIndex(item => item.NormalizedUserName).IsUnique(false);
      account.ToTable(table => table.HasCheckConstraint(
        "CK_Accounts_State",
        "\"State\" IN ('pending_verification', 'active', 'self_deactivated', 'suspended')"));
    });

    builder.Entity<Role>(role =>
    {
      role.Property(item => item.Name).HasMaxLength(150).IsRequired();
      role.HasIndex(item => item.Name).IsUnique();
      role.HasIndex(item => item.NormalizedName).IsUnique(false);
      role.HasIndex(item => item.IsDefault).IsUnique().HasFilter("\"IsDefault\" = TRUE");
    });

    builder.Entity<RoleAssignment>(assignment =>
      assignment.HasOne<Role>().WithMany().HasForeignKey(item => item.RoleId)
        .OnDelete(DeleteBehavior.Restrict));
  }
}
