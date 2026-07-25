# CLAUDE.md

CanonTalk（カノントーク）— PySide6製のリアルタイム双方向・音声同時通訳アプリ。

## プロジェクトのコンセプト

世界中どこにいても、どんな言語を話していても、自分の考えや気持ちを臆せず放ち、
対等な立場で人と人とがつながり、仲良くなれるように、という願いを込めたアプリ。
言葉の壁のせいで届けられなかった声が、このアプリを通じて世界中に届く未来を目指す。
子供からシニア、ビジネスマンまで誰でも迷わず使えるシンプルさを最優先する。

## 絶対に守るべきルール

### 1. 仮想環境（.venv）を必ず維持すること
- 依存関係のインストール・実行は必ずこのプロジェクト直下の `.venv` を使う。
  ```bash
  source .venv/bin/activate
  python main.py
  ```
- グローバル環境（system Python, `brew install python-xxx` 等）へのインストールは禁止。
- 新しい依存を追加したら `requirements.txt` を更新する。
- `.venv` を削除・再作成する場合は必ず `.python-version`（3.12系）に合わせて作り直すこと。

### 2. PySide6は動的リンク構成を守ること
- PySide6は **pipの公式wheel** からインストールする（このリポジトリでは
  `.venv` 内に `pip install PySide6` 済み）。wheelにはQtの共有ライブラリ
  （`.dylib`/Frameworks）が動的リンクの形で同梱されている。
- **Homebrewやconda等、別経路のQt（`brew install qt`, `conda install pyqt` 等）を
  同じ環境に混在させないこと。** Qtバージョンの異なる動的ライブラリが衝突し、
  `Symbol not found` やクラッシュの原因になる。
- Qtライブラリを静的リンク（static build）に差し替えない。PySide6は公式に
  静的リンク構成をサポートしておらず、ライセンス（LGPL動的リンク前提）の面でも
  動的リンクを維持する必要がある。
- 将来 PyInstaller 等でパッケージング（配布用ビルド）する場合は、
  `--onedir`（Qt Frameworksをディレクトリごと動的リンクのまま同梱）を使うこと。
  `--onefile` + UPX圧縮など、Qt Frameworksの動的ロードを壊す構成は禁止。

## アーキテクチャ概要

```
main.py                        # エントリポイント
canontalk/
  config.py                    # APIキー（keyring優先）と非機密設定
                                # （~/.canontalk/preferences.json）の保存/読込
  session_log.py               # 会話記録をローカルファイル
                                # （~/.canontalk/transcripts/）へ保存
  audio/
    devices.py                 # sounddeviceによるMacオーディオデバイス列挙
    capture.py                 # マイク/BlackHole入力 → PCM16キュー
                                # （サンプルレートはエンジンごとに可変）
    playback.py                # 翻訳後音声 → 指定デバイス再生
                                # （サンプルレートはエンジンごとに可変）
    resample.py                # 簡易リニア補間リサンプル + レベル(RMS)計算
  translate/
    base.py                    # BaseTranslatorWorker: エンジン共通の
                                # 基底QThreadワーカー（文単位の字幕確定ロジック等）
    google_live.py              # Gemini 3.5 Live Translate（BaseTranslatorWorkerのサブクラス）
    openai_realtime.py          # OpenAI gpt-realtime-translate（BaseTranslatorWorkerのサブクラス）
    registry.py                  # 利用可能な翻訳エンジンの一覧
    languages.py                  # 各エンジンが対応する言語一覧（BCP-47コード、日英表示名）
  ui/
    main_window.py             # メインウィンドウ（白基調フラットデザイン、字幕が主役）
    level_slider.py             # 小型レベルメーター（iPhone音量バー風）
    strings.py                  # UIクローム（ボタン・ラベル等）の表示言語テーブル
                                 # （日本語/英語。翻訳先言語とは別軸）
tests/                          # pytestによる単体テスト（UI/実際の通信は対象外）
  conftest.py                    # QCoreApplicationの共有フィクスチャ
  test_base_translator.py        # 句読点確定ロジック・自動再接続ロジック
  test_devices.py                # デバイス名サニタイズの回帰テスト
  test_languages.py, test_strings.py
```

テスト実行: `source .venv/bin/activate && python -m pytest tests/ -v`

### 通訳の流れ（双方向）

自分の言語・相手の言語は設定ダイアログで任意に選べる（日本語⇄英語固定ではない。
デフォルトは自分=日本語・相手=英語）。

- 自分のマイク（自分の言語）→ `BaseTranslatorWorker(target=相手の言語)` → 相手の音声(BlackHole)へ再生
  （BlackHoleを通話アプリのマイク入力に設定しておくことで相手に届く）
- 相手の音声(BlackHole)（相手の言語）→ `BaseTranslatorWorker(target=自分の言語)` → 自分のイヤホンへ再生

各方向は独立した `BaseTranslatorWorker`（`translate/base.py`）のサブクラスの
QThreadインスタンスが担当する。翻訳エンジンは `translate/registry.py` に
登録されており、UIのEngine Selectionで切替可能:

- `translate/google_live.py`: Gemini 3.5 Live Translate
  （`gemini-3.5-live-translate-preview`）。Google公式SDK（`google-genai`）の
  `client.aio.live.connect` 経由でWebSocket接続。入力音声16kHz/出力音声24kHz、
  16-bit PCM mono little-endian。70以上の言語（BCP-47コード、`translate/languages.py`）に対応。
- `translate/openai_realtime.py`: OpenAI gpt-realtime-translate。
  `websockets`ライブラリで`wss://api.openai.com/v1/realtime/translations`へ
  直接WebSocket接続。入出力とも24kHz PCM16。出力言語は13言語に限定される
  （入力は70以上の言語を自動検出）。

新しいエンジンを追加する場合は `BaseTranslatorWorker` を継承し、
`translate/registry.py` の `ENGINES` に1行追加するだけでよい。

### レベルメーターの対応

UI上のラベルは短縮表示（相手の声/相手翻訳/自分の声/自分翻訳）。
翻訳後音声メーター（相手翻訳・自分翻訳）は、TTS（音声読み上げ）が
オンの時だけ表示される。

| メーター | 内容 | 音声ソース |
|---|---|---|
| 相手の声 | BlackHoleからの入力音量 | `AudioCapture`（BlackHole） |
| 相手翻訳 | イヤホン再生音量（相手の発言 → 自分の言語） | `AudioPlayback`（イヤホン） |
| 自分の声 | マイク入力音量 | `AudioCapture`（マイク） |
| 自分翻訳 | BlackHoleへの出力音量（自分の発言 → 相手の言語） | `AudioPlayback`（BlackHole） |

## 既知の制約 / TODO
- 詳細な進捗・未着手タスクは `PLAN.md` を参照。
- マイク/BlackHoleが16kHz・24kHzを直接サポートしない場合は
  `resample.py` の簡易リニア補間にフォールバックする（音質は簡易的）。
