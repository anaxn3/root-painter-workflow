#!/usr/bin/env python3
"""Install this repository as a personal Codex skill."""

from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path


def default_codex_home() -> Path:
    configured = os.environ.get("CODEX_HOME")
    return Path(configured).expanduser() if configured else Path.home() / ".codex"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex-home", type=Path, default=default_codex_home())
    parser.add_argument(
        "--force",
        action="store_true",
        help="Replace an existing root-painter-workflow skill.",
    )
    args = parser.parse_args()

    source = Path(__file__).resolve().parents[1]
    target = (args.codex_home.expanduser().resolve() / "skills" / "root-painter-workflow")

    if source == target:
        print(f"Already installed at {target}; no copy required.")
        return 0
    if not (source / "SKILL.md").is_file():
        raise SystemExit(f"SKILL.md not found in repository root: {source}")
    if target.exists() and not args.force:
        raise SystemExit(
            f"Target already exists: {target}\n"
            "Use --force only when you intentionally want to replace it."
        )

    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(
        source,
        target,
        ignore=shutil.ignore_patterns(
            ".git",
            "__pycache__",
            "*.pyc",
            ".venv",
            ".pytest_cache",
        ),
    )
    print(f"Installed {target}")
    print("Start a new Codex chat and invoke $root-painter-workflow.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
