# ADR-0008: Account Authentication Implementation

[Docs](../README.md) > [ADR](README.md) > ADR-0008

* **Status**: Proposed
* **Date**: 2026-12-23
* **Authors**: Repository maintainers
* **Deciders**: Repository maintainers

## 1. Context and Problem Statement

The application needs a single, reviewable owner for each local account and
factor flow, with consistent session, account-state, authorization, and abuse
controls. The [identity proposal](0006-identity-and-authorization.md) describes
account boundaries; the [security proposal](0007-account-security-and-mfa.md)
describes policy targets. Both remain Proposed. This record evaluates how an
implementation could meet them without selecting packages, routes, or providers.

External identity providers, automatic account linking, and production mail
providers remain adopter choices. The [roadmap](../roadmap/README.md) tracks the
required behaviors and verification before account routes are enabled.

## 2. Decision Drivers

- Provide one approved path for each account action without bypass routes.
- Preserve email-first registration, verified-address and account-state rules,
  role eligibility, session revocation, and generic public responses.
- Meet MFA, factor storage, recovery, and confirmation targets across workers.
- Enforce shared action limits and a separate persistent authenticator failure ceiling.
- Trust client-address headers only from explicitly configured proxies.
- Review package support, licenses, advisories, upgrade risk, and integration tests.

## 3. Considered Options

### Account-Flow Ownership

| Option | Use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| ASP.NET Core Identity primitives with a curated application API | Framework account capabilities combined with project-specific flows | Can reuse framework identity integration while giving each public route an explicit owner | Requires proving custom flows and every exposed framework capability meet account, session, MFA, and recovery targets. |
| Project-owned account flows using lower-level framework primitives | Requirements not met by a suitable account package | Direct control over routes and lifecycle | The project owns credential, token, recovery, session, and security regression work. |
| An external identity platform | Projects with an existing provider and operational support | May delegate authentication and factor management | Adds provider and availability dependencies and needs a reviewed mapping to local account and authorization requirements. |

Options can combine maintained primitives with project-owned endpoints; identify
one owner and one public path per action. Microsoft documents that the
[Identity API endpoint set](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/identity-api-authorization?view=aspnetcore-10.0)
includes a registration endpoint accepting email and password. The email-first
target in the roadmap instead defers the first password until the recipient uses a
setup link. Any candidate must demonstrate how its exposed routes satisfy that
target without leaving an alternate registration or credential-attachment path.

### Factor and Recovery Integration

| Option | Use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| Framework or library factor capabilities with reviewed application integration | A maintained implementation supports the required flows | Can reduce protocol and factor integration work | Verify factor storage, allowed routes, recovery behavior, and upgrades against the policy; defaults are not proof of compliance. |
| Project-owned factor and recovery integration using maintained primitives | Existing capabilities do not meet required storage or lifecycle behavior | Can support explicit boundaries and testable persistence | Adds security-sensitive integration and ongoing review; avoid overlapping factor owners. |
| External factor service | An existing provider supplies the required assurance | Delegates parts of factor operation | Requires provider integration, availability and recovery planning, and local eligibility checks. |

Microsoft documents [Identity passkey support](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/passkeys?view=aspnetcore-10.0)
for authentication scenarios and states that its built-in flow treats passkeys
as a primary factor rather than providing second-factor support. The roadmap
requires passkeys as a second factor and for sensitive-action confirmation. A
framework capability alone therefore does not establish the required flow.

Evaluate whether a carefully scoped integration around supported framework
capabilities can meet those requirements, or whether a maintained WebAuthn
library is needed alongside the account system. For example,
[`Fido2`](https://github.com/passwordless-lib/fido2-net-lib) is a candidate for
review, not a selected dependency. Compare ownership, maintenance, package
licenses, transitive advisories, support, and how each integration binds a
verified assertion to the correct pending sign-in or sensitive action. Review
the library's [published advisory history](https://github.com/passwordless-lib/fido2-net-lib/security/advisories)
and selected version before use; a clean point-in-time audit is not a security
guarantee.

Whichever approach is proposed, demonstrate user verification and protected,
single-use challenge state. Test the correct account and pending session, origin
and relying-party validation, expiry, replay, cancellation, and concurrent
completion. Verify that no assertion can complete a different account's flow or
grant an unrelated action. Do not expose passwordless or
other alternate sign-in paths unless a reviewed decision changes the baseline.
Prove that TOTP storage, key rotation, hash-only recovery codes, single-use
consumption, and independent recovery meet the security decision before use.

Microsoft also documents that resetting the shared authenticator key through the
[default Identity API](https://learn.microsoft.com/en-us/aspnet/core/security/authentication/identity-api-authorization?view=aspnetcore-10.0#reset-the-shared-key)
disables the two-factor requirement until it is re-enabled. Review and test any
exposed management route against the last-required-factor and recovery rules
before enabling it; do not assume the default endpoint meets those rules.

### Abuse-Control Ownership

| Option | Use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| PostgreSQL-backed application limits | Multiple API workers share the existing application database | Avoids a separate service and can enforce shared account and address limits | Requires atomic updates, expiry and cleanup, load testing, and a defined database failure policy. |
| `Valkey` or Redis-backed application limits | A deployment needs a separate shared store for transient limit state | Supports shared counters and expiration without adding the same workload to PostgreSQL | Adds a service and operational dependency; evaluate client support, licensing, eviction, state loss, and failure behavior. |
| Gateway controls plus application account limits | A deployment has an identity-aware edge | Can limit traffic before it reaches the application | Address-based edge controls do not replace account-key limits or a persistent authenticator failure ceiling. |
| In-process controls only | A single-process development environment | Simple local setup | State may not be shared or survive restarts; it cannot by itself demonstrate the multi-worker and persistent targets. |

These approaches can be combined. Evaluate the
[ASP.NET Core rate-limiting middleware](https://learn.microsoft.com/en-us/aspnet/core/performance/rate-limit?view=aspnetcore-10.0)
alongside any shared-state implementation. Demonstrate behavior across workers
and during state-store failures; do not assume a time-window limiter enforces
the separate consecutive authenticator failure ceiling. The
[distributed cache abstraction](https://learn.microsoft.com/en-us/aspnet/core/performance/caching/distributed?view=aspnetcore-10.0)
alone does not establish atomic rate-limit updates.

### Trusted Client Addresses

Review configured proxy peers and forwarded-header handling for the intended
deployment boundary. The target is to select the nearest untrusted address from
the right of the forwarded chain after trusted peers, and to prevent direct
clients from choosing their own limit key. Test multiple proxy hops, malformed
input, direct requests, and absent configuration. Microsoft's
[proxy configuration guidance](https://learn.microsoft.com/en-us/aspnet/core/host-and-deploy/proxy-load-balancer?view=aspnetcore-10.0)
describes trusted proxy configuration; deployment configuration and tests must
establish the actual trust boundary.

### Flow and Route Inventory

Before approving an implementation, assign ownership and verification for each
of the following. A package capability is not automatically an approved route.

| Flow | Proposed owner and review target |
| :--- | :--- |
| Registration and verification | Application-owned email-first setup with generic responses, expiring single-use links, no existing-account overwrite, and safe concurrent completion. |
| Sign-in and sign-out | Curated application routes using reviewed Identity capabilities; enforce account and role eligibility, MFA gating, session limits, and revocation. |
| Password reset and account claim | Curated application routes with generic responses; reset only for eligible local credentials and use a separate time-limited claim for explicitly claimable accounts. |
| Personal confirmation and grants | Application-owned single-use personal confirmation and a bounded session-scoped grant window with current authorization checks. |
| Factor enrollment and removal | Curated application routes with restricted enrollment where required, recent confirmation, last-factor safeguards, and affected-session revocation. |
| Recovery codes and total factor loss | Application-owned hash-only single-use codes, failure limits, replacement and notification, and independently verified recovery. |
| Mail and public responses | Application delivery boundary with local test capture, generic account responses, and isolated test resources. |

## 4. Decision Outcome

**Pending.** For review, the proposed direction is:

- Use ASP.NET Core Identity capabilities where they meet the account contract,
  behind a curated application API. The application owns email-first setup,
  explicit account-state and role eligibility, management authorization, and the
  public route inventory. Do not expose an overlapping default registration or
  factor-management path that bypasses those controls.
- Use `Fido2` as the proposed WebAuthn library alongside Identity for second-factor
  and confirmation ceremonies, subject to dependency review and application
  integration tests. Keep password sign-in, pending MFA, challenge
  ownership, and completed sessions distinct. The temporary probes support
  further evaluation but do not establish a production-ready integration.
- Use PostgreSQL as the proposed shared state for account-action limits, avoiding
  a separate service in the initial baseline. Verify atomic updates, expiration,
  cleanup, concurrent requests across workers, and database load in the actual
  application. Define safe behavior for unavailable or lost state; do not fall
  back to per-process limits. Reconsider a separate shared store if the database
  cannot meet the requirements. Maintain the separate persistent per-authenticator
  failure ceiling independently of these time-window limits.
- When shared limit state is unavailable or known to be lost, deny the affected
  account actions with a retry response until the limits can be enforced safely.
  Keep liveness independent of that state. During implementation, define how state
  loss is detected and when enforcement can resume; test both conditions.
- Evaluate a server-side authentication ticket store with same-origin cookies,
  explicit request-forgery protection, idle and overall limits, and revocation.
  Configure trusted proxy peers explicitly and verify client-address handling.
- Provide isolated captured mail for tests and a configurable delivery boundary
  for local and deployed use. A production provider, its identity, and its
  credentials remain deployment choices.

Before acceptance, review the proposed component and flow ownership, shared-state
failure behavior, declined alternatives, and any changes to the roadmap targets.
Complete exact package and dependency review when adding the components, and
verify the actual route inventory and security boundaries as they are built.
This proposal does not authorize implementation.

## 5. Consequences and Trade-offs

- **Expected benefits**: Framework capabilities can support a curated API while
  application-owned flows enforce the required lifecycle. PostgreSQL-backed limits
  can share state across workers without introducing another baseline service.
- **Costs and risks to review**: Curated routes and factor integration add
  security-sensitive maintenance. Shared limits add database load and require
  atomic operations, cleanup, and safe failure behavior.
- **Alternatives**: Default Identity routes need changes to meet the email-first
  and factor rules. A separate shared store adds operations but may be warranted
  if PostgreSQL cannot meet the measured requirements.
- **Reconsideration triggers**: A bypass, an unsupported integration, failure to
  meet recovery or concurrency requirements, or a changed client boundary.

## 6. Implementation and Verification

Repository maintainers must approve the decision and complete the
[dependency review](../standards/dependencies.md) before introducing selected
packages. Assess candidate versions, licenses, transitive dependencies, advisories,
support windows, and maintenance. Record feasibility evidence separately from
finished application tests; this proposal does not claim any candidate meets the
targets.

The [roadmap](../roadmap/README.md) tracks PostgreSQL-backed and multi-worker
verification, route inventory and bypass checks, proxy trust, factor and key
handling, recovery, session behavior, and automated browser journeys. Test both
successful paths and denial, expiry, concurrency, and service-failure cases.

## Related Documents

- [Architecture Decision Records (ADRs) index](README.md) - Decision history.
- [Identity and authorization](0006-identity-and-authorization.md) - Account and management boundaries.
- [Account security and MFA](0007-account-security-and-mfa.md) - Proposed security policy.
- [Secret management](0002-secret-management.md) - Pending secret-delivery decision.
- [Roadmap](../roadmap/README.md) - Application outcomes and delivery progress.
