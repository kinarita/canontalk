"""CanonTalk メインウィンドウ。

白基調・フラットデザインの、誰でも迷わず使えるシンプルなUI。
「超高速・高精度リアルタイム字幕」を主軸としたマルチエンジン構成。
自分の言語・相手の言語は設定ダイアログで任意に選べる（日本語⇄英語固定ではない）。
4本の小型レベルメーター（相手の声・相手翻訳・自分の声・自分翻訳）を
残しつつ、画面の主役はチャット形式のリアルタイム字幕エリアに置く。
"""
from __future__ import annotations

import html
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFont, QFontMetrics, QPainter
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLayoutItem,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from canontalk import __version__, config
from canontalk.audio.capture import AudioCapture
from canontalk.audio.devices import (
    guess_blackhole,
    guess_default_mic,
    guess_default_output,
    refresh_devices,
)
from canontalk.audio.playback import AudioPlayback
from canontalk.session_log import SessionLog
from canontalk.translate.base import (
    STATUS_CONNECTING,
    BaseTranslatorWorker,
)
from canontalk.translate.google_live import GoogleLiveTranslator
from canontalk.translate.languages import (
    GEMINI_LANGUAGES,
    OPENAI_LANGUAGES,
    language_name,
    language_options,
)
from canontalk.translate.openai_realtime import OpenAIRealtimeTranslator
from canontalk.translate.registry import DEFAULT_ENGINE_ID, ENGINES, ENGINES_BY_ID
from canontalk.ui.level_slider import LevelSlider
from canontalk.ui.strings import UI_LANGUAGE_EN, UI_LANGUAGES, tr

ACCENT_RED = "#FF3B30"   # Canon(大砲)を連想させるアクセントカラー
ACCENT_BLUE = "#007AFF"
# QComboBoxの矢印アイコン。QSSのborder-triangleハック（width/height:0 +
# 片側だけ色付きborder）はブラウザCSSと違いQtでは三角形として描画されず、
# ただの四角として表示されてしまう（実機確認済みのQtの既知の制限）ため、
# 実際の画像ファイルを使う。OS標準の立体的な矢印ボタン（レトロな見た目の
# 原因）を消し、フラットな下向きシェブロンだけを最小限に置き換える。
_CHEVRON_DOWN_URL = (Path(__file__).parent / "assets" / "chevron_down.svg").as_posix()
# 字幕の吹き出し背景色。地の色より少し濃くし、白文字とのコントラストを
# WCAG AA（通常文字4.5:1目安）に近づけている。
BUBBLE_SELF_BG = "#0B5ED7"
BUBBLE_PARTNER_BG = "#D9362E"

STYLE_SHEET = """
QMainWindow, QDialog {
    background-color: #FFFFFF;
}
QWidget {
    color: #1C1C1E;
    font-family: "Hiragino Sans", "Helvetica Neue", sans-serif;
}
QLabel#title {
    font-size: 26px;
    font-weight: 700;
    color: #1C1C1E;
}
QLabel#subtitle {
    font-size: 12px;
    color: #8E8E93;
}
QLabel#sectionLabel {
    font-size: 12px;
    color: #8E8E93;
    font-weight: 600;
}
QLabel#meterLabel {
    font-size: 12px;
    color: #3A3A3C;
    font-weight: 600;
}
QLabel#meterGroupLabel {
    font-size: 12px;
    color: #1C1C1E;
    font-weight: 700;
}
QLineEdit, QComboBox {
    border: 1px solid #E5E5EA;
    border-radius: 8px;
    padding: 6px 10px;
    background: #F2F2F7;
    font-size: 13px;
}
QComboBox {
    /* 右側に矢印分の余白を確保（drop-downサブコントロールと重ならないように） */
    padding-right: 28px;
}
QComboBox::drop-down {
    /* OS標準の立体的なボタン（Windows 95風の見た目の原因）を消し、
       矢印だけを置くための透明な領域にする */
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 26px;
    border: none;
    background: transparent;
}
QComboBox::down-arrow {
    image: url(%(chevron_down)s);
    width: 12px;
    height: 12px;
    margin-right: 12px;
}
QComboBox QAbstractItemView {
    border: 1px solid #E5E5EA;
    border-radius: 8px;
    background: #FFFFFF;
    outline: none;
    padding: 4px;
    selection-background-color: #F2F2F7;
    selection-color: #1C1C1E;
}
QPushButton {
    border-radius: 10px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: 600;
    background: #F2F2F7;
    border: 1px solid #E5E5EA;
}
QPushButton:hover {
    background: #E5E5EA;
}
QFrame#card {
    background: #FAFAFA;
    border: 1px solid #EFEFF1;
    border-radius: 14px;
}
QLabel#status {
    font-size: 13px;
    color: #8E8E93;
}
QLabel#versionLabel {
    font-size: 11px;
    color: #C7C7CC;
}
QScrollArea#captionScroll {
    border: none;
    background: transparent;
}
QLabel#captionPlaceholder {
    font-size: 14px;
    color: #C7C7CC;
    padding: 24px 0;
}
QLabel#bubbleSelf {
    background: %(bubble_self)s;
    color: white;
    border-radius: 14px;
    padding: 10px 14px;
}
QLabel#bubblePartner {
    background: %(bubble_partner)s;
    color: white;
    border-radius: 14px;
    padding: 10px 14px;
}
QWidget#tickerRowSelf {
    background: #FFFFFF;
    border-left: 4px solid %(accent_blue)s;
    border-radius: 6px;
}
QWidget#tickerRowPartner {
    background: #FFFFFF;
    border-left: 4px solid %(accent_red)s;
    border-radius: 6px;
}
QLabel#tickerLabelSelf, QLabel#tickerLabelPartner {
    font-size: 17px;
    color: #1C1C1E;
    padding: 4px 2px;
}
""" % {
    "bubble_self": BUBBLE_SELF_BG,
    "bubble_partner": BUBBLE_PARTNER_BG,
    "accent_blue": ACCENT_BLUE,
    "accent_red": ACCENT_RED,
    "chevron_down": _CHEVRON_DOWN_URL,
}

DISPLAY_MODE_BUBBLE = "bubble"
DISPLAY_MODE_TICKER = "ticker"
DISPLAY_LANGUAGE_BOTH = "both"
DISPLAY_LANGUAGE_MINE = "mine"
DISPLAY_LANGUAGE_THEIRS = "theirs"

# 字幕の文字サイズ（プリセット）。「子供からシニアまで誰でも」という
# コンセプト上、固定サイズだと読みにくいと感じるユーザーがいるため、
# 3段階から選べるようにする。"standard"が既存のデフォルト値と一致する
# （このプリセットを追加する前の見た目から変化しないようにするため）。
CAPTION_FONT_SCALES: dict[str, dict[str, int]] = {
    "standard": {"primary": 19, "secondary": 15, "ticker": 17, "speaker": 10},
    "large": {"primary": 23, "secondary": 18, "ticker": 20, "speaker": 12},
    "xlarge": {"primary": 28, "secondary": 22, "ticker": 24, "speaker": 14},
}
CAPTION_FONT_SCALE_ORDER = ["standard", "large", "xlarge"]
DEFAULT_CAPTION_FONT_SCALE = "standard"

# ティッカー表示の行内マージンと、新規行のスライドイン所要時間。
_TICKER_MARGIN_LEFT = 16
_TICKER_MARGIN_TOP = 8
_TICKER_MARGIN_RIGHT = 16
_TICKER_MARGIN_BOTTOM = 8
_TICKER_SLIDE_MS = 340


class PillButton(QPushButton):
    """完全な角丸（ピル型）のボタン。

    `QPushButton`のQSS `border-radius`は、`QMainWindow`の子孫ウィジェットに
    対しては正しく描画されない（実機確認済みのQt/PySide6側の制限。
    `QDialog`や素の`QWidget`の子では問題なく効く）。QSSでは解決できないため、
    背景とテキストを自前で描画して確実にピル型にする。
    """

    def __init__(
        self,
        text: str = "",
        *,
        bg_color: str = ACCENT_RED,
        hover_color: str = "#D93027",
        text_color: str = "#FFFFFF",
        font_size: int = 16,
        parent=None,
    ) -> None:
        super().__init__(text, parent)
        self._bg_color = QColor(bg_color)
        self._hover_color = QColor(hover_color)
        self._text_color = QColor(text_color)
        self._font = QFont(self.font())
        self._font.setPixelSize(font_size)
        self._font.setWeight(QFont.Weight.DemiBold)
        self.setFont(self._font)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFlat(True)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        # 自前描画に伴い、QSSのpaddingに頼らずサイズも自前で決める
        # （左右28px・上下合わせて高さ44pxが従来デザインと一致する値）。
        metrics = QFontMetrics(self._font)
        text_width = metrics.horizontalAdvance(self.text())
        return QSize(text_width + 56, 44)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        radius = rect.height() / 2
        color = self._hover_color if self.underMouse() else self._bg_color
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawRoundedRect(rect, radius, radius)
        painter.setPen(self._text_color)
        painter.setFont(self._font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text())

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt override
        self.update()
        super().leaveEvent(event)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        # UIクローム（ボタン・ラベル等）の表示言語。翻訳先言語（自分の言語・
        # 相手の言語）とは独立した別の設定。_build_ui()より前に必要。
        self._ui_language = UI_LANGUAGE_EN
        self._tr_registry: list[tuple[object, str, str]] = []
        # APIキー取得リンク・BlackHole未検出警告など、リッチテキスト
        # （<a href>付き）を含むためtr_registryの単純setTextでは表現できない
        # ラベル。UI言語切り替え時にここを個別に再翻訳する。
        self._help_links: list[tuple[QLabel, str, str]] = []
        self._current_status_code: str | None = None

        self.resize(820, 780)
        self.setStyleSheet(STYLE_SHEET)

        self._running = False
        self._mic_capture: AudioCapture | None = None
        self._blackhole_capture: AudioCapture | None = None
        self._partner_playback: AudioPlayback | None = None
        self._earphone_playback: AudioPlayback | None = None
        self._worker_self_to_partner: BaseTranslatorWorker | None = None
        self._worker_partner_to_self: BaseTranslatorWorker | None = None
        self._monitor_enabled = False

        # 字幕は認識の進捗ごとに細切れで届くため、そのままUIへ流すと
        # 更新が速すぎて読みづらい。ここに最新のテキストだけ溜めておき、
        # 一定間隔でまとめて画面へ反映する（表示側の間引きであり、
        # 音声再生のタイミングには影響しない）。
        self._pending_self_caption: tuple[str, str, bool] | None = None
        self._pending_partner_caption: tuple[str, str, bool] | None = None
        self._caption_timer = QTimer(self)
        self._caption_timer.timeout.connect(self._flush_captions)
        self._caption_timer.start(220)

        # ティッカー表示は行の幅を固定して配置するため、ウィンドウ幅が
        # 変わったら再レイアウトが必要。リサイズ中に何度も再構築しないよう、
        # 少し待ってから一度だけ実行する。
        self._resize_rebuild_timer = QTimer(self)
        self._resize_rebuild_timer.setSingleShot(True)
        self._resize_rebuild_timer.timeout.connect(self._rebuild_captions)

        # 確定・進行中を問わず、すべての字幕エントリを発生順に保持する
        # （表示モード/言語を切り替えたときに、この生データから再描画する）。
        self._caption_entries: list[dict] = []
        self._entry_widgets: list[tuple[QWidget, QLabel]] = []
        # 現在進行中（未確定）のエントリのインデックス。確定するとNoneに戻り、
        # 次の発話で新しいエントリを作る。
        self._self_open_index: int | None = None
        self._partner_open_index: int | None = None
        self._display_mode = DISPLAY_MODE_BUBBLE
        self._display_language = DISPLAY_LANGUAGE_BOTH
        self._caption_font_scale = DEFAULT_CAPTION_FONT_SCALE

        # 通訳の停止/再開をまたいで会話記録を保存する（クリアボタンでのみリセット）。
        self._session_log = SessionLog()

        # 起動時のデバイス一覧構築・設定復元中は、まだ読み込んでいない
        # デフォルト値で設定ファイルを上書きしてしまわないよう、保存を
        # 一時的に止めておく（_load_and_apply_preferences完了後に解除）。
        self._loading_preferences = True

        self._build_ui()
        self._populate_devices()
        self.api_key_edit.setText(config.load_api_key())
        self.openai_api_key_edit.setText(config.load_openai_api_key())
        self._load_and_apply_preferences()
        self._loading_preferences = False
        self._on_engine_changed()
        self._update_meter_visibility()
        self._apply_ui_language()
        # メインウィンドウが実際に表示された後（show()の後）に出したいので、
        # __init__の中では予約するだけにする。
        QTimer.singleShot(0, self._maybe_show_welcome_dialog)

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        self._tr_widget(self, "window_title", setter="setWindowTitle")

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)

        # --- ヘッダー（タイトルのみ） ---
        header = QVBoxLayout()
        header.setSpacing(6)
        title = QLabel("CanonTalk")  # ブランド名なので言語を問わず不変
        title.setObjectName("title")
        subtitle = QLabel()
        subtitle.setObjectName("subtitle")
        self._tr_widget(subtitle, "subtitle")
        header.addWidget(title)
        header.addWidget(subtitle)
        root.addLayout(header)

        self._build_settings_dialog()

        # --- コントロールバー（左: 小型メーター、右: 設定要約/セッション/字幕操作） ---
        control_card = QFrame()
        control_card.setObjectName("card")
        control_row = QHBoxLayout(control_card)
        control_row.setSpacing(24)

        meters_row = QHBoxLayout()
        meters_row.setSpacing(20)
        self.meter_partner_raw = LevelSlider(ACCENT_BLUE, min_height=100)
        self.meter_partner_translated = LevelSlider(ACCENT_RED, min_height=100)
        self.meter_self_raw = LevelSlider(ACCENT_BLUE, min_height=100)
        self.meter_self_translated = LevelSlider(ACCENT_RED, min_height=100)
        # 「相手」「自分」それぞれの2本をグループ化し、共通の見出しを上に1つ
        # 置くことで、個々のラベルは「声」「翻訳」だけの短い表記で済むようにする。
        partner_raw_column = self._meter_column("meter_voice", self.meter_partner_raw)
        self.meter_partner_translated_column = self._meter_column(
            "meter_translation", self.meter_partner_translated
        )
        self_raw_column = self._meter_column("meter_voice", self.meter_self_raw)
        self.meter_self_translated_column = self._meter_column(
            "meter_translation", self.meter_self_translated
        )
        partner_group = self._meter_group(
            "meter_group_partner", [partner_raw_column, self.meter_partner_translated_column]
        )
        self_group = self._meter_group(
            "meter_group_self", [self_raw_column, self.meter_self_translated_column]
        )
        meters_row.addLayout(partner_group)
        meters_row.addLayout(self_group)

        # メーターの本数（TTSオン/オフ）によって全体の見た目が偏らないよう、
        # メーター＋右クラスタのまとまりをカード内で中央寄せする
        # （メーターが2本に減っても、左右の余白バランスが崩れない）。
        control_row.addStretch(1)
        control_row.addLayout(meters_row)

        right_cluster = QVBoxLayout()
        right_cluster.setSpacing(8)

        # 各行は右クラスタの内容幅に合わせて縮むため、addStretch()だけだと
        # 伸ばせる余白がほぼ無く、要素同士がくっついて見えてしまう。
        # 要素間は固定スペースで明示的に離す。
        info_row = QHBoxLayout()
        self.settings_summary_label = QLabel("")
        self.settings_summary_label.setObjectName("sectionLabel")
        self.settings_button = QPushButton()
        self._tr_widget(self.settings_button, "settings_button")
        self.settings_button.clicked.connect(self._open_settings_dialog)
        info_row.addWidget(self.settings_summary_label)
        info_row.addSpacing(24)
        info_row.addStretch(1)
        info_row.addWidget(self.settings_button)
        right_cluster.addLayout(info_row)

        session_row = QHBoxLayout()
        session_row.setSpacing(20)
        self.tts_checkbox = QCheckBox()
        self._tr_widget(self.tts_checkbox, "tts_checkbox")
        self.tts_checkbox.setChecked(True)
        self.tts_checkbox.toggled.connect(self._on_tts_toggled)
        self.monitor_checkbox = QCheckBox()
        self._tr_widget(self.monitor_checkbox, "monitor_checkbox")
        self.monitor_checkbox.toggled.connect(self._on_monitor_toggled)
        session_row.addWidget(self.tts_checkbox)
        session_row.addWidget(self.monitor_checkbox)
        session_row.addStretch(1)
        right_cluster.addLayout(session_row)

        caption_controls_row = QHBoxLayout()
        caption_controls_row.setSpacing(16)
        self.display_language_combo = QComboBox()
        # 表示テキストは選択中の言語ペア・UI表示言語に応じて動的に決まるため、
        # ここではデータ値だけ登録しておき、_update_display_language_combo_labels()
        # で実際のラベルを埋める。AdjustToContentsにしておかないと、この
        # 最初の空文字時点の幅のまま固定されてしまい、あとから長いラベルを
        # 入れても表示が詰まって見えてしまう。
        self.display_language_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToContents
        )
        self.display_language_combo.addItem("", DISPLAY_LANGUAGE_BOTH)
        self.display_language_combo.addItem("", DISPLAY_LANGUAGE_MINE)
        self.display_language_combo.addItem("", DISPLAY_LANGUAGE_THEIRS)
        self.display_language_combo.currentIndexChanged.connect(self._on_display_settings_changed)
        self.display_mode_combo = QComboBox()
        self.display_mode_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToContents
        )
        self.display_mode_combo.addItem("", DISPLAY_MODE_BUBBLE)
        self.display_mode_combo.addItem("", DISPLAY_MODE_TICKER)
        self.display_mode_combo.currentIndexChanged.connect(self._on_display_settings_changed)
        self._update_display_mode_combo_labels()
        self.clear_captions_button = QPushButton()
        self._tr_widget(self.clear_captions_button, "clear_captions_button")
        self.clear_captions_button.clicked.connect(self._on_clear_captions_clicked)
        caption_controls_row.addWidget(self.display_language_combo)
        caption_controls_row.addWidget(self.display_mode_combo)
        caption_controls_row.addWidget(self.clear_captions_button)
        caption_controls_row.addStretch(1)
        right_cluster.addLayout(caption_controls_row)
        self._update_display_language_combo_labels()

        control_row.addLayout(right_cluster)
        control_row.addStretch(1)
        root.addWidget(control_card)

        # --- リアルタイム字幕（チャット形式） ---
        caption_card = QFrame()
        caption_card.setObjectName("card")
        caption_layout = QVBoxLayout(caption_card)

        self.caption_scroll = QScrollArea()
        self.caption_scroll.setObjectName("captionScroll")
        self.caption_scroll.setWidgetResizable(True)
        self.caption_scroll.setFrameShape(QFrame.Shape.NoFrame)
        caption_container = QWidget()
        self.caption_list_layout = QVBoxLayout(caption_container)
        self.caption_list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.caption_list_layout.setSpacing(10)
        self.caption_scroll.setWidget(caption_container)
        caption_layout.addWidget(self.caption_scroll)
        root.addWidget(caption_card, 1)

        self.caption_placeholder: QLabel | None = None
        self._reset_caption_placeholder()

        # --- 開始/停止・ステータス ---
        footer = QVBoxLayout()
        footer.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.start_button = PillButton()
        self.start_button.setText(tr("start_button_start", self._ui_language))
        self.start_button.clicked.connect(self._toggle_translation)
        self.status_label = QLabel()
        self.status_label.setObjectName("status")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        footer.addWidget(self.start_button, 0, Qt.AlignmentFlag.AlignHCenter)
        footer.addWidget(self.status_label)
        root.addLayout(footer)
        self._set_status("initial")

    def _build_settings_dialog(self) -> None:
        """エンジン選択・APIキー・オーディオデバイスは、一度決めたら
        頻繁には触らない設定なので、メイン画面ではなく設定ダイアログに
        まとめる。メイン画面には要約表示と「設定」ボタンだけを残す。
        """
        self.settings_dialog = QDialog(self)
        self.settings_dialog.setModal(True)
        self._tr_widget(self.settings_dialog, "settings_dialog_title", setter="setWindowTitle")
        settings_layout = QVBoxLayout(self.settings_dialog)
        settings_layout.setContentsMargins(20, 20, 20, 20)
        settings_layout.setSpacing(16)

        # --- 表示言語（UIクロームの言語。翻訳先言語とは別軸） ---
        ui_language_card = QFrame()
        ui_language_card.setObjectName("card")
        ui_language_row = QHBoxLayout(ui_language_card)
        ui_language_label = QLabel()
        ui_language_label.setObjectName("sectionLabel")
        self._tr_widget(ui_language_label, "ui_language_label")
        self.ui_language_combo = QComboBox()
        self.ui_language_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        for code, name in UI_LANGUAGES:
            self.ui_language_combo.addItem(name, code)
        # デフォルトのUI言語（self._ui_language）とプルダウンの初期選択を
        # 一致させる。シグナル接続より前に行うことで、まだ他のウィジェットが
        # 存在しない構築途中に_on_ui_language_changed（_apply_ui_languageを
        # 呼ぶ）が意図せず発火するのを避ける。
        default_ui_idx = self.ui_language_combo.findData(self._ui_language)
        if default_ui_idx >= 0:
            self.ui_language_combo.setCurrentIndex(default_ui_idx)
        self.ui_language_combo.currentIndexChanged.connect(self._on_ui_language_changed)
        self._widen_combo_popup(self.ui_language_combo)
        ui_language_row.addWidget(ui_language_label)
        ui_language_row.addStretch(1)
        ui_language_row.addWidget(self.ui_language_combo)
        settings_layout.addWidget(ui_language_card)

        # --- 字幕の文字サイズ（子供からシニアまで読みやすさを選べるように） ---
        font_size_card = QFrame()
        font_size_card.setObjectName("card")
        font_size_row = QHBoxLayout(font_size_card)
        font_size_label = QLabel()
        font_size_label.setObjectName("sectionLabel")
        self._tr_widget(font_size_label, "caption_font_size_label")
        self.caption_font_combo = QComboBox()
        self.caption_font_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        for key in CAPTION_FONT_SCALE_ORDER:
            self.caption_font_combo.addItem(tr(f"caption_font_{key}", self._ui_language), key)
        self.caption_font_combo.currentIndexChanged.connect(self._on_caption_font_changed)
        self._widen_combo_popup(self.caption_font_combo)
        font_size_row.addWidget(font_size_label)
        font_size_row.addStretch(1)
        font_size_row.addWidget(self.caption_font_combo)
        settings_layout.addWidget(font_size_card)

        # --- エンジン選択 ---
        engine_card = QFrame()
        engine_card.setObjectName("card")
        engine_layout = QVBoxLayout(engine_card)
        engine_row = QHBoxLayout()
        engine_label = QLabel()
        engine_label.setObjectName("sectionLabel")
        self._tr_widget(engine_label, "engine_selection_label")
        self.engine_combo = QComboBox()
        self.engine_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        for engine_cls in ENGINES:
            self.engine_combo.addItem(engine_cls.DISPLAY_NAME, engine_cls.ENGINE_ID)
        default_index = self.engine_combo.findData(DEFAULT_ENGINE_ID)
        if default_index >= 0:
            self.engine_combo.setCurrentIndex(default_index)
        self.engine_combo.currentIndexChanged.connect(self._on_engine_changed)
        self._widen_combo_popup(self.engine_combo)
        engine_row.addWidget(engine_label)
        engine_row.addStretch(1)
        engine_row.addWidget(self.engine_combo)
        engine_layout.addLayout(engine_row)
        settings_layout.addWidget(engine_card)

        # --- 言語設定（自分/相手の言語を任意に選べる。日本語⇄英語固定ではない） ---
        language_card = QFrame()
        language_card.setObjectName("card")
        language_layout = QVBoxLayout(language_card)
        language_title = QLabel()
        language_title.setObjectName("sectionLabel")
        self._tr_widget(language_title, "language_settings_title")
        language_row = QHBoxLayout()
        self.my_language_combo = self._add_labeled_combo(language_row, "my_language_label")
        self.their_language_combo = self._add_labeled_combo(language_row, "their_language_label")
        language_layout.addWidget(language_title)
        language_layout.addLayout(language_row)
        settings_layout.addWidget(language_card)

        self._populate_language_combo(
            self.my_language_combo, language_options(GEMINI_LANGUAGES, self._ui_language), "ja"
        )
        self._populate_language_combo(
            self.their_language_combo, language_options(GEMINI_LANGUAGES, self._ui_language), "en"
        )
        self.my_language_combo.currentIndexChanged.connect(self._on_language_changed)
        self.their_language_combo.currentIndexChanged.connect(self._on_language_changed)

        # --- APIキー設定（エンジンごとに切り替え表示） ---
        api_card = QFrame()
        api_card.setObjectName("card")
        api_layout = QVBoxLayout(api_card)

        self.google_key_group, self.api_key_edit, self.show_key_button = self._build_key_row(
            api_layout,
            "google_api_key_label",
            "google_api_key_placeholder",
            help_key="google_api_key_help_link",
            help_url="https://ai.google.dev/gemini-api/docs/api-key",
        )
        self.show_key_button.clicked.connect(
            lambda checked: self._toggle_key_visibility(self.api_key_edit, self.show_key_button, checked)
        )
        self.save_key_button = self._add_save_button(self.google_key_group, self._save_google_api_key)

        self.openai_key_group, self.openai_api_key_edit, self.openai_show_key_button = self._build_key_row(
            api_layout,
            "openai_api_key_label",
            "openai_api_key_placeholder",
            help_key="openai_api_key_help_link",
            help_url="https://platform.openai.com/api-keys",
        )
        self.openai_show_key_button.clicked.connect(
            lambda checked: self._toggle_key_visibility(
                self.openai_api_key_edit, self.openai_show_key_button, checked
            )
        )
        self.openai_save_key_button = self._add_save_button(
            self.openai_key_group, self._save_openai_api_key
        )

        settings_layout.addWidget(api_card)

        # --- デバイス選択 ---
        device_card = QFrame()
        device_card.setObjectName("card")
        device_layout = QVBoxLayout(device_card)
        device_header_row = QHBoxLayout()
        device_label = QLabel()
        device_label.setObjectName("sectionLabel")
        self._tr_widget(device_label, "audio_device_label")
        self.refresh_button = QPushButton()
        self._tr_widget(self.refresh_button, "refresh_button")
        self.refresh_button.clicked.connect(self._populate_devices)
        device_header_row.addWidget(device_label)
        device_header_row.addStretch(1)
        device_header_row.addWidget(self.refresh_button)
        device_layout.addLayout(device_header_row)

        grid = QHBoxLayout()
        self.mic_combo = self._add_labeled_combo(grid, "mic_label")
        self.blackhole_combo = self._add_labeled_combo(grid, "blackhole_label")
        self.earphone_combo = self._add_labeled_combo(grid, "earphone_label")
        device_layout.addLayout(grid)

        self.blackhole_warning_label = self._make_help_link(
            "blackhole_missing_warning",
            "https://existential.audio/blackhole/",
            object_name="warningLink",
        )
        self.blackhole_warning_label.setVisible(False)
        device_layout.addWidget(self.blackhole_warning_label)

        settings_layout.addWidget(device_card)

        for combo in (self.mic_combo, self.blackhole_combo, self.earphone_combo):
            combo.currentIndexChanged.connect(self._on_device_selection_changed)

        # --- プライバシー（会話ログ） ---
        privacy_card = QFrame()
        privacy_card.setObjectName("card")
        privacy_layout = QVBoxLayout(privacy_card)
        privacy_title = QLabel()
        privacy_title.setObjectName("sectionLabel")
        self._tr_widget(privacy_title, "privacy_settings_title")
        privacy_layout.addWidget(privacy_title)

        self.logging_checkbox = QCheckBox()
        self._tr_widget(self.logging_checkbox, "logging_checkbox")
        self.logging_checkbox.setChecked(True)
        self.logging_checkbox.toggled.connect(self._on_logging_toggled)
        privacy_layout.addWidget(self.logging_checkbox)

        self.logging_description_label = QLabel()
        self.logging_description_label.setWordWrap(True)
        self.logging_description_label.setStyleSheet("color:#8E8E93; font-size:12px;")
        self._tr_widget(self.logging_description_label, "logging_description")
        privacy_layout.addWidget(self.logging_description_label)

        open_folder_row = QHBoxLayout()
        open_folder_row.addStretch(1)
        self.open_transcripts_button = QPushButton()
        self._tr_widget(self.open_transcripts_button, "open_transcripts_folder_button")
        self.open_transcripts_button.clicked.connect(self._open_transcripts_folder)
        open_folder_row.addWidget(self.open_transcripts_button)
        privacy_layout.addLayout(open_folder_row)

        settings_layout.addWidget(privacy_card)

        close_row = QHBoxLayout()
        version_label = QLabel(f"v{__version__}")
        version_label.setObjectName("versionLabel")
        close_row.addWidget(version_label)
        close_row.addStretch(1)
        close_button = QPushButton()
        self._tr_widget(close_button, "close_button")
        close_button.clicked.connect(self.settings_dialog.accept)
        close_row.addWidget(close_button)
        settings_layout.addLayout(close_row)

    def _open_settings_dialog(self) -> None:
        self.settings_dialog.exec()

    def _maybe_show_welcome_dialog(self) -> None:
        """初回起動時だけ、最低限やることを3ステップで案内する。

        「誰でも迷わず使える」というコンセプトに対し、実際にはAPIキーの
        取得・保存やオーディオデバイスの選択といった準備が必要になる。
        それをいきなり字幕画面だけ見せて気づかせるのではなく、最初に
        短く案内することで迷わずに設定へたどり着けるようにする。

        QMessageBoxではなく専用のQDialogを使う。QMessageBoxは
        setMinimumWidth等での横幅指定が内部レイアウトに上書きされて
        効かないことがあり、日本語の説明文が窮屈に折り返されてしまう
        問題があったため（実機確認済み）。
        """
        prefs = config.load_preferences()
        if prefs.get("onboarding_completed"):
            return
        lang = self._ui_language

        dialog = QDialog(self)
        dialog.setWindowTitle(tr("welcome_title", lang))
        dialog.setMinimumWidth(520)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(28, 24, 28, 20)
        layout.setSpacing(18)

        body_label = QLabel(tr("welcome_body", lang))
        body_label.setWordWrap(True)
        layout.addWidget(body_label)

        button_row = QHBoxLayout()
        button_row.addStretch(1)
        later_button = QPushButton(tr("welcome_later_button", lang))
        open_button = QPushButton(tr("welcome_open_settings_button", lang))
        open_button.setDefault(True)
        button_row.addWidget(later_button)
        button_row.addWidget(open_button)
        layout.addLayout(button_row)

        opened_settings = False

        def _on_open() -> None:
            nonlocal opened_settings
            opened_settings = True
            dialog.accept()

        later_button.clicked.connect(dialog.accept)
        open_button.clicked.connect(_on_open)

        dialog.exec()
        self._mark_onboarding_completed()
        if opened_settings:
            self._open_settings_dialog()

    @staticmethod
    def _mark_onboarding_completed() -> None:
        prefs = config.load_preferences()
        prefs["onboarding_completed"] = True
        config.save_preferences(prefs)

    # -------------------------------------------------------- i18n helpers
    def _tr_widget(self, widget: object, key: str, setter: str = "setText") -> object:
        """ウィジェットに文言キーを割り当てて即座に反映し、あとで
        `_apply_ui_language()` が一括で翻訳し直せるよう登録する。
        """
        getattr(widget, setter)(tr(key, self._ui_language))
        self._tr_registry.append((widget, setter, key))
        return widget

    def _set_status(self, code: str) -> None:
        self._current_status_code = code
        self.status_label.setText(tr(f"status_{code}", self._ui_language))

    def _build_key_row(
        self,
        parent_layout: QVBoxLayout,
        label_key: str,
        placeholder_key: str,
        help_key: str | None = None,
        help_url: str | None = None,
    ) -> tuple[QWidget, QLineEdit, QPushButton]:
        group = QWidget()
        group_layout = QVBoxLayout(group)
        group_layout.setContentsMargins(0, 0, 0, 0)
        label_row = QHBoxLayout()
        label = QLabel()
        label.setObjectName("sectionLabel")
        self._tr_widget(label, label_key)
        label_row.addWidget(label)
        label_row.addStretch(1)
        if help_key and help_url:
            label_row.addWidget(self._make_help_link(help_key, help_url))
        row = QHBoxLayout()
        edit = QLineEdit()
        edit.setEchoMode(QLineEdit.EchoMode.Password)
        self._tr_widget(edit, placeholder_key, setter="setPlaceholderText")
        show_button = QPushButton()
        self._tr_widget(show_button, "show_key_button_show")
        show_button.setCheckable(True)
        row.addWidget(edit, 1)
        row.addWidget(show_button)
        group_layout.addLayout(label_row)
        group_layout.addLayout(row)
        parent_layout.addWidget(group)
        # 保存ボタンは _add_save_button で row に追加する（ここではまだ追加しない）
        group.setProperty("key_row", row)
        return group, edit, show_button

    def _make_help_link(self, key: str, url: str, object_name: str = "helpLink") -> QLabel:
        """クリックでブラウザを開くリンク風のラベルを作る（APIキーの取得方法や
        BlackHoleのインストール案内など）。URLは全てこのアプリのコード内で
        固定されている既知の公式ページのみを指す。
        """
        label = QLabel()
        label.setObjectName(object_name)
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setOpenExternalLinks(True)
        label.setCursor(Qt.CursorShape.PointingHandCursor)
        self._help_links.append((label, key, url))
        self._update_help_link(label, key, url)
        return label

    def _update_help_link(self, label: QLabel, key: str, url: str) -> None:
        text = html.escape(tr(key, self._ui_language))
        color = "#FF3B30" if label.objectName() == "warningLink" else "#8E8E93"
        label.setText(
            f'<a href="{url}" style="color:{color}; text-decoration:none; '
            f'font-size:12px;">{text}</a>'
        )

    def _add_save_button(self, group: QWidget, on_click) -> QPushButton:
        row = group.property("key_row")
        save_button = QPushButton()
        self._tr_widget(save_button, "save_button")
        save_button.clicked.connect(on_click)
        row.addWidget(save_button)
        return save_button

    def _add_labeled_combo(self, layout: QHBoxLayout, label_key: str) -> QComboBox:
        column = QVBoxLayout()
        label = QLabel()
        label.setObjectName("sectionLabel")
        self._tr_widget(label, label_key)
        combo = QComboBox()
        # デバイス名・言語名は後から（再検出/言語切替のたび）中身が入れ替わる。
        # AdjustToContentsOnFirstShow（デフォルト）だと空の状態で初回表示された
        # 時点の幅に固定されてしまうため、常に内容へ追従するポリシーにする。
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        column.addWidget(label)
        column.addWidget(combo)
        layout.addLayout(column)
        return combo

    def _meter_column(self, label_key: str, meter: LevelSlider) -> QWidget:
        container = QWidget()
        column = QVBoxLayout(container)
        column.setContentsMargins(0, 0, 0, 0)
        column.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        label = QLabel()
        label.setObjectName("meterLabel")
        label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._tr_widget(label, label_key)
        column.addWidget(meter, 0, Qt.AlignmentFlag.AlignHCenter)
        column.addWidget(label)
        return container

    def _meter_group(self, title_key: str, columns: list[QWidget]) -> QVBoxLayout:
        """「相手」「自分」など、複数のメーター列に共通する見出しを
        上に1つだけ表示するグループ。"""
        group = QVBoxLayout()
        group.setSpacing(2)
        title = QLabel()
        title.setObjectName("meterGroupLabel")
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._tr_widget(title, title_key)
        group.addWidget(title)
        row = QHBoxLayout()
        row.setSpacing(10)
        for column in columns:
            row.addWidget(column)
        group.addLayout(row)
        return group

    def _update_meter_visibility(self) -> None:
        # 字幕が主役のこの画面では、実際に音声を再生しないなら翻訳後音声の
        # メーター（②④）は常にゼロで意味を持たない。生声メーター（①③）は
        # マイク/BlackHoleが音を拾えているかの確認に使えるので常時表示する。
        tts_on = self.tts_checkbox.isChecked()
        self.meter_partner_translated_column.setVisible(tts_on)
        self.meter_self_translated_column.setVisible(tts_on)

    # ------------------------------------------------------------- engine
    def _on_engine_changed(self, *_args) -> None:
        engine_id = self.engine_combo.currentData()
        is_google = engine_id == GoogleLiveTranslator.ENGINE_ID
        self.google_key_group.setVisible(is_google)
        self.openai_key_group.setVisible(not is_google)
        self._rebuild_language_combos()
        self._update_settings_summary()
        self._save_preferences()

    # ------------------------------------------------------------ language
    def _populate_language_combo(
        self, combo: QComboBox, languages: list[tuple[str, str]], fallback_code: str
    ) -> None:
        preferred = combo.currentData() if combo.count() else fallback_code
        combo.blockSignals(True)
        combo.clear()
        for code, name in languages:
            combo.addItem(name, code)
        idx = combo.findData(preferred)
        combo.setCurrentIndex(idx if idx >= 0 else 0)
        combo.blockSignals(False)
        self._widen_combo_popup(combo)

    def _rebuild_language_combos(self) -> None:
        """選択中のエンジンが対応する言語リストに合わせて選択肢を絞り込む
        （Geminiは70+言語、OpenAIは13言語）。既に選ばれている言語が新しい
        エンジンでも使える場合はそのまま維持する。表示名はUI表示言語
        （`self._ui_language`）に合わせる。
        """
        if not hasattr(self, "my_language_combo"):
            return
        engine_cls = self._selected_engine()
        raw_languages = (
            OPENAI_LANGUAGES
            if engine_cls.ENGINE_ID == OpenAIRealtimeTranslator.ENGINE_ID
            else GEMINI_LANGUAGES
        )
        languages = language_options(raw_languages, self._ui_language)
        self._populate_language_combo(self.my_language_combo, languages, "ja")
        self._populate_language_combo(self.their_language_combo, languages, "en")
        self._update_display_language_combo_labels()

    def _on_language_changed(self, *_args) -> None:
        self._update_display_language_combo_labels()
        self._update_settings_summary()
        self._save_preferences()

    def _update_display_language_combo_labels(self) -> None:
        if not hasattr(self, "my_language_combo") or not hasattr(self, "display_language_combo"):
            return
        lang = self._ui_language
        my_name = language_name(self.my_language_combo.currentData() or "", lang)
        their_name = language_name(self.their_language_combo.currentData() or "", lang)
        self.display_language_combo.setItemText(
            0, tr("lang_filter_both", lang, my=my_name, their=their_name)
        )
        self.display_language_combo.setItemText(
            1, tr("lang_filter_mine_only", lang, my=my_name)
        )
        self.display_language_combo.setItemText(
            2, tr("lang_filter_theirs_only", lang, their=their_name)
        )
        self._widen_combo_popup(self.display_language_combo)

    def _update_display_mode_combo_labels(self) -> None:
        if not hasattr(self, "display_mode_combo"):
            return
        lang = self._ui_language
        self.display_mode_combo.setItemText(0, tr("display_mode_bubble", lang))
        self.display_mode_combo.setItemText(1, tr("display_mode_ticker", lang))
        self._widen_combo_popup(self.display_mode_combo)

    def _update_caption_font_combo_labels(self) -> None:
        if not hasattr(self, "caption_font_combo"):
            return
        lang = self._ui_language
        for i, key in enumerate(CAPTION_FONT_SCALE_ORDER):
            self.caption_font_combo.setItemText(i, tr(f"caption_font_{key}", lang))
        self._widen_combo_popup(self.caption_font_combo)

    def _on_caption_font_changed(self, _index: int) -> None:
        self._caption_font_scale = (
            self.caption_font_combo.currentData() or DEFAULT_CAPTION_FONT_SCALE
        )
        self._rebuild_captions()
        self._save_preferences()

    # -------------------------------------------------------- UI language
    def _on_ui_language_changed(self, *_args) -> None:
        self._ui_language = self.ui_language_combo.currentData()
        self._apply_ui_language()
        self._save_preferences()

    def _apply_ui_language(self) -> None:
        """`self._ui_language`の現在値に合わせて、画面上の全文言を
        一括で翻訳し直す。翻訳先言語（自分の言語・相手の言語）の選択は
        変更しない。
        """
        lang = self._ui_language
        for widget, setter, key in self._tr_registry:
            getattr(widget, setter)(tr(key, lang))

        # 状態に応じて文言が変わるものは、登録制ではなくここで個別に扱う。
        for edit, button in (
            (self.api_key_edit, self.show_key_button),
            (self.openai_api_key_edit, self.openai_show_key_button),
        ):
            key = "show_key_button_hide" if button.isChecked() else "show_key_button_show"
            button.setText(tr(key, lang))
        self.start_button.setText(
            tr("start_button_stop" if self._running else "start_button_start", lang)
        )
        self._set_status(self._current_status_code or "initial")
        if self.caption_placeholder is not None:
            self.caption_placeholder.setText(tr("caption_placeholder", lang))

        self._update_display_mode_combo_labels()
        self._update_caption_font_combo_labels()
        self._rebuild_language_combos()  # 言語名の表記＋表示言語フィルターのラベルも更新
        self._update_settings_summary()
        # 字幕の吹き出し/ティッカーに埋め込んだ話者ラベル（自分/相手）も
        # UI表示言語切り替えに追従させる
        self._rebuild_captions()
        # <a href>付きのリッチテキストラベル（APIキー取得リンク・BlackHole
        # 未検出警告）は_tr_registryの単純setTextでは扱えないため個別に更新する
        for label, key, url in self._help_links:
            self._update_help_link(label, key, url)

    @staticmethod
    def _widen_combo_popup(combo: QComboBox) -> None:
        """AdjustToContentsは閉じた状態の箱の幅は広げてくれるが、開いた
        ポップアップ側の幅計算はそれとは別に行われ、追いつかずに文字が
        見切れることがある。実測した最大の項目幅をもとに、ポップアップと
        箱の両方の最小幅を明示的に広げる。
        """
        if combo.count() == 0:
            return
        metrics = combo.fontMetrics()
        content_width = max(
            metrics.horizontalAdvance(combo.itemText(i)) for i in range(combo.count())
        )
        width = content_width + 48  # 左右の余白＋ドロップダウン矢印分
        combo.view().setMinimumWidth(width)
        if combo.minimumWidth() < width:
            combo.setMinimumWidth(width)

    # ------------------------------------------------------------- devices
    def _populate_devices(self) -> None:
        devices = refresh_devices()
        inputs = [d for d in devices if d.is_input]
        outputs = [d for d in devices if d.is_output]

        self.mic_combo.clear()
        for d in inputs:
            self.mic_combo.addItem(d.name, d.index)
        default_mic = guess_default_mic(devices)
        if default_mic is not None:
            self.mic_combo.setCurrentIndex(self.mic_combo.findData(default_mic.index))

        self.blackhole_combo.clear()
        for d in inputs:
            self.blackhole_combo.addItem(d.name, d.index)
        blackhole = guess_blackhole(devices)
        if blackhole is not None:
            self.blackhole_combo.setCurrentIndex(
                self.blackhole_combo.findData(blackhole.index)
            )

        self.earphone_combo.clear()
        for d in outputs:
            self.earphone_combo.addItem(d.name, d.index)
        default_output = guess_default_output(devices)
        if default_output is not None:
            self.earphone_combo.setCurrentIndex(
                self.earphone_combo.findData(default_output.index)
            )

        for combo in (self.mic_combo, self.blackhole_combo, self.earphone_combo):
            self._widen_combo_popup(combo)
        self.blackhole_warning_label.setVisible(blackhole is None)
        self._update_settings_summary()

    def _on_device_selection_changed(self, *_args) -> None:
        self._update_settings_summary()
        self._save_preferences()

    def _update_settings_summary(self) -> None:
        if not hasattr(self, "engine_combo") or not hasattr(self, "my_language_combo"):
            return
        lang = self._ui_language
        engine_cls = self._selected_engine()
        mic_name = self.mic_combo.currentText() or "-"
        my_name = language_name(self.my_language_combo.currentData() or "", lang)
        their_name = language_name(self.their_language_combo.currentData() or "", lang)
        self.settings_summary_label.setText(
            tr(
                "settings_summary",
                lang,
                engine=engine_cls.DISPLAY_NAME,
                my=my_name,
                their=their_name,
                mic=mic_name,
            )
        )

    # ---------------------------------------------------------- monitoring
    def _on_monitor_toggled(self, checked: bool) -> None:
        self._monitor_enabled = checked
        self._save_preferences()

    def _self_to_partner_output(self, pcm_bytes: bytes) -> None:
        self._partner_playback.push(pcm_bytes)
        if self._monitor_enabled and self._earphone_playback is not None:
            self._earphone_playback.push(pcm_bytes, update_level=False)

    def _tts_enabled(self) -> bool:
        return self.tts_checkbox.isChecked()

    def _on_tts_toggled(self, _checked: bool) -> None:
        self._update_meter_visibility()
        self._save_preferences()

    def _on_logging_toggled(self, checked: bool) -> None:
        self._session_log.set_enabled(checked)
        self._save_preferences()

    def _open_transcripts_folder(self) -> None:
        folder = SessionLog.transcripts_dir()
        folder.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    # ------------------------------------------------------- preferences
    def _save_preferences(self, *_args) -> None:
        if getattr(self, "_loading_preferences", True):
            return
        if not hasattr(self, "engine_combo"):
            return
        config.save_preferences(
            {
                "ui_language": self._ui_language,
                "engine_id": self.engine_combo.currentData(),
                "my_language": self.my_language_combo.currentData(),
                "their_language": self.their_language_combo.currentData(),
                "tts_enabled": self.tts_checkbox.isChecked(),
                "monitor_enabled": self.monitor_checkbox.isChecked(),
                "logging_enabled": self.logging_checkbox.isChecked(),
                "mic_device_name": self.mic_combo.currentText(),
                "blackhole_device_name": self.blackhole_combo.currentText(),
                "earphone_device_name": self.earphone_combo.currentText(),
                "display_mode": self._display_mode,
                "display_language": self._display_language,
                "caption_font_scale": self._caption_font_scale,
            }
        )

    def _load_and_apply_preferences(self) -> None:
        prefs = config.load_preferences()

        ui_language = prefs.get("ui_language")
        if ui_language:
            idx = self.ui_language_combo.findData(ui_language)
            if idx >= 0:
                self.ui_language_combo.setCurrentIndex(idx)

        engine_id = prefs.get("engine_id")
        if engine_id:
            idx = self.engine_combo.findData(engine_id)
            if idx >= 0:
                self.engine_combo.setCurrentIndex(idx)

        # _on_engine_changed（上のsetCurrentIndexで発火）が既に
        # my_language_combo/their_language_comboを選択中エンジンの
        # 対応言語で作り直しているので、ここではその中からコードで選び直す。
        my_language = prefs.get("my_language")
        if my_language:
            idx = self.my_language_combo.findData(my_language)
            if idx >= 0:
                self.my_language_combo.setCurrentIndex(idx)
        their_language = prefs.get("their_language")
        if their_language:
            idx = self.their_language_combo.findData(their_language)
            if idx >= 0:
                self.their_language_combo.setCurrentIndex(idx)

        if "tts_enabled" in prefs:
            self.tts_checkbox.setChecked(bool(prefs["tts_enabled"]))
        if "monitor_enabled" in prefs:
            self.monitor_checkbox.setChecked(bool(prefs["monitor_enabled"]))
        if "logging_enabled" in prefs:
            self.logging_checkbox.setChecked(bool(prefs["logging_enabled"]))

        for combo, key in (
            (self.mic_combo, "mic_device_name"),
            (self.blackhole_combo, "blackhole_device_name"),
            (self.earphone_combo, "earphone_device_name"),
        ):
            name = prefs.get(key)
            if name:
                idx = combo.findText(name)
                if idx >= 0:
                    combo.setCurrentIndex(idx)

        display_mode = prefs.get("display_mode")
        if display_mode:
            idx = self.display_mode_combo.findData(display_mode)
            if idx >= 0:
                self.display_mode_combo.setCurrentIndex(idx)
        display_language = prefs.get("display_language")
        if display_language:
            idx = self.display_language_combo.findData(display_language)
            if idx >= 0:
                self.display_language_combo.setCurrentIndex(idx)

        caption_font_scale = prefs.get("caption_font_scale")
        if caption_font_scale:
            idx = self.caption_font_combo.findData(caption_font_scale)
            if idx >= 0:
                self.caption_font_combo.setCurrentIndex(idx)

        self._update_display_language_combo_labels()

    # ------------------------------------------------------------- api key
    def _toggle_key_visibility(self, edit: QLineEdit, button: QPushButton, checked: bool) -> None:
        mode = QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password
        edit.setEchoMode(mode)
        key = "show_key_button_hide" if checked else "show_key_button_show"
        button.setText(tr(key, self._ui_language))

    def _save_google_api_key(self) -> None:
        config.save_api_key(self.api_key_edit.text())
        self.status_label.setText(tr("status_google_key_saved", self._ui_language))

    def _save_openai_api_key(self) -> None:
        config.save_openai_api_key(self.openai_api_key_edit.text())
        self.status_label.setText(tr("status_openai_key_saved", self._ui_language))

    # --------------------------------------------------------- translation
    def _toggle_translation(self) -> None:
        if self._running:
            self._stop_translation()
        else:
            self._start_translation()

    def _selected_engine(self) -> type[BaseTranslatorWorker]:
        return ENGINES_BY_ID[self.engine_combo.currentData()]

    def _api_key_for_engine(self, engine_cls: type[BaseTranslatorWorker]) -> str:
        if engine_cls.ENGINE_ID == OpenAIRealtimeTranslator.ENGINE_ID:
            return self.openai_api_key_edit.text().strip()
        return self.api_key_edit.text().strip()

    def _start_translation(self) -> None:
        lang = self._ui_language
        engine_cls = self._selected_engine()
        api_key = self._api_key_for_engine(engine_cls)
        if not api_key:
            QMessageBox.warning(
                self,
                tr("api_key_missing_title", lang),
                tr("api_key_missing_body", lang, engine=engine_cls.DISPLAY_NAME),
            )
            return

        mic_idx = self.mic_combo.currentData()
        bh_idx = self.blackhole_combo.currentData()
        ear_idx = self.earphone_combo.currentData()
        if mic_idx is None or bh_idx is None or ear_idx is None:
            QMessageBox.warning(
                self, tr("device_missing_title", lang), tr("device_missing_body", lang)
            )
            return

        try:
            self._partner_playback = AudioPlayback(
                bh_idx,
                level_callback=self._level_cb(self.meter_self_translated),
                source_rate=engine_cls.OUTPUT_SAMPLE_RATE,
            )
            self._earphone_playback = AudioPlayback(
                ear_idx,
                level_callback=self._level_cb(self.meter_partner_translated),
                source_rate=engine_cls.OUTPUT_SAMPLE_RATE,
            )
            self._mic_capture = AudioCapture(
                mic_idx,
                level_callback=self._level_cb(self.meter_self_raw),
                target_rate=engine_cls.INPUT_SAMPLE_RATE,
            )
            self._blackhole_capture = AudioCapture(
                bh_idx,
                level_callback=self._level_cb(self.meter_partner_raw),
                target_rate=engine_cls.INPUT_SAMPLE_RATE,
            )
            self._partner_playback.start()
            self._earphone_playback.start()
            self._mic_capture.start()
            self._blackhole_capture.start()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, tr("audio_device_error_title", lang), str(exc))
            self._teardown_audio()
            return

        my_language = self.my_language_combo.currentData()
        their_language = self.their_language_combo.currentData()
        self._worker_self_to_partner = engine_cls(
            api_key=api_key,
            target_language_code=their_language,
            input_queue=self._mic_capture.queue,
            output_callback=self._self_to_partner_output,
            tts_enabled=self._tts_enabled,
        )
        self._worker_partner_to_self = engine_cls(
            api_key=api_key,
            target_language_code=my_language,
            input_queue=self._blackhole_capture.queue,
            output_callback=self._earphone_playback.push,
            tts_enabled=self._tts_enabled,
        )
        self._worker_self_to_partner.transcript_updated.connect(self._on_self_transcript)
        self._worker_partner_to_self.transcript_updated.connect(self._on_partner_transcript)
        for worker in (self._worker_self_to_partner, self._worker_partner_to_self):
            worker.status_changed.connect(self._on_status_changed)
            worker.error_occurred.connect(self._on_worker_error)
            worker.start()

        self._session_log.ensure_started()
        self._running = True
        self.start_button.setText(tr("start_button_stop", lang))
        self.engine_combo.setEnabled(False)
        self.my_language_combo.setEnabled(False)
        self.their_language_combo.setEnabled(False)
        self.mic_combo.setEnabled(False)
        self.blackhole_combo.setEnabled(False)
        self.earphone_combo.setEnabled(False)
        self._set_status(STATUS_CONNECTING)

    def _stop_translation(self) -> None:
        for worker in (self._worker_self_to_partner, self._worker_partner_to_self):
            if worker is not None:
                worker.stop()
        for worker in (self._worker_self_to_partner, self._worker_partner_to_self):
            if worker is not None:
                worker.wait(3000)
        self._worker_self_to_partner = None
        self._worker_partner_to_self = None
        self._teardown_audio()

        self._running = False
        self.start_button.setText(tr("start_button_start", self._ui_language))
        self.engine_combo.setEnabled(True)
        self.my_language_combo.setEnabled(True)
        self.their_language_combo.setEnabled(True)
        self.mic_combo.setEnabled(True)
        self.blackhole_combo.setEnabled(True)
        self.earphone_combo.setEnabled(True)
        self._set_status("stopped_full")
        for meter in (
            self.meter_partner_raw,
            self.meter_partner_translated,
            self.meter_self_raw,
            self.meter_self_translated,
        ):
            meter.reset()
        # 字幕は「あとで読み返す記録」として、停止しても消さずに残す。
        # クリアは字幕エリアの「字幕をクリア」ボタンでユーザーが明示的に行う。

    def _teardown_audio(self) -> None:
        for stream in (
            self._mic_capture,
            self._blackhole_capture,
            self._partner_playback,
            self._earphone_playback,
        ):
            if stream is not None:
                try:
                    stream.stop()
                except Exception:  # noqa: BLE001
                    pass
        self._mic_capture = None
        self._blackhole_capture = None
        self._partner_playback = None
        self._earphone_playback = None

    @staticmethod
    def _level_cb(meter: LevelSlider):
        from canontalk.audio.resample import rms_level

        def _cb(samples) -> None:
            meter.set_level(rms_level(samples))

        return _cb

    def _on_status_changed(self, code: str) -> None:
        self._set_status(code)

    # ------------------------------------------------------------ captions
    def _on_self_transcript(self, input_text: str, output_text: str, is_final: bool) -> None:
        # 吹き出しの確定（is_final）は文の区切りを意味する重要な境界なので、
        # 間引きタイマーで潰されないよう即座に反映する。次の文の1文字目が
        # 同じ間引き区間に届いて上書きしてしまうと、確定前の吹き出しに
        # 続きの文が混ざって積み上がってしまうため。
        if is_final:
            self._pending_self_caption = None
            self._apply_caption(True, input_text, output_text, True)
        else:
            self._pending_self_caption = (input_text, output_text, False)

    def _on_partner_transcript(self, input_text: str, output_text: str, is_final: bool) -> None:
        if is_final:
            self._pending_partner_caption = None
            self._apply_caption(False, input_text, output_text, True)
        else:
            self._pending_partner_caption = (input_text, output_text, False)

    def _flush_captions(self) -> None:
        if self._pending_self_caption is not None:
            self._apply_caption(True, *self._pending_self_caption)
            self._pending_self_caption = None
        if self._pending_partner_caption is not None:
            self._apply_caption(False, *self._pending_partner_caption)
            self._pending_partner_caption = None

    def _reset_caption_placeholder(self) -> None:
        if self.caption_placeholder is not None:
            self.caption_placeholder.hide()
            self.caption_placeholder.deleteLater()
        self.caption_placeholder = QLabel(tr("caption_placeholder", self._ui_language))
        self.caption_placeholder.setObjectName("captionPlaceholder")
        self.caption_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.caption_list_layout.addWidget(self.caption_placeholder)

    # --- 表示モード / 言語フィルター -----------------------------------
    def _on_display_settings_changed(self, *_args) -> None:
        self._display_mode = self.display_mode_combo.currentData()
        self._display_language = self.display_language_combo.currentData()
        self._rebuild_captions()
        self._save_preferences()

    def _entry_display_texts(self, entry: dict) -> tuple[str, str]:
        """表示言語フィルターに応じて、そのエントリで表示すべき
        (主テキスト, 副テキスト) を返す。「両方」なら (認識, 翻訳) の組。
        単一言語モードなら、その言語のテキストだけを主テキストとして返す
        （副テキストは空文字＝表示しない）。
        """
        is_self = entry["is_self"]
        if self._display_language == DISPLAY_LANGUAGE_MINE:
            text = entry["input"] if is_self else entry["output"]
            return text, ""
        if self._display_language == DISPLAY_LANGUAGE_THEIRS:
            text = entry["output"] if is_self else entry["input"]
            return text, ""
        return entry["input"], entry["output"]

    def _speaker_label_html(self, is_self: bool) -> str:
        # 色（自分=青/相手=赤）だけに頼らず、話者を文字でも区別できるように
        # する（色覚特性への配慮。特にティッカー表示は左右の位置による
        # 区別がなく、左端の色付きボーダーだけが手がかりになってしまうため）。
        key = "speaker_self" if is_self else "speaker_partner"
        return html.escape(tr(key, self._ui_language))

    def _font_sizes(self) -> dict[str, int]:
        return CAPTION_FONT_SCALES.get(
            self._caption_font_scale, CAPTION_FONT_SCALES[DEFAULT_CAPTION_FONT_SCALE]
        )

    def _format_bubble_html(self, is_self: bool, primary: str, secondary: str) -> str:
        sizes = self._font_sizes()
        label_html = (
            f"<div style='font-size:{sizes['speaker']}px; font-weight:700; opacity:0.75; "
            f"letter-spacing:0.5px; margin-bottom:2px;'>{self._speaker_label_html(is_self)}</div>"
        )
        primary_html = html.escape(primary) or "…"
        if not secondary:
            return (
                label_html
                + f"<div style='font-size:{sizes['primary']}px; font-weight:600;'>{primary_html}</div>"
            )
        secondary_html = html.escape(secondary)
        return (
            label_html
            + f"<div style='font-size:{sizes['primary']}px; font-weight:600;'>{primary_html}</div>"
            + f"<div style='font-size:{sizes['secondary']}px; opacity:0.85; "
            f"margin-top:4px;'>{secondary_html}</div>"
        )

    def _format_ticker_html(self, is_self: bool, primary: str, secondary: str) -> str:
        sizes = self._font_sizes()
        label_html = (
            f"<span style='font-weight:700; font-size:{sizes['speaker']}px; opacity:0.6;'>"
            f"{self._speaker_label_html(is_self)}</span> "
        )
        primary_html = html.escape(primary) or "…"
        if not secondary:
            return label_html + f"<span style='font-size:{sizes['ticker']}px;'>{primary_html}</span>"
        secondary_html = html.escape(secondary)
        return (
            label_html
            + f"<span style='font-weight:600; font-size:{sizes['ticker']}px;'>{primary_html}</span>"
            + f"<span style='color:#8E8E93; font-size:{sizes['ticker']}px;'> → {secondary_html}</span>"
        )

    # --- 行ウィジェットの生成 --------------------------------------------
    def _make_bubble_row(self, is_self: bool) -> tuple[QWidget, QLabel]:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel()
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setObjectName("bubbleSelf" if is_self else "bubblePartner")
        label.setMaximumWidth(560)
        if is_self:
            layout.addStretch(1)
            layout.addWidget(label)
        else:
            layout.addWidget(label)
            layout.addStretch(1)
        return row, label

    def _make_ticker_row(self, is_self: bool) -> tuple[QWidget, QLabel]:
        # ティッカー行はレイアウト管理せず、ラベルを手動配置する。
        # これにより「ラベルの横位置だけをアニメーションさせ、折り返しは
        # 一切変えない」という、崩れない右からのスライドインを実現できる
        # （レイアウトに幅を持たせて動かす方式だと、動くたびに文字の折り返しが
        # 再計算されてガタつくため採用しなかった）。
        row = QWidget()
        row.setObjectName("tickerRowSelf" if is_self else "tickerRowPartner")
        label = QLabel(row)
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setObjectName("tickerLabelSelf" if is_self else "tickerLabelPartner")
        return row, label

    def _layout_ticker_label(self, row: QWidget, label: QLabel, animate: bool) -> None:
        available = row.width() - _TICKER_MARGIN_LEFT - _TICKER_MARGIN_RIGHT
        if available <= 0:
            # まだレイアウトパスが済んでおらず幅が確定していない。次のイベント
            # ループで再試行する（行がリストに追加された直後に一度だけ起こる）。
            QTimer.singleShot(0, lambda: self._layout_ticker_label(row, label, animate))
            return

        label.setFixedWidth(available)
        label.adjustSize()
        row.setFixedHeight(label.height() + _TICKER_MARGIN_TOP + _TICKER_MARGIN_BOTTOM)
        final_pos = QPoint(_TICKER_MARGIN_LEFT, _TICKER_MARGIN_TOP)

        if not animate:
            label.move(final_pos)
            return

        start_pos = QPoint(row.width(), _TICKER_MARGIN_TOP)
        label.move(start_pos)

        effect = QGraphicsOpacityEffect(row)
        row.setGraphicsEffect(effect)
        opacity_anim = QPropertyAnimation(effect, b"opacity", row)
        opacity_anim.setDuration(_TICKER_SLIDE_MS)
        opacity_anim.setStartValue(0.0)
        opacity_anim.setEndValue(1.0)
        opacity_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        slide_anim = QPropertyAnimation(label, b"pos", label)
        slide_anim.setDuration(_TICKER_SLIDE_MS)
        slide_anim.setStartValue(start_pos)
        slide_anim.setEndValue(final_pos)
        slide_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        # アニメーションオブジェクトがGCされて途中で止まらないよう、行に参照を保持させる。
        row.setProperty("_entry_animations", [opacity_anim, slide_anim])
        opacity_anim.start()
        slide_anim.start()

    def _create_entry_widget(self, entry: dict, animate: bool) -> QWidget:
        is_self = entry["is_self"]
        primary, secondary = self._entry_display_texts(entry)
        if self._display_mode == DISPLAY_MODE_TICKER:
            row, label = self._make_ticker_row(is_self)
            label.setText(self._format_ticker_html(is_self, primary, secondary))
            self._entry_widgets.append((row, label))
            QTimer.singleShot(0, lambda: self._layout_ticker_label(row, label, animate))
        else:
            row, label = self._make_bubble_row(is_self)
            label.setText(self._format_bubble_html(is_self, primary, secondary))
            self._entry_widgets.append((row, label))
        return row

    def _update_entry_widget(self, idx: int, entry: dict) -> None:
        if idx >= len(self._entry_widgets):
            return
        row, label = self._entry_widgets[idx]
        is_self = entry["is_self"]
        primary, secondary = self._entry_display_texts(entry)
        if self._display_mode == DISPLAY_MODE_TICKER:
            label.setText(self._format_ticker_html(is_self, primary, secondary))
            self._layout_ticker_label(row, label, animate=False)
        else:
            label.setText(self._format_bubble_html(is_self, primary, secondary))

    # --- エントリの追加・更新 --------------------------------------------
    def _apply_caption(self, is_self: bool, input_text: str, output_text: str, is_final: bool) -> None:
        open_idx = self._self_open_index if is_self else self._partner_open_index
        if open_idx is None:
            if not self._caption_entries and self.caption_placeholder is not None:
                self.caption_placeholder.setVisible(False)
            entry = {"is_self": is_self, "input": input_text, "output": output_text}
            self._caption_entries.append(entry)
            idx = len(self._caption_entries) - 1
            row = self._create_entry_widget(entry, animate=True)
            self.caption_list_layout.addWidget(row)
            if is_self:
                self._self_open_index = idx
            else:
                self._partner_open_index = idx
        else:
            idx = open_idx
            entry = self._caption_entries[idx]
            entry["input"] = input_text
            entry["output"] = output_text
            self._update_entry_widget(idx, entry)

        if is_final:
            if is_self:
                self._self_open_index = None
            else:
                self._partner_open_index = None
            speaker_key = "speaker_self" if is_self else "speaker_partner"
            self._session_log.append(
                tr(speaker_key, self._ui_language), entry["input"], entry["output"]
            )
        self._scroll_captions_to_bottom()

    def _scroll_captions_to_bottom(self) -> None:
        QTimer.singleShot(0, self._do_scroll_captions_to_bottom)

    def _do_scroll_captions_to_bottom(self) -> None:
        bar = self.caption_scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def _rebuild_captions(self) -> None:
        """表示モード/言語フィルターの変更時、生データから字幕欄を再描画する。"""
        while self.caption_list_layout.count():
            item = self.caption_list_layout.takeAt(0)
            self._delete_layout_item(item)
        self._entry_widgets = []
        self.caption_placeholder = None
        if not self._caption_entries:
            self._reset_caption_placeholder()
        else:
            for entry in self._caption_entries:
                row = self._create_entry_widget(entry, animate=False)
                self.caption_list_layout.addWidget(row)
        self._scroll_captions_to_bottom()

    def _clear_captions(self) -> None:
        self._caption_entries = []
        self._self_open_index = None
        self._partner_open_index = None
        self._pending_self_caption = None
        self._pending_partner_caption = None
        self._rebuild_captions()

    def _on_clear_captions_clicked(self) -> None:
        # 画面表示のみクリアする。保存済みの会話記録ファイルは削除しない。
        # 次に何か話されたときは、新しい会話として別ファイルに記録される。
        self._clear_captions()
        self._session_log.reset()

    @staticmethod
    def _delete_layout_item(item: QLayoutItem) -> None:
        widget = item.widget()
        if widget is not None:
            # deleteLater()は次のイベントループまで実際の破棄を遅延させるため、
            # 先にhide()しておかないと、削除待ちの古いウィジェットが一瞬
            # 画面に残ったまま描画されてしまう（新しいウィジェットと二重に見える）。
            widget.hide()
            widget.deleteLater()
            return
        layout: QLayout | None = item.layout()
        if layout is not None:
            while layout.count():
                MainWindow._delete_layout_item(layout.takeAt(0))
            layout.deleteLater()

    def _on_worker_error(self, message: str) -> None:
        self.status_label.setText(tr("status_error", self._ui_language, message=message))
        QMessageBox.critical(self, tr("translation_error_title", self._ui_language), message)
        if self._running:
            self._stop_translation()

    # -------------------------------------------------------------- resize
    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        if self._display_mode == DISPLAY_MODE_TICKER:
            self._resize_rebuild_timer.start(150)

    # -------------------------------------------------------------- close
    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        if self._running:
            self._stop_translation()
        event.accept()
