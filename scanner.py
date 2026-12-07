"""Scans files and folders, filters .py files, and labels each file's role."""

import os
from pathlib import Path

import config


def detect_file_role(file_path: Path) -> str:
    """Label a Python file's automation role based on its folder or filename."""
    name = file_path.name.lower()
    parts = {part.lower() for part in file_path.parts[:-1]}

    if name in {"conftest.py", "environment.py"}:
        return "Setup"
    if "steps" in parts:
        return "Step Definition"
    if "pageobjects" in parts or "pages" in parts:
        return "Page Object"
    if "utilities" in parts:
        return "Utility"
    if "tests" in parts or name.startswith("test_"):
        return "Test"
    return "Other"


def scan_target(target_path: Path) -> list[tuple[Path, str]]:
    """Collect .py files (skipping ignored folders) and pair each with its role."""
    if not target_path.exists():
        raise FileNotFoundError(f"Path not found: {target_path}")

    if target_path.is_file():
        if target_path.suffix.lower() != ".py":
            raise ValueError(
                f"Only Python (.py) files can be reviewed. Got: {target_path.name}"
            )
        return [(target_path, detect_file_role(target_path))]

    collected: list[tuple[Path, str]] = []
    skip_lower = {folder.lower() for folder in config.SKIP_DIRS}

    for root, dirnames, filenames in os.walk(target_path):
        # Prune skipped directories in-place so os.walk never enters them
        dirnames[:] = sorted(
            d for d in dirnames if d.lower() not in skip_lower
        )
        for filename in sorted(filenames):
            if filename.lower().endswith(".py"):
                full_path = Path(root) / filename
                collected.append((full_path, detect_file_role(full_path)))

    if not collected:
        raise ValueError(f"No Python (.py) files found in folder: {target_path}")

    return collected
