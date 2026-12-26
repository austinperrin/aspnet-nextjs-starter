using Microsoft.AspNetCore.Identity;

namespace Backend.Api.Identity;

public sealed class Role : IdentityRole<Guid>
{
  public Role()
  {
    Id = Guid.NewGuid();
  }

  public bool IsDefault { get; set; }
  public bool RequiresMfa { get; set; }
}
