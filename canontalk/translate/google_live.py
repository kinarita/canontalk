"""Google Gemini 3.5 Live Translate（gemini-3.5-live-translate-preview）エンジン。

公式SDK（google-genai）の `client.aio.live.connect` はWebSocket
(wss://generativelanguage.googleapis.com/.../BidiGenerateContent) を
内部で使用しており、ミリ秒単位の双方向ストリーミングを提供する。
"""
from __future__ import annotations

import asyncio

from .base import STATUS_CONNECTING, STATUS_TRANSLATING, BaseTranslatorWorker

MODEL_NAME = "gemini-3.5-live-translate-preview"


class GoogleLiveTranslator(BaseTranslatorWorker):
    """Gemini 3.5 Live Translateによる1方向分の音声翻訳。"""

    ENGINE_ID = "google_live"
    DISPLAY_NAME = "Google Gemini 3.5 Live"
    INPUT_SAMPLE_RATE = 16000
    OUTPUT_SAMPLE_RATE = 24000

    async def _run_session(self) -> None:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self._api_key)
        config = types.LiveConnectConfig(
            response_modalities=["AUDIO"],
            translation_config=types.TranslationConfig(
                target_language_code=self._target_language_code,
                echo_target_language=True,
            ),
            # サーバー側VAD（発話区間検出）の感度を上げ、無音判定に必要な時間を
            # 短くすることで、発話が終わってから翻訳が返ってくるまでの遅延を縮める。
            # 短くしすぎると発話の途中の間（ま）で誤って区切られる可能性があるため、
            # 極端な値にはしていない。
            realtime_input_config=types.RealtimeInputConfig(
                automatic_activity_detection=types.AutomaticActivityDetection(
                    start_of_speech_sensitivity=types.StartSensitivity.START_SENSITIVITY_HIGH,
                    end_of_speech_sensitivity=types.EndSensitivity.END_SENSITIVITY_HIGH,
                    prefix_padding_ms=100,
                    silence_duration_ms=300,
                ),
            ),
            # 認識結果・翻訳結果のテキストを受け取り、実際に何が翻訳されているか
            # を字幕としてUI上で確認できるようにする。
            input_audio_transcription=types.AudioTranscriptionConfig(),
            output_audio_transcription=types.AudioTranscriptionConfig(),
        )

        self.status_changed.emit(STATUS_CONNECTING)
        async with client.aio.live.connect(model=MODEL_NAME, config=config) as session:
            self.status_changed.emit(STATUS_TRANSLATING)
            send_task = asyncio.create_task(self._sender(session))
            recv_task = asyncio.create_task(self._receiver(session))
            await self._race_send_recv_stop(send_task, recv_task)

    async def _sender(self, session) -> None:
        from google.genai import types

        loop = asyncio.get_running_loop()
        mime_type = f"audio/pcm;rate={self.INPUT_SAMPLE_RATE}"
        while not self._stop_event.is_set():
            chunk = await loop.run_in_executor(None, self._get_chunk)
            if chunk is None:
                continue
            await session.send_realtime_input(
                audio=types.Blob(data=chunk, mime_type=mime_type)
            )

    async def _receiver(self, session) -> None:
        async for response in session.receive():
            if self._stop_event.is_set():
                break
            server_content = getattr(response, "server_content", None)
            if not server_content:
                continue

            input_transcription = server_content.input_transcription
            output_transcription = server_content.output_transcription
            self._emit_transcript(
                input_delta=input_transcription.text
                if input_transcription and input_transcription.text
                else "",
                output_delta=output_transcription.text
                if output_transcription and output_transcription.text
                else "",
            )

            if server_content.model_turn:
                for part in server_content.model_turn.parts:
                    if part.inline_data and part.inline_data.data:
                        self._emit_audio(part.inline_data.data)

            if server_content.turn_complete:
                self._mark_turn_complete()
