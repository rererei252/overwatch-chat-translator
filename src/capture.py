from __future__ import annotations

import logging
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)


class ScreenCapture:
    """DXGI Desktop Duplication API ベースのキャプチャ。

    フルスクリーン排他モードでも動作する。dxcam を内部的にラップする。
    """

    def __init__(self, output_idx: int = 0) -> None:
        import dxcam

        self._camera = dxcam.create(output_idx=output_idx, output_color="BGR")
        if self._camera is None:
            raise RuntimeError(
                f"dxcam.create() failed for output_idx={output_idx}. "
                "ディスプレイ番号が不正か、DXGI が利用不可な環境です。"
            )

    def grab(self, region: tuple[int, int, int, int]) -> Optional[np.ndarray]:
        """指定領域 (left, top, right, bottom) をキャプチャして BGR 配列を返す。

        前フレームから変更がない場合は None が返ることがある。
        """
        frame = self._camera.grab(region=region)
        if frame is None:
            logger.debug("dxcam.grab returned None (no new frame)")
        return frame

    def release(self) -> None:
        try:
            self._camera.release()
        except Exception:
            pass
