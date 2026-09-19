"""Ø¹Ø§Ù„Ù… Ø§Ù„ÙƒÙˆØ±Ø© API â€” FastAPI backend for web dashboard.

Provides:
- Episode management (list, get, assemble, render)
- Character management (list, add, validate)
- Analytics queries
- Batch job management
- System status and health checks
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from kora import __version__
from kora.apps.api.brand_routes import router as brand_router
from kora.apps.api.world_routes import router as world_router

# â”€â”€ Response Models â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    version: str = __version__
    components: dict[str, str] = {}


class EpisodeSummary(BaseModel):
    """Episode summary for listing."""

    id: str
    title: str = ""
    status: str = "unknown"
    scenes: int = 0
    duration_seconds: float = 0.0


class EpisodeDetail(BaseModel):
    """Full episode detail."""

    id: str
    title: str = ""
    script: dict | None = None
    timeline: dict | None = None
    qc_report: dict | None = None
    output_path: str | None = None


class CharacterSummary(BaseModel):
    """Character summary for listing."""

    id: str
    name: str
    name_arabic: str = ""
    outfits: int = 0
    reference_images: int = 0
    has_voice: bool = False


class AnalyticsSummary(BaseModel):
    """Analytics summary."""

    total_episodes: int = 0
    total_views: int = 0
    avg_ctr: float = 0.0
    avg_retention: float = 0.0
    avg_engagement: float = 0.0


class BatchSummary(BaseModel):
    """Batch job summary."""

    id: str
    name: str = ""
    status: str = "pending"
    episodes: int = 0
    progress: str = "0%"


# â”€â”€ App Setup â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """App lifespan â€” startup/shutdown events."""
    # Startup
    yield
    # Shutdown


app = FastAPI(
    title="Ø¹Ø§Ù„Ù… Ø§Ù„ÙƒÙˆØ±Ø© API",
    description="Arabic comedy episode production system",
    version=__version__,
    lifespan=lifespan,
)


# â”€â”€ Static Files â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

STATIC_DIR = Path(__file__).parent / "static"


@app.get("/dashboard")
async def dashboard() -> FileResponse:
    """Serve the dashboard UI."""
    return FileResponse(STATIC_DIR / "dashboard.html")


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# â”€â”€ Routers â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

app.include_router(brand_router)
app.include_router(world_router)


# â”€â”€ Health Endpoints â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Health check endpoint."""
    components = {}

    # Check Ollama
    try:
        from kora.core.providers import check_ollama

        ollama = check_ollama()
        components["ollama"] = "up" if ollama.available else "down"
    except Exception:
        components["ollama"] = "error"

    # Check ComfyUI
    try:
        from kora.core.providers import check_comfyui

        comfy = check_comfyui()
        components["comfyui"] = "up" if comfy.available else "down"
    except Exception:
        components["comfyui"] = "error"

    return HealthResponse(
        status="ok",
        version=__version__,
        components=components,
    )


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {
        "name": "Ø¹Ø§Ù„Ù… Ø§Ù„ÙƒÙˆØ±Ø© API",
        "version": __version__,
        "docs": "/docs",
    }


# â”€â”€ Episode Endpoints â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.get("/api/episodes", response_model=list[EpisodeSummary])
async def list_episodes() -> list[EpisodeSummary]:
    """List all episodes."""
    from pathlib import Path

    output_dir = Path("projects/.kora/outputs")
    if not output_dir.exists():
        return []

    episodes = []
    for episode_dir in output_dir.iterdir():
        if not episode_dir.is_dir():
            continue

        script_file = episode_dir / "script.json"
        title = ""
        scenes = 0
        if script_file.exists():
            import json

            script_data = json.loads(script_file.read_text(encoding="utf-8"))
            title = script_data.get("episode_id", episode_dir.name)
            scenes = len(script_data.get("scenes", []))

        episodes.append(
            EpisodeSummary(
                id=episode_dir.name,
                title=title,
                status="assembled",
                scenes=scenes,
            )
        )

    return episodes


@app.get("/api/episodes/{episode_id}", response_model=EpisodeDetail)
async def get_episode(episode_id: str) -> EpisodeDetail:
    """Get episode detail."""
    import json
    from pathlib import Path

    output_dir = Path("projects/.kora/outputs") / episode_id
    if not output_dir.exists():
        raise HTTPException(status_code=404, detail=f"Episode {episode_id} not found")

    script = None
    script_file = output_dir / "script.json"
    if script_file.exists():
        script = json.loads(script_file.read_text(encoding="utf-8"))

    timeline = None
    timeline_file = output_dir / "timeline.json"
    if timeline_file.exists():
        timeline = json.loads(timeline_file.read_text(encoding="utf-8"))

    qc_report = None
    qc_file = output_dir / "qc_report.json"
    if qc_file.exists():
        qc_report = json.loads(qc_file.read_text(encoding="utf-8"))

    output_path = None
    mp4_file = output_dir / f"{episode_id}.mp4"
    if mp4_file.exists():
        output_path = str(mp4_file)

    return EpisodeDetail(
        id=episode_id,
        title=script.get("episode_id", episode_id) if script else episode_id,
        script=script,
        timeline=timeline,
        qc_report=qc_report,
        output_path=output_path,
    )


@app.delete("/api/episodes/{episode_id}")
async def delete_episode(episode_id: str) -> dict[str, str]:
    """Delete an episode."""
    import shutil
    from pathlib import Path

    output_dir = Path("projects/.kora/outputs") / episode_id
    if not output_dir.exists():
        raise HTTPException(status_code=404, detail=f"Episode {episode_id} not found")

    shutil.rmtree(output_dir)
    return {"status": "deleted", "episode_id": episode_id}


# â”€â”€ Character Endpoints â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.get("/api/characters", response_model=list[CharacterSummary])
async def list_characters() -> list[CharacterSummary]:
    """List all characters."""
    from kora.engines.character import CharacterRegistry

    registry = CharacterRegistry()
    characters = registry.list_characters()

    return [
        CharacterSummary(
            id=char.id,
            name=char.name,
            name_arabic=char.name_arabic,
            outfits=len(char.outfits),
            reference_images=len(char.reference_images),
            has_voice=char.voice_id is not None,
        )
        for char in characters
    ]


@app.post("/api/characters", response_model=CharacterSummary)
async def create_character(
    character_id: str,
    name: str,
    name_arabic: str = "",
    description: str = "",
) -> CharacterSummary:
    """Create a new character."""
    from kora.engines.character import CharacterProfile, CharacterRegistry

    registry = CharacterRegistry()
    profile = CharacterProfile(
        id=character_id,
        name=name,
        name_arabic=name_arabic,
        description=description,
    )
    registry.add_character(profile)

    return CharacterSummary(
        id=profile.id,
        name=profile.name,
        name_arabic=profile.name_arabic,
    )


@app.get("/api/characters/{character_id}/validate")
async def validate_character(character_id: str) -> dict[str, str | list[str] | bool]:
    """Validate character for consistent generation."""
    from kora.engines.character import CharacterRegistry

    registry = CharacterRegistry()
    issues = registry.validate_consistency(character_id)

    return {
        "character_id": character_id,
        "issues": issues,
        "valid": len(issues) == 0,
    }


# â”€â”€ Analytics Endpoints â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.get("/api/analytics", response_model=AnalyticsSummary)
async def get_analytics() -> AnalyticsSummary:
    """Get analytics summary."""
    from kora.engines.analytics import AnalyticsEngine

    engine = AnalyticsEngine()
    stats = engine.get_aggregate_stats()

    return AnalyticsSummary(
        total_episodes=stats.get("total_episodes", 0),
        total_views=stats.get("total_views", 0),
        avg_ctr=stats.get("avg_ctr", 0.0),
        avg_retention=stats.get("avg_retention", 0.0),
        avg_engagement=stats.get("avg_engagement_rate", 0.0),
    )


# â”€â”€ Batch Endpoints â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.get("/api/batches", response_model=list[BatchSummary])
async def list_batches() -> list[BatchSummary]:
    """List all batch jobs."""
    from kora.engines.batch import BatchConfig, BatchProcessor

    config = BatchConfig()
    processor = BatchProcessor(config)
    batches = processor.list_batches()

    return [
        BatchSummary(
            id=b["id"],
            name=b.get("name", ""),
            status=b.get("status", "unknown"),
            episodes=b.get("episodes", 0),
            progress=b.get("progress", "0%"),
        )
        for b in batches
    ]


# â”€â”€ System Endpoints â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.get("/api/system/status")
async def system_status() -> dict[str, str | float | dict]:
    """Get system status."""
    from kora.core.hardware import detect_system_info

    info = detect_system_info()

    return {
        "gpu": info.gpu.name,
        "vram_gb": info.gpu.vram_total_gb,
        "ram_gb": info.total_ram_gb,
        "disk_free_gb": info.disk_free_gb,
        "version": __version__,
    }


@app.get("/api/system/test-providers")
async def test_providers() -> dict[str, dict]:
    """Test provider connections with graceful error handling."""
    results: dict[str, dict] = {}

    # Test Ollama
    try:
        from kora.core.providers import check_ollama

        ollama = check_ollama()
        results["ollama"] = {
            "available": ollama.available,
            "url": ollama.url,
            "error": "" if ollama.available else "Not reachable",
        }
    except Exception as e:
        results["ollama"] = {
            "available": False,
            "url": "http://127.0.0.1:11434",
            "error": str(e),
        }

    # Test ComfyUI
    try:
        from kora.engines.visual import ComfyUIVisualEngine

        engine = ComfyUIVisualEngine()
        healthy = engine._check_health()
        results["comfyui"] = {
            "available": healthy,
            "url": engine._base_url,
            "error": "" if healthy else "Not reachable â€” ComfyUI not installed",
        }
    except Exception as e:
        results["comfyui"] = {
            "available": False,
            "url": "http://127.0.0.1:8188",
            "error": str(e),
        }

    # Test FFmpeg
    import subprocess

    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        version_line = result.stdout.split("\n")[0] if result.stdout else ""
        results["ffmpeg"] = {
            "available": result.returncode == 0,
            "version": version_line,
            "error": "" if result.returncode == 0 else "FFmpeg not found",
        }
    except FileNotFoundError:
        results["ffmpeg"] = {
            "available": False,
            "version": "",
            "error": "FFmpeg not installed or not in PATH",
        }
    except Exception as e:
        results["ffmpeg"] = {
            "available": False,
            "version": "",
            "error": str(e),
        }

    return results


# â”€â”€ WebSocket Endpoints â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    """WebSocket endpoint for real-time dashboard updates."""
    from kora.apps.api.websocket import MessageType, WSMessage, ws_manager

    conn_id = await ws_manager.connect(websocket)
    try:
        # Send welcome
        welcome = WSMessage(
            type=MessageType.PONG,
            data={"connection_id": conn_id, "message": "Connected to Ø¹Ø§Ù„Ù… Ø§Ù„ÙƒÙˆØ±Ø©"},
        )
        await websocket.send_text(welcome.to_json())

        while True:
            data = await websocket.receive_text()
            ws_manager.handle_message(conn_id, data)
    except WebSocketDisconnect:
        ws_manager.disconnect(conn_id)
    except Exception:
        ws_manager.disconnect(conn_id)


@app.get("/ws/stats")
async def ws_stats() -> dict[str, int]:
    """Get WebSocket connection statistics."""
    from kora.apps.api.websocket import ws_manager

    return ws_manager.get_stats()


# â”€â”€ Music API â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.get("/api/music/tracks")
async def list_music_tracks(mood: str | None = None) -> list[dict]:
    """List music tracks in the library."""
    from kora.engines.music import MusicLibrary, MusicMood

    lib = MusicLibrary("projects/.kora/music")
    tracks = lib.search(mood=MusicMood(mood) if mood else None)
    return [t.model_dump() for t in tracks]


@app.post("/api/music/tracks")
async def add_music_track(file_path: str, title: str, mood: str = "neutral") -> dict:
    """Add a music track to the library."""
    from kora.engines.music import MusicLibrary, MusicMood

    lib = MusicLibrary("projects/.kora/music")
    track = lib.add_track(file_path, title, mood=MusicMood(mood))
    return track.model_dump()


@app.delete("/api/music/tracks/{track_id}")
async def remove_music_track(track_id: str) -> dict:
    """Remove a music track from the library."""
    from kora.engines.music import MusicLibrary

    lib = MusicLibrary("projects/.kora/music")
    if lib.remove_track(track_id):
        return {"removed": track_id}
    raise HTTPException(status_code=404, detail="Track not found")


# â”€â”€ SFX API â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.get("/api/sfx/entries")
async def list_sfx_entries(category: str | None = None) -> list[dict]:
    """List sound effects in the library."""
    from kora.engines.sound_effects import SFXCategory, SFXLibrary

    lib = SFXLibrary("projects/.kora/sfx")
    entries = lib.search(category=SFXCategory(category) if category else None)
    return [e.model_dump() for e in entries]


@app.post("/api/sfx/entries")
async def add_sfx_entry(file_path: str, title: str, category: str = "ambient") -> dict:
    """Add a sound effect to the library."""
    from kora.engines.sound_effects import SFXCategory, SFXLibrary

    lib = SFXLibrary("projects/.kora/sfx")
    entry = lib.add_sfx(file_path, title, category=SFXCategory(category))
    return entry.model_dump()


@app.delete("/api/sfx/entries/{sfx_id}")
async def remove_sfx_entry(sfx_id: str) -> dict:
    """Remove a sound effect from the library."""
    from kora.engines.sound_effects import SFXLibrary

    lib = SFXLibrary("projects/.kora/sfx")
    if lib.remove_sfx(sfx_id):
        return {"removed": sfx_id}
    raise HTTPException(status_code=404, detail="SFX not found")


# â”€â”€ Thumbnail API â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.post("/api/thumbnails/generate")
async def generate_thumbnail(episode_id: str, title: str, platform: str = "youtube") -> dict:
    """Generate a thumbnail for an episode."""
    from kora.engines.thumbnail import ThumbnailEngine, ThumbnailPlatform, ThumbnailRequest

    engine = ThumbnailEngine("projects/.kora/thumbnails")
    req = ThumbnailRequest(
        episode_id=episode_id,
        title_arabic=title,
        platform=ThumbnailPlatform(platform),
    )
    result = engine.generate(req)
    return result.model_dump()


# â”€â”€ Calendar API â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.get("/api/calendar/pieces")
async def list_calendar_pieces(status: str | None = None) -> list[dict]:
    """List content pieces in the calendar."""
    from kora.engines.content_calendar import ContentCalendar, ContentStatus

    cal = ContentCalendar("projects/.kora/calendar")
    pieces = cal.all_pieces
    if status:
        pieces = [p for p in pieces if p.status == ContentStatus(status)]
    return [p.model_dump() for p in pieces]


@app.post("/api/calendar/pieces")
async def add_calendar_piece(
    content_id: str, title: str, universe: str = "PRIME", fmt: str = "short"
) -> dict:
    """Add a content piece to the calendar."""
    from kora.engines.content_calendar import ContentCalendar, ContentFormat

    cal = ContentCalendar("projects/.kora/calendar")
    piece = cal.add_piece(content_id, title, universe=universe, format=ContentFormat(fmt))
    return piece.model_dump()


@app.get("/api/calendar/stats")
async def calendar_stats() -> dict:
    """Get calendar statistics."""
    from kora.engines.content_calendar import ContentCalendar

    cal = ContentCalendar("projects/.kora/calendar")
    return cal.get_stats()


# â”€â”€ Scheduling API â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€


@app.get("/api/schedule/episodes")
async def list_episode_schedules() -> list[dict]:
    """List all episode schedules."""
    from kora.engines.scheduling import EpisodeScheduler

    scheduler = EpisodeScheduler("projects/.kora/schedules")
    return [s.model_dump() for s in scheduler.all_schedules]


@app.post("/api/schedule/episodes")
async def create_episode_schedule(
    episode_id: str, title: str, season: int = 1, episode: int = 0
) -> dict:
    """Create a new episode schedule."""
    from kora.engines.scheduling import EpisodeScheduler

    scheduler = EpisodeScheduler("projects/.kora/schedules")
    schedule = scheduler.create_schedule(episode_id, title, season=season, episode_number=episode)
    return schedule.model_dump()


@app.get("/api/schedule/conflicts")
async def schedule_conflicts() -> list[dict]:
    """Check for scheduling conflicts."""
    from kora.engines.scheduling import EpisodeScheduler

    scheduler = EpisodeScheduler("projects/.kora/schedules")
    conflicts = scheduler.detect_conflicts()
    return [c.model_dump() for c in conflicts]


# ── Subtitle Endpoints ────────────────────────────────────────────────────────


@app.get("/api/subtitles/{episode_id}")
async def get_subtitles(episode_id: str) -> dict:
    """Get English subtitle track for an episode."""
    from kora.engines.subtitle_english import EnglishSubtitleTrack

    track = EnglishSubtitleTrack(episode_id=episode_id)
    return track.model_dump()


@app.post("/api/subtitles/translate")
async def translate_subtitles(episode_id: str, subtitles: list[dict]) -> dict:
    """Translate Arabic subtitles to English."""
    from kora.engines.subtitle_english import EnglishSubtitleEngine

    engine = EnglishSubtitleEngine()
    track = engine.translate_track(episode_id, subtitles)
    return {
        "episode_id": track.episode_id,
        "total": len(track.subtitles),
        "duration": track.total_duration,
        "confidence": track.average_confidence,
    }


# ── Visual QC Endpoints ──────────────────────────────────────────────────────


@app.get("/api/qc/check/{path:path}")
async def qc_check_image(path: str) -> dict:
    """Run QC checks on an image."""
    from kora.engines.visual_qc import VisualQCEngine

    engine = VisualQCEngine()
    report = engine.check_image(path)
    return report.model_dump()


@app.get("/api/qc/check-dir/{path:path}")
async def qc_check_directory(path: str) -> dict:
    """Run QC checks on all images in a directory."""
    from kora.engines.visual_qc import VisualQCEngine

    engine = VisualQCEngine()
    reports = engine.check_directory(path)
    summary = engine.generate_summary(reports)
    return summary


# ── SEO Endpoints ─────────────────────────────────────────────────────────────


@app.post("/api/seo/generate")
async def seo_generate(
    title_ar: str,
    title_en: str,
    episode: int = 0,
    universe: str = "PRIME",
    platform: str = "youtube",
) -> dict:
    """Generate SEO metadata for an episode."""
    from kora.engines.seo import Platform as SEOPlatform
    from kora.engines.seo import SEOEngine

    engine = SEOEngine()
    meta = engine.generate_metadata(
        episode_title_ar=title_ar,
        episode_title_en=title_en,
        episode_number=episode if episode else None,
        universe=universe,
        platform=SEOPlatform(platform),
    )
    return meta.model_dump()


@app.post("/api/seo/analyze")
async def seo_analyze(
    title_ar: str = "", title_en: str = "", tags: str = "", platform: str = "youtube"
) -> list[dict]:
    """Analyze SEO metadata and get recommendations."""
    from kora.engines.seo import Platform as SEOPlatform
    from kora.engines.seo import SEOEngine, SEOMetadata

    engine = SEOEngine()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    meta = SEOMetadata(title_ar=title_ar, title_en=title_en, tags=tag_list)
    recs = engine.analyze_metadata(meta, SEOPlatform(platform))
    return [r.model_dump() for r in recs]


# ── Upload Endpoints ──────────────────────────────────────────────────────────


@app.get("/api/upload/validate/{path:path}")
async def upload_validate(path: str, platform: str = "youtube") -> dict:
    """Validate a video file for upload."""
    from kora.engines.video_upload import VideoUploadEngine

    engine = VideoUploadEngine()
    errors = engine.validate_video(path, platform)
    return {"valid": len(errors) == 0, "errors": errors}


@app.get("/api/upload/timing")
async def upload_timing(platform: str = "youtube") -> dict:
    """Get optimal upload times for a platform."""
    from kora.engines.video_upload import VideoUploadEngine

    engine = VideoUploadEngine()
    timing = engine.calculate_optimal_upload_time(platform)
    return timing
