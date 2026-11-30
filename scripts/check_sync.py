#!/usr/bin/env python3
"""Check the Resource Sync files against the stacks in this repo.

For every [[stack]] and [[build]] in sync/*.toml (and sync-pending/*.toml, parsed only):
  - the TOML parses and every resource name is unique;
  - servers are generic labels (server-a, server-b, server-c, ...);
  - stacks and builds that point at this repo have their run_directory / build_path and files here;
  - every Komodo variable ([[NAME]]) used in an environment is listed in docs/VARIABLES.md;
  - environment lines are NAME=value, and secret-named settings take a [[NAME]] variable;
  - no stack folder file (compose, Dockerfile, anything Komodo deploys) and no TOML comment contains "[[": Komodo
    fills [[NAME]] anywhere in a deployed file, comments included, so a stray one fails the deploy or writes a secret
    value into the rendered file on the server;
  - with Docker available, `docker compose config` accepts each compose file with that stack's environment
    (variables replaced by placeholders), so a required ${NAME:?…} that the stack forgets to set fails here.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THIS_REPO = "j-zulick/komodo-stacks"
SERVER_RE = re.compile(r"^server-[a-z]$")
VAR_RE = re.compile(r"\[\[([A-Z0-9_]+)\]\]")
SECRET_NAME_RE = re.compile(r"(PASSWORD|SECRET|TOKEN|API_KEY|AUTH_KEY)$")


def documented_variables() -> set[str]:
    doc = (ROOT / "docs" / "VARIABLES.md").read_text()
    return set(re.findall(r"^\|\s*`([A-Z0-9_]+)`", doc, flags=re.M))


def env_lines(env: str) -> list[tuple[str, str]]:
    out = []
    for raw in env.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ValueError(f"not NAME=value: {line[:30]}")
        k, v = line.split("=", 1)
        out.append((k.strip(), v.strip()))
    return out


def compose_ok(run_dir: Path, files: list[str], env: list[tuple[str, str]]) -> str | None:
    docker = shutil.which("docker")
    if docker is None:
        return None
    docker_path = Path(docker).absolute()

    def placeholder(var: str) -> str:
        if var.endswith("_DIR"):
            return "/srv/placeholder"
        if var.endswith("_BIND"):
            return "127.0.0.1"
        if var.endswith("_URL"):
            return "https://placeholder.invalid"
        return "placeholder"
    values = {k: VAR_RE.sub(lambda m: placeholder(m.group(1)), v) for k, v in env}
    args = [str(docker_path), "compose", "--project-directory", str(run_dir)]
    for f in files:
        args += ["-f", str(run_dir / f)]
    child_env = {"PATH": f"{docker_path.parent}:/usr/bin:/bin:/usr/local/bin", **values}
    res = subprocess.run(args + ["config", "-q"], capture_output=True, text=True, env=child_env)
    return None if res.returncode == 0 else (res.stderr.strip() or res.stdout.strip())[:300]


def main() -> int:
    errors: list[str] = []
    documented = documented_variables()
    names: set[tuple[str, str]] = set()
    checked = 0
    for folder, live in (("sync", True), ("sync-pending", False)):
        for path in sorted((ROOT / folder).rglob("*.toml")):
            rel = path.relative_to(ROOT)
            try:
                data = tomllib.loads(path.read_text())
            except tomllib.TOMLDecodeError as e:
                errors.append(f"{rel}: TOML does not parse: {e}")
                continue
            for kind in ("stack", "build", "procedure", "action", "alerter", "server"):
                for res in data.get(kind, []):
                    checked += 1
                    name = res.get("name", "")
                    where = f"{rel}: {kind} {name!r}"
                    if (kind, name) in names:
                        errors.append(f"{where}: duplicate name")
                    names.add((kind, name))
                    cfg = res.get("config", {})
                    if kind == "server":
                        errors.append(f"{where}: servers are created in Komodo, not synced (their addresses are private)")
                    server = cfg.get("server")
                    if server is not None and not SERVER_RE.match(server):
                        errors.append(f"{where}: server must be a generic label like server-a")
                    try:
                        env = env_lines(cfg.get("environment", ""))
                    except ValueError as e:
                        errors.append(f"{where}: {e}")
                        env = []
                    for k, v in env:
                        for var in VAR_RE.findall(v):
                            if var not in documented:
                                errors.append(f"{where}: variable [[{var}]] is not listed in docs/VARIABLES.md")
                        if SECRET_NAME_RE.search(k) and not VAR_RE.search(v):
                            errors.append(f"{where}: {k} must take a Komodo secret variable ([[NAME]])")
                    if not live or cfg.get("repo") != THIS_REPO:
                        continue
                    if kind == "stack":
                        run_dir = ROOT / cfg.get("run_directory", "")
                        files = cfg.get("file_paths") or ["compose.yaml"]
                        missing = [f for f in files if not (run_dir / f).is_file()]
                        if missing:
                            errors.append(f"{where}: missing {', '.join(str(run_dir.relative_to(ROOT) / f) for f in missing)}")
                            continue
                        problem = compose_ok(run_dir, files, env)
                        if problem:
                            errors.append(f"{where}: docker compose config failed: {problem}")
                    if kind == "build":
                        bp = ROOT / cfg.get("build_path", ".")
                        if not (bp / cfg.get("dockerfile_path", "Dockerfile")).is_file():
                            errors.append(f"{where}: Dockerfile not found under {bp.relative_to(ROOT)}")
    for f in sorted((ROOT / "stacks").rglob("*")):
        if f.is_file():
            for n, line in enumerate(f.read_text(errors="ignore").splitlines(), 1):
                if "[[" in line:
                    errors.append(f"{f.relative_to(ROOT)}:{n}: '[[' in a deployed file; Komodo would fill it. Put [[NAME]] only in a stack's TOML environment")
    for folder in ("sync", "sync-pending"):
        for f in sorted((ROOT / folder).rglob("*.toml")):
            for n, line in enumerate(f.read_text().splitlines(), 1):
                if "#" in line and "[[" in line.split("#", 1)[1]:
                    errors.append(f"{f.relative_to(ROOT)}:{n}: '[[' in a TOML comment; Komodo would fill it")
    if errors:
        print("Sync files need fixing:")
        print("\n".join(f"  {e}" for e in errors))
        return 1
    note = "" if shutil.which("docker") else " (docker not found: compose files not validated)"
    print(f"check_sync: {checked} resources OK{note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
