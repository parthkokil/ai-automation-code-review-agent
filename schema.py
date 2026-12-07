"""JSON output schemas for Gemini structured output and final findings."""

from typing import Literal
from pydantic import BaseModel, Field

IssueType = Literal[
    "Hardcoded test data",
    "Weak or missing assertions",
    "Unstable locators",
    "Fixed waits",
    "Duplicate code",
]


class GeminiFinding(BaseModel):
    """Single issue returned directly by Gemini for one file."""

    issue_type: IssueType
    line_number: int = Field(description="1-based line number from the numbered code")
    code_snippet: str = Field(description="The exact offending line or short snippet")
    problem: str = Field(description="Clear description of what is wrong")
    why_it_matters: str = Field(description="The automation risk if left unfixed")
    suggested_fix: str = Field(description="Corrected code snippet or practical fix")


class GeminiReviewResponse(BaseModel):
    """Top-level wrapper expected from Gemini's JSON response."""

    findings: list[GeminiFinding]


class CrossFileDuplicateFinding(BaseModel):
    """Duplicate code finding returned by the cross-file comparison pass."""

    file_path: str = Field(description="Exact file path where the duplicate appears")
    line_number: int = Field(description="1-based starting line of the duplicated block")
    code_snippet: str = Field(description="Short snippet from the duplicated block")
    problem: str = Field(description="Which files share this duplicated logic")
    why_it_matters: str = Field(description="Maintenance risk of keeping duplicate blocks")
    suggested_fix: str = Field(description="Where to extract the shared logic (fixture/Page Object/utility)")


class CrossFileDuplicateResponse(BaseModel):
    """Top-level wrapper for cross-file duplicate findings."""

    findings: list[CrossFileDuplicateFinding]


class ReviewFinding(BaseModel):
    """Complete finding enriched with file metadata and priority rules."""

    file_path: str
    file_role: str
    issue_type: IssueType
    line_number: int
    code_snippet: str
    problem: str
    why_it_matters: str
    suggested_fix: str
    priority: Literal["P1", "P2", "P3"]
    severity: Literal["High", "Medium", "Low"]
