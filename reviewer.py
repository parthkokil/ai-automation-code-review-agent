"""Handles reading code files, adding line numbers, and calling Gemini."""

from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types

import config
from prompts import SYSTEM_INSTRUCTION, build_user_prompt
from schema import GeminiReviewResponse, ReviewFinding

# Load GEMINI_API_KEY from .env into environment variables
load_dotenv()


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


def review_file(file_path: str, file_role: str = "Other") -> list[ReviewFinding]:
    """Read a single Python file, send it to Gemini, and return structured findings."""
    source_code = Path(file_path).read_text(encoding="utf-8")
    numbered_code = add_line_numbers(source_code)

    client = genai.Client()
    response = client.models.generate_content(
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
        parsed = GeminiReviewResponse.model_validate_json(response.text)

    return [enrich_finding(file_path, file_role, item) for item in parsed.findings]
