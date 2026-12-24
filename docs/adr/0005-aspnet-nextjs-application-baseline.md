# ADR-0005: ASP.NET Core and Next.js Application Baseline

[Docs](../README.md) > [ADR](README.md) > ADR-0005

* **Status**: Proposed
* **Date**: 2026-12-23
* **Authors**: Repository maintainers
* **Deciders**: Repository maintainers

## 1. Context and Problem Statement

The application baseline needs an ASP.NET Core API, a Next.js React
TypeScript frontend, and PostgreSQL. Developers must be able to run and test
the services independently and verify their integrated account workflows.
This record evaluates the boundaries and supporting choices; it does not approve
versions, packages, deployment infrastructure, or a secret-delivery mechanism.

The [roadmap](../roadmap/README.md) defines the expected behavior. Identity and
security choices require their own records;
[ADR-0002](0002-secret-management.md) remains Proposed.

## 2. Decision Drivers

- Repeatable setup, migrations, tests, and builds from a clean checkout.
- Supported runtimes and dependencies with a documented update path.
- PostgreSQL-backed verification and isolated local and CI test resources.
- Independent service development and explicit browser-to-API trust boundaries.
- Account security, request-forgery protection, and protected data handling.
- A maintainable baseline that leaves product and hosting choices to the adopter.

## 3. Considered Options

### Repository and Service Boundaries

| Option | Use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| Separate API and frontend directories in one repository | Independently runnable services with shared project practices | Clear ownership and independent commands; one change can update both services | Maintain two build and dependency paths and verify their integration. |
| A more tightly coupled application layout | A single delivery unit | Fewer top-level boundaries to navigate | Can obscure independent runtime and deployment boundaries; integration and ownership still need explicit documentation. |

Both approaches can share a repository. Evaluate rendering choices and deployment
independence separately; directory layout alone does not select either.

### Database and Test Resources

| Option | Use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| PostgreSQL for development and integration tests | Behavior that depends on the target database | Exercises migrations, constraints, and PostgreSQL-specific behavior | Requires service setup, isolation, cleanup, and a supported access and migration strategy. |
| PostgreSQL for application work with additional isolated unit tests | Fast tests that do not depend on persistence | Can provide faster feedback for suitable logic | Unit substitutes do not replace PostgreSQL-backed migration, constraint, or concurrency tests. |

These approaches can be combined. Decide database access, migration ownership,
resource isolation, and local setup before implementing them.

### Browser-to-API Boundary

| Option | Use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| Same-origin routing to the API | Browser access through an application-controlled origin | Can support a single browser origin and a server-side session boundary | Requires explicit proxy and cookie configuration, request-forgery protection, trusted-host handling, and integration tests. |
| Separate browser-facing origins | Independently hosted browser and API origins | Allows independent hostnames and deployment choices | Requires an explicit cross-origin, cookie, request-forgery, and trusted-origin design; verify the milestone's session requirements before selection. |

The browser boundary must be reviewed together with the identity and security
decisions. Neither layout alone establishes a secure authentication design.

### Runtime and Dependency Resolution

Select compatible .NET, ASP.NET Core, Node.js, Next.js, React, and TypeScript
versions and review their support windows together. Microsoft's
[support policy](https://learn.microsoft.com/en-us/dotnet/articles/core/versions/lts-current)
lists .NET 10 as an LTS release supported until November 2028, and the
[Node.js release schedule](https://github.com/nodejs/Release) lists Node.js 24
through April 2028. These are candidates, not selected versions. Check the
[Next.js support policy](https://nextjs.org/support-policy) and compatibility
with the chosen Node.js, React, and TypeScript versions before approval.

Compare supported package managers and resolution mechanisms for each ecosystem.
Record the selected tools, runtime requirements, lock or integrity metadata,
update coverage, and license review under the
[dependency standard](../standards/dependencies.md). No package manager is
selected by the examples in that standard.

## 4. Decision Outcome

**Pending.** Record the selected versions and update policy, service layout,
rendering and deployment boundaries, database access and migrations, browser
routing and session boundary, and package managers after review. Explain the
alternatives declined and identify choices that remain with adopters.

## 5. Consequences and Trade-offs

- **Expected benefits**: Pending the selected approach.
- **Accepted costs and risks**: Pending, including service operation, dependency
  maintenance, database isolation, and browser security responsibilities.
- **Reconsideration triggers**: Runtime support changes, incompatible dependency
  updates, changed deployment boundaries, or unmet security requirements.

## 6. Implementation and Verification

Repository maintainers must review and approve this record before dependent
implementation. The [roadmap](../roadmap/README.md) tracks backend setup,
PostgreSQL verification, frontend journeys, integrated checks, and operations.
Record the selected approach and its review before marking the decision Accepted;
record implementation evidence as the dependent work is delivered.

## Related Documents

- [Architecture Decision Records (ADRs) index](README.md) - Decision history.
- [Secret management](0002-secret-management.md) - Pending secret-delivery decision.
- [Dependency management](../standards/dependencies.md) - Dependency selection and maintenance.
- [Roadmap](../roadmap/README.md) - Application outcomes and delivery progress.
