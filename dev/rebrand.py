#!/usr/bin/env python3
"""Applies brand.toml to the repository: upstream Yo's names, IDs, domains and colours become this fork's.

Run from anywhere: python3 -I dev/rebrand.py [--dry-run]. Idempotent. After merging upstream (docs/RELEASE.md),
run it again: it rewrites upstream's values and the values it applied last (dev/brand.applied.json) into
brand.toml's, so a change in brand.toml is applied the same way.

What it never changes (AGENTS.md, docs/FORK_PLAN.md):
- identifiers in code (YoApp, Text::Yo, ListKind.YO …): in Rust, Swift, Kotlin and Java the word "Yo" is replaced
  only inside string literals and comments;
- wire strings: lowercase `yo-*`, the headers `Yo-App`, `Yo-Access` … (PROTECTED), HKDF labels;
- the Kotlin namespace and package `app.justyo.android` (only the applicationId changes);
- licence and attribution files (SKIP).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if sys.platform == "win32" and not str(ROOT).startswith("\\\\?\\"):
    ROOT = Path("\\\\?\\" + str(ROOT))   # paths past Windows' 260 characters
APPLIED = ROOT / "dev" / "brand.applied.json"

# Upstream's values (YoAgain/yo), the starting point of every key.
UPSTREAM = {
    "name": "Yo",
    "tap_word": "Yo",
    "credit": "Yo by Or Arbel",
    "operator": "Operated by Christopher Eller",
    "repo": "YoAgain/yo",
    "color": "#9B59B6",
    "color_alt": "#9A44BE",
    "prefix": "app.justyo",
    "android": "app.justyo.android",
    "web": "justyo.co",
    "app": "justyo.app",
    "hub": "hub.justyo.app",
    "dev_hub": "dev.justyo.app",
    "api": "api.justyo.app",
}

# Files never rewritten: licences, attribution, the fork's own docs and tools, lock files.
SKIP = re.compile(
    r"^(LICENSE\.md|core/LICENSE-AGPL\.md|README\.md|CLAUDE\.md|brand\.toml|Cargo\.lock|docs/.*"
    r"|dev/rebrand\.py|dev/check-brand\.py|dev/brand_assets\.py|dev/brand\.applied\.json"
    r"|apps/android/app/src/main/assets/(Yo-LICENSE|AGPL-3\.0|Apache-2\.0|Montserrat-OFL)\.txt"
    r"|core/tests/fixtures/.*|.*\.lock)$"
)
CODE = re.compile(r"\.(rs|swift|kt|kts|java)$")

# Fixed texts of Yo's own history and slogan, replaced as they are (applied to whole files, after the rules below).
EXACT = [
    ('<string name="icon_og2014">2014</string>', '<string name="icon_og2014">Plain</string>'),
    ('<string name="icon_lilac2015">2015</string>', '<string name="icon_lilac2015">Coral</string>'),
    ('("OG2014", "IconOG2014", "2014")', '("OG2014", "IconOG2014", "Plain")'),
    ('("Lilac2015", "IconLilac2015", "2015")', '("Lilac2015", "IconLilac2015", "Coral")'),
    ("It’s that simple.", "One tap is enough."),
    ("So einfach ist das.", "Ein Tippen genügt."),
    (", operated by Christopher Eller.", "."),
    # Settings › Licenses (apps/ios/dev/licenses.sh, apps/android/dev/rust-licenses.py): the attribution above the MIT text.
    ('    "==",\n    (root / "LICENSE.md")',
     '    "===",\n    "Based on YoAgain/yo (MIT), https://github.com/YoAgain/yo, and not affiliated with its makers.",\n'
     '    "",\n    (root / "LICENSE.md")'),
    # The two icon names above, like upstream's "2014" and "2015", stay untranslated (dev/check-settings-l10n.py).
    ('"OHTTP", "UnifiedPush"', '"Plain", "Coral", "OHTTP", "UnifiedPush"'),
    # Test data, not branding: byte limits measured on a two-letter word, and a hub that Oy's own table pins
    # (oy-client PINNED keys on upstream's hosts; our hub's pins are Phase 2, docs/DEPLOY.md).
    ('assertEquals("Yo", utf8Limit("Yo🌈", 5))', 'assertEquals("Hi", utf8Limit("Hi🌈", 5))'),
    ('assertEquals("Yo🌈", utf8Limit("Yo🌈!", 6))', 'assertEquals("Hi🌈", utf8Limit("Hi🌈!", 6))'),
    ('use_hub("https://dev.justyo.app".into(), false);',
     'use_hub(format!("https://{}", yo_core::ohttp::PINNED[0].0), false);'),
    # The test hub runs Oy's built-in push text (PushText::yo); ours is yo.oy-app.toml (dev/check-app-section.py).
    ('assert_eq!(body["aps"]["alert"]["body"], "You may have received a Yo");',
     'assert_eq!(body["aps"]["alert"]["body"], oy_hub::config::PushText::yo().alert);'),
    # Saved state names the variant Content::Yo (a storage format): written by serde, as the old build did.
    ('    let message =\n        |own| serde_json::json!({ "Message": { "user": pal.user_id(), "sent_at_ms": 1, "content": "Yo", "own": own } });',
     '    let message = |own| serde_json::json!({ "Message": { "user": pal.user_id(), "sent_at_ms": 1, "content": yo_core::Content::Yo, "own": own } });'),
    # core/ui line tests: rooms in characters, tuned upstream to a two-letter word (three letters need one more).
    ('                24.0,\n                ["2× Yo from TOM, 3× ANNA,", "4× PETER, LUKAS, SAM +1"],',
     '                24.0,\n                ["2× Yo from TOM,", "3× ANNA, 4× PETER +3"],'),
    ('                22.0,\n                ["Yo from TOM, IDA, BEN,", "SAM, KAI"],',
     '                23.0,\n                ["Yo from TOM, IDA, BEN,", "SAM, KAI"],'),
    ('assert_eq!(wrap("Yo Request from CHRISTOPHERJONES", 32.0), ["Yo Request from CHRISTOPHERJONES", ""]);',
     'assert_eq!(wrap("Yo Request from CHRISTOPHERJONES", 33.0), ["Yo Request from CHRISTOPHERJONES", ""]);'),
]

# Attribution lines (README, Settings › Licenses) that name the upstream project: never rewritten.
ATTRIBUTION = ["Based on YoAgain/yo (MIT)", "https://github.com/YoAgain/yo"]

# Wire header names and licence file names that keep "Yo" (they are not branding: the protocol and attribution).
PROTECTED = ["Yo-App", "Yo-Name-Min", "Yo-Admin-Token", "Yo-Access", "Yo-Rtt", "Yo-Nonce", "Yo-Devices",
             "Yo-LICENSE", "YoAgain"]


def load() -> dict[str, str]:
    data = tomllib.loads((ROOT / "brand.toml").read_text(encoding="utf-8"))
    flat = {**data["brand"], **data["ids"], **data["domains"]}
    missing = set(UPSTREAM) - set(flat)
    if missing:
        sys.exit(f"brand.toml lacks {sorted(missing)}")
    return {k: flat[k] for k in UPSTREAM}


def sources(key: str, new: dict[str, str], old: dict[str, str]) -> list[str]:
    """What becomes new[key]: upstream's value and the one applied last, longest first, never the new one."""
    found = {UPSTREAM[key], old.get(key, UPSTREAM[key])} - {new[key]}
    return sorted(found, key=len, reverse=True)


def case_like(sample: str, value: str) -> str:
    if sample == sample.lower():
        return value
    return ".".join(part[:1].upper() + part[1:] for part in value.split("."))


def rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


class Rules:
    def __init__(self, new: dict[str, str], old: dict[str, str]):
        self.new, self.old = new, old
        self.whole: list[tuple[re.Pattern[str], object]] = []   # anywhere in a file
        self.text: list[tuple[re.Pattern[str], object]] = []    # in strings and comments of code, anywhere else
        n = new

        # Attribution first, so nothing below rewrites it; kept as placeholders until the end.
        self.keep = PROTECTED + [n["credit"], n["operator"]]
        self.attribution: list[tuple[re.Pattern[str], object]] = []
        for key in ("credit", "operator"):
            for s in sources(key, n, old):
                self.attribution.append((re.compile(re.escape(s)), n[key]))

        for s in sources("repo", n, old):
            # Not an issue reference (YoAgain/yo#20 stays upstream's issue).
            self.whole.append((re.compile(re.escape(s) + r"(?![-\w#])"), n["repo"]))

        # Domains, longest first, case-insensitive (a test spells one Dev.JustYo.app).
        for key in ("hub", "dev_hub", "api", "app", "web"):
            for s in sources(key, n, old):
                pat = re.compile(r"(?<![\w.-])(www\.)?" + re.escape(s) + r"(?![\w-])", re.IGNORECASE)
                self.whole.append((pat, lambda m, v=n[key]: (m.group(1) or "") + case_like(m.group(0), v)))

        # The applicationId: exact, with its .floss/.dev/.dev.soak suffixes, never a class or action name.
        for s in sources("android", n, old):
            pat = re.compile(r"(?<![\w.])" + re.escape(s) + r"(?=(\.dev(\.soak)?|\.floss)?(?![\w.]|\.[A-Za-z]))")
            self.whole.append((pat, n["android"]))
        # Every other app.justyo.* (iOS bundle IDs, App Group, keychain services, log subsystems), and co.justyo.app.
        for s in sources("prefix", n, old):
            self.whole.append((re.compile(r"(?<![\w-])" + re.escape(s) + r"\.(?!android\b)"), n["prefix"] + "."))
        self.whole.append((re.compile(r"(?<![\w.])co\.justyo\.app\b"), n["prefix"] + ".test"))
        # The prefix alone, as a log subsystem ("app.justyo").
        for s in sources("prefix", n, old):
            self.whole.append((re.compile(r"(?<![\w.-])" + re.escape(s) + r"(?![\w.-])"), n["prefix"]))

        # Colours: hex in any case, and the rgb triple.
        for key in ("color", "color_alt"):
            for s in sources(key, n, old) + (["#AD72C3"] if key == "color_alt" else []):
                hx = s.lstrip("#")
                # Also with an opaque alpha in front: 0xFF9B59B6, #FF9B59B6.
                self.whole.append((re.compile(r"(?<![0-9A-Fa-f])((?:FF|ff)?)" + hx + r"(?![0-9A-Fa-f])", re.IGNORECASE),
                                   lambda m, v=n[key].lstrip("#"): m.group(1) + (
                                       v.lower() if m.group(0)[len(m.group(1)):].islower() else v.upper())))
                r, g, b = rgb(s)
                nr, ng, nb = rgb(n[key])
                self.whole.append((re.compile(rf"\b{r}, ?{g}, ?{b}\b"), lambda m, t=(nr, ng, nb):
                                   (", " if ", " in m.group(0) else ",").join(map(str, t))))

        # The word: "Yo!" and "Yos" are the tap word, the rest the name. Not part of a longer word or a wire header.
        for key, forms in (("tap_word", ("!", "s")), ("name", ("",))):
            for s in sources(key, n, old):
                for form in forms:
                    # Not a file name (Yo.svg, Yo.app): those are identifiers.
                    pat = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(s) + re.escape(form)
                                     + r"(?![A-Za-z0-9_])(?!\.[a-z][a-zA-Z]{1,9}\b)")
                    self.text.append((pat, n[key] + form))
        for s in sources("name", n, old):
            self.text.append((re.compile(r"\b" + re.escape(s) + r"dentity\b"), n["name"] + "dentity"))
        # Upper case ("A YO NAME"), only in code's strings and comments: elsewhere YO is a variable (YO_BIN, YO = …).
        self.upper = [(re.compile(r"(?<![A-Za-z0-9_])" + re.escape(s.upper()) + r"(?![A-Za-z0-9_-])"), n["name"].upper())
                      for s in sources("name", n, old)]

    def apply(self, text: str, rules) -> str:
        for pat, rep in rules:
            text = pat.sub(rep, text)
        return text

    def protect(self, text: str) -> tuple[str, list[str]]:
        held: list[str] = []
        for word in sorted(set(self.keep), key=len, reverse=True):
            if word in text:
                held.append(word)
                text = text.replace(word, f"\x00{len(held) - 1}\x00")
        return text, held

    @staticmethod
    def restore(text: str, held: list[str]) -> str:
        return re.sub(r"\x00(\d+)\x00", lambda m: held[int(m.group(1))], text)

    def words(self, segment: str, code: bool = False) -> str:
        # Credit and operator first, then held as they are while the word rules run.
        segment, held = self.protect(self.apply(segment, self.attribution))
        segment = self.apply(segment, self.text + (self.upper if code else []))
        return self.restore(segment, held)

    def file(self, path: str, text: str) -> str:
        # EXACT first: its rules are written against upstream's text, before any rule below renames a part of it (and
        # one of them adds the attribution, held next).
        for a, b in EXACT:
            if not (a in b and b in text):   # idempotent, also where b contains a
                text = text.replace(a, b)
        # Attribution to upstream stays exactly as written, whatever the rules below do. Only the bare address: a link
        # into upstream's repository (its issues, its security advisories) becomes one into ours.
        held: list[str] = []

        def hold(m: re.Match[str]) -> str:
            held.append(m.group(0))
            return f"\x01{len(held) - 1}\x01"

        for t in ATTRIBUTION:
            text = re.sub(re.escape(t) + r"(?![\w/-])", hold, text)
        text = self.rewrite(path, text)
        return re.sub(r"\x01(\d+)\x01", lambda m: held[int(m.group(1))], text)

    def rewrite(self, path: str, text: str) -> str:
        lines = []
        for line in text.splitlines(keepends=True):
            # The Kotlin namespace and package keep app.justyo.android (decision 3 in docs/FORK_PLAN.md).
            if re.search(r"^\s*(namespace\s*=|package |import )", line):
                lines.append(line)
            else:
                lines.append(self.apply(line, self.whole))
        text = "".join(lines)
        if CODE.search(path):
            return "".join(self.words(seg, code=True) if kind else seg for kind, seg in segments(text, path))
        return self.words(text)


def segments(text: str, path: str):
    """Splits C-like source into (is_string_or_comment, text) runs."""
    triple = path.endswith((".swift", ".kt", ".kts"))
    nested = path.endswith((".rs", ".swift"))
    multiline = path.endswith(".rs")
    interp = "swift" if path.endswith(".swift") else "kotlin" if path.endswith((".kt", ".kts")) else None
    i, n, start, out = 0, len(text), 0, []

    def flush(end: int, kind: bool):
        nonlocal start
        if end > start:
            out.append((kind, text[start:end]))
        start = end

    while i < n:
        c = text[i]
        if c == "'" and text[i + 1:i + 3] == "\"'":           # '"'
            i += 3
        elif c == "'" and text[i + 1:i + 4] == "\\\"'":       # '\"'
            i += 4
        elif text.startswith("//", i):
            flush(i, False)
            j = text.find("\n", i)
            i = n if j < 0 else j
            flush(i, True)
        elif text.startswith("/*", i):
            flush(i, False)
            depth, i = 1, i + 2
            while i < n and depth:
                if nested and text.startswith("/*", i):
                    depth, i = depth + 1, i + 2
                elif text.startswith("*/", i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
            flush(i, True)
        elif triple and text.startswith('"""', i):
            flush(i, False)
            j = text.find('"""', i + 3)
            i = n if j < 0 else j + 3
            flush(i, True)
        elif m := re.match(r'r(#*)"', text[i:i + 12]) if path.endswith(".rs") and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] == "_")) else None:
            flush(i, False)
            end = '"' + m.group(1)
            j = text.find(end, i + len(m.group(0)))
            i = n if j < 0 else j + len(end)
            flush(i, True)
        elif c == '"':
            flush(i, False)
            i += 1
            # Rust strings may span lines; Swift's, Kotlin's and Java's single-quoted ones never do.
            # An interpolation (Swift \( … ), Kotlin ${ … }) belongs to its string, nested strings included.
            while i < n and text[i] != '"' and (multiline or text[i] != "\n"):
                opener = (text.startswith("\\(", i) and interp == "swift" and "(") or \
                    (text.startswith("${", i) and interp == "kotlin" and "{")
                if opener:
                    close = ")" if opener == "(" else "}"
                    depth, i, quoted = 1, i + 2, False
                    while i < n and depth and text[i] != "\n":
                        ch = text[i]
                        if ch == "\\":
                            i += 1
                        elif ch == '"':
                            quoted = not quoted
                        elif not quoted and ch == opener:
                            depth += 1
                        elif not quoted and ch == close:
                            depth -= 1
                        i += 1
                    continue
                i += 2 if text[i] == "\\" else 1
            i = min(i + 1, n)
            flush(i, True)
        else:
            i += 1
    flush(n, False)
    return out


def main() -> None:
    dry = "--dry-run" in sys.argv
    new = load()
    old = json.loads(APPLIED.read_text()) if APPLIED.exists() else {}
    rules = Rules(new, old)
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    changed = 0
    for path in filter(None, files):
        if SKIP.match(path):
            continue
        p = ROOT / path
        if not p.is_file():
            continue
        raw = p.read_bytes()
        if b"\x00" in raw:
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        result = rules.file(path, text)
        if result != text:
            changed += 1
            print(path)
            if not dry:
                p.write_bytes(result.encode("utf-8"))
    if not dry:
        APPLIED.write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{changed} files {'would change' if dry else 'changed'}", file=sys.stderr)


if __name__ == "__main__":
    main()
