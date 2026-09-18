# Golden Episode Fixture

Fixed script + Egyptian Arabic speech fixture + Kory references + visual workflow + subtitles + timeline + expected QC assertions. It is the regression fixture for model/workflow promotion.

## Validation Status

**✅ VALIDATED** — 3 consecutive successful runs with real services (2026-09-18)

- Script generation: Arabic dialogue via Ollama qwen3.5:9b
- TTS: edge-tts with Egyptian Arabic voices (ar-EG-ShakirNeural)
- Timeline: JSON-based, frame-accurate, multi-track
- QC: 16/16 rules pass, status = PASS
- State machine: READY_TO_PUBLISH

## How to Run

```bash
# Full integration test suite
pytest tests/integration/test_golden_episode_live.py -v --run-live

# Or run specific tests
pytest tests/integration/test_golden_episode_live.py -v --run-live -k "test_full_pipeline_assembly"
pytest tests/integration/test_golden_episode_live.py -v --run-live -k "test_three_consecutive_runs"
```
