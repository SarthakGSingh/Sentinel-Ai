"""Shared visual widgets for Sentinel's compact desktop interface."""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


class SurfaceCard(QFrame):
    """A flat, dark panel used across every Sentinel view."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("surfaceCard")
        self.content_layout = QVBoxLayout(self)
        self.content_layout.setContentsMargins(16, 15, 16, 15)
        self.content_layout.setSpacing(12)


class GlyphBadge(QLabel):
    """A compact colored badge used where the reference uses an application icon."""

    def __init__(
        self,
        glyph: str,
        accent: str = "blue",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(glyph, parent)
        self.setObjectName("glyphBadge")
        self.setProperty("accent", accent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFixedSize(30, 30)


class ActionTile(QFrame):
    """Clickable action tile with an icon badge, title, and supporting text."""

    clicked = Signal()

    def __init__(
        self,
        glyph: str,
        title: str,
        subtitle: str,
        accent: str = "blue",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("actionTile")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(64)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)
        layout.addWidget(GlyphBadge(glyph, accent))

        labels = QVBoxLayout()
        labels.setSpacing(2)
        title_label = QLabel(title)
        title_label.setObjectName("actionTileTitle")
        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("actionTileSubtitle")
        labels.addWidget(title_label)
        labels.addWidget(subtitle_label)
        layout.addLayout(labels, 1)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(
            event.position().toPoint()
        ):
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class AppTile(QFrame):
    """Square application or plugin tile used in visual grids."""

    clicked = Signal()

    def __init__(
        self,
        glyph: str,
        title: str,
        subtitle: str,
        accent: str = "blue",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("appTile")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumSize(108, 102)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 9)
        layout.setSpacing(5)
        layout.addWidget(GlyphBadge(glyph, accent), alignment=Qt.AlignmentFlag.AlignLeft)

        title_label = QLabel(title)
        title_label.setObjectName("appTileTitle")
        title_label.setWordWrap(True)
        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("appTileSubtitle")
        subtitle_label.setWordWrap(True)
        layout.addWidget(title_label)
        layout.addWidget(subtitle_label)
        layout.addStretch()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(
            event.position().toPoint()
        ):
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class MetricRing(QWidget):
    """A small circular system metric matching the dashboard reference."""

    def __init__(
        self,
        title: str,
        accent: str = "#2f7df6",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.title = title
        self.accent = QColor(accent)
        self.value = 0.0
        self.detail = "--"
        self.setMinimumSize(92, 114)

    def set_metric(self, value: float | None, detail: str = "") -> None:
        self.value = max(0.0, min(float(value or 0.0), 100.0))
        self.detail = detail or "--"
        self.update()

    def paintEvent(self, event) -> None:
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        size = min(self.width() - 20, 64)
        x = (self.width() - size) / 2
        ring_rect = QRectF(x, 13, size, size)

        track_pen = QPen(QColor("#1a2940"), 5)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(track_pen)
        painter.drawArc(ring_rect, 0, 360 * 16)

        value_pen = QPen(self.accent, 5)
        value_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(value_pen)
        painter.drawArc(ring_rect, 90 * 16, -int(self.value / 100 * 360 * 16))

        painter.setPen(QColor("#edf3ff"))
        percent_font = QFont("Segoe UI", 11)
        percent_font.setBold(True)
        painter.setFont(percent_font)
        painter.drawText(ring_rect, Qt.AlignmentFlag.AlignCenter, f"{self.value:.0f}%")

        painter.setPen(QColor("#d9e5f7"))
        title_font = QFont("Segoe UI", 9)
        title_font.setBold(True)
        painter.setFont(title_font)
        painter.drawText(
            QRectF(0, 84, self.width(), 16),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
            self.title,
        )

        painter.setPen(QColor("#8091aa"))
        detail_font = QFont("Segoe UI", 7)
        painter.setFont(detail_font)
        painter.drawText(
            QRectF(0, 101, self.width(), 13),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
            self.detail,
        )
