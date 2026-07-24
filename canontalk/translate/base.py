"""通訳エンジンの共通インターフェース。

新しい翻訳エンジンを追加する場合は `BaseTranslatorWorker` を継承し、
`_run_session()` に接続〜送受信ループを実装する。エンジン固有の
クラス属性（`ENGINE_ID`, `DISPLAY_NAME`, `INPUT_SAMPLE_RATE`,
`OUTPUT_SAMPLE_RATE`）を宣言すれば、UIとオーディオパイプラインが
自動的にそのエンジンへ対応する。
"""
from __future__ import annotations

import asyncio
import contextlib
import queue
import re
import threading
from collections.abc import Callable

from PySide6.QtCore import QThread, Signal

# 文末の句読点。この文字で終わっていたら、サーバー側の turn_complete を
# 待たずに字幕の吹き出しをその場で確定させる。日本語・中国語・ラテン文字
# （`.!?`等）に加え、対応言語一覧（translate/languages.py）に含まれる
# スクリプトのうち、独自の文末記号を持つものを補っている:
#   ・デーヴァナーガリー（ヒンディー語/マラーティー語/ネパール語）: । ॥
#   ・アラビア語: ؟（疑問符。「.」自体は元から対象）
#   ・アルメニア語: ։
#   ・ミャンマー語（ビルマ語）: ၊ ။
#   ・クメール語: ។
#   ・アムハラ語（エチオピア文字）: ።
# タイ語・ラオ語のように文末記号の慣習を持たない言語では、この判定には
# 一致せず、_MAX_BUBBLE_CHARS による長さの安全弁にフォールバックする
# （区切り精度は落ちるが、動作はする）。
_SENTENCE_END_RE = re.compile(
    "[。．.!?！？"
    "।॥"  # devanagari danda / double danda ।॥
    "؟"  # arabic question mark ؟
    "։"  # armenian full stop ։
    "၊။"  # myanmar sign little/section ၊။
    "។"  # khmer sign khan ។
    "።"  # ethiopic full stop ።
    "]\\s*$"
)

# 句読点が来ないまま伸び続けた場合の安全弁（全角文字は視覚的に幅が広いため、
# 半角換算でおよそ1〜2行に収まる程度の長さで強制的に区切る）。
# 「両方が句読点で終わるまで待つ」方式に伴い、片方が少し長めの文でも
# 待てるよう、単独の句読点判定のときより余裕を持たせている。
_MAX_BUBBLE_CHARS = 90

# status_changedで通知するステータス。UI言語に依存しないコードとして
# emitし、実際の表示文言への変換はUI側（canontalk/ui/strings.py）が担う。
STATUS_CONNECTING = "connecting"
STATUS_TRANSLATING = "translating"
STATUS_STOPPED = "stopped"
STATUS_RECONNECTING = "reconnecting"


class BaseTranslatorWorker(QThread):
    """1方向分の音声翻訳を担当するワーカースレッドの共通基底クラス。"""

    status_changed = Signal(str)
    error_occurred = Signal(str)
    # 認識テキスト（入力）・翻訳テキスト（出力）・このターンが確定したか。
    # UI側はturn_finishedがTrueのタイミングで字幕の「吹き出し」を確定させる。
    transcript_updated = Signal(str, str, bool)

    # --- サブクラスで宣言するエンジン固有の情報 ---
    ENGINE_ID = "base"
    DISPLAY_NAME = "Base Translator"
    INPUT_SAMPLE_RATE = 16000
    OUTPUT_SAMPLE_RATE = 24000

    # 接続が（ユーザーの停止操作ではなく）予期せず切れた場合の再接続バックオフ
    # （秒）。この回数を使い切ってもなお失敗する場合はerror_occurredを出して
    # 諦める。MIN_STABLE_SECONDS以上安定して接続できていた場合は、次に切れた
    # ときのために試行回数をリセットする（不安定な回線で短時間に連続して
    # 切れる場合だけ「本当にダメ」と判断したいため。逆に、数十分安定して
    # 動いていたセッションがたまたま1回切れただけで諦めさせたくない）。
    RECONNECT_DELAYS = (1, 2, 4, 8, 15)
    MIN_STABLE_SECONDS = 20

    def __init__(
        self,
        api_key: str,
        target_language_code: str,
        input_queue: "queue.Queue[bytes]",
        output_callback: Callable[[bytes], None],
        tts_enabled: Callable[[], bool] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._api_key = api_key
        self._target_language_code = target_language_code
        self._input_queue = input_queue
        self._output_callback = output_callback
        self._tts_enabled = tts_enabled or (lambda: True)
        self._stop_event = threading.Event()
        self._input_text = ""
        self._output_text = ""
        self._turn_finished = False
        self._stop_task: asyncio.Task | None = None

    def stop(self) -> None:
        self._stop_event.set()

    def run(self) -> None:
        try:
            asyncio.run(self._run_with_reconnect())
        except Exception as exc:  # noqa: BLE001 - 全例外をUIへ伝える
            self.error_occurred.emit(str(exc))

    async def _run_with_reconnect(self) -> None:
        """`_run_session()`を実行し、ユーザーの停止操作以外の理由で終了した
        場合（WebSocket切断・サーバーエラー等）はバックオフを挟んで再接続する。

        `_run_session()`が例外を出さずに戻った場合は「停止操作による正常終了」
        とみなしてループを抜ける（`_race_send_recv_stop`がその区別を担う）。
        """
        self._stop_task = asyncio.create_task(self._wait_stop())
        loop = asyncio.get_running_loop()
        attempt = 0
        try:
            while not self._stop_event.is_set():
                started_at = loop.time()
                try:
                    await self._run_session()
                except Exception as exc:  # noqa: BLE001 - 再接続の可否を判断する
                    if self._stop_event.is_set():
                        break
                    if loop.time() - started_at >= self.MIN_STABLE_SECONDS:
                        attempt = 0
                    if attempt >= len(self.RECONNECT_DELAYS):
                        self.error_occurred.emit(str(exc))
                        break
                    delay = self.RECONNECT_DELAYS[attempt]
                    attempt += 1
                    self.status_changed.emit(STATUS_RECONNECTING)
                    await self._interruptible_sleep(delay)
                else:
                    break
        finally:
            if self._stop_task is not None and not self._stop_task.done():
                self._stop_task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await self._stop_task
        self.status_changed.emit(STATUS_STOPPED)

    async def _interruptible_sleep(self, seconds: float) -> None:
        remaining = seconds
        while remaining > 0 and not self._stop_event.is_set():
            step = min(0.2, remaining)
            await asyncio.sleep(step)
            remaining -= step

    async def _run_session(self) -> None:
        """エンジンごとの接続〜送受信ループ。サブクラスで実装する。

        接続が確立できた後にユーザーの停止操作以外の理由で終了する場合は
        例外を送出すること（`_race_send_recv_stop`を使えば自動的にそうなる）。
        呼び出し元の`_run_with_reconnect`がそれを検知して再接続を試みる。
        """
        raise NotImplementedError

    async def _race_send_recv_stop(
        self, send_task: "asyncio.Task", recv_task: "asyncio.Task"
    ) -> None:
        """送受信タスクと停止シグナルを競走させる共通ロジック。

        停止シグナル（`self._stop_task`）が先に完了した場合はユーザーによる
        正常な停止操作とみなして何もせず戻る。送受信タスクのどちらかが
        （停止指示なしに）先に終わった場合は、接続が予期せず切れたと判断し、
        その例外を送出する（例外がなければ`ConnectionError`を送出する）。
        """
        assert self._stop_task is not None
        done, pending = await asyncio.wait(
            {send_task, recv_task, self._stop_task}, return_when=asyncio.FIRST_COMPLETED
        )
        # stop_taskは複数回の再接続をまたいで使い回すため、ここでキャンセル
        # してはいけない（次回の`_run_session`呼び出しでも同じタスクを待つ）。
        pending.discard(self._stop_task)
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)

        if self._stop_task in done:
            return
        for task in done:
            exc = task.exception()
            if exc is not None:
                raise exc
        raise ConnectionError("接続が予期せず終了しました")

    # ------------------------------------------------------------ helpers
    def _get_chunk(self) -> bytes | None:
        try:
            return self._input_queue.get(timeout=0.5)
        except queue.Empty:
            return None

    async def _wait_stop(self) -> None:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, self._stop_event.wait)

    def _emit_audio(self, pcm_bytes: bytes) -> None:
        """受信した翻訳音声を再生キューへ渡す。TTSがOFFなら再生しない
        （受信自体は続けるので、字幕の取得には影響しない）。
        """
        if self._tts_enabled():
            self._output_callback(pcm_bytes)

    def _emit_transcript(self, input_delta: str = "", output_delta: str = "") -> None:
        """認識・翻訳テキストの増分（デルタ）を受け取り、字幕として通知する。

        サーバーの「ターン」（発話全体）は複数の文にまたがることがあるため、
        turn_complete をそのまま字幕の区切りに使うと、会話が続く間ずっと
        1つの吹き出しにテキストが積み上がって読みづらくなる。そこで、
        文末の句読点（または一定の長さ）を検知した時点で、turn_complete を
        待たずにその場で吹き出しを確定させ、続きは新しい吹き出しとして扱う。
        """
        if self._turn_finished:
            self._input_text = ""
            self._output_text = ""
            self._turn_finished = False
        changed = False
        if input_delta:
            self._input_text += input_delta
            changed = True
        if output_delta:
            self._output_text += output_delta
            changed = True
        if not changed:
            return

        if self._should_commit_sentence():
            self._commit_caption(is_final=True)
            self._input_text = ""
            self._output_text = ""
        else:
            self.transcript_updated.emit(self._input_text, self._output_text, False)

    def _should_commit_sentence(self) -> bool:
        """認識（入力）・翻訳（出力）の両方が文末の句読点まで届いていれば
        確定してよいと判断する。

        認識と翻訳は別々のタイミングで届く独立したストリームなので、
        翻訳だけが先に1文分完成することがある。片方だけを見て確定させると、
        まだ文の途中（単語の途中）の認識テキストがそこで千切れてしまうため、
        両方が揃うまで待つ。どちらかが極端に長くなった場合のみ、長さの
        安全弁で強制的に区切る。
        """
        if self._input_text and self._output_text:
            input_ready = bool(_SENTENCE_END_RE.search(self._input_text))
            output_ready = bool(_SENTENCE_END_RE.search(self._output_text))
            if input_ready and output_ready:
                return True
        return (
            len(self._output_text) >= _MAX_BUBBLE_CHARS
            or len(self._input_text) >= _MAX_BUBBLE_CHARS
        )

    def _commit_caption(self, is_final: bool) -> None:
        if self._input_text or self._output_text:
            self.transcript_updated.emit(self._input_text, self._output_text, is_final)

    def _mark_turn_complete(self) -> None:
        """1ターン（発話全体）分の音声・字幕が出そろったことを通知する。

        直前に文末の区切りで既に吹き出しが確定済みの場合、ここでは
        残っている未確定分（句読点がなかった末尾など）だけを確定させる。
        """
        self._commit_caption(is_final=True)
        self._turn_finished = True
