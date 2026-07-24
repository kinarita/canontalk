"""マイク／BlackHoleからの音声キャプチャ（Gemini Live API送信用: 16kHz mono PCM16）。"""
from __future__ import annotations

import queue
import threading

import numpy as np
import sounddevice as sd

from .resample import resample_int16

TARGET_RATE = 16000
CHUNK_MS = 100


class AudioCapture:
    """指定デバイスから音声を取り込み、target_rate/mono/int16のチャンクをキューへ積む。"""

    def __init__(self, device_index: int, level_callback=None, target_rate: int = TARGET_RATE):
        self.device_index = device_index
        self._level_callback = level_callback
        self._target_rate = target_rate
        self.queue: queue.Queue[bytes] = queue.Queue(maxsize=50)
        self._stream: sd.InputStream | None = None
        self._native_rate = target_rate
        self._lock = threading.Lock()

    def start(self) -> None:
        device_info = sd.query_devices(self.device_index)
        try:
            self._stream = sd.InputStream(
                device=self.device_index,
                samplerate=self._target_rate,
                channels=1,
                dtype="int16",
                blocksize=int(self._target_rate * CHUNK_MS / 1000),
                callback=self._callback,
            )
            self._native_rate = self._target_rate
            self._stream.start()
        except Exception:
            native_rate = int(device_info["default_samplerate"])
            self._native_rate = native_rate
            self._stream = sd.InputStream(
                device=self.device_index,
                samplerate=native_rate,
                channels=1,
                dtype="int16",
                blocksize=int(native_rate * CHUNK_MS / 1000),
                callback=self._callback,
            )
            self._stream.start()

    def _callback(self, indata, frames, time_info, status) -> None:
        samples = np.asarray(indata[:, 0])
        if self._native_rate != self._target_rate:
            samples = resample_int16(samples, self._native_rate, self._target_rate)
        if self._level_callback is not None:
            self._level_callback(samples)
        try:
            self.queue.put_nowait(samples.tobytes())
        except queue.Full:
            pass

    def stop(self) -> None:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
