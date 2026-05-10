from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from ..config import AppConfig


class SettingsDialog(QDialog):
    def __init__(self, cfg: AppConfig, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Overwatch Chat Translator - 設定")
        self.setMinimumWidth(480)

        self._cfg = cfg

        self._api_edit = QLineEdit(cfg.deepl_api_key)
        self._api_edit.setPlaceholderText("xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx:fx")
        self._api_edit.setEchoMode(QLineEdit.Password)

        self._interval_edit = QSpinBox()
        self._interval_edit.setRange(1, 60)
        self._interval_edit.setValue(cfg.capture_interval_sec)
        self._interval_edit.setSuffix(" 秒")

        self._monitor_edit = QSpinBox()
        self._monitor_edit.setRange(0, 9)
        self._monitor_edit.setValue(cfg.display_monitor)

        self._region_label = QLabel(self._region_text())
        self._region_button = QPushButton("チャット領域を選択")
        self._region_button.clicked.connect(self._on_select_region)

        form = QFormLayout()
        form.addRow("DeepL API キー", self._api_edit)
        form.addRow("キャプチャ間隔", self._interval_edit)
        form.addRow("表示モニター番号", self._monitor_edit)
        form.addRow("チャット領域", self._region_label)
        form.addRow("", self._region_button)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addWidget(buttons)
        self.setLayout(layout)

    def _region_text(self) -> str:
        r = self._cfg.chat_region
        return f"({r.left}, {r.top})  {r.width} x {r.height}"

    def _on_select_region(self) -> None:
        from PySide6.QtCore import QEventLoop

        from ..region_selector import RegionSelector

        # 設定ダイアログ自体が非モーダルで開かれているので、selector も
        # トップレベル QWidget としてシンプルに表示するだけで全画面イベントを拾える
        selector = RegionSelector()
        loop = QEventLoop()
        selector.finished.connect(loop.quit)
        selector.show()
        selector.raise_()
        selector.activateWindow()
        loop.exec()

        result = selector.selected_region()
        selector.close()
        selector.deleteLater()

        if result is not None:
            self._cfg.chat_region = result
            self._region_label.setText(self._region_text())

        self.raise_()
        self.activateWindow()

    def commit(self) -> AppConfig:
        self._cfg.deepl_api_key = self._api_edit.text().strip()
        self._cfg.capture_interval_sec = self._interval_edit.value()
        self._cfg.display_monitor = self._monitor_edit.value()
        return self._cfg
