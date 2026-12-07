"""Handles reading code files, adding line numbers, and calling Gemini safely."""

import json
import os
from pathlib import Path

import httpx2
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

import config
from prompts import (
    CROSS_FILE_DUPLICATE_INSTRUCTION,
    SYSTEM_INSTRUCTION,
    build_cross_file_prompt,
    build_user_prompt,
)
from schema import (
    CrossFileDuplicateResponse,
    GeminiReviewResponse,
    ReviewFinding,
)


def validate_api_key() -> None:
    """Load .env and verify that GEMINI_API_KEY is configured."""
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError(
            "GEMINI_API_KEY is missing or still set to the placeholder.\n"
            "Copy .env.example to .env and paste your real Google AI Studio API key."
        )


def add_line_numbers(code: str) -> str:
    """Prefix every line with its 1-based line number so Gemini reports exact lines."""
    lines = code.splitlines()
    return "\n".join(f"{index}: {line}" for index, line in enumerate(lines, start=1))


def build_review_finding(
    file_path: str,
    file_role: str,
    issue_type: str,
    line_number: int,
    code_snippet: str,
    problem: str,
    why_it_matters: str,
    suggested_fix: str,
) -> ReviewFinding:
    """Build a ReviewFinding with priority/severity assigned from config.py."""
    rule = config.PRIORITY_RULES.get(issue_type, config.DEFAULT_PRIORITY)
    return ReviewFinding(
        file_path=file_path,
        file_role=file_role,
        issue_type=issue_type,
        line_number=line_number,
        code_snippet=code_snippet,
        problem=problem,
        why_it_matters=why_it_matters,
        suggested_fix=suggested_fix,
        priority=rule["priority"],
        severity=rule["severity"],
    )


def format_api_error(err: errors.APIError) -> str:
    """Convert Gemini API error codes into friendly beginner-readable messages."""
    code = getattr(err, "code", None)
    if code == 429:
        return "Free-tier rate limit or daily quota reached (HTTP 429). Wait a minute and try again."
    if code == 503:
        return "Gemini server is temporarily busy (HTTP 503). Please try again shortly."
    if code in (400, 401, 403):
        return f"API key rejected or invalid request (HTTP {code}). Check GEMINI_API_KEY in .env."
    return f"Gemini API error (HTTP {code}): {err}"


def _call_structured_gemini(
    client: genai.Client,
    system_instruction: str,
    user_prompt: str,
    response_schema,
):
    """Send a structured-output request to Gemini and validate the parsed response."""
    response = client.models.generate_content(
        model=config.MODEL_NAME,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=config.TEMPERATURE,
            response_mime_type="application/json",
            response_schema=response_schema,
        ),
    )
    if response.parsed is not None:
        return response.parsed
    if not response.text:
        raise ValueError("Model returned an empty response.")
    return response_schema.model_validate_json(response.text)


def review_file(
    file_path: str,
    file_role: str = "Other",
    client: genai.Client | None = None,
) -> tuple[list[ReviewFinding], str | None]:
    """Review one Python file safely. Returns (findings, error_message)."""
    try:
        source_code = Path(file_path).read_text(encoding="utf-8")
    except OSError as err:
        reason = f"Could not read file: {err}"
        print(f"  [WARNING] Skipping {file_path} -> {reason}")
        return [], reason

    if not source_code.strip():
        return [], None

    numbered_code = add_line_numbers(source_code)
    active_client = client or genai.Client()

    try:
        parsed = _call_structured_gemini(
            active_client,
            SYSTEM_INSTRUCTION,
            build_user_prompt(file_path, file_role, numbered_code),
            GeminiReviewResponse,
        )
    except errors.APIError as err:
        reason = format_api_error(err)
        print(f"  [WARNING] Skipping {file_path} -> {reason}")
        return [], reason
    except (httpx2.HTTPError, OSError) as err:
        reason = f"Network error while contacting Gemini: {err}"
        print(f"  [WARNING] Skipping {file_path} -> {reason}")
        return [], reason
    except (ValidationError, json.JSONDecodeError, ValueError) as err:
        reason = f"Could not parse Gemini response as valid JSON: {err}"
        print(f"  [WARNING] Skipping {file_path} -> {reason}")
        return [], reason

    findings = [
        build_review_finding(
            file_path=file_path,
            file_role=file_role,
            issue_type=item.issue_type,
            line_number=item.line_number,
            code_snippet=item.code_snippet,
            problem=item.problem,
            why_it_matters=item.why_it_matters,
            suggested_fix=item.suggested_fix,
        )
        for item in parsed.findings
    ]
    return findings, None


def find_cross_file_duplicates(
    file_entries: list[tuple[Path, str]],
    client: genai.Client | None = None,
) -> list[ReviewFinding]:
    """Run one final Gemini pass across all scanned files to spot cross-file duplicates."""
    bundle: list[tuple[str, str, str]] = []
    roles_lookup: dict[str, str] = {}

    for path_obj, role in file_entries:
        try:
            text = path_obj.read_text(encoding="utf-8")
        except OSError:
            continue
        if text.strip():
            path_str = str(path_obj)
            bundle.append((path_str, role, add_line_numbers(text)))
            roles_lookup[path_str] = role

    if len(bundle) < 2:
        return []

    active_client = client or genai.Client()
    try:
        parsed = _call_structured_gemini(
            active_client,
            CROSS_FILE_DUPLICATE_INSTRUCTION,
            build_cross_file_prompt(bundle),
            CrossFileDuplicateResponse,
        )
    except (errors.APIError, httpx2.HTTPError, OSError, ValidationError, json.JSONDecodeError, ValueError) as err:
        print(f"  [WARNING] Cross-file duplicate check skipped -> {err}")
        return []

    return [
        build_review_finding(
            file_path=item.file_path,
            file_role=roles_lookup.get(item.file_path, "Other"),
            issue_type="Duplicate code",
            line_number=item.line_number,
            code_snippet=item.code_snippet,
            problem=item.problem,
            why_it_matters=item.why_it_matters,
            suggested_fix=item.suggested_fix,
        )
        for item in parsed.findings
    ]
