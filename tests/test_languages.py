from __future__ import annotations

from canontalk.translate.languages import (
    GEMINI_LANGUAGES,
    OPENAI_LANGUAGES,
    language_name,
    language_options,
)


def test_language_name_switches_with_ui_language():
    assert language_name("ja", "ja") == "日本語"
    assert language_name("ja", "en") == "Japanese"


def test_language_name_falls_back_to_code_for_unknown():
    assert language_name("xx-unknown", "ja") == "xx-unknown"
    assert language_name("xx-unknown", "en") == "xx-unknown"


def test_language_options_shapes_match_input_length():
    ja_options = language_options(GEMINI_LANGUAGES, "ja")
    en_options = language_options(GEMINI_LANGUAGES, "en")
    assert len(ja_options) == len(GEMINI_LANGUAGES)
    assert len(en_options) == len(GEMINI_LANGUAGES)
    # コードは言語に依存せず同じ並び順で対応しているはず
    assert [c for c, _ in ja_options] == [c for c, _ in en_options]


def test_all_language_codes_are_unique_within_each_engine():
    assert len({code for code, _, _ in GEMINI_LANGUAGES}) == len(GEMINI_LANGUAGES)
    assert len({code for code, _, _ in OPENAI_LANGUAGES}) == len(OPENAI_LANGUAGES)
