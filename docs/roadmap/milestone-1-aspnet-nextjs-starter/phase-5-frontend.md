# Phase 5: Build the Frontend Baseline

[Docs](../../README.md) > [Roadmap](../README.md) > [Milestone 1](README.md) > Phase 5

## Goal and Prerequisites

**Goal:** A Next.js React TypeScript application provides equivalent user and administrator workflows and automated browser journeys.

**Prerequisites:** [Phase 4](phase-4-identity-authorization.md) supplies protected API behavior; [Phase 2](phase-2-stack-decisions.md) defines the browser boundary.
The accepted application-baseline, identity, account-security, and
authentication-implementation decisions govern the dependent frontend flows.

## Development Checklist

### Application foundation

- [ ] Create the Next.js React TypeScript app using the approved frontend and API boundaries.
- [ ] Add application navigation, accessible layout, loading states, errors, and session handling.
- [ ] Use the App Router for public and account pages; prevent shared caching of
  account-specific responses and verify server-side data access and session handling.
- [ ] Add typed API access and request-forgery handling consistent with the approved design.
- [ ] Add locked-install, lint, type, unit or component test, and production-build commands.
- [ ] Review frontend lint rule coverage, including Next.js, TypeScript, React
  Hooks, JSX accessibility, and imports. Verify the selected supported dependency
  tree and any additional checks; document coverage and remaining limits.

### User and administrator workflows

- [ ] Add registration, verification, verification resend, sign-in, and sign-out screens.
- [ ] Use email-first registration and sign-in; confirm new passwords and explain
  the difference between voluntary deactivation and administrator suspension.
- [ ] Let the email recipient choose the first password in a separate browser;
  show the signed-out completion state and expired or reused setup-link errors.
- [ ] Add password recovery, account claim, deactivation, and verified reactivation screens.
- [ ] Add profile, email, and password management with required reauthentication.
- [ ] Add authenticator, passkey, recovery-code, and security-method management flows.
- [ ] Support first-time authenticator enrollment for an account restricted pending
  MFA, authentication challenges, security-method listing, and recovery-code generation.
- [ ] Allow an existing passkey to confirm sign-in, personal changes, factor
  enrollment or removal, recovery-code generation, and administrator grant changes.
- [ ] Allow a user to add or remove an authenticator or passkey after fresh
  verification, subject to required-factor and last-factor safeguards.
- [ ] Display passkey names and offer only usable confirmation methods, accounting
  for disabled factors and locked or exhausted recovery codes.
- [ ] Explain disabled methods and recovery, encourage saving recovery codes or
  adding another factor, and notify the account owner of factor additions and removals.
- [ ] Add account listing, invitations, username changes, suspension, and restoration.
- [ ] Navigate all pages of account, role, and permission lists while preserving
  access filtering and showing empty, loading, and error states.
- [ ] List and create roles, assign roles to accounts, show role permissions, and
  edit role names and MFA requirements with stale-data checks.
- [ ] Delete eligible roles with confirmation and protected-role and stale-data
  checks; assign role permissions with session authorization.
- [ ] Grant or remove another account's superuser status with explicit confirmation,
  session authorization, and stale-data checks.
- [ ] Manage direct user permissions and distinguish them from inherited role permissions.
- [ ] Show appropriate expired-session, insufficient-access, validation, and failure states.
- [ ] Verify keyboard access, labels, focus behavior, and responsive presentation for each flow.

### Automated journeys

- [ ] Set up a repeatable browser test environment with isolated accounts, database, and test mail.
- [ ] Automate registration, email verification, sign-in, sign-out, and session expiration.
- [ ] Request registration in one browser and complete the emailed setup link in
  another; verify that completion leaves both browsers signed out.
- [ ] Test verification resend, expired or reused links, duplicate registration,
  invalid sign-in, and session revocation with isolated accounts and captured mail.
- [ ] Automate recovery, account claim, profile changes, deactivation, and reactivation.
- [ ] Verify claim eligibility, passwordless accounts that cannot be claimed,
  confirmation expiry, and administrator suspension and restoration.
- [ ] Automate MFA enrollment, challenge, recovery codes, and factor management.
- [ ] Verify required first-factor enrollment, password-only optional access,
  last-required-factor denial, recovery-code single use, and factor notifications.
- [ ] Automate supported passkey flows with a test authenticator and document limitations.
- [ ] Exercise passkey sign-in and confirmation for personal and administrator
  changes; verify rejected or cancelled confirmation leaves the action unchanged.
- [ ] Automate administrator account, role, and grant changes and ordinary-user access denials.
- [ ] Exercise delegated invitations and username changes, denied protected
  targets, and navigation across multiple pages of management results.
- [ ] Verify role creation, edits, deletion, assignment, role and direct permissions,
  superuser changes, stale-data conflicts, and access changes in an existing session.
- [ ] Verify grant authorization expires and can be renewed without authorizing
  a separate session; verify personal confirmation cannot be reused.
- [ ] Verify denied, expired, and error paths as well as successful journeys.
- [ ] Verify personal and administrator actions remain unchanged after cancelled
  or denied confirmations, and that factor changes notify the account owner.
- [ ] Run journeys as flows are delivered; record their local and hosted commands and results.

## Review Checklist

- [ ] Trace each required outcome to implementation, tests, or a reviewed
  decision; record any approved deviations and verification limits.
- [ ] Run applicable checks and review the results.
- [ ] Confirm documentation and decisions match the delivered work.
- [ ] Review the phase outcome against its goal and prerequisites.

## Exit Criteria

- [ ] Users and authorized administrators can complete the delivered workflows, and automated journeys verify the integrated paths.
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
