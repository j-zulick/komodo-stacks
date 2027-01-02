# Changelog

All notable changes to this repo. Versions follow [Semantic Versioning](https://semver.org); merging a pull request
that adds a version section here tags and releases it.

## [Unreleased]

### Fixed
- The weekly drift check starts at 06:40 New York time on Mondays (was 07:40), before the daily engine check. A CAPTCHA in
  that check pauses Google for an hour or more, so a drift check after it could measure nothing.

### Added
- CI fails when a change to a SerpVet image in research-helpers names another version than SerpVet's own stack runs, so a
  pull request that waited can't put an older version on the server. An older version on purpose needs a reason on its line.

### Security
- n8n-compose: the Dockerfile names n8n 2.50.20 by digest (was 1.123.10), and the compose file gets the two settings
  version 2 needs (`N8N_RESTRICT_FILE_ACCESS_TO`, `N8N_PROXY_HOPS`). The server has run it since December 26, 2026; this
  only makes the files match, so a later deploy cannot start version 1 on a database that version 2 has changed.
  Going back to 1.x needs the database backup from before the update, not only the older image.

### Changed
- redis-stack is kept stopped: its container runs `true` and ends, so a deploy or a restart of the server doesn't start
  Redis. No client was seen in an 8-hour watch on December 25, 2026. The data volume stays, as long as nobody runs
  "Prune Containers" or "Prune System" on the server. Rollback: revert this change and deploy the stack.
- crawlee-stack runs crawlee-server 2.7.5-browser (was 2.7.2-browser, then 2.7.3-browser and 2.7.4-browser); sizing
  unchanged. See the crawlee-server v2.7.3, v2.7.4 and v2.7.5 release notes. Rollback: 2.7.4-browser.
- redis-firecrawl-stack: the image is named by exact version and digest, 7.4.12 (was the moving tag 7-alpine). It is the
  image the server already runs, so a later deploy cannot bring in another version by surprise.
- research-helpers: nli-scorer and camoufox-reader move from the SerpVet 1.1.7 to the 1.1.9 images, so they have the
  version SerpVet itself runs. Their source files are the same in both versions. Rollback: put `:1.1.7` back on both image
  lines, each ending with `# older SerpVet version on purpose: rollback`, and deploy those two services.
- research-helpers runs the published SerpVet 1.1.7 images for nli-scorer (transformers 5.25.0, was 5.22.2) and
  camoufox-reader (aiohttp 3.14.5, was 3.11.18; Camoufox 0.5.9, was 0.4.11; Playwright 1.62.0, was 1.52.0), instead of
  local builds from November. The new images carry no pip. Ports, limits and settings are unchanged; camoufox-reader
  gains a health check.
  Rollback: set the image lines to `local/nli-scorer:support-20261110` and
  `local/camoufox-reader:live-before-v1.2-20261115` (the same images that ran before, under tags still on the server),
  then deploy those two services. A plain revert is not enough: the `komodo-20261201` tags are gone. Keep the stopped
  `nli-scorer-pre-komodo` and `camoufox-reader-pre-komodo` containers, which hold those images. If the images are gone
  too, use the published SerpVet 1.1.2 images.
- research-helpers: research-extractor gets Debian's security updates, Chromium 156.0.8078.159 or newer among them. The
  build stops if an update is left over or a package is held back.
  It also drops the package folders its old base image left behind (npm, corepack, yarn and
  the old gateway's `node_modules`). They held outdated undici, tar, brace-expansion and domutils. The worker is Python
  and does not use them; Node itself and everything else in the image stay. The server builds the image on the first
  deploy.
  Rollback: set research-extractor's image line to `local/research-extractor:komodo-20261201`, remove its `build:` block
  and deploy that service. Keep the `research-extractor-old-image` container.
- research-helpers no longer has `research-extractor-old-image`. Since the deploy of December 27, 2026 it only slept, to
  keep the old image from the daily image cleanup, and it ran an image without Debian's newest security updates.
  Stopped, it keeps the image just as well. Stop that service, merge, then deploy the whole stack once, so that Komodo
  stops counting it. Keep the stopped container: research-extractor goes back to its image. Rollback: revert this change
  and deploy that service.
- research-helpers no longer has Byparr. SerpVet stopped using it on December 25, 2026, and nothing else is known to call
  it. Stop the `byparr` service, merge, then deploy the whole stack once, so that Komodo stops counting it. Its stopped
  container stays on the server. A deploy, a restart of the server and the daily image cleanup leave it alone.
  Rollback: revert this change and deploy the `byparr` service.

## [0.4.2] - 2026-12-25

### Changed
- crawlee-stack runs crawlee-server 2.7.2-browser (was 2.7.0-browser); sizing unchanged. See the crawlee-server
  v2.7.1 and v2.7.2 release notes. Rollback: 2.7.0-browser.
- crawlee-stack runs crawlee-server 2.7.0-browser (was 2.6.0-browser); sizing unchanged. It gets 15 seconds to stop, so
  a running crawl is answered first. See the crawlee-server v2.7.0 release notes. Rollback: 2.6.0-browser.
- crawlee-stack runs crawlee-server 2.6.0-browser (was 2.5.9-browser); sizing unchanged. See the crawlee-server
  v2.6.0 release notes. Rollback: 2.5.9-browser.
- research-helpers: byparr's image line names the published image it already runs, by digest. The old tag
  `local/byparr:komodo-20261201` no longer exists on the server, so recreating byparr would have failed.

## [0.4.1] - 2026-12-24

### Changed
- crawlee-stack runs crawlee-server 2.5.9-browser (was 2.5.8-browser); sizing unchanged. See the crawlee-server
  v2.5.9 release notes. Rollback: 2.5.8-browser.
- crawlee-stack runs crawlee-server 2.5.8-browser (was 2.5.7-browser); sizing unchanged. See the crawlee-server
  v2.5.8 release notes. Rollback: 2.5.7-browser.
- crawlee-stack runs crawlee-server 2.5.7-browser (was 2.5.6-browser); sizing unchanged. See the crawlee-server
  v2.5.7 release notes. Its health check now prints the /healthz answer (version, settings, crawl counts, memory in MB),
  so Komodo's container view shows it. Rollback: 2.5.6-browser.
- crawlee-stack runs crawlee-server 2.5.6-browser (was 2.5.5-browser); sizing unchanged. See the crawlee-server
  v2.5.6 release notes. Rollback: 2.5.5-browser.
- crawlee-stack runs crawlee-server 2.5.5-browser (was 2.5.4-browser); sizing unchanged. See the crawlee-server
  v2.5.5 release notes. Rollback: 2.5.4-browser.
- crawlee-stack runs crawlee-server 2.5.4-browser (was 2.5.3-browser); sizing unchanged. See the crawlee-server
  v2.5.4 release notes. Rollback: 2.5.3-browser.
- crawlee-stack runs crawlee-server 2.5.3-browser (was 2.5.1-browser); sizing unchanged. See the crawlee-server
  v2.5.3 release notes. Rollback: 2.5.1-browser.
- crawlee-stack runs crawlee-server 2.5.1-browser (was 2.5.0-browser); sizing unchanged. See the crawlee-server
  v2.5.1 release notes. Rollback: 2.5.0-browser.
- crawlee-stack runs crawlee-server 2.5.0-browser (was 2.4.0-browser); sizing unchanged. See the crawlee-server
  v2.5.0 release notes. Rollback: 2.4.0-browser.
- crawlee-stack runs crawlee-server 2.4.0-browser (was 2.3.2-browser); sizing unchanged. See the crawlee-server
  v2.4.0 release notes. Rollback: 2.3.2-browser.
- crawlee-stack runs crawlee-server 2.3.2-browser (was 2.3.1-browser); sizing unchanged. 2.3.2 moves Firecrawl calls to
  `/v2` (the self-hosted Firecrawl answers `/v1` with ENDPOINT_REMOVED since 2026-12-10, so renders and `mode=map` fell
  back to plain HTTP) and tightens the IPv6 address guard. Rollback: 2.3.1-browser.

## [0.4.0] - 2026-12-04

### Added
- server-c joins Komodo: its search index (YaCy) and local planning model are described by `stacks/search-index` and
  adopted in place without a restart (Komodo stack outside the sync, because its project name is a private host name).
  Ports stay on loopback and server-c's private address (variable `SERVER_C_PRIVATE_IP`); images are never pulled.

## [0.3.0] - 2026-12-03

### Added
- Scheduled public-site check: stack serpvet-site runs SerpVet's run-once `JOB=site` against the public site (pages,
  health, a search, its limits, blocked routes, and the visitor client refused every Google and paid route; no Google or
  paid call), and Procedure `serpvet-site-check` runs it daily at 06:25 New York time. Its own stack, like
  serpvet-monitor, so serpvet-ops keeps its job settings. Alerts go to the same webhook (`SERPVET_ALERT_WEBHOOK`).
- serpvet: PageVet page guard switched on through the stack Environment: `COMPOSE_PROFILES=public,pagevet`,
  `RESEARCH_PAGEVET_URL=http://pagevet:8790`, `RESEARCH_PAGEVET_REQUIRED=true` (a page the guard cannot check never
  reaches a model). Takes effect only with SerpVet's stack file carrying the `pagevet` service (PageVet 0.5.0 image,
  internal network, no published port).
- serpvet: the settings the SerpVet chats added live in the Komodo UI on Dec 3, so a sync keeps them:
  `RESEARCH_ANSWER_ENGINES_DAILY_USD=1` (the daily spend cap for the answer engines) and `GEMINI_API_KEY` from the
  secret variable `SERPVET_GEMINI_API_KEY` (grounded answers).

### Fixed
- serpvet's Environment carries the two settings SerpVet v0.24.0 added live on Dec 2: `RESEARCH_OPEN_ONLY_CLIENTS=public-site`
  (the public site's client may only use open searches) and `COMPOSE_PROFILES=public` (starts the public service). Without
  them, executing the live sync would turn the public site off and remove that restriction.

## [0.2.1] - 2026-12-01

### Fixed
- byparr's health check: `/health` launches a browser and took 7-16 s on server-a, so the 5 s timeout marked a working
  container unhealthy. It now runs every 15 minutes with a 30 s timeout like the original container, plus a 2 minute
  start period for the browser download on a fresh container.

### Live
- research-helpers runs nli-scorer, camoufox-reader, research-extractor and byparr under Komodo (Dec 1, 03:11-03:16 UTC).
  Each replaced container is kept stopped as `<name>-pre-komodo`. byparr fetched a test page through the new container.
- serpvet's Environment is in the live sync; with the variables filled in it is identical to what ran before, so
  nothing restarted.
- windmill and dify stacks exist in Komodo without a deploy; they show down until the agent can read their folders
  (see `sync-pending/README.md`).

## [0.2.0] - 2026-12-01

### Added
- Stack research-helpers (server-a): the four helper services the SerpVet gateway calls, which ran from `docker run`
  until now (support scoring, page extraction, browser reader, Byparr). Same container names, ports, limits and
  hardening; local images pinned by tag, never pulled. The go-live runbook adopts them one at a time, keeping each
  old container stopped as `<name>-pre-komodo` for rollback.
- serpvet's Environment carries the seven settings added live on Dec 1 (Google location, YaCy address, password and
  switch, local planner address, default engines, app address), each as a Komodo variable, so executing the live
  sync no longer resets them.
- Windmill and Dify are adopted in place as Komodo stacks with their files on the host (they hold credentials),
  documented in `sync-pending/README.md`.
- Scheduled SerpVet jobs: stacks serpvet-monitor (search-engine check) and serpvet-drift (results drift on the
  shopper queries), Git-backed to the SerpVet repo's run-once jobs compose with fixed Environments, and Komodo
  Procedures that run them daily at 07:10 and on Mondays at 07:40 New York time, switched on. Failures and changes
  alert through the n8n workflow "SerpVet alerts to email" (Komodo secret variable `SERPVET_ALERT_WEBHOOK`).
- Runbook sections for adopting `docker run` containers, adopting compose projects in place, and gated port changes.

### Changed
- The privacy scan accepts a short, named list of public identifiers that look random (the support scorer's
  Hugging Face model ID), with a test.
- crawlee-stack runs crawlee-server 2.3.1-browser (was 2.3.1 standard) so SerpVet 0.15.0 can crawl with render "browser" and
  desktop/mobile/tablet views: init process, 1 GB shared memory, 2 GB memory limit, 2 CPUs, 512 MB `/tmp`, 512 processes,
  2 Chromium pages at once. Deploy only with about 2 GB available on server-a. Rollback: the standard 2.3.1 image with
  the previous sizing.
- crawlee-stack moves to crawlee-server 2.3.1, the standard image (was 2.3.0; sizing unchanged, 768 MB). 2.3.1 fixes
  browser mode, which this stack doesn't use yet; it matches the release Hermes's deploy check expects. Rollback: 2.3.0 or 2.2.1.
- crawlee-stack runs crawlee-server 2.3.0, the standard image (was 2.2.1); sizing unchanged (768 MB). Rollback: set
  the tag back to 2.2.1 and Deploy. The `2.3.0-browser` image (Chromium, 2 GB, 1 GB shared memory, init) follows in a
  later pull request, once SerpVet v0.13.0 uses browser mode and server-a has the memory headroom.

### Not in this release
- server-c (YaCy and the local model): Komodo did not reach its agent, so its stacks wait until it shows Ok.
- n8n is on hold; its stack and files are unchanged.
- No firewall or published-port changes.

## [0.1.2] - 2026-11-30

### Fixed
- The sync checker uses the Docker executable it finds on PATH, including Homebrew Docker on Apple Silicon (#3).
- The README and go-live runbook explain that deploying a changed stack can restart its containers (#3).

### Changed
- serpvet ignores its one-shot `state-seed` service for stack health, so a seed that exited 0 no longer marks the
  stack unhealthy.
- Go-live runbook: how images are upgraded, for versions pinned here (crawlee-server bumps by pull request) and for
  stacks whose compose lives in another repo.

### Live
- serpvet is Git-backed to the SerpVet repo through the live sync. Its first deploy from the repo ran at 21:51 UTC:
  SerpVet 0.9.1 from main (65425f6), gateway healthy, the check job passing. SerpVet 0.9.2 (f0daadb) is released
  and its deploy from the repo follows.


## [0.1.1] - 2026-11-30

### Fixed
- The first deploy from the repo failed on a stack whose folder held the old pasted-in compose ("not a git
  repository"). redis-firecrawl-stack, redis-stack and crawlee-stack now reclone on deploy; they keep no files in
  their folders.
- Compose comments point at the per-stack sync files (`sync/stacks/<stack>.toml`).

### Added
- CI fails on `[[` in any file Komodo deploys from `stacks/` or in a sync-file comment. Komodo fills `[[NAME]]`
  anywhere in a deployed file, comments included, so a stray one fails the deploy or writes a secret value into the
  rendered file on the server. Variables belong only in a stack's TOML `environment`.

- The serpvet stack joins the sync (`sync/stacks/serpvet.toml`), Git-backed to the SerpVet repo's
  `deploy/komodo/serpvet.stack.yaml`; every value its Environment needs is a Komodo variable (nine new plain
  variables for host folders, sockets, allowed hosts and private-network addresses).
- serpvet-ops stays outside the sync on purpose: its Environment holds per-run job inputs (`sync-pending/README.md`).

### Changed
- Go-live runbook: a folder check before each cutover (state kept inside a stack's folder moves out first, which
  holds n8n-compose until its `local-files` has its own path), and a note that deploys pull newer patch releases of
  floating image tags.

### Live
- redis-firecrawl-stack is deployed from this repo (Redis 7.4.12; every Firecrawl service reconnected and healthy).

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
