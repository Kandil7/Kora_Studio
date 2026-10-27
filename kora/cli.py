"""عالم الكورة (ALAM EL KORA) CLI — entry point for all commands.

Reference: docs/05-system-definition.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TaskProgressColumn, TextColumn
from rich.table import Table

from kora import __version__
from kora.core.assets import AssetRegistry
from kora.core.bible import load_bible
from kora.core.hardware import detect_system_info
from kora.core.model_registry import (
    BenchmarkStatus,
    load_model_registry,
)
from kora.core.providers import check_comfyui, check_ollama
from kora.core.workflow_registry import (
    load_workflow_registry,
)

console = Console()

# Force UTF-8 on Windows for Arabic text support.
# Module level so `kora --help` works too — the group callback never runs for --help.
if sys.platform == "win32":
    import io

    for _name in ("stdout", "stderr"):
        _stream = getattr(sys, _name)
        _enc = (getattr(_stream, "encoding", "") or "").lower().replace("_", "-")
        if hasattr(_stream, "buffer") and _enc not in ("utf-8", "utf8"):
            setattr(
                sys, _name, io.TextIOWrapper(_stream.buffer, encoding="utf-8", errors="replace")
            )


@click.group()
@click.version_option(version=__version__, prog_name="kora")
def cli() -> None:
    """عالم الكورة — AI-assisted motion-comic production."""


@cli.command()
@click.option("--verbose", "-v", is_flag=True, help="Show detailed component status")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
@click.option("--save", is_flag=True, help="Save report to projects/.kora/doctor-report.json")
def doctor(verbose: bool, as_json: bool, save: bool) -> None:
    """Check system health and component availability."""
    if not as_json:
        console.print("[bold]عالم الكورة — Doctor[/bold]\n")

    checks = _run_all_checks()

    if as_json:
        _print_json(checks)
        return

    table = Table(title="System Health")
    table.add_column("Component", style="cyan", min_width=16)
    table.add_column("Status", justify="center", min_width=8)
    table.add_column("Details", min_width=40)

    for check in checks:
        icon = "[green]PASS[/green]" if check["passed"] else "[red]FAIL[/red]"
        table.add_row(check["name"], icon, check["detail"])

    console.print(table)

    all_pass = all(c["passed"] for c in checks)
    if all_pass:
        console.print("\n[bold green]All checks passed.[/bold green]")
    else:
        failed = [c["name"] for c in checks if not c["passed"]]
        console.print(f"\n[bold yellow]Failed: {', '.join(failed)}[/bold yellow]")
        sys.exit(1)

    if save:
        _save_report(checks)


def _run_all_checks() -> list[dict[str, object]]:
    """Run all doctor checks and return structured results."""
    checks: list[dict[str, object]] = []

    # Python
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    checks.append(
        {
            "name": "Python",
            "passed": sys.version_info >= (3, 11),
            "detail": py_ver,
            "category": "environment",
        }
    )

    # System info (GPU, RAM, disk, PyTorch, FFmpeg)
    info = detect_system_info()

    # PyTorch / CUDA
    if info.pytorch_version:
        cuda_detail = f"CUDA {info.cuda_version}" if info.cuda_available else "CPU only"
        checks.append(
            {
                "name": "PyTorch",
                "passed": True,
                "detail": f"{info.pytorch_version} ({cuda_detail})",
                "category": "environment",
            }
        )
    else:
        checks.append(
            {
                "name": "PyTorch",
                "passed": False,
                "detail": "Not installed",
                "category": "environment",
            }
        )

    # GPU
    if info.gpu.name != "unknown":
        gpu = info.gpu
        detail = (
            f"{gpu.name} | Driver {gpu.driver_version} | "
            f"CC {gpu.compute_capability} | "
            f"VRAM {gpu.vram_used_gb:.1f}/{gpu.vram_total_gb:.1f} GB | "
            f"{gpu.temperature_c}°C | {gpu.utilization_pct}% util"
        )
        checks.append(
            {
                "name": "GPU",
                "passed": True,
                "detail": detail,
                "category": "hardware",
            }
        )
    else:
        checks.append(
            {
                "name": "GPU",
                "passed": False,
                "detail": "No NVIDIA GPU detected",
                "category": "hardware",
            }
        )

    # RAM
    checks.append(
        {
            "name": "RAM",
            "passed": info.total_ram_gb >= 16,
            "detail": f"{info.available_ram_gb:.1f} / {info.total_ram_gb:.1f} GB available",
            "category": "hardware",
        }
    )

    # Disk
    checks.append(
        {
            "name": "Disk",
            "passed": info.disk_free_gb >= 50,
            "detail": f"{info.disk_free_gb:.1f} GB free",
            "category": "hardware",
        }
    )

    # FFmpeg
    checks.append(
        {
            "name": "FFmpeg",
            "passed": bool(info.ffmpeg_version),
            "detail": info.ffmpeg_version or "Not found in PATH",
            "category": "environment",
        }
    )

    # Ollama
    ollama = check_ollama()
    checks.append(
        {
            "name": "Ollama",
            "passed": ollama.available,
            "detail": ollama.detail if ollama.available else f"Not reachable ({ollama.detail})",
            "category": "providers",
            "models": ollama.models,
        }
    )

    # ComfyUI
    comfy = check_comfyui()
    checks.append(
        {
            "name": "ComfyUI",
            "passed": comfy.available,
            "detail": comfy.detail if comfy.available else f"Not reachable ({comfy.detail})",
            "category": "providers",
        }
    )

    return checks


def _print_json(checks: list[dict[str, object]]) -> None:
    """Print checks as JSON."""
    output = {
        "version": __version__,
        "passed": all(c["passed"] for c in checks),
        "checks": checks,
    }
    console.print(json.dumps(output, indent=2))


def _save_report(checks: list[dict[str, object]]) -> None:
    """Save report to projects/.kora/doctor-report.json."""
    report_dir = Path("projects/.kora")
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "doctor-report.json"

    output = {
        "version": __version__,
        "passed": all(c["passed"] for c in checks),
        "checks": checks,
    }

    report_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    console.print(f"\n[dim]Report saved to {report_path}[/dim]")


@cli.command()
def version() -> None:
    """Show عالم الكورة version."""
    console.print(f"kora {__version__}")


# ── Model registry commands ──────────────────────────────────────────────────


@cli.group()
def model() -> None:
    """Model registry management."""
    pass


@model.command("list")
@click.option("--status", "-s", type=click.Choice([s.value for s in BenchmarkStatus]), default=None)
@click.option("--json", "as_json", is_flag=True)
def model_list(status: str | None, as_json: bool) -> None:
    """List registered models."""
    registry = load_model_registry(Path("configs/model-registry.yaml"))

    if status:
        bs = BenchmarkStatus(status)
        models = registry.list_by_status(bs)
    else:
        models = registry.models

    if as_json:
        data = [m.model_dump(mode="json", exclude_none=True) for m in models]
        console.print(json.dumps(data, indent=2))
        return

    if not models:
        console.print("[dim]No models registered.[/dim]")
        return

    table = Table(title="Model Registry")
    table.add_column("ID", style="cyan")
    table.add_column("Provider")
    table.add_column("Status", style="green")
    table.add_column("Architectures")
    table.add_column("VRAM (MB)")
    table.add_column("Quality")

    for m in models:
        archs = ", ".join(m.target_architectures) if m.target_architectures else "—"
        vram = str(m.peak_vram_mb) if m.peak_vram_mb else "—"
        quality = f"{m.quality_score:.1f}" if m.quality_score else "—"
        table.add_row(m.id, m.provider, m.benchmark_status.value, archs, vram, quality)

    console.print(table)


@model.command("status")
@click.argument("model_id")
def model_status(model_id: str) -> None:
    """Show detailed status for a specific model."""
    registry = load_model_registry(Path("configs/model-registry.yaml"))
    m = registry.get(model_id)

    if not m:
        console.print(f"[red]Model '{model_id}' not found.[/red]")
        sys.exit(1)

    console.print(f"[bold]{m.id}[/bold]")
    console.print(f"  Provider:     {m.provider}")
    console.print(f"  Source:       {m.source}")
    console.print(f"  Revision:     {m.revision or '—'}")
    console.print(f"  Status:       {m.benchmark_status.value}")
    console.print(f"  Architectures: {', '.join(m.target_architectures) or '—'}")
    console.print(f"  VRAM class:   {m.expected_vram_class or '—'}")
    console.print(f"  Peak VRAM:    {m.peak_vram_mb} MB" if m.peak_vram_mb else "  Peak VRAM:    —")
    console.print(f"  Quality:      {m.quality_score}" if m.quality_score else "  Quality:      —")
    console.print(f"  License:      {m.license_notes or '—'}")
    console.print(f"  Validated:    {m.validated_at}" if m.validated_at else "  Validated:    —")


# ── Workflow registry commands ───────────────────────────────────────────────


@cli.group()
def workflow() -> None:
    """Workflow registry management."""
    pass


@workflow.command("list")
@click.option("--capability", "-c", default=None)
@click.option("--json", "as_json", is_flag=True)
def workflow_list(capability: str | None, as_json: bool) -> None:
    """List registered workflows."""
    registry = load_workflow_registry(Path("configs/workflow-registry.yaml"))

    if capability:
        workflows = registry.list_by_capability(capability)
    else:
        workflows = registry.workflows

    if as_json:
        data = [w.model_dump(mode="json", exclude_none=True) for w in workflows]
        console.print(json.dumps(data, indent=2))
        return

    if not workflows:
        console.print("[dim]No workflows registered.[/dim]")
        return

    table = Table(title="Workflow Registry")
    table.add_column("ID", style="cyan")
    table.add_column("Capability")
    table.add_column("Backend")
    table.add_column("Revision")
    table.add_column("Status", style="green")
    table.add_column("Hardware")

    for w in workflows:
        table.add_row(
            w.id,
            w.capability,
            w.backend,
            w.revision,
            w.benchmark_status.value,
            w.target_hardware,
        )

    console.print(table)


@workflow.command("status")
@click.argument("workflow_id")
def workflow_status(workflow_id: str) -> None:
    """Show detailed status for a specific workflow."""
    registry = load_workflow_registry(Path("configs/workflow-registry.yaml"))
    w = registry.get(workflow_id)

    if not w:
        console.print(f"[red]Workflow '{workflow_id}' not found.[/red]")
        sys.exit(1)

    console.print(f"[bold]{w.id}[/bold]")
    console.print(f"  Capability:   {w.capability}")
    console.print(f"  Backend:      {w.backend}")
    console.print(f"  Revision:     {w.revision}")
    console.print(f"  Status:       {w.benchmark_status.value}")
    console.print(f"  Hardware:     {w.target_hardware}")
    console.print(f"  Models:       {', '.join(w.model_refs) or '—'}")
    console.print(f"  VRAM class:   {w.expected_vram_class or '—'}")
    console.print(f"  Known issues: {', '.join(w.known_issues) or '—'}")
    console.print(f"  License:      {w.license_notes or '—'}")
    console.print(f"  Validated:    {w.validated_at}" if w.validated_at else "  Validated:    —")


# ── Character bible commands ─────────────────────────────────────────────────


@workflow.command("validate")
@click.argument("workflow_id", required=False)
@click.option("--comfyui-url", default="http://127.0.0.1:8188")
@click.option("--live", is_flag=True, help="Also check node classes against ComfyUI /object_info")
def workflow_validate(workflow_id: str | None, comfyui_url: str, live: bool) -> None:
    """Validate workflow files against the ComfyUI contract.

    Checks link integrity, settings-vs-node consistency, and model files
    on disk. With --live, also checks node classes and input names via
    ComfyUI /object_info.
    """
    import httpx

    from kora.engines.workflow_loader import (
        WORKFLOWS_DIR,
        WorkflowError,
        load_workflow,
        validate_workflow,
    )

    if workflow_id:
        candidates = [workflow_id]
    else:
        candidates = sorted(p.stem for p in WORKFLOWS_DIR.glob("*.json"))

    models_root = Path(r"D:\AI\ComfyUI\models")
    object_info = None
    if live:
        try:
            resp = httpx.get(f"{comfyui_url}/object_info", timeout=10.0)
            resp.raise_for_status()
            object_info = resp.json()
        except Exception as exc:  # noqa: BLE001
            console.print(f"[red]Cannot reach ComfyUI at {comfyui_url}: {exc}[/red]")
            sys.exit(1)

    total_problems = 0
    for wid in candidates:
        try:
            spec = load_workflow(wid)
        except WorkflowError as exc:
            console.print(f"[red]FAIL[/red] {wid}: {exc}")
            total_problems += 1
            continue

        problems = validate_workflow(spec, object_info=object_info, models_root=models_root)
        if problems:
            total_problems += len(problems)
            console.print(f"[red]FAIL[/red] {wid}")
            for problem in problems:
                console.print(f"    - {problem}")
        else:
            nodes = len(spec.nodes)
            kind = spec.metadata.get("kind", "comfyui_graph")
            console.print(f"[green]OK[/green]   {wid} ({nodes} nodes, {kind})")

    if total_problems:
        console.print(f"\n[red]{total_problems} problem(s) found.[/red]")
        sys.exit(1)
    console.print(f"\n[green]All {len(candidates)} workflow(s) valid.[/green]")


@workflow.command("export-ui")
@click.option("--out-dir", default=r"D:\AI\ComfyUI\workflows\kora")
@click.option("--comfyui-dir", default=r"D:\AI\ComfyUI")
def workflow_export_ui(out_dir: str, comfyui_dir: str) -> None:
    """Export UI-format twins so ComfyUI opens the same graphs as the pipeline."""
    from kora.engines.workflow_loader import (
        WORKFLOWS_DIR,
        load_workflow,
        to_ui_format,
    )

    comfy_root = Path(comfyui_dir)
    target_dir = Path(out_dir)
    if not comfy_root.exists():
        console.print(f"[red]ComfyUI directory not found: {comfy_root}[/red]")
        sys.exit(1)
    target_dir.mkdir(parents=True, exist_ok=True)

    written = 0
    for path in sorted(WORKFLOWS_DIR.glob("*.json")):
        spec = load_workflow(path.stem)
        if not spec.nodes:
            console.print(f"[dim]skip {path.name}: no ComfyUI nodes[/dim]")
            continue
        ui = to_ui_format(spec, {}, title=spec.description or path.stem)
        target = target_dir / path.name
        target.write_text(json.dumps(ui, indent=2, ensure_ascii=False), encoding="utf-8")
        written += 1
        console.print(f"[green]wrote[/green] {target}")

    console.print(f"\n[bold]{written} UI workflow(s) exported.[/bold]")


@cli.group()
def prompt() -> None:
    """Prompt translation and inspection."""
    pass


@prompt.command("translate")
@click.argument("text")
@click.option(
    "--context",
    type=click.Choice(["visual", "scene", "dialogue"]),
    default="visual",
)
@click.option("--no-llm", is_flag=True, help="Glossary only, never call Ollama")
def prompt_translate(text: str, context: str, no_llm: bool) -> None:
    """Translate an Arabic prompt or discussion note to an English prompt.

    Character and club names are kept canonical, football and cinematic
    vocabulary is mapped through the glossary, and leftover text goes to
    Ollama unless --no-llm is set.
    """
    from kora.engines.prompt_translate import ArabicPromptTranslator

    translator = ArabicPromptTranslator(use_llm=not no_llm)
    result = translator.translate(text, context=context)

    console.print(f"\n[bold]Method:[/bold] {result.method}")
    console.print(f"[bold]English:[/bold] {result.english}")
    if result.names:
        console.print("\n[bold]Names preserved:[/bold]")
        for arabic, english in result.names:
            console.print(f"    {arabic} -> {english}")
    if result.terms:
        console.print("\n[bold]Glossary hits:[/bold]")
        for arabic, english in result.terms[:20]:
            console.print(f"    {arabic} -> {english}")
    if result.untranslated:
        console.print(f"\n[yellow]Untranslated:[/yellow] {', '.join(result.untranslated)}")
    for warning in result.warnings:
        console.print(f"[yellow]warning:[/yellow] {warning}")


@cli.group()
def kory() -> None:
    """Character bible management."""
    pass


@kory.command("show")
@click.option("--path", "-p", "bible_path", default="characters/kory/bible.yaml")
def kory_show(bible_path: str) -> None:
    """Display the character bible."""
    path = Path(bible_path)
    if not path.exists():
        console.print(f"[red]Bible not found: {path}[/red]")
        sys.exit(1)

    bible = load_bible(path)
    console.print(f"[bold]{bible.name}[/bold] ({bible.name_arabic or '—'})")
    console.print(f"  Tagline:  {bible.tagline or '—'}")
    console.print(f"  Version:  {bible.bible_version}")
    console.print("\n  [bold]Personality:[/bold]")
    console.print(f"  {bible.personality.strip()[:200]}")
    console.print("\n  [bold]Catchphrases:[/bold]")
    for c in bible.catchphrases:
        console.print(f"    - {c}")
    console.print("\n  [bold]Visual:[/bold]")
    console.print(f"    Style: {bible.visual.art_style}")
    console.print(f"    Colors: {', '.join(bible.visual.color_palette)}")
    console.print(f"    Features: {bible.visual.facial_features[:100]}")
    console.print("\n  [bold]Voice:[/bold]")
    console.print(f"    Provider: {bible.voice.provider}")
    console.print(f"    Speaker: {bible.voice.speaker}")
    console.print(f"    Speed: {bible.voice.speed}")


@kory.command("validate")
@click.option("--path", "-p", "bible_path", default="characters/kory/bible.yaml")
def kory_validate(bible_path: str) -> None:
    """Validate a character bible."""
    path = Path(bible_path)
    if not path.exists():
        console.print(f"[red]Bible not found: {path}[/red]")
        sys.exit(1)

    try:
        bible = load_bible(path)
        # Validation passed if model_validate succeeds
        issues = []
        if not bible.personality:
            issues.append("Missing personality description")
        if not bible.visual.art_style:
            issues.append("Missing visual art style")
        if bible.voice.provider == "tbd":
            issues.append("Voice provider not set (TBD)")
        if bible.visual.reference_images:
            for ref in bible.visual.reference_images:
                if not Path(ref).exists():
                    issues.append(f"Reference image not found: {ref}")

        if issues:
            console.print("[yellow]Validation warnings:[/yellow]")
            for issue in issues:
                console.print(f"  - {issue}")
        else:
            console.print("[green]Bible is valid.[/green]")
    except Exception as e:
        console.print(f"[red]Validation failed: {e}[/red]")
        sys.exit(1)


# ── Asset commands ────────────────────────────────────────────────────────────


@cli.group()
def asset() -> None:
    """Asset registry management."""
    pass


@asset.command("list")
@click.option("--type", "-t", "asset_type", default=None)
@click.option("--episode", "-e", default=None)
@click.option("--json", "as_json", is_flag=True)
def asset_list(asset_type: str | None, episode: str | None, as_json: bool) -> None:
    """List tracked assets."""
    # For now, use in-memory registry (v0.2 will add SQLite persistence)
    registry = AssetRegistry()

    if as_json:
        data = [a.model_dump(mode="json") for a in registry.list_all()]
        console.print(json.dumps(data, indent=2))
        return

    assets = registry.list_all()
    if asset_type:
        assets = [a for a in assets if a.type == asset_type]
    if episode:
        assets = [a for a in assets if a.episode_id == episode]

    if not assets:
        console.print("[dim]No assets registered.[/dim]")
        return

    table = Table(title="Asset Registry")
    table.add_column("ID", style="cyan")
    table.add_column("Type")
    table.add_column("Episode")
    table.add_column("Character")
    table.add_column("Status")
    table.add_column("Path")

    for a in assets:
        table.add_row(
            a.id,
            a.type.value,
            a.episode_id or "—",
            a.character_id or "—",
            a.status.value,
            a.path,
        )

    console.print(table)


# ── Script commands ───────────────────────────────────────────────────────────


@cli.group()
def script() -> None:
    """Script generation and review."""
    pass


@script.command("generate")
@click.argument("brief")
@click.option("--episode", "-e", default="draft", help="Episode ID")
@click.option("--model", "-m", default="qwen2.5-coder:7b", help="LLM model")
def script_generate(brief: str, episode: str, model: str) -> None:
    """Generate a script from a brief text."""
    from kora.engines.script import OllamaScriptEngine

    engine = OllamaScriptEngine(model=model)
    script_result = engine.generate_from_brief(brief, {})

    console.print(f"[bold]Generated script for {episode}[/bold]")
    console.print(f"  Scenes: {len(script_result.scenes)}")
    console.print(f"  Hook: {script_result.hook or '(none)'}")
    console.print(f"  Punchline: {script_result.punchline or '(none)'}")
    console.print(f"  Duration: {script_result.total_duration:.1f}s")


@script.command("review")
@click.argument("episode")
def script_review(episode: str) -> None:
    """Run comedy review on a script."""
    from kora.engines.script import EpisodeScript, OllamaScriptEngine

    engine = OllamaScriptEngine()
    script_obj = EpisodeScript(episode_id=episode)
    review = engine.review_script(script_obj)

    console.print(f"[bold]Review for {episode}[/bold]")
    console.print(f"  Comedy:      {review.comedy_score}/10")
    console.print(f"  Relatability:{review.relatability_score}/10")
    console.print(f"  Hook:        {review.hook_effectiveness}/10")
    console.print(f"  Brand fit:   {'Yes' if review.brand_fit else 'No'}")
    console.print(f"  Approved:    {'Yes' if review.approved else 'No'}")


@script.command("shot-list")
@click.argument("script_file", type=click.Path(exists=True, dir_okay=False))
@click.option("--max-wan", default=5, help="Max WAN I2V clips in the shot list")
@click.option("--max-locations", default=5, help="Max unique locations")
@click.option("--output", "-o", default=None, help="Output JSON (default: alongside script)")
def script_shot_list(
    script_file: str, max_wan: int, max_locations: int, output: str | None
) -> None:
    """Generate a production shot list from a script JSON file.

    SCRIPT_FILE is an EpisodeScript JSON document. The shot list assigns a
    visual method (still_motion, wan_i2v, lip_sync) and timing per shot.
    """
    from kora.engines.script import EpisodeScript
    from kora.engines.shot_list import ShotListGenerator, ShotListRequest

    try:
        script_obj = EpisodeScript.model_validate_json(
            Path(script_file).read_text(encoding="utf-8")
        )
    except Exception as e:
        console.print(f"[red]Failed to load script: {e}[/red]")
        sys.exit(1)

    generator = ShotListGenerator(max_wan_clips=max_wan, max_locations=max_locations)
    result = generator.generate(
        ShotListRequest(script=script_obj, max_wan_clips=max_wan, max_locations=max_locations)
    )

    out_path = Path(output) if output else Path(script_file).with_suffix(".shots.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")

    table = Table(title=f"Shot list — {result.episode_id}")
    table.add_column("Shot", style="cyan")
    table.add_column("Beat")
    table.add_column("Method", style="magenta")
    table.add_column("Dur", justify="right")
    for shot in result.shots:
        table.add_row(shot.id, shot.beat, shot.visual_method.value, f"{shot.duration_seconds:.1f}s")
    console.print(table)
    console.print(
        f"  Shots: {len(result.shots)}  WAN I2V: {result.wan_clip_count}  "
        f"Lip-sync: {result.lip_sync_count}"
    )
    console.print(f"  Total duration: {result.total_duration:.1f}s")
    for risk in result.risks:
        console.print(f"  [yellow]risk:[/yellow] {risk}")
    console.print(f"[bold green]Saved:[/bold green] {out_path}")


# ── Timeline commands ─────────────────────────────────────────────────────────


@cli.group()
def timeline() -> None:
    """Timeline management and rendering."""
    pass


@timeline.command("show")
@click.argument("episode")
def timeline_show(episode: str) -> None:
    """Show timeline info for an episode."""
    from pathlib import Path

    from kora.engines.timeline import Timeline

    # Look for timeline.json in the episode output directory
    candidates = [
        Path("projects/.kora/outputs") / episode / "timeline.json",
        Path("projects/.kora/outputs") / episode / "render" / "timeline.json",
        Path(episode) / "timeline.json",
    ]

    timeline_path = None
    for p in candidates:
        if p.exists():
            timeline_path = p
            break

    if not timeline_path:
        console.print(f"[yellow]No timeline.json found for '{episode}'[/yellow]")
        console.print("Searched:")
        for c in candidates:
            console.print(f"  {c}")
        return

    try:
        tl = Timeline.model_validate_json(timeline_path.read_text(encoding="utf-8"))
    except Exception as e:
        console.print(f"[red]Failed to parse timeline: {e}[/red]")
        return

    console.print(f"[bold]Timeline: {episode}[/bold]")
    console.print(f"  Path: {timeline_path}")
    console.print(f"  FPS: {tl.fps}")
    console.print(f"  Resolution: {tl.resolution[0]}x{tl.resolution[1]}")
    console.print(f"  Tracks: {len(tl.tracks)}")
    console.print(f"  Duration: {tl.duration_frames} frames ({tl.duration_seconds:.1f}s)")
    console.print(f"  Subtitles: {len(tl.subtitles)}")

    for track in tl.tracks:
        clip_count = len(track.clips)
        console.print(
            f"    [{track.type.value}] {track.name or track.id}: "
            f"{clip_count} clip{'s' if clip_count != 1 else ''}"
        )


@timeline.command("validate")
@click.argument("episode")
def timeline_validate(episode: str) -> None:
    """Validate timeline structure."""
    from pathlib import Path

    from kora.engines.qc import QCEngine
    from kora.engines.timeline import Timeline

    # Look for timeline.json in the episode output directory
    candidates = [
        Path("projects/.kora/outputs") / episode / "timeline.json",
        Path("projects/.kora/outputs") / episode / "render" / "timeline.json",
        Path(episode) / "timeline.json",
    ]

    timeline_path = None
    for p in candidates:
        if p.exists():
            timeline_path = p
            break

    if not timeline_path:
        console.print(f"[yellow]No timeline.json found for '{episode}'[/yellow]")
        console.print("Searched:")
        for c in candidates:
            console.print(f"  {c}")
        return

    try:
        tl = Timeline.model_validate_json(timeline_path.read_text(encoding="utf-8"))
    except Exception as e:
        console.print(f"[red]Failed to parse timeline: {e}[/red]")
        return

    # Convert timeline to dict for QC engine
    timeline_dict = {
        "tracks": [{"id": t.id, "type": t.type.value, "clips": len(t.clips)} for t in tl.tracks],
        "fps": tl.fps,
        "resolution": list(tl.resolution),
        "duration_frames": tl.duration_frames,
        "subtitle_count": len(tl.subtitles),
    }

    engine = QCEngine()
    report = engine.check_timeline(timeline_dict)

    if report.status.value == "PASS":
        console.print(f"[green]Timeline {episode}: PASS[/green]")
    else:
        console.print(f"[red]Timeline {episode}: FAIL[/red]")
        for f in report.findings:
            console.print(f"  [{f.severity.value}] {f.rule_id}: {f.message}")


# ── QC commands ───────────────────────────────────────────────────────────────


@cli.group()
def qc() -> None:
    """Quality control checks."""
    pass


@qc.command("check")
@click.argument("path", type=click.Path(exists=False))
@click.option("--type", "-t", "check_type", default="file", help="Check type: file, timeline")
def qc_check(path: str, check_type: str) -> None:
    """Run QC checks on a file or artifact."""
    from kora.engines.qc import QCEngine

    engine = QCEngine()

    if check_type == "file":
        report = engine.check_file(Path(path))
    else:
        console.print(f"[yellow]Unknown check type: {check_type}[/yellow]")
        return

    if report.status.value == "PASS":
        console.print(f"[green]QC: PASS[/green] ({path})")
    else:
        console.print(f"[red]QC: FAIL[/red] ({path})")
        for f in report.findings:
            console.print(f"  [{f.severity.value}] {f.rule_id}: {f.message}")


@qc.command("rules")
@click.option("--category", "-c", default=None)
def qc_rules(category: str | None) -> None:
    """List QC rules."""
    from kora.engines.qc import QCEngine

    engine = QCEngine()
    rules = engine.get_rules(category)

    table = Table(title="QC Rules")
    table.add_column("ID", style="cyan")
    table.add_column("Name")
    table.add_column("Category")
    table.add_column("Severity")

    for r in rules:
        sev_style = {"BLOCKER": "red", "ERROR": "red", "WARNING": "yellow", "INFO": "dim"}.get(
            r.severity.value, ""
        )
        table.add_row(r.id, r.name, r.category, f"[{sev_style}]{r.severity.value}[/{sev_style}]")

    console.print(table)


# ── Episode assembly commands ─────────────────────────────────────────────────


@cli.group()
def episode() -> None:
    """Episode assembly pipeline."""
    pass


@episode.command("assemble")
@click.argument("brief")
@click.option("--episode-id", "-e", default="ep001", help="Episode ID")
@click.option("--speaker", "-s", default="ar-EG-ShakirNeural", help="TTS speaker")
@click.option("--output", "-o", default="projects/.kora/outputs", help="Output directory")
@click.option("--video", is_flag=True, help="Enable AI video generation (Wan 2.2)")
@click.option("--dry-run", is_flag=True, help="Show what would be assembled without executing")
def episode_assemble(
    brief: str, episode_id: str, speaker: str, output: str, video: bool, dry_run: bool
) -> None:
    """Assemble an episode from a brief (script → TTS → video → timeline)."""
    from kora.pipeline.assembler import AssemblyConfig, EpisodeAssembler

    if dry_run:
        console.print(f"[bold yellow]DRY RUN[/bold yellow] — would assemble episode {episode_id}")
        console.print(f"  Brief:      {brief}")
        console.print(f"  Speaker:    {speaker}")
        console.print(f"  Output dir: {output}")
        console.print(f"  Video gen:  {'enabled' if video else 'disabled'}")
        console.print("  Steps:      script → review → tts → video → timeline")
        return

    console.print(f"[bold]Assembling episode {episode_id}...[/bold]\n")

    config = AssemblyConfig(
        episode_id=episode_id,
        output_dir=output,
        tts_speaker=speaker,
        enable_video_generation=video,
    )
    assembler = EpisodeAssembler(config)

    steps = ["Script generation", "Comedy review", "TTS synthesis"]
    if video:
        steps.append("Video generation (Wan 2.2)")
    steps.append("Timeline build")
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Assembling...", total=len(steps))

        # Wire TTS progress callback
        def _tts_progress(completed: int, total: int) -> None:
            pct = completed / total if total > 0 else 0
            progress.update(
                task, completed=2 + pct, description=f"[green]✓[/green] TTS ({completed}/{total})"
            )

        # Wire video generation progress callback
        def _video_progress(pct: float) -> None:
            progress.update(
                task, completed=3 + pct, description=f"[green]✓[/green] Video ({int(pct * 100)}%)"
            )

        assembler.on_tts_progress = _tts_progress
        assembler.on_video_progress = _video_progress
        result = assembler.assemble_from_brief(brief)

        # Advance bar to reflect completed steps
        progress.update(task, completed=len(result.steps_completed))

    # Report results
    console.print("[bold]Pipeline Steps:[/bold]")
    for step in result.steps_completed:
        console.print(f"  [green]✓[/green] {step}")

    if result.script:
        console.print("\n[bold]Script:[/bold]")
        console.print(f"  Scenes: {len(result.script.scenes)}")
        console.print(f"  Hook: {result.script.hook or '(none)'}")
        console.print(f"  Punchline: {result.script.punchline or '(none)'}")

    if result.review:
        console.print("\n[bold]Review:[/bold]")
        console.print(f"  Comedy: {result.review.comedy_score}/10")
        console.print(f"  Approved: {'Yes' if result.review.approved else 'No'}")

    if result.tts_result:
        console.print("\n[bold]TTS:[/bold]")
        console.print(f"  Segments: {len(result.tts_result.segments)}")
        console.print(f"  Duration: {result.tts_result.total_duration:.1f}s")

    if result.video_results:
        console.print("\n[bold]Video Generation:[/bold]")
        success = sum(1 for r in result.video_results if r.success)
        console.print(f"  Generated: {success}/{len(result.video_results)} clips")
        total_duration = sum(r.duration_seconds for r in result.video_results if r.success)
        console.print(f"  Total duration: {total_duration:.1f}s")

    if result.timeline:
        console.print("\n[bold]Timeline:[/bold]")
        console.print(f"  Tracks: {len(result.timeline.tracks)}")
        frames = result.timeline.duration_frames
        secs = result.timeline.duration_seconds
        console.print(f"  Duration: {frames} frames ({secs:.1f}s)")

    if result.success:
        console.print("\n[bold green]Assembly complete![/bold green]")
    else:
        console.print(f"\n[bold red]Assembly failed: {result.error}[/bold red]")
        sys.exit(1)


@episode.command("status")
@click.argument("episode_id")
def episode_status(episode_id: str) -> None:
    """Show assembly status for an episode."""
    from pathlib import Path

    output_dir = Path("projects/.kora/outputs") / episode_id
    if not output_dir.exists():
        console.print(f"[yellow]No output found for {episode_id}[/yellow]")
        return

    console.print(f"[bold]Episode: {episode_id}[/bold]")

    # Check for artifacts
    audio_dir = output_dir / "audio"
    if audio_dir.exists():
        audio_files = list(audio_dir.glob("*.mp3"))
        console.print(f"  Audio: {len(audio_files)} files")
    else:
        console.print("  Audio: not generated")

    timeline_file = output_dir / "timeline.json"
    if timeline_file.exists():
        console.print("  Timeline: present")
    else:
        console.print("  Timeline: not built")


@episode.command("render")
@click.argument("episode_id")
@click.option("--output", "-o", default=None, help="Output video path")
@click.option("--fps", default=30, help="Video FPS")
@click.option("--gpu", is_flag=True, help="Use NVENC GPU encoding (RTX 5000)")
@click.option("--dry-run", is_flag=True, help="Show FFmpeg command without executing")
def episode_render(episode_id: str, output: str | None, fps: int, gpu: bool, dry_run: bool) -> None:
    """Render episode audio to MP4 video."""
    from pathlib import Path

    from kora.engines.video import VideoAssembler, VideoConfig, detect_nvenc

    output_dir = Path("projects/.kora/outputs") / episode_id
    timeline_file = output_dir / "timeline.json"
    audio_dir = output_dir / "audio"

    if output is None:
        output = str(output_dir / f"{episode_id}.mp4")

    # Route to TimelineCompiler when timeline.json exists (proper filter graphs)
    if timeline_file.exists():
        _render_with_compiler(episode_id, timeline_file, output, fps, gpu, dry_run)
        return

    # Fallback: simple audio concat via VideoAssembler
    if not audio_dir.exists():
        console.print(f"[red]No audio or timeline found for {episode_id}[/red]")
        sys.exit(1)

    audio_files = sorted(audio_dir.glob("*.mp3"))
    if not audio_files:
        console.print(f"[red]No audio files found in {audio_dir}[/red]")
        sys.exit(1)

    use_gpu = gpu and detect_nvenc()
    codec_label = "h264_nvenc (GPU)" if use_gpu else "libx264 (CPU)"

    if dry_run:
        console.print(f"[bold yellow]DRY RUN[/bold yellow] — would render episode {episode_id}")
        console.print(f"  Audio files: {len(audio_files)}")
        for f in audio_files:
            console.print(f"    - {f.name}")
        console.print(f"  Output:      {output}")
        console.print(f"  Codec:       {codec_label}")
        console.print(f"  FPS:         {fps}")
        return

    console.print(f"[bold]Rendering {len(audio_files)} audio files to video...[/bold]")
    console.print(f"  Codec: {codec_label}")

    config = VideoConfig(fps=fps, use_gpu=use_gpu)
    assembler = VideoAssembler(config)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Rendering...", total=100)

        def _render_progress(pct: float) -> None:
            progress.update(task, completed=int(pct * 100))

        if len(audio_files) == 1:
            result = assembler.assemble_from_audio(
                audio_path=str(audio_files[0]),
                output_path=output,
                progress_callback=_render_progress,
            )
        else:
            result = assembler.assemble_timeline(
                audio_files=[str(f) for f in audio_files],
                output_path=output,
                progress_callback=_render_progress,
            )
        progress.update(task, completed=100, description="[green]✓[/green] Render complete")

    if result.success:
        console.print("[bold green]Video rendered![/bold green]")
        console.print(f"  Output: {result.output_path}")
        console.print(f"  Duration: {result.duration_seconds:.1f}s")
        console.print(f"  Size: {result.file_size_bytes / 1024:.1f} KB")
    else:
        console.print(f"[red]Render failed: {result.error}[/red]")
        sys.exit(1)


def _render_with_compiler(
    episode_id: str,
    timeline_file: Path,
    output: str,
    fps: int,
    gpu: bool,
    dry_run: bool,
) -> None:
    """Render using TimelineCompiler with proper filter graphs."""
    import json

    from kora.engines.compiler import CompilerConfig, TimelineCompiler
    from kora.engines.timeline import Timeline
    from kora.engines.video import detect_nvenc

    timeline_data = json.loads(timeline_file.read_text(encoding="utf-8"))
    timeline = Timeline(**timeline_data)

    use_gpu = gpu and detect_nvenc()
    codec_label = "h264_nvenc (GPU)" if use_gpu else "libx264 (CPU)"

    config = CompilerConfig(fps=fps, use_gpu=use_gpu)
    compiler = TimelineCompiler(config)

    if dry_run:
        console.print(f"[bold yellow]DRY RUN[/bold yellow] — TimelineCompiler for {episode_id}")
        console.print(f"  Tracks:     {len(timeline.tracks)}")
        console.print(f"  Resolution: {timeline.resolution}")
        console.print(f"  Duration:   {timeline.duration_seconds:.1f}s")
        console.print(f"  Output:     {output}")
        console.print(f"  Codec:      {codec_label}")
        cmd_str = compiler.preview_command(timeline, output)
        console.print(f"\n[bold]FFmpeg command:[/bold]\n{cmd_str}")
        return

    console.print("[bold]Compiling timeline with filter graphs...[/bold]")
    console.print(f"  Tracks: {len(timeline.tracks)} | Codec: {codec_label}")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Compiling...", total=100)

        def _compile_progress(pct: float) -> None:
            progress.update(task, completed=int(pct * 100))

        result = compiler.compile(timeline, output)
        progress.update(task, completed=100, description="[green]✓[/green] Compile complete")

    if result.success:
        console.print("[bold green]Timeline compiled![/bold green]")
        console.print(f"  Output: {result.output_path}")
        console.print(f"  Duration: {result.duration_seconds:.1f}s")
        console.print(f"  Size: {result.file_size_bytes / 1024:.1f} KB")
    else:
        console.print(f"[red]Compile failed: {result.error}[/red]")
        if result.ffmpeg_stderr:
            console.print(f"[dim]{result.ffmpeg_stderr[:500]}[/dim]")
        sys.exit(1)


@episode.command("subtitle")
@click.argument("episode_id")
@click.option(
    "--format",
    "-f",
    "fmt",
    default="ass",
    type=click.Choice(["ass", "srt"]),
    help="Subtitle format",
)
@click.option("--output", "-o", default=None, help="Output file path")
@click.option("--font-size", default=48, help="Font size")
@click.option("--no-rtl", is_flag=True, help="Disable RTL override for Arabic")
def episode_subtitle(
    episode_id: str, fmt: str, output: str | None, font_size: int, no_rtl: bool
) -> None:
    """Generate subtitles from episode script and timeline."""
    from pathlib import Path

    from kora.engines.script import EpisodeScript
    from kora.engines.subtitle import SubtitleConfig, SubtitleGenerator

    output_dir = Path("projects/.kora/outputs") / episode_id
    script_file = output_dir / "script.json"

    if not script_file.exists():
        console.print(
            f"[red]No script found for {episode_id}. Run 'kora episode assemble' first.[/red]"
        )
        sys.exit(1)

    # Load script
    script_data = json.loads(script_file.read_text(encoding="utf-8"))
    script = EpisodeScript(**script_data)

    # Load TTS timing if available
    tts_result = None
    audio_dir = output_dir / "audio"
    tts_meta = audio_dir / "tts_result.json"
    if tts_meta.exists():
        from kora.engines.tts import TTSResult

        tts_data = json.loads(tts_meta.read_text(encoding="utf-8"))
        tts_result = TTSResult(**tts_data)

    # Generate subtitles
    config = SubtitleConfig(font_size=font_size, rtl=not no_rtl)
    generator = SubtitleGenerator(config)
    track = generator.generate_from_script(script, tts_result)

    # Save subtitle file
    if fmt == "ass":
        suffix = ".ass"
    else:
        suffix = ".srt"

    if output is None:
        output = str(output_dir / f"{episode_id}{suffix}")

    output_path = Path(output)
    if fmt == "ass":
        generator.save_ass(track, output_path)
    else:
        generator.save_srt(track, output_path)

    console.print("[bold green]Subtitles generated![/bold green]")
    console.print(f"  Format: {fmt.upper()}")
    console.print(f"  Entries: {track.total_entries}")
    console.print(f"  Duration: {track.duration_seconds:.1f}s")
    console.print(f"  Output: {output_path}")


@episode.command("publish")
@click.argument("episode_id")
@click.option(
    "--platform",
    "-p",
    "platforms",
    multiple=True,
    type=click.Choice(
        [
            "youtube",
            "tiktok",
            "instagram_reels",
            "instagram_post",
            "twitter",
            "threads",
            "snapchat",
        ]
    ),
    help="Target platforms (default: all)",
)
@click.option("--title", "-t", default=None, help="Episode title")
@click.option("--tags", default=None, help="Comma-separated tags")
def episode_publish(
    episode_id: str, platforms: tuple[str, ...], title: str | None, tags: str | None
) -> None:
    """Export episode for publishing platforms."""
    from pathlib import Path

    from kora.engines.publishing import Platform, PublishingEngine

    output_dir = Path("projects/.kora/outputs") / episode_id
    video_path = output_dir / f"{episode_id}.mp4"

    if not video_path.exists():
        console.print(
            f"[red]No video found for {episode_id}. Run 'kora episode render' first.[/red]"
        )
        sys.exit(1)

    # Generate metadata
    engine = PublishingEngine()
    tag_list = tags.split(",") if tags else []
    metadata = engine.generate_metadata(episode_id, title or "", tags=tag_list)

    # Export to platforms
    target_platforms = [Platform(p) for p in platforms] if platforms else list(Platform)

    console.print(
        f"[bold]Exporting {episode_id} to {len(target_platforms)} platform(s)...[/bold]\n"
    )

    for platform in target_platforms:
        result = engine.export_for_platform(video_path, platform, metadata)
        if result.success:
            console.print(f"  [green]✓[/green] {platform.value}: {result.output_path}")
        else:
            console.print(f"  [red]✗[/red] {platform.value}: {result.error}")


# ── Batch processing commands ─────────────────────────────────────────────────


@cli.group()
def batch() -> None:
    """Batch processing for multiple episodes."""
    pass


@batch.command("create")
@click.argument("name")
@click.argument("briefs", nargs=-1, required=True)
@click.option("--output", "-o", default="projects/.kora/batch", help="Output directory")
def batch_create(name: str, briefs: tuple[str, ...], output: str) -> None:
    """Create a new batch job from brief files."""
    from kora.engines.batch import BatchConfig, BatchProcessor

    config = BatchConfig(output_dir=output)
    processor = BatchProcessor(config)
    batch_job = processor.create_batch(name, list(briefs))
    path = processor.save_batch(batch_job)

    console.print("[bold green]Batch created![/bold green]")
    console.print(f"  ID: {batch_job.id}")
    console.print(f"  Episodes: {batch_job.total_episodes}")
    console.print(f"  Saved: {path}")


@batch.command("list")
@click.option("--output", "-o", default="projects/.kora/batch", help="Batch directory")
def batch_list(output: str) -> None:
    """List all batch jobs."""
    from kora.engines.batch import BatchConfig, BatchProcessor

    config = BatchConfig(output_dir=output)
    processor = BatchProcessor(config)
    batches = processor.list_batches()

    if not batches:
        console.print("[yellow]No batch jobs found.[/yellow]")
        return

    console.print("[bold]Batch Jobs:[/bold]\n")
    for b in batches:
        console.print(f"  {b['id']}: {b['name']} - {b['status']} ({b['progress']})")


# ── Character consistency commands ────────────────────────────────────────────


@cli.group()
def character() -> None:
    """Character consistency management."""
    pass


@character.command("list")
def character_list() -> None:
    """List all registered characters."""
    from kora.engines.character import CharacterRegistry

    registry = CharacterRegistry()
    characters = registry.list_characters()

    if not characters:
        console.print("[yellow]No characters registered.[/yellow]")
        return

    console.print("[bold]Characters:[/bold]\n")
    for char in characters:
        outfits = len(char.outfits)
        refs = len(char.reference_images)
        voice = "Yes" if char.voice_id else "No"
        console.print(f"  {char.id}: {char.name} ({outfits} outfits, {refs} refs, voice: {voice})")


@character.command("add")
@click.argument("character_id")
@click.argument("name")
@click.option("--name-arabic", default="", help="Arabic name")
@click.option("--description", default="", help="Character description")
def character_add(character_id: str, name: str, name_arabic: str, description: str) -> None:
    """Add a new character."""
    from kora.engines.character import CharacterProfile, CharacterRegistry

    registry = CharacterRegistry()
    profile = CharacterProfile(
        id=character_id,
        name=name,
        name_arabic=name_arabic,
        description=description,
    )
    registry.add_character(profile)
    console.print(f"[green]Character '{name}' added![/green]")


@character.command("validate")
@click.argument("character_id")
def character_validate(character_id: str) -> None:
    """Validate character for consistent generation."""
    from kora.engines.character import CharacterRegistry

    registry = CharacterRegistry()
    issues = registry.validate_consistency(character_id)

    if not issues:
        console.print(f"[green]{character_id}: Ready for consistent generation![/green]")
    else:
        console.print(f"[yellow]{character_id} has {len(issues)} issue(s):[/yellow]")
        for issue in issues:
            console.print(f"  - {issue}")


# ── Dashboard commands ────────────────────────────────────────────────────────


@cli.group()
def video() -> None:
    """Video generation with Wan 2.2 AI model."""
    pass


@video.command("generate")
@click.argument("prompt")
@click.option("--output", "-o", default=None, help="Output video path")
@click.option("--width", "-W", default=832, help="Video width")
@click.option("--height", "-H", default=480, help="Video height")
@click.option("--frames", "-f", default=49, help="Number of frames (~2s at 24fps)")
@click.option("--steps", "-s", default=20, help="Inference steps")
@click.option("--seed", default=42, help="Random seed (-1 for random)")
@click.option(
    "--image", "-i", default=None, help="Input image for image-to-video mode (recommended)"
)
@click.option("--fps", default=24, help="Output FPS")
def video_generate(
    prompt: str,
    output: str,
    width: int,
    height: int,
    frames: int,
    steps: int,
    seed: int,
    image: str | None,
    fps: int,
) -> None:
    """Generate a video clip from a text prompt (or image + prompt for I2V).

    I2V mode (recommended): provide an approved character keyframe with --image.
    The motion prompt describes MOVEMENT only, not character identity.

    Example (I2V):
      kora video generate "subtle blink, slight head turn" -i hamza_keyframe.png

    Example (T2V):
      kora video generate "stadium exterior, rain, lights" --frames 49
    """
    from kora.engines.wan_video import VideoGenConfig, VideoGenMode, VideoGenRequest, WanVideoEngine

    mode_label = "Image-to-Video" if image else "Text-to-Video"
    console.print(f"[bold]Generating video with Wan 2.2 ({mode_label})...[/bold]\n")
    console.print(f"  Prompt: {prompt[:80]}...")
    console.print(f"  Size: {width}x{height}")
    console.print(f"  Frames: {frames} (~{frames / fps:.1f}s at {fps}fps)")
    console.print(f"  Steps: {steps}")
    if image:
        console.print(f"  Input image: {image}")

    config = VideoGenConfig(default_fps=fps)
    engine = WanVideoEngine(config=config)

    if not engine.check_health():
        console.print("[red]Wan 2.2 engine not available.[/red]")
        console.print("  1. Start ComfyUI: cd D:\\AI\\ComfyUI && python main.py --listen")
        console.print("  2. Verify: kora video health")
        sys.exit(1)

    mode = VideoGenMode.IMAGE_TO_VIDEO if image else VideoGenMode.TEXT_TO_VIDEO
    request = VideoGenRequest(
        id="cli_generate",
        prompt=prompt,
        mode=mode,
        input_image=image,
        width=width,
        height=height,
        num_frames=frames,
        num_inference_steps=steps,
        cfg_scale=5.0,
        seed=seed if seed >= 0 else 42,
        fps=fps,
        output_path=output,
    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Generating...", total=None)
        result = engine.generate_video(request)
        progress.update(task, completed=1, description="[green]✓[/green] Complete")

    if result.success:
        console.print("\n[bold green]Video generated![/bold green]")
        console.print(f"  Output: {result.output_path}")
        console.print(f"  Duration: {result.duration_seconds:.1f}s")
        console.print(f"  Generation time: {result.generation_time:.1f}s")
    else:
        console.print(f"\n[red]Generation failed: {result.error}[/red]")
        sys.exit(1)


@video.command("batch")
@click.argument("prompts_file", type=click.File("r"))
@click.option("--output-dir", "-o", default="projects/.kora/outputs/video", help="Output directory")
@click.option("--width", "-W", default=832, help="Video width")
@click.option("--height", "-H", default=480, help="Video height")
def video_batch(prompts_file, output_dir: str, width: int, height: int) -> None:
    """Batch generate videos from a file (one prompt per line)."""
    from kora.engines.wan_video import VideoGenConfig, VideoGenRequest, WanVideoEngine

    prompts = [line.strip() for line in prompts_file if line.strip()]
    if not prompts:
        console.print("[red]No prompts found in file[/red]")
        sys.exit(1)

    console.print(f"[bold]Batch generating {len(prompts)} videos...[/bold]\n")

    config = VideoGenConfig(default_width=width, default_height=height)
    engine = WanVideoEngine(config=config)

    if not engine.check_health():
        console.print("[red]Wan 2.2 engine not available. Start ComfyUI first.[/red]")
        sys.exit(1)

    from pathlib import Path

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    requests = [
        VideoGenRequest(
            id=f"batch_{i:03d}",
            prompt=prompt,
            width=width,
            height=height,
            output_path=str(out_dir / f"batch_{i:03d}.mp4"),
        )
        for i, prompt in enumerate(prompts)
    ]

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Generating...", total=len(requests))

        def _progress(pct: float) -> None:
            progress.update(task, completed=int(pct * len(requests)))

        results = engine.generate_scene_videos(requests, out_dir)
        progress.update(task, completed=len(requests))

    success = sum(1 for r in results if r.success)
    console.print(f"\n[bold green]{success}/{len(results)} videos generated![/bold green]")


@video.command("i2v-batch")
@click.argument("manifest", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "--output-dir", "-o", default="projects/.kora/outputs/video/i2v", help="Output directory"
)
@click.option("--width", "-W", default=832, help="Video width")
@click.option("--height", "-H", default=480, help="Video height")
@click.option("--frames", "-f", default=49, help="Frames per clip (~2s at 24fps)")
@click.option("--steps", "-s", default=15, help="Inference steps")
@click.option("--seed", default=42, help="Base seed (items may override)")
@click.option("--fps", default=24, help="Output FPS")
@click.option(
    "--negative",
    default=(
        "low quality, blurry, distorted, exaggerated movement, scene changes, "
        "flicker, jitter, deformed anatomy"
    ),
    help="Negative prompt",
)
def video_i2v_batch(
    manifest: str,
    output_dir: str,
    width: int,
    height: int,
    frames: int,
    steps: int,
    seed: int,
    fps: int,
    negative: str,
) -> None:
    """Batch image-to-video from a JSON manifest.

    MANIFEST is a JSON list (or {"items": [...]}) of entries:

    \b
      {"id": "ep01_s01_shot02",
       "image": "path/to/keyframe.png",
       "prompt": "subtle breathing, slight head turn",
       "seed": 7}

    The image should be an approved keyframe; the prompt describes MOVEMENT only.
    """
    from kora.engines.wan_video import VideoGenConfig, VideoGenMode, VideoGenRequest, WanVideoEngine

    try:
        raw = json.loads(Path(manifest).read_text(encoding="utf-8"))
    except Exception as e:
        console.print(f"[red]Invalid manifest JSON: {e}[/red]")
        sys.exit(1)
    items = raw.get("items") if isinstance(raw, dict) else raw
    if not isinstance(items, list) or not items:
        console.print("[red]Manifest must be a non-empty list of items[/red]")
        sys.exit(1)

    errors = []
    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"item {idx}: not an object")
            continue
        missing = [k for k in ("id", "image", "prompt") if not item.get(k)]
        if missing:
            errors.append(f"item {idx}: missing {', '.join(missing)}")
        elif not Path(str(item["image"])).exists():
            errors.append(f"item {idx}: image not found: {item['image']}")
    if errors:
        for err in errors:
            console.print(f"[red]{err}[/red]")
        sys.exit(1)

    engine = WanVideoEngine(
        config=VideoGenConfig(default_width=width, default_height=height, default_fps=fps)
    )
    if not engine.check_health():
        console.print("[red]Wan 2.2 engine not available. Start ComfyUI first.[/red]")
        sys.exit(1)

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    console.print(
        f"[bold]I2V batch: {len(items)} clips ({width}x{height}, {frames} frames)…[/bold]\n"
    )

    results = []
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Generating...", total=len(items))
        for idx, item in enumerate(items):
            item_seed = int(item.get("seed", seed))
            request = VideoGenRequest(
                id=str(item["id"]),
                prompt=str(item["prompt"]),
                negative_prompt=str(item.get("negative", negative)),
                mode=VideoGenMode.IMAGE_TO_VIDEO,
                input_image=str(item["image"]),
                width=width,
                height=height,
                num_frames=int(item.get("frames", frames)),
                num_inference_steps=steps,
                cfg_scale=5.0,
                seed=item_seed,
                fps=fps,
                output_path=str(out_dir / f"{item['id']}.mp4"),
            )
            result = engine.generate_video(request)
            results.append((str(item["id"]), result))
            mark = "[green]✓[/green]" if result.success else "[red]✗[/red]"
            progress.update(task, completed=idx + 1, description=f"{mark} {item['id']}")

    ok = [(item_id, r) for item_id, r in results if r.success]
    fail = [(item_id, r) for item_id, r in results if not r.success]
    console.print(f"\n[bold green]{len(ok)}/{len(results)} clips generated[/bold green]")
    for item_id, r in fail:
        console.print(f"  [red]failed:[/red] {item_id}: {r.error}")
    if not ok:
        sys.exit(1)


@video.command("health")
def video_health() -> None:
    """Check Wan 2.2 video generation health with VRAM status."""
    import subprocess

    from kora.engines.wan_video import VideoGenConfig, WanVideoEngine

    config = VideoGenConfig()
    engine = WanVideoEngine(config=config)

    console.print("[bold]Wan 2.2 Video Generation Health[/bold]\n")

    if engine.check_health():
        console.print("[green]✓[/green] Wan 2.2 engine available")
        console.print(f"  Model: {config.model_path}")
        console.print(f"  Device: {config.device}")
        console.print(f"  Default resolution: {config.default_width}x{config.default_height}")
    else:
        console.print("[red]✗[/red] Wan 2.2 engine not available")
        console.print("\n[bold]Setup instructions:[/bold]")
        console.print("  1. Start ComfyUI:")
        console.print("     cd D:\\AI\\ComfyUI && python main.py --listen")
        console.print("  2. Verify models exist:")
        console.print(
            "     D:\\AI\\ComfyUI\\models\\diffusion_models\\wan2.2_ti2v_5B_fp16.safetensors"
        )
        console.print(
            "     D:\\AI\\ComfyUI\\models\\text_encoders\\umt5_xxl_fp8_e4m3fn_scaled.safetensors"
        )
        console.print("     D:\\AI\\ComfyUI\\models\\vae\\wan2.2_vae.safetensors")

    # VRAM status
    console.print("\n[bold]GPU / VRAM Status:[/bold]")
    try:
        result = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.used,memory.total,temperature.gpu,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=5.0,
        )
        if result.returncode == 0:
            parts = result.stdout.strip().split(", ")
            if len(parts) >= 5:
                name = parts[0]
                vram_used = float(parts[1])
                vram_total = float(parts[2])
                temp = parts[3]
                util = parts[4]
                pct = (vram_used / vram_total * 100) if vram_total > 0 else 0
                color = "green" if pct < 80 else "yellow" if pct < 95 else "red"
                console.print(f"  GPU: {name}")
                console.print(
                    f"  VRAM: [{color}]{vram_used:.0f} / {vram_total:.0f} MB ({pct:.0f}%)[/{color}]"
                )
                console.print(f"  Temperature: {temp}°C")
                console.print(f"  Utilization: {util}%")
            else:
                console.print("  [yellow]Could not parse nvidia-smi output[/yellow]")
        else:
            console.print("  [yellow]nvidia-smi not available[/yellow]")
    except FileNotFoundError:
        console.print("  [yellow]nvidia-smi not found — install NVIDIA drivers[/yellow]")
    except Exception as e:
        console.print(f"  [yellow]Error running nvidia-smi: {e}[/yellow]")


@cli.command()
def analytics() -> None:
    """Show analytics summary across all episodes."""
    from kora.engines.analytics import AnalyticsEngine

    engine = AnalyticsEngine()
    stats = engine.get_aggregate_stats()

    if not stats:
        console.print("[yellow]No analytics data found. Publish episodes first.[/yellow]")
        return

    console.print("[bold]Analytics Summary[/bold]\n")
    console.print(f"  Episodes: {stats.get('total_episodes', 0)}")
    console.print(f"  Total Views: {stats.get('total_views', 0):,}")
    console.print(f"  Avg CTR: {stats.get('avg_ctr', 0):.1f}%")
    console.print(f"  Avg Retention: {stats.get('avg_retention', 0):.1f}%")
    console.print(f"  Avg Engagement: {stats.get('avg_engagement_rate', 0):.1f}%")


@cli.command()
@click.option("--host", default="127.0.0.1", help="Host to bind to")
@click.option("--port", default=8000, help="Port to bind to")
@click.option("--reload", is_flag=True, help="Enable auto-reload")
def serve(host: str, port: int, reload: bool) -> None:
    """Start the عالم الكورة API server."""
    import uvicorn

    console.print(f"[bold]Starting عالم الكورة API on {host}:{port}...[/bold]\n")
    console.print(f"  Docs: http://{host}:{port}/docs")
    console.print(f"  Health: http://{host}:{port}/health\n")

    uvicorn.run(
        "kora.apps.api.main:app",
        host=host,
        port=port,
        reload=reload,
    )


@cli.command()
def dashboard() -> None:
    """Show system dashboard — overview of all components."""
    from kora.core.hardware import detect_system_info
    from kora.core.providers import check_comfyui, check_ollama

    console.print("[bold]عالم الكورة Dashboard[/bold]\n")

    # System
    info = detect_system_info()
    console.print("[bold]System:[/bold]")
    console.print(f"  GPU: {info.gpu.name} ({info.gpu.vram_total_gb:.1f} GB)")
    console.print(f"  RAM: {info.total_ram_gb:.1f} GB")
    console.print(f"  Disk: {info.disk_free_gb:.1f} GB free")

    # Providers
    console.print("\n[bold]Providers:[/bold]")
    ollama = check_ollama()
    if ollama.available:
        console.print(f"  Ollama: [green]UP[/green] ({len(ollama.models)} models)")
    else:
        console.print("  Ollama: [red]DOWN[/red]")

    comfy = check_comfyui()
    if comfy.available:
        console.print("  ComfyUI: [green]UP[/green]")
    else:
        console.print("  ComfyUI: [red]DOWN[/red]")

    # Engines
    console.print("\n[bold]Engines:[/bold]")
    console.print("  Script: OllamaScriptEngine")
    console.print("  TTS: EdgeTTSEngine (wired)")
    console.print("  Visual: ComfyUIVisualEngine")
    console.print("  QC: QCEngine (14 rules)")

    # Stats
    console.print("\n[bold]Stats:[/bold]")
    from pathlib import Path

    output_dir = Path("projects/.kora/outputs")
    if output_dir.exists():
        episodes = [d.name for d in output_dir.iterdir() if d.is_dir()]
        console.print(f"  Episodes: {len(episodes)}")
    else:
        console.print("  Episodes: 0")


# ── Validate commands ─────────────────────────────────────────────────────────


@cli.command()
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def validate(as_json: bool) -> None:
    """Validate all providers and system readiness."""
    from kora.core.contracts import ProviderStatus
    from kora.core.validator import ProviderValidator

    validator = ProviderValidator()
    providers = validator.validate_all()

    if as_json:
        import json

        data = [p.model_dump() for p in providers]
        click.echo(json.dumps(data, indent=2))
        return

    console.print("[bold]Provider Validation[/bold]\n")

    all_healthy = True
    for p in providers:
        if p.status == ProviderStatus.HEALTHY:
            icon = "[green]HEALTHY[/green]"
        elif p.status == ProviderStatus.DEGRADED:
            icon = "[yellow]DEGRADED[/yellow]"
        else:
            icon = "[red]UNHEALTHY[/red]"
            all_healthy = False

        console.print(f"  {p.name}: {icon}")
        console.print(f"    {p.details}")
        if p.models:
            console.print(f"    Models: {', '.join(p.models[:3])}")

    console.print()
    if all_healthy:
        console.print("[bold green]All providers healthy.[/bold green]")
    else:
        console.print("[bold yellow]Some providers unhealthy.[/bold yellow]")


# ── Install commands ──────────────────────────────────────────────────────────


@cli.command()
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def install(as_json: bool) -> None:
    """Check system prerequisites for عالم الكورة."""
    from kora.core.installer import check_prerequisites

    result = check_prerequisites()

    if as_json:
        data = {
            "success": result.success,
            "checks": result.checks,
            "errors": result.errors,
        }
        console.print(json.dumps(data, indent=2))
        return

        console.print("[bold]عالم الكورة Installation Check[/bold]\n")

    for check in result.checks:
        status = check["status"]
        if status == "ok":
            icon = "[green]✓[/green]"
        elif status == "warning":
            icon = "[yellow]![/yellow]"
        else:
            icon = "[red]✗[/red]"

        console.print(f"  {icon} {check['name']}: {check.get('version', 'unknown')}")

    if result.errors:
        console.print("\n[bold red]Issues found:[/bold red]")
        for err in result.errors:
            console.print(f"  - {err}")
    else:
        console.print("\n[bold green]All checks passed![/bold green]")


@cli.command()
@click.option("--set", "set_key", help="Set a config value (key=value)")
@click.option("--get", "get_key", help="Get a config value")
def config(set_key: str | None, get_key: str | None) -> None:
    """View or modify عالم الكورة configuration."""
    from kora.core.installer import KoraConfig

    cfg = KoraConfig.load()

    if set_key:
        key, _, value = set_key.partition("=")
        if not key or not value:
            console.print("[red]Invalid format. Use: kora config --set key=value[/red]")
            sys.exit(1)

        if hasattr(cfg, key):
            setattr(cfg, key, value)
            cfg.save()
            console.print(f"[green]Set {key} = {value}[/green]")
        else:
            console.print(f"[red]Unknown config key: {key}[/red]")
            sys.exit(1)
    elif get_key:
        if hasattr(cfg, get_key):
            console.print(f"{get_key} = {getattr(cfg, get_key)}")
        else:
            console.print(f"[red]Unknown config key: {get_key}[/red]")
            sys.exit(1)
    else:
        console.print("[bold]عالم الكورة Configuration[/bold]\n")
        for key, value in cfg.model_dump().items():
            console.print(f"  {key}: {value}")


# ── Visual commands ───────────────────────────────────────────────────────────


@cli.group()
def visual() -> None:
    """Visual generation commands."""
    pass


@visual.command("generate")
@click.option("--prompt", "-p", required=True, help="Image prompt")
@click.option("--character", "-c", default=None, help="Character ID")
@click.option("--output", "-o", default="projects/.kora/outputs", help="Output directory")
@click.option("--width", default=1024, help="Image width")
@click.option("--height", default=1024, help="Image height")
@click.option("--steps", default=20, help="Generation steps")
@click.option("--cfg", default=7.0, help="CFG scale")
@click.option("--seed", default=None, type=int, help="Random seed")
def visual_generate(
    prompt: str,
    character: str | None,
    output: str,
    width: int,
    height: int,
    steps: int,
    cfg: float,
    seed: int | None,
) -> None:
    """Generate an image using ComfyUI."""
    from kora.engines.visual import ComfyUIVisualEngine, VisualRequest

    engine = ComfyUIVisualEngine()
    request = VisualRequest(
        id=character or "generated",
        prompt=prompt,
        width=width,
        height=height,
        steps=steps,
        cfg_scale=cfg,
        seed=seed,
    )

    console.print("[bold]Generating image...[/bold]\n")
    result = engine.generate_image(request, Path(output))

    if result.success:
        console.print("[bold green]Image generated![/bold green]")
        console.print(f"  Output: {result.output_path}")
        console.print(f"  Time: {result.generation_time:.1f}s")
    else:
        console.print(f"[red]Generation failed: {result.error}[/red]")
        sys.exit(1)


@visual.command("workflow")
@click.argument("workflow_id")
@click.option("--output", "-o", default="projects/.kora/outputs", help="Output directory")
def visual_workflow(workflow_id: str, output: str) -> None:
    """Run a ComfyUI workflow."""
    from kora.engines.visual import ComfyUIVisualEngine, WorkflowRunRequest

    engine = ComfyUIVisualEngine()
    request = WorkflowRunRequest(
        workflow_id=workflow_id,
        output_dir=output,
    )

    console.print(f"[bold]Running workflow {workflow_id}...[/bold]\n")
    result = engine.run_workflow(request)

    if result.success:
        console.print("[bold green]Workflow complete![/bold green]")
        console.print(f"  Files: {len(result.output_files)}")
        console.print(f"  Time: {result.execution_time:.1f}s")
    else:
        console.print(f"[red]Workflow failed: {result.error}[/red]")
        sys.exit(1)


@visual.command("expression-sheet")
@click.option("--character", "-c", required=True, help="Character ID")
@click.option(
    "--expressions", "-e", default=None, help="Comma-separated (default: standard expression set)"
)
@click.option("--width", default=1024, help="Image width")
@click.option("--height", default=1024, help="Image height")
@click.option("--steps", default=20, help="Generation steps")
@click.option("--cfg", default=3.5, help="Guidance scale")
@click.option("--output", "-o", default=None, help="Output directory")
def visual_expression_sheet(
    character: str,
    expressions: str | None,
    width: int,
    height: int,
    steps: int,
    cfg: float,
    output: str | None,
) -> None:
    """Generate an expression sheet for a character (one image per expression)."""
    from kora.engines.visual import ComfyUIVisualEngine

    expr_list = [e.strip() for e in expressions.split(",") if e.strip()] if expressions else None
    engine = ComfyUIVisualEngine()
    out_dir = Path(output) if output else None

    console.print(f"[bold]Generating expression sheet for {character}…[/bold]\n")
    results = engine.generate_expression_sheet(
        character_id=character,
        expressions=expr_list,
        width=width,
        height=height,
        steps=steps,
        guidance=cfg,
        output_dir=out_dir,
    )

    for r in results:
        if r.success:
            console.print(f"  [green]✓[/green] {r.output_path} ({r.generation_time:.1f}s)")
        else:
            console.print(f"  [red]✗[/red] {r.error}")
    if not any(r.success for r in results):
        sys.exit(1)


@visual.command("scene-still")
@click.option("--prompt", "-p", required=True, help="Scene description")
@click.option("--characters", "-c", default="", help="Comma-separated character IDs")
@click.option("--environment", default="stadium", help="Environment preset")
@click.option("--lighting", default="stadium", help="Lighting preset")
@click.option("--time-of-day", default="evening", help="Time of day")
@click.option("--composition", default="medium_shot", help="Composition")
@click.option("--width", default=832, help="Image width")
@click.option("--height", default=480, help="Image height")
@click.option("--steps", default=20, help="Generation steps")
@click.option("--cfg", default=3.5, help="Guidance scale")
@click.option("--seed", default=None, type=int, help="Random seed")
@click.option(
    "--output", "-o", default="projects/.kora/outputs/assets/scenes", help="Output directory"
)
@click.option("--prefix", default="scene", help="Filename prefix")
def visual_scene_still(
    prompt: str,
    characters: str,
    environment: str,
    lighting: str,
    time_of_day: str,
    composition: str,
    width: int,
    height: int,
    steps: int,
    cfg: float,
    seed: int | None,
    output: str,
    prefix: str,
) -> None:
    """Generate a scene still (keyframe) with character consistency."""
    from kora.engines.visual import ComfyUIVisualEngine

    chars = [{"id": c.strip()} for c in characters.split(",") if c.strip()]
    engine = ComfyUIVisualEngine()

    console.print("[bold]Generating scene still…[/bold]\n")
    result = engine.generate_scene_still(
        scene_description=prompt,
        characters=chars,
        environment=environment,
        lighting=lighting,
        time_of_day=time_of_day,
        composition=composition,
        width=width,
        height=height,
        steps=steps,
        guidance=cfg,
        seed=seed,
        output_dir=Path(output),
        filename_prefix=prefix,
    )

    if result.success:
        console.print("[bold green]Scene still generated![/bold green]")
        console.print(f"  Output: {result.output_path}")
        console.print(f"  Time: {result.generation_time:.1f}s")
    else:
        console.print(f"[red]Generation failed: {result.error}[/red]")
        sys.exit(1)


@visual.command("keyframe")
@click.option("--character", "-c", required=True, help="Character ID")
@click.option("--expression", "-e", default="neutral", help="Facial expression")
@click.option("--width", default=1024, help="Image width")
@click.option("--height", default=1024, help="Image height")
@click.option("--steps", default=20, help="Generation steps")
@click.option("--cfg", default=3.5, help="Guidance scale")
@click.option("--seed", default=None, type=int, help="Random seed")
@click.option("--output", "-o", default=None, help="Output directory")
def visual_keyframe(
    character: str,
    expression: str,
    width: int,
    height: int,
    steps: int,
    cfg: float,
    seed: int | None,
    output: str | None,
) -> None:
    """Generate a character keyframe (approved reference image for I2V)."""
    from kora.engines.visual import ComfyUIVisualEngine

    engine = ComfyUIVisualEngine()
    out_dir = Path(output) if output else None

    console.print(f"[bold]Generating keyframe for {character} ({expression})…[/bold]\n")
    result = engine.generate_keyframe(
        character_id=character,
        expression=expression,
        width=width,
        height=height,
        steps=steps,
        guidance=cfg,
        seed=seed,
        output_dir=out_dir,
    )

    if result.success:
        console.print("[bold green]Keyframe generated![/bold green]")
        console.print(f"  Output: {result.output_path}")
        console.print(f"  Time: {result.generation_time:.1f}s")
    else:
        console.print(f"[red]Generation failed: {result.error}[/red]")
        sys.exit(1)


# ── World Bible Commands ──────────────────────────────────────────────────────


@cli.group()
def world() -> None:
    """World Bible — query عالم الكورة universe data."""
    pass


@world.command("summary")
def world_summary() -> None:
    """Show world bible summary."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    s = bible.summary()
    console.print("[bold]عالم الكورة — World Bible Summary[/bold]\n")
    console.print(f"  Clubs:        {s['clubs']}")
    console.print(f"  Characters:   {s['characters']}")
    console.print(f"  Coaches:      {s['coaches']}")
    console.print(f"  Media:        {s['media']}")
    console.print(f"  Stadiums:     {s['stadiums']}")
    console.print(f"  Tournaments:  {s['tournaments']}")
    console.print(f"  Universes:    {s['universes']}")
    console.print(f"  Regions:      {', '.join(s['regions'])}")
    console.print(f"  Countries:    {', '.join(s['countries'])}")


@world.command("clubs")
@click.option("--region", "-r", help="Filter by region")
@click.option("--country", "-c", help="Filter by country")
def world_clubs(region: str | None, country: str | None) -> None:
    """List clubs."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    if region:
        clubs = bible.get_clubs_by_region(region)
    elif country:
        clubs = bible.get_clubs_by_country(country)
    else:
        clubs = list(bible.clubs.values())

    table = Table(title="عالم الكورة — Clubs")
    table.add_column("ID", style="cyan")
    table.add_column("Arabic", style="green")
    table.add_column("English")
    table.add_column("City", style="yellow")
    table.add_column("Country")
    table.add_column("Rival", style="red")
    for c in clubs:
        table.add_row(c.id, c.name_ar, c.name_en, c.city, c.country, c.rival)
    console.print(table)


@world.command("club")
@click.argument("club_id")
def world_club(club_id: str) -> None:
    """Show club details."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    if club_id not in bible.clubs:
        console.print(f"[red]Club '{club_id}' not found[/red]")
        sys.exit(1)
    c = bible.clubs[club_id]
    console.print(f"[bold]{c.name_ar} ({c.name_en})[/bold]\n")
    console.print(f"  City:      {c.city}")
    console.print(f"  Country:   {c.country}")
    console.print(f"  Founded:   {c.founded}")
    console.print(f"  Identity:  {c.identity}")
    console.print(f"  Motto:     {c.motto}")
    console.print(f"  Stadium:   {c.stadium.get('name', 'N/A')}")
    console.print(f"  Rival:     {c.rival}")
    if c.comedy_traits:
        console.print("\n  [yellow]Comedy Traits:[/yellow]")
        for t in c.comedy_traits:
            console.print(f"    - {t}")


@world.command("characters")
@click.option("--role", "-r", help="Filter by role")
@click.option("--type", "-t", "char_type", help="Filter by type")
def world_characters(role: str | None, char_type: str | None) -> None:
    """List characters."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    if role:
        chars = bible.get_characters_by_role(role)
    elif char_type:
        chars = bible.get_characters_by_type(char_type)
    else:
        chars = list(bible.characters.values())

    table = Table(title="عالم الكورة — Characters")
    table.add_column("ID", style="cyan")
    table.add_column("Arabic", style="green")
    table.add_column("English")
    table.add_column("Role", style="yellow")
    table.add_column("Type")
    for c in chars:
        table.add_row(c.id, c.name_ar, c.name_en, c.role, c.type)
    console.print(table)


@world.command("character")
@click.argument("char_id")
def world_character(char_id: str) -> None:
    """Show character details."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    if char_id not in bible.characters:
        console.print(f"[red]Character '{char_id}' not found[/red]")
        sys.exit(1)
    c = bible.characters[char_id]
    console.print(f"[bold]{c.name_ar} ({c.name_en})[/bold]\n")
    console.print(f"  Role:      {c.role}")
    console.print(f"  Type:      {c.type}")
    console.print(f"  Universe:  {', '.join(c.universe)}")
    if c.quotes:
        console.print("\n  [yellow]Quotes:[/yellow]")
        for q in c.quotes[:3]:
            console.print(f'    "{q}"')
    if c.comedy_scenes:
        console.print("\n  [yellow]Comedy Scenes:[/yellow]")
        for s in c.comedy_scenes[:3]:
            console.print(f"    - {s}")


@world.command("tournaments")
@click.option(
    "--type", "-t", "t_type", help="Filter by type (world, continental, national, special)"
)
def world_tournaments(t_type: str | None) -> None:
    """List tournaments."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    if t_type:
        tours = bible.get_tournaments_by_type(t_type)
    else:
        tours = list(bible.tournaments.values())

    table = Table(title="عالم الكورة — Tournaments")
    table.add_column("ID", style="cyan")
    table.add_column("Arabic", style="green")
    table.add_column("English")
    table.add_column("Type", style="yellow")
    table.add_column("Teams")
    for t in tours:
        table.add_row(t.id, t.name_ar, t.name_en, t.type, str(t.teams))
    console.print(table)


@world.command("coaches")
@click.option("--club", "-c", help="Filter by club ID")
def world_coaches(club: str | None) -> None:
    """List coaches."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    if club:
        coaches = bible.get_coaches_by_club(club)
    else:
        coaches = list(bible.coaches.values())

    table = Table(title="عالم الكورة — Coaches")
    table.add_column("ID", style="cyan")
    table.add_column("Arabic", style="green")
    table.add_column("English")
    table.add_column("Nationality", style="yellow")
    table.add_column("Club")
    for c in coaches:
        table.add_row(c.id, c.name_ar, c.name_en, c.nationality, c.current_club)
    console.print(table)


@world.command("coach")
@click.argument("coach_id")
def world_coach(coach_id: str) -> None:
    """Show coach details."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    if coach_id not in bible.coaches:
        console.print(f"[red]Coach '{coach_id}' not found[/red]")
        sys.exit(1)
    c = bible.coaches[coach_id]
    console.print(f"[bold]{c.name_ar} ({c.name_en})[/bold]\n")
    console.print(f"  Nationality:  {c.nationality}")
    console.print(f"  Club:         {c.current_club}")
    if c.tactics:
        console.print(f"  Formation:    {c.tactics.get('formation', 'N/A')}")
        console.print(f"  Style:        {c.tactics.get('style', 'N/A')}")
    if c.quotes:
        console.print("\n  [yellow]Quotes:[/yellow]")
        for q in c.quotes[:3]:
            console.print(f'    "{q}"')


@world.command("media")
@click.option(
    "--type",
    "-t",
    "media_type",
    help="Filter by type (commentator, presenter, analyst, influencer, journalist)",
)
def world_media(media_type: str | None) -> None:
    """List media personalities."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    if media_type:
        media = bible.get_media_by_type(media_type)
    else:
        media = list(bible.media.values())

    table = Table(title="عالم الكورة — Media")
    table.add_column("ID", style="cyan")
    table.add_column("Arabic", style="green")
    table.add_column("English")
    table.add_column("Type", style="yellow")
    table.add_column("Show")
    for m in media:
        table.add_row(m.id, m.name_ar, m.name_en, m.type, m.show)
    console.print(table)


@world.command("stadiums")
@click.option("--country", "-c", help="Filter by country")
def world_stadiums(country: str | None) -> None:
    """List stadiums."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    if country:
        stadiums = bible.get_stadiums_by_country(country)
    else:
        stadiums = list(bible.stadiums.values())

    table = Table(title="عالم الكورة — Stadiums")
    table.add_column("ID", style="cyan")
    table.add_column("Arabic", style="green")
    table.add_column("English")
    table.add_column("City", style="yellow")
    table.add_column("Capacity")
    for s in stadiums:
        table.add_row(s.id, s.name_ar, s.name_en, s.city, str(s.capacity))
    console.print(table)


@world.command("map")
def world_map() -> None:
    """Show world map of clubs by country."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    world_map = bible.get_world_map()
    console.print("[bold]عالم الكورة — World Map[/bold]\n")
    for country, clubs in world_map.items():
        console.print(f"  [yellow]{country}[/yellow]")
        for c in clubs:
            console.print(f"    - {c['name_ar']} ({c['name_en']}) — {c['city']}")
        console.print()


@world.command("pipeline")
def world_pipeline() -> None:
    """Show content engine pipeline."""
    from kora.core.world_bible import load_world_bible

    bible = load_world_bible()
    pipeline = bible.get_content_pipeline()
    console.print("[bold]Content Engine Pipeline[/bold]\n")
    for step, desc in pipeline.items():
        console.print(f"  {desc}")


# ── Trend Research ────────────────────────────────────────────────────────────


@cli.group()
def trends() -> None:
    """Trend research across platforms (Twitter, Reddit, YouTube, etc.)."""


@trends.command("search")
@click.argument("query")
@click.option("--platforms", "-p", multiple=True, help="Platforms to search")
@click.option("--max-results", "-n", default=10, help="Max results per platform")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def trends_search(query: str, platforms: tuple[str, ...], max_results: int, as_json: bool) -> None:
    """Search trends across platforms.

    Examples:
        kora trends search "كرة القدم"
        kora trends search "VAR controversy" -p twitter -p youtube
    """
    from kora.providers.agent_reach import AgentReachProvider

    provider = AgentReachProvider()
    health = provider.health_check()
    if not health.available:
        console.print(f"[red]Agent-Reach not available:[/red] {health.detail}")
        console.print("[yellow]Install: pip install agent-reach[/yellow]")
        return

    platform_list = list(platforms) if platforms else None
    result = provider.search(query=query, platforms=platform_list, max_results=max_results)

    if as_json:
        import json as json_mod

        data = {
            "query": result.query,
            "platforms": result.platforms_searched,
            "results": [
                {
                    "platform": r.platform,
                    "title": r.title,
                    "url": r.url,
                    "snippet": r.snippet,
                }
                for r in result.results
            ],
            "total": result.total_results,
        }
        console.print(json_mod.dumps(data, ensure_ascii=False, indent=2))
    else:
        table = Table(title=f"Trend Search: {query}")
        table.add_column("Platform", style="cyan")
        table.add_column("Title", style="green")
        table.add_column("URL", style="blue")
        table.add_column("Snippet")
        for r in result.results:
            table.add_row(r.platform, r.title[:60], r.url[:40], r.snippet[:80])
        console.print(table)
        console.print(
            f"\n[dim]{result.total_results} results across {result.platforms_searched}[/dim]"
        )


@trends.command("analyze")
@click.argument("query")
@click.option("--platforms", "-p", multiple=True, help="Platforms to search")
@click.option("--output", "-o", default="projects/.kora/trends", help="Output directory")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def trends_analyze(query: str, platforms: tuple[str, ...], output: str, as_json: bool) -> None:
    """Search and analyze trends, generate episode briefs.

    Examples:
        kora trends analyze "كرة القدم"
        kora trends analyze "VAR controversy" -o episodes/trends
    """
    from kora.engines.trends import TrendsEngine

    engine = TrendsEngine()
    result = engine.analyze_trends(query=query, platforms=list(platforms) if platforms else None)

    # Save results
    saved_path = engine.save_analysis(result, output)

    if as_json:
        import json as json_mod

        data = {
            "query": result.query,
            "topics": [
                {
                    "topic": t.topic,
                    "relevance": t.relevance_score,
                    "platforms": t.platforms,
                    "keywords": t.keywords,
                }
                for t in result.topics
            ],
            "briefs": [b.model_dump() for b in result.briefs],
            "saved_to": str(saved_path),
        }
        console.print(json_mod.dumps(data, ensure_ascii=False, indent=2))
    else:
        console.print(f"[bold green]Analysis complete for:[/bold green] {query}")
        console.print(
            f"[dim]Raw results: {result.raw_results}"
            f" | Duration: {result.analysis_duration_ms:.0f}ms[/dim]\n"
        )

        if result.topics:
            table = Table(title="Trending Topics")
            table.add_column("#", style="dim")
            table.add_column("Topic", style="green")
            table.add_column("Relevance", style="yellow")
            table.add_column("Platforms", style="cyan")
            table.add_column("Keywords")
            for i, t in enumerate(result.topics[:5], 1):
                table.add_row(
                    str(i),
                    t.topic[:60],
                    f"{t.relevance_score:.2f}",
                    ", ".join(t.platforms),
                    ", ".join(t.keywords[:3]),
                )
            console.print(table)

        if result.briefs:
            console.print(f"\n[bold]Generated {len(result.briefs)} episode brief(s):[/bold]")
            for i, b in enumerate(result.briefs, 1):
                console.print(f"  {i}. [green]{b.title}[/green]")
                console.print(f"     Hook: {b.hook[:60]}")
                console.print(f"     Punchline: {b.punchline[:60]}")
                console.print()

        console.print(f"[dim]Saved to: {saved_path}[/dim]")


@trends.command("brief")
@click.argument("topic")
@click.option("--angle", "-a", default="", help="Comedy angle")
@click.option("--characters", "-c", multiple=True, default=["Kory"], help="Characters")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def trends_brief(topic: str, angle: str, characters: tuple[str, ...], as_json: bool) -> None:
    """Generate an episode brief from a topic.

    Examples:
        kora trends brief " محمد صلاح يخسر كأس العالم"
        kora trends brief "AlAhly wins CAF" -c Kory -c "$(whoami)"
    """
    from kora.engines.trends import TrendsEngine

    engine = TrendsEngine()
    brief = engine.generate_brief_from_topic(
        topic=topic,
        comedy_angle=angle,
        characters=list(characters),
    )

    if as_json:
        import json as json_mod

        console.print(json_mod.dumps(brief.model_dump(), ensure_ascii=False, indent=2))
    else:
        console.print(f"[bold green]Episode Brief:[/bold green] {brief.title}")
        console.print(f"[green]Title (AR):[/green] {brief.title_arabic}")
        console.print(f"[green]Hook:[/green] {brief.hook}")
        console.print(f"[green]Hook (AR):[/green] {brief.hook_arabic}")
        console.print(f"[green]Punchline:[/green] {brief.punchline}")
        console.print(f"[green]Punchline (AR):[/green] {brief.punchline_arabic}")
        console.print(f"[green]Characters:[/green] {', '.join(brief.characters)}")
        console.print(f"[green]Duration:[/green] {brief.estimated_duration_seconds}s")
        console.print(f"[green]Tags:[/green] {', '.join(brief.tags)}")


@trends.command("doctor")
def trends_doctor() -> None:
    """Check Agent-Reach channel status and availability."""
    from kora.providers.agent_reach import AgentReachProvider

    provider = AgentReachProvider()
    health = provider.health_check()

    if health.available:
        console.print(f"[green]Agent-Reach:[/green] {health.detail}")
        console.print(f"[dim]Latency: {health.latency_ms:.0f}ms[/dim]")
    else:
        console.print(f"[red]Agent-Reach:[/red] {health.detail}")
        console.print("[yellow]Install: pip install agent-reach[/yellow]")
        return

    # Run doctor
    doctor_output = provider.doctor()
    if doctor_output:
        console.print(f"\n[bold]Channel Status:[/bold]\n{doctor_output}")


# ---------------------------------------------------------------------------
# Background Music
# ---------------------------------------------------------------------------


@cli.group()
def music() -> None:
    """Background music library management."""


@music.command("list")
@click.option("--mood", "-m", help="Filter by mood")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def music_list(mood: str | None, as_json: bool) -> None:
    """List music tracks in the library."""
    from kora.engines.music import MusicLibrary, MusicMood

    lib = MusicLibrary("projects/.kora/music")
    tracks = lib.search(mood=MusicMood(mood) if mood else None)

    if as_json:
        console.print(json.dumps([t.model_dump() for t in tracks], indent=2, ensure_ascii=False))
    else:
        table = Table(title=f"Music Library ({len(tracks)} tracks)")
        table.add_column("ID", style="dim")
        table.add_column("Title", style="green")
        table.add_column("Mood", style="cyan")
        table.add_column("Genre", style="yellow")
        table.add_column("Universal")
        for t in tracks:
            table.add_row(t.id, t.title, t.mood.value, t.genre.value, t.universal)
        console.print(table)


@music.command("add")
@click.argument("file_path")
@click.argument("title")
@click.option("--mood", "-m", default="neutral", help="Mood category")
@click.option("--genre", "-g", default="cinematic", help="Genre")
@click.option("--universal", "-u", default="PRIME", help="Target universe")
def music_add(file_path: str, title: str, mood: str, genre: str, universal: str) -> None:
    """Add a music track to the library."""
    from kora.engines.music import MusicGenre, MusicLibrary, MusicMood

    lib = MusicLibrary("projects/.kora/music")
    track = lib.add_track(
        file_path,
        title,
        mood=MusicMood(mood),
        genre=MusicGenre(genre),
        universal=universal,
    )
    console.print(f"[green]Added:[/green] {track.title} ({track.id})")


@music.command("remove")
@click.argument("track_id")
def music_remove(track_id: str) -> None:
    """Remove a music track from the library."""
    from kora.engines.music import MusicLibrary

    lib = MusicLibrary("projects/.kora/music")
    if lib.remove_track(track_id):
        console.print(f"[green]Removed:[/green] {track_id}")
    else:
        console.print(f"[red]Not found:[/green] {track_id}")


# ---------------------------------------------------------------------------
# Sound Effects
# ---------------------------------------------------------------------------


@cli.group()
def sfx() -> None:
    """Sound effects library management."""


@sfx.command("list")
@click.option("--category", "-c", help="Filter by category")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def sfx_list(category: str | None, as_json: bool) -> None:
    """List sound effects in the library."""
    from kora.engines.sound_effects import SFXCategory, SFXLibrary

    lib = SFXLibrary("projects/.kora/sfx")
    entries = lib.search(category=SFXCategory(category) if category else None)

    if as_json:
        console.print(json.dumps([e.model_dump() for e in entries], indent=2, ensure_ascii=False))
    else:
        table = Table(title=f"SFX Library ({len(entries)} effects)")
        table.add_column("ID", style="dim")
        table.add_column("Title", style="green")
        table.add_column("Category", style="cyan")
        table.add_column("Universal")
        for e in entries:
            table.add_row(e.id, e.title, e.category.value, e.universal)
        console.print(table)


@sfx.command("add")
@click.argument("file_path")
@click.argument("title")
@click.option("--category", "-c", default="ambient", help="SFX category")
@click.option("--universal", "-u", default="ALL", help="Target universe")
def sfx_add(file_path: str, title: str, category: str, universal: str) -> None:
    """Add a sound effect to the library."""
    from kora.engines.sound_effects import SFXCategory, SFXLibrary

    lib = SFXLibrary("projects/.kora/sfx")
    entry = lib.add_sfx(
        file_path,
        title,
        category=SFXCategory(category),
        universal=universal,
    )
    console.print(f"[green]Added:[/green] {entry.title} ({entry.id})")


@sfx.command("remove")
@click.argument("sfx_id")
def sfx_remove(sfx_id: str) -> None:
    """Remove a sound effect from the library."""
    from kora.engines.sound_effects import SFXLibrary

    lib = SFXLibrary("projects/.kora/sfx")
    if lib.remove_sfx(sfx_id):
        console.print(f"[green]Removed:[/green] {sfx_id}")
    else:
        console.print(f"[red]Not found:[/red] {sfx_id}")


# ---------------------------------------------------------------------------
# Thumbnail
# ---------------------------------------------------------------------------


@cli.group()
def thumbnail() -> None:
    """Thumbnail generation for episodes."""


@thumbnail.command("generate")
@click.argument("episode_id")
@click.argument("title")
@click.option("--platform", "-p", default="youtube", help="Target platform")
@click.option("--output", "-o", help="Output path")
def thumbnail_generate(episode_id: str, title: str, platform: str, output: str | None) -> None:
    """Generate a thumbnail for an episode."""
    from kora.engines.thumbnail import ThumbnailEngine, ThumbnailPlatform, ThumbnailRequest

    engine = ThumbnailEngine("projects/.kora/thumbnails")
    req = ThumbnailRequest(
        episode_id=episode_id,
        title_arabic=title,
        platform=ThumbnailPlatform(platform),
        output_path=output,
    )
    result = engine.generate(req)
    if result.success:
        console.print(f"[green]Generated:[/green] {result.output_path}")
        console.print(f"[dim]{result.width}x{result.height} | {result.file_size_bytes} bytes[/dim]")
    else:
        console.print(f"[red]Failed:[/red] {result.error}")


@thumbnail.command("generate-all")
@click.argument("episode_id")
@click.argument("title")
def thumbnail_generate_all(episode_id: str, title: str) -> None:
    """Generate thumbnails for all platforms."""
    from kora.engines.thumbnail import ThumbnailEngine

    engine = ThumbnailEngine("projects/.kora/thumbnails")
    results = engine.generate_all_platforms(episode_id, title)
    table = Table(title="Generated Thumbnails")
    table.add_column("Platform", style="cyan")
    table.add_column("Size")
    table.add_column("Status")
    for r in results:
        status = "[green]OK[/green]" if r.success else "[red]FAIL[/red]"
        table.add_row(r.platform.value, f"{r.width}x{r.height}", status)
    console.print(table)


# ---------------------------------------------------------------------------
# Content Calendar
# ---------------------------------------------------------------------------


@cli.group()
def calendar() -> None:
    """Content calendar management."""


@calendar.command("add")
@click.argument("content_id")
@click.argument("title")
@click.option("--arabic", "-a", default="", help="Arabic title")
@click.option("--universe", "-u", default="PRIME", help="Universe")
@click.option("--format", "-f", "fmt", default="short", help="Format (short/sketch/episode)")
@click.option("--schedule", "-s", help="Schedule date (YYYY-MM-DD)")
@click.option("--priority", "-p", default=5, help="Priority (1=highest)")
def calendar_add(
    content_id: str,
    title: str,
    arabic: str,
    universe: str,
    fmt: str,
    schedule: str | None,
    priority: int,
) -> None:
    """Add a content piece to the calendar."""
    from kora.engines.content_calendar import ContentCalendar, ContentFormat

    cal = ContentCalendar("projects/.kora/calendar")
    piece = cal.add_piece(
        content_id,
        title,
        title_arabic=arabic,
        universe=universe,
        format=ContentFormat(fmt),
        scheduled_date=schedule,
        priority=priority,
    )
    console.print(f"[green]Added:[/green] {piece.title} ({piece.id})")


@calendar.command("list")
@click.option("--status", "-s", help="Filter by status")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def calendar_list(status: str | None, as_json: bool) -> None:
    """List content in the calendar."""
    from kora.engines.content_calendar import ContentCalendar, ContentStatus

    cal = ContentCalendar("projects/.kora/calendar")
    pieces = cal.all_pieces
    if status:
        pieces = [p for p in pieces if p.status == ContentStatus(status)]

    if as_json:
        console.print(json.dumps([p.model_dump() for p in pieces], indent=2, ensure_ascii=False))
    else:
        table = Table(title=f"Content Calendar ({len(pieces)} pieces)")
        table.add_column("ID", style="dim")
        table.add_column("Title", style="green")
        table.add_column("Universe", style="cyan")
        table.add_column("Format")
        table.add_column("Status", style="yellow")
        table.add_column("Scheduled")
        for p in pieces:
            table.add_row(
                p.id,
                p.title[:30],
                p.universe,
                p.format.value,
                p.status.value,
                p.scheduled_date or "-",
            )
        console.print(table)


@calendar.command("status")
@click.argument("content_id")
@click.argument("status")
def calendar_status(content_id: str, status: str) -> None:
    """Update content status."""
    from kora.engines.content_calendar import ContentCalendar, ContentStatus

    cal = ContentCalendar("projects/.kora/calendar")
    if cal.update_status(content_id, ContentStatus(status)):
        console.print(f"[green]Updated:[/green] {content_id} -> {status}")
    else:
        console.print(f"[red]Not found:[/red] {content_id}")


@calendar.command("stats")
def calendar_stats() -> None:
    """Show calendar statistics."""
    from kora.engines.content_calendar import ContentCalendar

    cal = ContentCalendar("projects/.kora/calendar")
    stats = cal.get_stats()
    console.print(f"[bold]Total pieces:[/bold] {stats['total']}")
    if stats["by_status"]:
        console.print("[bold]By status:[/bold]")
        for s, count in stats["by_status"].items():
            console.print(f"  {s}: {count}")
    if stats["by_format"]:
        console.print("[bold]By format:[/bold]")
        for f, count in stats["by_format"].items():
            console.print(f"  {f}: {count}")


# ---------------------------------------------------------------------------
# Episode Scheduling
# ---------------------------------------------------------------------------


@cli.group()
def schedule() -> None:
    """Episode release scheduling."""


@schedule.command("create")
@click.argument("episode_id")
@click.argument("title")
@click.option("--arabic", "-a", default="", help="Arabic title")
@click.option("--season", "-s", default=1, help="Season number")
@click.option("--episode", "-e", default=0, help="Episode number")
def schedule_create(episode_id: str, title: str, arabic: str, season: int, episode: int) -> None:
    """Create a new episode schedule."""
    from kora.engines.scheduling import EpisodeScheduler

    scheduler = EpisodeScheduler("projects/.kora/schedules")
    schedule = scheduler.create_schedule(
        episode_id,
        title,
        title_arabic=arabic,
        season=season,
        episode_number=episode,
    )
    console.print(f"[green]Created:[/green] {schedule.title} ({schedule.episode_id})")


@schedule.command("list")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def schedule_list(as_json: bool) -> None:
    """List all episode schedules."""
    from kora.engines.scheduling import EpisodeScheduler

    scheduler = EpisodeScheduler("projects/.kora/schedules")
    schedules = scheduler.all_schedules

    if as_json:
        console.print(json.dumps([s.model_dump() for s in schedules], indent=2, ensure_ascii=False))
    else:
        table = Table(title=f"Episode Schedules ({len(schedules)} episodes)")
        table.add_column("ID", style="dim")
        table.add_column("Title", style="green")
        table.add_column("Season")
        table.add_column("Episode")
        table.add_column("Status", style="yellow")
        for s in schedules:
            table.add_row(
                s.episode_id,
                s.title[:30],
                str(s.season),
                str(s.episode_number),
                s.status.value,
            )
        console.print(table)


@schedule.command("status")
@click.argument("episode_id")
@click.argument("status")
def schedule_status(episode_id: str, status: str) -> None:
    """Update episode production status."""
    from kora.engines.scheduling import EpisodeScheduler, EpisodeStatus

    scheduler = EpisodeScheduler("projects/.kora/schedules")
    if scheduler.update_status(episode_id, EpisodeStatus(status)):
        console.print(f"[green]Updated:[/green] {episode_id} -> {status}")
    else:
        console.print(f"[red]Not found:[/red] {episode_id}")


@schedule.command("conflicts")
def schedule_conflicts() -> None:
    """Check for scheduling conflicts."""
    from kora.engines.scheduling import EpisodeScheduler

    scheduler = EpisodeScheduler("projects/.kora/schedules")
    conflicts = scheduler.detect_conflicts()
    if conflicts:
        table = Table(title="Scheduling Conflicts")
        table.add_column("Episode 1", style="red")
        table.add_column("Episode 2", style="red")
        table.add_column("Platform", style="cyan")
        table.add_column("DateTime")
        for c in conflicts:
            table.add_row(c.episode_id_1, c.episode_id_2, c.platform.value, c.conflicting_datetime)
        console.print(table)
    else:
        console.print("[green]No conflicts found.[/green]")


@schedule.command("upcoming")
@click.option("--days", "-d", default=7, help="Number of days ahead")
def schedule_upcoming(days: int) -> None:
    """Show upcoming scheduled episodes."""
    from kora.engines.scheduling import EpisodeScheduler

    scheduler = EpisodeScheduler("projects/.kora/schedules")
    upcoming = scheduler.get_upcoming(days=days)
    if upcoming:
        table = Table(title=f"Upcoming Episodes ({days} days)")
        table.add_column("ID", style="dim")
        table.add_column("Title", style="green")
        table.add_column("Status", style="yellow")
        for s in upcoming:
            table.add_row(s.episode_id, s.title[:30], s.status.value)
        console.print(table)
    else:
        console.print("[dim]No upcoming episodes.[/dim]")


# --- Subtitle Commands ---


@cli.group()
def subtitle() -> None:
    """English subtitle generation."""


@subtitle.command("translate")
@click.argument("episode_id")
@click.option("--input", "input_path", required=True, help="Path to Arabic subtitles JSON")
@click.option("--output", "output_path", required=True, help="Output path for English subtitles")
@click.option("--format", "fmt", default="srt", type=click.Choice(["srt", "ass"]))
def subtitle_translate(episode_id: str, input_path: str, output_path: str, fmt: str) -> None:
    """Translate Arabic subtitles to English."""
    import json as json_mod  # noqa: I001

    from kora.engines.subtitle_english import EnglishSubtitleEngine

    engine = EnglishSubtitleEngine()
    arabic_subs = json_mod.loads(Path(input_path).read_text(encoding="utf-8"))
    track = engine.translate_track(episode_id, arabic_subs)

    if fmt == "srt":
        result = engine.export_srt(track, output_path)
    else:
        result = engine.export_ass(track, output_path)

    console.print(f"[green]Exported:[/green] {result} ({len(track.subtitles)} subtitles)")


@subtitle.command("stats")
@click.argument("episode_id")
@click.option("--input", "input_path", required=True, help="Path to Arabic subtitles JSON")
def subtitle_stats(episode_id: str, input_path: str) -> None:
    """Show subtitle translation statistics."""
    import json as json_mod  # noqa: I001

    from kora.engines.subtitle_english import EnglishSubtitleEngine

    engine = EnglishSubtitleEngine()
    arabic_subs = json_mod.loads(Path(input_path).read_text(encoding="utf-8"))
    track = engine.translate_track(episode_id, arabic_subs)

    table = Table(title=f"Subtitle Stats: {episode_id}")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Total subtitles", str(len(track.subtitles)))
    table.add_row("Duration", f"{track.total_duration:.1f}s")
    table.add_row("Avg confidence", f"{track.average_confidence:.2f}")
    console.print(table)


# --- Visual QC Commands ---


@qc.command("check-image")
@click.argument("image_path")
def vc_check(image_path: str) -> None:
    """Run QC checks on an image file."""
    from kora.engines.visual_qc import VisualQCEngine

    engine = VisualQCEngine()
    report = engine.check_image(image_path)

    table = Table(title=f"QC Report: {image_path}")
    table.add_column("Rule", style="cyan")
    table.add_column("Severity")
    table.add_column("Message")
    table.add_column("Suggestion", style="dim")

    for issue in report.issues:
        color = {"blocker": "red", "error": "red", "warning": "yellow", "info": "dim"}.get(
            issue.severity, ""
        )
        table.add_row(
            issue.rule, f"[{color}]{issue.severity}[/{color}]", issue.message, issue.suggestion
        )

    console.print(table)
    if report.passed:
        console.print("[green]PASSED[/green]")
    else:
        console.print("[red]FAILED[/red]")


@qc.command("check-dir")
@click.argument("dir_path")
def qc_check_dir(dir_path: str) -> None:
    """Run QC checks on all images in a directory."""
    from kora.engines.visual_qc import VisualQCEngine

    engine = VisualQCEngine()
    reports = engine.check_directory(dir_path)
    summary = engine.generate_summary(reports)

    table = Table(title=f"QC Summary: {dir_path}")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Total files", str(summary["total_files"]))
    table.add_row("Passed", str(summary["passed"]))
    table.add_row("Failed", str(summary["failed"]))
    table.add_row("Pass rate", f"{summary['pass_rate']:.1f}%")
    table.add_row("Blockers", str(summary["blockers"]))
    table.add_row("Errors", str(summary["errors"]))
    table.add_row("Warnings", str(summary["warnings"]))
    console.print(table)


# --- SEO Commands ---


@cli.group()
def seo() -> None:
    """SEO metadata optimization."""


@seo.command("generate")
@click.option("--title-ar", required=True, help="Arabic title")
@click.option("--title-en", required=True, help="English title")
@click.option("--episode", type=int, help="Episode number")
@click.option("--universe", default="PRIME", help="Universe name")
@click.option(
    "--platform",
    default="youtube",
    type=click.Choice(["youtube", "tiktok", "instagram", "twitter"]),
)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def seo_generate(
    title_ar: str, title_en: str, episode: int, universe: str, platform: str, as_json: bool
) -> None:
    """Generate SEO metadata for an episode."""
    from kora.engines.seo import Platform as SEOPlatform
    from kora.engines.seo import SEOEngine

    engine = SEOEngine()
    meta = engine.generate_metadata(
        episode_title_ar=title_ar,
        episode_title_en=title_en,
        episode_number=episode,
        universe=universe,
        platform=SEOPlatform(platform),
    )

    if as_json:
        console.print_json(meta.model_dump_json())
    else:
        table = Table(title="SEO Metadata")
        table.add_column("Field", style="cyan")
        table.add_column("Value")
        table.add_row("Title (AR)", meta.title_ar)
        table.add_row("Title (EN)", meta.title_en)
        table.add_row("Description (AR)", meta.description_ar[:80] + "...")
        table.add_row("Description (EN)", meta.description_en[:80] + "...")
        table.add_row("Tags", ", ".join(meta.tags[:8]))
        table.add_row("Hashtags", " ".join(meta.hashtags))
        console.print(table)


@seo.command("analyze")
@click.option("--title-ar", default="", help="Arabic title")
@click.option("--title-en", default="", help="English title")
@click.option("--tags", default="", help="Comma-separated tags")
@click.option(
    "--platform",
    default="youtube",
    type=click.Choice(["youtube", "tiktok", "instagram", "twitter"]),
)
def seo_analyze(title_ar: str, title_en: str, tags: str, platform: str) -> None:
    """Analyze SEO metadata and get recommendations."""
    from kora.engines.seo import Platform as SEOPlatform
    from kora.engines.seo import SEOEngine, SEOMetadata

    engine = SEOEngine()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    meta = SEOMetadata(title_ar=title_ar, title_en=title_en, tags=tag_list)
    recs = engine.analyze_metadata(meta, SEOPlatform(platform))

    if recs:
        table = Table(title="SEO Recommendations")
        table.add_column("Category", style="cyan")
        table.add_column("Issue", style="red")
        table.add_column("Suggestion", style="green")
        table.add_column("Priority", style="yellow")
        for r in recs:
            table.add_row(r.category, r.issue, r.suggestion, r.priority)
        console.print(table)
    else:
        console.print("[green]No issues found. Metadata looks good![/green]")


# --- Upload Commands ---


@cli.group()
def upload() -> None:
    """Video upload to YouTube/TikTok."""


@upload.command("validate")
@click.argument("video_path")
@click.option("--platform", required=True, type=click.Choice(["youtube", "tiktok"]))
def upload_validate(video_path: str, platform: str) -> None:
    """Validate a video file for upload."""
    from kora.engines.video_upload import VideoUploadEngine

    engine = VideoUploadEngine()
    errors = engine.validate_video(video_path, platform)

    if errors:
        console.print("[red]Validation failed:[/red]")
        for e in errors:
            console.print(f"  - {e}")
    else:
        console.print(f"[green]Video is valid for {platform}![/green]")


@upload.command("timing")
@click.option("--platform", default="youtube", type=click.Choice(["youtube", "tiktok"]))
def upload_timing(platform: str) -> None:
    """Show optimal upload times for a platform."""
    from kora.engines.video_upload import VideoUploadEngine

    engine = VideoUploadEngine()
    timing = engine.calculate_optimal_upload_time(platform)

    table = Table(title=f"Optimal Upload Times: {platform}")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")
    table.add_row("Best days", ", ".join(timing["best_days"]))
    table.add_row("Best times", ", ".join(timing["best_times"]))
    table.add_row("Timezone", timing.get("timezone", ""))
    table.add_row("Note", timing.get("note", ""))
    console.print(table)


if __name__ == "__main__":
    cli()
