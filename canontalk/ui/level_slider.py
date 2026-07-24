"""iPhoneの音量バーのような、縦型のリアルタイム音声レベルメーター。"""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget


class LevelSlider(QWidget):
    """0.0〜1.0のレベルを滑らかにアニメーションしながら描画するメーター。"""

    def __init__(
        self, accent_color: str, parent: QWidget | None = None, min_height: int = 220
    ) -> None:
        super().__init__(parent)
        self._target = 0.0
        self._current = 0.0
        self._accent = QColor(accent_color)
        self._track_color = QColor("#E5E5EA")
        self.setMinimumSize(48, min_height)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(33)

    def set_level(self, value: float) -> None:
        self._target = 0.0 if value < 0.0 else (1.0 if value > 1.0 else value)

    def reset(self) -> None:
        self._target = 0.0
        self._current = 0.0
        self.update()

    def _animate(self) -> None:
        diff = self._target - self._current
        if diff > 0:
            self._current += diff * 0.6
        else:
            self._current += diff * 0.15
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect().adjusted(6, 4, -6, -4))
        radius = rect.width() / 2

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._track_color)
        painter.drawRoundedRect(rect, radius, radius)

        fill_height = rect.height() * self._current
        if fill_height > 1.0:
            fill_rect = QRectF(
                rect.left(), rect.bottom() - fill_height, rect.width(), fill_height
            )
            painter.setBrush(self._accent)
            painter.drawRoundedRect(fill_rect, radius, radius)
        painter.end()
