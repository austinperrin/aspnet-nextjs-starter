# Phase 7: Verify Adoption

[Docs](../../README.md) > [Roadmap](../README.md) > [Milestone 1](README.md) > Phase 7

## Goal and Prerequisites

**Goal:** A clean copy becomes an independent project through the starter’s documented initialization path.

**Prerequisites:** [Phase 6](phase-6-integration.md) supplies the integrated application, tests, and operational runbooks.
The accepted application, identity, authentication, and secret-management
decisions define the baseline and choices the adopter reviews.

## Development Checklist

### Adopter-owned initialization

- [ ] Inventory every file retained after initialization, including README files, roadmap,
  ADRs, runbooks, policies, examples, configuration, tests, and application content.
- [ ] Define how each retained file becomes adopter-owned: reset, rewrite, replace, or
  retain as a reusable project standard or decision without source-specific history.
- [ ] Reset the roadmap and milestone records to the adopter's own baseline and future work;
  do not present the starter's delivery history as the adopter's history.
- [ ] Rewrite retained documentation, comments, sample values, and application text so they
  describe the adopter's project and its development journey, without source-specific references.
- [ ] Preserve legally required license notices, copyright, and attribution where applicable.
- [ ] Replace source-specific links, repository identity, contacts, and owner mappings;
  allow explicit retention of contacts and owners when they are appropriate for the adopter.
- [ ] Adapt initialization previews, apply behavior, refusal checks, rollback, and documentation.
- [ ] Remove or replace source-only records and tools only after their adopter-owned equivalents
  are available; do not remove reusable initialization capabilities prematurely.

### Tests and rehearsal

- [ ] Test a distinct adopter identity, contacts, and owner through preview and apply.
- [ ] Test an adopter who explicitly retains the starter maintainer and reporting contacts.
- [ ] Test missing confirmation, invalid inputs, edited files, unexpected links, and rollback.
- [ ] Search all retained project files for starter identities, historical claims,
  links, and placeholder owners; review allowed license or attribution references individually.
- [ ] Verify the initialized roadmap and other retained files read as the adopter's own work.
- [ ] Rehearse initialization from a clean template copy with a distinct repository and settings.
- [ ] Use simulated completed milestone and phase dates in a disposable copy for
  the pre-completion cleanup rehearsal; repeat adoption from the completed starter
  after the milestone is merged and record the post-merge evidence.
- [ ] Verify local and hosted checks and record controls that could not be verified.
- [ ] Start the adopted application and run registration, recovery, MFA, and administration journeys.
- [ ] On a fresh project database, apply migrations, provision the default role,
  create the first administrator, and verify the documented secret-delivery path.
- [ ] Exercise registration, email verification, sign-in, password reset, profile
  changes, and denial of administration to an ordinary account.
- [ ] Exercise required MFA enrollment, passkey or authenticator sign-in, recovery,
  and an authorized administrator's account, role, and permission changes.
- [ ] Verify an adopter can retain or replace the approved secret-delivery approach
  after reviewing access controls, runtime delivery, and operational procedures.
- [ ] Record remaining adopter-owned choices and cleanup disposable rehearsal resources.

## Review Checklist

- [ ] Trace each required outcome to implementation, tests, or a reviewed
  decision; record any approved deviations and verification limits.
- [ ] Run applicable checks and review the results.
- [ ] Confirm documentation and decisions match the delivered work.
- [ ] Review the phase outcome against its goal and prerequisites.

## Exit Criteria

- [ ] An adopter can initialize and run the application and its checks, with evidence for the tested journey and known limits.
- [ ] Every retained project file reads as adopter-owned work, with only required
  license notices and attribution retained from source materials.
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
