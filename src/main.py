from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication

from .config import load_config
from .ui.main_window import MainWindow


def main() -> int:
    cfg = load_config()
    logging.basicConfig(
        level=getattr(logging, cfg.log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    app = QApplication(sys.argv)
    app.setApplicationName("Overwatch Chat Translator")

    window = MainWindow(cfg)
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
