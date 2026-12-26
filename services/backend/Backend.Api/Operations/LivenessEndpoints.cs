namespace Backend.Api.Operations;

public static class LivenessEndpoints
{
  public static IEndpointRouteBuilder MapLiveness(this IEndpointRouteBuilder endpoints)
  {
    endpoints.MapGet("/api/health/live/", () => Results.Ok(new { status = "ok" }));
    return endpoints;
  }
}
