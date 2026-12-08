#!/usr/bin/env python3
"""Fails on Yo branding left in the repository (docs/FORK_PLAN.md, Phase 1).

Looks at every tracked text file for the word Yo/Yos/Yo!, "justyo", Yo's colour and Yo's slogan. Allowed:
- licence and attribution files and the fork's own docs and tools (ALLOWED_FILES);
- the attribution lines themselves ("Based on Yo by YoAgain", "YoAgain/yo") and wire header names (Yo-App …);
- identifiers in Rust/Swift/Kotlin/Java code: there only strings and comments are checked (as dev/rebrand.py writes);
- the Kotlin namespace app.justyo.android (its package and class names), kept on purpose (decision 3).

usage: python3 -I dev/check-brand.py   (exit 1 and a list of file:line on a find)
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rebrand import CODE, PROTECTED, ROOT, UPSTREAM, segments  # noqa: E402

ALLOWED_FILES = re.compile(
    r"^(LICENSE\.md|core/LICENSE-AGPL\.md|CLAUDE\.md|brand\.toml|Cargo\.lock|docs/.*"
    r"|dev/rebrand\.py|dev/check-brand\.py|dev/brand_assets\.py|dev/brand\.applied\.json"
    r"|apps/android/app/src/main/assets/Yo-LICENSE\.txt|core/tests/fixtures/.*|.*\.lock"
    # Upstream's design notes of its issue #20 (screens of the old app): history, not shipped. To delete: ask first.
    r"|dev/img/issue-20/.*)$"
)
ATTRIBUTION = re.compile(r"Based on Yo by YoAgain|YoAgain/yo|YoAgain")
# A link into upstream's repository (its issues, advisories, files) where ours is meant; its bare address is attribution.
UPSTREAM_LINK = re.compile(r"github\.com/YoAgain/yo/")
# Names the hub reserves, as a test lists them (core/tests/src/chaos.rs): the server's, not the app's brand.
RESERVED = re.compile(r'"Justyo"')
NAMESPACE = re.compile(r"app\.justyo\.android(?=\.[A-Za-z$]|\b)|app/justyo/android")
FINDS = [
    (re.compile(r"(?<![A-Za-z0-9_\-])(Yo|Yos)(?![A-Za-z0-9_])(?!\.[a-z][a-zA-Z]{1,9}\b)(?!-[A-Z])"), "the word Yo"),
    (re.compile(r"justyo", re.IGNORECASE), "justyo"),
    (re.compile(UPSTREAM["color"].lstrip("#"), re.IGNORECASE), "Yo's colour"),
    (re.compile(r"It[’']s that simple"), "Yo's slogan"),
]


def checked_text(path: str, text: str) -> str:
    """The parts of a file that are checked: all of it, or only strings and comments of code."""
    if CODE.search(path):
        return "".join(seg if kind else re.sub(r"[^\n]", " ", seg) for kind, seg in segments(text, path))
    return text


def main() -> int:
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    problems = []
    for path in filter(None, files):
        if ALLOWED_FILES.match(path):
            continue
        raw = (ROOT / path).read_bytes() if (ROOT / path).is_file() else b""
        if b"\x00" in raw:
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        for number, line in enumerate(checked_text(path, text).split("\n"), 1):
            if UPSTREAM_LINK.search(line):
                problems.append(f"{path}:{number}: a link into upstream's repository: {line.strip()[:120]}")
                continue
            clean = RESERVED.sub("", ATTRIBUTION.sub("", NAMESPACE.sub("", line)))
            for word in PROTECTED:
                clean = clean.replace(word, "")
            if CODE.search(path) and re.search(r"(?<![A-Za-z0-9_])YO(?![A-Za-z0-9_-])", clean):
                problems.append(f"{path}:{number}: the word YO: {line.strip()[:120]}")
                continue
            for pattern, what in FINDS:
                if pattern.search(clean):
                    problems.append(f"{path}:{number}: {what}: {line.strip()[:120]}")
                    break
    for p in problems:
        print(p)
    print(f"{len(problems)} place(s) with Yo branding" if problems else "No Yo branding outside licence and attribution.",
          file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
