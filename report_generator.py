"""Generates terminal reports (and later JSON/HTML reports) from review findings."""

from schema import ReviewFinding

PRIORITY_ORDER = {"P1": 1, "P2": 2, "P3": 3}


def sort_findings(findings: list[ReviewFinding]) -> list[ReviewFinding]:
    """Sort findings by priority (P1 -> P3) and then by line number."""
    return sorted(
        findings,
        key=lambda item: (PRIORITY_ORDER.get(item.priority, 99), item.line_number),
    )


def print_terminal_report(
    results_by_file: dict[str, list[ReviewFinding]],
    roles_by_file: dict[str, str] | None = None,
    skipped_files: dict[str, str] | None = None,
) -> None:
    """Print a clean, file-grouped report and overall summary counts to the terminal."""
    roles = roles_by_file or {}
    skipped = skipped_files or {}
    total_files = len(results_by_file)
    all_findings: list[ReviewFinding] = []

    print("\n" + "=" * 70)
    print("AI AUTOMATION CODE REVIEW REPORT")
    print("=" * 70)

    for file_path, findings in results_by_file.items():
        role = roles.get(file_path, "Other")
        if file_path in skipped:
            print(f"\nFile: {file_path}  (Role: {role})")
            print("-" * 70)
            print(f"  [SKIPPED] {skipped[file_path]}")
            continue

        sorted_items = sort_findings(findings)
        all_findings.extend(sorted_items)

        print(f"\nFile: {file_path}  (Role: {role})")
        print("-" * 70)

        if not sorted_items:
            print("  No issues found.")
            continue

        for item in sorted_items:
            print(
                f"  [{item.priority} | {item.severity}] "
                f"Line {item.line_number} - {item.issue_type}"
            )
            print(f"    Code   : {item.code_snippet}")
            print(f"    Problem: {item.problem}")
            print(f"    Risk   : {item.why_it_matters}")
            print(f"    Fix    : {item.suggested_fix}")

    high_count = sum(1 for item in all_findings if item.severity == "High")
    medium_count = sum(1 for item in all_findings if item.severity == "Medium")
    low_count = sum(1 for item in all_findings if item.severity == "Low")

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("-" * 70)
    print(f"  Files scanned : {total_files}")
    if skipped:
        print(f"  Files skipped : {len(skipped)}")
    print(f"  Total issues  : {len(all_findings)}")
    print(f"  P1 / High     : {high_count}")
    print(f"  P2 / Medium   : {medium_count}")
    print(f"  P3 / Low      : {low_count}")
    print("=" * 70)
