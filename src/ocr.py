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
    detected_lang: str  # "ja" / "ko" / "ch" / "en" / "unknown"


# PaddleOCR の言語コード
PADDLE_LANGS = ("japan", "korean", "ch", "en")


def _classify_lang(text: str) -> str:
    """文字種から言語をざっくり判定する。"""
    has_hiragana_katakana = any("぀" <= c <= "ヿ" for c in text)
    has_hangul = any("가" <= c <= "힣" for c in text)
    has_cjk = any("一" <= c <= "鿿" for c in text)
    has_latin = any(("a" <= c.lower() <= "z") for c in text)

    if has_hangul:
        return "ko"
    if has_hiragana_katakana:
        return "ja"
    if has_cjk:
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

        for engine in self._engines.values():
            try:
                raw = engine.ocr(image_bgr, cls=False)
            except Exception:
                logger.exception("PaddleOCR.ocr failed")
                continue
            if not raw or not raw[0]:
                continue
            for line in raw[0]:
                _, (text, conf) = line
                text = text.strip()
                if not text or conf < self._threshold:
                    continue
                lang = _classify_lang(text)
                key = text  # 同じ文字列を複数モデルが拾うので重複排除
                existing = candidates.get(key)
                if existing is None or conf > existing.confidence:
                    candidates[key] = OCRResult(text=text, confidence=conf, detected_lang=lang)

        # 信頼度降順
        return sorted(candidates.values(), key=lambda r: r.confidence, reverse=True)
