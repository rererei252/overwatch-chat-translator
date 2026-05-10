from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


CONFIG_FILENAME = "config.yaml"
APP_DIR_NAME = "OverwatchChatTranslator"


@dataclass
class ChatRegion:
    left: int = 0
    top: int = 0
    width: int = 800
    height: int = 300

    def as_bbox(self) -> tuple[int, int, int, int]:
        return (self.left, self.top, self.left + self.width, self.top + self.height)


@dataclass
class OCRConfig:
    language_mode: str = "auto"
    use_gpu: bool = True
    confidence_threshold: float = 0.7


@dataclass
class DisplayConfig:
    always_on_top: bool = True
    max_history: int = 50
    fade_after_sec: int = 60


@dataclass
class AppConfig:
    deepl_api_key: str = ""
    target_lang: str = "JA"
    capture_interval_sec: int = 7
    chat_region: ChatRegion = field(default_factory=ChatRegion)
    display_monitor: int = 1
    ocr: OCRConfig = field(default_factory=OCRConfig)
    display: DisplayConfig = field(default_factory=DisplayConfig)
    log_level: str = "INFO"


def _is_frozen() -> bool:
    """PyInstaller などで .exe にバンドルされた状態かを判定。"""
    return bool(getattr(sys, "frozen", False))


def user_data_dir() -> Path:
    """ユーザー設定の保存場所を返す。

    - フリーズ時 (.exe実行): %APPDATA%\\OverwatchChatTranslator (書き込み可)
    - 開発時 (python -m src.main): プロジェクトルート (リポジトリ直下)
    """
    if _is_frozen():
        base = Path(os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming"))
        d = base / APP_DIR_NAME
        d.mkdir(parents=True, exist_ok=True)
        return d
    return Path(__file__).resolve().parent.parent


def config_path() -> Path:
    return user_data_dir() / CONFIG_FILENAME


def _default_payload() -> dict[str, Any]:
    """デフォルト設定の辞書 (config.example.yaml の内容と一致)。"""
    return {
        "deepl_api_key": "",
        "target_lang": "JA",
        "capture_interval_sec": 7,
        "chat_region": {"left": 0, "top": 0, "width": 800, "height": 300},
        "display_monitor": 1,
        "ocr": {"language_mode": "auto", "use_gpu": True, "confidence_threshold": 0.7},
        "display": {"always_on_top": True, "max_history": 50, "fade_after_sec": 60},
        "log_level": "INFO",
    }


def ensure_config_exists() -> Path:
    cfg = config_path()
    if not cfg.exists():
        with cfg.open("w", encoding="utf-8") as f:
            yaml.safe_dump(_default_payload(), f, allow_unicode=True, sort_keys=False)
    return cfg


def load_config() -> AppConfig:
    path = ensure_config_exists()
    with path.open("r", encoding="utf-8") as f:
        raw: dict[str, Any] = yaml.safe_load(f) or {}

    region_raw = raw.get("chat_region", {}) or {}
    ocr_raw = raw.get("ocr", {}) or {}
    display_raw = raw.get("display", {}) or {}

    return AppConfig(
        deepl_api_key=raw.get("deepl_api_key", ""),
        target_lang=raw.get("target_lang", "JA"),
        capture_interval_sec=int(raw.get("capture_interval_sec", 7)),
        chat_region=ChatRegion(**region_raw),
        display_monitor=int(raw.get("display_monitor", 1)),
        ocr=OCRConfig(**ocr_raw),
        display=DisplayConfig(**display_raw),
        log_level=raw.get("log_level", "INFO"),
    )


def save_config(cfg: AppConfig) -> None:
    payload = {
        "deepl_api_key": cfg.deepl_api_key,
        "target_lang": cfg.target_lang,
        "capture_interval_sec": cfg.capture_interval_sec,
        "chat_region": {
            "left": cfg.chat_region.left,
            "top": cfg.chat_region.top,
            "width": cfg.chat_region.width,
            "height": cfg.chat_region.height,
        },
        "display_monitor": cfg.display_monitor,
        "ocr": {
            "language_mode": cfg.ocr.language_mode,
            "use_gpu": cfg.ocr.use_gpu,
            "confidence_threshold": cfg.ocr.confidence_threshold,
        },
        "display": {
            "always_on_top": cfg.display.always_on_top,
            "max_history": cfg.display.max_history,
            "fade_after_sec": cfg.display.fade_after_sec,
        },
        "log_level": cfg.log_level,
    }
    with config_path().open("w", encoding="utf-8") as f:
        yaml.safe_dump(payload, f, allow_unicode=True, sort_keys=False)
