"""Promote bold-only and ALL-CAPS section labels to markdown headings in-place.

Detects visual headers in a flat markdown file and rewrites them as #/##/###
without changing the wording. Idempotent.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


BOLD_ONLY_RE = re.compile(r"^(?:\*\*[^*]*\*\*)+\s*$")


def strip_bold(s: str) -> str:
    return re.sub(r"\*\*", "", s).strip()


def classify(text: str, is_bold_only: bool, is_first_bold: bool) -> int | None:
    """Return heading level 1-3 or None to leave the line alone."""
    t = text.strip()
    if not t:
        return None

    if is_first_bold and len(t) > 60:
        return 1

    if re.match(r"^[A-Z]\.\s+[A-Z][A-Z /]+$", t):
        return 2
    if re.match(r"^Step\s+\d+\b", t):
        return 2
    if re.match(r"^Stage\s+\d+\b", t):
        return 3
    if re.match(r"^\d+\.\s+(What|How|Why|Where|Which)\b", t):
        return 2
    if re.match(r"^\d+\.\s+[A-Z][\w\s-]*Variables?\s*$", t):
        return 3

    if is_bold_only and t.upper() == t and 2 <= len(t.split()) <= 6 and len(t) <= 40:
        return 2
    if is_bold_only and t.upper() == t and len(t) <= 20:
        return 2

    if not is_bold_only and t.upper() == t and 2 <= len(t.split()) <= 8 and re.search(r"[A-Z]", t):
        if re.fullmatch(r"[A-Z][A-Z /\-]+", t):
            return 2

    if is_bold_only and t.lower() == "workflow":
        return 2
    if is_bold_only and t.lower() in {"census tract"}:
        return 3
    if is_bold_only and len(t) > 30 and len(t) < 100 and t[0].isupper() and not t.endswith(":"):
        if any(k in t.lower() for k in ["thermal", "framework", "architecture", "analysis"]):
            return 3

    return None


def promote(md_path: Path) -> None:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    seen_first_bold = False
    changes = 0

    for raw in lines:
        line = raw.rstrip()

        if re.match(r"^#{1,6}\s+", line):
            if line.startswith("# Full variable framework"):
                out.append("## Full variable framework")
                changes += 1
            else:
                out.append(line)
            continue

        is_bold_only = bool(BOLD_ONLY_RE.match(line))
        text = strip_bold(line) if is_bold_only else line.strip()

        is_first_bold = is_bold_only and not seen_first_bold
        if is_bold_only:
            seen_first_bold = True

        level = classify(text, is_bold_only, is_first_bold)
        if level is not None:
            out.append(f"{'#' * level} {text}")
            changes += 1
        else:
            out.append(raw)

    md_path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Updated {md_path} ({changes} lines promoted)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("md", type=Path)
    args = parser.parse_args()
    promote(args.md)


if __name__ == "__main__":
    main()
