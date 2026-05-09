from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


# OCR の言語判定結果 -> DeepL の source_lang
DEEPL_SOURCE_MAP = {
    "ja": "JA",
    "ko": "KO",
    "zh": "ZH",
    "en": "EN",
}


@dataclass
class Translation:
    original: str
    translated: str
    source_lang: str
    target_lang: str


class DeepLTranslator:
    def __init__(self, api_key: str, target_lang: str = "JA") -> None:
        if not api_key:
            raise ValueError("DeepL API キーが設定されていません。設定画面から入力してください。")
        import deepl

        self._client = deepl.Translator(api_key)
        self._target = target_lang

    def translate(self, text: str, source_lang: str | None = None) -> Translation:
        deepl_source = DEEPL_SOURCE_MAP.get(source_lang or "", None)

        # 既に target と同言語なら翻訳しない
        if deepl_source == self._target:
            return Translation(
                original=text,
                translated=text,
                source_lang=deepl_source or "",
                target_lang=self._target,
            )

        result = self._client.translate_text(
            text,
            source_lang=deepl_source,
            target_lang=self._target,
        )
        translated = result.text if hasattr(result, "text") else str(result)
        detected = getattr(result, "detected_source_lang", deepl_source or "")
        return Translation(
            original=text,
            translated=translated,
            source_lang=detected,
            target_lang=self._target,
        )

    def usage(self) -> tuple[int, int]:
        """DeepL Free 残量を返す (使用文字数, 上限文字数)。"""
        u = self._client.get_usage()
        if u.character is None:
            return (0, 0)
        return (u.character.count, u.character.limit)
