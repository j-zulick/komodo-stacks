#!/usr/bin/env bash
# Print the CHANGELOG.md section for a tag (vX.Y.Z). Fails if the section is missing or empty.
set -euo pipefail
tag="${1:?usage: release-notes.sh vX.Y.Z}"
ver="${tag#v}"
notes=$(awk -v v="$ver" '
  $0 ~ "^## \\[" v "\\] - " { on=1; next }
  on && /^## \[/ { exit }
  on { print }
' "$(dirname "$0")/../CHANGELOG.md")
[ -n "$(printf '%s' "$notes" | tr -d '[:space:]')" ] || { echo "no notes for $tag in CHANGELOG.md" >&2; exit 1; }
printf '%s\n' "$notes"
