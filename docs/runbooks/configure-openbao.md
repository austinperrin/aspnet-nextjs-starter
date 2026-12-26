# Configure OpenBao for Backend Development

[Docs](../README.md) > [Runbooks](README.md) > Configure OpenBao

## Objective and Prerequisites

Use this procedure to deliver the backend's runtime configuration through the
OpenBao reference in [ADR-0002](../adr/0002-secret-management.md). An OpenBao
Agent authenticates with AppRole and renders a private file. The backend reads
that file at startup; it does not receive an OpenBao token.

You need an OpenBao server with persistent storage, HTTPS and a trusted CA,
an authorized operator, OpenBao CLI and Agent, Python 3.9 or newer, and a
project-scoped PostgreSQL database and role. Use separate development and
production credentials. Do not use an in-memory development server for real
credentials. Follow the [backend setup](../../services/backend/README.md) for
the SDK and database commands.

## Manager Preparation

1. Have an authorized operator prepare a KV version 2 mount named `app` and a
   dedicated record at `app/data/backend`. Isolate the mount for the environment.
   Store only the configuration needed by this backend.
2. Enter the following fields through a protected manager interface. Keep live
   values out of Git, shell arguments, logs, and project-local files.

   | Field | Purpose |
   | :--- | :--- |
   | `databaseConnection` | Connection string for this environment's PostgreSQL role and database |
   | `protectionApplication` | Stable data protection application name for this environment |
   | `protectionCertificatePfx` | Base64-encoded PKCS#12 bundle containing the protection certificate and RSA private key |
   | `protectionCertificatePassword` | Bundle password; an empty string is allowed |
   | `previousCertificates` | Optional array of objects with the same certificate and password fields for earlier keys |

   Keep the database credential and certificate material separate from future
   factor-encryption keys. Retain the certificate and key-ring backups needed for
   recovery. The [backend configuration](../../services/backend/README.md#runtime-configuration-and-database-setup)
   describes startup and platform constraints.
3. Configure an AppRole for each developer or workload with read access limited
   to `app/data/backend`. A minimal record policy is:

   ```hcl
   path "app/data/backend" {
     capabilities = ["read"]
   }
   ```

   Do not use a root token for the agent. The operator owns issuance, audit,
   revocation, token renewal, and manager recovery. Test that the role cannot
   read unrelated records. Give deployments a workload identity and review its
   authentication method and access separately.
4. Obtain an authorized role ID and a short-lived secret ID in separate private
   files outside the repository. Each file must belong to the current user, deny
   group and other access, and have an absolute path without symbolic links.
   Deliver the files securely without pasting their contents into commands.
   Agent removes the secret ID file after reading it. Arrange for a new secret ID
   before another start or reauthentication if the original cannot be reused;
   do not place a shared, long-lived bootstrap credential in the repository.

## Start and Verify

From the repository root, start a setup shell through the agent. Replace the
server address and file paths with your authorized values; omit `--ca-cert`
when the server certificate chains to a system-trusted CA:

```sh
python3 services/backend/openbao/run-with-agent.py \
  --address https://YOUR_OPENBAO_HOST:8200 \
  --ca-cert /absolute/path/to/trusted-ca.pem \
  --role-id-file /absolute/private/path/role-id \
  --secret-id-file /absolute/private/path/secret-id \
  -- bash
```

The launcher creates a fresh private temporary directory outside the repository,
starts the agent without a token sink, and runs the command only after the agent
renders its file. Inside the setup shell, follow the migration, role, and
administrator commands in the [backend README](../../services/backend/README.md#runtime-configuration-and-database-setup).
Administrator setup requires an interactive terminal and password screening
service access. Exit the shell when finished; the launcher stops the agent and
removes its temporary directory. Do not print or open the rendered file to inspect
its contents.

For an API session, obtain another secret ID if needed and invoke the same
launcher with the API command after `--` instead of `bash`:

```sh
python3 services/backend/openbao/run-with-agent.py \
  --address https://YOUR_OPENBAO_HOST:8200 \
  --ca-cert /absolute/path/to/trusted-ca.pem \
  --role-id-file /absolute/private/path/role-id \
  --secret-id-file /absolute/private/path/secret-id \
  -- dotnet services/backend/Backend.Api/bin/Debug/net10.0/Backend.Api.dll
```

Check `GET /api/health/live/` and the API's readiness after database setup. The
launcher stops its direct child if Agent exits and cleans its files on normal exit
or handled termination. Commands that spawn separate processes must also manage
their descendants. A forced kill or machine failure can leave a directory behind;
after confirming the processes have stopped, inspect and remove only the
affected `backend-openbao-*` directory. Use memory-backed temporary storage when
available; deleting a file from persistent storage does not guarantee erasure.

## Rotation and Recovery

The API loads the rendered values once. An Agent refresh does not reload a running
API: restart it with authorized bootstrap material after changing configuration.
If Agent keeps retrying during a manager outage, the API retains its loaded
configuration; if Agent exits, the launcher stops the child. Expired PostgreSQL
credentials can cause readiness failure, and automatic connection replacement
is not yet implemented.

Retain previous protection certificates in the manager record until every stored
key that needs them is no longer required. Test key-ring and certificate backup,
recovery, and session continuity before relying on a rotation; these operational
paths are not yet fully verified. The disposable database checks cover encrypted
key-record restoration and certificate replacement across processes, not a full
database restore or user-session recovery. On suspected exposure, follow the
[credential exposure procedure](secret-rotation.md), revoke affected access,
and provision replacements through the manager. Coordinate manager recovery,
renewal, and removal of a developer's access with the operator.

## Related Documents

- [Secret management](../adr/0002-secret-management.md) - Delivery and protection decision.
- [Backend](../../services/backend/README.md) - Runtime fields and setup commands.
- [Credential exposure response](secret-rotation.md) - Containment and rotation procedure.
- [Roadmap](../roadmap/README.md) - Implementation and verification status.
