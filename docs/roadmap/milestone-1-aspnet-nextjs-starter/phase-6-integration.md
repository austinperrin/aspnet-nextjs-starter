# Phase 6: Integrate Checks and Operations

[Docs](../../README.md) > [Roadmap](../README.md) > [Milestone 1](README.md) > Phase 6

## Goal and Prerequisites

**Goal:** Local tooling, hosted CI, dependency maintenance, and runbooks cover the complete starter.

**Prerequisites:** [Phase 3](phase-3-backend.md), [Phase 4](phase-4-identity-authorization.md), and [Phase 5](phase-5-frontend.md) supply the application and its tests.
The accepted application-baseline, authentication, and secret-management
decisions define the runtime and operational boundaries to verify.

## Development Checklist

### Automated checks and dependency maintenance

- [ ] Add backend CI for restore, build, PostgreSQL migration, tests, and quality checks.
- [ ] Add frontend CI for locked install, lint, type checking, tests, and production build.
- [ ] Add browser journey CI with disposable services, test accounts, and captured mail.
- [ ] Verify concurrency or shared-service cases in CI where local defaults do not cover them.
- [ ] Run PostgreSQL-backed account and authorization tests and shared-limit
  concurrency tests; record which cases are not covered by the local command.
- [ ] Provide a documented local verification path for repository, backend, frontend, and journeys.
- [ ] Configure update coverage for the dependency ecosystems and reviewed tool artifacts.
- [ ] Verify at least one applicable update job or proposal and document any
  pinned artifacts not covered by automated dependency updates.
- [ ] Observe hosted check names and outcomes before adding them to branch requirements.
- [ ] Verify each required check blocks merging when absent or unsuccessful.

### Operations and documentation

- [ ] Document runtime prerequisites, clean installation, local service startup, and shutdown.
- [ ] Document PostgreSQL setup, migrations, baseline role provisioning, and recovery.
- [ ] Document approved secret delivery, mail capture, and production integration boundaries.
- [ ] Document initial administrator and default-role provisioning, MFA key
  delivery and rotation, trusted proxy configuration, and independent recovery.
- [ ] Document the controlled recovery procedure and security-event schema,
  including restricted case handling, operator responsibilities, redaction,
  access, retention, export, and verification after recovery.
- [ ] Document independent backend and frontend development and isolated test resources.
- [ ] Add local agent instructions only where component-specific rules are needed.
- [ ] Review initial migrations and seed operations for a clean adopter baseline.
- [ ] Verify documentation against a fresh checkout and record known limitations.

## Review Checklist

- [ ] Trace each required outcome to implementation, tests, or a reviewed
  decision; record any approved deviations and verification limits.
- [ ] Run applicable checks and review the results.
- [ ] Confirm documentation and decisions match the delivered work.
- [ ] Review the phase outcome against its goal and prerequisites.

## Exit Criteria

- [ ] A documented verification path covers the starter, and hosted checks pass for reviewed changes.
- [ ] Link evidence that the result was reviewed and delivered.

## Progress and Evidence

See the [roadmap schedule](../README.md#schedule) for status and dates. Record
reviewed changes, blockers, and verification evidence here as work proceeds.

### Completion Evidence

No completion evidence recorded yet.

## Related Documents

- [Milestone 1](README.md) - Outcome and phase order.
- [Roadmap index](../README.md) - Schedule and ownership.
- [Decision log](../../adr/README.md) - Approved and open choices.
