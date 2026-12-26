# Phase 1: Own the Starter Identity

[Docs](../../README.md) > [Roadmap](../README.md) > [Milestone 1](README.md) > Phase 1

## Goal and Prerequisites

**Goal:** The repository identifies itself as this starter, and its initialization
flow is ready to be extended for projects created from it.

**Prerequisites:** The [repository foundation](../milestone-0-repository-foundation.md)
and its initialization changes are reviewed and merged. Review the
[initialization runbook](../../runbooks/initialize-repository.md) and
[helper](../../../scripts/dev/initialize-project.py) together.

## Development Checklist

### Starter identity and adoption

- [x] Review the root README, issue forms, reporting contacts, and ownership
  established during repository initialization. Confirm active identity and
  links point to this starter and reporting contacts are monitored.
- [x] Confirm Milestone 0 is a concise repository baseline and that repository
  verification evidence records this repository's controls and hosted checks.
- [x] Review the initialization helper and tests against the starter's roadmap:
  the destination must be an independent project, identity and owner retention
  must be explicit, and cleanup must preserve project standards and decisions.
- [x] In a disposable project copy, preview the identity and ownership setup.
  Verify cleanup refuses an incomplete starter milestone and its phases; do not
  apply cleanup to this starter. Full cleanup is rehearsed in
  [Phase 7](phase-7-adoption.md) with simulated completion dates in a disposable copy.
- [x] Review GitHub rules, merge settings, and hosted results for this repository;
  record outstanding verification without treating copied workflows as controls.

### Requirements and handoff

- [x] Review the user account, authentication, authorization, and administrator
  workflows specified in the later phase checklists against the milestone outcome.
- [x] Confirm each specified workflow has success, denial, recovery, and security
  verification as applicable; add any missing tasks before decisions are approved.
- [x] Review the specified local operations, automated browser journeys, and test
  data for user and administrator paths; add missing tasks before implementation.
- [x] Identify adopter-owned choices and boundaries, including product data,
  domain roles, tenancy, production delivery, and hosting.
- [x] Assign any missing or ambiguous work to an owning phase and record unresolved
  architecture and dependency questions for [Phase 2](phase-2-stack-decisions.md).

### Requirements Coverage

| Outcome | Owning work | Verification |
| :--- | :--- | :--- |
| Account identity and lifecycle | [Backend model](phase-3-backend.md#project-and-persistence) and [account flows](phase-4-identity-authorization.md#account-lifecycle) | [Backend checks](phase-4-identity-authorization.md#verification) and [browser journeys](phase-5-frontend.md#automated-journeys) |
| Sessions, MFA, and recovery | [Access foundations](phase-4-identity-authorization.md#access-foundations) and [authentication assurance](phase-4-identity-authorization.md#authentication-assurance) | [Security checks](phase-4-identity-authorization.md#verification) and [browser journeys](phase-5-frontend.md#automated-journeys) |
| User and administrator access | [Authorization and administration](phase-4-identity-authorization.md#authorization-and-administration) and [frontend workflows](phase-5-frontend.md#user-and-administrator-workflows) | [API checks](phase-4-identity-authorization.md#verification) and [browser journeys](phase-5-frontend.md#automated-journeys) |
| Runtime, data, and operations | [Backend configuration](phase-3-backend.md#configuration-and-verification) and [operations](phase-6-integration.md#operations-and-documentation) | [Backend checks](phase-3-backend.md#configuration-and-verification) and [integrated checks](phase-6-integration.md#automated-checks-and-dependency-maintenance) |
| Independent project adoption | [Adopter initialization](phase-7-adoption.md#adopter-owned-initialization) | [Adoption tests and rehearsal](phase-7-adoption.md#tests-and-rehearsal) |

## Review Checklist

- [x] Trace each required outcome to implementation, tests, or a reviewed
  decision; record any approved deviations and verification limits.
- [x] Inspect starter identity and links and preserve required attribution.
- [x] Run documentation, link, initializer, and applicable repository checks.
- [x] Review the disposable-copy previews and confirm each required outcome has
  an owning phase and verification task.

## Exit Criteria

- [x] Active identity and links describe this starter; initial repository settings
  and verification gaps are recorded.
- [x] The adopter setup can be previewed, and cleanup is gated until the starter
  baseline is complete.
- [x] The remaining application and adopter requirements are ready for the
  implementation decisions in Phase 2.

## Progress and Evidence

On 2026-12-23, initialization [PR #1](https://github.com/austinperrin/aspnet-nextjs-starter/pull/1)
merged as `706f0ca`. Its [main-branch repository checks](https://github.com/austinperrin/aspnet-nextjs-starter/actions/runs/51455306623)
passed. The live main ruleset requires the three named checks, resolved review
conversations, and protection from deletion and force pushes, with zero required
approvals and no bypass actors. Squash merging is the only enabled merge method.
The repository is public and is not yet enabled as a GitHub template. The
[verification record](../../architecture/starter-verification.md) lists remaining
cases, including scheduled activation, external forks, and template rendering.

A disposable copy with a fictional destination and contacts previewed identity
and owner changes without modifying files. Applying those changes in that copy
and attempting cleanup refused the incomplete milestone without removing the
initialization files. This did not exercise a real adopter repository or live
GitHub settings. The focused initializer tests cover contact and owner retention
and preservation of project standards and decisions; they passed after those
cases were strengthened. Documentation, link, prose, and workflow checks also
passed locally. Full adoption cleanup remains a Phase 7 rehearsal.

The phase checklists cover the account, security, administration, operations, and
adoption outcomes in the milestone. The table above maps those outcomes to their
implementation and verification tasks. The backend phase now names the optional
role examples and their default and repeatability behavior. Application, identity,
security, authentication, and secret-delivery decisions remain for Phase 2.

The requirements coverage table identifies the owning phase and planned
verification for each application outcome. Those links describe future work;
they do not establish implemented behavior or approved architecture decisions.
Phase 2 must resolve the listed decisions and review the later checklists before
dependent implementation starts. See the [roadmap schedule](../README.md#schedule)
for status and dates. The phase delivery PR merged on 2026-12-23.

### Completion Evidence

- [Initialization PR #1](https://github.com/austinperrin/aspnet-nextjs-starter/pull/1)
  established the repository identity and foundation; its merged checks are
  linked above.
- [Phase 1 handoff commit](https://github.com/austinperrin/aspnet-nextjs-starter/commit/b69e108)
  records the requirements coverage, initializer tests, and roadmap completion
  checks. The local repository suite passed; optional integrations requiring
  unavailable external tools were skipped.
- [Phase 1 delivery PR #2](https://github.com/austinperrin/aspnet-nextjs-starter/pull/2)
  merged after its required hosted checks passed. It includes a fixture correction
  for completion evidence added during the handoff.

## Related Documents

- [Milestone 1](README.md) - Outcome and phase order.
- [Initialization runbook](../../runbooks/initialize-repository.md) - Reusable setup procedure.
- [Repository settings](../../architecture/repository-settings.md) - Controls and verification.
- [Roadmap index](../README.md) - Schedule and ownership.
