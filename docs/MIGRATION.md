# Replace remote state from a local installation

`scripts/aws/restore-local-to-aws.sh` is an operator migration utility. It is
separate from routine EC2/Compose startup and is never invoked automatically by
those commands. The old `push-current-server.sh` name delegates to this guarded
entry point.

## Inspect without side effects

```bash
./scripts/aws/restore-local-to-aws.sh --plan
```

No Docker, AWS or SSH command is called in plan/help mode. Calling either entry
point with no arguments exits with usage and performs no migration.

## Replacement scope

An actual migration:

1. Starts the configured EC2 instance if needed and waits for SSH over the VPN.
2. Stops local auth/world services, starts local MariaDB and dumps the four
   default databases. Local auth/world services remain stopped afterwards.
3. Saves the local CMaNGOS image.
4. Syncs the local checkout with `rsync --delete`, including private `.env`
   and extracted data. It excludes Git history, Python cache, portfolio output,
   upstream sources, build output, logs and the raw local database directory.
   Destination files absent locally can be deleted.
5. Stops the remote stack, loads the image and **deletes remote `mysql/data`**.
6. Creates a new database directory, restores the local dump, updates grants and
   the realm address, then starts the remote stack.

This replaces target accounts, characters and world state. It also overwrites
target configuration. It is not an incremental code update and has no automatic
rollback or target backup.

## Before replacement

Verify the intended AWS stack, SSH target, local source state and image.
Independently back up the remote databases and private configuration outside
the target directory, and test that the backup can be restored. Stop concurrent
writers and reserve a maintenance window. Do not use this helper for a target
whose state must be retained.

Current defaults are a project-named SSH alias, paths under `/opt`, image
`wow-tbc-243/cmangos:master` and temporary archives under `/tmp`. They are generic
examples, not real host identifiers. The helper hard-codes the default database
names and its container healthcheck name. Its remote shell uses the default
paths unless the same overrides exist in the remote environment; local
`AWS_WOW_ROOT` / transfer/archive overrides are not forwarded automatically.
Use the documented defaults or review both halves of the script before adapting
it. This is source for review, not a general-purpose migration framework.

## Explicit execution

Only after verifying the target and independent recovery copy:

```bash
./scripts/aws/restore-local-to-aws.sh --replace-remote-state
```

The argument acknowledges replacement; it does not create a backup.
The portfolio preparation process does not run this command.

## Recovery

If migration fails, keep game services stopped while inspecting the failed
step. Recover using the independently tested target database/config backup
and its matching image. Do not rerun the replacement blindly: each run deletes
the target database directory again. No rollback has been tested as part of
this portfolio preparation.
