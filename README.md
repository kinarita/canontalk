# CanonTalk

**Ultra-fast, bidirectional real-time captions for macOS.** Speak in your language, see (and optionally hear) it translated live — and see your conversation partner's reply the same way.

*[日本語版はこちら / Japanese README](README.ja.md)*

![CanonTalk screenshot](docs/screenshot.png)

> Personal, hobby-scale project. No warranty — use at your own risk.

## What this actually is (read this first)

CanonTalk's core, well-tested strength is **real-time bidirectional captioning**: two independent translation streams running at once — your speech translated for your conversation partner, and their speech translated back for you — rendered as fast, readable captions.

**Voice output (text-to-speech) is a basic, secondary feature, not a polished one.** It works, but it hasn't received nearly the same attention as the captioning pipeline. If you're looking for a mature "AI simultaneous interpreter that speaks for you," this isn't there yet — think of it as an experimental bonus on top of a solid captioning tool.

## Features

- Real-time bidirectional captions (bubble view or ticker view)
- Two swappable translation engines: Google Gemini 3.5 Live Translate and OpenAI gpt-realtime-translate
- Any-to-any language pairs — not locked to a fixed language pair
- Automatic reconnection with backoff if a translation session drops
- UI chrome available in English and Japanese (independent from the languages being translated)
- Optional local conversation log (opt-out any time, nothing leaves your Mac unless you enable it)
- Adjustable caption text size

## Requirements

1. **macOS** (Apple Silicon or Intel)
2. **Python 3.12**
3. **[BlackHole](https://existential.audio/blackhole/)** — a free virtual audio driver. CanonTalk uses it to capture your conversation partner's voice from a call app, and to feed your translated speech back into that call app as a "microphone" input. Install it from the official page linked above.
4. **An API key** for at least one translation engine:
   - **Google Gemini** — get a key at [Google AI Studio](https://ai.google.dev/gemini-api/docs/api-key). There's a no-credit-card-required free tier for some models, but whether the specific Live Translate (preview) model CanonTalk uses is covered can change — check at signup.
   - **OpenAI** — get a key at [platform.openai.com](https://platform.openai.com/api-keys). New accounts no longer get free trial credits, so you'll need to add a payment method. As a rough reference, the Realtime API tends to cost on the order of a few cents per minute of conversation (varies with usage).

## Platform support

**Only tested on macOS.** That said, most of the codebase isn't macOS-specific — PySide6, `sounddevice`/PortAudio, and `keyring` are all cross-platform, so a port isn't a rewrite.

The one real wall is [BlackHole](https://existential.audio/blackhole/) itself, which is macOS-only. Windows has equivalents (VB-CABLE, VoiceMeeter) and Linux typically doesn't need a third-party driver at all (PipeWire/PulseAudio loopback is built in). Since CanonTalk's device dropdowns list whatever your OS reports rather than filtering to devices named "BlackHole," installing one of those and picking it manually would likely work — but this is untested, the UI labels still say "BlackHole" specifically, and the auto-detect convenience feature only recognizes that name. If someone wants to send a PR generalizing this, I'll take a look when I get a chance — no promises on turnaround, this is a hobby project.

## Setup

```bash
git clone <this repository's URL>
cd canontalk

# Create a dedicated virtual environment (don't install into your global Python)
python3.12 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run
python main.py
```

On first launch, a short welcome dialog walks you through what to set up. "Open Settings" takes you straight to entering your API key and choosing audio devices.

## Usage

1. Open **Settings** (top right)
2. Pick a translation engine and paste in its API key
3. Choose your language and your conversation partner's language
4. Select your microphone, BlackHole, and earphone devices
5. Set BlackHole as the microphone input in your call app (Zoom, Meet, etc.)
6. Click **Start Interpreting**

## Privacy

- By default, recognized/translated text is saved locally to `~/.canontalk/transcripts/` on your Mac (this includes your conversation partner's speech). You can turn this off in Settings → Conversation Log.
- API keys are stored in the macOS Keychain (via `keyring`), never in the repo or in plain preference files.
- Audio and text are sent to whichever translation engine you've selected (Google or OpenAI); their respective privacy policies apply.

## Development

```bash
source .venv/bin/activate
python -m pytest tests/ -v
```

See `CLAUDE.md` for architecture notes and `PLAN.md` for current status and known limitations.

## License

[MIT License](LICENSE)
