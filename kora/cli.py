"""Kora Studio CLI — entry point for all kora commands.

Reference: docs/05-system-definition.md
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from kora import __version__
from kora.core.hardware import detect_system_info
from kora.core.providers import check_comfyui, check_ollama

console = Console()


@click.group()
@click.version_option(version=__version__, prog_name="kora")
def cli() -> None:
    """Kora Studio — local-first AI-assisted production OS for Kora Comedy."""


@cli.command()
@click.option("--verbose", "-v", is_flag=True, help="Show detailed component status")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
@click.option("--save", is_flag=True, help="Save report to projects/.kora/doctor-report.json")
def doctor(verbose: bool, as_json: bool, save: bool) -> None:
    """Check system health and component availability."""
    if not as_json:
        console.print("[bold]Kora Studio Doctor[/bold]\n")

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
    """Show Kora Studio version."""
    console.print(f"kora {__version__}")


if __name__ == "__main__":
    cli()
