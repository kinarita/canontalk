"""各翻訳エンジンのAPIキーの安全な保存・読み込み。

macOSのキーチェーンに保存する（keyring経由）。キーチェーンが使えない環境では
ユーザーのホームディレクトリ配下の設定ファイルにフォールバックする。
"""
from __future__ import annotations

import json
from pathlib import Path

SERVICE_NAME = "CanonTalk"
KEY_NAME = "google_api_key"
OPENAI_KEY_NAME = "openai_api_key"

_FALLBACK_DIR = Path.home() / ".canontalk"
_FALLBACK_FILE = _FALLBACK_DIR / "config.json"


def _keyring_backend():
    try:
        import keyring

        return keyring
    except Exception:
        return None


def _save(key_name: str, value: str) -> None:
    value = value.strip()
    keyring = _keyring_backend()
    if keyring is not None:
        try:
            keyring.set_password(SERVICE_NAME, key_name, value)
            return
        except Exception:
            pass
    _FALLBACK_DIR.mkdir(parents=True, exist_ok=True)
    data = {}
    if _FALLBACK_FILE.exists():
        try:
            data = json.loads(_FALLBACK_FILE.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data[key_name] = value
    _FALLBACK_FILE.write_text(json.dumps(data), encoding="utf-8")
    _FALLBACK_FILE.chmod(0o600)


def _load(key_name: str) -> str:
    keyring = _keyring_backend()
    if keyring is not None:
        try:
            value = keyring.get_password(SERVICE_NAME, key_name)
            if value:
                return value
        except Exception:
            pass
    if _FALLBACK_FILE.exists():
        try:
            data = json.loads(_FALLBACK_FILE.read_text(encoding="utf-8"))
            return data.get(key_name, "")
        except Exception:
            return ""
    return ""


def save_api_key(api_key: str) -> None:
    _save(KEY_NAME, api_key)


def load_api_key() -> str:
    return _load(KEY_NAME)


def save_openai_api_key(api_key: str) -> None:
    _save(OPENAI_KEY_NAME, api_key)


def load_openai_api_key() -> str:
    return _load(OPENAI_KEY_NAME)


# --- 非機密の設定（エンジン選択・デバイス名・TTS等）--------------------
# APIキーと違い秘密情報ではないため、キーチェーンではなく単純なJSONファイル
# に保存する。デバイスは環境によってindexが変わりうるため、名前で保存し
# 起動時に一致するものを探す。
_PREFS_FILE = _FALLBACK_DIR / "preferences.json"


def save_preferences(preferences: dict) -> None:
    _FALLBACK_DIR.mkdir(parents=True, exist_ok=True)
    _PREFS_FILE.write_text(
        json.dumps(preferences, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def load_preferences() -> dict:
    if not _PREFS_FILE.exists():
        return {}
    try:
        return json.loads(_PREFS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}
