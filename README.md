# Nero Translate

A lightweight Windows text-selection translator. Select text anywhere, press a hotkey, and get translations in a floating popup — powered by local llama.cpp.

[Features](#features) · [Quick Start](#quick-start) · [Configuration](#configuration) · [Switching Models](#switching-models) · [How It Works](#how-it-works) · [Project Structure](#project-structure) · [中文](README_CN.md)

## Features

- **Global hotkey** — works in any application (browser, IDE, PDF, chat, etc.)
- **Local AI** — no internet required, runs llama.cpp offline
- **Auto-start server** — launches llama-server automatically on startup
- **Floating popup** — borderless, always-on-top, never steals focus, auto-closes
- **Streaming output** — see translations appear token by token
- **System tray** — runs quietly in the background

## Tech Stack

| Area | Stack |
|------|-------|
| Language | Python 3.11+ |
| GUI | PySide6 (Qt) |
| System API | pywin32 |
| AI Engine | llama.cpp (OpenAI-compatible server) |
| HTTP Client | httpx |
| Package Manager | uv |

## Quick Start

### 1. Clone & Install

```bash
git clone git@github.com:04qaq/NeroTranslate.git
cd NeroTranslate
uv sync
```

### 2. Add llama.cpp & Model

Place the llama.cpp distribution in `llama/` and your GGUF model in `models/`:

```
NeroTranslate/
├── llama/
│   └── llama-server.exe
├── models/
│   └── your-model.gguf
```

Default paths point to `llama/llama-server.exe` and `models/Hy-MT2-1.8B-Q4_K_M.gguf`. You can change these in the config file.

### 3. Run

```bash
uv run python app.py
```

The app auto-starts llama-server — no manual setup needed.

### 4. Translate

1. Select text in any application
2. Press `` Ctrl + ` ``
3. Translation appears near your cursor, auto-closes after 5 seconds

## Configuration

Config file: `%APPDATA%/NeroTranslate/config.json` (auto-generated on first run)

```json
{
  "hotkey": "Ctrl+`",
  "auto_close_ms": 5000,
  "translation_enabled": true,
  "ai_endpoint": "http://127.0.0.1:8080/v1",
  "ai_model": "Hy-MT2-1.8B",
  "ai_temperature": 0.3,
  "ai_max_tokens": 2048,
  "llama_server_path": "llama/llama-server.exe",
  "llama_model_path": "models/Hy-MT2-1.8B-Q4_K_M.gguf",
  "llama_port": 8080,
  "llama_host": "127.0.0.1",
  "llama_ngl": 99,
  "llama_context_size": 4096
}
```

| Field | Description |
|-------|-------------|
| `hotkey` | Global hotkey (format: `Ctrl+Shift+T`) |
| `auto_close_ms` | Popup auto-close delay (ms) |
| `translation_enabled` | Enable/disable translation |
| `ai_temperature` | Sampling temperature (0.1–0.3 for translation) |
| `llama_server_path` | Path to `llama-server.exe` (relative to project root, or absolute) |
| `llama_model_path` | Path to `.gguf` model file (relative or absolute) |
| `llama_port` | HTTP server port |
| `llama_ngl` | GPU layers to offload (99 = all layers) |
| `llama_context_size` | Context window size |

### Switching Models

Drop a `.gguf` file into `models/`, then update `config.json`:

```json
"llama_model_path": "models/another-model.gguf",
"ai_model": "model-internal-name"
```

Restart the app after changing config.

## How It Works

```
Select text → Ctrl+` → Capture via Ctrl+C → AI engine
  → llama.cpp server (HTTP streaming) → Popup shows tokens in real-time
  → Auto-close after 5s (hover to pause)
```

## Project Structure

```
NeroTranslate/
├── app.py                     # Entry point
├── pyproject.toml             # Project metadata
├── llama/                     # llama.cpp binaries (not tracked)
├── models/                    # GGUF models (not tracked)
├── config/
│   └── settings.py            # Config schema & persistence
├── core/
│   ├── hotkey.py              # Global hotkey
│   ├── clipboard.py           # Clipboard capture & restore
│   ├── router.py              # Text routing
│   ├── state_manager.py       # State machine
│   ├── debounce.py            # Anti-spam cooldown
│   ├── focus_guard.py         # Foreground window
│   ├── llama_server.py        # llama.cpp process manager
│   └── translation_worker.py  # Background thread worker
├── ui/
│   ├── popup_window.py        # Floating popup
│   └── system_tray.py         # System tray
├── engines/
│   ├── ai_client.py           # OpenAI-compatible HTTP client
│   └── local_dict.py          # Local dictionary
└── utils/
    ├── text_utils.py          # Text utilities
    └── logger.py              # Logging
```

## Roadmap

- [x] Global hotkey + clipboard capture + popup
- [x] AI translation via llama.cpp (auto-start server)
- [x] Streaming token display
- [x] System tray
- [ ] Local dictionary (ECDICT-SQLITE)
- [ ] Settings UI
- [ ] Auto-start with Windows
- [ ] OCR / screenshot translation

## License

MIT

---

<sub>README in other languages: [中文](README_CN.md)</sub>
