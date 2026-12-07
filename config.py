"""Central configuration for the AI Code Review Agent."""

# Active free-tier Gemini Flash model
MODEL_NAME = "gemini-3.5-flash-lite"

# Low temperature (0.0 to 0.2) keeps code reviews consistent and factual
TEMPERATURE = 0.1

# Short pause (in seconds) between API calls to respect free-tier rate limits
API_PAUSE_SECONDS = 2.0

# Folder names to skip completely during recursive project scanning
SKIP_DIRS = {
    ".venv",
    "venv",
    "__pycache__",
    ".git",
    "reports",
    "allure-results",
    ".pytest_cache",
}

# Priority & severity mapping kept in ONE place for easy tuning
PRIORITY_RULES = {
    "Weak or missing assertions": {"priority": "P1", "severity": "High"},
    "Unstable locators": {"priority": "P1", "severity": "High"},
    "Fixed waits": {"priority": "P2", "severity": "Medium"},
    "Hardcoded test data": {"priority": "P2", "severity": "Medium"},
    "Duplicate code": {"priority": "P3", "severity": "Low"},
}

DEFAULT_PRIORITY = {"priority": "P2", "severity": "Medium"}
