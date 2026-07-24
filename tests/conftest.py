"""pytest共通フィクスチャ。

BaseTranslatorWorker(QThread)がQObjectのシグナルを使うため、テスト実行時にも
QCoreApplicationのインスタンスが1つ必要（GUIは不要なのでQApplicationではなく
QCoreApplicationで十分）。プロセス内で複数生成できないため、セッション全体で
1つだけ作ってテスト間で使い回す。
"""
from __future__ import annotations

import sys

import pytest
from PySide6.QtCore import QCoreApplication


@pytest.fixture(scope="session")
def qt_app():
    app = QCoreApplication.instance() or QCoreApplication(sys.argv)
    return app
