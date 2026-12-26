using Microsoft.AspNetCore.Identity;

namespace Backend.Api.Identity;

public sealed class Account : IdentityUser<Guid>
{
  public Account()
  {
    Id = Guid.NewGuid();
  }

  public const string PendingVerification = "pending_verification";
  public const string Active = "active";
  public const string SelfDeactivated = "self_deactivated";
  public const string Suspended = "suspended";

  public string State { get; set; } = PendingVerification;
  public DateTimeOffset? EmailVerifiedAt { get; set; }
  public bool Claimable { get; set; }
  public bool IsSuperuser { get; set; }
  public DateTimeOffset JoinedAt { get; set; } = DateTimeOffset.UtcNow;
  public Guid SessionVersion { get; set; } = Guid.NewGuid();

  // Identity's confirmation flag is derived from the canonical verification time.
  public override bool EmailConfirmed
  {
    get => EmailVerifiedAt.HasValue;
    set => EmailVerifiedAt = value ? EmailVerifiedAt ?? DateTimeOffset.UtcNow : null;
  }

  // PostgreSQL computes this value; callers must not supply a normalized key.
  public string? EmailKey { get; private set; }
}
