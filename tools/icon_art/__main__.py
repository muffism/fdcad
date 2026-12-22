"""Run python -m tools.icon_art from the repository root to rebuild both sets."""

import argparse
from pathlib import Path

from PySide6.QtGui import QGuiApplication

from fdcad.ui.icons.art import professional

from . import ROOT, draw
from .sheet import sheet


def main() -> None:
    """Write changed SVGs and paginated light and dark review sheets."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(".codex-review/pkg_art"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    app = QGuiApplication([])
    for style in ("modern", "classic"):
        drawings = draw(style)
        folder = ROOT / style
        folder.mkdir(exist_ok=True)
        for name, svg in drawings.items():
            path = folder / f"{name}.svg"
            if not path.exists() or path.read_bytes() != svg.encode():
                path.write_bytes(svg.encode())
        keys = sorted(drawings)
        for index in range(0, len(keys), 40):
            page = {k: drawings[k] for k in keys[index : index + 40]}
            number = index // 40 + 1
            if style == "modern":
                sheet(
                    {k: professional(v) for k, v in page.items()},
                    args.out / f"professional-{number:02}.png",
                    muted=True,
                )
            sheet(page, args.out / f"{style}-{number:02}.png")
    app.quit()


if __name__ == "__main__":
    main()
