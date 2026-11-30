# Changelog

All notable changes to this repo. Versions follow [Semantic Versioning](https://semver.org); merging a pull request
that adds a version section here tags and releases it.

## [0.1.0] - 2026-11-30

### Added
- Compose files for the Komodo stacks crawlee-stack, n8n-compose, redis-stack and redis-firecrawl-stack, and the
  stack settings for firecrawl-stack (whose compose lives in the Firecrawl fork).
- Komodo Resource Sync TOML, one file per stack and build, with servers as generic labels and every secret as a
  Komodo variable.
- SerpVet stacks declared in `sync-pending/` until the SerpVet repo carries their live compose files.
- Inventory of every stack on the three servers, the variables list, and a go-live runbook: preview sync, snapshot,
  one stack at a time, health checks and rollback.
- CI: privacy scan (IPs, home paths, emails, key-shaped strings, literal secrets, hashed private names), sync check
  with compose validation, gitleaks over the full history, and tag-on-merge releases.

### Changed (against the stacks as they ran before)
- Secrets that were written into stack settings move to Komodo secret variables; the Redis password that was inline
  in the redis-stack command now comes from a variable.
- Host-specific values (secret file folder, public addresses, n8n domain and time zone) come from Komodo variables.
- The n8n port is bound to loopback, as the running container already is; the n8n Dockerfile drops a build-tools
  install that was removed again in the same image.
