from __future__ import annotations

import logging
from datetime import datetime

from PySide6.QtCore import QObject, QThread, Qt, Signal
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from ..config import AppConfig, save_config
from ..translator import Translation
from .settings_dialog import SettingsDialog

logger = logging.getLogger(__name__)


class TranslationWorker(QObject):
    """別スレッドでキャプチャ→OCR→翻訳ループを回す。"""

    translated = Signal(object)  # Translation
    error = Signal(str)
    status = Signal(str)
    finished = Signal()

    def __init__(self, cfg: AppConfig) -> None:
        super().__init__()
        self._cfg = cfg
        self._running = False

    def stop(self) -> None:
        self._running = False

    def run(self) -> None:
        self._running = True
        ocr = None
        translator = None
        cam = None
        try:
            try:
                self.status.emit("OCR モデル読み込み中... (初回30秒)")
                logger.info("Initializing PaddleOCR (mode=%s, gpu=%s)",
                            self._cfg.ocr.language_mode, self._cfg.ocr.use_gpu)
                from ..ocr import MultiLangOCR
                ocr = MultiLangOCR(
                    language_mode=self._cfg.ocr.language_mode,
                    use_gpu=self._cfg.ocr.use_gpu,
                    confidence_threshold=self._cfg.ocr.confidence_threshold,
                )
            except Exception as e:
                logger.exception("OCR init failed")
                self.error.emit(f"OCR初期化失敗: {e}")
                return

            try:
                self.status.emit("翻訳エンジン初期化中...")
                logger.info("Initializing DeepL translator")
                from ..translator import DeepLTranslator
                translator = DeepLTranslator(
                    api_key=self._cfg.deepl_api_key,
                    target_lang=self._cfg.target_lang,
                )
            except Exception as e:
                logger.exception("translator init failed")
                self.error.emit(f"翻訳エンジン初期化失敗: {e}")
                return

            try:
                self.status.emit("画面キャプチャ初期化中...")
                logger.info("Initializing dxcam screen capture")
                from ..capture import ScreenCapture
                cam = ScreenCapture(output_idx=0)
            except Exception as e:
                logger.exception("capture init failed")
                self.error.emit(f"画面キャプチャ初期化失敗: {e}")
                return

            self.status.emit("動作中")
            logger.info("Worker loop starting")
            seen: set[str] = set()
            import time

            while self._running:
                bbox = self._cfg.chat_region.as_bbox()
                frame = cam.grab(bbox)
                if frame is not None:
                    results = ocr.recognize(frame)
                    for r in results:
                        if r.text in seen:
                            continue
                        seen.add(r.text)
                        if len(seen) > 500:
                            seen = set(list(seen)[-250:])
                        deepl_src = {"ja": "JA", "ko": "KO", "zh": "ZH", "en": "EN"}.get(
                            r.detected_lang, ""
                        )
                        if deepl_src and deepl_src == self._cfg.target_lang:
                            continue
                        try:
                            t = translator.translate(r.text, source_lang=r.detected_lang)
                            self.translated.emit(t)
                        except Exception as e:
                            logger.exception("translate failed")
                            self.error.emit(f"翻訳失敗: {e}")
                time.sleep(self._cfg.capture_interval_sec)
        except Exception as e:
            logger.exception("worker unexpected failure")
            self.error.emit(f"予期しないエラー: {e}")
        finally:
            if cam is not None:
                try:
                    cam.release()
                except Exception:
                    pass
            logger.info("Worker stopped")
            self.finished.emit()


class MainWindow(QMainWindow):
    def __init__(self, cfg: AppConfig) -> None:
        super().__init__()
        self._cfg = cfg
        self._worker: TranslationWorker | None = None
        self._thread: QThread | None = None

        self.setWindowTitle("Overwatch Chat Translator")
        self.resize(560, 720)
        if cfg.display.always_on_top:
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)

        self._list = QListWidget()
        self._list.setWordWrap(True)
        self._list.setFont(QFont("Yu Gothic UI", 11))

        self._start_btn = QPushButton("Start")
        self._start_btn.clicked.connect(self._on_start)
        self._stop_btn = QPushButton("Stop")
        self._stop_btn.clicked.connect(self._on_stop)
        self._stop_btn.setEnabled(False)
        self._settings_btn = QPushButton("設定")
        self._settings_btn.clicked.connect(self._on_settings)
        self._clear_btn = QPushButton("履歴クリア")
        self._clear_btn.clicked.connect(self._list.clear)

        button_row = QHBoxLayout()
        button_row.addWidget(self._start_btn)
        button_row.addWidget(self._stop_btn)
        button_row.addWidget(self._settings_btn)
        button_row.addWidget(self._clear_btn)

        layout = QVBoxLayout()
        layout.addLayout(button_row)
        layout.addWidget(self._list)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self._status_label = QLabel("待機中")
        status = QStatusBar()
        status.addWidget(self._status_label)
        self.setStatusBar(status)

        self._move_to_configured_monitor()

    def _move_to_configured_monitor(self) -> None:
        from PySide6.QtGui import QGuiApplication

        screens = QGuiApplication.screens()
        idx = self._cfg.display_monitor
        if 0 <= idx < len(screens):
            geo = screens[idx].geometry()
            self.move(geo.left() + 40, geo.top() + 40)

    def _append_translation(self, t: Translation) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        text = f"[{ts}] [{t.source_lang or '?'}→{t.target_lang}]\n  原文: {t.original}\n  訳文: {t.translated}"
        item = QListWidgetItem(text)
        self._list.addItem(item)
        self._list.scrollToBottom()

        max_items = self._cfg.display.max_history
        while self._list.count() > max_items:
            self._list.takeItem(0)

    def _on_start(self) -> None:
        if not self._cfg.deepl_api_key:
            self._status_label.setText("先に設定から DeepL API キーを入力してください")
            return

        self._worker = TranslationWorker(self._cfg)
        self._thread = QThread()
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.translated.connect(self._append_translation)
        self._worker.status.connect(self._status_label.setText)
        self._worker.error.connect(self._show_error)
        self._worker.finished.connect(self._thread.quit)
        self._worker.finished.connect(self._on_worker_finished)
        self._thread.start()

        self._start_btn.setEnabled(False)
        self._stop_btn.setEnabled(True)
        self._settings_btn.setEnabled(False)

    def _on_stop(self) -> None:
        if self._worker is not None:
            self._worker.stop()
        self._stop_btn.setEnabled(False)
        self._status_label.setText("停止中...")

    def _show_error(self, message: str) -> None:
        """エラーをステータスバーに表示しつつ、ポップアップでも通知 (見落とし防止)"""
        self._status_label.setText(f"エラー: {message}")
        QMessageBox.critical(
            self,
            "エラー",
            f"{message}\n\n詳細ログ:\n%APPDATA%\\OverwatchChatTranslator\\app.log",
        )

    def _on_worker_finished(self) -> None:
        self._start_btn.setEnabled(True)
        self._stop_btn.setEnabled(False)
        self._settings_btn.setEnabled(True)
        self._status_label.setText("停止")

    def _on_settings(self) -> None:
        # exec() (モーダル) だと領域選択 widget が親のモーダルスコープに
        # 入らず入力を拾えなくなるため、show() で非モーダルに開く
        if getattr(self, "_settings_dlg", None) is not None and self._settings_dlg.isVisible():
            self._settings_dlg.raise_()
            self._settings_dlg.activateWindow()
            return
        self._settings_dlg = SettingsDialog(self._cfg, parent=self)
        self._settings_dlg.accepted.connect(self._on_settings_accepted)
        self._settings_dlg.show()

    def _on_settings_accepted(self) -> None:
        self._cfg = self._settings_dlg.commit()
        save_config(self._cfg)
        self._move_to_configured_monitor()
        self._status_label.setText("設定を保存しました")

    def closeEvent(self, event) -> None:  # type: ignore[override]
        if self._worker is not None:
            self._worker.stop()
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait(2000)
        super().closeEvent(event)
