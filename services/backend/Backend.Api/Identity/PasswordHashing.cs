using Microsoft.AspNetCore.Identity;
using Microsoft.Extensions.Options;
using NetDevPack.Security.PasswordHasher.Argon2;
using NetDevPack.Security.PasswordHasher.Core;

namespace Backend.Api.Identity;

public static class PasswordHashing
{
  /// <summary>Create the reviewed hasher for new local credentials.</summary>
  public static IPasswordHasher<Account> Create() => new Argon2Id<Account>(
    new PasswordHasher<Account>(),
    Options.Create(new ImprovedPasswordHasherOptions
    {
      MemLimit = 32 * 1024 * 1024,
      OpsLimit = 4,
    }));
}
