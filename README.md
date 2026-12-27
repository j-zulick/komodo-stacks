# komodo-stacks

How I run my servers: every container stack as a file, deployed by [Komodo](https://komo.do) from this repo.
A merged pull request is the only way a stack changes, secrets never leave Komodo, and CI blocks anything private
from reaching this public repo.

```mermaid
flowchart LR
  dev["Pull request"] --> ci{"CI<br/>privacy scan · sync check · compose validation"}
  ci -- green --> merge["Squash-merge to main"]
  merge --> tag["tag-on-merge<br/>tags vX.Y.Z, publishes release notes"]
  merge --> hook["Webhook"]
  hook --> core["Komodo Core<br/>Resource Sync reads sync/"]
  vars[("Komodo Variables<br/>secrets, write-only")] -. "[[NAME]]" .-> core
  core -- "deploy" --> a["server-a<br/>crawl API · research gateway · helpers · Redis"]
  core -- "deploy" --> b["server-b<br/>Firecrawl · Redis"]
  core -- "deploy" --> c["server-c<br/>search index · local model"]
  a <-. "private network" .-> c
```

## Layout

| Path | What |
|---|---|
| [`stacks/<stack>/`](stacks) | one compose file per Komodo stack (plus a Dockerfile where the stack builds one) |
| [`sync/`](sync) | Komodo Resource Sync TOML, one file per stack or build: which server, which folder, which variables |
| [`sync-pending/`](sync-pending) | stacks kept outside the sync on purpose, and why |
| [`docs/INVENTORY.md`](docs/INVENTORY.md) | every stack on every server, managed or not, and the plan for each |
| [`docs/VARIABLES.md`](docs/VARIABLES.md) | every Komodo variable the stacks use, by name, and whether it is secret |
| [`docs/GO-LIVE.md`](docs/GO-LIVE.md) | A staged cutover with a preview, snapshot, one stack at a time, health checks, and rollback. Deploying a changed stack can restart its containers. |
| [`scripts/`](scripts) | the CI checks, runnable locally |

## Release to live

1. **Change** a compose file or a stack's TOML on a branch and add a `## [X.Y.Z] - YYYY-MM-DD` section to
   [CHANGELOG.md](CHANGELOG.md).
2. **CI** runs on the pull request:
   - `scripts/check_public.py` fails on IP addresses, home-directory paths, email addresses, key-shaped strings,
     literal secret values and a hashed list of private names;
   - `scripts/check_sync.py` checks that every stack's folder and files exist, servers use generic labels, secrets are
     Komodo variables listed in VARIABLES.md, and `docker compose config` accepts each file with its stack's
     environment;
   - gitleaks scans the full history.
   - `scripts/check_helper_versions.py` fails when a change to a SerpVet image in `research-helpers` names another version
     than SerpVet's own stack runs.
3. **Merge.** Once CI passes on `main`, `tag-on-merge` tags `vX.Y.Z` and publishes the release notes from the
   changelog. Nobody pushes tags by hand.
4. **Komodo** sees the new commit through the sync webhook. Its **Pending** tab shows exactly which stacks change;
   Execute applies them and Deploy rolls out the changed stack, which counts as live once its health checks read healthy.
5. **Roll back** by reverting the pull request (or redeploying the previous tag's files).

## Secrets

Compose files read secrets from `${NAME}` (or from files mounted read-only); each stack's environment maps those to
Komodo variables written as `[[NAME]]`. Komodo fills them in at deploy time. Values exist only in Komodo's
write-only secret variables, never in git, a chat or a build log.

## Security choices

- Services listen on `127.0.0.1` or the Docker bridge, with a reverse proxy in front; nothing is published straight
  to the internet.
- Containers run read-only where the software allows, with all Linux capabilities dropped and
  `no-new-privileges`, plus memory, CPU and process limits.
- Servers are reached by Komodo over the private network; their addresses are not in this repo.
- Komodo itself is installed separately and isn't managed by Komodo, so a bad deploy can't lock it out of itself.

## Run the checks locally

```bash
scripts/check-local.sh               # all of these, before every push; the pre-push hook refuses files that did not pass
python3 scripts/check_public.py      # privacy scan of every tracked file
python3 scripts/check_sync.py        # sync files vs stacks (validates compose too if Docker is installed)
python3 scripts/check_helper_versions.py  # SerpVet image versions, last commit against its parent (reads GitHub)
python3 -m unittest discover tests   # privacy and sync checker tests
```

## License

[Apache-2.0](LICENSE)
