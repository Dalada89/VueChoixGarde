from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap


def triangle_icon(points_left: bool, color: QColor, size: int = 16) -> QIcon:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color)

    margin = 2.0
    far_edge = float(size - 1) - margin
    middle = (size - 1) / 2
    path = QPainterPath()
    if points_left:
        path.moveTo(margin, middle)
        path.lineTo(far_edge, margin)
        path.lineTo(far_edge, far_edge)
    else:
        path.moveTo(far_edge, middle)
        path.lineTo(margin, margin)
        path.lineTo(margin, far_edge)
    path.closeSubpath()
    painter.drawPath(path)
    painter.end()
    return QIcon(pixmap)
