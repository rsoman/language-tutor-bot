"""PreToolUse hook entry point. Thin: reads the call, asks guard.decide, exits 0 or 2."""

from pathlib import Path
from typing import TextIO


def run_hook(stdin: TextIO, stderr: TextIO, *, role: str | None, project_dir: Path) -> int:
    raise NotImplementedError


def main() -> None:
    raise NotImplementedError
