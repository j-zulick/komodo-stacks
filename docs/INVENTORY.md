# Inventory

Every container stack on the three servers, read through Komodo's API (read only). Last checked 2026-12-03.
Servers carry generic labels here; the private names, addresses and sizes are kept out of this public repo.

| Server | Role | In Komodo |
|---|---|---|
| server-a | Main host: Komodo Core, automation, research services | yes |
| server-b | Firecrawl worker | yes |
| server-c | Self-hosted search index (YaCy) and a local model, on server-a's private network | yes (since Dec 3) |

## Managed from this repo (live Resource Sync)

| Stack | Server | Source of its compose | Notes |
|---|---|---|---|
| crawlee-stack | server-a | `stacks/crawlee-stack` | crawlee-server 2.7.4-browser (Chromium: 2 GB, 1 GB shm, init; rollback: 2.7.3-browser); secrets mounted read-only from files |
| research-helpers | server-a | `stacks/research-helpers` | support scoring and browser reader (SerpVet 1.1.7 images; rollback: see the changelog), page extraction. Byparr and `research-extractor-old-image`: stopped and taken out, both containers kept; the second holds the image page extraction is built from |
| serpvet | server-a | SerpVet repo (`deploy/komodo/serpvet.stack.yaml`) | every secret or host-specific Environment value is a Komodo variable; public site on (profile `public`); PageVet page guard required (profile `pagevet`, internal network, no published port); answer engines capped at $1/day; deploy only after a release's images are published |
| serpvet-monitor | server-a | SerpVet repo (`deploy/komodo/serpvet-ops.stack.yaml`) | run-once search-engine check, started daily by Procedure `serpvet-engine-check` |
| serpvet-drift | server-a | SerpVet repo (`deploy/komodo/serpvet-ops.stack.yaml`) | run-once results drift check, started weekly by Procedure `serpvet-drift-check` |
| serpvet-site | server-a | SerpVet repo (`deploy/komodo/serpvet-ops.stack.yaml`) | run-once public-site check (JOB=site against the public site), started daily by Procedure `serpvet-site-check` |
| firecrawl-stack | server-b | Firecrawl fork (`j-zulick/firecrawl`) | the fork keeps its own compose; this repo holds the stack settings |
| redis-firecrawl-stack | server-b | `stacks/redis-firecrawl-stack` | on Firecrawl's network, no published port |
| redis-stack | server-a | `stacks/redis-stack` | kept stopped, with its data: a deploy does not start Redis. Read its compose file before any cleanup on the server |
| build n8n-custom | server-a | `stacks/n8n-compose/Dockerfile` | same Dockerfile as the n8n stack |

## In Komodo, deliberately outside the sync

| Stack | Server | Why |
|---|---|---|
| search index and planner | server-c | `stacks/search-index`, run in Komodo under the compose project name the containers already carry (a private host name, so it stays out of this repo); adopted in place Dec 3, never pulls |
| n8n-compose | server-a | on hold by the owner's decision; `stacks/n8n-compose` describes it, but it is not cut over |
| serpvet-ops | server-a | Git-backed to the SerpVet repo, but its Environment holds per-run job inputs |
| windmill | server-a | adopted in place in 0.2.0: its compose and settings stay in their folder on the host, which holds credentials |
| dify | server-a | adopted in place in 0.2.0, same reason |

See [`sync-pending/README.md`](../sync-pending/README.md).

## Running outside Komodo

| Group | Server | Containers | Plan |
|---|---|---|---|
| Web-search health runner | server-a | one container that hands its reports to n8n | stays as is while n8n is on hold |
| Orphan | server-a | a Traefik container left over from an older n8n compose | the current compose no longer defines it; it is stopped only after a check shows nothing routes through it |
| Komodo itself | server-a | core, MongoDB, periphery | documented, deliberately not managed by Komodo (a bad deploy could lock Komodo out of itself) |

## server-c

Komodo reaches server-c's agent over the private network since Dec 3 (its first add failed on Dec 1 because the agent
only allowed the plain IPv4 form of Core's address; it now allows both forms). Its one compose project (YaCy and the
local planning model) is described by `stacks/search-index`. SerpVet calls both directly over the private network
(`SERPVET_YACY_URL`, `SERPVET_PLANNER_URL`); YaCy's admin password is a Komodo secret (`SERPVET_YACY_PASSWORD`).

## Stopped containers kept for rollback

Older gateway, research app, reader and extractor containers (`*-before-*`, `keep-*`) are stopped and kept as
rollback points. The research-helpers cutover keeps each replaced container stopped as `<name>-pre-komodo`.
Nothing is deleted until the owner has reviewed every release.

## Not found on these servers

No self-hosted Langfuse and no Hermes containers run on server-a or server-b.
