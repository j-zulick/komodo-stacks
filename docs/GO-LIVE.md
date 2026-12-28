# Going live: from UI-defined stacks to this repo

The stacks already run in Komodo, each with its compose pasted into the UI. The cutover moves their definitions into
this repo and redeploys one stack at a time. Deploying a changed stack can restart its containers.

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
  or Dockerfile by pull request, and the digest too where one is given (Docker follows the digest); after merge, Execute the live sync if it shows a change, then Deploy and run the stack's check.
  New crawlee-server releases arrive this way: the release is announced, a pull request bumps
  `stacks/crawlee-stack/compose.yaml`, and the deploy is done when the container runs the new tag and reads healthy.
- **Stacks whose compose lives in another repo** (serpvet, firecrawl-stack): that repo's release is the upgrade.
  Deploy from Komodo once its images are published; a Deploy takes whatever the tracked branch holds at that moment.

## Adopting containers started with `docker run` (research-helpers, 0.2.0)

The four helper containers were started by hand, each with its own name, ports and limits. The stack keeps those
names, so the old container must be out of the way before Komodo can start its copy. One service at a time,
smallest risk first (byparr, which nothing called; nli-scorer; camoufox-reader; research-extractor last). Byparr has
since been taken out of the stack:

1. **Snapshot.** Save `docker inspect <name>` to the operator's local vault and note the image ID it runs.
2. **Pin the image.** Tag the image ID the container runs (from `docker inspect`, not its configured tag, which has
   since moved for two of the four) with the tag the compose file uses (`local/<name>:komodo-20261201`), so the
   stack runs exactly the code that runs now. The stack never pulls (`auto_pull = false`).
3. **Stop and rename.** `docker stop <name>`, then `docker rename <name> <name>-pre-komodo`. The old container is
   kept, not removed.
4. **Deploy that one service** (Deploy with only that service selected).
5. **Check.** Check from the Docker bridge address, not `127.0.0.1`: the Komodo agent runs in its own container.
   Done when the container runs with its health check healthy (byparr `/health` plus one real fetch, nli-scorer `/healthz`),
   camoufox-reader answers on its port, and research-extractor's socket appears in the shared folder and the
   SerpVet gateway's own health check stays green.
6. **Roll back if needed.** Stop the new container (`docker stop <name>`), rename it aside, rename
   `<name>-pre-komodo` back and `docker start` it; run the same check.

The `*-pre-komodo` containers stay stopped until the owner reviews every release; nothing is deleted before that.

## Adopting a compose project in place (windmill, dify)

Both run from compose folders on server-a whose files hold credentials, so they stay out of the sync
(`sync-pending/README.md`). In Komodo, create a stack with **Files on host** on, the run directory set to that
folder, the compose file named, and the project name the containers already carry (`windmill`, `docker`). Set the
Environment file name to `.komodo-stack.env` so a deploy never overwrites the project's own `.env`. Save it without
deploying. The agent must be able to read the folder at the same path (Komodo's agent container mounts only its own
folder by default); until it can, the stack shows down while its containers keep running. Done when the stack lists
the running containers and nothing restarted. Deploying it later re-runs `docker compose up -d` in the same folder.

## Adopting server-c's search index and planner in place

`stacks/search-index/compose.yaml` reproduces the running project on server-c (same images, command, ports, limits,
health check and volume names). In Komodo, create a stack on server-c, Git-backed to this repo with run directory
`stacks/search-index`, the project name the containers already carry, `auto_pull` off and
`PRIVATE_BIND=[[SERVER_C_PRIVATE_IP]]` in its Environment. Save it without deploying. Done when the stack lists both
containers running and their start times are unchanged.

The first deploy from the repo recreates the two containers (a short outage of YaCy and the planner; the index and the
model cache stay in their volumes). Do it as its own gated step at a time agreed with the SerpVet chats: deploy `yacy`
alone and check it answers on its port, then `model` alone and check `/health`, then confirm SerpVet's research still
works. The stack never pulls, so the deploy runs the images already on the host.



No firewall or published-port change ships in 0.2.0. A port is closed only after a check shows nothing uses it,
as its own gated step: record the current rule, apply the change, confirm every service that uses the host still
answers, and restore the recorded rule if anything fails.

## Rollback for the whole repo

Disable the Resource Sync. Stacks keep their last applied settings and keep running; re-import any exported TOML to
return a stack to its UI-defined form.
