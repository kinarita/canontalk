"""翻訳後の音声をイヤホン／BlackHoleへ再生する（Gemini Live APIの出力: 24kHz mono PCM16）。"""
from __future__ import annotations

import queue
import threading

import numpy as np
import sounddevice as sd

from .resample import resample_int16

SOURCE_RATE = 24000

# ネットワーク経由で届く最初の音声チャンクは到着間隔が不揃いなため、
# セッション開始直後の1回だけこの秒数分だけ溜め込んでから再生を始める
# （ジッターバッファ）。値を大きくしすぎると応答が遅く感じられるため、
# あくまで最初の一撃のクリック音を防ぐ程度の短さに留める。
PREBUFFER_SECONDS = 0.08

# キューが枯渇して無音を挟む際の、無音との境界のクリックノイズを
# 減らすためのフェードイン/アウト長（サンプル数）。
FADE_SAMPLES = 64


class AudioPlayback:
    """デバイスへ mono/int16 の音声チャンクを再生する（既定は24kHz）。"""

    def __init__(self, device_index: int, level_callback=None, source_rate: int = SOURCE_RATE):
        self.device_index = device_index
        self._level_callback = level_callback
        self._source_rate = source_rate
        self.queue: queue.Queue[bytes] = queue.Queue(maxsize=200)
        self._stream: sd.OutputStream | None = None
        self._native_rate = source_rate
        self._leftover = np.zeros(0, dtype=np.int16)
        self._prebuffer_target = int(source_rate * PREBUFFER_SECONDS)
        self._priming = True
        self._buffered_lock = threading.Lock()
        self._buffered_samples = 0
        self._fade_in_pending = False

    def start(self) -> None:
        device_info = sd.query_devices(self.device_index)
        try:
            self._stream = sd.OutputStream(
                device=self.device_index,
                samplerate=self._source_rate,
                channels=1,
                dtype="int16",
                latency="high",
                callback=self._callback,
            )
            self._native_rate = self._source_rate
            self._stream.start()
        except Exception:
            native_rate = int(device_info["default_samplerate"])
            self._native_rate = native_rate
            self._stream = sd.OutputStream(
                device=self.device_index,
                samplerate=native_rate,
                channels=1,
                dtype="int16",
                latency="high",
                callback=self._callback,
            )
            self._stream.start()
        self._prebuffer_target = int(self._native_rate * PREBUFFER_SECONDS)
        self._priming = True
        self._buffered_samples = 0

    def push(self, pcm_bytes: bytes, update_level: bool = True) -> None:
        samples = np.frombuffer(pcm_bytes, dtype=np.int16)
        if update_level and self._level_callback is not None:
            self._level_callback(samples)
        if self._native_rate != self._source_rate:
            samples = resample_int16(samples, self._source_rate, self._native_rate)
        try:
            self.queue.put_nowait(samples)
        except queue.Full:
            return
        with self._buffered_lock:
            self._buffered_samples += samples.size

    def _callback(self, outdata, frames, time_info, status) -> None:
        if self._priming:
            with self._buffered_lock:
                ready = self._buffered_samples >= self._prebuffer_target
            if not ready:
                outdata[:, 0] = 0
                return
            self._priming = False

        buf = self._leftover
        while buf.size < frames:
            try:
                chunk = self.queue.get_nowait()
            except queue.Empty:
                break
            buf = np.concatenate([buf, chunk])

        if buf.size >= frames:
            out = buf[:frames].copy()
            if self._fade_in_pending and out.size > 0:
                n = min(FADE_SAMPLES, out.size)
                ramp = np.linspace(0.0, 1.0, n, dtype=np.float32)
                out[:n] = (out[:n].astype(np.float32) * ramp).astype(np.int16)
                self._fade_in_pending = False
            outdata[:, 0] = out
            self._leftover = buf[frames:]
            with self._buffered_lock:
                self._buffered_samples -= frames
        else:
            # キューが一時的に枯渇: 無音を挟んで待つ（再バッファリングはしない）。
            # ここで毎回プリバッファ量まで溜め直すと、途切れが長い周期の
            # 「オン・オフ」の波として聞こえてしまうため、瞬間的な無音挿入のみに留める。
            out = buf.copy()
            if out.size > 0:
                n = min(FADE_SAMPLES, out.size)
                ramp = np.linspace(1.0, 0.0, n, dtype=np.float32)
                out[-n:] = (out[-n:].astype(np.float32) * ramp).astype(np.int16)
            outdata[: out.size, 0] = out
            outdata[out.size :, 0] = 0
            self._leftover = np.zeros(0, dtype=np.int16)
            with self._buffered_lock:
                self._buffered_samples -= buf.size
            self._fade_in_pending = True

    def stop(self) -> None:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        self._leftover = np.zeros(0, dtype=np.int16)
        self._priming = True
        self._buffered_samples = 0
        self._fade_in_pending = False
