# Outside the sync on purpose

These stacks are in Komodo but not in the Resource Sync, each for a stated reason.

**serpvet-ops** (server-a) runs SerpVet's one-shot jobs on demand: benchmarks, SERP studies and checks. Its compose
comes from the SerpVet repo (`deploy/komodo/serpvet-ops.stack.yaml`), but its Environment holds the job to run and
that job's inputs (`JOB`, the question, test URLs), which change from run to run. A Resource Sync would reset them on
every execute, so this stack keeps its Environment in Komodo. The scheduled jobs use their own fixed-Environment
stacks instead (serpvet-monitor and serpvet-drift, in `sync/`).

**n8n-compose** (server-a) is on hold by the owner's decision. `stacks/n8n-compose` describes it, but the stack is
not cut over to the repo and nothing here changes it.

**windmill** and **dify** (server-a) are adopted in place. Each was started with `docker compose` from a folder on
the host whose compose and environment files hold credentials, so those files stay on the host instead of in this
public repo. Komodo manages each as a "files on host" stack that points at that folder, under the compose project
name the containers already carry (`windmill` and `docker`), so Komodo shows and controls the running containers
without recreating them. Their settings live in Komodo only:

| Komodo stack | Files on host | Run directory | File | Project name |
|---|---|---|---|---|
| windmill | yes | the Windmill folder on server-a | `docker-compose.yml` | `windmill` |
| dify | yes | Dify's `docker` folder on server-a | `docker-compose.yaml` | `docker` |

The Komodo agent on server-a runs in a container that mounts only its own folder, so it cannot read these two
folders yet: both stacks exist (created Dec 1, never deployed) but show as down while their containers run normally.
They become readable once the agent mounts each folder at the same path, a change to Komodo's own compose that
restarts only the agent. Until then, nobody deploys them from Komodo. Each stack writes its Komodo Environment to
`.komodo-stack.env`, so a future deploy can never overwrite the project's own `.env`.

Moving either into the sync means first taking its credentials out of the host files into Komodo variables.
That is a later release.

**The search index and planner** (server-c) run from `stacks/search-index/compose.yaml` in this repo, but the Komodo
stack stays outside the sync: Komodo must run it under the compose project name the containers already carry, which is
a private host name and so can't be written here. The Komodo stack is Git-backed to this repo with that project name,
`auto_pull` off and `PRIVATE_BIND` from the variable `SERVER_C_PRIVATE_IP`. It was created without a deploy, so Komodo
lists the running containers under it and nothing restarted. Its first deploy from the repo is a gated step
(`docs/GO-LIVE.md`).
