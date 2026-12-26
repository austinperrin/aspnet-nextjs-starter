using Microsoft.AspNetCore.Identity;

namespace Backend.Api.Identity;

public sealed class RoleAssignment : IdentityUserRole<Guid>
{
  public bool Enabled { get; set; } = true;
}
