using Backend.Api.Identity;
using Microsoft.EntityFrameworkCore;

namespace Backend.Api.Operations;

public static class IdentityReadiness
{
  public static IApplicationBuilder UseIdentityReadiness(this IApplicationBuilder app) => app.Use(async (context, next) =>
  {
    if (!context.Request.Path.StartsWithSegments("/api") ||
        context.GetEndpoint()?.Metadata.GetMetadata<LivenessEndpoint>() is not null)
    {
      await next();
      return;
    }

    using var timeout = CancellationTokenSource.CreateLinkedTokenSource(context.RequestAborted);
    timeout.CancelAfter(TimeSpan.FromSeconds(2));
    var ready = false;
    try
    {
      var db = context.RequestServices.GetRequiredService<IdentityContext>();
      ready = await db.Roles.AsNoTracking().AnyAsync(role => role.IsDefault, timeout.Token);
    }
    catch (OperationCanceledException) when (context.RequestAborted.IsCancellationRequested)
    {
      throw;
    }
    catch (Exception)
    {
      // Database details must not be included in the response.
    }

    if (!ready)
    {
      context.Response.StatusCode = StatusCodes.Status503ServiceUnavailable;
      await context.Response.WriteAsJsonAsync(new { status = "unavailable" }, context.RequestAborted);
      return;
    }
    await next();
  });
}
