# Self-Healing Test Automation Agent
## Technical Guide — Developer Reference

> **Version**: 1.0.0
> **Audience**: SDET Engineers, DevOps Engineers, Backend Developers
> **Stack**: Python 3.11 | LangGraph | Anthropic Claude | Playwright

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Project Structure](#2-project-structure)
3. [Core Modules Deep Dive](#3-core-modules-deep-dive)
4. [LangGraph State Machine](#4-langgraph-state-machine)
5. [LLM Prompting Strategy](#5-llm-prompting-strategy)
6. [DOM Analysis Pipeline](#6-dom-analysis-pipeline)
7. [Test Rewriting Engine](#7-test-rewriting-engine)
8. [Configuration Reference](#8-configuration-reference)
9. [Extending the Agent](#9-extending-the-agent)
10. [Debugging & Troubleshooting](#10-debugging--troubleshooting)

---

## 1. Architecture Overview

### System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   SELF-HEALING AGENT                     │
├─────────────┬──────────────────┬────────────────────────┤
│  DETECTION  │    AI HEALING    │      VERIFICATION      │
│             │                  │                        │
│  pytest     │  LangGraph FSM   │  Re-run patched test  │
│  runner     │  ┌────────────┐  │                        │
│             │  │  context   │  │  Generate reports      │
│  Failure    │  │  capture   │  │  (JSON + HTML)         │
│  parser     │  ├────────────┤  │                        │
│             │  │  Claude AI │  │                        │
│  Selector   │  │  (Anthropic│  │                        │
│  extractor  │  │   API)     │  │                        │
│             │  ├────────────┤  │                        │
│             │  │  selector  │  │                        │
│             │  │  validator │  │                        │
│             │  ├────────────┤  │                        │
│             │  │  AST file  │  │                        │
│             │  │  rewriter  │  │                        │
│             │  └────────────┘  │                        │
├─────────────┴──────────────────┴────────────────────────┤
│               PLAYWRIGHT (Browser Automation)            │
│    Headless Chromium  |  DOM Capture  |  Screenshots     │
└─────────────────────────────────────────────────────────┘
```

### Data Flow

```
Test Suite
    |
    v
pytest (subprocess)
    |
    v
failure_detector.py  ->  TestFailure objects
    |
    v (for each failure)
healing_agent.py (LangGraph)
    |
    ├── dom_analyzer.py  ->  DOM HTML, interactive elements, screenshot
    |
    ├── anthropic SDK    ->  proposed_selector, confidence, reasoning
    |
    ├── dom_analyzer.py  ->  validate_selector() -> True/False
    |
    ├── test_rewriter.py ->  patch test file, create backup
    |
    └── pytest (subprocess) -> verify fix
            |
            v
        reporter.py  ->  HealRecord
            |
            v
    HealReport -> JSON + HTML + Terminal
```

---

## 2. Project Structure

```
self-healing-agent/
│
├── main.py                      # Entry point and orchestrator
│
├── agent/
│   ├── __init__.py
│   ├── healing_agent.py         # LangGraph FSM + healing logic
│   ├── failure_detector.py      # pytest runner + failure parser
│   ├── dom_analyzer.py          # Playwright DOM capture + validation
│   ├── test_rewriter.py         # Test file patching (backup + replace)
│   └── reporter.py              # JSON + HTML + terminal reports
│
├── tests/
│   ├── conftest.py              # pytest configuration + fixtures
│   ├── test_login.py            # Demo test suite (v1 selectors)
│   └── test_dashboard.py        # Dashboard tests
│
├── demo_app/
│   ├── index.html               # TechCorp Portal v1 (original)
│   ├── index_v2.html            # TechCorp Portal v2 (broken selectors)
│   ├── dashboard.html           # Dashboard page
│   └── server.py                # Simple HTTP server
│
├── docs/
│   ├── enterprise-onboarding.md # This file's companion
│   ├── technical-guide.md       # This file
│   └── generate_docs.py         # PDF generator
│
├── reports/                     # Auto-generated (gitignored)
│   ├── heal_report_*.json
│   ├── heal_report_*.html
│   └── screenshots/
│
├── requirements.txt
├── .env.example
└── README.md
```

---

## 3. Core Modules Deep Dive

### 3.1 failure_detector.py

Responsible for running tests and parsing failures.

**Key Functions:**

```python
run_tests(test_path, port, extra_args) -> (bool, str)
```
Runs pytest as a subprocess and returns `(passed, stdout+stderr)`.

```python
parse_failures(pytest_output, test_file, port) -> list[TestFailure]
```
Parses pytest output into structured `TestFailure` objects.

**TestFailure Dataclass:**
```python
@dataclass
class TestFailure:
    test_id: str        # tests/test_login.py::test_login_valid_credentials
    test_file: str      # Absolute path
    test_name: str      # test_login_valid_credentials
    error_type: str     # TimeoutError | AssertionError | PlaywrightError
    error_message: str  # Full error from pytest
    failed_selector: str  # The CSS selector that broke
    page_url: str       # http://localhost:8765
    line_number: int    # Line number in test file
    raw_output: str     # Raw pytest block output
```

**Selector Extraction Logic:**
The failure parser searches for selector patterns in the pytest output:
```python
patterns = [
    r'locator\(["\']([^"\']+)["\']\)',   # locator("#id")
    r'fill\(["\']([^"\']+)["\']',         # fill(".class", ...)
    r'click\(["\']([^"\']+)["\']',        # click("#btn")
    r'waiting for\s+(.+?)\s+to be',       # Playwright timeout messages
]
```

---

### 3.2 dom_analyzer.py

Captures page context using Playwright and analyzes the DOM.

**Key Functions:**

```python
capture_page_context(page_url, screenshot_dir) -> dict
```
Launches headless Chromium, navigates to URL, captures DOM and screenshot.
Returns: `{dom_html, screenshot_path, interactive_elements, page_url}`

```python
validate_selector(page_url, selector) -> dict
```
Checks if a CSS selector exists and is visible on the live page.
Returns: `{found: bool, visible: bool, element_info: dict}`

```python
find_candidate_selectors(dom_html, broken_selector) -> list[str]
```
Heuristic keyword-based search for candidate replacement selectors.
Scores elements by keyword overlap with the broken selector name.

```python
get_simplified_dom(dom_html, max_chars=8000) -> str
```
Strips scripts/styles, focuses on body content for LLM consumption.

**Interactive Element Extraction:**
For each element (`input`, `button`, `a`, `select`), captures:
- `tag`, `id`, `class`, `type`, `name`, `placeholder`, `text`, `role`
- Custom `data-*` attributes (data-action, data-testid)

---

### 3.3 test_rewriter.py

Safely patches test files with backup protection.

**Key Functions:**

```python
rewrite_test(test_file, test_name, broken_selector, healed_selector) -> RewriteResult
```
Main rewrite function. Creates backup, finds broken selector in the named test function, replaces it, writes back.

**Rewrite Strategy:**

1. **Function-scoped replacement** (preferred): Parses function boundaries using indentation detection, only replaces within the named test function
2. **Global replacement** (fallback): If function-scoped finds nothing, replaces across entire file

**Line-level replacement:**
```python
# Handles all quote styles:
'"#login-btn"'  ->  '".btn-signin"'
"'#login-btn'"  ->  "'.btn-signin'"
```

**Backup format:** `test_login.py.bak_20260322_143022`

**RewriteResult Dataclass:**
```python
@dataclass
class RewriteResult:
    success: bool
    replacements_made: int
    backup_path: str
    diff_lines: list[str]   # Human-readable diff
    error: Optional[str]
```

---

### 3.4 reporter.py

Generates three report formats from `HealRecord` objects.

**HealRecord Dataclass:**
```python
@dataclass
class HealRecord:
    test_name: str
    broken_selector: str
    healed_selector: str
    heal_attempts: int
    healed: bool
    confidence: str           # "high" | "medium" | "low"
    error_type: str
    llm_reasoning: str
    diff_lines: list[str]
    duration_seconds: float
```

**Report Generation:**
```python
report = create_report(session_id, test_file, records, started_at)
json_path = save_json_report(report, "./reports")
html_path = save_html_report(report, "./reports")
print_terminal_report(report)   # Uses Rich library
```

---

## 4. LangGraph State Machine

### State Definition

```python
class HealingState(TypedDict):
    # Input
    failure: TestFailure
    port: int
    # Context
    dom_html: str
    simplified_dom: str
    interactive_elements: list[dict]
    screenshot_path: str
    candidate_selectors: list[str]
    # Healing
    proposed_selector: str
    selector_valid: bool
    heal_attempts: int
    llm_reasoning: str
    confidence: str
    # Rewrite
    rewrite_result: Optional[RewriteResult]
    backup_path: str
    # Verification
    verification_passed: bool
    # Output
    healed: bool
    error: str
```

### Graph Topology

```
[START]
   |
   v
detect_context          (Playwright: navigate, capture DOM, screenshot)
   |
   v
analyze_with_llm        (Claude API: propose healed selector)
   |
   v
validate_selector       (Playwright: confirm selector exists on live page)
   |
   +-- selector_valid=True  --> rewrite_test --> verify_fix --> [END:healed]
   |
   +-- selector_valid=False, attempts < max --> analyze_with_llm (retry)
   |
   +-- selector_valid=False, attempts >= max --> [END:failed]
```

### Conditional Routing

```python
def should_retry_or_fail(state) -> str:
    if state["selector_valid"]:
        return "rewrite"
    if state["heal_attempts"] < MAX_HEAL_ATTEMPTS:
        return "retry"
    return "give_up"

def verification_result(state) -> str:
    if state["verification_passed"]:
        return "done"
    if state["heal_attempts"] < MAX_HEAL_ATTEMPTS:
        return "retry"
    return "give_up"
```

### Fallback (No LangGraph)

If LangGraph is not installed, `heal_without_langgraph()` runs the same nodes sequentially in a for-loop. Behavior is identical, just without the graph abstraction.

---

## 5. LLM Prompting Strategy

### System Prompt

The system prompt establishes Claude as a Playwright expert:
```
You are an expert test automation engineer specializing in self-healing Playwright tests.
Your job is to analyze broken CSS selectors and find the correct replacement based on the current DOM state.
```

### User Prompt Structure

The prompt provides structured context in order of importance:
1. **Test metadata** — test name, error type, broken selector
2. **Interactive elements list** — formatted inventory of all clickable/fillable elements
3. **Heuristic candidates** — keyword-matched guesses from DOM analysis
4. **Simplified DOM HTML** — truncated to 4000 chars for context window efficiency
5. **Previous attempt** — if retrying, tells Claude what failed

### Response Format

Claude is instructed to respond in strict JSON:
```json
{
  "healed_selector": ".btn-signin",
  "confidence": "high",
  "reasoning": "The original #login-btn is now a button with class btn-signin. Same text 'Sign In', same position in form."
}
```

### Selector Priority Guidance

The prompt instructs Claude to prefer selectors in this order:
1. `#id` — most stable
2. `[data-testid]` or `[data-action]` — explicitly test-friendly
3. `.class` — stable if BEM/semantic naming
4. `text=` — Playwright text selector, UI-language based
5. `role=button name=...` — ARIA role selectors
6. Complex CSS — last resort

---

## 6. DOM Analysis Pipeline

### Phase 1: Full DOM Capture

```python
# In dom_analyzer.py
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = context.new_page()
    page.goto(url, wait_until="networkidle")
    dom_html = page.content()         # Full HTML
    page.screenshot(path=path)        # Visual evidence
```

### Phase 2: Interactive Element Extraction

Queries all interactive elements and extracts structured attributes:
```python
handles = page.query_selector_all(
    "input, button, select, textarea, a, [role='button'], [onclick]"
)
# Extract: tag, id, class, type, name, placeholder, text, role, data-*
```

Capped at 50 elements to prevent LLM token overflow.

### Phase 3: DOM Simplification

`get_simplified_dom()` strips noise before sending to LLM:
- Removes: `<script>`, `<style>`, `<noscript>`, `<meta>`, `<link>`
- Keeps: Form elements, buttons, inputs, structure
- Truncates at 8000 characters

### Phase 4: Selector Validation

After LLM proposes a selector, validates it synchronously:
```python
element = page.query_selector(proposed_selector)
found = element is not None
visible = element.is_visible() if element else False
```

---

## 7. Test Rewriting Engine

### Function Boundary Detection

The rewriter detects test function boundaries using Python indentation rules:
```python
# Function starts when: re.match(r'^(\s*)def\s+test_name\s*\(', line)
# Function ends when: next def/class at same or lower indentation
```

### Safe Replacement

1. Creates `.bak_{timestamp}` backup
2. Replaces selector string within function scope
3. Handles all Playwright call patterns:
   ```python
   page.fill("#username", "admin")      -> page.fill("#user-email", "admin")
   page.click("#login-btn")             -> page.click(".btn-signin")
   page.locator("#login-btn")           -> page.locator(".btn-signin")
   expect(page.locator("#error-message")) -> expect(page.locator("#login-error"))
   ```

### Rollback on Failure

If verification fails after rewrite, backup is automatically restored:
```python
if not verification_passed and backup_path:
    restore_backup(backup_path)
```

---

## 8. Configuration Reference

### Environment Variables (.env)

| Variable | Default | Description |
|---|---|---|
| ANTHROPIC_API_KEY | (required) | Anthropic API key |
| CLAUDE_MODEL | claude-sonnet-4-6 | Claude model to use |
| MAX_HEAL_ATTEMPTS | 3 | Max retry attempts per failure |
| DEMO_PORT | 8765 | Demo app HTTP server port |
| REPORTS_DIR | ./reports | Output directory for reports |
| VERBOSE | false | Enable verbose logging |

### CLI Arguments (main.py)

| Argument | Default | Description |
|---|---|---|
| --test-file | tests/test_login.py | Test file or directory |
| --port | 8765 | App server port |
| --no-heal | False | Skip healing, run tests only |
| --app-version | v2 | v1 (working) or v2 (broken) |
| --reports-dir | ./reports | Reports output directory |

---

## 9. Extending the Agent

### Adding Support for a New Test Framework

1. Create `agent/runners/selenium_runner.py`
2. Implement `run_tests()` and `parse_failures()` matching the same signatures
3. In `main.py`, detect framework from test file imports and use the appropriate runner

### Adding a New LLM Provider

The LLM call is isolated in `node_analyze_with_llm()` in `healing_agent.py`.
To use OpenAI instead:

```python
# Replace anthropic client with openai
from openai import OpenAI
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]
)
response_text = response.choices[0].message.content
```

### Adding Slack/Email Notifications

Hook into `reporter.py` after `create_report()`:
```python
report = create_report(...)

# Slack notification
if os.getenv("SLACK_WEBHOOK_URL"):
    import httpx
    httpx.post(os.getenv("SLACK_WEBHOOK_URL"), json={
        "text": f"Healing complete: {report.healed_count}/{report.total_failures} tests healed"
    })
```

### Custom Selector Strategies

Add your own heuristics in `dom_analyzer.py`:
```python
def find_candidate_selectors(dom_html, broken_selector):
    # Add your custom strategy here
    # e.g., search by aria-label, data-testid, etc.
    candidates = []
    # ... your logic ...
    return candidates
```

---

## 10. Debugging & Troubleshooting

### Common Issues

**Issue: `No module named 'playwright'`**
```bash
pip install playwright
playwright install chromium
```

**Issue: `ANTHROPIC_API_KEY not set`**
```bash
cp .env.example .env
# Edit .env and add your key
```

**Issue: `No failures detected` but tests are failing**
The failure parser may not recognize your pytest output format.
Enable raw output inspection:
```python
# In main.py, temporarily add:
print("[RAW OUTPUT]\n", output)
```
Then check the format and update `_split_failure_blocks()` in `failure_detector.py`.

**Issue: `Selector valid but rewrite made 0 replacements`**
The test function name extraction may differ from how pytest reports it.
Check `test_name` in the `TestFailure` object matches exactly your function name.

**Issue: LangGraph import error**
LangGraph may need a specific version:
```bash
pip install langgraph==0.2.0
```
Or the agent falls back to sequential mode automatically — check console output for "Falling back to sequential".

### Debug Mode

Set `VERBOSE=true` in `.env` for detailed logging of each healing step.

### Viewing Screenshots

Screenshots are saved to `./reports/screenshots/` for every healing session.
Open them to visually verify the page state the agent analyzed.

### Checking Backups

Backup files are created as `test_file.bak_YYYYMMDD_HHMMSS`.
To restore manually:
```bash
cp tests/test_login.py.bak_20260322_143022 tests/test_login.py
```

Or use the utility:
```python
from agent.test_rewriter import restore_backup
restore_backup("tests/test_login.py.bak_20260322_143022")
```

---

## Appendix: Selector Compatibility Reference

| Selector Type | Example | Playwright Support | Stability |
|---|---|---|---|
| ID | `#login-btn` | Full | High (if stable IDs) |
| Class | `.btn-signin` | Full | Medium |
| Data attribute | `[data-testid="login"]` | Full | Very High |
| Text | `text=Sign In` | Full | Medium (text changes) |
| Role | `role=button name=Sign In` | Full | High |
| XPath | `//button[@id='login']` | Full | Low (fragile) |
| Placeholder | `[placeholder="Enter username"]` | Full | Medium |
| nth | `.form button:nth-child(1)` | Full | Low (position-based) |

---

*Self-Healing Test Automation Agent v1.0.0 - Technical Guide*
*Built with Python | LangGraph | Anthropic Claude | Playwright*
