# ADR-0006: Identity and Authorization

[Docs](../README.md) > [ADR](README.md) > ADR-0006

* **Status**: Proposed
* **Date**: 2026-12-23
* **Authors**: Repository maintainers
* **Deciders**: Repository maintainers

## 1. Context and Problem Statement

The application needs local accounts, self-service account management, and
protected user and access-grant administration. The API must enforce access
without choosing an adopter's product roles, tenant model, or external identity
provider. This record evaluates the account and authorization boundaries;
authentication implementation, factor security, and secret delivery require
separate decisions.

The [roadmap](../roadmap/README.md) records the required behaviors and baseline
targets. They are inputs to this review, not an accepted implementation choice.

## 2. Decision Drivers

- Establish an extensible account identifier and model before the first migration.
- Verify address ownership and make account recovery and state changes explicit.
- Enforce authorization in the API, including list filtering and protected fields.
- Protect administrators, grants, and the last eligible privileged account.
- Support role-derived and direct permissions and a small attribute-policy example.
- Preserve room for future identity sources without silently linking accounts.
- Exercise successful, denied, stale-session, recovery, and concurrency paths.

## 3. Considered Options

### Account Model and Identifiers

| Option | Use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| Project-owned account model integrated with framework identity capabilities | A reusable baseline that controls its identity contract | Can establish a stable UUID, account states, and explicit fields before the first migration | Requires review of framework integration, migrations, bootstrap, and all protected paths. |
| Framework-provided default model with limited customization | A project whose identity needs match the framework defaults | May reduce initial integration work | Defaults must be assessed against UUID, email, state, and future extension requirements; later changes can require data migrations. |
| External identity service as the sole account model | A project already dependent on an identity platform | Delegates part of authentication and account lifecycle | Adds a provider dependency and may not satisfy local account, administration, or authorization requirements. |

Evaluate the project-owned model against the baseline targets: a UUID account
key, email login with database-enforced case-insensitive uniqueness, an optional
unique username, and no mandatory product profile fields. Compare non-null
addresses consistently across registration, sign-in, recovery, and changes;
preserve the address for display and delivery without assuming provider-specific
alias rules. A future provider-only account must not gain a local credential or
be linked solely because an email address matches. The schema's treatment of
accounts without local email requires an explicit decision and tests.

### Account States and Lifecycle

Evaluate explicit pending-verification, active, self-deactivated, and suspended
states alongside an independent email-verification timestamp. A derived access
flag must not become a second independently writable source of account state.
Review local sign-in eligibility, role assignment, verified address changes,
claimable accounts, and the development-only first-administrator override.
Recovery and self-service reactivation must not remove an administrator suspension.

| Registration approach | Use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| Email-first setup | Address ownership is established before the first password is chosen | The recipient can complete setup on another device without inheriting a password chosen by the requester | Requires bounded, single-use setup links, generic responses, abuse controls, and concurrency verification. |
| Password before address verification | A registration flow collecting credentials in one step | Can fit some existing account packages | Must address who chose the password, cross-device verification, and protection against account overwrite. |

The roadmap identifies email-first setup as the review target: a one-hour,
single-use link, no account or password until completion, verified account and
default role on completion, and a signed-out result. Store only a hash of the
setup token, serialize completion, and remove expired registration requests on
later new-address requests. A link visit alone must not complete setup. Review
legacy and explicitly claimable accounts separately; normal registration must
not overwrite an existing account. Account deletion and retention remain adopter choices.

### Authorization and Management

| Option | Use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| Framework identity and authorization primitives with project-owned policy | Role and permission checks plus a small attribute rule | Can reuse maintained primitives while keeping policy close to protected API operations | Requires explicit account-state checks, filtered lists, grant controls, and tests on every relevant path. |
| Fully custom role and policy subsystem | A product with specific policy behavior | Full control of representation and behavior | More security-sensitive code, migrations, administration, and maintenance. |
| External policy or identity platform | Multiple services or an existing organization platform | Can centralize some identity and policy operations | Adds an operational dependency and does not remove the need to define application authorization. |

The review must specify enabled role assignments, direct and inherited
permissions, default-role provisioning, and a deny-by-default account-attribute
policy. Evaluate list, detail, create, update, delete, and state-transition paths;
frontend visibility cannot grant access. Keep sample roles permission-free and
separate from adopter-defined product roles.

### Management Boundaries

| Actor | Baseline target | Boundary to verify |
| :--- | :--- | :--- |
| Public visitor | Request registration or recovery | Cannot choose protected state, roles, or permissions or enumerate accounts. |
| Account owner | Manage permitted personal fields and self-service lifecycle actions | Cannot modify grants, protected verification state, or an administrator suspension. |
| Delegated account manager | List, suspend, and restore ordinary accounts when authorized | Cannot manage privileged users or other managers, alter grants, set passwords directly, or change verified addresses without owner proof. |
| Active superuser | Manage accounts, roles, and grants through protected actions | Cannot remove or disable the last eligible administrator; grant changes require session-scoped authorization. |

The API remains authoritative for all actors. Review actor attribution, stale
data, changes affecting existing sessions, and protection against self-lockout.
The roadmap review target separates single-use personal confirmations from a
configurable, session-scoped one-hour grant authorization window. The security
decision must define its implementation and interaction with session expiry.

## 4. Decision Outcome

**Pending.** For review, the proposed direction is:

- Own the account model and first migration in the application, with a UUID
  identifier independent of email or username. Use email as the local login,
  preserve its display form, and enforce case-insensitive uniqueness for non-null
  addresses in PostgreSQL. Keep username optional and unique; it is not an
  additional baseline sign-in identifier.
- Permit a null email for a future provider-only account, but require a verified
  address for local recovery and for local sign-in, apart from the development-only
  sign-in override described below. An account without a local password cannot
  use ordinary password recovery or attach a credential unless it is explicitly
  claimable. External identity integration remains outside this decision.
- Store explicit account state and verification time. Require both active state
  and an enabled role assignment for protected access. Recheck eligibility for
  existing sessions and revoke or deny sessions when relevant authority changes.
- Assign the configured default role when creating a local account in the same
  transaction. Enforce uniqueness for each account and role assignment and at
  most one default role at the database boundary; provisioning must establish
  exactly one default before account creation. Keep role membership and its
  enabled state explicit.
- Support role-derived and direct permissions, plus an API-side account-attribute
  policy. An eligible superuser manages grants; an eligible delegated manager
  can manage ordinary accounts only. Apply the same target boundary to lists,
  details, and mutations, and recheck a target before changing it. Preserve the
  last eligible administrator and attribute grant changes to their actor.
- Represent permissions with stable application-owned keys, role-to-permission
  grants, and direct account-to-permission grants. Enforce grant uniqueness in
  storage, distinguish direct from inherited permissions, and keep the attribute
  rule in backend policy code. The first migration and later grant migrations
  define the physical schema; product-specific permission keys remain adopter choices.
- Provide application-owned account management through protected API operations
  and the frontend. Public registration and self-service inputs cannot set
  privileged status, grants, verification markers, or protected state.

The lifecycle needs the following transitions and denial behavior:

| Starting state or request | Proposed behavior |
| :--- | :--- |
| Public registration | An email-first request creates no account or password until the recipient completes a valid setup link; completion creates a verified account with the default role and leaves the recipient signed out. |
| Existing or unknown address | Return generic public registration and recovery responses. Notify existing accounts on registration; do not send a reset message for an unknown address. |
| Claimable account | An administrator-created claimable account receives an expiring setup link; ordinary password recovery requires a verified address and a usable password. |
| Legacy pending account with a password | Require fresh email verification and a replacement password; elevated or factor-enrolled accounts require administrator assistance. |
| Pending verification | An eligible local account becomes active only after address verification, except for an explicitly approved development-only bootstrap override that does not mark the address verified. |
| Active account | The owner may voluntarily deactivate through a confirmed action; an authorized administrator may suspend it. |
| Self-deactivated account | Verified self-service reactivation may restore an eligible account. |
| Suspended account | Only an authorized administrator may restore it; unverified local accounts return to pending and eligible verified accounts return to active. Password recovery and self-service reactivation do not clear suspension. |

Before acceptance, review the account contract, permission representation,
management boundaries, and declined alternatives; approve any changes to the
roadmap targets. Implement and verify framework integration and physical database
constraints in Phases 3 and 4. This proposal does not authorize implementation.

## 5. Consequences and Trade-offs

- **Expected benefits**: A stable account identifier and explicit state support
  future extension, while application-owned policy keeps authorization enforceable
  at the API boundary and protects management operations.
- **Costs and risks to review**: The application owns migrations, account-state
  transitions, grant policy, and recovery. Framework integration and every exposed
  management path need security and concurrency verification.
- **Alternatives**: Framework defaults alone may not satisfy the account and
  lifecycle requirements; an external identity service adds a dependency and
  does not remove the need for application authorization.
- **Reconsideration triggers**: New identity sources, tenancy requirements,
  external clients, or policy requirements that exceed the baseline.

## 6. Implementation and Verification

Repository maintainers must review and approve the decision before dependent
implementation. The [roadmap](../roadmap/README.md) tracks the account model,
API and frontend workflows, and their verification. Review the first migration,
bootstrap, case-insensitive uniqueness, lifecycle and recovery, role and
attribute allow and deny paths, list filtering, grant boundaries, and changes to
existing sessions. Verify cross-browser setup, expired and reused links, and
concurrent completion and confirmation. Record implementation evidence as work
is delivered; the Proposed status does not authorize selecting a package.

## Related Documents

- [Architecture Decision Records (ADRs) index](README.md) - Decision history.
- [Application baseline](0005-aspnet-nextjs-application-baseline.md) - Runtime and service boundaries.
- [Secret management](0002-secret-management.md) - Pending secret-delivery decision.
- [Roadmap](../roadmap/README.md) - Application outcomes and delivery progress.
