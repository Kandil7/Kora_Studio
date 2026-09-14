# Kora Studio

Local-first AI-assisted production OS for Kora Comedy.

## Features

- **Script Generation** — AI-powered Arabic comedy scripts via Ollama
- **TTS** — Arabic text-to-speech via edge-tts
- **Timeline** — JSON-based render timeline
- **QC** — 14 quality control rules
- **Video Assembly** — Audio to MP4 via FFmpeg
- **Analytics** — Episode metrics tracking
- **Backup** — Database backup and restore

## Quick Start

```bash
# Install
pip install kora-studio

# Check prerequisites
kora install

# Configure
kora config --set default_model=qwen3.5:9b

# Run diagnostics
kora doctor

# Generate episode
kora episode assemble brief.md --episode-id ep001

# Render video
kora episode render ep001
```

## Requirements

- Python >= 3.11
- FFmpeg (for video rendering)
- Ollama (for script generation)
- edge-tts (for text-to-speech)

## Configuration

Kora Studio stores configuration in `kora.json`:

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

## CLI Commands

| Command | Description |
|---------|-------------|
| `kora install` | Check system prerequisites |
| `kora config` | View/modify configuration |
| `kora doctor` | System diagnostics |
| `kora dashboard` | Overview of all components |
| `kora validate` | Provider health checks |
| `kora episode assemble` | Script → TTS → Timeline |
| `kora episode render` | Audio → MP4 video |
| `kora episode status` | Check episode status |
| `kora model list` | List registered models |
| `kora workflow list` | List registered workflows |
| `kora kory show` | Show character bible |
| `kora asset list` | List assets |
| `kora script generate` | Generate script |
| `kora script review` | Review script |
| `kora timeline show` | Show timeline |
| `kora qc check` | Run QC checks |
| `kora version` | Show version |

## Development

```bash
# Clone repository
git clone https://github.com/kora-studio/kora-studio.git
cd kora-studio

# Install in development mode
pip install -e ".[dev]"

# Run tests
pytest

# Run linter
ruff check kora/ tests/
```

## License

Proprietary - Kora Studio
