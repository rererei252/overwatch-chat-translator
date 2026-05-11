from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from PySide6.QtWidgets import QApplication

from .config import load_config, user_data_dir
from .ui.main_window import MainWindow


def _setup_logging(level_name: str) -> None:
    """ファイル + 標準エラー出力にログを出す。バンドル時は stdout/stderr が無いのでファイルだけが頼り。"""
    level = getattr(logging, level_name, logging.INFO)
    log_path = user_data_dir() / "app.log"
    fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"

    root = logging.getLogger()
    root.setLevel(level)
    # 既存ハンドラを除去 (basicConfig との競合防止)
    for h in list(root.handlers):
        root.removeHandler(h)

    file_handler = RotatingFileHandler(
        log_path, maxBytes=2_000_000, backupCount=2, encoding="utf-8"
    )
    file_handler.setFormatter(logging.Formatter(fmt))
    root.addHandler(file_handler)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(logging.Formatter(fmt))
    root.addHandler(stream_handler)


def main() -> int:
    cfg = load_config()
    _setup_logging(cfg.log_level)
    logging.getLogger(__name__).info(
        "Starting Overwatch Chat Translator (data dir: %s)", user_data_dir()
    )

    app = QApplication(sys.argv)
    app.setApplicationName("Overwatch Chat Translator")

    window = MainWindow(cfg)
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
