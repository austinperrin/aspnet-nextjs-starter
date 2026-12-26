using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Design;

namespace Backend.Api.Identity;

public sealed class DesignTimeIdentityContextFactory : IDesignTimeDbContextFactory<IdentityContext>
{
  public IdentityContext CreateDbContext(string[] args)
  {
    // Migration generation only; this is not an application connection or credential.
    var options = new DbContextOptionsBuilder<IdentityContext>()
      .UseNpgsql("Host=localhost;Database=design_time;Username=design_time")
      .Options;
    return new IdentityContext(options);
  }
}
