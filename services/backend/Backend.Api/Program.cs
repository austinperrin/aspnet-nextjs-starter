using Backend.Api.Operations;
using Backend.Api.Configuration;
using Backend.Api.Identity;
using Microsoft.EntityFrameworkCore;

if (args.Length > 0 && args[0] == "setup")
{
  if (args.Length != 2 || args[1] is not ("migrate" or "roles" or "example-roles" or "administrator"))
  {
    Console.Error.WriteLine("Usage: setup migrate|roles|example-roles|administrator");
    return 1;
  }
  try
  {
    var connection = SetupConnection.Load(Environment.GetEnvironmentVariable("BACKEND_RUNTIME_FILE"));
    var options = new DbContextOptionsBuilder<IdentityContext>().UseNpgsql(connection).Options;
    await using var db = new IdentityContext(options);
    using var handler = new SocketsHttpHandler { AllowAutoRedirect = false };
    using var client = new HttpClient(handler) { Timeout = TimeSpan.FromSeconds(10) };
    return await SetupCommands.RunAsync(args[1], db, Console.Out,
      SetupCommands.ReadAdministratorFromTerminalAsync, new PasswordScreening(client));
  }
  catch (Exception exception) when (exception is not OperationCanceledException)
  {
    Console.Error.WriteLine("Setup failed. Check private runtime configuration and service availability.");
    return 1;
  }
}

RuntimeConfiguration runtime;
try
{
  runtime = RuntimeConfiguration.Load(Environment.GetEnvironmentVariable("BACKEND_RUNTIME_FILE"));
}
catch (Exception)
{
  Console.Error.WriteLine("Startup failed. Check private runtime configuration and protection material.");
  return 1;
}

using (runtime)
{
  var builder = WebApplication.CreateBuilder(args);
  builder.Services.AddDbContext<IdentityContext>(options => options.UseNpgsql(runtime.DatabaseConnection));
  builder.Services.AddBackendDataProtection(runtime.ApplicationName, runtime.CurrentCertificate, runtime.PreviousCertificates);
  var app = builder.Build();

  app.UseRouting();
  app.UseIdentityReadiness();
  app.MapLiveness();
  app.Run();
}
return 0;
