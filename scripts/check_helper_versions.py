#!/usr/bin/env python3
"""Check that research-helpers names the SerpVet version SerpVet's own stack runs.

The helper images (ghcr.io/j-zulick/serpvet-*) come from SerpVet releases. A pull request that waits while SerpVet
releases again would put an older version on the server.

  - Nothing is checked, or downloaded, when the change doesn't touch the compose file.
  - When it changes a SerpVet image line, every SerpVet image must have the version in SerpVet's stack file on main.
    What can't be read or compared fails.
  - When it changes only other lines, a difference is a notice.
  - To name an older version on purpose, such as for a rollback, end that image line with
    "# older SerpVet version on purpose: <reason>".

"The change" is HEAD against its first parent: the base for a pull request's merge commit, the previous main for a push.
Usage: check_helper_versions.py [--parent REV]
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parent.parent
COMPOSE = "stacks/research-helpers/compose.yaml"
SOURCE = "https://raw.githubusercontent.com/j-zulick/serpvet/main/deploy/komodo/serpvet.stack.yaml"
IMAGE_RE = re.compile(r"""^[ \t]*image:[ \t]*["']?(ghcr\.io/j-zulick/serpvet-[^\s"'#]+)["']?[ \t]*(#.*)?$""", re.M)
LOCAL_RE = re.compile(r"""^\s*image:\s*["']?local/\S+$""")
VERSION_RE = re.compile(r"\d+\.\d+\.\d+")
PURPOSE = "# older SerpVet version on purpose:"


class CheckError(Exception):
    pass


def image_lines(text: str) -> list[tuple[str, str]]:
    """Each SerpVet image in use, with the comment on its line."""
    return [(image, (comment or "").strip()) for image, comment in IMAGE_RE.findall(text)]


def unread_lines(text: str) -> list[str]:
    """Lines that name a SerpVet image in a form image_lines can't read. They must fail, not pass unseen."""
    unread = []
    for line in text.splitlines():
        code = re.sub(r"(^|\s)#.*", "", line).rstrip()
        if "serpvet-" in code.lower() and not IMAGE_RE.match(line) and not LOCAL_RE.match(code):
            unread.append(line.strip())
    return unread


def tag(image: str) -> str:
    """The version an image names, with or without a digest after it. Empty without a tag."""
    return image.split("@", 1)[0].rpartition("/")[2].partition(":")[2]


def released_version(text: str) -> str:
    """The one version SerpVet's stack file names."""
    if unread := unread_lines(text):
        raise CheckError(f"SerpVet's stack file has an image line this check can't read: {unread[0]}")
    tags = {tag(image) for image, _ in image_lines(text)}
    if len(tags) != 1 or not VERSION_RE.fullmatch(next(iter(tags))):
        raise CheckError(f"SerpVet's stack file should name one version, found: {sorted(tags) or 'none'}")
    return tags.pop()


def compare(lines: list[tuple[str, str]], released: str) -> tuple[list[str], list[str]]:
    """What is wrong, and what was let through on purpose."""
    problems, notices = [], []
    for image, comment in lines:
        named = tag(image)
        on_purpose = comment.startswith(PURPOSE)
        if not VERSION_RE.fullmatch(named):
            problems.append(f"{image}: name a full version such as {released}")
        elif named == released:
            if on_purpose:
                problems.append(f"{image}: this is SerpVet's current version, so remove the 'on purpose' comment")
        elif [int(n) for n in named.split(".")] > [int(n) for n in released.split(".")]:
            problems.append(f"{image}: SerpVet's stack runs {released}, which is older")
        elif not on_purpose:
            problems.append(
                f"{image}: SerpVet's stack runs {released}. Update it, or end the line with '{PURPOSE} <reason>'"
            )
        elif not comment[len(PURPOSE):].strip():
            problems.append(f"{image}: give the reason after '{PURPOSE}'")
        else:
            notices.append(f"{image}: older than SerpVet's {released} on purpose:{comment[len(PURPOSE):]}")
    return problems, notices


def download(url: str = SOURCE, opener: Callable = urllib.request.urlopen, wait: float = 5) -> str:
    for attempt in range(3):
        try:
            with opener(url, timeout=20) as answer:
                return answer.read().decode()
        except (OSError, UnicodeDecodeError) as error:
            last = error
            if attempt < 2:
                time.sleep(wait)
    raise CheckError(f"SerpVet's stack file could not be read: {last}")


def git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if done.returncode:
        raise CheckError(f"git {' '.join(args)}: {done.stderr.strip()}")
    return done.stdout


def check(root: Path = ROOT, parent: str = "HEAD^1", fetch: Callable[[], str] = download) -> int:
    try:
        git(root, "rev-parse", "--verify", f"{parent}^{{commit}}")
        if not (root / COMPOSE).is_file():
            raise CheckError(f"{COMPOSE} is missing. If it moved, change its path in {Path(__file__).name}")
        if not git(root, "diff", "--name-only", parent, "HEAD", "--", COMPOSE).strip():
            print(f"skipped: this change doesn't touch {COMPOSE}")
            return 0
        text = (root / COMPOSE).read_text()
        existed = git(root, "ls-tree", "--name-only", parent, "--", COMPOSE).strip()
        old_text = git(root, "show", f"{parent}:{COMPOSE}") if existed else ""
    except CheckError as error:
        print(f"::error::{error}")
        return 1
    lines, unread = image_lines(text), unread_lines(text)
    strict = (lines, unread) != (image_lines(old_text), unread_lines(old_text))
    try:
        problems, notices = compare(lines, released_version(fetch())) if lines else ([], [])
    except CheckError as error:
        problems, notices = [str(error)], []
    problems += [f"write this as 'image: ghcr.io/j-zulick/serpvet-<name>:<version>', so it can be checked: {line}"
                 for line in unread]
    for notice in notices:
        print(f"::notice::{notice}")
    for problem in problems:
        print(f"::{'error' if strict else 'notice'}::{problem}")
    print(f"{len(lines)} SerpVet images compared, {len(problems)} problems"
          + ("" if strict or not problems else ", not from this change"))
    return 1 if strict and problems else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent", default="HEAD^1")
    sys.exit(check(parent=parser.parse_args().parent))
