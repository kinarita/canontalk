"""利用可能な翻訳エンジンの一覧。

新しいエンジン（例: 将来のGPT-5.5など）を追加する場合は、
`BaseTranslatorWorker` のサブクラスを実装し、`ENGINES` に1行足すだけでよい。
UIのエンジン選択プルダウンとワーカー生成の両方がここを参照する。
"""
from __future__ import annotations

from .base import BaseTranslatorWorker
from .google_live import GoogleLiveTranslator
from .openai_realtime import OpenAIRealtimeTranslator

ENGINES: list[type[BaseTranslatorWorker]] = [
    GoogleLiveTranslator,
    OpenAIRealtimeTranslator,
]

ENGINES_BY_ID: dict[str, type[BaseTranslatorWorker]] = {
    engine.ENGINE_ID: engine for engine in ENGINES
}

DEFAULT_ENGINE_ID = GoogleLiveTranslator.ENGINE_ID
