# Backend Domain Boundaries

[Docs](../README.md) > [Standards](README.md) > Backend Domain Boundaries

Organize the backend around domains with clear ownership of behavior and data.
The [application baseline](../adr/0005-aspnet-nextjs-application-baseline.md)
defines the service boundary, and the [identity decision](../adr/0006-identity-and-authorization.md)
defines account and access responsibilities.

## Ownership

- Give each model, migration, business rule, and state-changing operation one
  owning domain. Keep related behavior and its tests together.
- Keep application startup, configuration, and dependency wiring separate from
  domain rules. Place service-level operational endpoints outside product domains.
- Let identity own accounts, authentication, account lifecycle, and access
  grants. Other domains refer to accounts through a stable identifier and own
  their own data and rules.
- Add shared code only for a demonstrated cross-domain need with a clear owner.
  Do not use a shared directory as the default home for uncertain behavior.

## Domain Growth and Integration

Add separate models, services, API handlers, commands, and tests when the domain
needs them. Keep HTTP validation and authorization at the API boundary; keep
state changes and transaction boundaries with the domain that owns them.

Call an explicit domain service or API when another domain owns the operation.
Review dependencies and data ownership before adding cross-domain references;
avoid circular dependencies and duplicate sources of truth. A domain boundary
inside the backend does not by itself require another deployable service.

## Related Documents

- [Standards index](README.md) - Repository conventions.
- [Application baseline](../adr/0005-aspnet-nextjs-application-baseline.md) - Service and persistence boundaries.
- [Identity and authorization](../adr/0006-identity-and-authorization.md) - Account and access boundaries.
- [Backend](../../services/backend/README.md) - Service setup and checks.
