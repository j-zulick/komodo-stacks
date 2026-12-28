#!/usr/bin/env bash
# Run before every push: the CI checks that need no Docker and no browser. When all pass, the checked files (the git tree
# of HEAD) are recorded, and .githooks/pre-push lets exactly those files through. CI stays the full check.
#   scripts/check-local.sh
set -u
if [ -z "${CHECK_LOCAL_CLEAN:-}" ]; then   # start again without the caller's variables, so no test can find a real key
  keep=(CHECK_LOCAL_CLEAN=1)
  for name in PATH HOME TMPDIR LANG USER HTTPS_PROXY HTTP_PROXY NO_PROXY https_proxy http_proxy no_proxy SSL_CERT_FILE \
    NODE_EXTRA_CA_CERTS REQUESTS_CA_BUNDLE PIP_CERT PLAYWRIGHT_BROWSERS_PATH; do
    [ -n "${!name:-}" ] && keep+=("$name=${!name}")
  done
  exec env -i "${keep[@]}" bash "$0" "$@"
fi
cd "$(dirname "$0")/.." || exit 1
record="$(cd "$(git rev-parse --git-common-dir)" && pwd)/checked-trees"
tree=$(git rev-parse 'HEAD^{tree}') || exit 1
tmp=$(mktemp -d) && trap 'rm -rf "$tmp"' EXIT
failed=0

if [ -n "$(git status --porcelain)" ]; then
  git status --short | head -20
  echo "FAILED: commit or remove these files first. Only committed files are pushed, so only they can be checked."; exit 1
fi
# Switch the guard on for this clone. It is copied, so that it also guards branches from before it existed.
hook="$(git rev-parse --git-common-dir)/hooks/pre-push"
if [ -n "$(git config core.hooksPath)" ]; then echo "NOTE: git's core.hooksPath is set, so the push guard is off in this clone. Not changed."
elif [ -e "$hook" ] && ! grep -q 'scripts/check-local.sh' "$hook"; then echo "NOTE: $hook is another hook, so the push guard is off in this clone. Not changed."
else mkdir -p "${hook%/*}" && cp .githooks/pre-push "$hook"; fi

run() {   # run NAME COMMAND...: the output is shown only when the command fails
  local name=$1; shift
  if "$@" > "$tmp/log" 2>&1; then echo "ok       $name"
  else tail -40 "$tmp/log"; echo "FAILED   $name"; failed=1; fi
}
not_run() { echo "NOT RUN  $1" >> "$tmp/not-run"; }
secrets() {
  if ! gitleaks git --help > /dev/null 2>&1; then not_run "gitleaks (not installed, or too old)"
  elif ! git rev-parse -q --verify origin/main > /dev/null; then not_run "gitleaks (no origin/main to compare with)"
  else run "no secrets in the new commits (gitleaks)" gitleaks git --no-banner --redact --log-opts=origin/main..HEAD .; fi
}

git fetch -q origin main 2> /dev/null || echo "NOTE: could not fetch origin/main; comparing with the copy here."
base=$(git merge-base origin/main HEAD) || { echo "FAILED: no common commit with origin/main"; exit 1; }

py() { if python3 -c 'import tomllib' 2> /dev/null; then python3 "$@"; else uv run -q --no-project --python 3.12 python "$@"; fi; }   # 3.11 or later

not_run "the push guard's own test (it pushes between throwaway folders, and this script pushes nothing)"
run "privacy scan" py scripts/check_public.py
run "script tests" py -m unittest discover -s tests
run "sync files and compose" py scripts/check_sync.py
command -v docker > /dev/null || not_run "compose validation (needs Docker)"
run "release notes" bash -c 'bash scripts/release-notes.sh "v$(grep -m1 -oE "^## \[[0-9]+\.[0-9]+\.[0-9]+\]" CHANGELOG.md | tr -d "#[] ")"'
run "SerpVet versions in research-helpers" py scripts/check_helper_versions.py --parent "$base"
secrets

cat "$tmp/not-run"
if [ "$(git rev-parse 'HEAD^{tree}')" != "$tree" ] || [ -n "$(git status --porcelain)" ]; then
  git status --short | head -20; echo "FAILED   files changed while the checks ran"; failed=1
fi
[ "$failed" = 0 ] || { echo "Not ready to push."; exit 1; }
echo "$tree" >> "$record"
echo "Passed. These files can be pushed; what was not run is left to CI."
