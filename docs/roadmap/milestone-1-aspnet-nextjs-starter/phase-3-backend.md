# Phase 3: Build the Backend Baseline

[Docs](../../README.md) > [Roadmap](../README.md) > [Milestone 1](README.md) > Phase 3

## Goal and Prerequisites

**Goal:** An ASP.NET Core API runs independently, uses PostgreSQL, and has repeatable backend checks.

**Prerequisites:** [Phase 2](phase-2-stack-decisions.md) approves the required runtime, data, dependency, and configuration decisions.
The application-baseline and identity ADRs, and the secret-management decision
for the selected runtime delivery path, must be accepted before their dependent
implementation begins.

## Development Checklist

### Project and persistence

- [x] Create the approved ASP.NET Core API structure and dependency resolution files.
- [x] Define and document backend domain ownership: identity owns accounts,
  authentication, and access grants; operational endpoints are separate from
  product domains. Give each model, migration, and business rule one owner, and
  use explicit boundaries for cross-domain operations.
- [x] Add a liveness endpoint that does not require a healthy identity service.
- [ ] Return a safe service-unavailable response for non-health API requests when
  PostgreSQL or the required default role is unavailable. Keep liveness available;
  test missing-role and database-failure paths as well as recovery after setup.
- [x] Create the account model and first migration using the approved identity decision.
- [ ] Use a UUID account identifier, an email login identifier with database-enforced
  case-insensitive uniqueness, an optional unique username, and no required
  product-specific profile fields.
- [ ] Permit a null email for future provider-only accounts while requiring a
  verified local email for recovery and sign-in, apart from an approved
  development-only sign-in override. Do not enable local credential attachment
  for an account solely because it has an email address.
- [ ] Require email verification by default. If a development bootstrap override
  is approved, restrict it to development mode and do not mark email as verified.
- [ ] Add PostgreSQL configuration, migration commands, and a disposable test database path.
- [ ] Provision project-scoped database access and isolated test resources for the
  approved development setup; do not reuse another application's credentials or data.
- [ ] Add a first-administrator bootstrap command that does not embed a credential.
- [ ] Prompt privately for the first administrator's credentials, validate them,
  and refuse creation if a superuser already exists or no default role is ready.
  Serialize concurrent bootstrap attempts and test that at most one succeeds.
- [x] Add required baseline role provisioning and separate optional example-role provisioning.
- [ ] Require exactly one default role and provide four permission-free example
  roles; do not assign product permissions through those examples.
- [ ] Enforce at most one default role and one assignment per account and role
  at the database boundary. Provision a default before account creation and
  create each local account and its enabled default assignment atomically.
- [ ] Provide Viewer, Contributor, Manager, and System Administrator as optional
  examples. When no default exists, provision Viewer as the default; repeat setup
  without changing existing roles or permissions. The System Administrator role
  alone must not grant superuser status. Example roles default to optional MFA.
- [ ] Verify clean database creation, migration, account creation, and bootstrap.

### Configuration and verification

- [ ] Implement approved runtime configuration and secret delivery after ADR approval.
- [ ] Verify missing configuration or inaccessible required secrets fail with clear errors.
- [ ] Verify isolated test values cannot be mistaken for production configuration.
- [ ] Verify a local secret-delivery path supplies the database credential and
  application protection material without tracked credentials; record the approved
  manager, access scope, and delivery boundary.
- [ ] Verify an authorized local identity can read only its intended secret,
  restart preserves required protection material, and missing access stops startup.
- [ ] Document and verify developer onboarding, scoped bootstrap authentication,
  reauthentication, revocation, and access removal for the local manager path.
- [ ] Verify the private runtime file is removed when the service stops and that
  missing access does not fall back to a default or project-local credential.
- [ ] If ASP.NET Core Data Protection is used, verify key-ring persistence,
  protection at rest, application isolation, and intended sharing across instances.
  Test restart and rotation without silently invalidating supported sessions.
- [ ] Document and test key-ring and certificate provisioning, backup, recovery,
  and retention of earlier protection keys during an approved rotation.
- [ ] Verify scoped manager access and denial, safe failure on missing values or
  manager outage, and fork-safe CI with isolated test values. If credentials can
  expire, test the approved renewal or connection-replacement behavior.
- [ ] Document and test rotation and an adopter's reviewed replacement path for
  the selected secret manager; use isolated values for CI.
- [ ] Add backend build, formatting or lint, and test commands using approved tools.
- [ ] Test the liveness endpoint and persistence behavior against PostgreSQL.
- [ ] Test duplicate email addresses with different capitalization, account
  creation, role provisioning, and privileged-account bootstrap on a fresh database.
- [ ] Document install, configuration, migration, startup, and backend verification.
- [ ] Review dependency licenses, security advisories, and update coverage.

## Review Checklist

- [ ] Trace each required outcome to implementation, tests, or a reviewed
  decision; record any approved deviations and verification limits.
- [ ] Run applicable checks and review the results.
- [ ] Confirm documentation and decisions match the delivered work.
- [ ] Review the phase outcome against its goal and prerequisites.

## Exit Criteria

- [ ] A clean checkout can migrate PostgreSQL, start the API, and pass backend checks.
- [ ] Link evidence that the result was reviewed and delivered.

## Progress and Evidence

See the [roadmap schedule](../README.md#schedule) for status and dates. Record
reviewed changes, blockers, and verification evidence here as work proceeds.
The initial API provides a liveness endpoint and a locked restore, build, and
loopback test path. An initial Identity model and migration include database
constraints for email, usernames, roles, assignments, and account state. A
disposable PostgreSQL check exercises the migration and those constraints.
Account creation and secret delivery remain to be completed and verified.

The role-provisioning service creates a default separately from the optional
examples. PostgreSQL checks cover concurrent calls, repeated setup, preservation
of existing defaults and role settings, and refusal to save unrelated pending
changes. Setup commands provide the default and optional example roles.

The account-provisioning service creates pending, passwordless claimable accounts
and their enabled default-role assignments in one transaction. PostgreSQL checks
cover missing defaults, duplicate identifiers, concurrent requests, and rollback
after an assignment failure. Authorization, invitation delivery, password-based
creation, and administrator bootstrap remain to be implemented.

A reusable data protection configuration stores certificate-protected keys in
PostgreSQL. Disposable database checks cover separate processes, application
isolation, and access to old and new protected payloads during certificate
replacement. The checks restore encrypted key records and verify them from fresh
processes. The API registers the configuration at startup. Manager certificate
delivery, full database backup and recovery, and user-session continuity remain
to be verified.

Password screening and Argon2id hashing components prepare the bootstrap path.
Synthetic checks cover screened and rejected choices, service failure, existing
Identity hashes, and the selected hashing parameters. Bootstrap, runtime wiring,
screening timeout and logging configuration, and end-to-end checks remain open.

The hashing implementation uses NetDevPack's ASP.NET Identity adapter 8.0.0,
`Sodium.Core` 1.4.1, and `libsodium` 1.0.22. Their package metadata lists MIT and
ISC licenses. The adapter targets .NET 10 and supports existing Identity hashes;
its wrapper has limited adoption, and `Sodium.Core` is in maintenance mode. The
native assets need verification on each supported platform, and hashing needs
bounded concurrency before public authentication is exposed. The selected
Argon2id settings use 32 MiB and four passes; benchmark them under the expected
authentication load before deployment.

The first-administrator provisioning service checks the password, serializes
concurrent attempts, and creates a pending, unverified superuser and enabled
default-role assignment together. Disposable PostgreSQL checks cover missing
roles, screening failure, concurrent attempts, and rollback. A private-input
setup command now runs migrations, role provisioning, and administrator creation
using a private runtime file. File ownership and directory protection checks,
project-specific agent access, and verification and sign-in remain open. The API loads
its database and certificate configuration from the same private file and keeps
liveness available when non-health API requests fail readiness.

An OpenBao Agent launcher authenticates with private AppRole files, renders a
private runtime file, supervises the child command, and removes its temporary
directory on normal or handled termination. An isolated TLS-enabled development
server test verifies scoped denial, agent delivery, API startup, and cleanup
using synthetic values. Project-specific manager access, onboarding, credential
renewal, rotation, and recovery remain to be established and verified.

The initial model uses ASP.NET Core Identity and Entity Framework Core 10.0.16,
the PostgreSQL provider 10.0.3, Data Protection Entity Framework Core 10.0.16,
and the matching pinned migration tool. Resolved
package metadata lists MIT and PostgreSQL licenses; the NuGet advisory check found
no known vulnerable packages in the restored project tree at the time of review.
Repeat dependency review and advisory checks when the package set changes.

### Completion Evidence

No completion evidence recorded yet.

## Related Documents

- [Milestone 1](README.md) - Outcome and phase order.
- [Roadmap index](../README.md) - Schedule and ownership.
- [Decision log](../../adr/README.md) - Approved and open choices.
