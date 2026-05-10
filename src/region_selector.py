from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QLabel, QWidget

from .config import ChatRegion


_OVERLAY = QColor(0, 0, 0, 110)
_BORDER = QColor(0, 200, 255)


class RegionSelector(QWidget):
    """全モニター(仮想デスクトップ)に半透明オーバーレイを出し、ドラッグで矩形選択する。

    透過ウィンドウなのでリアルタイムに OW2 の画面が見える。完了時に `finished` シグナルを
    発火するので、呼び出し側はこれを QEventLoop と組み合わせて待機できる。

    `CompositionMode_Clear` は Windows DWM と相性が悪い場合があるので使わず、
    選択矩形の外側 4 領域だけを塗ることで「中だけ素通し」を実現する。
    """

    finished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.CrossCursor)

        screen_geo = QGuiApplication.primaryScreen().virtualGeometry()
        self.setGeometry(screen_geo)
        self._virt_offset = (screen_geo.left(), screen_geo.top())

        self._origin: QPoint | None = None
        self._current: QPoint | None = None
        self._result: ChatRegion | None = None

        self._hint = QLabel(
            "チャット欄をドラッグで囲んでください  /  ESC でキャンセル",
            self,
        )
        self._hint.setStyleSheet(
            "color: white; background-color: rgba(0,0,0,200);"
            " padding: 8px 16px; border-radius: 6px; font-size: 14px;"
        )
        self._hint.adjustSize()
        self._hint.move(40, 40)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.LeftButton:
            self._origin = event.position().toPoint()
            self._current = self._origin
            self.update()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if self._origin is not None:
            self._current = event.position().toPoint()
            self.update()

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        if self._origin is not None and self._current is not None:
            rect_local = QRect(self._origin, self._current).normalized()
            if rect_local.width() >= 5 and rect_local.height() >= 5:
                ox, oy = self._virt_offset
                self._result = ChatRegion(
                    left=rect_local.left() + ox,
                    top=rect_local.top() + oy,
                    width=rect_local.width(),
                    height=rect_local.height(),
                )
        self._finish()

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        if event.key() == Qt.Key_Escape:
            self._result = None
            self._finish()

    def _finish(self) -> None:
        self.hide()
        self.finished.emit()

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        full = self.rect()

        if self._origin is None or self._current is None:
            painter.fillRect(full, _OVERLAY)
            return

        sel = QRect(self._origin, self._current).normalized().intersected(full)

        # 選択矩形の外側 4 領域だけ塗る (中はクリアのまま透過)
        painter.fillRect(0, 0, full.width(), sel.top(), _OVERLAY)
        painter.fillRect(
            0, sel.top() + sel.height(),
            full.width(), full.height() - (sel.top() + sel.height()),
            _OVERLAY,
        )
        painter.fillRect(0, sel.top(), sel.left(), sel.height(), _OVERLAY)
        painter.fillRect(
            sel.left() + sel.width(), sel.top(),
            full.width() - (sel.left() + sel.width()), sel.height(),
            _OVERLAY,
        )

        pen = QPen(_BORDER, 2)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(sel)

    def selected_region(self) -> ChatRegion | None:
        return self._result
