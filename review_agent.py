"""Main CLI entry point for the AI-Powered Automation Code Review Agent."""

import argparse
import time
from pathlib import Path
from google import genai

import config
from report_generator import print_terminal_report
from reviewer import find_cross_file_duplicates, review_file, validate_api_key
from scanner import scan_target
from schema import ReviewFinding


def main() -> None:
    """Parse CLI arguments, scan Python files, run reviews, and print the report."""
    parser = argparse.ArgumentParser(
        description="AI-Powered Automation Code Review Agent"
    )
    parser.add_argument("target", help="Path to a Python file or project folder")
    args = parser.parse_args()

    try:
        file_entries = scan_target(Path(args.target))
        validate_api_key()
    except (FileNotFoundError, ValueError) as err:
        print(f"Error: {err}")
        raise SystemExit(1)

    client = genai.Client()
    results_by_file: dict[str, list[ReviewFinding]] = {}
    roles_by_file: dict[str, str] = {}
    skipped_files: dict[str, str] = {}
    reviewed_entries: list[tuple[Path, str]] = []

    total = len(file_entries)
    print(f"Found {total} Python file(s) to review.\n")

    for index, (file_path, role) in enumerate(file_entries, start=1):
        path_str = str(file_path)
        roles_by_file[path_str] = role
        print(f"[{index}/{total}] Reviewing {path_str} (Role: {role})...")

        findings, error_message = review_file(path_str, file_role=role, client=client)
        results_by_file[path_str] = findings

        if error_message:
            skipped_files[path_str] = error_message
        else:
            reviewed_entries.append((file_path, role))

        if index < total:
            time.sleep(config.API_PAUSE_SECONDS)

    if len(reviewed_entries) >= 2:
        time.sleep(config.API_PAUSE_SECONDS)
        print("\nRunning cross-file duplicate code check...")
        cross_duplicates = find_cross_file_duplicates(reviewed_entries, client=client)
        for dup in cross_duplicates:
            if dup.file_path in results_by_file:
                results_by_file[dup.file_path].append(dup)

    print_terminal_report(
        results_by_file,
        roles_by_file=roles_by_file,
        skipped_files=skipped_files,
    )


if __name__ == "__main__":
    main()
