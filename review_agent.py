"""Main CLI entry point for the AI-Powered Automation Code Review Agent."""

import argparse
from report_generator import print_terminal_report
from reviewer import review_file


def main() -> None:
    """Parse command-line arguments and run the single-file code review."""
    parser = argparse.ArgumentParser(
        description="AI-Powered Automation Code Review Agent"
    )
    parser.add_argument("target", help="Path to a Python file to review")
    args = parser.parse_args()

    print(f"Reviewing: {args.target}...\n")
    findings = review_file(args.target)
    print_terminal_report({args.target: findings})


if __name__ == "__main__":
    main()
