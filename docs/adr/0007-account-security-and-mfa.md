# ADR-0007: Account Security and MFA

[Docs](../README.md) > [ADR](README.md) > ADR-0007

* **Status**: Proposed
* **Date**: 2026-12-23
* **Authors**: Repository maintainers
* **Deciders**: Repository maintainers

## 1. Context and Problem Statement

Local accounts need a security policy for passwords, sessions, authenticators,
recovery, and security events before protected account routes are implemented.
This record evaluates policy; it does not select an authentication library,
secret-storage provider, or cryptographic implementation.

The [identity proposal](0006-identity-and-authorization.md) covers account and
authorization boundaries. The [roadmap](../roadmap/README.md) records the
security targets and verification work to review with this decision. Those
targets are not accepted outcomes until the decision owner approves them.

## 2. Decision Drivers

- Protect privileged access while allowing role-specific MFA requirements.
- Prevent email ownership or password reset alone from bypassing an enrolled factor.
- Keep account, grant, and factor changes effective for existing sessions.
- Provide recoverable workflows without exposing credentials or authenticator secrets.
- Make failure limits, session boundaries, and concurrent requests testable.
- Supply defaults that an adopter can review and change through a documented decision.

## 3. Considered Options

### MFA Eligibility

| Option | Use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| Password-only access for all accounts | A project accepting a lower assurance level | Fewer enrollment and recovery steps | A compromised password can expose privileged actions. |
| MFA required for every account | A project using a uniform policy | Consistent account requirements | Every user needs factor enrollment and a recovery path. |
| MFA based on authority, role requirements, and enrollment | A project with different access needs | Can require MFA for privileged roles while allowing optional enrollment | Requires current role and factor checks on sign-in and protected operations, plus clear recovery. |

Review the third approach against these baseline targets: require MFA for
privileged accounts and roles marked as requiring it; restrict a required account
without a usable factor to enrollment after password sign-in; and allow an
optional account without a factor to use password-only access. Once a user
enrolls a factor, require it for later sign-ins and applicable sensitive actions.
Role, privilege, and factor changes must trigger reevaluation. Email verification
or password re-entry alone does not provide MFA assurance.

### Authenticators and Recovery

| Approach | Use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| TOTP, passkeys, and saved recovery codes | A baseline offering different factor and recovery paths | Supports app-based factors, user-verified passkeys, and offline recovery | Requires protected TOTP storage, origin and relying-party validation, code lifecycle controls, and independent recovery. |
| Fewer factor types | A project with a narrower support burden | Reduces integration and user-interface work | Can leave users without a suitable factor or recovery path; assess against the roadmap outcomes. |
| External identity service | A project with an established identity platform | May delegate factor management | Adds provider and availability dependencies; local authorization and recovery boundaries still need review. |

The roadmap calls for TOTP and passkeys as supported factors, plus single-use
recovery codes. Review user verification, challenge, origin, and relying-party
ID checks for passkeys. TOTP secrets need versioned encryption keys from the
approved secret boundary, distinct from session-protection material. Review key
rotation and failure when required material is unavailable.

Saved recovery-code targets are at least 128 bits of randomness, hash-only
storage, one-time use under concurrency, a persistent failure limit, replacement
after use, and owner notification. When all factors and codes are unavailable,
email or password recovery alone must not remove MFA; define an independently
verified recovery or rebinding procedure. Prevent removal of the last required
factor and invalidate obsolete codes when the approved policy requires it.

### Passwords, Sessions, and Sensitive Actions

Review the roadmap targets of a 15-character password minimum, long passphrase
support, screening of common and compromised passwords, and Argon2id for new
hashes with a migration path for supported older hashes. Compare an online
compromised-password check with a maintained local corpus, including privacy,
availability, updates, and operational ownership. The target for an unavailable
online check is to refuse enrollment and reset with a retry response while
allowing existing sign-in. No screening service is selected here.

Review same-origin browser sessions with server-side 15-minute idle and eight-hour
overall limits, account-wide revocation, and eligibility checks after account or
grant changes. For personal security actions, review a fresh single-use
confirmation per action. For administrator grant changes, review a configurable
one-hour authorization window bound to the current session. Neither confirmation
extends the underlying session or substitutes for current access checks.

### Failure Limits and Security Events

Review a persistent maximum of 100 consecutive failures per account
authenticator, including across time windows and restarts. At the limit, disable
the affected authenticator until independently verified recovery or rebinding;
reset the count only after successful authentication at an appropriate assurance
level. Shared action limits and trusted client-address handling need a separate
implementation decision and cannot replace this persistent limit.

Review redacted events for authentication, recovery, account state, factor, and
grant changes. Do not include passwords, tokens, recovery codes, authenticator
secrets, or unrelated personal data. Decide retention and operational ownership
without treating an event record as proof that a control was enforced.

The [NIST digital identity guidance](https://pages.nist.gov/800-63-4/sp800-63b.html)
and [OWASP MFA guidance](https://cheatsheetseries.owasp.org/cheatsheets/Multifactor_Authentication_Cheat_Sheet.html)
are references for this review. This proposal does not claim a NIST assurance
level for accounts or a deployment.

## 4. Decision Outcome

**Pending.** For review, the proposed policy is:

- Require MFA for privileged accounts and roles that require it. Allow an
  otherwise eligible account without a factor to use password-only sign-in;
  require an enrolled factor for subsequent sign-ins and applicable sensitive
  actions. Restrict required accounts without a usable factor to enrollment.
- Support TOTP, user-verified passkeys as a second factor, and single-use recovery
  codes. Keep factor secrets protected through the approved secret boundary and
  use a separate, independently verified process when all factors are lost.
- Require at least 15 characters for new passwords, support long passphrases,
  and reject common and compromised choices. Use the
  [Pwned Passwords range API](https://haveibeenpwned.com/API/v3#PwnedPasswords)
  as the proposed screening reference without sending a full password; if the online check
  is unavailable, return a retry response for enrollment and reset while
  preserving existing sign-in. A maintained local corpus is an alternative that
  requires its own coverage and update plan.
- Use Argon2id as the target for new password hashes after dependency review;
  verify supported older hashes during migration. Review parameters, resource
  limits, and the selected implementation before enabling it. The
  [OWASP password storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
  is a review reference, not evidence that a package is suitable.
- Enforce server-side session limits of 15 minutes idle and eight hours overall.
  Require a fresh single-use confirmation for each personal security action and
  a configurable one-hour session-scoped window for administrator grant changes.
  Start the window after completed sign-in, including required MFA; allow renewal
  through confirmation without extending the underlying session. Recheck current
  account state and permissions for every change, and revoke sessions when policy
  requires. Routine account management uses the session and current permissions.
- Enforce the persistent authenticator failure ceiling and the recovery-code
  lifecycle described above. Record redacted security events without credentials,
  recovery codes, tokens, factor secrets, or unrelated personal data.

Before acceptance, review the screening direction, security targets, recovery
responsibilities, and accepted costs. Explain declined alternatives and approve
any changes to the roadmap targets. Select and review exact packages and verify
recovery procedures as the application is built. This proposal does not claim
an implementation is complete.

## 5. Consequences and Trade-offs

- **Expected benefits**: Privileged and enrolled accounts receive stronger
  authentication, while session and confirmation limits bound sensitive access.
  The recovery policy prevents email ownership alone from bypassing MFA.
- **Costs and risks to review**: Optional accounts without factors remain
  password-only. Factor and key management, independent recovery, and the
  availability of password screening add operational responsibilities.
- **Alternatives**: Mandatory MFA for all users increases enrollment and recovery
  demands; fewer factor options reduce maintenance but limit user choice.
  A local password corpus avoids an online dependency but needs updates and
  coverage review.
- **Reconsideration triggers**: A different assurance target, identity provider,
  threat model, regulatory requirement, or recovery process.

## 6. Implementation and Verification

Repository maintainers must approve the policy before dependent work begins.
The [roadmap](../roadmap/README.md) tracks verification of enrollment, restricted
access, optional and required factors, session expiry, confirmation, revocation,
concurrent failures, recovery, key rotation, and redacted security events. Review
the actual package and integration against the approved policy before enabling
factor routes; record implementation evidence as the work is delivered.

## Related Documents

- [Architecture Decision Records (ADRs) index](README.md) - Decision history.
- [Identity and authorization](0006-identity-and-authorization.md) - Account and management boundaries.
- [Secret management](0002-secret-management.md) - Pending secret-delivery decision.
- [Roadmap](../roadmap/README.md) - Security outcomes and delivery progress.
