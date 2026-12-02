#!/usr/bin/env python3
"""Fail if a file in this public repo holds something private.

Rules (each finding prints file:line and the rule, with the matched text masked):
  ip            an IPv4 address other than loopback, 0.0.0.0 or the default Docker bridge (172.17.0.1)
  home-path     a /home/<user> or /Users/<user> path (container paths such as /home/node are allowed)
  email         any email address other than the GitHub noreply address
  key           text shaped like a credential: known token prefixes, private-key blocks, long high-entropy strings
  inline-secret a password inside a URL (scheme://user:password@host), a literal --requirepass, or a secret-named setting (…PASSWORD, …SECRET, …TOKEN, …_KEY) given a literal value instead of
                a Komodo variable ([[NAME]]), a compose variable (${NAME}) or a mounted file path
  private-term  a word whose SHA-256 is listed in scripts/private-terms.sha256 (private hostnames, server names,
                personal addresses). Only hashes are stored, so the list itself reveals nothing.

Usage: python3 scripts/check_public.py [paths...]   (default: every file git tracks, or every file if not a repo)
"""
from __future__ import annotations

import hashlib
import math
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TERMS_FILE = ROOT / "scripts" / "private-terms.sha256"
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".gz"}

ALLOWED_IPS = {"127.0.0.1", "0.0.0.0", "172.17.0.1"}
ALLOWED_HOME = {"/home/node"}
# Public identifiers that look random but are not secrets (a Hugging Face model ID). Add only public names here.
ALLOWED_TOKENS = {"MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli"}
ALLOWED_EMAILS = {"129996441+j-zulick@users.noreply.github.com", "noreply@anthropic.com", "noreply@github.com"}

IP_RE = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.]*\d)")
HOME_RE = re.compile(r"/(?:home|Users)/[A-Za-z0-9_.-]+")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
KEY_PREFIX_RE = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gh[ousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}"
    r"|sk_live_[A-Za-z0-9]{10,}|xox[abprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)
LONG_RE = re.compile(r"(?<![A-Za-z0-9+/_=-])[A-Za-z0-9+/_=-]{32,}(?![A-Za-z0-9+/_=-])")
SECRET_SETTING_RE = re.compile(
    r"""(?ix)
    (?:^|[\s"'-])                                   # start of a key
    ([A-Z0-9_]*(?:PASSWORD|PASSWD|SECRET|TOKEN|API_KEY|AUTH_KEY|PRIVATE_KEY|ACCESS_KEY))
    ["']?\s*[:=]\s*["']?
    (\[\[[A-Z0-9_]+\]\][^\s"'#,}]*|[^\s"'#,}\]]+)
    """
)
SAFE_VALUE_RE = re.compile(r"(\[\[[A-Z0-9_]+\]\]|\$\{\{|\$\{[A-Za-z0-9_]+|/run/secrets/|redis://:\[\[[A-Z0-9_]+\]\]@|<[^>]+>|(true|false)\b)")
REQUIREPASS_RE = re.compile(r"requirepass[\"',\s]+(?![\"']?\$\{)([^\s\"',\])]{4,})")
URL_CRED_RE = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://[^\s:/@]*:([^\s@/]+)@")
WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._@+-]*[A-Za-z0-9]")


def entropy(s: str) -> float:
    counts = {c: s.count(c) for c in set(s)}
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())


def load_terms() -> set[str]:
    if not TERMS_FILE.exists():
        return set()
    return {
        line.split()[0].lower()
        for line in TERMS_FILE.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    }


def candidates(word: str):
    """The word, each dot-suffix (a.b.c → b.c), and each dash-free part, all lower case."""
    w = word.lower().strip(".")
    yield w
    parts = w.split(".")
    for i in range(1, len(parts) - 1):
        yield ".".join(parts[i:])
    if "@" in w:
        yield w.split("@", 1)[1]


def mask(s: str) -> str:
    return s if len(s) <= 6 else f"{s[:3]}…({len(s)} chars)"


def tracked_files(paths: list[str]) -> list[Path]:
    if paths:
        out: list[Path] = []
        for p in paths:
            pp = Path(p)
            out.extend(sorted(x for x in pp.rglob("*") if x.is_file()) if pp.is_dir() else [pp])
        return out
    try:
        names = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        if names:
            return [ROOT / n for n in names]
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]


def scan_text(text: str, rel: str, terms: set[str]) -> list[str]:
    findings: list[str] = []
    for n, line in enumerate(text.splitlines(), 1):
        where = f"{rel}:{n}"
        for m in IP_RE.finditer(line):
            ip = m.group(0)
            if ip not in ALLOWED_IPS and all(0 <= int(x) <= 255 for x in ip.split(".")):
                findings.append(f"{where}: ip {mask(ip)}")
        for m in HOME_RE.finditer(line):
            if m.group(0) not in ALLOWED_HOME:
                findings.append(f"{where}: home-path {m.group(0).split('/')[1]}/…")
        for m in EMAIL_RE.finditer(line):
            if m.group(0).lower() not in ALLOWED_EMAILS:
                findings.append(f"{where}: email {mask(m.group(0))}")
        for m in KEY_PREFIX_RE.finditer(line):
            findings.append(f"{where}: key {mask(m.group(0))}")
        for m in LONG_RE.finditer(line):
            s = m.group(0)
            context = line[max(0, m.start() - 8): m.start()]
            if "sha256" in context or "@sha256" in line:
                continue
            if s in ALLOWED_TOKENS:
                continue
            if re.fullmatch(r"[A-Z0-9_]+|[a-z0-9_-]+", s.split("=", 1)[0]):
                continue  # identifiers such as SOME_SETTING_NAME or some-file-name
            if entropy(s) >= 3.5 and re.search(r"\d", s) and re.search(r"[A-Za-z]", s):
                findings.append(f"{where}: key {mask(s)}")
        for m in SECRET_SETTING_RE.finditer(line):
            value = m.group(2)
            if not SAFE_VALUE_RE.match(value):
                findings.append(f"{where}: inline-secret {m.group(1)}")
        for m in URL_CRED_RE.finditer(line):
            if not m.group(1).startswith(("[[", "${", "<", "\\[")) and m.group(1) != "password":
                findings.append(f"{where}: inline-secret url-password")
        for m in REQUIREPASS_RE.finditer(line):
            findings.append(f"{where}: inline-secret requirepass")
        if terms:
            for w in WORD_RE.findall(line):
                if any(hashlib.sha256(c.encode()).hexdigest() in terms for c in candidates(w)):
                    findings.append(f"{where}: private-term {mask(w)}")
    return findings


def main(argv: list[str]) -> int:
    terms = load_terms()
    findings: list[str] = []
    files = tracked_files(argv)
    for f in files:
        if f.suffix.lower() in SKIP_SUFFIXES or not f.exists() or f.resolve() == TERMS_FILE.resolve():
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = os.path.relpath(f, ROOT)
        if rel.startswith("tests" + os.sep + "fixtures"):
            continue
        findings.extend(scan_text(text, rel, terms))
    if findings:
        print("Private content found; fix these before the repo can be public:")
        print("\n".join(f"  {x}" for x in findings))
        return 1
    print(f"check_public: {len(files)} files clean ({len(terms)} private terms checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
