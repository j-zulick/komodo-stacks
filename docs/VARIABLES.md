# Komodo variables

Stacks in [`sync/`](../sync) refer to these by name as `[[NAME]]`. Values live only in Komodo
(**Settings › Variables**); secret ones are write-only there and are never written to this repo, a chat or a log.
`scripts/check_sync.py` fails CI if a stack uses a name that is not in this table.

| Name | Secret | Used by | What it holds |
|---|---|---|---|
| `SERVER_A_SECRETS_DIR` | no | crawlee-stack | Host folder on server-a that holds the crawl token and Firecrawl key files (mode 400) |
| `FIRECRAWL_PUBLIC_URL` | no | crawlee-stack | HTTPS address of the self-hosted Firecrawl API |
| `N8N_DOMAIN_NAME` | no | n8n-compose | Domain n8n is served under |
| `N8N_SUBDOMAIN` | no | n8n-compose | Subdomain n8n is served under |
| `N8N_TIMEZONE` | no | n8n-compose | Time zone n8n's schedule triggers use (an IANA name) |
| `REDIS_STACK_PASSWORD` | yes | redis-stack | Redis password |
| `REDIS_STACK_BIND` | no | redis-stack | Host address the Redis port binds to (`127.0.0.1` unless a remote client needs it) |
| `FIRECRAWL_REDIS_PASSWORD` | yes | firecrawl-stack, redis-firecrawl-stack | Password for Firecrawl's Redis (both stacks use the same one) |
| `FIRECRAWL_OPENAI_API_KEY` | yes | firecrawl-stack | Model key for Firecrawl's extract features |
| `FIRECRAWL_BULL_AUTH_KEY` | yes | firecrawl-stack | Password for Firecrawl's queue admin page |
| `FIRECRAWL_POSTGRES_PASSWORD` | yes | firecrawl-stack | Password for Firecrawl's queue database |
| `SERPVET_SEARXNG_SECRET` | yes | serpvet (pending) | SearXNG secret key |
| `SERPVET_OPENROUTER_API_KEY` | yes | serpvet (pending) | Model key for SerpVet research answers |

## Adding or changing a value

- **From the Mac vault:** the credentials sync script copies named keys from the local secrets file into Komodo as
  secret variables and prints names only.
- **A value that exists only in a stack today:** move it in the Komodo UI (Settings › Variables › New, mark Secret,
  paste), then change the stack's environment line to `[[NAME]]`. The deployed result is the same; only where the value
  is stored changes.
