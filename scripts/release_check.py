#!/usr/bin/env python3
"""Fail a release when private runtime data or likely credentials are publishable."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {
    "README.md",
    "LICENSE",
    "SECURITY.md",
    "CONTRIBUTING.md",
    ".github/workflows/ci.yml",
}
BLOCKED_PREFIXES = (
    ".playwright-cli/",
    "backups/",
    "build/",
    "dist/",
    "output/",
)
BLOCKED_FILES = {"docs/RELEASE_FACTS.md"}
ALLOWED_DATA_FILES = {"data/.gitkeep"}
TEXT_SUFFIXES = {
    "",
    ".css",
    ".html",
    ".ini",
    ".js",
    ".json",
    ".md",
    ".py",
    ".toml",
    ".txt",
    ".yml",
    ".yaml",
}
SECRET_PATTERNS = {
    "absolute local path": re.compile(r"/Users/lionman(?:/|\\b)"),
    "Clawby-style key": re.compile(r"\bpk_(?!test_)[A-Za-z0-9_-]{20,}\b"),
    "OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
}
FAKE_KEYS = {"pk_abcdefghijklmnopqrstuvwxyz"}


def candidate_files() -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return sorted(line for line in result.stdout.splitlines() if line)

    ignored_dirs = {".git", ".venv", "__pycache__", "build", "dist"}
    return sorted(
        str(path.relative_to(ROOT))
        for path in ROOT.rglob("*")
        if path.is_file() and not any(part in ignored_dirs for part in path.parts)
    )


def main() -> int:
    files = candidate_files()
    errors: list[str] = []

    missing = sorted(REQUIRED.difference(files))
    errors.extend(f"missing required release file: {path}" for path in missing)

    for relative in files:
        if relative in BLOCKED_FILES or relative.startswith(BLOCKED_PREFIXES):
            errors.append(f"private or generated path is publishable: {relative}")
        if relative.startswith("data/") and relative not in ALLOWED_DATA_FILES:
            errors.append(f"runtime data is publishable: {relative}")

        path = ROOT / relative
        if path.suffix.lower() not in TEXT_SUFFIXES or path.stat().st_size > 1_000_000:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for label, pattern in SECRET_PATTERNS.items():
            for match in pattern.finditer(text):
                if match.group(0) in FAKE_KEYS:
                    continue
                errors.append(f"{label} found in {relative}")

    if errors:
        print("Release check failed:")
        for error in sorted(set(errors)):
            print(f"- {error}")
        return 1

    print(f"Release check passed: {len(files)} publishable files checked.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
