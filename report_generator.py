"""Generates terminal, JSON, and self-contained HTML reports with charts."""

import base64
from collections import Counter
from datetime import datetime
import io
import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
import matplotlib

# Use non-interactive backend so charts render in memory without GUI windows
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from schema import ReviewFinding

PRIORITY_ORDER = {"P1": 1, "P2": 2, "P3": 3}
REPORTS_DIR = Path("reports")
TEMPLATES_DIR = Path(__file__).parent / "templates"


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


def _figure_to_base64(fig) -> str:
    """Convert a matplotlib figure to a base64 PNG string and close the figure."""
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode("utf-8")


def create_pie_chart_base64(all_findings: list[ReviewFinding]) -> str:
    """Draw a pie chart of issue counts grouped by issue_type."""
    counts = Counter(item.issue_type for item in all_findings)
    labels = list(counts.keys())
    values = list(counts.values())

    colors = ["#dc2626", "#ea580c", "#2563eb", "#7c3aed", "#16a34a"]
    fig, ax = plt.subplots(figsize=(5.5, 4.0))
    ax.pie(
        values,
        labels=labels,
        autopct="%1.0f%%",
        startangle=140,
        colors=colors[: len(labels)],
    )
    ax.axis("equal")
    return _figure_to_base64(fig)


def create_bar_chart_base64(results_by_file: dict[str, list[ReviewFinding]]) -> str:
    """Draw a bar chart of issue counts per file."""
    labels = [Path(path).name for path in results_by_file]
    values = [len(findings) for findings in results_by_file.values()]

    fig, ax = plt.subplots(figsize=(5.8, 4.0))
    bars = ax.bar(labels, values, color="#2563eb")
    ax.set_ylabel("Issues Found")
    ax.set_ylim(0, max(values, default=1) + 1)
    plt.xticks(rotation=25, ha="right")

    for bar, count in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.1,
            str(count),
            ha="center",
            va="bottom",
            fontsize=9,
        )

    return _figure_to_base64(fig)


def generate_all_reports(
    target_name: str,
    results_by_file: dict[str, list[ReviewFinding]],
    roles_by_file: dict[str, str] | None = None,
    skipped_files: dict[str, str] | None = None,
) -> tuple[Path, Path]:
    """Save timestamped JSON and self-contained HTML reports under reports/."""
    roles = roles_by_file or {}
    skipped = skipped_files or {}
    now = datetime.now()
    timestamp_slug = now.strftime("%Y-%m-%d_%H-%M")
    display_time = now.strftime("%Y-%m-%d %H:%M:%S")

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    json_path = REPORTS_DIR / f"review_report_{timestamp_slug}.json"
    html_path = REPORTS_DIR / f"review_report_{timestamp_slug}.html"

    all_findings: list[ReviewFinding] = []
    file_sections = []
    clean_files = []

    for file_path, findings in results_by_file.items():
        role = roles.get(file_path, "Other")
        sorted_items = sort_findings(findings)
        skipped_reason = skipped.get(file_path)

        if not skipped_reason:
            all_findings.extend(sorted_items)
            if not sorted_items:
                clean_files.append({"file_path": file_path, "role": role})

        file_sections.append(
            {
                "file_path": file_path,
                "role": role,
                "findings": [item.model_dump() for item in sorted_items],
                "skipped_reason": skipped_reason,
            }
        )

    sorted_all = sort_findings(all_findings)
    high_count = sum(1 for item in sorted_all if item.severity == "High")
    medium_count = sum(1 for item in sorted_all if item.severity == "Medium")
    low_count = sum(1 for item in sorted_all if item.severity == "Low")

    payload = {
        "project_name": target_name,
        "generated_at": display_time,
        "files_scanned": len(results_by_file),
        "files_skipped": len(skipped),
        "total_issues": len(sorted_all),
        "summary_by_severity": {
            "High": high_count,
            "Medium": medium_count,
            "Low": low_count,
        },
        "clean_files": clean_files,
        "skipped_files": skipped,
        "findings": [item.model_dump() for item in sorted_all],
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    pie_chart = create_pie_chart_base64(sorted_all) if sorted_all else ""
    bar_chart = create_bar_chart_base64(results_by_file) if sorted_all else ""

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template("report_template.html")
    rendered_html = template.render(
        project_name=target_name,
        generated_at=display_time,
        files_scanned=len(results_by_file),
        total_issues=len(sorted_all),
        high_count=high_count,
        medium_count=medium_count,
        low_count=low_count,
        pie_chart=pie_chart,
        bar_chart=bar_chart,
        top_issues=[item.model_dump() for item in sorted_all[:5]],
        all_findings=[item.model_dump() for item in sorted_all],
        file_sections=file_sections,
        clean_files=clean_files,
    )
    html_path.write_text(rendered_html, encoding="utf-8")

    return json_path, html_path
