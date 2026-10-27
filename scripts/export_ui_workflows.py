"""Export repo workflows as ComfyUI UI-format JSON.

The repo keeps workflows in wrapper/API format for the pipeline. The
ComfyUI frontend opens UI-format graphs (nodes/links). This script writes
UI twins for every node-bearing workflow so manual runs in ComfyUI match
pipeline runs exactly.

It also repairs D:\\AI\\ComfyUI\\workflows\\alam_el_kora_optimized.json,
which was an unloadable hybrid graph with missing model files. It is
rebuilt from the verified qwen image generation.json baseline (1024x1024,
8-step draft config, seed fixed).

Usage:
    python scripts/export_ui_workflows.py
    python scripts/export_ui_workflows.py --out-dir "D:\\AI\\ComfyUI\\workflows\\kora"
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from kora.engines.workflow_loader import (
    WORKFLOWS_DIR,
    load_workflow,
    to_ui_format,
)

DEFAULT_OUT_DIR = Path(r"D:\AI\ComfyUI\workflows\kora")
LEGACY_ALIAS = Path(r"D:\AI\ComfyUI\workflows\alam_el_kora_optimized.json")

# The legacy alias is rebuilt from the reference baseline config.
LEGACY_ALIAS_SOURCE = "09_qwen_image_draft"
LEGACY_ALIAS_PARAMS = {"seed": 42}


def export_all(out_dir: Path, repair_legacy: bool = True) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []

    for path in sorted(WORKFLOWS_DIR.glob("*.json")):
        spec = load_workflow(path.stem)
        if not spec.nodes:
            continue
        ui = to_ui_format(spec, {}, title=spec.description or path.stem)
        target = out_dir / path.name
        target.write_text(json.dumps(ui, indent=2, ensure_ascii=False), encoding="utf-8")
        written.append(str(target))

    if repair_legacy and LEGACY_ALIAS.parent.exists():
        spec = load_workflow(LEGACY_ALIAS_SOURCE)
        ui = to_ui_format(
            spec,
            LEGACY_ALIAS_PARAMS,
            title=(
                "ALAM EL KORA production pipeline - rebuilt from the verified "
                "qwen image generation.json baseline"
            ),
        )
        LEGACY_ALIAS.write_text(json.dumps(ui, indent=2, ensure_ascii=False), encoding="utf-8")
        written.append(str(LEGACY_ALIAS))

    return written


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--skip-legacy-alias", action="store_true")
    args = parser.parse_args()

    for target in export_all(args.out_dir, repair_legacy=not args.skip_legacy_alias):
        print(f"[export] wrote {target}")


if __name__ == "__main__":
    main()
