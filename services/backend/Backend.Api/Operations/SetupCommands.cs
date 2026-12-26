using Backend.Api.Identity;
using Microsoft.EntityFrameworkCore;

namespace Backend.Api.Operations;

/// <summary>Runs explicit migration and identity setup operations.</summary>
public static class SetupCommands
{
  public static async Task<int> RunAsync(string action, IdentityContext db, TextWriter output,
    Func<Task<(string Email, string Password)?>> readAdministrator, PasswordScreening screening,
    CancellationToken cancellationToken = default)
  {
    switch (action)
    {
      case "migrate":
        await db.Database.MigrateAsync(cancellationToken);
        await output.WriteLineAsync("Database migrations applied.");
        return 0;
      case "roles":
        await new RoleProvisioner(db).EnsureDefaultRoleAsync(cancellationToken);
        await output.WriteLineAsync("Default role provisioned.");
        return 0;
      case "example-roles":
        await new RoleProvisioner(db).EnsureExampleRolesAsync(cancellationToken);
        await output.WriteLineAsync("Example roles provisioned.");
        return 0;
      case "administrator":
        var input = await readAdministrator();
        if (input is null)
        {
          await output.WriteLineAsync("Administrator input was cancelled or did not match.");
          return 1;
        }
        var result = await new AdministratorProvisioner(db, screening)
          .CreateFirstAsync(input.Value.Email, input.Value.Password, cancellationToken);
        await output.WriteLineAsync(result.Status switch
        {
          AdministratorProvisioningStatus.Created => "Administrator created; email verification is required.",
          AdministratorProvisioningStatus.InvalidPassword => "The password does not meet the required policy.",
          AdministratorProvisioningStatus.PasswordScreeningUnavailable => "Password screening is unavailable; retry later.",
          AdministratorProvisioningStatus.DefaultRoleUnavailable => "A default role is required before administrator setup.",
          _ => "A superuser already exists.",
        });
        return result.Status == AdministratorProvisioningStatus.Created ? 0 : 1;
      default:
        await output.WriteLineAsync("Unknown setup action.");
        return 1;
    }
  }

  public static Task<(string Email, string Password)?> ReadAdministratorFromTerminalAsync()
  {
    if (Console.IsInputRedirected || Console.IsOutputRedirected)
      return Task.FromResult<(string, string)?>(null);
    Console.Write("Email: ");
    var email = Console.ReadLine();
    if (email is null) return Task.FromResult<(string, string)?>(null);
    Console.Write("Password: ");
    var password = ReadPassword();
    Console.Write("Confirm password: ");
    var confirmation = ReadPassword();
    return Task.FromResult<(string, string)?>(password is not null && password == confirmation
      ? (email, password) : null);
  }

  private static string? ReadPassword()
  {
    var value = new System.Text.StringBuilder();
    while (true)
    {
      var key = Console.ReadKey(intercept: true);
      if (key.Key == ConsoleKey.Enter)
      {
        Console.WriteLine();
        return value.ToString();
      }
      if (key.Key == ConsoleKey.Escape)
      {
        Console.WriteLine();
        return null;
      }
      if (key.Key == ConsoleKey.Backspace && value.Length > 0)
        value.Length--;
      else if (!char.IsControl(key.KeyChar))
      {
        if (value.Length >= 1024) return null;
        value.Append(key.KeyChar);
      }
    }
  }
}
