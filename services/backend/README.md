# Backend

[Repository Home](../../README.md) > Backend

This service contains the ASP.NET Core API. It currently provides a liveness
endpoint; database, identity, and runtime secret integration are tracked in the
[roadmap](../../docs/roadmap/README.md).

## Setup and Run

Install the .NET 10 SDK. The local `global.json` selects the 10.0.100 SDK or a
later .NET 10 feature band. From this directory, restore the committed lockfile,
build, and start the service:

```sh
dotnet restore Backend.Api/Backend.Api.csproj --locked-mode
dotnet build Backend.Api/Backend.Api.csproj --no-restore
dotnet run --project Backend.Api/Backend.Api.csproj --no-build --no-restore
```

Set `ASPNETCORE_URLS` to select a listening address if needed. A request to
`GET /api/health/live/` returns a JSON object with `status` set to `ok` when
the process can serve requests. It does not check database or identity readiness.

## Checks

After the build, verify formatting and run the integration tests from this
directory. The tests require Python 3.9 or newer:

```sh
dotnet format Backend.Api/Backend.Api.csproj --verify-no-changes --no-restore
python3 -m unittest discover -s tests -v
```

The tests start a separate local API process and check its liveness response and
an unknown route. They do not exercise database, authentication, or deployment
configuration.

## Organization

`Backend.Api/` contains application startup and operational endpoints. Add
identity and product behavior under their owning domains as the application grows;
follow the [backend domain standard](../../docs/standards/backend-domains.md).

## Related Documents

- [Application baseline](../../docs/adr/0005-aspnet-nextjs-application-baseline.md) - Runtime and service boundaries.
- [Secret management](../../docs/adr/0002-secret-management.md) - Runtime credential decision.
- [Backend domain boundaries](../../docs/standards/backend-domains.md) - Domain ownership rules.
- [Roadmap](../../docs/roadmap/README.md) - Application delivery and verification.
