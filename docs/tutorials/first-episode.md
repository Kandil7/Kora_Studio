# Tutorial: Your First Episode

This tutorial walks you through creating a complete comedy episode from scratch — from brief to rendered video — using the Kora Studio CLI.

## Prerequisites

- Python 3.11+
- Kora Studio installed (`pip install -e .`)
- FFmpeg installed and in PATH
- (Optional) Ollama running locally for AI script generation
- (Optional) NVIDIA GPU for accelerated rendering

## Step 0: Check System Health

Before starting, verify all components are available:

```bash
kora doctor
```

This checks Python, FFmpeg, GPU, Ollama, and ComfyUI status. All checks should show `PASS`.

## Step 1: Create a Production Brief

A brief is a short text describing the episode idea. Create a file called `brief.md`:

```markdown
## Episode: اجتماع الطوارئ

نادي النيل خسر 5-0 من القلعة. الرئيس عايز اجتماع طوارئ.
المدرب بيقول إنه مش هو المشكلة. الحارس بيقول إنه نسي يلبس القفازات.
النهاية: الرئيس بي宣布 إنه هيلعب هو himself.

## Characters
- كريم: مهاجم نادي النيل، عصبي وطموح
- حسام: مدرب نادي النيل، م高压 وبيقول "أنا مش المشكلة"
- أبو صلاح: مذيع رياضي، بيعلق على الموقف بسخرية
```

## Step 2: Dry Run (Optional)

Preview what would happen without actually executing:

```bash
kora episode assemble brief.md --episode-id ep001 --dry-run
```

Output:
```
DRY RUN — would assemble episode ep001
  Brief:      brief.md
  Speaker:    ar-EG-ShakirNeural
  Output dir: projects/.kora/outputs
  Steps:      script → review → tts → timeline
```

## Step 3: Assemble the Episode

Run the full pipeline (script → review → TTS → timeline):

```bash
kora episode assemble brief.md --episode-id ep001
```

This will:
1. Generate a script using Ollama (or fallback if unavailable)
2. Run comedy review on the script
3. Synthesize Arabic TTS audio for each scene
4. Build a timeline JSON with audio tracks

## Step 4: Check Status

Verify the assembly completed:

```bash
kora episode status ep001
```

Output:
```
Episode: ep001
  Script: present (3 scenes)
  Audio: 3 files
  Timeline: present
```

## Step 5: Render Video

Convert audio to MP4 video:

```bash
# CPU rendering
kora episode render ep001

# GPU rendering (RTX 5000)
kora episode render ep001 --gpu
```

With progress bar:
```
Rendering 3 audio files to video...
  Codec: h264_nvenc (GPU)
```

## Step 6: Quality Check

Run the QC engine:

```bash
kora qc check ep001
```

This validates:
- Audio levels
- Timeline consistency
- Duration limits
- Brand compliance

## Step 7: Generate Subtitles

Create Arabic subtitles:

```bash
kora episode subtitle ep001 --format ass
```

## Step 8: Publish

When ready to publish:

```bash
kora episode publish ep001 --platform youtube
```

## Complete Workflow (All-in-One)

```bash
# 1. Check health
kora doctor

# 2. Assemble
kora episode assemble brief.md --episode-id ep001

# 3. Render
kora episode render ep001 --gpu

# 4. QC
kora qc check ep001

# 5. Subtitles
kora episode subtitle ep001

# 6. Publish
kora episode publish ep001
```

## Useful Commands

| Command | Description |
|---------|-------------|
| `kora world summary` | Show world bible stats |
| `kora world characters` | List all characters |
| `kora world clubs` | List all clubs |
| `kora script review script.json` | Review a script |
| `kora tts generate "text"` | Generate TTS audio |
| `kora visual generate "prompt"` | Generate visual asset |

## Troubleshooting

### "No audio found"
Run `kora episode assemble` first to generate TTS audio.

### "FFmpeg not found"
Install FFmpeg: `winget install ffmpeg`

### "Ollama not available"
The script engine will use a fallback. For AI-generated scripts, start Ollama:
```bash
ollama serve
ollama pull qwen3.5:9b
```

### "NVENC not available"
GPU encoding requires NVIDIA drivers. The system falls back to CPU encoding automatically.

## Next Steps

- Read the [Brand Guidelines](../brand/BRAND-GUIDELINES.md)
- Explore the [World Bible](../../ALAM_EL_KORA/WORLD_BIBLE.md)
- Check the [Content Engine Pipeline](../../ALAM_EL_KORA/CONTENT/pipeline.md)
- Review the [Completion Roadmap](../COMPLETION-ROADMAP.md)
