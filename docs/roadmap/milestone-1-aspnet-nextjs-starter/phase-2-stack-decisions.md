# Phase 2: Record Stack Decisions

[Docs](../../README.md) > [Roadmap](../README.md) > [Milestone 1](README.md) > Phase 2

## Goal and Prerequisites

**Goal:** Approve the application and operational choices needed to build this starter.

**Prerequisites:** [Phase 1](phase-1-starter-identity.md) reviews the starter
identity, adoption path, and milestone requirements. Follow the
[ADR standard](../../standards/architecture-decisions.md) and
[dependency standard](../../standards/dependencies.md).

## Development Checklist

### Requirements and application architecture

- [x] Review the milestone's user, administrator, security, operations, and
  adoption requirements; map each to a phase and verification task.
- [x] Identify missing or conflicting requirements and resolve them before selecting implementations.
- [x] Review supported .NET, ASP.NET Core, Node.js, Next.js, React, and TypeScript versions
  and support windows; document selected versions and update policy.
- [x] Decide the service layout, frontend rendering boundaries, and independent deployment boundaries.
- [x] Decide PostgreSQL access, schema migration, local setup, and test database strategy.
- [x] Decide package managers, dependency resolution files, update coverage, and license review.
- [x] Decide browser-to-API routing, origin, session, and request-forgery protection boundaries.

### Identity, authorization, and operations

- [x] Draft a Proposed application-baseline ADR covering supported runtimes,
  service boundaries, PostgreSQL, dependencies, browser-to-API access, and local setup.
- [x] Draft a Proposed identity and authorization ADR covering the account model,
  account states, role and permission model, attribute policy, and management boundaries.
- [x] Draft a Proposed account-security ADR covering password policy, sessions,
  reauthentication, MFA, recovery, audit, and the baseline targets in Phase 4.
- [x] Draft a Proposed authentication-implementation ADR covering package and
  route ownership, shared limits, trusted proxies, factor storage, and recovery.
- [x] Decide the account model and initial migration needed to provide the account
  identifiers and administrator bootstrap specified in Phase 3.
- [x] Specify account states, role assignments, permission grants, and the attribute-policy example.
- [x] Specify registration, verification, account claim, sign-in, sign-out, and recovery contracts.
- [x] Specify session lifetime, revocation, reauthentication, lockouts, and request limits.
- [x] Specify MFA requirements, authenticator enrollment, passkeys, recovery, and audit events.
- [x] Review the passkey integration direction and feasibility evidence against
  the required account, session, challenge, and recovery boundaries. Review the
  actual dependency and verify the application integration in Phase 4.
- [x] Specify administrator delegation, grant boundaries, self-lockout, and last-administrator safeguards.
- [x] Review [ADR-0002](../../adr/0002-secret-management.md); record and approve secret-delivery
  requirements and the selected approach before implementing one.
- [x] Decide test mail delivery, production mail integration boundary, and local test isolation.
- [x] Record choices left to adopters, including product roles, tenancy, external identity,
  hosting, production infrastructure, and release versioning.
- [x] Record decisions and consequences in ADRs, update their index, and obtain approval.
- [x] Review the account and security baseline targets with the decision owner;
  document and approve any deviation before changing dependent phase requirements.
- [x] Review each later phase against the accepted decisions and break down any unresolved task
  before marking its prerequisites complete.

## Review Checklist

- [x] Trace each required outcome to implementation, tests, or a reviewed
  decision; record any approved deviations and verification limits.
- [x] Run applicable checks and review the results.
- [x] Confirm documentation and decisions match the delivered work.
- [x] Review the phase outcome against its goal and prerequisites.

## Exit Criteria

- [x] Required decisions are approved and unresolved adopter choices are explicit.
- [x] The application, identity, account-security, and authentication ADRs are
  registered and accepted, and ADR-0002 has an approved outcome before the
  implementation that depends on each decision begins.
- [x] Link evidence that the result was reviewed and delivered.

## Progress and Evidence

See the [roadmap schedule](../README.md#schedule) for status and dates. Record
reviewed changes, blockers, and verification evidence here as work proceeds. The
application-baseline decision is [ADR-0005](../../adr/0005-aspnet-nextjs-application-baseline.md),
the identity decision is [ADR-0006](../../adr/0006-identity-and-authorization.md),
the account-security decision is [ADR-0007](../../adr/0007-account-security-and-mfa.md),
and the authentication implementation decision is
[ADR-0008](../../adr/0008-account-authentication-implementation.md).
The maintainer approved these outcomes and [ADR-0002](../../adr/0002-secret-management.md)
on 2026-12-25. Implementation and application-level verification remain open.

### Decision Handoff

| Decision | Implementation and verification handoff |
| :--- | :--- |
| [Secret management](../../adr/0002-secret-management.md) | Implement the local, CI, and deployment boundaries and verify the key ring in Phase 3. |
| [Application baseline](../../adr/0005-aspnet-nextjs-application-baseline.md) | Implement the runtime, service, database, and browser boundaries; review dependencies and lint coverage during delivery. |
| [Identity and authorization](../../adr/0006-identity-and-authorization.md) | Implement the account, lifecycle, permission, and management boundaries in Phases 3 and 4. |
| [Account security and MFA](../../adr/0007-account-security-and-mfa.md) | Implement and test security, session, factor, and recovery policies in Phase 4. |
| [Authentication implementation](../../adr/0008-account-authentication-implementation.md) | Implement and verify curated flows, shared limits, proxy trust, and mail boundaries in Phase 4. |

Reconcile the later phase checklists with the accepted outcomes, record any
approved deviations, and complete the phase review and handoff. Exact package patches,
deployment-specific configuration, and application integration tests belong in
the implementation phases; their completion is not a prerequisite to reviewing
the architectural decisions. Keep their phase tasks open until verified.

### Milestone Outcome Trace

This trace points to the work and verification checklists. It does not establish
that application implementation or verification is complete.

| Required outcome | Implementation and verification |
| :--- | :--- |
| Independently run the API with PostgreSQL and an initial administrator | [Phase 3](phase-3-backend.md#development-checklist) creates and migrates the database, provisions baseline access, and tests the API and persistence. |
| Deliver account lifecycle and protected API access | [Phase 4](phase-4-identity-authorization.md#development-checklist) implements and tests lifecycle, sessions, authorization, and denied paths. |
| Deliver MFA, recovery, and security controls | [Phase 4](phase-4-identity-authorization.md#authentication-assurance) implements the approved factors and recovery boundaries and tests their failure and concurrency cases. |
| Support user and administrator workflows | [Phase 5](phase-5-frontend.md#user-and-administrator-workflows) implements the screens; its automated journeys exercise successful, denied, expired, and error paths. |
| Run local and hosted checks and maintain dependencies | [Phase 6](phase-6-integration.md#automated-checks-and-dependency-maintenance) covers backend, frontend, journeys, update coverage, and required checks. |
| Operate and configure the application | [Phase 3](phase-3-backend.md#configuration-and-verification) verifies configuration and secret delivery; [Phase 6](phase-6-integration.md#operations-and-documentation) documents setup, migrations, and operational boundaries. |
| Initialize and run an independent adopted project | [Phase 7](phase-7-adoption.md#development-checklist) resets retained materials, tests initialization, and rehearses application setup and journeys in a clean copy. |

An isolated ASP.NET Core template restored and built using a temporary .NET 10 SDK.
This is a basic framework probe, not an application or database integration test.
An existing development environment has reachable PostgreSQL, OpenBao, and `Valkey`
services. A local, read-only PostgreSQL version query reported 18.7; the OpenBao
service reported active. A name-based PostgreSQL check found no database or role
containing `aspnet` or `nextjs`; it does not rule out resources with other names.
Project-specific database access, secret paths and policies, and any shared-cache
isolation remain unverified. Establish scoped resources for this project before
using shared services; do not assume another application owns suitable resources.
Manager authentication and delivery, PostgreSQL access from the application, and
the combined frontend and backend toolchain still need feasibility and dependency
review.

OpenBao documentation describes agent auto-auth through AppRole and allows
template-only agents to omit a token sink. AppRole still requires an authorized
bootstrap path and a plan for reauthentication. Documentation review alone does
not verify manager configuration, scoped access, agent rendering, or rotation;
those remain open for the local reference integration.

A disposable Linux container ran OpenBao 2.7.4 in development mode with a
separate in-memory server and synthetic values. A test AppRole token could read
its permitted path and was denied a different path. An agent authenticated with
that role, rendered the permitted value to a file with mode `0600` without a
token sink, removed its bootstrap secret ID file after reading it, and refreshed
the file after the value changed. The container and its storage were removed.
This local-only probe did not verify TLS, developer onboarding, secure credential
issuance or reauthentication, application startup and reload, outage behavior,
database credential rotation, or the existing manager's configuration. The
delivery direction was subsequently accepted; the integration remains unverified.

An isolated .NET 10 project restored the candidate PostgreSQL Entity Framework
Core provider at version 10.0.3, generated table SQL, and created and read a row
in a disposable PostgreSQL 18.7 database using the local administrative account
with peer authentication. The database was removed after the probe. A separate
rollback-only probe used temporary tables to verify case-insensitive email
uniqueness, at most one default role, and unique account-role assignments. These
probes did not verify the project role, network authentication, secret delivery,
the application model, concurrent
requests, migrations, or an approved package set. Those checks remain open before
accepting the dependent decisions.

A separate disposable .NET 10 probe used the Entity Framework Core Data
Protection provider with PostgreSQL and a synthetic certificate. One process
protected a synthetic value, a second recovered it using the shared database,
certificate, and application name, and another application name could not
recover it. The stored key records contained `encryptedSecret` elements. The
temporary database and probe files were removed. This checks basic persistence
and certificate-protected key storage, not certificate provisioning, rotation,
backup, multi-host concurrency, application session behavior, or recovery after
key loss. It does not select the provider or secret-delivery approach.

A disposable Linux frontend probe built a minimal App Router page with Node
26.15.0, Next.js 16.5.3, React 19.3.0, and TypeScript 6.0.3. Type checking, lint,
and a clean npm install from the lockfile passed with lifecycle scripts disabled.
Node required the Linux
`libatomic` runtime. ESLint 9 was reported unsupported; ESLint 10 ran but npm
reported peer-dependency overrides for three lint plugins. Resolve the lint
dependency tree before selecting it. The probe did not exercise application
flows, browser journeys, API integration, or the complete dependency and license
review. The temporary container was removed. Node 26 also did not start on the
available older macOS environment; platform requirements remain part of the
runtime decision.

A separate disposable Linux probe used ESLint 10 with JavaScript, TypeScript,
React Hooks, and the Next.js plugin directly. Initial install and lockfile-based
`npm ci` passed with strict peer dependencies and lifecycle scripts disabled;
the minimal build, type check, and lint passed. An invalid fixture triggered the
TypeScript unused-variable, React Hooks ordering, and Next.js image rules. The
container was removed. This does not verify the full bundled Next.js rule set,
including JSX accessibility and import rules, or replace dependency, license,
and application-level review.

A follow-up disposable Linux probe added `eslint-plugin-react-a11y` 3.2.1,
`eslint-plugin-import-x` 4.20.4, and the TypeScript import resolver 4.4.6 to the
direct-plugin candidate. Strict-peer install and locked `npm ci` passed with
lifecycle scripts disabled. An invalid fixture triggered missing image text and
unresolved-import checks; a valid TypeScript path alias passed. The minimal build,
type check, and lint also passed, and the container was removed. These focused
examples do not establish equivalence with the full bundled rules or complete
dependency, license, security, accessibility, and application review.

A subsequent advisory check reported no known vulnerabilities in the temporary
NuGet tree for `Npgsql.EntityFrameworkCore.PostgreSQL` 10.0.3 or in the Linux
frontend candidate's installed npm tree at the time of the checks. The npm
inventory included `@img/sharp-libvips-linux-x64` 1.3.5, with
`LGPL-3.0-or-later` license metadata, through the optional `sharp` dependency,
and `caniuse-lite`, with `CC-BY-4.0` metadata. Review the relevant
license terms against the intended distribution before adopting the package set.
This inventory covers the installed Linux tree, not optional packages for every
platform or the final application dependencies; advisory results also change over
time. The temporary container was removed.

The documented ASP.NET Core Identity passkey flow treats passkeys as a primary
factor and does not provide built-in second-factor support. An isolated .NET 10
probe restored `Fido2` 4.3.3 and generated assertion options requesting user
verification. A NuGet advisory check of that temporary dependency tree reported
no known vulnerable packages from the configured source at the time of the probe.
That initial probe did not exercise a browser authenticator or verify assertions.
A subsequent disposable browser probe used a virtual authenticator to register a
credential and verify an assertion; a mismatched challenge and a replay were
rejected. An extended probe allowed at most one of two concurrent submissions and
rejected an assertion without user verification when verification was required.
A control accepted an unverified assertion only when verification was not required
by the disposable test. It used synthetic, caller-supplied session identifiers
and single-process in-memory state, not actual account authentication or a secure
session implementation. The temporary containers and uploaded probes were removed.

These checks do not establish MFA enforcement, real account or session binding,
challenge expiry, distributed concurrency, origin and relying-party rejection,
recovery, or a complete dependency and license review. Repeat and extend the
checks against the application when those boundaries exist. The library direction
was subsequently accepted; the application integration remains unverified; see
[ADR-0008](../../adr/0008-account-authentication-implementation.md).

### Completion Evidence

The [decision log](../../adr/README.md) records the approved outcomes; the
implementation phases above retain their delivery and verification tasks. The
maintainer reviewed the decisions and approved their outcomes on 2026-12-25.
The maintainer reviewed the updated requirements and trace. The
[delivery pull request](https://github.com/austinperrin/aspnet-nextjs-starter/pull/3)
remains in review; the phase stays in progress until it is merged.

## Related Documents

- [Milestone 1](README.md) - Outcome and phase order.
- [Roadmap index](../README.md) - Schedule and ownership.
- [Decision log](../../adr/README.md) - Approved and open choices.
