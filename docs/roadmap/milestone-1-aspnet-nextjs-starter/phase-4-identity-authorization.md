# Phase 4: Add Identity and Authorization

[Docs](../../README.md) > [Roadmap](../README.md) > [Milestone 1](README.md) > Phase 4

## Goal and Prerequisites

**Goal:** The API supports the account lifecycle, authentication, authorization, and protected administration defined in this phase.

**Prerequisites:** [Phase 3](phase-3-backend.md) supplies the backend baseline; the decisions in [Phase 2](phase-2-stack-decisions.md) govern the security design.
The identity and authorization, account-security, and authentication-implementation
ADRs must be accepted before their dependent work begins. The durations and limits
below are baseline targets under those decisions.

## Development Checklist

Build and test the account and factor paths before exposing them. Publish the
curated routes only after eligibility, MFA, recovery, limits, and bypass checks
cover every public completion path.

### Access foundations

- [ ] Implement account states, active role assignments, and the approved role and permission model.
- [ ] Represent pending verification, active, self-deactivated, and suspended
  accounts explicitly, with a separate email-verification timestamp and no
  independently writable duplicate activation flag.
- [ ] Require an enabled role assignment for account eligibility; deny suspended
  accounts and accounts without an enabled role, including existing sessions.
- [ ] Configure Identity lookup and validation for email-first sign-in and an
  optional username. Ensure role and permission checks exclude disabled role
  assignments, including framework-provided paths; test both through the API.
- [ ] Preserve case-sensitive username uniqueness and avoid ambiguous Identity
  normalized-name lookups; test optional usernames and names differing only by case.
- [ ] Implement the browser session boundary, request-forgery protection, expiration, and revocation.
- [ ] Provide a same-origin browser session with server-side idle and overall
  limits of 15 minutes and eight hours, respectively, and account-wide revocation.
- [ ] Deny existing sessions when account eligibility or access grants change.
- [ ] Implement the approved password policy, password checking, and credential migration behavior.
- [ ] Require at least 15 characters for new passwords, support long passphrases,
  and screen common and compromised choices. If online screening is unavailable,
  refuse new enrollment and reset with a retry response while allowing existing sign-in.
- [ ] Use the approved password-hashing approach for new credentials and verify
  supported existing hashes during migration; review Argon2id as the baseline target.
- [ ] Add trusted client-address handling and shared request limits for sensitive account actions.
- [ ] Trust forwarded client addresses only from configured proxies. Verify a direct
  client cannot choose its limit key through a forwarded header.
- [ ] Verify forwarded chains use the nearest untrusted address from the right
  after trusted peers, including multiple proxies and malformed or untrusted input.
- [ ] Apply action limits to registration, verification, sign-in, recovery, and
  MFA challenges across workers. Test account and address limits separately,
  concurrent requests, shared-state failure, and limit expiry.
- [ ] Apply these baseline action limits: registration requests at 20 per hour
  per client IP and three per hour per account key; registration completion at 20
  per minute per client IP; claim requests at 10 per hour per client IP and three
  per hour per account key; claim checks at 40 per minute per client IP; and claim
  completion at 20 per minute per client IP.
- [ ] Limit recovery-code replacement and email-change requests to five per hour
  per account, email-change completion to 20 per minute per account, reactivation
  requests to 10 per hour per client IP and three per hour per account key, and
  reactivation completion to 20 per minute per client IP.
- [ ] Limit sign-in requests to 30 per minute per client IP. Limit failed password
  and MFA authentication attempts to 10 per minute per client IP and five per
  five minutes per account and authentication action; clear the applicable
  rolling account limit after successful authentication. Keep the separate
  persistent authenticator failure ceiling.
- [ ] Limit password-reset requests to 20 per minute per client IP and five per
  minute per account key, reset completion to 20 per minute per client IP,
  password changes to five per minute per account, and reauthentication to 10 per
  minute per account. Apply a 10-second cooldown per normalized email address to
  verification email delivery and document limits for any other public or MFA
  actions before publishing their routes.
- [ ] Verify shared-limit updates are atomic, expired state is cleaned up, and
  the selected store handles expected load. Test unavailable and lost-state
  behavior without silently reverting to per-process limits. Define and test how
  known state loss is detected and when affected account actions can resume.
  Consider restored or rolled-back database state and document detection limits;
  do not claim that loss is detectable from the affected store alone.
- [ ] Enforce persistent authenticator failure limits and test concurrent attempts.
- [ ] Limit consecutive failures for each account authenticator to at most 100
  across time windows; disable the affected authenticator until independently
  verified recovery or rebinding. Test concurrent attempts and counter resets.
- [ ] Reset the failure count only after successful authentication at an
  appropriate assurance level, and verify the limit survives process restarts.

### Account lifecycle

- [ ] Implement registration, verification, verification resend, and registration limits.
- [ ] Use email-first registration: accept an address without creating an account
  or password, then let the recipient choose the first password through a
  one-hour single-use setup link. Complete setup as a verified account with the
  default role and leave the user signed out.
- [ ] Return generic registration responses, notify existing accounts without
  overwriting them, store only setup-token hashes, and reject expired, reused, or
  concurrent duplicate completions. A link visit alone must not complete setup;
  remove expired registration requests on later new-address requests.
- [ ] Keep local accounts created before verification pending until their address
  is verified; public registration cannot select roles, permissions, privileged
  status, or protected state fields.
- [ ] Implement sign-in and sign-out with generic responses where disclosure would expose accounts.
- [ ] Implement password recovery and a distinct claim flow for explicitly claimable accounts.
- [ ] For claimable passwordless accounts, use a time-limited claim that verifies
  the address, sets the first password, clears the claim state, and leaves the user
  signed out. Expire the claim after one hour. Deny ordinary recovery and
  credential attachment for other passwordless accounts.
- [ ] Send an expiring setup link for administrator-created claimable accounts.
  Require a verified address and usable password for ordinary recovery; use a
  generic response and send no reset message for an unknown address.
- [ ] Require fresh email verification and a replacement password for a legacy
  pending account with a password. Require administrator assistance when that
  account is elevated or has enrolled a factor.
- [ ] Implement profile edits, email changes, password changes, and recent-reauthentication checks.
- [ ] Verify a new email address before changing the account address; expire the
  change link after 30 minutes, require confirmation for the request and completion,
  revoke affected sessions, and notify the previous address after success.
- [ ] Require fresh, single-use confirmation for each personal email, password,
  factor, recovery-code, and voluntary deactivation action. Enforce single use
  across concurrent requests and re-evaluate eligibility at the protected action.
- [ ] Authorize administrator grant changes within a configurable one-hour window
  scoped to the signed-in session, beginning after complete sign-in and renewable
  by confirmation. Recheck current account state and permissions for each change;
  the window must not extend the underlying session lifetime.
- [ ] Implement voluntary deactivation and verified reactivation, separate from administrator suspension.
- [ ] Use a generic reactivation request response and a one-hour link for eligible
  self-deactivated accounts with verified addresses. Reject expired or stale links,
  and do not reactivate suspended accounts through this flow.
- [ ] Require an administrator to restore a suspended account; password recovery
  and self-service reactivation must not clear suspension. Restore an unverified
  local account to pending and an eligible verified account to active.
- [ ] Add local mail capture and the approved production mail delivery boundary.

### Authentication assurance

- [ ] Implement MFA eligibility rules for superusers and assigned accounts.
- [ ] Require MFA for superusers by default and accounts assigned a role requiring
  MFA. After password sign-in, restrict a required account without a usable factor
  to enrollment until a factor is established.
- [ ] Allow an optional account with no enrolled factor to use password-only access;
  do not treat email verification or password re-entry as MFA assurance.
- [ ] Once an optional account enrolls a factor, require it at later sign-in and
  for applicable sensitive actions. Reevaluate access when role assignments,
  privileged status, or factor availability changes.
- [ ] Add authenticator enrollment, challenge, reauthentication, and factor removal safeguards.
- [ ] Support TOTP enrollment, sign-in challenges, and reauthentication. Protect
  authenticator secrets with versioned keys delivered through the approved secret
  boundary; verify rotation, tampering detection, and failure on missing or invalid
  key material.
- [ ] Use distinct factor-encryption keys and session-protection key material;
  test factor access and key rotation without exposing keys or authenticator secrets.
- [ ] Add passkey enrollment, authentication, reauthentication, and factor management.
- [ ] Limit passkeys to the approved second-factor and confirmation flows; verify
  no alternate passwordless or package-provided route bypasses those boundaries.
- [ ] Require user verification for passkeys used as a second factor; verify
  origin, relying-party ID, challenge, and cross-origin handling in the approved
  implementation.
- [ ] Bind passkey challenges and verified assertions to the intended account,
  pending session, and action. Reject expired, reused, cancelled, or cross-account
  completions and allow at most one completion under concurrent requests.
- [ ] Add single-use recovery codes, replacement, failure limits, and corresponding notifications.
- [ ] Store only hashes of project-owned recovery codes; consume each code once
  under concurrent requests and enforce a persistent account failure limit.
- [ ] Generate saved recovery codes with at least 128 bits of randomness; issue a
  replacement and notify the account owner when a saved code is used.
- [ ] Provide an independently verified account recovery or factor-rebinding procedure.
- [ ] Provide a controlled operator recovery path with a restricted case record,
  independent identity verification, and private delivery. Invalidate previous
  recovery codes and sessions, clear the recovery-code failure lock, and issue
  separate single-use codes for sign-in
  and fresh confirmation so the account can enroll a replacement factor. Require
  operators to stop without independent proof; test command authorization and
  verify old codes and sessions fail after recovery. Do not record or log codes.
- [ ] Prevent password reset or email ownership alone from removing or satisfying
  MFA. Require independently verified recovery when all usable factors are lost.
- [ ] Prevent removal of the last required factor, revoke affected sessions after
  factor changes, and invalidate obsolete recovery codes when policy requires it.
- [ ] Verify that no exposed authenticator reset or package-provided management
  route can disable required MFA or bypass the approved recovery process.
- [ ] Require appropriate recent authentication for sensitive factor and account changes.
- [ ] Record approved security events without passwords, tokens, recovery codes, or unrelated data.
- [ ] Use an allowlisted event type, timestamp, and applicable account, actor,
  and role identifiers. Record actor-attributed grant changes with their mutation;
  test redaction and document event access, retention, and export responsibilities.

### Authorization and administration

- [ ] Implement role checks and an account-level attribute-policy example at the API boundary.
- [ ] Store stable permission keys, role grants, and direct account grants with
  uniqueness constraints; expose direct and inherited permissions distinctly.
- [ ] Preserve case-sensitive role-name uniqueness and use role identifiers or
  compatible lookups when Identity's normalized role-name lookup is ambiguous;
  test roles whose names differ only by case.
- [ ] Use a deny-by-default attribute policy and enforce it in the backend, including
  filtered list results; do not rely on frontend visibility for authorization.
- [ ] Apply authorization to list, detail, creation, update, and deletion operations as applicable.
- [ ] Add protected user, role, permission, and grant management endpoints.
- [ ] Enforce delegated-manager limits, actor attribution, grant boundaries, and self-lockout safeguards.
- [ ] Allow delegated account managers to list ordinary accounts, invite a
  claimable account, update its username, and suspend or restore it. Deny
  management of privileged users or other managers, direct password changes,
  unverified address changes, and grant or role changes.
- [ ] Provide bounded, paginated account, role, and permission lists. Apply target
  filtering before pagination and verify authorized users can reach every page
  without exposing accounts outside their management boundary.
- [ ] Apply the same target policy to list, detail, and mutation paths. Recheck a
  target before mutation, including when its privileges changed concurrently.
- [ ] Reserve role membership, direct permissions, and superuser changes for an
  active superuser with valid session-scoped grant authorization.
- [ ] Distinguish direct user permissions from role-derived permissions; require
  session-scoped authorization and record the actor for grant changes.
- [ ] Prevent removal or disabling of the last eligible administrator.
- [ ] Verify changes to roles, account state, and factors affect existing sessions.

### Verification

- [ ] Test successful and denied registration, verification, sign-in, recovery, and account changes.
- [ ] Test cross-browser email-first setup, generic responses, expired and reused
  links, concurrent completion, existing accounts, scanner link visits, expired
  request cleanup, claimable accounts, and the legacy-account recovery boundary.
- [ ] Test email-change, claim, and reactivation expiry, stale and reused links,
  email-change notification and session revocation, and suspended-account denial.
- [ ] Test grant-window expiry, renewal, session separation, and single-use
  personal confirmations under concurrent requests.
- [ ] Test account enumeration defenses, request-forgery checks, rate limits, and revocation.
- [ ] Test case-insensitive sign-in and recovery, including case-only duplicate
  registration attempts, without revealing whether an account exists.
- [ ] Test session continuity across application restarts with the approved
  persistent key and session stores, as well as revocation and expiry after restart.
- [ ] Test MFA enrollment, authentication, recovery, factor removal, and concurrent failures.
- [ ] Test restricted enrollment, optional password-only access, passkey user
  verification, recovery-code single use, factor rotation, and recovery after lockout.
- [ ] Test passkey completion with and without required user verification, an
  incorrect origin or relying-party ID, an expired or reused challenge, a different
  account or session, and concurrent attempts against the application flow.
- [ ] Verify that the missing-user-verification case fails for that reason using
  a valid control; do not treat an unrelated generic failure as sufficient evidence.
- [ ] Test that enrolled optional factors are required, failure counts survive
  restarts and reset only after eligible success, and recovery-code use issues
  a replacement and notification.
- [ ] Test permitted and denied administrator operations, filtering, grants, and lockout safeguards.
- [ ] Test delegated invitations and username changes, protected targets, and
  pagination across multiple pages for accounts, roles, and permissions.
- [ ] Test stale or changed grants, role requirements, suspension, and factor
  changes against existing sessions; verify unauthorized actors cannot change grants.
- [ ] Run persistence and concurrency cases against isolated PostgreSQL resources.
- [ ] Verify every public account action has one approved path without bypassing assurance checks.
- [ ] Inventory exposed account and factor routes, including library-provided
  endpoints; test that alternate routes cannot bypass eligibility, MFA, recovery
  code storage, request limits, or the persistent authenticator failure ceiling.
- [ ] Verify social sign-in, passwordless passkey sign-in, remembered-browser MFA
  bypass, and automatic email-based account linking are not enabled in the baseline.

## Review Checklist

- [ ] Trace each required outcome to implementation, tests, or a reviewed
  decision; record any approved deviations and verification limits.
- [ ] Run applicable checks and review the results.
- [ ] Confirm documentation and decisions match the delivered work.
- [ ] Review the phase outcome against its goal and prerequisites.

## Exit Criteria

- [ ] The account and administration behaviors in this phase are available through the API and their security boundaries are verified.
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
