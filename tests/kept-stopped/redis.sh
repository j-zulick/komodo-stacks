#!/usr/bin/env bash
# redis-stack, kept stopped: deploying it ends the running Redis, and another deploy, a restart of Docker and the daily
# cleanup leave it stopped with its data. Going back to the earlier file starts Redis with the same data.
# Restarts Docker, so it is for CI only. It uses the command Komodo runs, and a random password.
set -euo pipefail
[ "${CI:-}" = true ] || { echo "CI only: this restarts Docker and removes unused images and volumes."; exit 1; }
cd "$(dirname "$0")/../.."
random=$(openssl rand -hex 16); export REDIS_PASSWORD=${random} REDIS_BIND=127.0.0.1
old=$(mktemp); git show d7f7b92f87436613224355ac1aebe85f031ad5c4:stacks/redis-stack/compose.yaml > "$old"   # as it ran
c=redis-stack-cache-1
deploy() { docker compose -p redis-stack -f "$1" up -d; sleep 3; }
ask() { docker exec -e REDISCLI_AUTH="$REDIS_PASSWORD" "$c" redis-cli "$@"; }
answers() { timeout 2 bash -c 'exec 3<>/dev/tcp/127.0.0.1/6379' 2> /dev/null; }
is_stopped() {
  local s; s=$(docker inspect -f '{{.State.Status}} {{.State.ExitCode}} {{.RestartCount}} {{.HostConfig.RestartPolicy.Name}}' "$c")
  echo "$1: $s"; [ "$s" = "exited 0 0 no" ]
  if answers; then echo "port 6379 still answers"; exit 1; fi
}

deploy "$old"; answers; [ "$(ask SET kept yes)" = OK ]
deploy stacks/redis-stack/compose.yaml; is_stopped "deployed"
deploy stacks/redis-stack/compose.yaml; is_stopped "deployed again"
sudo systemctl restart docker; sleep 5; is_stopped "Docker restarted"
docker compose -p redis-stack start; sleep 2; is_stopped "Komodo's Start"
docker compose -p redis-stack restart; sleep 2; is_stopped "Komodo's Restart"
docker image prune -a -f > /dev/null; docker volume prune -a -f > /dev/null
docker image inspect -f '{{.RepoTags}}' redis:6.2-alpine; docker volume inspect -f '{{.Name}}' redis-stack_cache
deploy "$old"; answers; [ "$(ask GET kept)" = yes ]; echo "undone: Redis runs with its data"
docker compose -p redis-stack -f "$old" down
