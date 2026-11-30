# Going live: from UI-defined stacks to this repo

The stacks already run in Komodo, each with its compose pasted into the UI. Going live moves their definition into
this repo without changing what runs. Nothing is redeployed until the last step, and each stack is cut over on its own.

## 1. Variables (no effect on running containers)

Create every variable in [VARIABLES.md](VARIABLES.md) in **Settings › Variables**, secret ones marked Secret.
Done when each name exists. Values that only live in a stack today are moved, not retyped (see VARIABLES.md).

## 2. Server labels

Rename the servers to `server-a` and `server-b` (Servers › server › Config › Name). Stacks point at servers by id,
so running stacks are not affected; anything that addresses a server by name (scripts, procedures) is updated in the
same step. Done when both servers show **Ok** under their new names.

## 3. Preview sync (never executed)

**Syncs › New Resource Sync**

| Setting | Value |
|---|---|
| Name | `komodo-stacks-preview` |
| Mode | Git repo: `j-zulick/komodo-stacks`, branch `main` |
| Resource path | `sync` |
| Managed | off (Komodo UI edits are not written back to git) |
| Delete unmatched resources | off (resources not in the files are left alone) |
| Webhook | on, so a merge to `main` refreshes Pending |

Open it and read **Pending**; never press Execute on this one. Expected differences, per stack:

- the source changes from UI-defined to this repo (`repo`, `run_directory`, `file_paths`);
- environment lines change to `[[NAME]]` references.

Anything else (an image, port, volume or command that differs) is a mismatch: fix the repo by pull request, not the
server, and check again.

## 4. Cut over one stack at a time

Create a second sync, `komodo-stacks`, with the same settings but **no resource paths yet**. Then for each stack,
smallest first (redis-firecrawl-stack, redis-stack, crawlee-stack, firecrawl-stack, n8n-compose, then the build):

1. **Snapshot.** Export the stack's current TOML (stack › Export) to the operator's local vault and note the image
   digests of its running containers. This is the rollback.
2. **Compare.** The rendered compose (`docker compose config` with the variables filled in) must match the deployed
   one Komodo shows, apart from comments and ordering.
3. **Folder check.** The stack's folder on the server holds the old pasted-in compose, not a git clone, so the
   first deploy from the repo needs a fresh clone (`reclone = true` in the stack's TOML). A fresh clone deletes the
   folder first: anything the stack keeps there (n8n's `local-files`) moves to a path outside it, by its own
   pull request, before this step.
4. **Apply.** Add `sync/stacks/<stack>.toml` to the `komodo-stacks` resource paths; its Pending now shows only this
   stack. Execute.
5. **Deploy and check.** Deploy the stack. Done when every service is running, health checks read healthy, and the
   service answers its own check (crawl API `/healthz`, Firecrawl `/`, n8n `/healthz`, an authenticated
   `redis-cli ping`). Komodo pulls images on deploy, so a floating tag (`redis:7-alpine`) can move to a newer patch
   release here; the service's own check decides.
6. **Roll back if needed.** Remove the path, re-import the exported TOML, deploy, and run the same checks.

When every file is listed, set the `komodo-stacks` resource path to `sync` and delete the preview sync.

## 5. Live

When **Pending** is empty, the repo and Komodo agree. From then on:

```
pull request → CI (privacy scan, sync check, compose validation) → squash-merge
  → tag-on-merge tags vX.Y.Z and publishes the release notes
  → the sync webhook refreshes Pending → Execute → Deploy the changed stack → health check
```

## Upgrading an image

- **Images pinned here** (crawlee-server, Redis, n8n's base image): change the version in the stack's compose file
  by pull request; after merge, Execute the live sync if it shows a change, then Deploy and run the stack's check.
  New crawlee-server releases arrive this way: the release is announced, a pull request bumps
  `stacks/crawlee-stack/compose.yaml`, and the deploy is done when the container runs the new tag and reads healthy.
- **Stacks whose compose lives in another repo** (serpvet, firecrawl-stack): that repo's release is the upgrade.
  Deploy from Komodo once its images are published; a Deploy takes whatever the tracked branch holds at that moment.

## Rollback for the whole repo

Disable the Resource Sync. Stacks keep their last applied settings and keep running; re-import any exported TOML to
return a stack to its UI-defined form.
