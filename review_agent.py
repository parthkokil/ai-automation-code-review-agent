"""Main CLI entry point for the AI-Powered Automation Code Review Agent."""

import argparse
from pathlib import Path
from google import genai

from report_generator import print_terminal_report
from reviewer import review_file, validate_api_key


def validate_target_path(target_str: str) -> Path:
    """Ensure the user supplied an existing .py file (folder support added in Step 9)."""
    target = Path(target_str)
    if not target.exists():
        raise FileNotFoundError(f"Path not found: {target_str}")

    if target.is_dir():
        raise ValueError(
            "Folder scanning will be added in Step 9. For now, please pass a single .py file."
        )

    if target.suffix.lower() != ".py":
        raise ValueError(
            f"Only Python (.py) files can be reviewed. Got: {target.name}"
        )
    return target


def main() -> None:
    """Parse command-line arguments, validate inputs, and run the code review."""
    parser = argparse.ArgumentParser(
        description="AI-Powered Automation Code Review Agent"
    )
    parser.add_argument("target", help="Path to a Python file to review")
    args = parser.parse_args()

    try:
        target_path = validate_target_path(args.target)
        validate_api_key()
    except (FileNotFoundError, ValueError) as err:
        print(f"Error: {err}")
        raise SystemExit(1)

    client = genai.Client()
    print(f"Reviewing: {target_path}...\n")

    findings, error_message = review_file(str(target_path), client=client)
    skipped_files = {str(target_path): error_message} if error_message else {}

    print_terminal_report({str(target_path): findings}, skipped_files=skipped_files)


if __name__ == "__main__":
    main()
