"""Kora Studio CLI — entry point for all kora commands.

Reference: docs/05-system-definition.md
"""

from __future__ import annotations

import sys

import click
from rich.console import Console
from rich.table import Table

from kora import __version__

console = Console()


@click.group()
@click.version_option(version=__version__, prog_name="kora")
def cli() -> None:
    """Kora Studio — local-first AI-assisted production OS for Kora Comedy."""


@cli.command()
@click.option("--verbose", "-v", is_flag=True, help="Show detailed component status")
def doctor(verbose: bool) -> None:
    """Check system health and component availability."""
    console.print("[bold]Kora Studio Doctor[/bold]\n")

    checks = _run_doctor_checks()

    table = Table(title="System Health")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Details")

    all_pass = True
    for name, status, detail in checks:
        icon = "[green]PASS[/green]" if status else "[red]FAIL[/red]"
        if not status:
            all_pass = False
        table.add_row(name, icon, detail)

    console.print(table)

    if all_pass:
        console.print("\n[bold green]All checks passed.[/bold green]")
    else:
        console.print("\n[bold yellow]Some checks failed. Run with -v for details.[/bold yellow]")
        sys.exit(1)


def _run_doctor_checks() -> list[tuple[str, bool, str]]:
    """Run all doctor checks and return (name, passed, detail) tuples."""
    checks: list[tuple[str, bool, str]] = []

    # Python version
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    checks.append(("Python", sys.version_info >= (3, 11), py_ver))

    # PyTorch / CUDA
    try:
        import torch

        cuda_ok = torch.cuda.is_available()
        if cuda_ok:
            gpu_name = torch.cuda.get_device_name(0)
            vram = torch.cuda.get_device_properties(0).total_mem / (1024**3)
            detail = f"{gpu_name} ({vram:.1f} GB)"
        else:
            detail = "CPU only (CUDA not available)"
        checks.append(("PyTorch/CUDA", cuda_ok, detail))
    except ImportError:
        checks.append(("PyTorch/CUDA", False, "Not installed"))

    # FFmpeg
    import subprocess

    try:
        result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, timeout=5)
        first_line = result.stdout.split("\n")[0] if result.stdout else "unknown"
        checks.append(("FFmpeg", result.returncode == 0, first_line))
    except FileNotFoundError:
        checks.append(("FFmpeg", False, "Not found in PATH"))
    except subprocess.TimeoutExpired:
        checks.append(("FFmpeg", False, "Timeout"))

    # Ollama
    try:
        import httpx

        resp = httpx.get("http://localhost:11434/api/tags", timeout=3.0)
        if resp.status_code == 200:
            models = resp.json().get("models", [])
            names = [m.get("name", "?") for m in models[:3]]
            detail = f"{len(models)} models: {', '.join(names)}"
            checks.append(("Ollama", True, detail))
        else:
            checks.append(("Ollama", False, f"HTTP {resp.status_code}"))
    except Exception:
        checks.append(("Ollama", False, "Not reachable"))

    # ComfyUI
    try:
        import httpx

        resp = httpx.get("http://localhost:8188/system_stats", timeout=3.0)
        if resp.status_code == 200:
            checks.append(("ComfyUI", True, "Connected"))
        else:
            checks.append(("ComfyUI", False, f"HTTP {resp.status_code}"))
    except Exception:
        checks.append(("ComfyUI", False, "Not reachable"))

    return checks


@cli.command()
def version() -> None:
    """Show Kora Studio version."""
    console.print(f"kora {__version__}")


if __name__ == "__main__":
    cli()
