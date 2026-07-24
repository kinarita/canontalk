"""OpenAI Realtime Translation（gpt-realtime-translate）エンジン。

公式ドキュメント（https://developers.openai.com/api/docs/guides/realtime-translation、
https://developers.openai.com/api/reference/resources/realtime/translation-*-events）
に基づく実装。有効なAPIキーでの実接続確認済み（2026-07-24）。

ドキュメント + 実接続で確認できた仕様:
- モデル名: gpt-realtime-translate
- 接続先: wss://api.openai.com/v1/realtime/translations?model=gpt-realtime-translate
- 認証ヘッダー: Authorization: Bearer <key> / OpenAI-Safety-Identifier: <hashed-user-id>
- セッション設定: {"type": "session.update", "session": {"audio": {
    "input": {"transcription": {"model": "gpt-realtime-whisper"}},
    "output": {"language": "en"}}}}
  → input.transcriptionを指定しないとsession.input_transcript.deltaが
    一切送られてこない（output側の文字起こしは設定不要で常に届く）
- 音声送信: {"type": "session.input_audio_buffer.append", "audio": "<base64 PCM16>"}（24kHz固定）
- 受信イベント: session.output_audio.delta / session.output_transcript.delta /
  session.input_transcript.delta / session.closed
- ターン（発話単位）の完了を示す明示的なイベントはドキュメント上存在しない。
  区切りは`translate/base.py`の句読点ベースの確定判定
  （`_should_commit_sentence`）に委ねる設計で問題ない
- session.closedは、クライアントが明示的に{"type": "session.close"}を
  送って初めて返ってくるセッション終了の確認イベント（ドキュメント記載）。
  停止操作時（_graceful_close）にsession.closeを送り、サーバーが
  最後まで出す翻訳出力を最大3秒だけ待ってから接続を閉じる
"""
from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import uuid

import websockets

from .base import STATUS_CONNECTING, STATUS_TRANSLATING, BaseTranslatorWorker

MODEL_NAME = "gpt-realtime-translate"
WS_URL = f"wss://api.openai.com/v1/realtime/translations?model={MODEL_NAME}"

# OpenAI-Safety-Identifierはユーザーを一意に識別するハッシュ値を送る想定の
# ヘッダー（公式ドキュメント記載）。個人情報を含まない、このアプリ固有の
# 固定値をローカルで生成して使う。
_SAFETY_IDENTIFIER = uuid.uuid5(uuid.NAMESPACE_DNS, "canontalk.local").hex


class OpenAIRealtimeTranslator(BaseTranslatorWorker):
    """OpenAI gpt-realtime-translateによる1方向分の音声翻訳（骨組み実装）。"""

    ENGINE_ID = "openai_realtime"
    DISPLAY_NAME = "OpenAI Realtime (GPT-Realtime-Translate)"
    INPUT_SAMPLE_RATE = 24000
    OUTPUT_SAMPLE_RATE = 24000

    async def _run_session(self) -> None:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "OpenAI-Safety-Identifier": _SAFETY_IDENTIFIER,
        }

        self.status_changed.emit(STATUS_CONNECTING)
        async with websockets.connect(WS_URL, additional_headers=headers) as ws:
            await ws.send(
                json.dumps(
                    {
                        "type": "session.update",
                        "session": {
                            "audio": {
                                # input.transcriptionを明示的に指定しないと
                                # session.input_transcript.deltaが一切送られて
                                # こない（実接続で確認済み）。これがないと
                                # 「自分の発言（原文）」側の字幕が常に空になり、
                                # 句読点ベースの確定判定（両方が文末に届くまで
                                # 待つ仕組み）が機能しなくなる。
                                "input": {
                                    "transcription": {"model": "gpt-realtime-whisper"}
                                },
                                "output": {"language": self._target_language_code},
                            }
                        },
                    }
                )
            )
            self.status_changed.emit(STATUS_TRANSLATING)
            send_task = asyncio.create_task(self._sender(ws))
            recv_task = asyncio.create_task(self._receiver(ws))
            await self._race_send_recv_stop(send_task, recv_task)
            # ここに到達するのはユーザーの停止操作による正常終了のときだけ
            # （予期せぬ切断のときは上の行が例外を送出し、この行には来ない）。
            # session.closeを送って、送信途中だった最後の訳をサーバーに
            # 最後まで出させてから切断する。
            await self._graceful_close(ws)

    async def _sender(self, ws) -> None:
        loop = asyncio.get_running_loop()
        while not self._stop_event.is_set():
            chunk = await loop.run_in_executor(None, self._get_chunk)
            if chunk is None:
                continue
            await ws.send(
                json.dumps(
                    {
                        "type": "session.input_audio_buffer.append",
                        "audio": base64.b64encode(chunk).decode("ascii"),
                    }
                )
            )

    async def _receiver(self, ws) -> None:
        async for raw in ws:
            if self._stop_event.is_set():
                break
            event = self._parse_event(raw)
            if event is None:
                continue
            if self._handle_event(event):
                break

    async def _graceful_close(self, ws) -> None:
        """停止操作時、サーバー側でまだ送信中だった翻訳出力を短時間だけ
        待ってから切断する（実接続確認により、session.closeを送ると
        サーバーが残りの出力をフラッシュしてsession.closedを返してくれる
        ことが分かっている）。何が起きてもこの処理自体で失敗して停止操作
        全体をブロックしないよう、例外・タイムアウトはすべて握りつぶす。
        """
        with contextlib.suppress(Exception):
            await ws.send(json.dumps({"type": "session.close"}))
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(self._drain_until_closed(ws), timeout=3.0)

    async def _drain_until_closed(self, ws) -> None:
        async for raw in ws:
            event = self._parse_event(raw)
            if event is None:
                continue
            if self._handle_event(event):
                break

    @staticmethod
    def _parse_event(raw) -> dict | None:
        try:
            return json.loads(raw)
        except (TypeError, ValueError):
            return None

    def _handle_event(self, event: dict) -> bool:
        """受信イベントを処理する。セッションが終了したときはTrueを返す。"""
        event_type = event.get("type")

        if event_type == "session.output_audio.delta":
            delta = event.get("delta")
            if delta:
                self._emit_audio(base64.b64decode(delta))
        elif event_type == "session.output_transcript.delta":
            self._emit_transcript(output_delta=event.get("delta", ""))
        elif event_type == "session.input_transcript.delta":
            self._emit_transcript(input_delta=event.get("delta", ""))
        elif event_type == "session.closed":
            # ドキュメント確認済み: これはクライアントが明示的に
            # session.closeを送って初めて返ってくる、セッション終了の
            # 確認イベント（ターンごとに送られてくるものではない）。
            self._mark_turn_complete()
            return True
        elif event_type == "error":
            self.error_occurred.emit(str(event.get("error", event)))
        return False
