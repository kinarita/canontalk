from __future__ import annotations

from canontalk.ui.strings import UI_LANGUAGE_EN, UI_LANGUAGE_JA, tr


def test_tr_returns_requested_language():
    assert tr("settings_button", UI_LANGUAGE_JA) == "設定"
    assert tr("settings_button", UI_LANGUAGE_EN) == "Settings"


def test_tr_falls_back_to_japanese_for_unknown_language():
    assert tr("settings_button", "fr") == "設定"


def test_tr_falls_back_to_key_for_unknown_key():
    assert tr("this_key_does_not_exist", UI_LANGUAGE_EN) == "this_key_does_not_exist"


def test_tr_formats_kwargs():
    text = tr("status_error", UI_LANGUAGE_EN, message="boom")
    assert "boom" in text
    text_ja = tr("status_error", UI_LANGUAGE_JA, message="boom")
    assert "boom" in text_ja
