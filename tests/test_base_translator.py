"""BaseTranslatorWorkerの共通ロジックのテスト。

字幕の確定タイミング（文区切り）と、接続断からの自動再接続まわりは、
過去に何度か手動デバッグで見つかった/直したロジックであり回帰しやすいため、
実際の通信を伴わない単体テストで押さえておく。
"""
from __future__ import annotations

import asyncio
import queue

import pytest

from canontalk.translate.base import (
    STATUS_RECONNECTING,
    STATUS_STOPPED,
    BaseTranslatorWorker,
)


def make_worker(cls=BaseTranslatorWorker, **overrides):
    kwargs = dict(
        api_key="x",
        target_language_code="en",
        input_queue=queue.Queue(),
        output_callback=lambda b: None,
    )
    kwargs.update(overrides)
    return cls(**kwargs)


# ------------------------------------------------------------ 文区切り判定


def test_commits_only_when_both_sides_reach_sentence_end(qt_app):
    w = make_worker()
    events = []
    w.transcript_updated.connect(lambda i, o, final: events.append((i, o, final)))

    # 出力側だけ先に文が完成しても、入力側が途中なら確定しない
    w._emit_transcript(output_delta="Hello.")
    assert events[-1] == ("", "Hello.", False)

    w._emit_transcript(input_delta="こんにちは。")
    # 両方が文末に届いた時点で確定（is_final=True）し、バッファはクリアされる
    assert events[-1] == ("こんにちは。", "Hello.", True)
    assert w._input_text == ""
    assert w._output_text == ""


def test_length_safety_valve_commits_without_punctuation(qt_app):
    w = make_worker()
    events = []
    w.transcript_updated.connect(lambda i, o, final: events.append((i, o, final)))

    w._emit_transcript(input_delta="a" * 90, output_delta="short")
    assert events[-1][2] is True  # 句読点がなくても長さで強制確定


def test_turn_finished_resets_buffer_on_next_delta(qt_app):
    w = make_worker()
    w._emit_transcript(input_delta="残り", output_delta="leftover")
    w._mark_turn_complete()
    assert w._turn_finished is True

    events = []
    w.transcript_updated.connect(lambda i, o, final: events.append((i, o, final)))
    w._emit_transcript(input_delta="次の発話")
    # 前のターンの残骸を引きずらず、新しいテキストだけが積まれる
    assert events[-1][0] == "次の発話"


# ------------------------------------------------------------ 再接続ロジック


class _FlakyWorker(BaseTranslatorWorker):
    RECONNECT_DELAYS = (0.02, 0.02, 0.02)
    MIN_STABLE_SECONDS = 999  # このテストでは試行回数のリセットを起こさせない

    def __init__(self, fail_times: int, **kwargs):
        super().__init__(**kwargs)
        self._fail_times = fail_times
        self.calls = 0

    async def _run_session(self) -> None:
        self.calls += 1
        if self.calls <= self._fail_times:
            raise ConnectionError(f"simulated drop #{self.calls}")
        send_task = asyncio.create_task(asyncio.sleep(10))
        recv_task = asyncio.create_task(asyncio.sleep(10))
        await self._race_send_recv_stop(send_task, recv_task)


async def _run_and_stop(worker: BaseTranslatorWorker, stop_after: float = 0.5):
    task = asyncio.create_task(worker._run_with_reconnect())
    await asyncio.sleep(stop_after)
    worker.stop()
    await task


def test_reconnects_after_transient_failures_without_error(qt_app):
    statuses, errors = [], []
    w = make_worker(cls=_FlakyWorker, fail_times=2)
    w.status_changed.connect(lambda c: statuses.append(c))
    w.error_occurred.connect(lambda m: errors.append(m))

    asyncio.run(_run_and_stop(w))

    assert w.calls == 3  # 2回失敗 + 3回目で成功
    assert statuses.count(STATUS_RECONNECTING) == 2
    assert statuses[-1] == STATUS_STOPPED
    assert errors == []


def test_gives_up_after_exhausting_backoff(qt_app):
    statuses, errors = [], []
    w = make_worker(cls=_FlakyWorker, fail_times=999)
    w.status_changed.connect(lambda c: statuses.append(c))
    w.error_occurred.connect(lambda m: errors.append(m))

    asyncio.run(_run_and_stop(w, stop_after=0.5))

    assert len(errors) == 1  # バックオフを使い切ったら1回だけerror_occurred
    assert statuses[-1] == STATUS_STOPPED


def test_clean_stop_with_no_failures_emits_no_error(qt_app):
    statuses, errors = [], []
    w = make_worker(cls=_FlakyWorker, fail_times=0)
    w.status_changed.connect(lambda c: statuses.append(c))
    w.error_occurred.connect(lambda m: errors.append(m))

    asyncio.run(_run_and_stop(w, stop_after=0.2))

    assert statuses == [STATUS_STOPPED]
    assert errors == []
