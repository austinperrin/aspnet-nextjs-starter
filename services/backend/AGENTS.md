# Backend Agent Guidelines

[Repository Home](../../README.md) > Backend Agent Guidelines

These instructions apply under `services/backend/` alongside the
[repository-wide guidelines](../../AGENTS.md).

- Follow the [application baseline](../../docs/adr/0005-aspnet-nextjs-application-baseline.md)
  and [secret-management decision](../../docs/adr/0002-secret-management.md).
- Keep runtime credentials outside the repository and out of logs and test output.
- Follow the [backend domain standard](../../docs/standards/backend-domains.md)
  when adding domain behavior and cross-domain operations.
- Run the [backend checks](README.md#checks) when changing this service.

## Related Documents

- [Backend](README.md) - Setup and verification commands.
- [Application baseline](../../docs/adr/0005-aspnet-nextjs-application-baseline.md) - Service boundaries.
- [Backend domain boundaries](../../docs/standards/backend-domains.md) - Domain ownership rules.
- [Secret management](../../docs/adr/0002-secret-management.md) - Credential delivery decision.
