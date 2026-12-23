from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer


@lru_cache(maxsize=128)
def _render_lucide_pixmap(name: str, colour: str, size: int, dpr: float) -> QPixmap:
    if not name or name in {".", ".."} or "/" in name or "\\" in name:
        raise FileNotFoundError(f"Unknown Lucide icon: {name}")

    icon_path = Path(__file__).parents[1] / "resources" / "icons" / f"{name}.svg"
    try:
        svg_data = icon_path.read_bytes()
    except FileNotFoundError as error:
        raise FileNotFoundError(f"Unknown Lucide icon: {name}") from error

    renderer = QSvgRenderer(QByteArray(svg_data.replace(b"currentColor", colour.encode("ascii"))))
    pixel_size = max(1, round(size * dpr))
    pixmap = QPixmap(pixel_size, pixel_size)
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    try:
        renderer.render(painter)
    finally:
        painter.end()
    return pixmap


def lucide_icon(name: str, colour: str, disabled_colour: str, size: int = 20) -> QIcon:
    screen = QGuiApplication.primaryScreen()
    dpr = float(screen.devicePixelRatio()) if screen is not None else 1.0
    icon = QIcon()
    icon.addPixmap(_render_lucide_pixmap(name, colour, size, dpr), QIcon.Mode.Normal)
    icon.addPixmap(_render_lucide_pixmap(name, disabled_colour, size, dpr), QIcon.Mode.Disabled)
    return icon
