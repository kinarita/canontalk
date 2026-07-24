"""通訳セッションの会話記録をローカルに保存する。

~/.canontalk/transcripts/ 配下に、会話開始時刻をファイル名にした
プレーンテキストファイルとして保存する。クラウド同期や外部送信は行わず、
このMac上にのみ残る。通訳の停止/再開をまたいで同じ会話が続く間は
同じファイルに追記し続け、字幕がクリアされたら次の会話用に新しい
ファイルを使う。
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

_TRANSCRIPTS_DIR = Path.home() / ".canontalk" / "transcripts"


class SessionLog:
    def __init__(self) -> None:
        self._path: Path | None = None
        # 会話記録の保存は、相手の発言も本人の同意なく記録される可能性がある
        # プライバシーに関わる機能のため、設定ダイアログでユーザーがオフに
        # できるようにしている（デフォルトはオン＝これまでの挙動を維持）。
        self._enabled = True

    @property
    def path(self) -> Path | None:
        return self._path

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled

    @staticmethod
    def transcripts_dir() -> Path:
        return _TRANSCRIPTS_DIR

    def ensure_started(self) -> None:
        """会話記録用のファイルパスを（まだなければ）確保する。

        実際のファイル作成はappend時まで遅延させ、何も話されなかった
        セッションで空ファイルが量産されるのを避ける。
        """
        if not self._enabled or self._path is not None:
            return
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._path = _TRANSCRIPTS_DIR / f"{timestamp}.txt"

    def append(self, speaker: str, input_text: str, output_text: str) -> None:
        if not self._enabled or self._path is None:
            return
        _TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%H:%M:%S")
        with self._path.open("a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {speaker}: {input_text}\n")
            f.write(f"           → {output_text}\n\n")

    def reset(self) -> None:
        """新しい会話として、次のensure_started()で新しいファイルを使う。"""
        self._path = None
