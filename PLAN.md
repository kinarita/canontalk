# PLAN.md — CanonTalk 開発計画

## ステータス: マルチエンジン・リアルタイム字幕UIへ刷新済み・実機での動作確認待ち

アプリの主軸を「音声通訳」から「超高速・高精度リアルタイム字幕」に据え直し、
翻訳エンジンをGoogle/OpenAIから選べるマルチエンジン構成にリファクタリング済み
（2026-07-24）。音声読み上げ（TTS）はオン/オフ可能なオプション機能になった。

## 完了

- [x] プロジェクト構成（`canontalk/` パッケージ、`.venv` セットアップ）
- [x] `.venv` へ依存ライブラリをインストール（PySide6, google-genai, websockets, sounddevice, numpy, keyring）
- [x] Google/OpenAI 両APIキーの保存・読込（macOSキーチェーン経由、`config.py`）
- [x] オーディオデバイス検出（`audio/devices.py`、BlackHole自動検出）
- [x] マイク/BlackHole音声キャプチャ・翻訳後音声再生をエンジンごとのサンプルレートに
      対応（`audio/capture.py`, `audio/playback.py` の `target_rate`/`source_rate` 引数）
- [x] 翻訳エンジンの共通基底クラス `translate/base.py`（`BaseTranslatorWorker`）を
      定義し、`translate/google_live.py`（Gemini 3.5 Live Translate）と
      `translate/openai_realtime.py`（OpenAI gpt-realtime-translate）をサブクラス化。
      `translate/registry.py` に一覧登録（新エンジン追加はサブクラス実装＋1行登録で済む）
- [x] Gemini側: サーバー側VAD（発話区間検出）のチューニング、文字起こし
      （input/output transcription）の取得
- [x] OpenAI側: `wss://api.openai.com/v1/realtime/translations` への接続を
      実際のAPIキーで疎通確認済み（無効キーで正しい認証エラーを受信）。
      ただし**ターン境界の扱い（`session.closed`イベントの正確な意味）は
      有効なAPIキーでの実接続テストができておらず未検証**（ドキュメント記載に
      基づく「骨組み」実装）
- [x] 白基調フラットデザインのメインウィンドウ（`ui/main_window.py`）
  - Engine Selectionプルダウン（エンジンに応じてAPIキー欄を自動切替）
  - 音声読み上げ（TTS）オン/オフスイッチ（オフでも字幕は流れ続ける）
  - チャット形式のリアルタイム字幕エリア（自分=右寄せ青、相手=左寄せ赤、
    大きめフォント・高コントラストの吹き出し、自動スクロール）
  - 表示モード切替（バブル表示／ティッカー表示）と表示言語フィルター
    （両方／自分の言語のみ／相手の言語のみ。ラベルは選択中の言語ペアに
    応じて動的に生成される）。字幕の生データ（`_caption_entries`）を
    単一の情報源とし、モード・言語を切り替えても再描画されるだけで内容は保持される
  - Gemini側VADのturn_completeを待たず、文末の句読点で字幕の区切りを
    確定させる仕組み（`translate/base.py`）により、会話が続いても
    1つの字幕行に文が積み上がらないようにした
  - ティッカー表示の新規行は、右からスライドインして静止する
    ワンショットの入場アニメーション付き（常時流れ続けるティッカーではなく、
    アクセシビリティ配慮から一度だけ動いて止まる方式を採用）
- [x] 4本の縦型レベルメーター（`ui/level_slider.py`、変更なしで維持）
- [x] エントリポイント `main.py`
- [x] UI情報構造の再編（2026-07-24）: 字幕を主役に、設定類を脇役に
  - Engine Selection・APIキー・オーディオデバイスを設定ダイアログ
    （歯車ではなく「設定」ボタン）に集約。メイン画面には現在の設定の
    要約（エンジン名・マイク名）と設定ボタンだけを残し、字幕エリアを
    画面の大半に拡大
  - エンジン・デバイス・TTS・モニター・表示モード/言語を
    `~/.canontalk/preferences.json` に保存し、次回起動時に復元
    （`config.save_preferences`/`load_preferences`、APIキーとは別ファイル）
  - 翻訳後音声メーター（②④）はTTSオンの時だけ表示。生声メーター（①③）は
    マイク/BlackHoleの入力確認に使えるため常時表示
  - 字幕は「通訳を停止」しても消えなくなった（`_clear_captions()`を
    停止処理から分離し、字幕エリアの「字幕をクリア」ボタンでのみ実行）
  - 会話記録を`~/.canontalk/transcripts/`にタイムスタンプ付きテキストで
    自動保存（`session_log.py`）。停止/再開をまたいで同じ会話は同じ
    ファイルに追記し、「字幕をクリア」を押すと次の会話は新しいファイルになる。
    ローカル保存のみでクラウド送信はしない
  - コントロールバーをさらに圧縮（2026-07-24）: メーターを半分の高さ
    （`LevelSlider(min_height=100)`）にして左に詰めて配置し、右側に
    「①エンジン/マイクの要約+設定ボタン」「②TTS/モニター」
    「③字幕の言語フィルター/表示モード/クリア」の3行を積んだクラスタを
    配置。ヘッダーから字幕エリアの直前までを1枚のカードに収め、
    残りの縦スペースはすべて字幕エリアに割り当てた
  - 副次的に見つけたバグ修正: レイアウトから外したウィジェットは
    `deleteLater()`だけだと実際の破棄が次のイベントループまで遅延し、
    その間に描画されると古いウィジェットが一瞬二重に見えることがあった。
    削除前に`hide()`するよう`_delete_layout_item`/`_reset_caption_placeholder`
    を修正
  - スタイルシートの`QWidget`一括背景色ルールが、カード内の個別ウィジェット
    （メーター・ラベル等）に白背景を強制し、カードの薄いグレーに対して
    浮いて見える問題を修正（背景色指定をQMainWindow/QDialogのみに限定）
- [x] 多言語対応（2026-07-24）: 「自分=日本語・相手=英語」固定を解消
  - `translate/languages.py`を新設。Gemini（70+言語、公式ドキュメントから
    全78件を確認）とOpenAI（13言語、出力側のみ限定）それぞれの対応言語一覧
    （BCP-47コード＋日本語表示名）を保持
  - 設定ダイアログに「言語設定」カードを追加し、「自分の言語」「相手の言語」を
    任意に選べるように。エンジン切替時は選択中の言語がそのエンジンで使えない
    場合のみ自動でフォールバックする
  - `target_language_code`のハードコード（"en"/"ja"固定）を解消し、選択した
    言語ペアがそのまま両方向の`BaseTranslatorWorker`へ渡るように
  - 表示言語フィルターのラベル（旧: 日本語+English等）と設定要約表示を、
    選択中の言語ペアに応じて動的に生成するよう変更
  - ワーカーの内部名を`_worker_ja_to_en`/`_worker_en_to_ja`から
    `_worker_self_to_partner`/`_worker_partner_to_self`へリネーム
    （JA/EN固定を前提にした命名の解消）
  - 実機確認: Gemini側でen/fr/ko/thの4言語への接続を確認済み（初回のfr接続が
    タイムアウトしたのはネットワークタイミングの偶発事象で、言語固有の
    問題ではないことを再テストで確認）
- [x] UI表示言語（日本語/英語）の切り替え（2026-07-24）: 「翻訳先言語」とは
      別軸で、アプリ自体のクローム（ボタン・ラベル・メッセージ）の表示言語を
      設定ダイアログの一番上「表示言語」から切り替えられるようにした
  - `ui/strings.py`を新設。`tr(key, language, **kwargs)`と全UI文言（約50件）
    の日英対訳テーブル
  - `translate/base.py`にステータスコード定数（`STATUS_CONNECTING`等）を追加し、
    `google_live.py`/`openai_realtime.py`がstatus_changedで直接日本語文字列を
    emitしていたのをコード化。UI側で`tr(f"status_{code}", ...)`に変換する
    （エンジン層がUI言語を意識しなくて済むように分離）
  - `translate/languages.py`の言語名一覧を`(code, ja_name, en_name)`に拡張
    （`language_options()`/`language_name(code, ui_language)`）。「自分の言語」
    「相手の言語」ドロップダウンの表記もUI表示言語に連動する
  - `MainWindow`に`_tr_widget()`（ウィジェット生成時に文言キーを登録）と
    `_apply_ui_language()`（登録済みウィジェット一括再翻訳＋実行状態に応じた
    動的文言の個別更新）の仕組みを導入。ウィンドウの再構築なしに、その場で
    全文言を切り替えられる
  - `ui_language`を`preferences.json`に保存し次回起動時に復元
- [x] 設定ダイアログのプルダウン文字はみ出し修正（2026-07-24）
  - 原因は2つあった。(1) `QComboBox`のデフォルトの`SizeAdjustPolicy`
    （`AdjustToContentsOnFirstShow`）が、プレースホルダー表示時や
    非同期にデバイス/言語一覧を流し込む前の初回表示サイズに固定されて
    しまい、後から入る長い文言が閉じたボックス・ポップアップの両方で
    見切れる問題。`AdjustToContents`への変更と、実際のテキスト幅を
    `QFontMetrics`で測って`combo.view()`の最小幅を明示的に広げる
    `_widen_combo_popup()`を、設定ダイアログの全プルダウン
    （表示言語・エンジン選択・自分/相手の言語・マイク/BlackHole/
    イヤホン）に適用
  - (2) 一部のBluetoothオーディオデバイス（例: 「Pebble V3」）は、
    `sounddevice`（PortAudio）が返すデバイス名に制御文字（`\r\n`）が
    混入しており、コンボボックスが改行として解釈して文字が縦方向に
    欠けて見える問題。`audio/devices.py`の`refresh_devices()`で
    印字可能文字のみを残すようにフィルタして解消（幅の問題ではなく
    データの問題だったため、UI側の修正だけでは直らなかった）
- [x] 自動再接続・OpenAIエンジンの実機検証（2026-07-24）
  - `translate/base.py`に再接続ロジックを実装。`BaseTranslatorWorker`の
    `_run_session()`（サブクラス実装）がユーザーの停止操作以外の理由
    （WebSocket切断・サーバーエラー等）で終了した場合、`_run_with_reconnect()`
    がバックオフ（1/2/4/8/15秒）を挟んで自動的に再接続する。20秒以上
    安定して接続できていた場合は次に切れたときのために試行回数をリセット
    し、5回使い切ってもなお失敗する場合のみ`error_occurred`を出して諦める。
    新ステータスコード`STATUS_RECONNECTING`をUIに追加
    （`status_reconnecting`: 「接続が切れました。再接続中...」）
  - `google_live.py`/`openai_realtime.py`の重複していた「送受信タスクと
    停止シグナルを競走させる」定型コードを`base.py`の
    `_race_send_recv_stop()`に共通化。以前はこの部分で送受信タスクが例外を
    出しても握りつぶされ、接続が切れても何のエラーも出さずに黙って
    「停止」状態になる潜在バグがあったが、この共通化で例外が
    `_run_with_reconnect()`まで正しく伝播するようになった
  - 疑似的な切断を注入するテストで、(a)数回失敗後に成功するケースは
    エラーを出さずに再接続すること、(b)バックオフを使い切るケースは
    `error_occurred`を1回だけ出して停止すること、(c)接続が健全なままの
    通常の停止操作はエラーなく`stopped`で終わることを確認済み
  - **OpenAIエンジンを有効なAPIキーで実接続確認**。判明した事実:
    (1) `session.update`で`audio.input.transcription`を明示的に指定しないと
    `session.input_transcript.delta`が一切送られてこず、「自分の発言（原文）」
    側の字幕が常に空になる実バグを発見・修正
    （`{"transcription": {"model": "gpt-realtime-whisper"}}`を追加、
    `session.updated`の応答で反映されたことを確認済み）。
    (2) `session.closed`はクライアントが`session.close`を送って
    セッションを明示的に終了させたときの応答であり、ターンごとに送られてくる
    ものではないと判明（ドキュメント確認）。(3) ターン/発話の区切りを示す
    明示的な完了イベントはドキュメント上存在せず、句読点ベースの確定判定
    （`_should_commit_sentence`）が唯一の区切り手段であることを確認
    （既存の実装方針のままで問題ないと判明）
- [x] 字幕の文区切り判定を多言語に拡張（2026-07-24）
  - `translate/base.py`の`_SENTENCE_END_RE`に、対応言語一覧に含まれる
    スクリプトのうち独自の文末記号を持つもの（デーヴァナーガリー ।॥、
    アラビア語 ؟、アルメニア語 ։、ミャンマー語 ၊။、クメール語 ។、
    アムハラ語 ።）を追加。タイ語・ラオ語のように文末記号の慣習を持たない
    言語は引き続き長さの安全弁にフォールバックする（意図通り）
- [x] OpenAIエンジン: 停止操作時のgraceful close（2026-07-24）
  - 停止操作時に`{"type": "session.close"}`を送信し、サーバーが
    最後まで出す翻訳出力（`session.output_audio.delta`等）を最大3秒だけ
    待ってから接続を閉じるように変更（`_graceful_close`/
    `_drain_until_closed`）。実接続で正常終了することを確認済み。
    予期せぬ切断（ユーザーの停止操作ではない）の場合はこの処理を経由せず、
    そのまま自動再接続ロジックに委ねる
- [x] 自動テストスイートを整備（2026-07-24）
  - `pytest`を`requirements.txt`に追加（`.venv`にインストール済み）。
    `tests/`配下に18件の単体テストを作成し全て通過:
    `test_base_translator.py`（句読点確定ロジック・自動再接続ロジック）、
    `test_devices.py`（デバイス名の制御文字サニタイズの回帰テスト）、
    `test_languages.py`、`test_strings.py`。実行は
    `source .venv/bin/activate && python -m pytest tests/ -v`
  - UI（PySide6ウィジェット・実際の音声/ネットワーク）を含む結合テストは
    対象外（スクリーンショットによる手動確認で代替する既存の運用を継続）
- [x] 初回起動オンボーディングとAPIキー取得導線（2026-07-24）
  - 初回起動時（`preferences.json`に`onboarding_completed`が無いとき）に、
    準備すべき3ステップ（APIキー取得→設定画面で保存→デバイス選択）を
    案内するウェルカムダイアログを1回だけ表示。「設定を開く」button で
    そのまま設定ダイアログへ誘導できる
  - 設定ダイアログのGoogle/OpenAI APIキー欄に「APIキーの取得方法 ↗」
    リンクを追加（それぞれの公式キー管理ページを開く）
  - BlackHoleが検出できないとき、オーディオデバイス欄に赤字で警告と
    公式インストールページへのリンクを表示するように変更
    （`_make_help_link`/`blackhole_warning_label`）
- [x] 会話ログ保存の開示とON/OFF切り替え（2026-07-24）
  - これまで無条件・無開示だった会話ログの自動保存
    （`~/.canontalk/transcripts/`、相手の発言も含む）について、設定
    ダイアログに「会話ログ」カードを新設し、保存内容を明記した上でON/OFF
    トグル可能にした（デフォルトはON=既存動作を維持）。「保存フォルダを
    開く」ボタンでFinderから直接、記録内容を確認・削除できるようにした
    （アプリ内に専用の閲覧/削除UIは作らず、OS標準のFinderに委ねる設計）
  - 暗号化は未実装（FileVaultによるディスク全体暗号化が前提の一般的な
    macOS環境では優先度が低いと判断。パスフレーズ管理の複雑さとのトレード
    オフとして見送った）
- [x] 字幕吹き出しの色以外の視覚的区別（2026-07-24）
  - 自分=青／相手=赤の色分けのみに依存しないよう、バブル表示・ティッカー
    表示どちらにも「自分」「相手」ラベルをテキストで追加
    （色覚特性への配慮。ティッカー表示は左右の位置による区別がなく、
    左端の色付きボーダーだけが手がかりだったため優先度が高いと判断）
  - `_apply_ui_language()`に`_rebuild_captions()`呼び出しを追加し、
    UI表示言語を切り替えても既存の字幕エントリの話者ラベルが追従するように
- [x] コンボボックスの矢印アイコンをフラットなシェブロンに変更（2026-07-24）
  - OS標準の立体的な矢印ボタン（レトロな見た目）をQSSで消し、
    `canontalk/ui/assets/chevron_down.svg`（最小限の下向きシェブロン）に
    差し替えた。QSSの`border-triangle`ハック（width/height:0+片側だけ色付き
    border）は、ブラウザCSSと違いQtでは三角形として描画されず矩形のまま
    になる既知の制限があると実機確認で判明したため、画像ファイルを使う
    方式に切り替えた（`QComboBox::down-arrow { image: url(...) }`）。
    ポップアップリスト（`QComboBox QAbstractItemView`）側の見た目も
    合わせて角丸・枠線ありのフラットなスタイルに整えた
- [x] 字幕の文字サイズを選べるように（2026-07-24）
  - 「子供からシニアまで誰でも」というコンセプト上、字幕が固定サイズ
    だと読みにくいユーザーがいるという指摘を受けて対応。設定ダイアログに
    「字幕の文字サイズ」カード（標準/大きめ/最大の3段階）を追加。
    `CAPTION_FONT_SCALES`にプリセットを定義し、"standard"は変更前の
    既存サイズと完全に一致させて後方互換を保っている。バブル・ティッカー
    両方の表示に反映され、`caption_font_scale`として`preferences.json`に
    永続化される
- [x] ヘッダーの行間・通訳スタートボタンのピル化（2026-07-25）
  - タイトル「CanonTalk」とサブタイトルの行間が狭すぎたのを、
    `header.setSpacing(2)`→`6`に変更して解消
  - 通訳スタートボタンが期待通りのピル型（完全な半円の角丸）にならない
    問題を調査。原因は`QPushButton`の`border-radius`（QSS）が、
    `QMainWindow`の子孫ウィジェットに対しては描画時に無視される、
    Qt/PySide6側の実機確認済みの制限だった（`QDialog`や素の`QWidget`の
    子では正常に効く。ネイティブスタイル/Fusionスタイルの両方、
    `WA_StyledBackground`、`setUnifiedTitleAndToolBarOnMac(False)`、
    ボタン自身への直接指定、いずれを試しても解消せず、原因はQMainWindow
    自体の描画パスにあると判明）。QSSでは解決できないため、
    `PillButton`（`QPushButton`のサブクラス）を新設し、`paintEvent`で
    `QPainter.drawRoundedRect`により角丸背景とテキストを自前描画する
    方式に変更。`start_button`をこのクラスに置き換えた
  - 調査の過程で、`QWidget.grab()`によるスクリーンショットが実際の
    見た目（角丸の有無）を正しく再現しないことも判明（特に子孫ウィジェットの
    描画で顕著）。以後、レイアウト崩れ以外の「描画そのもの」の検証は
    `grab()`ではなくmacOSの`screencapture`コマンドで実ウィンドウを
    撮影して確認する方針にする
- [x] クロスプラットフォーム対応可否の調査（2026-07-25）
  - macOS以外（Windows/Linux）で動くかという質問に対して調査。結論:
    PySide6・`sounddevice`（PortAudio）・`keyring`はいずれも
    クロスプラットフォーム対応のライブラリのため、コードの大部分は
    移植可能。唯一の本当の壁は`BlackHole`自体がmacOS専用である点
    （Windowsの同等品はVB-CABLE/VoiceMeeter、Linuxは多くの場合
    PipeWire/PulseAudioの標準ループバック機能で代替可能でドライバ
    すら不要なことが多い）
  - `_populate_devices()`のデバイス一覧は「BlackHole」という名前で
    フィルタしているわけではなく、OSが認識している全デバイスを
    そのまま列挙しているだけと判明。`guess_blackhole()`は初期選択の
    便利機能に過ぎないため、VB-CABLE等を導入し手動選択すれば動く
    可能性は高いが、実機（Windows/Linux）での動作確認は未実施
  - この結論をREADME.md/README.ja.mdの「Platform support / 対応
    プラットフォームについて」節に反映済み
  - 配布パッケージングの文脈で「Electron」の名前が挙がったが、
    ElectronはJavaScript/Web技術向けのフレームワークでPython製アプリ
    には適用できないと確認。Python側の実質的な等価物はPyInstaller
    （既に[[CLAUDE.md]]で採用方針が決まっている）またはBriefcase
    （BeeWareプロジェクト。Mac/Windows/Linux向けにOSネイティブな
    インストーラー形式を出力でき、将来Windows/Linux対応を本気で
    進める場合はPyInstallerより筋が良い可能性がある）。ただし現時点
    ではパッケージング自体に着手しない方針（オープンソース＋自己
    使用という既存の方針を優先）であることを確認し、着手は見送った
- [x] プロジェクトコンセプトの見直し（2026-07-25）
  - 「日本人が...」という主語と「大砲（Canon）」の種明かしを明示していた
    コンセプト文を、特定の国籍・民族に紐づかない普遍的な表現に書き換え。
    「世界中どこにいても、どんな言語を話していても、対等につながり、
    仲良くなれるように」という願いを主旨とし、Canonの意味（大砲）は
    あえて明言せず伏せる方針に変更（[[CLAUDE.md]]のみ変更。README等には
    元々この表現がなかったため対象外）
- [x] バージョニングの導入（2026-07-25）
  - セマンティックバージョニング（`MAJOR.MINOR.PATCH`）を採用し、
    `canontalk/__init__.py`に`__version__ = "0.1.0"`を定義（TTSが
    実験的・Windows/Linux未検証という現状を踏まえ、0.x系からスタート）
  - 設定ダイアログの左下（閉じるボタンの対角）に`v0.1.0`を控えめに表示
    （`QLabel#versionLabel`）。ユーザーからのフィードバック時に
    バージョンを確認できるようにするため
  - GitHub上にも`v0.1.0`タグ・Releaseとして反映

## 未着手 / 実機確認が必要

- [ ] OpenAIエンジン: 実際の発話ではなく無音（1秒間のゼロ埋めPCM）を送った
      実接続テストで、`session.output_audio.delta`として約0.5秒分の音声が
      返ってきたことを確認済み（2026-07-24の実接続テストで発覚）。無音や
      会話の間（ま）でも音声を生成する可能性があり、実際の発話を使った
      長時間テストで実際の会話中にどう振る舞うか確認が必要
- [ ] レベルメーターは元々ミキサー（音量調整）を意図していたが、現状は
      ドラッグ操作のできない受動的な表示のみ（`ui/level_slider.py`）。
      UIレビューで指摘済み・優先度は低いとユーザー了承済み
- [ ] 実際のGoogle APIキーでの長時間疎通確認（自動再接続の実装は完了。
      実際に数十分〜数時間のセッションで安定するかは未確認）
- [ ] BlackHoleを実際に使った通話アプリ（Zoom/Meet等）とのルーティング確認
      （BlackHoleをマイク入力に設定した状態での相互音声確認）
- [ ] マイク/BlackHole/イヤホンが各エンジンの要求するサンプルレートを直接
      サポートしない環境でのリサンプリング品質の確認（現状は簡易リニア補間）
- [ ] Windows/Linux対応（優先度低、需要が出てから検討）。着手する場合の
      作業内容: (a) `guess_blackhole()`相当のデバイス自動検出をOSごとに
      汎用化（Windows: VB-CABLE/VoiceMeeter、Linux: PipeWire/PulseAudio
      ループバック）、(b) UIラベルの「BlackHole」固定表記を解消、
      (c) 配布パッケージングにPyInstallerではなくBriefcase
      （OSネイティブなインストーラーを出力できる）を検討、
      (d) 実機での動作確認（sounddevice/PortAudioのWASAPI/ALSA/
      PulseAudioバックエンドでの挙動は未検証）
- [ ] アプリアイコン・配布パッケージング（PyInstaller `--onedir`。[[CLAUDE.md]]の
      動的リンクルールに従うこと）。`.venv`構築・APIキー取得・BlackHole
      インストールなど、現状は開発者向けのセットアップ手順が残っており、
      「誰でも迷わず使える」の完全な実現にはこの配布パッケージングが必要。
      ただしAPIキー取得・BlackHoleインストールはパッケージングしても
      解消されない前提の手間であるため、投資対効果は限定的
  - ユーザーはApple Developer Programに登録済み（2026-07-24確認）。
    署名・公証（Notarization）にかかる金銭的コストの壁は既に無いため、
    着手する際は最初から署名・公証済みの`.app`（Developer ID Application証明書
    + `xcrun notarytool`での公証 + `stapler staple`）を目指してよい
    （未登録なら無署名`.app`＋「右クリックで開く」案内から段階的に、という
    判断だったが、登録済みという前提でその制約は外れた）
  - 2026-07-24時点ではユーザーの意向により着手を保留。再開時は
    (a) 証明書が「Developer ID Application」であることの確認、
    (b) Notarization用の認証情報（App用パスワード or App Store Connect
    APIキー）の準備、(c) マイクアクセス用`NSMicrophoneUsageDescription`を
    Info.plistに追加、(d) Qt Frameworks等Apple非署名バイナリのHardened
    Runtime対応、が必要になる見込み
- [ ] 誤操作防止のUIポリッシュ（ボタンの二重クリック防止等）
- [ ] 会話ログの暗号化（現状はFileVaultなどディスク単位の暗号化に依存。
      アプリ側でのパスフレーズ保護は優先度低として見送り中）

## 設計上の判断メモ

- BlackHoleデバイスは「相手の生声の入力」と「自分の翻訳後音声(相手の言語)の出力」の
  両方に同じデバイスを兼用している（3つのドロップダウンという要件を満たすため）。
  BlackHoleは仮想オーディオドライバのため、同一デバイスへの同時input/output
  ストリームは問題なく動作する想定。
- 4本のスライダーはユーザーが操作するボリュームつまみではなく、リアルタイムの
  音量を表示する「レベルメーター」として実装（iPhoneの音量バーの見た目を踏襲）。
- Googleエンジンのモデル名は `gemini-3.5-live-translate-preview` を採用
  （2026年7月時点でGoogle AI Studio上で公開プレビュー提供中のLive Translateモデル）。
- OpenAIエンジンのモデル名は `gpt-realtime-translate`。入出力とも24kHz PCM16固定
  （Google側は入力16kHz/出力24kHz）のため、`AudioCapture`/`AudioPlayback` は
  エンジンごとに異なるサンプルレートを受け取れるよう引数化してある。
- 字幕は認識・翻訳のテキストデルタが高頻度で届くため、UIへの反映は220ms間隔で
  間引いている（`MainWindow._flush_captions`）。音声再生のタイミングには影響しない。

## テストカバレッジ調査メモ

fountain経由でのタスク実行フロー（worktree起動・ログ配信・コストダッシュボード
反映）を初めて確認するための調査タスクとして、README.md・CLAUDE.md・PLAN.mdと
既存テスト4本（`tests/test_base_translator.py`, `test_devices.py`,
`test_languages.py`, `test_strings.py`、計18件）を、`canontalk/`配下の実装
（特に`translate/`・`audio/`・`ui/`）と突き合わせた記録。コード変更は行っていない。

テストはこのタスク用worktreeに`.venv`が存在しなかったため、メインチェックアウト
（`/Users/ten/canontalk/.venv`）のPythonをこのworktreeの`tests/`に向けて実行し、
18件全てPASSを確認した（`.venv`の追加インストール・再構築は行わず、既存環境を
そのまま利用）。

### 既存テストの対象
- `test_base_translator.py`: `BaseTranslatorWorker`の文区切り確定ロジック
  （`_emit_transcript`/`_should_commit_sentence`）と自動再接続ロジック
  （`_run_with_reconnect`/`_race_send_recv_stop`）
- `test_devices.py`: `audio/devices.py`のデバイス名サニタイズ・BlackHole/
  既定マイク/既定出力の推測ロジック
- `test_languages.py`: `translate/languages.py`の言語名解決・言語一覧の整形
- `test_strings.py`: `ui/strings.py`の`tr()`のフォールバック挙動

### テストが薄い/存在しない箇所

1. **`canontalk/audio/resample.py`（テストなし）** — `resample_int16`・
   `rms_level`は外部依存のない純粋な数値関数（numpy計算のみ）で、
   モック不要のまま最もテストしやすい部類にもかかわらず1件もテストがない。
2. **`canontalk/config.py`（テストなし）** — `save_api_key`/`load_api_key`/
   `save_preferences`/`load_preferences`が未テスト。`keyring`をモックする
   か、フォールバックパス（`_FALLBACK_DIR`/`_PREFS_FILE`）を`monkeypatch`で
   `tmp_path`に差し替えれば容易にテスト可能（keyring利用不可時の
   フォールバック分岐や、prefs JSONが壊れている場合に空dictへフォール
   バックする挙動などが未検証）。
3. **`canontalk/session_log.py`（テストなし）** — `SessionLog`はファイルI/O
   のみに依存する小さいクラスで、`tmp_path`を使えば`ensure_started()`の
   遅延ファイル生成、`enabled=False`時の無処理、`reset()`後に新しい
   会話ファイルへ切り替わる挙動などが容易にテストできる状態だが未着手。
4. **`canontalk/translate/openai_realtime.py`（`_handle_event`等が未テスト）**
   — `_parse_event`/`_handle_event`は実際のWebSocket接続なしに、イベント
   dictを直接渡すだけでテストできる純粋ロジック（`session.output_audio.delta`
   → `_emit_audio`呼び出し、`session.closed`→`True`を返し`_mark_turn_complete`
   を呼ぶ、`error`イベント→`error_occurred`をemit、等）。PLAN.md本文にも
   「自分の発言側の字幕が常に空になる実バグ」等、過去に実接続で発覚した
   不具合の記録があり回帰しやすい箇所だが、単体テストでは押さえられていない。
5. **`canontalk/translate/google_live.py`（`_receiver`が未テスト）** —
   `session.receive()`を疑似的なasyncジェネレータに差し替えれば、
   `input_transcription`/`output_transcription`の取り出しや
   `turn_complete`時の`_mark_turn_complete()`呼び出しをテストできるが未着手。
6. **`canontalk/audio/capture.py`・`playback.py`（テストなし）** —
   `sounddevice`のストリームに依存するため実機なしでの検証はハードルが
   あるが、`AudioPlayback._callback`のプリバッファ/ジッターバッファ判定・
   キュー枯渇時のフェードイン/フェードアウト処理・`AudioCapture._callback`
   のリサンプリング分岐は、`sd.InputStream`/`OutputStream`をモックして
   コールバックを直接呼び出せばロジック単体としてテスト可能な作り。
7. **`canontalk/ui/level_slider.py`（テストなし）** — `LevelSlider.set_level`
   のクランプ（0.0〜1.0）や`_animate`の減衰計算は描画（`paintEvent`）を
   伴わずにテストできるが未着手。
8. **`canontalk/ui/main_window.py`（テストなし、1740行）** — CLAUDE.md/
   PLAN.mdの既存方針どおり、UIウィジェット・実際の音声/ネットワークを
   伴う結合テストは意図的に対象外（スクリーンショットによる手動確認で
   代替）であり、この方針自体は妥当と考えられる。ただしこのファイルには
   `_entry_display_texts`/`_speaker_label_html`/`_format_bubble_html`/
   `_format_ticker_html`/`_font_sizes`（`CAPTION_FONT_SCALES`参照）のような、
   描画を伴わない文字列整形寄りのロジックも`MainWindow`のメソッドとして
   埋め込まれている。これらは`QApplication`上で`MainWindow`をインスタンス化
   すればテスト可能なはずだが、現状1件も対象になっていない
   （モジュール直下の独立関数が存在せず、全てクラスメソッドという構造も
   テストしにくさの一因）。
9. **`canontalk/ui/strings.py`（部分的）** — `tr()`のフォールバック挙動は
   4件テスト済みだが、`_STRINGS`内の全キーについて日本語・英語両方の
   訳文が揃っているか（片方だけ登録漏れがないか）を横断的に検証する
   網羅的テストはない。
10. **`canontalk/audio/devices.py`（部分的）** — `refresh_devices`・
    `guess_blackhole`・`guess_default_mic`・`guess_default_output`は
    テスト済みだが、単純なフィルタである`list_input_devices`/
    `list_output_devices`は直接のテスト対象になっていない（優先度は低い）。

### 所感
現状のテストは「過去に実機デバッグで見つかった回帰しやすいロジック」
（文区切り確定・自動再接続・デバイス名サニタイズ・多言語/多言語UI文言）
を狙い撃ちして書かれており、その意図は一貫している。一方で、同程度に
外部依存なくテストできるはずの`resample.py`・`config.py`・
`session_log.py`・`openai_realtime.py`の`_handle_event`のようなロジックが
手つかずのまま残っており、次にテストを追加するならこのあたりが
費用対効果の高い候補になりそうである。
