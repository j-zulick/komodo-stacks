#!/usr/bin/env bash
# A service that is stopped and then taken out of its compose file, as Byparr was: a deploy and a restart of Docker leave
# it stopped, the daily image cleanup keeps its image, and putting it back in the file starts it again.
# Restarts Docker, so it is for CI only. It uses the commands Komodo runs, on small stand-in images.
set -euo pipefail
[ "${CI:-}" = true ] || { echo "CI only: this restarts Docker and removes unused images."; exit 1; }
cd "$(mktemp -d)"
service() { printf '  %s:\n    image: %s\n    container_name: %s\n    command: ["sleep", "infinity"]\n    init: true\n    restart: unless-stopped\n' "$1" "$2" "$1"; }
{ echo "services:"; service kept alpine:3.22; service removed busybox:1.37; } > before.yaml
{ echo "services:"; service kept alpine:3.22; } > after.yaml
state() { docker inspect -f '{{.State.Status}}' "$1"; }
expect() { local s; s="$(state kept) $(state removed)"; echo "$1: kept and removed are $s"; [ "$s" = "$2" ]; }

docker compose -p trial -f before.yaml up -d;         expect "before" "running running"
docker compose -p trial stop removed;                 expect "stopped" "running exited"
docker compose -p trial -f after.yaml up -d;          expect "deployed without it" "running exited"
sudo systemctl restart docker; sleep 5;               expect "Docker restarted" "running exited"
docker image prune -a -f > /dev/null; docker image inspect -f '{{.RepoTags}}' busybox:1.37
docker compose -p trial -f before.yaml up -d removed; expect "undone" "running running"
docker compose -p trial -f before.yaml down
