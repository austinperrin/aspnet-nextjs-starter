# Milestone 1: ASP.NET Core and Next.js Starter

[Docs](../../README.md) > [Roadmap](../README.md) > Milestone 1

## Milestone Summary

- **Outcome:** A developer can adopt the starter, initialize an independent
  project, run PostgreSQL, an ASP.NET Core API, and a Next.js React TypeScript
  application, and use the account, security, authorization, and
  administration capabilities defined in this milestone.
- **Owner and schedule:** [Roadmap schedule](../README.md#schedule).
- **Last review:** 2026-12-23.
- **Dependencies:** The [repository foundation](../milestone-0-repository-foundation.md),
  the [decision log](../../adr/README.md), and the
  [initialization runbook](../../runbooks/initialize-repository.md).
- **Scope:** Starter requirements, application and security decisions, backend and
  frontend, PostgreSQL, account lifecycle, authentication and authorization,
  application-owned administration, operations, automated checks, browser
  journeys, and a verified adopter initialization path.

Build a reusable application foundation with the account, security, and
administration capabilities described in the phase plans. Product models, domain
roles and attributes, tenancy, external identity integrations, production mail,
hosting, and infrastructure remain project-specific choices unless a reviewed
decision establishes otherwise. The application architecture, runtime lines,
and secret-delivery direction are recorded in the decision log; implementation
and verification remain open.

The phase checklists state the functional and security baseline and its
verification. Specific durations and limits are required targets under the
accepted decisions. Record and approve any change before implementing it. Exact
dependency patches and integration details remain subject to review as they are
introduced; acceptance does not establish that the implementation works.

## Milestone Readiness

- [x] The intended outcome and proposed phase order are recorded.
- [ ] Implementation decisions and dependencies are reviewed and approved.
- [x] Phase ownership is recorded in the roadmap schedule.
- [ ] Phase details, estimates, and verification are reviewed before implementation.

## Phase Index

| Phase | Outcome |
| :--- | :--- |
| [Phase 1: Own the starter identity](phase-1-starter-identity.md) | The starter identity and adopter initialization path are reviewed for application development. |
| [Phase 2: Record stack decisions](phase-2-stack-decisions.md) | Application, identity, and operational decisions are reviewed for this stack. |
| [Phase 3: Build the backend baseline](phase-3-backend.md) | An independently runnable ASP.NET Core API uses PostgreSQL and passes backend checks. |
| [Phase 4: Add identity and authorization](phase-4-identity-authorization.md) | Account lifecycle, authentication, authorization, and protected management work in the API. |
| [Phase 5: Build the frontend baseline](phase-5-frontend.md) | The Next.js app supports user and administrator workflows with automated journeys. |
| [Phase 6: Integrate checks and operations](phase-6-integration.md) | Local and hosted checks and runbooks cover the complete starter. |
| [Phase 7: Verify adoption](phase-7-adoption.md) | A clean copy becomes an independent project and passes its checks and journeys. |

## Progress and Changes

The repository foundation and initialization were merged in
[PR #1](https://github.com/austinperrin/aspnet-nextjs-starter/pull/1). Phase 1
reviewed the starter identity, repository controls, and adopter setup in
[PR #2](https://github.com/austinperrin/aspnet-nextjs-starter/pull/2). Phase 2
recorded application and operational decisions in
[PR #3](https://github.com/austinperrin/aspnet-nextjs-starter/pull/3). The
repository contains no application baseline yet. Phase estimates and delivery
targets are not committed.

Automated browser journeys are included during development so they can verify
delivered behavior before adoption.

Each phase checklist is the work inventory for that phase. Complete and check an
item only after its result is implemented or verified, as applicable; record the
supporting PR, check, decision, or other evidence in that phase's completion
evidence section. Keep incomplete items unchecked. If a task needs further
decisions or smaller steps, add those steps to the phase and review the scope
before implementation. Update the roadmap schedule and phase evidence together as
work progresses.

When a maintainer supplies a behavioral reference, review its implementation,
tests, and operational guidance at the specified revision alongside the phase
work. Compare successful and denied workflows, administration, notifications,
and recovery; record and review any intended behavior differences. Verify the
delivered application with its own tests and journeys rather than treating the
reference as proof of implementation.

After adopter initialization, retained project files must describe the adopter's
own project and development history. Phase 7 specifies the inventory, reset,
search, and rehearsal needed to verify that outcome while preserving required
license notices and attribution.

## Milestone Review and Handoff

- [ ] Every phase meets its exit criteria and has linked evidence.
- [ ] The reviewed PRs are merged and applicable checks passed.
- [ ] Standards, decisions, and documentation match the delivered behavior.
- [ ] Accepted follow-ups have an owner and a tracking destination.
- [ ] The [roadmap schedule](../README.md#schedule) records final dates and status.

## Related Documents

- [Roadmap index](../README.md) - Schedule and delivery rules.
- [Initialization runbook](../../runbooks/initialize-repository.md) - Current setup procedure.
- [Architecture Decision Records (ADRs) index](../../adr/README.md) - Decision status.
