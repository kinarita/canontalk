"""各翻訳エンジンが対応する言語の一覧。

- Google Gemini 3.5 Live Translate: 70以上の言語（BCP-47コード）に対応。
  出典: https://ai.google.dev/gemini-api/docs/live-api/live-translate
- OpenAI gpt-realtime-translate: 出力言語が13言語に限定される。
  出典: https://developers.openai.com/cookbook/examples/voice_solutions/realtime_translation_guide

どちらのエンジンも「話された言語（入力）」は自動検出するため、
ユーザーが指定する必要があるのは翻訳先言語（target_language_code）のみ。

表示名は日本語・英語の両方を保持している。これはUIの表示言語
（`canontalk/ui/strings.py`）に合わせて、この言語ピッカー自体の表記も
切り替えるため（翻訳先言語の選択とUI表示言語は別の概念）。
"""
from __future__ import annotations

# (BCP-47コード, 日本語表示名, 英語表示名)
GEMINI_LANGUAGES: list[tuple[str, str, str]] = [
    ("af", "アフリカーンス語", "Afrikaans"),
    ("ak", "アカン語", "Akan"),
    ("sq", "アルバニア語", "Albanian"),
    ("am", "アムハラ語", "Amharic"),
    ("ar", "アラビア語", "Arabic"),
    ("hy", "アルメニア語", "Armenian"),
    ("az", "アゼルバイジャン語", "Azerbaijani"),
    ("eu", "バスク語", "Basque"),
    ("be", "ベラルーシ語", "Belarusian"),
    ("bn", "ベンガル語", "Bengali"),
    ("bg", "ブルガリア語", "Bulgarian"),
    ("my", "ビルマ語（ミャンマー語）", "Burmese"),
    ("ca", "カタルーニャ語", "Catalan"),
    ("zh-Hans", "中国語（簡体字）", "Chinese (Simplified)"),
    ("zh-Hant", "中国語（繁体字）", "Chinese (Traditional)"),
    ("hr", "クロアチア語", "Croatian"),
    ("cs", "チェコ語", "Czech"),
    ("da", "デンマーク語", "Danish"),
    ("nl", "オランダ語", "Dutch"),
    ("en", "英語", "English"),
    ("et", "エストニア語", "Estonian"),
    ("fil", "フィリピノ語", "Filipino"),
    ("fi", "フィンランド語", "Finnish"),
    ("fr", "フランス語", "French"),
    ("gl", "ガリシア語", "Galician"),
    ("ka", "ジョージア語", "Georgian"),
    ("de", "ドイツ語", "German"),
    ("el", "ギリシャ語", "Greek"),
    ("gu", "グジャラート語", "Gujarati"),
    ("ha", "ハウサ語", "Hausa"),
    ("he", "ヘブライ語", "Hebrew"),
    ("hi", "ヒンディー語", "Hindi"),
    ("hu", "ハンガリー語", "Hungarian"),
    ("is", "アイスランド語", "Icelandic"),
    ("id", "インドネシア語", "Indonesian"),
    ("it", "イタリア語", "Italian"),
    ("ja", "日本語", "Japanese"),
    ("jv", "ジャワ語", "Javanese"),
    ("kn", "カンナダ語", "Kannada"),
    ("kk", "カザフ語", "Kazakh"),
    ("km", "クメール語", "Khmer"),
    ("rw", "キニヤルワンダ語", "Kinyarwanda"),
    ("ko", "韓国語", "Korean"),
    ("lo", "ラオ語", "Lao"),
    ("lv", "ラトビア語", "Latvian"),
    ("lt", "リトアニア語", "Lithuanian"),
    ("mk", "マケドニア語", "Macedonian"),
    ("ms", "マレー語", "Malay"),
    ("ml", "マラヤーラム語", "Malayalam"),
    ("mr", "マラーティー語", "Marathi"),
    ("mn", "モンゴル語", "Mongolian"),
    ("ne", "ネパール語", "Nepali"),
    ("no", "ノルウェー語", "Norwegian"),
    ("fa", "ペルシャ語", "Persian"),
    ("pl", "ポーランド語", "Polish"),
    ("pt-BR", "ポルトガル語（ブラジル）", "Portuguese (Brazil)"),
    ("pt-PT", "ポルトガル語（ポルトガル）", "Portuguese (Portugal)"),
    ("pa", "パンジャブ語", "Punjabi"),
    ("ro", "ルーマニア語", "Romanian"),
    ("ru", "ロシア語", "Russian"),
    ("sr", "セルビア語", "Serbian"),
    ("sd", "シンド語", "Sindhi"),
    ("si", "シンハラ語", "Sinhala"),
    ("sk", "スロバキア語", "Slovak"),
    ("sl", "スロベニア語", "Slovenian"),
    ("es", "スペイン語", "Spanish"),
    ("su", "スンダ語", "Sundanese"),
    ("sw", "スワヒリ語", "Swahili"),
    ("sv", "スウェーデン語", "Swedish"),
    ("ta", "タミル語", "Tamil"),
    ("te", "テルグ語", "Telugu"),
    ("th", "タイ語", "Thai"),
    ("tr", "トルコ語", "Turkish"),
    ("uk", "ウクライナ語", "Ukrainian"),
    ("ur", "ウルドゥー語", "Urdu"),
    ("uz", "ウズベク語", "Uzbek"),
    ("vi", "ベトナム語", "Vietnamese"),
    ("zu", "ズールー語", "Zulu"),
]

OPENAI_LANGUAGES: list[tuple[str, str, str]] = [
    ("en", "英語", "English"),
    ("es", "スペイン語", "Spanish"),
    ("pt", "ポルトガル語", "Portuguese"),
    ("fr", "フランス語", "French"),
    ("ja", "日本語", "Japanese"),
    ("ru", "ロシア語", "Russian"),
    ("zh", "中国語", "Chinese"),
    ("de", "ドイツ語", "German"),
    ("ko", "韓国語", "Korean"),
    ("hi", "ヒンディー語", "Hindi"),
    ("id", "インドネシア語", "Indonesian"),
    ("vi", "ベトナム語", "Vietnamese"),
    ("it", "イタリア語", "Italian"),
]

# コード→(日本語名, 英語名)の逆引き（両エンジンの一覧を合わせたもの）
_LANGUAGE_NAMES: dict[str, tuple[str, str]] = {
    code: (ja_name, en_name) for code, ja_name, en_name in GEMINI_LANGUAGES
}
for _code, _ja_name, _en_name in OPENAI_LANGUAGES:
    _LANGUAGE_NAMES.setdefault(_code, (_ja_name, _en_name))


def language_name(code: str, ui_language: str = "ja") -> str:
    """`code`（BCP-47）に対応する言語名を、UI表示言語（"ja"/"en"）に
    合わせて返す。未知のコードの場合はコードをそのまま返す。
    """
    names = _LANGUAGE_NAMES.get(code)
    if names is None:
        return code
    ja_name, en_name = names
    return en_name if ui_language == "en" else ja_name


def language_options(
    languages: list[tuple[str, str, str]], ui_language: str = "ja"
) -> list[tuple[str, str]]:
    """`GEMINI_LANGUAGES`/`OPENAI_LANGUAGES`を、コンボボックスに渡しやすい
    (コード, 表示名) のペアの並びに変換する（表示名はUI表示言語に合わせる）。
    """
    return [
        (code, en_name if ui_language == "en" else ja_name)
        for code, ja_name, en_name in languages
    ]
