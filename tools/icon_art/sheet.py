"""Render the actual SVGs with the same renderer as the application."""

from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF
from PySide6.QtGui import QColor, QFont, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


def sheet(
    items: dict[str, str], path: Path, scale: float = 1, cols: int = 4, *, muted: bool = False
) -> None:
    """Pair light and dark samples at toolbar and review sizes."""
    w, h = 368, 100
    image = QImage(
        round(w * cols * scale),
        round(h * ((len(items) + cols - 1) // cols) * scale),
        QImage.Format.Format_ARGB32,
    )
    image.fill(QColor("white"))
    with QPainter(image) as painter:
        painter.scale(scale, scale)
        font = QFont("Segoe UI")
        font.setPixelSize(13)
        painter.setFont(font)
        for j, (name, svg) in enumerate(items.items()):
            x, y = j % cols * w, j // cols * h
            painter.drawText(x + 5, y + 16, name)
            painter.fillRect(x, y + 20, 180, 78, QColor("#F1F4F8" if muted else "#E2F0FF"))
            painter.fillRect(x + 182, y + 20, 180, 78, QColor("#2A2F36" if muted else "#152A5C"))
            renderer = QSvgRenderer(QByteArray(svg.encode()))
            if not renderer.isValid():
                raise ValueError(name)
            for u in (x + 4, x + 186):
                for size in (72, 32, 20, 16):
                    renderer.render(painter, QRectF(u, y + 59 - size / 2, size, size))
                    u += size + 8
    if not image.save(str(path)):
        raise OSError(path)
