"""UI（アプリの画面そのもの）の表示言語テーブル。

`canontalk/translate/languages.py` が扱う「翻訳先言語（自分の言語・
相手の言語）」とは完全に別の概念。こちらはボタンやラベルなど、
アプリのクローム部分の表示言語（日本語/英語）を切り替えるためのもの。
"""
from __future__ import annotations

UI_LANGUAGE_JA = "ja"
UI_LANGUAGE_EN = "en"

# 選択肢自体は常にその言語自身の表記で見せる（一般的な言語ピッカーの慣習）。
UI_LANGUAGES: list[tuple[str, str]] = [
    (UI_LANGUAGE_JA, "日本語"),
    (UI_LANGUAGE_EN, "English"),
]

_STRINGS: dict[str, dict[str, str]] = {
    "window_title": {"ja": "CanonTalk（カノントーク）", "en": "CanonTalk"},
    "subtitle": {
        "ja": "超高速・高精度 リアルタイム字幕 - マルチエンジン音声同時通訳 -",
        "en": "Ultra-fast, high-accuracy real-time captions — multi-engine simultaneous interpretation —",
    },
    "settings_button": {"ja": "設定", "en": "Settings"},
    "tts_checkbox": {"ja": "音声読み上げ（TTS）", "en": "Text-to-Speech (TTS)"},
    "monitor_checkbox": {
        "ja": "自分の翻訳もイヤホンで確認する",
        "en": "Also hear my translation in earphone",
    },
    "clear_captions_button": {"ja": "字幕をクリア", "en": "Clear Captions"},
    "meter_voice": {"ja": "声", "en": "Voice"},
    "meter_translation": {"ja": "翻訳", "en": "Translation"},
    "meter_group_partner": {"ja": "相手", "en": "Partner"},
    "meter_group_self": {"ja": "自分", "en": "Me"},
    "display_mode_bubble": {"ja": "バブル表示", "en": "Bubble View"},
    "display_mode_ticker": {"ja": "ティッカー表示", "en": "Ticker View"},
    "lang_filter_both": {"ja": "{my}+{their}", "en": "{my} + {their}"},
    "lang_filter_mine_only": {"ja": "{my}のみ", "en": "{my} only"},
    "lang_filter_theirs_only": {"ja": "{their}のみ", "en": "{their} only"},
    "start_button_start": {"ja": "通訳スタート", "en": "Start Interpreting"},
    "start_button_stop": {"ja": "通訳を停止", "en": "Stop Interpreting"},
    "status_initial": {"ja": "準備完了", "en": "Ready"},
    "status_connecting": {"ja": "接続中...", "en": "Connecting..."},
    "status_translating": {"ja": "通訳中", "en": "Translating"},
    "status_reconnecting": {"ja": "接続が切れました。再接続中...", "en": "Connection lost. Reconnecting..."},
    "status_stopped": {"ja": "停止", "en": "Stopped"},
    "status_stopped_full": {"ja": "停止しました", "en": "Stopped"},
    "status_error": {"ja": "エラー: {message}", "en": "Error: {message}"},
    "status_google_key_saved": {
        "ja": "Google APIキーを保存しました",
        "en": "Google API key saved",
    },
    "status_openai_key_saved": {
        "ja": "OpenAI APIキーを保存しました",
        "en": "OpenAI API key saved",
    },
    "settings_summary": {
        "ja": "{engine} ・ {my}→{their} ・ マイク: {mic}",
        "en": "{engine} · {my}→{their} · Mic: {mic}",
    },
    "settings_dialog_title": {"ja": "設定", "en": "Settings"},
    "ui_language_label": {"ja": "表示言語", "en": "Display Language"},
    "engine_selection_label": {"ja": "エンジン選択", "en": "Engine Selection"},
    "language_settings_title": {"ja": "言語設定", "en": "Language Settings"},
    "my_language_label": {"ja": "自分の言語", "en": "My Language"},
    "their_language_label": {"ja": "相手の言語", "en": "Partner's Language"},
    "google_api_key_label": {"ja": "Google APIキー（Gemini）", "en": "Google API Key (Gemini)"},
    "google_api_key_placeholder": {
        "ja": "AI Studioで発行したAPIキーを入力",
        "en": "Enter the API key issued by AI Studio",
    },
    "openai_api_key_label": {
        "ja": "OpenAI APIキー（gpt-realtime-translate）",
        "en": "OpenAI API Key (gpt-realtime-translate)",
    },
    "openai_api_key_placeholder": {
        "ja": "platform.openai.comで発行したAPIキーを入力",
        "en": "Enter the API key issued by platform.openai.com",
    },
    "show_key_button_show": {"ja": "表示", "en": "Show"},
    "show_key_button_hide": {"ja": "隠す", "en": "Hide"},
    "save_button": {"ja": "保存", "en": "Save"},
    "audio_device_label": {"ja": "オーディオデバイス", "en": "Audio Devices"},
    "refresh_button": {"ja": "再検出", "en": "Refresh"},
    "mic_label": {"ja": "自分のマイク", "en": "My Microphone"},
    "blackhole_label": {"ja": "相手の音声（BlackHole）", "en": "Partner's Audio (BlackHole)"},
    "earphone_label": {"ja": "自分のイヤホン", "en": "My Earphone"},
    "close_button": {"ja": "閉じる", "en": "Close"},
    "api_key_missing_title": {"ja": "APIキー未設定", "en": "API Key Not Set"},
    "api_key_missing_body": {
        "ja": "{engine}のAPIキーを入力・保存してください。",
        "en": "Please enter and save the API key for {engine}.",
    },
    "device_missing_title": {"ja": "デバイス未選択", "en": "Device Not Selected"},
    "device_missing_body": {
        "ja": "すべてのオーディオデバイスを選択してください。",
        "en": "Please select all audio devices.",
    },
    "audio_device_error_title": {"ja": "オーディオデバイスエラー", "en": "Audio Device Error"},
    "translation_error_title": {"ja": "通訳エラー", "en": "Interpretation Error"},
    "caption_placeholder": {
        "ja": "通訳を開始すると、ここに字幕がリアルタイムで表示されます。",
        "en": "Once you start interpreting, captions will appear here in real time.",
    },
    "speaker_self": {"ja": "自分", "en": "Me"},
    "speaker_partner": {"ja": "相手", "en": "Partner"},
    # --- 初回起動ウェルカムダイアログ ---
    "welcome_title": {"ja": "CanonTalkへようこそ", "en": "Welcome to CanonTalk"},
    "welcome_body": {
        "ja": (
            "はじめに、次の3つを準備してください。\n\n"
            "1. 翻訳エンジン（Google Gemini または OpenAI）のAPIキーを取得する\n"
            "2. 設定画面でそのAPIキーを貼り付けて保存する\n"
            "3. マイク・BlackHole・イヤホンのデバイスを選ぶ\n\n"
            "「設定を開く」から、この3つをまとめて行えます。"
        ),
        "en": (
            "Before you start, please prepare the following:\n\n"
            "1. Get an API key for a translation engine (Google Gemini or OpenAI)\n"
            "2. Paste and save that key in Settings\n"
            "3. Choose your microphone, BlackHole, and earphone devices\n\n"
            "You can do all three from “Open Settings” below."
        ),
    },
    "welcome_open_settings_button": {"ja": "設定を開く", "en": "Open Settings"},
    "welcome_later_button": {"ja": "後で", "en": "Later"},
    "google_api_key_help_link": {
        "ja": "APIキーの取得方法 ↗",
        "en": "How to get an API key ↗",
    },
    "openai_api_key_help_link": {
        "ja": "APIキーの取得方法 ↗",
        "en": "How to get an API key ↗",
    },
    "blackhole_missing_warning": {
        "ja": "BlackHoleが見つかりません。相手に自分の声を届けるには"
        "インストールが必要です（クリックで案内ページを開きます）↗",
        "en": "BlackHole not found. It's required to route your voice to the "
        "other party (click to open the install page) ↗",
    },
    # --- プライバシー（会話ログ） ---
    "privacy_settings_title": {"ja": "会話ログ", "en": "Conversation Log"},
    "logging_checkbox": {
        "ja": "会話ログをこのMacに保存する",
        "en": "Save conversation log on this Mac",
    },
    "logging_description": {
        "ja": "オンにすると、認識・翻訳したテキスト（相手の発言も含む）を"
        "このMac内にのみ平文で保存します。外部には送信されません。",
        "en": "When on, recognized and translated text (including the other "
        "party's speech) is saved as plain text on this Mac only. "
        "Nothing is sent externally.",
    },
    "open_transcripts_folder_button": {
        "ja": "保存フォルダを開く",
        "en": "Open Log Folder",
    },
    # --- 字幕の文字サイズ ---
    "caption_font_size_label": {"ja": "字幕の文字サイズ", "en": "Caption Text Size"},
    "caption_font_standard": {"ja": "標準", "en": "Standard"},
    "caption_font_large": {"ja": "大きめ", "en": "Large"},
    "caption_font_xlarge": {"ja": "最大", "en": "Extra Large"},
}


def tr(key: str, language: str, **kwargs) -> str:
    """`key`に対応する文言を`language`（"ja"/"en"）で返す。

    未知のキー・言語の場合は日本語にフォールバックし、それも無ければ
    キー名をそのまま返す（クラッシュさせるよりは目立つ形で気づけるように）。
    """
    entry = _STRINGS.get(key, {})
    text = entry.get(language) or entry.get(UI_LANGUAGE_JA) or key
    return text.format(**kwargs) if kwargs else text
