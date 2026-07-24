"""軽量なリニア補間によるリサンプリング（int16 PCM, モノラル用）。

デバイスがGemini Live APIの要求するサンプルレート（入力16kHz/出力24kHz）を
直接サポートしない場合のフォールバックとして使用する。
"""
from __future__ import annotations

import numpy as np


def resample_int16(samples: np.ndarray, src_rate: int, dst_rate: int) -> np.ndarray:
    if src_rate == dst_rate or samples.size == 0:
        return samples
    duration = samples.size / src_rate
    dst_length = max(1, int(round(duration * dst_rate)))
    src_x = np.linspace(0.0, 1.0, num=samples.size, endpoint=False)
    dst_x = np.linspace(0.0, 1.0, num=dst_length, endpoint=False)
    resampled = np.interp(dst_x, src_x, samples.astype(np.float32))
    return np.clip(resampled, -32768, 32767).astype(np.int16)


def rms_level(samples: np.ndarray) -> float:
    """0.0〜1.0に正規化した知覚的な音量レベルを返す（メーター表示用）。"""
    if samples.size == 0:
        return 0.0
    normalized = samples.astype(np.float32) / 32768.0
    rms = float(np.sqrt(np.mean(np.square(normalized))))
    # 人の聴感に近づけるための緩やかなガンマ補正
    return float(np.clip(rms**0.5 * 1.6, 0.0, 1.0))
