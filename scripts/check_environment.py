#!/usr/bin/env python3
"""Inspect the local RootPainter runtime without changing it."""

from __future__ import annotations

import importlib.metadata
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path


SKILL_DIR = Path(__file__).resolve().parents[1]
UPSTREAM_DIR = SKILL_DIR / "references" / "root_painter_repository"
PYPROJECT = UPSTREAM_DIR / "trainer" / "pyproject.toml"


def read_requirement() -> tuple[str | None, str | None]:
    if not PYPROJECT.is_file():
        return None, None
    text = PYPROJECT.read_text(encoding="utf-8")
    requires = re.search(r'^\s*requires-python\s*=\s*"([^"]+)"', text, re.MULTILINE)
    version = re.search(r'^\s*version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    return (
        requires.group(1) if requires else None,
        version.group(1) if version else None,
    )


def package_version(*names: str) -> str | None:
    for name in names:
        try:
            return importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            continue
    return None


def main() -> int:
    requirement, bundled_version = read_requirement()
    python_ok = (3, 11) <= sys.version_info[:2] < (3, 13)
    trainer_version = package_version("root_painter_trainer", "root-painter-trainer")
    trainer_command = shutil.which("start-trainer")

    print("# RootPainter Environment Check")
    print()
    print(f"- Python: `{sys.version.split()[0]}` at `{sys.executable}`")
    print(f"- Python supported by bundled trainer: `{requirement or 'not found'}`")
    print(f"- Bundled trainer source version: `{bundled_version or 'not found'}`")
    print(f"- Installed `root-painter-trainer`: `{trainer_version or 'not installed'}`")
    print(f"- `start-trainer` command: `{trainer_command or 'not found on PATH'}`")

    if not python_ok:
        print("- Python compatibility: **WARNING** - use Python 3.11 or 3.12.")
    else:
        print("- Python compatibility: OK")

    torch_available = importlib.util.find_spec("torch") is not None
    gpu_kind = None
    gpu_available = False
    torch_version = None
    if torch_available:
        try:
            import torch  # type: ignore

            torch_version = torch.__version__
            gpu_available = bool(torch.cuda.is_available())
            if gpu_available:
                gpu_kind = torch.cuda.get_device_name(0)
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                gpu_available = True
                gpu_kind = "Apple Metal (MPS)"
        except Exception as exc:  # pragma: no cover - environment-dependent
            print(f"- PyTorch import: **WARNING** - {exc}")
    print(f"- PyTorch: `{torch_version or ('installed' if torch_available else 'not installed')}`")
    print(f"- Training accelerator: `{gpu_kind or ('available' if gpu_available else 'not detected')}`")

    settings_path = Path.home() / "root_painter_settings.json"
    if settings_path.is_file():
        try:
            settings = json.loads(settings_path.read_text(encoding="utf-8"))
            sync_dir = settings.get("sync_dir")
            print(f"- Client settings: `{settings_path}`")
            print(f"- Client sync directory: `{sync_dir}`")
            if sync_dir:
                print(f"- Sync directory exists: `{Path(sync_dir).is_dir()}`")
        except Exception as exc:
            print(f"- Client settings: **WARNING** - cannot read `{settings_path}`: {exc}")
    else:
        print(f"- Client settings: not found at `{settings_path}`")

    print()
    print("RootPainter training and folder segmentation require a supported accelerator;")
    print("the client alone can still perform conversions, composites, and measurements.")
    return 0 if python_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
