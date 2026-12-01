# Inventory

Every container stack on the three servers, as found on 2026-11-30 through Komodo's API (read only).
Servers carry generic labels here; the private names, addresses and sizes are kept out of this public repo.

| Server | Role | In Komodo |
|---|---|---|
| server-a | Main host: Komodo Core, automation, research services | yes |
| server-b | Firecrawl worker | yes |
| server-c | Self-hosted search index (YaCy) and a local model, on server-a's private network | joining in 0.2.0 |

## Managed from this repo (0.1.0)

| Stack | Server | Source of its compose | Notes |
|---|---|---|---|
| crawlee-stack | server-a | `stacks/crawlee-stack` | crawlee-server 2.3.1-browser (Chromium: 2 GB, 1 GB shm, init; rollback: 2.3.1 standard); secrets mounted read-only from files |
| n8n-compose | server-a | `stacks/n8n-compose` | n8n 1.123.10 built from the pinned Dockerfile |
| redis-stack | server-a | `stacks/redis-stack` | password from a secret variable; port bind set by a variable |
| firecrawl-stack | server-b | Firecrawl fork (`j-zulick/firecrawl`) | the fork keeps its own compose; this repo holds the stack settings |
| redis-firecrawl-stack | server-b | `stacks/redis-firecrawl-stack` | on Firecrawl's network, no published port |
| build n8n-custom | server-a | `stacks/n8n-compose/Dockerfile` | same Dockerfile as the stack |
| serpvet | server-a | SerpVet repo (`deploy/komodo/serpvet.stack.yaml`) | Git-backed since 0.1.1; every Environment value is a Komodo variable; follows SerpVet main, so deploy only after a release's images are published |

## In Komodo, deliberately outside the sync

| Stack | Server | Why |
|---|---|---|
| serpvet-ops | server-a | Git-backed to the SerpVet repo, but its Environment holds per-run job inputs; see [`sync-pending/README.md`](../sync-pending/README.md) |

## Running outside Komodo (moved under it in 0.2.0, one at a time)

| Group | Server | Containers | Plan |
|---|---|---|---|
| Windmill | server-a | server, 4 workers, LSP, Postgres | stack `windmill` from upstream compose, pinned image digest |
| Dify | server-a | api, worker, web, sandbox, Postgres, Redis, Weaviate, SSRF proxy, SearXNG | stack `dify`; confirm it is still used before moving it |
| Research helpers | server-a | byparr, camoufox-reader, nli-scorer, research-extractor, web-search-health runner | stack `research-helpers`; confirm which are still called now that SerpVet runs its own reader |
| Orphan | server-a | a Traefik container left over from an older n8n compose | the current n8n compose no longer defines it; remove it after confirming nothing routes through it |
| Komodo itself | server-a | core, MongoDB, periphery | documented, deliberately not managed by Komodo (a bad deploy could lock Komodo out of itself) |

## Stopped containers kept for rollback

Older gateway, research app, reader, extractor and crawler containers (`*-before-*`, `*-old`, `keep-*`) are stopped
and kept as rollback points. They are left alone until the stack that replaced each one has been healthy for 7 days.

## Not found on these servers

No self-hosted Langfuse and no Hermes containers run on server-a or server-b; server-c is checked when it joins
Komodo in 0.2.0.
