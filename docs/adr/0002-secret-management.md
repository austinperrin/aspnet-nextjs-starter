# ADR-0002: Secret Management

[Docs](../README.md) > [ADR](README.md) > ADR-0002

* **Status**: Proposed
* **Date**: 2026-11-07
* **Authors**: @austinperrin
* **Deciders**: Repository maintainers

## 1. Context and Problem Statement

The project needs to decide how secrets are stored, supplied to its
applications and automation, and maintained over time. Local development, CI,
and deployed environments can have different requirements.

This ADR provides options for that decision. No storage mechanism, provider,
configuration file format, or application integration is selected by this record.
Keep this record Proposed until the project records and approves its choice.

A project that does not yet need secrets can leave this decision open. Revisit it
before introducing a workload or integration that requires credentials. Repository
setup alone does not require creating a secret store or configuration file.

The repository's [ignore rules](../../.gitignore) exclude common local credential
files. They do not determine how the project must store or deliver secrets.
Security reporting follows the [security policy](../../SECURITY.md). Detailed
rotation and recovery follow the
[credential-exposure procedure](../runbooks/secret-rotation.md), independently of
the storage approach selected here.

## 2. Decision Drivers

Evaluate the options against the project's actual needs:

- Environments and workloads that need secrets, including developer machines and CI.
- Who may read, change, or revoke credentials, and how that access is removed.
- Required audit history, rotation frequency, and credential lifetime.
- Availability requirements and behavior when the secret source cannot be reached.
- Integration effort, ongoing maintenance, and cost.
- How contributors obtain authorized development credentials without sharing production access.

## 3. Considered Options

| Option | Typical use case | Pros | Cons and responsibilities |
| :--- | :--- | :--- | :--- |
| **A. Local configuration files**, such as an ignored `.env` | Local development, offline work, or a tool running on a developer's machine | Simple to inspect and use; works offline; little supporting infrastructure | Files need protection on each machine; distributing and rotating copies requires coordination; the application needs a loading mechanism. An ignore rule does not protect a file outside Git. |
| **B. Runtime injection** through CI or hosting configuration | Automated jobs and applications running on a platform with secret configuration | Separates credentials from tracked configuration; can use the execution platform's access controls | Configuration may be spread across platforms; auditing and rotation depend on platform capabilities; environment variables can be exposed through logs, diagnostics, or child processes. |
| **C. Managed secret store** | Projects needing shared access policies, auditing, or coordinated rotation across workloads | Central management; access policies; audit and rotation capabilities, depending on the service | Adds integration and an operational dependency; may add cost; workloads need an identity to retrieve secrets and a plan for service failures. |

These options describe different parts of secret handling and can be combined.
For example, a managed store can supply credentials through runtime injection.
Choose the storage source and delivery mechanism for each environment rather
than assuming one option must serve the whole project.

For supporting guidance, see [OWASP Secrets Management](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html).
[GitHub Actions secrets](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets)
illustrates platform storage and delivery for CI; it is an example, not a selected provider.

### Candidate for the Application Baseline

For review, evaluate [OpenBao](https://openbao.org/) as a self-hostable local
manager and reference integration. Its [agent template capability](https://openbao.org/docs/agent-and-proxy/agent/template/)
can render authorized values to a restricted runtime file outside the repository.
Compare this path with environment injection and application retrieval through a
manager adapter. These delivery methods can use different secret sources; none is
approved by this proposal.

Agent authentication needs its own bootstrap and renewal design. For example,
[AppRole auto-auth](https://openbao.org/docs/agent-and-proxy/autoauth/methods/approle/)
reads a role ID and, when required, a secret ID from files; the agent removes the
secret ID file after reading by default. Evaluate secure issuance, delivery,
revocation, and reauthentication before using this method. OpenBao documents that
an agent used only for [template rendering](https://openbao.org/docs/agent-and-proxy/agent/template/)
can omit a token sink, avoiding an additional token file when one is not needed.
Neither behavior resolves how a developer obtains an authorized bootstrap identity.

Evaluate the following contract for the local reference and an adopter's reviewed
replacement. Confirm a working integration before calling local setup complete:

- Give each developer or workload scoped access without a shared, long-lived
  bootstrap credential in the repository. Document authorization, revocation,
  audit, and manager recovery responsibilities.
- Supply the PostgreSQL credential and factor-protection material through the
  approved boundary. Keep live values out of Git, images, command arguments,
  project-local credential files, logs, and diagnostic output.
- If an agent renders a runtime file, restrict access, keep it outside the
  repository, prefer memory-backed storage where available, and define its
  cleanup, refresh, and failure behavior. The application still handles values
  in memory and needs safe logging and diagnostics.
- Use disposable, isolated values in baseline CI without requiring manager or
  organization access from fork pull requests. Test values must not become a
  production fallback.
- Stop startup with a safe diagnostic when required identity, authorization,
  delivery, or secret validation fails. Define outage behavior for an already
  running instance and test credential rotation. If database credentials expire,
  establish renewal or connection replacement before relying on them.

ASP.NET Core may use Data Protection to protect authentication cookies and other
payloads. Review persistence and sharing of its key ring separately from the
factor-encryption key and database credential. Microsoft documents that an
explicit persistence location can disable automatic at-rest key encryption; see
the [Data Protection key-storage guidance](https://learn.microsoft.com/en-us/aspnet/core/security/data-protection/implementation/key-storage-providers?view=aspnetcore-10.0).
Select and test persistence, protection at rest, access scope, backup, rotation,
and multi-instance behavior before relying on the key ring. A stable scalar
signing secret is not a substitute for establishing those requirements.

Review a replacement against the same scoped-access, audit, rotation, protected
transport and storage, local usability, and deployment requirements. A generic
interface or CI test values alone do not establish a working manager integration.

## 4. Decision Outcome

**Pending.** For review, the proposed direction is to use OpenBao as the
working local reference and an OpenBao Agent-rendered private runtime file
outside the repository. Keep manager-specific delivery at the application
configuration boundary. An adopter can retain it or choose a reviewed replacement
that meets the same access, audit, rotation, and operational requirements.

Use a PostgreSQL-backed ASP.NET Core Data Protection key ring as the proposed
baseline, protected at rest with a certificate delivered through the approved
secret boundary. The
[Data Protection configuration guidance](https://learn.microsoft.com/en-us/aspnet/core/security/data-protection/configuration/overview?view=aspnetcore-10.0)
describes database persistence and certificate rotation. During implementation,
verify startup order, the initial database and key-ring setup, key and certificate
access, multi-instance sharing, backup, and rotation. Preserve access to earlier
protection keys during any approved transition; do not claim session continuity
without testing it. Factor-encryption keys remain separate.

The proposed environment boundaries are:

| Environment | Proposed source and delivery | Remaining decision and verification |
| :--- | :--- | :--- | :--- |
| Local development | Developer-scoped OpenBao access and an agent-rendered private runtime file. | Establish project-specific policies, credentials, protected file handling, and a working startup and rotation path. |
| CI | Disposable job-specific values, separate from real environments. | Verify isolation, safe failure, and fork pull requests without manager or organization secrets. |
| Deployment, if applicable | Environment-scoped workload access to an approved manager. | Select the hosting identity, delivery mechanism, availability policy, and operational controls for the deployment. |

The approach remains Proposed. Record the decision owner, selected providers,
declined alternatives, reasons, accepted risks, and approval date before
implementing the chosen integration. Do not provision project secrets solely
because this candidate is documented.

## 5. Consequences and Trade-offs

- **Expected benefits**: A manager reference gives developers a shared access and
  rotation boundary; agent rendering keeps manager-specific retrieval outside the
  application. A protected database key ring can be shared by application instances.
- **Costs and risks to review**: The manager, agent authentication, certificate,
  database, and their backups need coordinated operation. A runtime file still
  requires filesystem protection, and manager or database failure affects startup.
- **Alternatives**: Local files alone simplify offline setup but do not provide
  shared authorization or rotation. Direct application retrieval couples the
  application to a manager; environment injection remains an option for deployments.
- **Reconsideration triggers**: An unsuitable manager integration, changed
  deployment requirements, or an adopter's reviewed replacement.

These consequences describe the proposed approach and are not yet accepted.

## 6. Implementation and Verification

Repository setup must not create `.env` files, install a secret loader, or require
a provider solely because this Proposed record exists. Introduce configuration
examples and integrations only when the project has selected an approach and has
a concrete need for them.

Record the work needed to implement and verify the decision. This is a decision
checklist; put operational commands in the project's canonical runbooks
and link to them here.

| Item to resolve | Project plan or evidence |
| :--- | :--- |
| Workload authentication, developer onboarding, and access removal | [Phase 3](../roadmap/milestone-1-aspnet-nextjs-starter/phase-3-backend.md#configuration-and-verification) implements and verifies the approved local boundary. |
| Separation of development, CI, and production credentials | Phase 3 verifies isolated test values; [Phase 6](../roadmap/milestone-1-aspnet-nextjs-starter/phase-6-integration.md#operations-and-documentation) documents deployment boundaries. |
| Rotation, revocation, and handling existing credentials during migration | Phase 3 tests rotation and documents the replacement path; Phase 6 documents operations. |
| Safe logging and failure behavior when secrets are missing or unavailable | Phase 3 verifies safe failures and required configuration. |
| Verification that authorized workloads can access only their intended secrets | Phase 3 tests scoped access and denial. |
| Documentation and checks needed to maintain the selected approach | Phases 3 and 6 cover configuration, verification, and operational documentation. |

Complete and review this decision using the
[Architecture Decision Record (ADR) standards](../standards/architecture-decisions.md).
Track any remaining implementation work explicitly.

## Related Documents

- [Architecture Decision Records (ADRs) index](README.md) - Decision history.
- [Architecture Decision Record (ADR) standards](../standards/architecture-decisions.md) - Decision structure and status lifecycle.
- [Security policy](../../SECURITY.md) - Private reporting and immediate guidance for exposed credentials.
- [Git ignore rules](../../.gitignore) - Version-control exclusions for local credential files.
