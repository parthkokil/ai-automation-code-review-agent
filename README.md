# AI-Powered Automation Code Review Agent

A Python command-line AI agent powered by Google Gemini that reviews Selenium, PyTest, and Behave Python automation code and generates terminal, JSON, and offline HTML reports.

## What the Agent Does

- Scans a single `.py` file or recursively scans a project folder (skipping `.venv`, `venv`, `__pycache__`, `.git`, `reports`, `allure-results`, and `.pytest_cache`).
- Labels each file's role (`Test`, `Page Object`, `Step Definition`, `Utility`, `Setup`, or `Other`) so rules match the file's purpose.
- Adds 1-based line numbers and sends each file to Gemini for structured JSON review.
- Runs a cross-file pass to detect duplicated flows across multiple files.
- Produces a terminal summary, raw JSON report, and a single self-contained HTML report with embedded charts.

## Detected Issues & Priorities

| Issue Type | Priority | Severity | Examples |
| :--- | :--- | :--- | :--- |
| Weak or missing assertions | P1 | High | `assert True`, test functions with no `assert` |
| Unstable locators | P1 | High | `/html/body/...`, `//div[3]/div[2]/button` |
| Fixed waits | P2 | Medium | `time.sleep(5)` instead of `WebDriverWait` |
| Hardcoded test data | P2 | Medium | Emails, passwords, full URLs in code |
| Duplicate code | P3 | Low | Repeated login steps across tests or files |

## Tech Stack

- Python 3.12 (`.venv`)
- Google Gen AI SDK (`google-genai`) with `gemini-3.5-flash-lite` (free tier)
- `python-dotenv`
- `Jinja2`
- `matplotlib`

## Setup (Windows PowerShell)

1. Create and activate the virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your free Google AI Studio key:
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env`:
   ```env
   GEMINI_API_KEY=your_actual_api_key_here
   ```

## How to Run

Review a single file:
```powershell
python review_agent.py samples/bad_test.py
```

Review an entire project folder:
```powershell
python review_agent.py samples/sample_project
```

### Reviewing Your Own Existing Project

You do **not** need to copy your testing project into this folder. Keep your existing automation project wherever it is and point the agent to its path:

1. Open PowerShell **inside this agent folder** (`AI_Agent_Project`) and activate `.venv`:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
2. Run `review_agent.py` with the full path to your testing project folder (wrap the path in quotes if it contains spaces):
   ```powershell
   python review_agent.py "C:\path\to\your-automation-project"
   ```
   *(You can also review a single file or subfolder inside your project, e.g. `python review_agent.py "C:\path\to\your-automation-project\tests"`.)*
3. The agent automatically skips `.venv`, `__pycache__`, `.git`, `reports`, `allure-results`, `.pytest_cache`, and non-Python files (`.feature`, `.ini`, `.json`, `.xlsx`), labels your files (`tests/`, `pageObjects/` or `pages/`, `steps/`, `utilities/`, `conftest.py`, `environment.py`), and saves the reports in this agent's `reports/` folder.

> **Privacy note:** With a free-tier Gemini API key, review only personal or practice projects—never company or confidential repositories.

## Report Outputs

Each run prints a file-grouped summary in the terminal and creates two timestamped files in `reports/`:
- `reports/review_report_<YYYY-MM-DD_HH-MM>.json` — Raw structured findings and summary counts.
- `reports/review_report_<YYYY-MM-DD_HH-MM>.html` — Offline, shareable HTML report with summary cards, embedded pie & bar charts, "Fix These First" top 5, sorted priority table (`P1` → `P3`), expandable file details, and clean files list.

## Sample Input & Output

**Sample input (`samples/bad_test.py` excerpt):**
```python
driver.get("https://practice-shop.local/login")
driver.find_element(By.XPATH, "/html/body/div[1]/div[2]/form/input[1]").send_keys("qa_user@example.com")
time.sleep(5)
assert True
```

**Sample terminal output excerpt:**
```text
File: samples\bad_test.py  (Role: Other)
----------------------------------------------------------------------
  [P1 | High] Line 9 - Unstable locators
    Code   : driver.find_element(By.XPATH, "/html/body/div[1]/div[2]/form/input[1]")
    Problem: Used an absolute XPath starting from the root html element.
    Risk   : Absolute XPaths break easily if any parent element or DOM structure changes.
    Fix    : driver.find_element(By.ID, "username")
  [P1 | High] Line 13 - Weak or missing assertions
    Code   : assert True
    ...
  [P2 | Medium] Line 12 - Fixed waits
    Code   : time.sleep(5)
    ...
```
