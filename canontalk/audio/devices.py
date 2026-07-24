"""Macのオーディオデバイスを検知・列挙するヘルパー。"""
from __future__ import annotations

from dataclasses import dataclass

import sounddevice as sd


@dataclass(frozen=True)
class AudioDevice:
    index: int
    name: str
    max_input_channels: int
    max_output_channels: int
    default_samplerate: float

    @property
    def is_input(self) -> bool:
        return self.max_input_channels > 0

    @property
    def is_output(self) -> bool:
        return self.max_output_channels > 0


def refresh_devices() -> list[AudioDevice]:
    """PortAudioが認識している全デバイスを取得する。"""
    sd._terminate()
    sd._initialize()
    devices = []
    for i, info in enumerate(sd.query_devices()):
        # 一部のBluetoothデバイス等は、PortAudioが返すデバイス名に
        # 制御文字（\r\n等）が混入していることがある。そのままUIの
        # コンボボックスに渡すと改行として解釈され、テキストが
        # 縦方向に欠けて表示される不具合の原因になるため、ここで除去する。
        raw_name = info["name"]
        name = "".join(ch for ch in raw_name if ch.isprintable()).strip()
        devices.append(
            AudioDevice(
                index=i,
                name=name or raw_name.strip(),
                max_input_channels=info["max_input_channels"],
                max_output_channels=info["max_output_channels"],
                default_samplerate=info["default_samplerate"],
            )
        )
    return devices


def list_input_devices() -> list[AudioDevice]:
    return [d for d in refresh_devices() if d.is_input]


def list_output_devices() -> list[AudioDevice]:
    return [d for d in refresh_devices() if d.is_output]


def guess_default_mic(devices: list[AudioDevice]) -> AudioDevice | None:
    inputs = [d for d in devices if d.is_input]
    for d in inputs:
        if "blackhole" not in d.name.lower():
            return d
    return inputs[0] if inputs else None


def guess_blackhole(devices: list[AudioDevice]) -> AudioDevice | None:
    for d in devices:
        if d.is_input and "blackhole" in d.name.lower():
            return d
    return None


def guess_default_output(devices: list[AudioDevice]) -> AudioDevice | None:
    outputs = [d for d in devices if d.is_output]
    for d in outputs:
        if "blackhole" not in d.name.lower():
            return d
    return outputs[0] if outputs else None
