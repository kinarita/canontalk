"""CanonTalk（カノントーク）エントリポイント。

実行: source .venv/bin/activate && python main.py
"""
from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from canontalk.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("CanonTalk")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
