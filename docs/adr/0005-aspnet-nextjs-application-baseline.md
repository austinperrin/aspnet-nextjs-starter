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
versions and review their support windows together. The following candidates
were reviewed on 2026-12-23; they are not selected versions or evidence that
the complete dependency set works together.

| Component | Candidate | Review basis and remaining work |
| :--- | :--- | :--- |
| .NET and ASP.NET Core | 10 LTS | [Microsoft lists](https://learn.microsoft.com/en-us/dotnet/articles/core/versions/lts-current) .NET 10 and 11 as supported through November 2028. Evaluate 10 as the established LTS line and 11 as the newer standard-term line; verify framework and package compatibility. |
| PostgreSQL | 18 | The [version policy](https://www.postgresql.org/support/versioning/) lists 18 and 19 as supported. Evaluate 18 as an established supported line and 19 as the newer release; verify the selected provider and migration tools. |
| Node.js | 26 LTS | The [Node.js release schedule](https://nodejs.org/en/blog/announcements/evolving-the-nodejs-release-schedule) lists Node 26 through April 2029; verify the frontend toolchain and supported development platforms. The [platform requirements](https://github.com/nodejs/node/blob/v26.x/BUILDING.md#platform-list) list macOS 13.5 or later and require `libatomic` for official Linux binaries. |
| Next.js and React | Next.js 16 and React 19 | The [Next.js support policy](https://nextjs.org/support-policy) lists 16 as Active LTS, and [React's release list](https://react.dev/versions) lists React 19. Verify the exact Next.js release and its React peer dependencies together. |
| TypeScript | 6 | The [typescript-eslint compatibility table](https://typescript-eslint.io/users/dependency-versions/) lists TypeScript versions below 6.1 as supported. Confirm the selected Next.js, lint, and test tool versions accept the exact release. |

Recheck support and security advisories at approval and dependency introduction.
Choose exact supported patches during the dependency review and record them in
the relevant manifests and resolution files. Investigate failed compatibility
checks before accepting a version line; a support table alone is not a successful
install, build, or integration test.

The frontend lint toolchain also needs a compatible, supported dependency tree.
[ESLint 9 is end-of-life](https://eslint.org/version-support/). In a preliminary
Next.js 16.5.3 evaluation, ESLint 10 ran but npm reported peer-dependency
overrides for `eslint-plugin-import`, `eslint-plugin-jsx-a11y`, and
`eslint-plugin-react`. Resolve those declared incompatibilities through reviewed
package updates or another supported lint configuration before selecting the
toolchain; a passing lint command alone does not resolve the warnings.

One candidate is to use the Next.js plugin directly alongside ESLint,
TypeScript, and React Hooks rules. Next.js documents
[direct plugin integration](https://nextjs.org/docs/app/api-reference/config/eslint#using-the-plugin-directly).
A preliminary strict-peer installation and focused rule probes passed for that
combination. It does not automatically reproduce the full bundled Next.js
configuration, including its JSX accessibility and import rules. Compare the
desired rule coverage, choose and verify any additional checks, and complete
dependency and license review before accepting a configuration. Browser and
manual accessibility verification remain necessary regardless of static linting.

For those gaps, a further candidate combines
[`eslint-plugin-react-a11y`](https://github.com/ofri-peretz/eslint/tree/main/packages/eslint-plugin-react-a11y)
with [`eslint-plugin-import-x`](https://github.com/un-ts/eslint-plugin-import-x)
and its TypeScript resolver. A preliminary strict-peer probe detected a missing
image description and an unresolved import while accepting a valid path alias.
These examples do not establish complete rule equivalence or accessibility
coverage. Compare rule behavior and maintenance, assess the full dependency
tree and licenses, and verify actual application workflows before selection.

Compare supported package managers and resolution mechanisms for each ecosystem.
Record the selected tools, runtime requirements, lock or integrity metadata,
update coverage, and license review under the
[dependency standard](../standards/dependencies.md). No package manager is
selected by the examples in that standard. Evaluate NuGet package references
with [lock files and locked restore](https://learn.microsoft.com/en-us/nuget/consume-packages/package-references-in-project-files#locking-dependencies)
for the backend, and npm with a committed lockfile and
[`npm ci`](https://docs.npmjs.com/cli/npm-ci/) for the frontend. Confirm
dependency update coverage for the actual service directories after manifests exist.
The frontend candidate includes browser data and an optional platform-specific
image library with different license terms. Review their terms and the packages
included in intended distributions, including optional platform dependencies,
before accepting the dependency set.

## 4. Decision Outcome

**Pending.** For review, the proposed direction is:

- Place independently runnable API and frontend services in `services/backend/`
  and `services/frontend/`, with separate dependencies, configuration, tests,
  and build commands.
- Start with .NET 10, PostgreSQL 18, Node.js 26, Next.js 16, React 19, and
  TypeScript 6. Review supported patch versions and the combined dependency
  tree when adding them; adjust the version lines through review if support or
  compatibility changes before implementation.
- Use PostgreSQL for development and database-backed CI tests, with isolated
  test resources. Use Entity Framework Core and its
  [`Npgsql` provider](https://www.npgsql.org/efcore/) as the proposed persistence
  and migration path, subject to dependency review and application tests.
- Use a same-origin `/api/` browser path and evaluate a Next.js rewrite for local
  routing. The [Next.js backend guide](https://nextjs.org/docs/app/guides/backend-for-frontend)
  describes rewrites and route handlers; the API remains responsible for
  authorization, and session, request-forgery, cookie, and proxy controls require
  separate review and integration tests.
- Use the Next.js App Router for the frontend. Allow server rendering for public
  pages and client-side interaction for account workflows. Treat account-specific
  responses as private and prevent shared caching; verify the chosen server-side
  data access and session handling against the actual deployment boundary.
- Use NuGet package references with lock files for the backend and npm with a
  committed lockfile for the frontend. Verify locked installs, update coverage,
  and the selected patches and licenses when introducing the dependencies.
- Leave production routing, hosting, product data, external identity, and secret
  delivery to their respective project decisions.

Before acceptance, review these version lines, package managers, service and
browser boundaries, and the reasons for declining alternatives. Track exact
patches, lint configuration, deployment-specific choices, and application-level
verification in the implementation phases; accepting an architectural direction
does not imply those checks have passed. The proposed direction does not authorize
implementation.

## 5. Consequences and Trade-offs

- **Expected benefits**: Separate services permit independent development while
  PostgreSQL-backed tests exercise the actual persistence behavior. Locked
  dependencies support repeatable installs, and same-origin routing simplifies
  the browser origin boundary.
- **Costs and risks to review**: Two services and their toolchains need maintenance;
  PostgreSQL needs isolated test resources. Same-origin routing still requires
  request-forgery, cookie, proxy, and authorization controls.
- **Alternatives**: A coupled layout offers fewer service boundaries but reduces
  independent operation. Separate browser origins require additional cross-origin
  design; unit substitutes do not replace PostgreSQL integration tests.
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
