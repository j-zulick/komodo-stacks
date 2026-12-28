# Komodo variables

Stacks in [`sync/`](../sync) refer to these by name as `[[NAME]]`. Values live only in Komodo
(**Settings › Variables**); secret ones are write-only there and are never written to this repo, a chat or a log.
`scripts/check_sync.py` fails CI if a stack uses a name that is not in this table.

| Name | Secret | Used by | What it holds |
|---|---|---|---|
| `SERVER_C_PRIVATE_IP` | no | search-index (server-c) | server-c's private-network address, the only non-loopback address its ports bind to (kept out of this public repo) |
| `SERVER_A_SECRETS_DIR` | no | crawlee-stack | Host folder on server-a that holds the crawl token and Firecrawl key files (mode 400) |
| `FIRECRAWL_PUBLIC_URL` | no | crawlee-stack | HTTPS address of the self-hosted Firecrawl API |
| `N8N_DOMAIN_NAME` | no | n8n-compose | Domain n8n is served under |
| `N8N_SUBDOMAIN` | no | n8n-compose | Subdomain n8n is served under |
| `N8N_TIMEZONE` | no | n8n-compose | Time zone n8n's schedule triggers use (an IANA name) |
| `REDIS_STACK_PASSWORD` | yes | redis-stack | Redis password. Not used while redis-stack is kept stopped; needed to run it again |
| `REDIS_STACK_BIND` | no | redis-stack | Host address the Redis port binds to (`127.0.0.1` unless a remote client needs it). Not used while redis-stack is kept stopped |
| `FIRECRAWL_REDIS_PASSWORD` | yes | firecrawl-stack, redis-firecrawl-stack | Password for Firecrawl's Redis (both stacks use the same one) |
| `FIRECRAWL_OPENAI_API_KEY` | yes | firecrawl-stack | Model key for Firecrawl's extract features |
| `FIRECRAWL_BULL_AUTH_KEY` | yes | firecrawl-stack | Password for Firecrawl's queue admin page |
| `FIRECRAWL_POSTGRES_PASSWORD` | yes | firecrawl-stack | Password for Firecrawl's queue database |
| `SERPVET_SEARXNG_SECRET` | yes | serpvet | SearXNG secret key |
| `SERPVET_OPENROUTER_API_KEY` | yes | serpvet | Model key for SerpVet research answers |
| `SERPVET_SECRETS_DIR` | no | serpvet, serpvet-monitor, serpvet-drift, serpvet-site | Host folder with the gateway's client tokens |
| `SERPVET_APP_SECRETS_DIR` | no | serpvet, serpvet-site | Host folder with the web apps' gateway tokens (serpvet-site reads the visitor token, read-only) |
| `SERPVET_SEED_STATE_DIR` | no | serpvet | Host folder the one-shot state seed copies from |
| `SERPVET_EXTRACTOR_DIR` | no | serpvet, research-helpers | Host folder shared with the page-extractor worker |
| `SERPVET_RESEARCH_WORKER_SOCKET` | no | serpvet | Socket path of the extractor worker |
| `SERPVET_RESEARCH_BROKER_SOCKET` | no | serpvet | Socket path of the extractor broker |
| `SERPVET_RESEARCH_ALLOWED_HOSTS` | no | serpvet | Host names the gateway answers to |
| `SERPVET_CRAWLEE_URL` | no | serpvet | Address of the crawl API on the private network |
| `SERPVET_NLI_URL` | no | serpvet | Address of the support-scoring service on the private network |
| `SERPVET_GOOGLE_LOCATION` | no | serpvet | Default place SerpVet uses for Google searches |
| `SERPVET_YACY_URL` | no | serpvet | Address of the self-hosted YaCy index on the private network |
| `SERPVET_GEMINI_API_KEY` | yes | serpvet | Gemini API key for grounded answers |
| `SERPVET_YACY_PASSWORD` | yes | serpvet | YaCy admin password |
| `SERPVET_YACY_DISABLED` | no | serpvet | Switch that turns the YaCy engine off without a redeploy of the code |
| `SERPVET_PLANNER_URL` | no | serpvet | Address of the local planning model on the private network |
| `SERPVET_RESEARCH_ENGINES` | no | serpvet | Search engines SerpVet queries by default |
| `SERPVET_APP_URL` | no | serpvet | Address the gateway uses to reach the web app |
| `SERPVET_BENCH_OUT_DIR` | no | serpvet-monitor, serpvet-drift, serpvet-site | Host folder the run-once jobs write their results to |
| `SERPVET_ALERT_WEBHOOK` | yes | serpvet-monitor, serpvet-drift, serpvet-site | n8n webhook that emails a failure or change found by a scheduled job |

## Adding or changing a value

- **From the Mac vault:** the credentials sync script copies named keys from the local secrets file into Komodo as
  secret variables and prints names only.
- **A value that exists only in a stack today:** move it in the Komodo UI (Settings › Variables › New, mark Secret,
  paste), then change the stack's environment line to `[[NAME]]`. The deployed result is the same; only where the value
  is stored changes.
