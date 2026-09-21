<div align="center">

<!-- BRAND HEADER -->

# 🏟️ عالم الكورة (ALAM EL KORA)

### **كل كورة ليها حكاية**

**AI-Assisted Motion-Comic Production for Arabic Football Storyworld**

<br/>

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Proprietary-0B1F3A?style=for-the-badge)](LICENSE)
[![Version](https://img.shields.io/badge/Version-2.4.0-C99A2E?style=for-the-badge)](https://github.com/kora-studio/kora-studio/releases)
[![Tests](https://img.shields.io/badge/Tests-1458%20Passed-1F6B4F?style=for-the-badge)](https://github.com/kora-studio/kora-studio)
[![Coverage](https://img.shields.io/badge/Coverage-90%25-1F6B4F?style=for-the-badge)](https://github.com/kora-studio/kora-studio)
[![Code Style](https://img.shields.io/badge/Code%20Style-Ruff-0B1F3A?style=for-the-badge)](https://github.com/astral-sh/ruff)

<br/>

**عالم الكورة** is an Arabic football **storyworld IP** — not a comedy channel, not a news source.
It's a **fictional universe** with original characters, clubs, and tournaments that produces
content from real football trends while building long-term audience loyalty.

[Quick Start](#-quick-start) · [Features](#-features) · [CLI Reference](#-cli-reference) · [World Bible](#-world-bible) · [Architecture](#-architecture) · [Development](#-development)

---

</div>

## 📖 Table of Contents

- [What Is This?](#-what-is-this)
- [Features](#-features)
- [Quick Start](#-quick-start)
- [System Requirements](#-system-requirements)
- [CLI Reference](#-cli-reference)
- [World Bible](#-world-bible)
- [Characters](#-characters)
- [Clubs](#-clubs)
- [Season 1: وعد أوروبا](#-season-1-وعد-أوروبا)
- [Architecture](#-architecture)
- [Pipeline](#-pipeline)
- [Configuration](#-configuration)
- [Providers](#-providers)
- [Development](#-development)
- [Roadmap](#-roadmap)
- [License](#-license)

---

## 🎯 What Is This?

<table>
<tr>
<td width="60%">

### عالم الكورة is NOT:
- ❌ A football news channel
- ❌ A meme page
- ❌ A real-player biography channel
- ❌ A single YouTube show

### عالم الكورة IS:
- ✅ A **storyworld IP** with original characters
- ✅ A **fictional universe** with 4 launch clubs
- ✅ An **AI-powered production system** for motion comics
- ✅ A **content engine** that converts trends into story
- ✅ A **scalable brand** for products, licensing, and community

</td>
<td width="40%">

### Brand Identity

| Field | Value |
|---|---|
| **Name (AR)** | عالم الكورة |
| **Name (EN)** | ALAM EL KORA |
| **Tagline** | كل كورة ليها حكاية |
| **Type** | Storyworld IP |
| **Production** | Motion Comics |
| **Launch Characters** | 4 |
| **Launch Clubs** | 4 |
| **Launch Universes** | 2 |

</td>
</tr>
</table>

---

## ✨ Features

<table>
<tr>
<td width="50%">

### 🎬 Script Generation
AI-powered Arabic scripts using Ollama LLMs.
Generate hook, punchline, and scenes with
cultural relevance and comedy timing.

### 🎙️ Text-to-Speech (Dual Engine)
- **edge-tts** — Free Arabic neural voices (primary, works now)
- **NAMAA** — Voice cloning via Chatterbox TTS (requires torch==2.6.0)
- Auto-fallback: NAMAA → edge-tts when torch version incompatible
- Per-scene routing based on character voice references
- SHA256 caching for fast re-runs

### 🎭 Voice Bible
Map character IDs to voice reference WAVs.
Assembler auto-routes NAMAA for characters
with references, edge-tts for others.

### 📊 Timeline Engine
JSON-based render timeline with video, audio,
and subtitle tracks. Frame-accurate editing.

### 🎯 Canon System
Story continuity enforcement with conflict detection.
Tracks character state, timeline, prevents inconsistencies.

### 🔍 Script QC 9-Criteria
9-criteria script review (hook, voice, density,
clarity, canon, originality, cultural safety,
production, ending). Score table with threshold.

</td>
<td width="50%">

### ✅ Quality Control
16 automated QC rules checking file integrity,
video/audio specs, subtitles, and brand guidelines.

### 🎥 Video Generation (Wan 2.2)
Generate videos via ComfyUI + Wan 2.2 Ti2V model.
Text-to-video and image-to-video on RTX 5000 16GB.

### 🖼️ Visual Generation (ComfyUI)
Generate character images, thumbnails, and
visual assets via ComfyUI + Animagine XL 4.0
(stylized 2D motion comic style). FLUX.1 available
for photorealistic needs.

### 📈 Trend Research
Automated trend discovery across 15+ platforms.
Generate episode briefs from trending topics.
Zero API fees.

### 🌍 World Bible
Full fictional universe — 4 launch clubs,
4 launch characters, 2 universes, canon tracker.

### 🎬 Shot-List Generator
Scripts → production shots with visual method
assignment. ComfyUI prompt generation per shot.

### 🗣️ Lip-Sync Pipeline
Dialogue-to-TTS planning with voice direction maps.
Emotion-based speed/pitch control.

### 📊 Analytics & Content
Comment clustering, sentiment analysis, content
multiplier for 9 formats across 5 platforms.

</td>
</tr>
</table>

---

## 🚀 Quick Start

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

### 5. Generate Content

```bash
# Generate a video clip
kora video generate "Egyptian man cooking in kitchen" -o scene1.mp4

# Generate an image
kora visual generate --character hamza --output hamza.png

# Search trends
kora trends search "Egyptian football" --platforms youtube,tiktok

# Assemble a full episode
kora episode assemble brief.md --episode-id ep001
```

### 6. Explore the World

```bash
# See the world overview
kora world summary

# List all characters
kora world characters

# List all clubs
kora world clubs

# Show a specific character
kora world character hamza

# Show a specific club
kora world club nile_fc
```

---

## 💻 System Requirements

<table>
<tr>
<td width="50%">

### Minimum

| Component | Spec |
|---|---|
| **Python** | 3.12+ |
| **RAM** | 8 GB |
| **GPU** | None (CPU mode) |
| **Disk** | 10 GB |
| **OS** | Windows/Linux/macOS |

</td>
<td width="50%">

### Recommended

| Component | Spec |
|---|---|
| **Python** | 3.12 |
| **RAM** | 16 GB+ |
| **GPU** | RTX 5000 16GB |
| **Disk** | 50 GB+ |
| **OS** | Windows 11 + WSL2 |

</td>
</tr>
</table>

### Optional Components

| Component | Purpose | Required |
|---|---|---|
| **Ollama** | Script generation | Yes (for AI scripts) |
| **FFmpeg** | Video rendering | Yes (for video output) |
| **edge-tts** | Text-to-speech | Yes (for audio) |
| **chatterbox-tts** | NAMAA voice cloning | No (for character voices) |
| **ComfyUI** | Visual/video generation | No (for images/video) |
| **Wan 2.2** | Video generation | No (for AI video) |

---

## 🖥️ CLI Reference

### System Commands

| Command | Description |
|---|---|
| `kora install` | Check system prerequisites |
| `kora config` | View/modify configuration |
| `kora doctor` | System diagnostics |
| `kora dashboard` | Overview of all components |
| `kora validate` | Provider health checks |
| `kora version` | Show version |
| `kora serve` | Start the API server |

### Episode Commands

| Command | Description |
|---|---|
| `kora episode assemble` | Script → TTS → Timeline → QC |
| `kora episode render` | Audio → MP4 (auto-detects timeline.json) |
| `kora episode status` | Check episode status |
| `kora episode subtitle` | Generate subtitles |
| `kora episode publish` | Export for publishing platforms |

### Video Commands

| Command | Description |
|---|---|
| `kora video generate` | Generate video from text prompt (Wan 2.2) |
| `kora video batch` | Batch generate videos from file |
| `kora video health` | Check video generation health |

### Visual Commands

| Command | Description |
|---|---|
| `kora visual generate` | Generate image with ComfyUI |
| `kora visual workflow` | Run ComfyUI workflow |

### Script Commands

| Command | Description |
|---|---|
| `kora script generate` | Generate script from brief |
| `kora script review` | Review script comedy score |

### World Bible Commands

| Command | Description |
|---|---|
| `kora world summary` | World overview |
| `kora world clubs` | List all clubs |
| `kora world club CLUB_ID` | Show club details |
| `kora world characters` | List all characters |
| `kora world character CHAR_ID` | Show character details |
| `kora world tournaments` | List tournaments |
| `kora world coaches` | List coaches |
| `kora world media` | List media entities |
| `kora world stadiums` | List stadiums |
| `kora world map` | Universe tree |
| `kora world pipeline` | Content engine flow |

### Trend Research Commands

| Command | Description |
|---|---|
| `kora trends search QUERY` | Search trends across platforms |
| `kora trends analyze QUERY` | Search and analyze trends |
| `kora trends brief TOPIC` | Generate episode brief from topic |
| `kora trends doctor` | Check trend research status |

### Registry Commands

| Command | Description |
|---|---|
| `kora model list` | List registered models |
| `kora model status MODEL_ID` | Show model status |
| `kora workflow list` | List registered workflows |
| `kora workflow status WORKFLOW_ID` | Show workflow status |
| `kora character list` | List registered characters |
| `kora asset list` | List assets |

### QC & Analytics Commands

| Command | Description |
|---|---|
| `kora qc check` | Run QC checks on output |
| `kora qc rules` | List all QC rules |
| `kora timeline show` | Show timeline structure |
| `kora timeline validate` | Validate timeline |
| `kora analytics` | Episode metrics & analytics |

---

## 🌍 World Bible

### Universe Tree

```
عالم الكورة
│
├── PRIME — الكون الأساسي (Launch)
│   └── Episodes 3–6 min, character arcs, season narratives
│
├── TRENDVERSE — كون التريندات (Launch)
│   └── Shorts 20–45s, trend reactions, quick comedy
│
├── WHAT IF — كون ماذا لو؟ (Post-launch: 3–6 months)
├── CHAOS — كون الفوضى (Post-launch: after tone is set)
├── MOCKUMENTARY — وثائقيات خيالية (Post-launch)
└── LEGENDS — كون الأساطير (Post-launch: Season 2+)
```

### Content Engine

```
حدث/خبر/فكرة
    ↓
اختيار زاوية المحتوى
    ↓
تحديد: PRIME أم TRENDVERSE؟
    ↓
اختيار الشخصيات والنادي
    ↓
تحديد الصراع والنكتة
    ↓
كتابة Script + Shot List
    ↓
مراجعة Canon + Brand + Legal
    ↓
توليد الأصول البصرية
    ↓
تسجيل الأصوات
    ↓
Motion + Edit + Subtitles + SFX
    ↓
QC يدوي وتقني
    ↓
نشر + عنوان + Thumbnail + سؤال تفاعلي
```

---

## 🎭 Characters

### Launch Characters (4)

| Character | Role | Want | Flaw | Comedy Mechanism |
|---|---|---|---|---|
| **حمزة عبد الكريم** | البطل | إثبات أنه يستحق أوروبا | متسرع | يأخذ كل كلمة حرفيًا |
| **رجب طيب** | الرئيس | أن يظهر كصاحب الفضل | نرجسي | يعلن قرارات قبل أن يفهم |
| **حسام البدري** | المدرب | صنع فريق بطل | عنيد | يشرح خططًا معقدة لموقف بسيط |
| **أبو صلاح** | المعلق | أن يكون أول من يفسر | واثق زيادة | يقول توقعات ثم يحدث العكس |

---

## 🏟️ Clubs

### Launch Clubs (4)

| Club | Region | Identity | Style | Rival | Dramatic Flaw |
|---|---|---|---|---|---|
| **نادي النيل** | مصر | كبير تاريخي | هجومي | نادي القلعة | الإدارة تريد البطولات الآن |
| **نادي القلعة** | مصر | منظم، أنيق | دفاعي | نادي النيل | لا يثق في المواهب الجديدة |
| **الهلال السماوي** | الخليج | مشروع حديث | منظم | النيل | ضغط الفوز المستمر |
| **مدريد** | أوروبا | مؤسسة عابرة | مرن | — | يبتلع المواهب قبل أن تنضج |

---

## 📺 Season 1: وعد أوروبا

### Logline

> حمزة عبد الكريم، موهبة صاعدة في نادي النيل، يحصل على وعد غامض بانتقاله إلى أوروبا.
> بينما يحاول المدرب حسام بناء فريق ينافس على الدوري، يستغل الرئيس رجب طيب الحلم
> لصناعة ضجة إعلامية، ويتحول كل وعد إلى أزمة جديدة.

### Episodes

| # | Title | Event | Function |
|---|---|---|---|
| 1 | الفرصة | حمزة يدخل الفريق الأول | تعريف البطل |
| 2 | الوعد | رجب يعلن عرضًا أوروبيًا | تعريف الرئيس |
| 3 | الخطة | حسام يضع خطة مستحيلة | تعريف المدرب |
| 4 | المنافس | القلعة يقترب من كريم | بناء المنافسة |
| 5 | الإخفاق | حمزة يضيع فرصة | إظهار الـFlaw |
| 6 | التحليل | أبو صلاح يخطئ التحليل | توسيع عالم الإعلام |
| 7 | العرض | عرض حقيقي من مدريد | رفع الرهان |
| 8 | العقبات | الإدارة تعقّد الصفقة | ذروة داخلية |
| 9 | الاختيار | حمزة يختار بين نفسه والفريق | القرار الأخلاقي |
| 10 | النهاية المفتوحة | الدوري مستمر | دعوة لموسم ثانٍ |

---

## 🏗️ Architecture

```
kora-studio/
├── kora/
│   ├── core/                    # Core modules (23 files)
│   │   ├── analytics.py         # Episode metrics
│   │   ├── assets.py            # Asset registry + ShotRegistry
│   │   ├── backup.py            # Backup/DR
│   │   ├── bible.py             # World Bible data loader
│   │   ├── canon.py             # CanonTracker, conflict detection
│   │   ├── config.py            # KoraSettings
│   │   ├── contracts.py         # API schemas
│   │   ├── database.py          # SQLite persistence
│   │   ├── episode.py           # Episode aggregate
│   │   ├── errors.py            # ErrorCode + classify_exception
│   │   ├── hardware.py          # GPU/RAM detection
│   │   ├── installer.py         # KoraConfig (JSON-file)
│   │   ├── logging.py           # Structured logging
│   │   ├── model_registry.py    # Model tracking
│   │   ├── progress.py          # Progress tracking
│   │   ├── providers.py         # Provider registry
│   │   ├── provider_selector.py # Auto provider selection
│   │   ├── retry.py             # Error recovery
│   │   ├── state_machine.py     # Episode states
│   │   ├── validator.py         # Provider health
│   │   ├── world_bible.py       # World engine + Voice Bible
│   │   └── workflow_registry.py # Workflow tracking
│   ├── engines/                 # Processing engines (38 files)
│   │   ├── analytics.py         # Performance feedback loop + comment clustering
│   │   ├── batch.py             # Multi-episode queue
│   │   ├── brand_visuals.py     # Logo, icons, crest, thumbnail generation
│   │   ├── character.py         # Character consistency
│   │   ├── compiler.py          # Timeline → FFmpeg filter graph
│   │   ├── compositor.py        # Visual compositing
│   │   ├── content_calendar.py  # Content scheduling
│   │   ├── content_multiplier.py # Multi-format output, idea scoring
│   │   ├── episode_qc.py        # Episode-level QC
│   │   ├── frame_interpolation.py # Frame interpolation (RIFE)
│   │   ├── gpu_encoder.py       # GPU-accelerated encoding (NVENC)
│   │   ├── lipsync.py           # Dialogue planner, voice direction, lip-sync QC
│   │   ├── music.py             # Background music generation
│   │   ├── prompt_engine.py     # Model-aware prompt generation
│   │   ├── prompt_packs.py      # Organized prompts, launch checklist
│   │   ├── prompt_styles.py     # Style locks (Animagine XL 4.0, FLUX, Wan)
│   │   ├── publishing.py        # Platform export + disclaimers
│   │   ├── qc.py                # Quality control (16 rules)
│   │   ├── scheduling.py        # Content scheduling engine
│   │   ├── script.py            # Script generation + 9-criteria review
│   │   ├── seo.py               # SEO optimization
│   │   ├── shot_list.py         # Script→shots, ComfyUI prompts
│   │   ├── sound_effects.py     # SFX generation
│   │   ├── stt.py               # Speech-to-text
│   │   ├── subtitle.py          # ASS/SRT subtitles
│   │   ├── subtitle_english.py  # English subtitle translation
│   │   ├── thumbnail.py         # Thumbnail generation
│   │   ├── timeline.py          # Timeline engine
│   │   ├── trends.py            # Trend research (15+ platforms)
│   │   ├── tts.py               # TTS (edge-tts + NAMAA)
│   │   ├── upscaler.py          # Image upscaling
│   │   ├── video.py             # Video assembly (NVENC)
│   │   ├── video_qc.py          # Video quality control
│   │   ├── video_upload.py      # Platform upload
│   │   ├── visual.py            # Image generation (ComfyUI)
│   │   ├── visual_qc.py         # Visual semantic QC (10 checks)
│   │   └── wan_video.py         # Video generation (Wan 2.2)
│   ├── pipeline/                # Assembly pipeline
│   │   └── assembler.py         # Episode assembler
│   ├── apps/api/                # FastAPI + WebSocket + dashboard
│   └── providers/               # Backend providers
│       ├── agent_reach.py       # Agent reach analytics
│       ├── base.py              # Provider ABC
│       ├── comfyui.py           # ComfyUI provider
│       ├── namaa.py             # NAMAA voice cloning
│       ├── ollama.py            # Ollama provider
│       └── unorouter.py         # UnoRouter provider
├── ALAM_EL_KORA/                # World Bible data
│   ├── WORLD_BIBLE.md           # Constitution
│   ├── BRAND_KIT.md             # Visual identity guide
│   ├── CHARACTERS/              # Character YAMLs
│   ├── CLUBS/                   # Club YAMLs
│   ├── CONTENT/                 # Policy docs
│   ├── STORIES/                 # Season bibles
│   └── UNIVERSES/               # Universe definitions
├── docs/                        # 64+ documentation files
├── tests/                       # Test suite (1458 tests)
└── pyproject.toml               # Project configuration
```

---

## 🔄 Pipeline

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
                                        │ │(primary)│ │
                                        │ ├─────────┤ │
                                        │ │  NAMAA  │ │
                                        │ │(cloned) │ │
                                        │ └─────────┘ │
                                        └─────────────┘

Visual Pipeline:
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Shot List  │────▶│   Prompt    │────▶│  Style Gate │
│  (per shot) │     │   Engine    │     │  (20-test)  │
└─────────────┘     └─────────────┘     └─────────────┘
                                                │
                                                ▼
                                        ┌─────────────┐
                                        │  ComfyUI    │
                                        │ (Animagine  │
                                        │  XL 4.0)    │
                                        └─────────────┘
```

**TTS routing:** Per-scene based on character voice references. Scenes with `voice_reference` WAVs use NAMAA (voice cloning); others use edge-tts (primary). Auto-fallback when NAMAA is unavailable (e.g., torch version mismatch).

**Visual generation:** Animagine XL 4.0 (stylized 2D motion comic) is the primary character/scene model. FLUX.1 available for photorealistic needs. Style Gate validates 20-image Hamza test matrix before production use.

**Rendering modes:**
- `timeline.json` exists → `TimelineCompiler` (proper filter graphs, overlay, amix)
- No timeline → `VideoAssembler` (simple audio concat fallback)

---

## ⚙️ Configuration

عالم الكورة stores configuration in `kora.json`:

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
|---|---|---|
| `ollama_url` | `http://localhost:11434` | Ollama API endpoint |
| `comfyui_url` | `http://localhost:8188` | ComfyUI API endpoint |
| `default_model` | `qwen3.5:9b` | Default LLM model |
| `default_tts_speaker` | `ar-EG-ShakirNeural` | Default TTS voice |
| `default_fps` | `30` | Video frame rate |
| `default_resolution` | `[1920, 1080]` | Video resolution |
| `output_dir` | `projects/.kora/outputs` | Output directory |
| `backup_dir` | `projects/.kora/backups` | Backup directory |
| `database_path` | `projects/.kora/kora.db` | SQLite database path |

---

## 🔌 Providers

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

**How it works:** The assembler routes TTS per-scene. Scenes whose first character has a voice reference WAV in `projects/.kora/voices/` are synthesized via NAMAA (voice cloning). Others use edge-tts (primary).

**Compatibility:** NAMAA requires `chatterbox-tts 0.1.7` which needs `torch==2.6.0`. If your PyTorch version is newer (e.g., 2.11+), the system auto-falls back to edge-tts. A clear warning is logged.

**VRAM:** ~3 GB on GPU. Fits RTX 5000 16GB with Ollama sequentially (~8.5 GB total).

### ComfyUI (Optional)

Visual and video generation with Animagine XL 4.0, FLUX.1, and Wan 2.2.

```bash
# ComfyUI is already installed at D:\AI\ComfyUI
# Models:
# - animagine-xl-4.0-opt.safetensors (primary character model)
# - wan2.2_ti2v_5B_fp16.safetensors (9.31 GB, video generation)
# - umt5_xxl_fp8_e4m3fn_scaled.safetensors (6.27 GB)
# - wan2.2_vae.safetensors

# Start ComfyUI
python main.py --listen 0.0.0.0 --port 8188
```

**Style Gate:** Before production use, run the 20-image Hamza test matrix to validate Animagine XL 4.0 produces stylized 2D output (not photorealistic). Acceptance: 18/20 visibly 2D, 16/20 Hamza identity match.

---

## 🛠️ Development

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

**Test speed:** All 1458 tests complete in ~3 minutes.

### Code Style

عالم الكورة uses Ruff for linting and formatting:

```bash
# Check for issues
ruff check kora/ tests/

# Fix issues
ruff check kora/ tests/ --fix

# Format code
ruff format kora/ tests/
```

### Git Workflow

```
main (release-only)
 └── develop (integration)
      ├── feature/* (features)
      ├── fix/* (bug fixes)
      └── release/* (release prep)
```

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

---

## 📊 Statistics

| Metric | Value |
|---|---|
| **Version** | 2.4.0 |
| **Brand** | عالم الكورة (ALAM EL KORA) |
| **Tagline** | كل كورة ليها حكاية |
| **CLI Commands** | 42 |
| **Core Modules** | 23 |
| **Engine Modules** | 38 |
| **Test Files** | 77 |
| **Total Tests** | 1458 |
| **Coverage** | 90%+ |
| **Test Runtime** | ~3 min |
| **Documentation** | 64+ files |
| **World Bible Characters** | 23 (4 launch) |
| **World Bible Clubs** | 20+ (4 launch) |
| **Universes** | 6 (2 launch) |

---

## 🗺️ Roadmap

### v2.3 (Completed) ✅

- [x] Full rebrand to عالم الكورة (ALAM EL KORA)
- [x] Storyworld IP with original characters, clubs, tournaments
- [x] 4 launch characters with Want/Flaw/Conflict/Comedy/Arc
- [x] 4 launch clubs with identity/style/rival/dramatic_flaw
- [x] 2 launch universes (PRIME + TRENDVERSE)
- [x] Season 1 story bible: وعد أوروبا (10 episodes)
- [x] Brand Kit with 5-color palette, typography, logo concept
- [x] Comedy/Naming/Dialect policies
- [x] Canon tracker system
- [x] Wan 2.2 video generation via ComfyUI
- [x] Trend research across 15+ platforms
- [x] NAMAA voice cloning with Voice Bible
- [x] 1016 tests, 90%+ coverage
- [x] Prompt engine plan fully implemented (10 phases, 245 new tests)
- [x] Canon system with conflict detection
- [x] 9-criteria script QC review
- [x] Shot-list generator with ComfyUI prompts
- [x] Lip-sync pipeline with voice direction
- [x] Analytics feedback with comment clustering
- [x] Content multiplier for multi-format output
- [x] Brand visual prompts (logo, icons, crest, thumbnails)
- [x] Publishing enhancements with disclaimers
- [x] Asset registry with shot tracking
- [x] Prompt packs and launch checklist

### v2.4 (Current) 🔧

- [x] Animagine XL 4.0 integration (stylized 2D character model)
- [x] Style Gate system (20-image Hamza test matrix)
- [x] Model-aware prompt engine (auto style lock per model)
- [x] NAMAA auto-fallback (torch version detection)
- [x] Episode 1 audio generation (17 shots, edge-tts)
- [x] Quality pipeline for visual consistency
- [x] 1458 tests, 90%+ coverage
- [x] 38 engine modules, 23 core modules
- [ ] Style Gate validation (20-image Hamza test)
- [ ] ComfyUI Animagine XL 4.0 workflow templates
- [ ] Prompt engine model-profile refactor
- [ ] Visual QC automation (photorealism detection)

### v2.5 (Next)

- [ ] YouTube/TikTok OAuth upload
- [ ] Interactive episode wizard
- [ ] What If universe launch
- [ ] Chaos universe launch
- [ ] Notion/Perplexity integrations
- [ ] NAMAA PyTorch 2.11+ compatibility (when Chatterbox updates)

### v3.0 (Future)

- [ ] Mockumentary universe
- [ ] Legends universe
- [ ] Merch licensing system
- [ ] Community platform
- [ ] Cloud deployment (Vast.ai)

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📚 Support

- **Documentation:** [docs/](docs/)
- **World Bible:** [ALAM_EL_KORA/](ALAM_EL_KORA/)
- **Brand Kit:** [ALAM_EL_KORA/BRAND_KIT.md](ALAM_EL_KORA/BRAND_KIT.md)
- **Issues:** [GitHub Issues](https://github.com/kora-studio/kora-studio/issues)
- **Discussions:** [GitHub Discussions](https://github.com/kora-studio/kora-studio/discussions)

---

## 📄 License

This project is proprietary software. See [LICENSE](LICENSE) for details.

---

<div align="center">

### **كل كورة ليها حكاية**

**عالم الكورة (ALAM EL KORA)**

<br/>

[![GitHub](https://img.shields.io/badge/GitHub-100000?style=for-the-badge&logo=github&logoColor=white)](https://github.com/kora-studio/kora-studio)

<br/>

*Built with ❤️ for Arabic football storytelling*

</div>
