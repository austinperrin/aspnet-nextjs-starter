# Backend

[Repository Home](../../README.md) > Backend

This service contains the ASP.NET Core API. It currently provides a liveness
endpoint and an initial PostgreSQL identity schema. Account routes, database
startup, and runtime secret delivery are tracked in the [roadmap](../../docs/roadmap/README.md).

## Setup and Run

Install the .NET 10 SDK. The local `global.json` selects the 10.0.100 SDK or a
later .NET 10 feature band. From this directory, restore the committed lockfile,
build, and start the service:

```sh
dotnet restore Backend.Api/Backend.Api.csproj --locked-mode
dotnet build Backend.Api/Backend.Api.csproj --no-restore
dotnet restore tests/Backend.PersistenceChecks/Backend.PersistenceChecks.csproj --locked-mode
dotnet build tests/Backend.PersistenceChecks/Backend.PersistenceChecks.csproj --no-restore
dotnet restore tests/Backend.SecurityChecks/Backend.SecurityChecks.csproj --locked-mode
dotnet build tests/Backend.SecurityChecks/Backend.SecurityChecks.csproj --no-restore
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
dotnet format tests/Backend.PersistenceChecks/Backend.PersistenceChecks.csproj --verify-no-changes --no-restore
dotnet format tests/Backend.SecurityChecks/Backend.SecurityChecks.csproj --verify-no-changes --no-restore
dotnet run --project tests/Backend.SecurityChecks/Backend.SecurityChecks.csproj --no-build --no-restore
python3 -m unittest discover -s tests -v
```

The Python tests start a separate local API process and check its liveness response,
an unknown route, setup command failures, and the database test destination guards.
They do not exercise authentication or deployment configuration.

The security checks use synthetic passwords and a simulated screening service;
they verify the Argon2id hasher, existing Identity hash verification, and safe
screening failures. The native hashing dependency must support the host platform.

To verify the initial migration and database constraints, provision an empty,
disposable PostgreSQL database whose name starts with `backend_test_` and has a
nonempty suffix. Set
`BACKEND_TEST_CONNECTION` to its connection string using disposable test credentials,
then run:

```sh
dotnet run --project tests/Backend.PersistenceChecks/Backend.PersistenceChecks.csproj --no-build --no-restore
```

The checks apply the migration, insert synthetic records, and exercise default and
example role provisioning and claimable-account creation, including concurrent
calls and rollback. They also check certificate-protected data protection keys,
application isolation, and access to earlier keys after certificate replacement
using separate service providers. First-administrator checks cover screening
failure, missing roles, concurrent attempts, and assignment rollback. They refuse a
database without the required prefix or with existing tables in its public
schema. They do not create or delete the database; remove the disposable resource
afterward. Never point the checks at an application database.

Restore the pinned migration tool with `dotnet tool restore`. Generate migration
SQL without connecting to a database using:

```sh
dotnet tool run dotnet-ef migrations script --project Backend.Api/Backend.Api.csproj --no-build
```

The design-time context uses placeholder connection details solely to build the
model. The API does not yet load a database connection or apply migrations at startup.
The account provisioner creates pending passwordless, claimable accounts with an
enabled default role. It does not expose an API, send invitations, or implement
password-based account creation.

The first-administrator provisioner screens and hashes the password, serializes
bootstrap attempts, and creates a superuser and enabled default-role assignment
in one transaction. The account starts pending with an unverified email;
email-verification and sign-in paths are not yet available.

The data protection setup can persist keys in PostgreSQL using a certificate with
a private key, a stable application name, and previous certificates when needed
to read earlier keys. It is not yet registered at startup; runtime configuration,
certificate delivery, and operational recovery remain to be implemented.

Password screening and hashing components are available for future credential
creation. Screening accepts 15 or more Unicode characters and at most 1,024 UTF-8
bytes. They are connected to administrator setup but not to sign-in. A caller
must treat an unavailable screening service as a retry, use a bounded timeout,
and avoid logging lookup requests or passwords. Apply the same policy to every
path that creates or changes a local password.

## Database Setup

On a Unix host, setup reads a JSON runtime file named by the absolute path in
`BACKEND_RUNTIME_FILE`. The file must be outside the repository, contain one
`databaseConnection` string, contain no symbolic links in its path, and deny all
group and other access. Deliver it
through the approved secret boundary; keep credentials out of the project and
command arguments. Setup requires a trusted, private parent directory. File
ownership, directory protection, and agent lifecycle are not yet verified by the
application and remain part of the configuration work.

With the runtime file already delivered, run the commands in order:

```sh
dotnet run --project Backend.Api/Backend.Api.csproj --no-build --no-restore -- setup migrate
dotnet run --project Backend.Api/Backend.Api.csproj --no-build --no-restore -- setup roles
dotnet run --project Backend.Api/Backend.Api.csproj --no-build --no-restore -- setup administrator
```

Use `setup example-roles` separately for the optional example roles. Administrator
setup requires an interactive terminal, confirms the password without echoing it,
and requires access to the password screening service. It creates a pending,
unverified account; verification and sign-in are not available yet. The file
checks do not establish an OpenBao integration or clean up the file.

## Organization

`Backend.Api/` contains application startup and operational endpoints. Add
identity and product behavior under their owning domains as the application grows;
follow the [backend domain standard](../../docs/standards/backend-domains.md).

## Related Documents

- [Application baseline](../../docs/adr/0005-aspnet-nextjs-application-baseline.md) - Runtime and service boundaries.
- [Secret management](../../docs/adr/0002-secret-management.md) - Runtime credential decision.
- [Backend domain boundaries](../../docs/standards/backend-domains.md) - Domain ownership rules.
- [Roadmap](../../docs/roadmap/README.md) - Application delivery and verification.
