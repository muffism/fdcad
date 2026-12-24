"""Print the text of a GitHub release (D2991).

    uv run python tools/release_notes.py 1.0.0

The text is the page of that version, ``docs/RELEASE_NOTES_X.Y.Z.md`` or, for X.Y.0,
``docs/RELEASE_NOTES_X.Y.md``. Without one it is the section of that version in
``CHANGELOG.md``. GitHub refuses a release text of more than 125,000
characters, so a longer one fails here, before anything is published. Uses only the
standard library, so the publish job needs no project install.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
#: The longest release text GitHub takes.
LIMIT = 125_000


def release_notes(version: str, root: Path = ROOT) -> str:
    """The release text for ``version``; ValueError when there is none or it is too long."""
    # The page of 1.0 is the text of 1.0.0 only, not of 1.0.1 (D2993).
    short = version.removesuffix(".0") if version.count(".") == 2 else version
    page = root / "docs" / f"RELEASE_NOTES_{short}.md"
    if page.is_file():
        source = page.name
        # The release page has its own title.
        text = re.sub(r"\A# [^\n]*\n", "", page.read_text(encoding="utf-8"))
    else:
        source = "CHANGELOG.md"
        changelog = (root / source).read_text(encoding="utf-8")
        found = re.search(
            rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)", changelog, re.M | re.S
        )
        text = found.group(1) if found else ""
    text = text.strip()
    if not text:
        raise ValueError(f"No release text for {version}. Add docs/RELEASE_NOTES_{short}.md.")
    if len(text) > LIMIT:
        raise ValueError(
            f"The release text in {source} has {len(text)} characters and GitHub takes {LIMIT}. "
            f"Write a shorter docs/RELEASE_NOTES_{short}.md."
        )
    return text + "\n"


def main(argv: list[str]) -> int:
    """Command line entry: one argument, the version."""
    if len(argv) != 2:
        print("usage: release_notes.py VERSION", file=sys.stderr)
        return 2
    try:
        text = release_notes(argv[1])
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    sys.stdout.buffer.write(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
