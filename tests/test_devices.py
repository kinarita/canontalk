"""audio/devices.pyのテスト。

sounddevice（PortAudio）が返すデバイス名に制御文字が混入していると、
コンボボックスの表示が崩れる実バグが過去に見つかっている（Bluetooth
デバイス「Pebble V3」の名前に\\r\\nが混入していたケース）。実機のオーディオ
デバイスがなくても再現できるよう、sd.query_devices()をモックして確認する。
"""
from __future__ import annotations

from canontalk.audio import devices


class _FakeDevices(list):
    """sd.query_devices()の戻り値（イテレート可能なdictのリスト）を模する。"""


def test_refresh_devices_strips_control_characters(monkeypatch):
    fake = [
        {
            "name": " Pebble V3\r\n",
            "max_input_channels": 0,
            "max_output_channels": 2,
            "default_samplerate": 44100.0,
        },
        {
            "name": "BlackHole 2ch",
            "max_input_channels": 2,
            "max_output_channels": 2,
            "default_samplerate": 48000.0,
        },
    ]
    monkeypatch.setattr(devices.sd, "query_devices", lambda: fake)
    monkeypatch.setattr(devices.sd, "_terminate", lambda: None)
    monkeypatch.setattr(devices.sd, "_initialize", lambda: None)

    result = devices.refresh_devices()

    assert result[0].name == "Pebble V3"
    assert "\r" not in result[0].name
    assert "\n" not in result[0].name
    assert result[1].name == "BlackHole 2ch"


def test_guess_blackhole_matches_case_insensitively(monkeypatch):
    devs = [
        devices.AudioDevice(0, "Yeti Stereo Microphone", 1, 0, 44100.0),
        devices.AudioDevice(1, "BlackHole 2ch", 2, 2, 48000.0),
    ]
    found = devices.guess_blackhole(devs)
    assert found is not None
    assert found.name == "BlackHole 2ch"


def test_guess_default_mic_skips_blackhole():
    devs = [
        devices.AudioDevice(0, "BlackHole 2ch", 2, 2, 48000.0),
        devices.AudioDevice(1, "Yeti Stereo Microphone", 1, 0, 44100.0),
    ]
    mic = devices.guess_default_mic(devs)
    assert mic is not None
    assert mic.name == "Yeti Stereo Microphone"


def test_guess_default_output_skips_blackhole():
    devs = [
        devices.AudioDevice(0, "BlackHole 2ch", 2, 2, 48000.0),
        devices.AudioDevice(1, "MacBook Airのスピーカー", 0, 2, 44100.0),
    ]
    out = devices.guess_default_output(devs)
    assert out is not None
    assert out.name == "MacBook Airのスピーカー"
