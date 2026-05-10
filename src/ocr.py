from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class OCRResult:
    text: str
    confidence: float
    detected_lang: str  # "ja" / "ko" / "zh" / "en" / "unknown"


# PaddleOCR の言語コード
PADDLE_LANGS = ("japan", "korean", "ch", "en")

# PaddleOCR エンジン名 → 標準言語コード
ENGINE_LANG = {"japan": "ja", "korean": "ko", "ch": "zh", "en": "en"}


def _classify_lang(text: str, engine_lang: str | None = None) -> str:
    """文字種から言語を判定する。確信が持てない場合は engine_lang をフォールバックに使う。

    - ハングルがあれば "ko" 確定
    - ひらがな/カタカナがあれば "ja" 確定
    - CJK 漢字のみの場合: engine_lang が "ja" ならそちらを優先 (日本語の漢字単独表現)
                         そうでなければ "zh"
    - ラテン文字主体なら "en"
    """
    has_hiragana_katakana = any("぀" <= c <= "ヿ" for c in text)
    has_hangul = any("가" <= c <= "힣" for c in text)
    has_cjk = any("一" <= c <= "鿿" for c in text)
    has_latin = any(("a" <= c.lower() <= "z") for c in text)

    if has_hangul:
        return "ko"
    if has_hiragana_katakana:
        return "ja"
    if has_cjk:
        # 漢字のみテキストはエンジン由来言語を尊重 (japan エンジンが拾った日本語の可能性)
        if engine_lang == "ja":
            return "ja"
        return "zh"
    if has_latin:
        return "en"
    return "unknown"


class MultiLangOCR:
    """PaddleOCR を複数言語モデルで実行し、結果をマージする。

    language_mode="auto" の場合は jp/ko/zh/en の全モデルを起動して
    各行の言語を文字種から判定する。単一指定もサポート。
    """

    def __init__(
        self,
        language_mode: str = "auto",
        use_gpu: bool = True,
        confidence_threshold: float = 0.7,
    ) -> None:
        from paddleocr import PaddleOCR

        self._threshold = confidence_threshold
        self._engines: dict[str, PaddleOCR] = {}

        if language_mode == "auto":
            target_langs = PADDLE_LANGS
        elif language_mode in PADDLE_LANGS:
            target_langs = (language_mode,)
        else:
            raise ValueError(f"unknown language_mode: {language_mode}")

        for lang in target_langs:
            logger.info("Loading PaddleOCR model: %s (gpu=%s)", lang, use_gpu)
            self._engines[lang] = PaddleOCR(
                use_angle_cls=False,
                lang=lang,
                use_gpu=use_gpu,
                show_log=False,
            )

    def recognize(self, image_bgr: np.ndarray) -> list[OCRResult]:
        """画像から文字を抽出。重複行は信頼度が高い方を採用。"""
        candidates: dict[str, OCRResult] = {}

        for engine_name, engine in self._engines.items():
            engine_lang = ENGINE_LANG.get(engine_name)
            try:
                raw = engine.ocr(image_bgr, cls=False)
            except Exception:
                logger.exception("PaddleOCR.ocr failed (engine=%s)", engine_name)
                continue
            if not raw or not raw[0]:
                continue
            for line in raw[0]:
                _, (text, conf) = line
                text = text.strip()
                if not text or conf < self._threshold:
                    continue
                lang = _classify_lang(text, engine_lang=engine_lang)
                key = text
                existing = candidates.get(key)
                if existing is None or conf > existing.confidence:
                    candidates[key] = OCRResult(text=text, confidence=conf, detected_lang=lang)

        return sorted(candidates.values(), key=lambda r: r.confidence, reverse=True)
