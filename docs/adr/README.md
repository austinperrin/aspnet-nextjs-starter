# Architecture Decision Records (ADRs)

[Docs](../README.md) > ADR

This index lists proposed and recorded architectural decisions. The
[Architecture Decision Record (ADR) standards](../standards/architecture-decisions.md)
define their structure, numbering, review, and status lifecycle.

## Contents

- [Decision log](#decision-log)
- [Create a record](#create-a-record)
- [Related documents](#related-documents)

## Decision Log

| ID | Title | Status | Date | Summary |
| :--- | :--- | :--- | :--- | :--- |
| [ADR-0001](0001-adopt-google-documentation-style.md) | Adopt Google Developer Documentation Style | Accepted | 2026-11-07 | Use Google's guide as the editorial baseline. |
| [ADR-0002](0002-secret-management.md) | Secret Management | Accepted | 2026-11-07 | Use OpenBao as the local reference with a reviewed replacement path. |
| [ADR-0003](0003-enforce-repository-quality-checks.md) | Enforce Repository Quality Checks | Accepted | 2026-11-08 | Use shared repository checks with focused linters. |
| [ADR-0004](0004-release-versioning.md) | Release Versioning | Proposed | 2026-11-09 | Compare release identifiers and leave the policy and implementation to the project. |
| [ADR-0005](0005-aspnet-nextjs-application-baseline.md) | ASP.NET Core and Next.js Application Baseline | Accepted | 2026-12-23 | Use separate services, PostgreSQL, same-origin routing, and locked dependencies. |
| [ADR-0006](0006-identity-and-authorization.md) | Identity and Authorization | Accepted | 2026-12-23 | Use an application-owned account model, lifecycle, authorization, and management boundaries. |
| [ADR-0007](0007-account-security-and-mfa.md) | Account Security and MFA | Accepted | 2026-12-23 | Establish password, session, MFA, recovery, and security-event policy. |
| [ADR-0008](0008-account-authentication-implementation.md) | Account Authentication Implementation | Accepted | 2026-12-23 | Use curated account flows, shared limits, protected factors, and recovery integration. |

## Create a Record

Copy the [Architecture Decision Record (ADR) template](template.md) and complete it
following the [ADR standards](../standards/architecture-decisions.md).
You can also create a numbered draft using the
[ADR generator](../../scripts/README.md#adr-generation).
Register the record in the decision log and update its status when the responsible
decision maker approves an outcome.

## Related Documents

- [Architecture Decision Record (ADR) standards](../standards/architecture-decisions.md) - Required content and lifecycle.
- [Documentation standards](../standards/documentation.md) - Writing, formatting, and navigation rules.
