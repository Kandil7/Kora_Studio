<div align="center">

# عالم الكورة (ALAM EL KORA)

**كل كورة ليها حكاية — AI-assisted motion-comic production for Arabic football storyworld**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Proprietary-red?style=for-the-badge)](LICENSE)
[![Version](https://img.shields.io/badge/Version-2.0.0-green?style=for-the-badge)](https://github.com/kora-studio/kora-studio/releases)
[![Tests](https://img.shields.io/badge/Tests-1016%20passed-brightgreen?style=for-the-badge)](https://github.com/kora-studio/kora-studio)
[![Coverage](https://img.shields.io/badge/Coverage-90%25-brightgreen?style=for-the-badge)](https://github.com/kora-studio/kora-studio)
[![Code Style](https://img.shields.io/badge/Code%20Style-Ruff-000000?style=for-the-badge)](https://github.com/astral-sh/ruff)

---

**عالم الكورة** is an Arabic football storyworld IP — a complete AI-powered motion-comic production system for creating content with original characters, clubs, and tournaments. From script generation to final video rendering, everything runs locally on your machine.

[Quick Start](#quick-start) · [Features](#features) · [CLI Reference](#cli-reference) · [Architecture](#architecture) · [Development](#development)

---

</div>

## Features

<table>
<tr>
<td width="50%">

### Script Generation
AI-powered Arabic comedy scripts using Ollama LLMs. Generate hook, punchline, and scenes with cultural relevance.

### Text-to-Speech (Dual Engine)
- **edge-tts** — Free Arabic neural voices (ShakirNeural, SalmaNeural). SHA256 caching for fast re-runs.
- **NAMAA** — Voice cloning via Chatterbox Multilingual TTS (MIT). Character-specific voices from reference WAVs. Per-scene routing.

### Voice Bible
Map character IDs to voice reference audio files. Assembler auto-routes NAMAA for characters with references, edge-tts for others.

### Timeline Engine
JSON-based render timeline with video, audio, and subtitle tracks. Frame-accurate editing. `timeline.json` is the source of truth for rendering.

</td>
<td width="50%">

### Quality Control
16 automated QC rules checking file integrity, video/audio specs, subtitles, and brand guidelines.

### Video Assembly
Audio to MP4 via FFmpeg. NVENC GPU encoding support. Timeline compiler builds proper filter graphs (overlay, amix, transitions).

### World Bible
Full fictional universe for "Alam El Kora" — 6 universes, 20 clubs, 10 tournaments, 23 characters, coaches, media, stadiums.

### Trend Research
Automated trend discovery across 15+ platforms (YouTube, TikTok, Pinterest, Quora, Twitter, Reddit, GitHub, RSS). Generate episode briefs from trending topics. Zero API fees.

### Subtitles & Publishing
ASS/SRT subtitles with Arabic RTL support. Export for YouTube, TikTok, Instagram, Twitter, Facebook.

</td>
</tr>
</table>

## Quick Start

### 1. Install

```bash
pip install kora-studio
```

With NAMAA voice cloning (optional):

```bash
pip install "kora-studio[namaa]"
```

### 2. Check Prerequisites

```bash
kora install
```

### 3. Configure

```bash
kora config --set default_model=qwen3.5:9b
kora config --set default_tts_speaker=ar-EG-ShakirNeural
```

### 4. Run Diagnostics

```bash
kora doctor
```

### 5. Generate Episode

```bash
# Create a brief
cat > brief.md << 'EOF'
## Hook
هل تعلم أن الذكاء الاصطناعي يستطيع أن يطبخ لك؟

## Punchline
الذكاء الاصطناعي يمكنه أن يكون شيفك الشخصي!

## Characters
- كريم: شاب مصري مهتم بالتكنولوجيا
- سارة: عالمة ذكاء اصطناعي
EOF

# Assemble episode (script + TTS + timeline + QC)
kora episode assemble brief.md --episode-id ep001

# Render video (auto-detects timeline.json for filter graphs)
kora episode render ep001
```

### Dry Run

Preview the pipeline without executing anything:

```bash
kora episode assemble brief.md --episode-id ep001 --dry-run
kora episode render ep001 --dry-run
```

### GPU Rendering

```bash
kora episode render ep001 --gpu
```

## System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| **Python** | 3.12+ | 3.12 |
| **RAM** | 8 GB | 16 GB+ |
| **GPU** | None (CPU mode) | RTX 5000 16GB |
| **Disk** | 10 GB | 50 GB+ |
| **OS** | Windows/Linux/macOS | Windows 11 + WSL2 |

### Optional Components

| Component | Purpose | Required |
|-----------|---------|----------|
| **Ollama** | Script generation | Yes (for AI scripts) |
| **FFmpeg** | Video rendering | Yes (for video output) |
| **edge-tts** | Text-to-speech | Yes (for audio) |
| **chatterbox-tts** | NAMAA voice cloning | No (for character voices) |
| **ComfyUI** | Visual generation | No (for images/video) |

## Architecture

```
kora-studio/
├── kora/
│   ├── core/                    # Core modules (21 files)
│   │   ├── analytics.py         # Episode metrics
│   │   ├── assets.py            # Asset registry
│   │   ├── backup.py            # Backup/DR
│   │   ├── config.py            # KoraSettings
│   │   ├── contracts.py         # API schemas
│   │   ├── database.py          # SQLite persistence
│   │   ├── episode.py           # Episode aggregate
│   │   ├── errors.py            # ErrorCode + classify_exception
│   │   ├── hardware.py          # GPU/RAM detection
│   │   ├── installer.py         # KoraConfig (JSON-file, single source of truth)
│   │   ├── model_registry.py    # Model tracking
│   │   ├── retry.py             # Error recovery
│   │   ├── state_machine.py     # Episode states
│   │   ├── validator.py         # Provider health
│   │   ├── world_bible.py       # Alam El Kora world engine + Voice Bible
│   │   └── workflow_registry.py # Workflow tracking
│   ├── engines/                 # Processing engines (13 files)
│   │   ├── analytics.py         # Performance feedback loop
│   │   ├── batch.py             # Multi-episode queue
│   │   ├── character.py         # Character consistency
│   │   ├── compiler.py          # Timeline → FFmpeg filter graph
│   │   ├── publishing.py        # Platform export
│   │   ├── qc.py                # Quality control (16 rules)
│   │   ├── script.py            # Script generation
│   │   ├── subtitle.py          # ASS/SRT subtitles
│   │   ├── timeline.py          # Timeline engine
│   │   ├── tts.py               # TTS (edge-tts + NAMAA) + STT (QwenCleo)
│   │   ├── video.py             # Video assembly (NVENC support)
│   │   └── visual.py            # Image generation (ComfyUI)
│   ├── pipeline/                # Assembly pipeline
│   │   └── assembler.py         # Episode assembler (with voice routing)
│   ├── apps/api/                # FastAPI + WebSocket + dashboard
│   └── providers/               # Backend providers
│       ├── base.py              # Provider ABC
│       ├── comfyui.py           # ComfyUI provider
│       ├── namaa.py             # NAMAA-Egyptian-TTS provider (Chatterbox)
│       └── ollama.py            # Ollama provider
├── ALAM_EL_KORA/                # World Bible (24 dirs, 96 files)
├── brand/                       # Brand tokens, guidelines, governance
├── characters/                  # Character bibles (23 characters)
├── examples/                    # Example files
├── tests/                       # Test suite (910 tests, 53 files)
├── docs/                        # Documentation + tutorials
├── pyproject.toml               # Project configuration
└── README.md                    # This file
```

## Pipeline

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Brief     │────▶│   Script    │────▶│  Review     │
│  (Input)    │     │  (Ollama)   │     │ (Comedy)    │
└─────────────┘     └─────────────┘     └─────────────┘
                                                │
                                                ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Video     │◀────│  Compiler   │◀────│  Timeline   │
│  (FFmpeg)   │     │ (filter g.) │     │   (JSON)    │
└─────────────┘     └─────────────┘     └─────────────┘
                          │                     ▲
                          ▼                     │
                    ┌─────────────┐     ┌─────────────┐
                    │     QC      │     │    TTS      │
                    │ (16 rules)  │     │ ┌─────────┐ │
                    └─────────────┘     │ │edge-tts │ │
                                        │ │(default)│ │
                                        │ ├─────────┤ │
                                        │ │  NAMAA  │ │
                                        │ │(cloned) │ │
                                        │ └─────────┘ │
                                        └─────────────┘
```

**TTS routing:** Per-scene based on character voice references. Scenes with `voice_reference` WAVs use NAMAA (voice cloning); others use edge-tts (default).

**Rendering modes:**
- `timeline.json` exists → `TimelineCompiler` (proper filter graphs, overlay, amix)
- No timeline → `VideoAssembler` (simple audio concat fallback)

**Progress callbacks:** Both TTS and FFmpeg rendering emit real-time progress via callback hooks. CLI shows live progress bars.

## CLI Reference

### System Commands

| Command | Description |
|---------|-------------|
| `kora install` | Check system prerequisites |
| `kora config` | View/modify configuration |
| `kora doctor` | System diagnostics |
| `kora dashboard` | Overview of all components |
| `kora validate` | Provider health checks |
| `kora version` | Show version |

### Episode Commands

| Command | Description |
|---------|-------------|
| `kora episode assemble` | Script → TTS → Timeline → QC (with `--dry-run`) |
| `kora episode render` | Audio → MP4 (auto-detects timeline.json; `--gpu` for NVENC) |
| `kora episode status` | Check episode status |
| `kora episode subtitle` | Generate subtitles |

### Script Commands

| Command | Description |
|---------|-------------|
| `kora script generate` | Generate script from brief |
| `kora script review` | Review script comedy score |

### Visual Commands

| Command | Description |
|---------|-------------|
| `kora visual generate` | Generate image with ComfyUI |
| `kora visual workflow` | Run ComfyUI workflow |

### World Bible Commands

| Command | Description |
|---------|-------------|
| `kora world summary` | World overview |
| `kora world clubs` | List all clubs |
| `kora world characters` | List all characters |
| `kora world tournaments` | List tournaments |
| `kora world coaches` | List coaches |
| `kora world media` | List media entities |
| `kora world stadiums` | List stadiums |
| `kora world map` | Universe tree |
| `kora world pipeline` | Content engine flow |

### Registry Commands

| Command | Description |
|---------|-------------|
| `kora model list` | List registered models |
| `kora model add` | Add model to registry |
| `kora workflow list` | List registered workflows |
| `kora workflow add` | Add workflow to registry |
| `kora kory show` | Show character bible |
| `kora kory validate` | Validate character bible |
| `kora asset list` | List assets |

### QC Commands

| Command | Description |
|---------|-------------|
| `kora qc check` | Run QC checks on output |
| `kora qc rules` | List all QC rules |

### Timeline Commands

| Command | Description |
|---------|-------------|
| `kora timeline show` | Show timeline structure |
| `kora timeline validate` | Validate timeline |

### Analytics Commands

| Command | Description |
|---------|-------------|
| `kora analytics` | Episode metrics & production analytics |

## Configuration

Kora Studio stores configuration in `kora.json` (single source of truth):

```json
{
  "ollama_url": "http://localhost:11434",
  "comfyui_url": "http://localhost:8188",
  "default_model": "qwen3.5:9b",
  "default_tts_speaker": "ar-EG-ShakirNeural",
  "default_fps": 30,
  "default_resolution": [1920, 1080],
  "output_dir": "projects/.kora/outputs",
  "backup_dir": "projects/.kora/backups",
  "database_path": "projects/.kora/kora.db"
}
```

### Configuration Options

| Key | Default | Description |
|-----|---------|-------------|
| `ollama_url` | `http://localhost:11434` | Ollama API endpoint |
| `comfyui_url` | `http://localhost:8188` | ComfyUI API endpoint |
| `default_model` | `qwen3.5:9b` | Default LLM model |
| `default_tts_speaker` | `ar-EG-ShakirNeural` | Default TTS voice |
| `default_fps` | `30` | Video frame rate |
| `default_resolution` | `[1920, 1080]` | Video resolution |
| `output_dir` | `projects/.kora/outputs` | Output directory |
| `backup_dir` | `projects/.kora/backups` | Backup directory |
| `database_path` | `projects/.kora/kora.db` | SQLite database path |

Engines (`OllamaScriptEngine`, `ComfyUIVisualEngine`) read defaults from `KoraConfig` when no explicit parameters are provided.

## Providers

### Ollama (Required)

Local LLM inference for script generation.

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull model
ollama pull qwen3.5:9b

# Start service
ollama serve
```

### edge-tts (Required)

Arabic text-to-speech via Microsoft Edge.

```bash
pip install edge-tts

# List voices
edge-tts --list-voices | grep ar-EG
```

**TTS caching:** Audio is cached by SHA256 hash of voice+text in `projects/.kora/tts-cache/`. Re-runs skip synthesis for cached segments.

### NAMAA-Egyptian-TTS (Optional)

Voice cloning for character-specific voices via Chatterbox Multilingual TTS.

```bash
# Install NAMAA support
pip install "kora-studio[namaa]"

# Place voice reference WAVs (10-30s of clean Egyptian Arabic)
mkdir -p projects/.kora/voices
cp my-recordings/kory.wav projects/.kora/voices/kory.wav
```

**How it works:** The assembler routes TTS per-scene. Scenes whose first character has a voice reference WAV in `projects/.kora/voices/` are synthesized via NAMAA (voice cloning). Others use edge-tts (default).

**VRAM:** ~3 GB on GPU. Fits RTX 5000 16GB with Ollama sequentially (~8.5 GB total).

**Documentation:** [NAMAA Integration Guide](docs/NAMAA-INTEGRATION.md) · [Voice Bible Guide](docs/VOICE-BIBLE.md)

### ComfyUI (Optional)

Visual generation with FLUX.1 FP8.

```bash
# Install ComfyUI
git clone https://github.com/comfyanonymous/ComfyUI.git
cd ComfyUI
pip install -r requirements.txt

# Download FLUX.1 dev FP8 (~13GB)
# Place in ComfyUI/models/checkpoints/

# Start ComfyUI
python main.py --listen 0.0.0.0 --port 8188
```

## Development

### Setup

```bash
# Clone repository
git clone https://github.com/kora-studio/kora-studio.git
cd kora-studio

# Install in development mode (uv recommended)
uv pip install -e ".[dev]"

# Run tests
pytest

# Run linter
ruff check kora/ tests/

# Fix lint issues
ruff check kora/ tests/ --fix
```

### Testing

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/unit/test_golden_episode.py

# Run with coverage
pytest --cov=kora

# Run with verbose output
pytest -v
```

**Test speed:** All 910 tests complete in ~3 minutes. Assembler tests run in 0.3s (mocked Ollama).

### Code Style

Kora Studio uses Ruff for linting and formatting:

```bash
# Check for issues
ruff check kora/ tests/

# Fix issues
ruff check kora/ tests/ --fix

# Format code
ruff format kora/ tests/
```

## Git Workflow

```
main (release-only)
 └── develop (integration)
      ├── feature/* (features)
      ├── fix/* (bug fixes)
      └── release/* (release prep)
```

### Branch Naming

- `feature/v1.0-feature-name` — New features
- `fix/issue-description` — Bug fixes
- `release/v1.0.0` — Release preparation

### Commits

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add new feature
fix: fix bug
docs: update documentation
style: formatting changes
refactor: code refactoring
test: add tests
chore: maintenance tasks
```

## Statistics

| Metric | Value |
|--------|-------|
| **Version** | 1.1.0 |
| **CLI Commands** | 31+ |
| **Core Modules** | 21 |
| **Engine Modules** | 13 |
| **Test Files** | 53 |
| **Total Tests** | 910 |
| **Coverage** | 90.21% |
| **Test Runtime** | ~3 min |
| **Documentation** | 47 files |

## Roadmap

### v1.1 (Current)
- [x] TTS caching (SHA256 hash)
- [x] NVENC GPU encoding
- [x] Progress callbacks (TTS + FFmpeg)
- [x] Timeline compiler integration
- [x] Dry-run mode
- [x] World Bible (Alam El Kora)
- [x] Brand system (tokens, guidelines, governance)
- [x] NAMAA voice cloning (Chatterbox Multilingual)
- [x] Voice Bible (character → voice reference mapping)
- [x] Per-scene TTS routing (NAMAA / edge-tts)
- [x] QwenCleo ASR (Egyptian Arabic speech-to-text)
- [x] 910 tests, 90%+ coverage
- [x] Golden Episode acceptance test (3/3 consecutive runs)

### v2.0 (Next)
- [ ] YouTube/TikTok OAuth upload
- [ ] Interactive episode wizard
- [ ] Notion/Perplexity integrations
- [ ] Cloud deployment (Vast.ai)

## Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Support

- **Documentation:** [docs/](docs/)
- **Issues:** [GitHub Issues](https://github.com/kora-studio/kora-studio/issues)
- **Discussions:** [GitHub Discussions](https://github.com/kora-studio/kora-studio/discussions)

## License

This project is proprietary software. See [LICENSE](LICENSE) for details.

---

<div align="center">

**Built with for Kora Comedy**

[![GitHub](https://img.shields.io/badge/GitHub-100000?style=for-the-badge&logo=github&logoColor=white)](https://github.com/kora-studio/kora-studio)

</div>
