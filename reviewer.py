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
from prompts import SYSTEM_INSTRUCTION, build_user_prompt
from schema import GeminiReviewResponse, ReviewFinding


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


def enrich_finding(file_path: str, file_role: str, raw_finding) -> ReviewFinding:
    """Attach file metadata and config-driven priority/severity to a Gemini finding."""
    rule = config.PRIORITY_RULES.get(raw_finding.issue_type, config.DEFAULT_PRIORITY)
    return ReviewFinding(
        file_path=file_path,
        file_role=file_role,
        issue_type=raw_finding.issue_type,
        line_number=raw_finding.line_number,
        code_snippet=raw_finding.code_snippet,
        problem=raw_finding.problem,
        why_it_matters=raw_finding.why_it_matters,
        suggested_fix=raw_finding.suggested_fix,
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
        response = active_client.models.generate_content(
            model=config.MODEL_NAME,
            contents=build_user_prompt(file_path, numbered_code),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=config.TEMPERATURE,
                response_mime_type="application/json",
                response_schema=GeminiReviewResponse,
            ),
        )
        parsed = response.parsed
        if parsed is None:
            if not response.text:
                raise ValueError("Model returned an empty response.")
            parsed = GeminiReviewResponse.model_validate_json(response.text)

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

    findings = [enrich_finding(file_path, file_role, item) for item in parsed.findings]
    return findings, None
