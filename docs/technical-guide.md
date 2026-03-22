# Self-Healing Test Automation Agent
## Technical Guide — Developer Reference

> **Version**: 1.1.0
> **Stack**: Python 3.11 | LangGraph | Anthropic Claude | Playwright
> **Frameworks**: Python (pytest) + Node.js (@playwright/test)

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Project Structure](#2-project-structure)
3. [Dual-Framework Design](#3-dual-framework-design)
4. [Core Modules — Python Framework](#4-core-modules--python-framework)
5. [Core Modules — Node.js Framework](#5-core-modules--nodejs-framework)
6. [Shared Modules](#6-shared-modules)
7. [LangGraph State Machine](#7-langgraph-state-machine)
8. [LLM Prompting Strategy](#8-llm-prompting-strategy)
9. [Configuration Reference](#9-configuration-reference)
10. [Extending the Agent](#10-extending-the-agent)
11. [Debugging & Troubleshooting](#11-debugging--troubleshooting)

---

## 1. Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                   SELF-HEALING AGENT v1.1.0                  │
├──────────────────────┬──────────────────────────────────────┤
│   PYTHON FRAMEWORK   │        NODE.JS FRAMEWORK             │
│                      │                                      │
│  failure_detector.py │  failure_detector_node.py            │
│  (runs pytest)       │  (runs npx playwright test)          │
│                      │                                      │
│  test_rewriter.py    │  test_rewriter_node.py               │
│  (patches .py files) │  (patches .spec.js/.spec.ts files)   │
├──────────────────────┴──────────────────────────────────────┤
│                    SHARED BRAIN (Both Frameworks)            │
│                                                              │
│  dom_analyzer.py      — Playwright headless DOM capture      │
│  healing_agent.py     — LangGraph FSM + Claude AI calls     │
│  reporter.py          — JSON + HTML + terminal reports       │
│  main.py              — Orchestrator + framework router      │
├─────────────────────────────────────────────────────────────┤
│               PLAYWRIGHT (Headless Chromium)                 │
│      DOM Capture | Screenshots | Selector Validation         │
└─────────────────────────────────────────────────────────────┘
```

### Framework Routing in main.py

```
main.py receives --framework flag
    |
    ├── "auto"   -> detect_framework(test_file) -> reads file extension
    |               .py  => python
    |               .js/.ts => nodejs
    |
    ├── "python" -> use failure_detector.py + test_rewriter.py
    |               run_tests() calls: subprocess pytest
    |
    └── "nodejs" -> use failure_detector_node.py + test_rewriter_node.py
                    run_tests() calls: subprocess npx playwright test
```

---

## 2. Project Structure

```
self-healing-agent/
│
├── main.py                          Orchestrator + framework router
│
├── agent/
│   ├── __init__.py
│   │
│   │   ── Python Framework ──
│   ├── failure_detector.py          pytest runner + output parser
│   ├── test_rewriter.py             Python (.py) file patcher
│   │
│   │   ── Node.js Framework ──
│   ├── failure_detector_node.py     npx playwright test runner + JSON parser
│   ├── test_rewriter_node.py        JavaScript (.spec.js/.ts) file patcher
│   │
│   │   ── Shared ──
│   ├── healing_agent.py             LangGraph FSM + Claude AI
│   ├── dom_analyzer.py              Playwright DOM capture + validation
│   └── reporter.py                  JSON + HTML + terminal reports
│
├── tests/                           Python demo test suite
│   ├── conftest.py
│   ├── test_login.py
│   └── test_dashboard.py
│
├── tests_node/                      Node.js demo test suite
│   ├── package.json
│   ├── playwright.config.js
│   ├── test_login.spec.js
│   └── test_dashboard.spec.js
│
├── demo_app/
│   ├── index.html                   v1 — original selectors (tests pass)
│   ├── index_v2.html                v2 — changed selectors (tests break)
│   ├── dashboard.html
│   └── server.py
│
├── docs/
│   ├── enterprise-onboarding.md
│   ├── technical-guide.md
│   └── generate_docs.py
│
├── requirements.txt
├── .env.example
├── SETUP.md
└── README.md
```

---

## 3. Dual-Framework Design

### Design Principle

The agent follows a **strategy pattern** — the framework-specific components implement the same interface, allowing `main.py` to swap them based on the detected framework.

```python
# Python framework
from agent.failure_detector import run_tests, parse_failures
passed, output = run_tests(test_file, port=8765)
failures = parse_failures(output, test_file)

# Node.js framework — same call signature concept
from agent.failure_detector_node import run_tests, parse_failures
passed, output, json_report = run_tests(test_file, project_dir=dir)
failures = parse_failures(output, json_report, test_file)
```

### What's Different Per Framework

| Concern | Python | Node.js |
|---|---|---|
| Test command | `python -m pytest` | `npx playwright test` |
| Output format | pytest text output | Playwright JSON reporter |
| Failure parser | Regex on pytest blocks | JSON report walker |
| Selector extractor | `locator("...")` Python patterns | `locator('...')` JS async patterns |
| File rewriter | Python string replace | JS string replace (all quote styles) |
| Function boundary | `def test_name(` indentation | `test('name', async` brace depth |
| Verify command | `pytest file::test_name` | `npx playwright test --grep name` |

### What's Identical

- DOM capture (Playwright headless)
- Claude AI calls and prompts
- Selector validation
- Reporter (HTML + JSON)
- LangGraph state machine logic

---

## 4. Core Modules — Python Framework

### failure_detector.py

Runs pytest and parses text output.

```python
run_tests(test_path, port, extra_args) -> (bool, str)
parse_failures(pytest_output, test_file, port) -> list[TestFailure]
```

Selector extraction patterns (Python):
```python
r'locator\(["\']([^"\']+)["\']\)'    # locator("#id")
r'fill\(["\']([^"\']+)["\']'          # fill(".class", ...)
r'click\(["\']([^"\']+)["\']'         # click("#btn")
```

### test_rewriter.py

Patches Python test files. Detects function boundaries via indentation:
```python
# Function start: re.match(r'^(\s*)def\s+test_name\s*\(', line)
# Function end: next def/class at same or lower indent
```

Handles all Python Playwright call patterns:
```python
page.fill("#username", "admin")    ->  page.fill("#user-email", "admin")
page.click("#login-btn")           ->  page.click(".btn-signin")
page.locator("#login-btn")         ->  page.locator(".btn-signin")
```

---

## 5. Core Modules — Node.js Framework

### failure_detector_node.py

Runs `npx playwright test --reporter=json` and parses the JSON report.

```python
run_tests(test_path, project_dir, extra_args) -> (bool, str, dict)
parse_failures(raw_output, json_report, test_file, base_url) -> list[TestFailure]
run_single_test(test_file, test_name, project_dir) -> (bool, str)
```

**JSON Report parsing** — walks the Playwright Test suite tree:
```python
# JSON structure: { suites: [{ specs: [{ tests: [{ status, results }] }] }] }
for suite in report["suites"]:
    for spec in suite["specs"]:
        for test in spec["tests"]:
            if test["status"] == "unexpected":
                # extract error, selector, line number
```

**Selector extraction patterns (JavaScript errors):**
```python
r'locator\(["\`]([^"\'`]+)["\`]\)'                  # locator('#id')
r'(?:fill|click|hover)\s*\(\s*["\`]([^"\'`]+)["\`]'  # fill('#id', ...)
r'waiting for\s+locator\(["\`]([^"\'`]+)["\`]\)'      # timeout messages
```

**Auto-finds project root** (walks up to find `package.json`):
```python
def _find_project_root(test_path):
    current = os.path.dirname(test_path)
    while current != os.path.dirname(current):
        if os.path.exists(os.path.join(current, "package.json")):
            return current
        current = os.path.dirname(current)
```

### test_rewriter_node.py

Patches JavaScript/TypeScript test files. Detects test boundaries via brace depth:

```python
# Test start: test('title', async ({ page }) => {
test_open_pattern = re.compile(
    r'(?:test(?:\.only|\.skip)?|it)\s*\(\s*[\'"`]' + escaped_name + r'[\'"`]\s*,'
)
# Track brace depth: brace_depth += line.count("{") - line.count("}")
# End when: brace_depth <= 0
```

Handles all JS/TS quote styles:
```javascript
await page.fill('#username', 'admin')    ->  await page.fill('#user-email', 'admin')
await page.fill("#username", "admin")    ->  await page.fill("#user-email", "admin")
await page.click(`#login-btn`)           ->  await page.click(`.btn-signin`)
page.locator('#login-btn')               ->  page.locator('.btn-signin')
```

Also handles:
- `test.only('...')`, `test.skip('...')`, `test.fixme('...')`
- `it('...')` (Jest-style)
- Nested describes

---

## 6. Shared Modules

### dom_analyzer.py

Used identically by both frameworks:
- `capture_page_context(url)` — navigate, screenshot, extract elements
- `validate_selector(url, selector)` — confirm selector exists on live page
- `get_simplified_dom(html)` — strip noise for LLM consumption
- `find_candidate_selectors(html, broken)` — heuristic keyword matching

### healing_agent.py (LangGraph)

Used directly for Python framework. For Node.js, `main.py` runs an equivalent inline loop (`heal_failure_node()`) that calls the same shared modules.

### reporter.py

Identical output for both frameworks. `HealRecord` and `HealReport` dataclasses are framework-agnostic.

---

## 7. LangGraph State Machine

Used for Python framework. Node.js uses equivalent inline sequential loop.

```
[START]
   |
detect_context     -> Playwright: navigate, DOM, screenshot
   |
analyze_with_llm   -> Claude API: propose selector
   |
validate_selector  -> Playwright: confirm on live page
   |
   +-- valid -> rewrite_test -> verify_fix -> [END:healed]
   |
   +-- invalid, attempts < max -> analyze_with_llm (retry)
   |
   +-- invalid, max attempts -> [END:failed]
```

**State:**
```python
class HealingState(TypedDict):
    failure: TestFailure
    dom_html: str
    interactive_elements: list[dict]
    proposed_selector: str
    selector_valid: bool
    heal_attempts: int
    confidence: str
    rewrite_result: RewriteResult
    healed: bool
```

---

## 8. LLM Prompting Strategy

The prompt is identical for both frameworks — the DOM is HTML regardless of what framework generated the tests.

**System prompt:**
```
You are an expert test automation engineer specializing in self-healing Playwright tests.
Analyze broken CSS selectors and find the correct replacement based on the current DOM.
Always respond in JSON: {"healed_selector": "...", "confidence": "high|medium|low", "reasoning": "..."}
```

**User prompt includes:**
1. Test name + error type + broken selector
2. Interactive elements inventory (tag, id, class, text, role)
3. Heuristic candidate selectors
4. Simplified DOM HTML (capped at 4000 chars)
5. Previous attempt (if retrying)

**Selector priority guidance given to Claude:**
1. `#id` — most stable
2. `[data-testid]` / `[data-action]` — test-friendly
3. `.class` — stable if semantic naming
4. `text=` — Playwright text selector
5. `role=button name=...` — ARIA role

---

## 9. Configuration Reference

### Environment Variables (.env)

| Variable | Default | Description |
|---|---|---|
| ANTHROPIC_API_KEY | (required) | Anthropic API key |
| CLAUDE_MODEL | claude-sonnet-4-6 | Claude model |
| MAX_HEAL_ATTEMPTS | 3 | Max retry attempts |
| DEMO_PORT | 8765 | Demo app port |
| REPORTS_DIR | ./reports | Reports output dir |

### CLI Arguments (main.py)

| Argument | Default | Description |
|---|---|---|
| --framework | auto | auto / python / nodejs |
| --test-file | auto-selected | Test file path |
| --project-dir | None | Node.js package.json directory |
| --base-url | None | Your app URL (skips demo server) |
| --port | 8765 | Demo app port |
| --no-heal | False | Tests only, skip healing |
| --app-version | v2 | v1 (working) or v2 (broken) |
| --reports-dir | ./reports | Reports output directory |

---

## 10. Extending the Agent

### Add TypeScript Support

Already works — `test_rewriter_node.py` handles `.spec.ts` files. No changes needed.

### Add a New LLM Provider (OpenAI, Gemini)

Replace the Anthropic client in `healing_agent.py` and `main.py`'s `heal_failure_node()`:

```python
# OpenAI example
from openai import OpenAI
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
response = client.chat.completions.create(model="gpt-4o", messages=[...])
```

### Add Selenium Support

1. Create `agent/failure_detector_selenium.py` — run `pytest` with selenium fixtures
2. Create `agent/test_rewriter_selenium.py` — handles `driver.find_element(By.ID, "...")` patterns
3. Add `"selenium"` to the `--framework` choices in `main.py`

### Add Slack Notifications

In `main.py` after `create_report()`:
```python
if os.getenv("SLACK_WEBHOOK_URL"):
    import httpx
    httpx.post(os.getenv("SLACK_WEBHOOK_URL"), json={
        "text": f"Healed {report.healed_count}/{report.total_failures} tests"
    })
```

---

## 11. Debugging & Troubleshooting

### Python Framework Issues

**`No module named 'playwright'`**
```bash
pip install playwright && playwright install chromium
```

**`0 failures detected` but tests fail**
The pytest output format may vary. Add this to `main.py` temporarily:
```python
print("[RAW]\n", output)
```
Then check `_split_failure_blocks()` in `failure_detector.py`.

### Node.js Framework Issues

**`npx: command not found`**
Node.js is not installed or not in PATH. Install from nodejs.org.

**`Cannot find module '@playwright/test'`**
```bash
cd tests_node && npm install
# Or in your own project:
npm install @playwright/test
```

**`JSON report empty`**
Playwright Test requires the JSON reporter to be enabled in `playwright.config.js`:
```javascript
reporter: [['json', { outputFile: 'pw-report.json' }]]
```
Or use the `PLAYWRIGHT_JSON_OUTPUT_NAME` environment variable.

**`Test name not found for rewriting`**
The test title in the JSON report must match exactly what's in the `test('...')` call.
Check `failure.test_name` in the debug output.

### General Issues

**`Selector valid but rewrite made 0 replacements`**
The function boundary detection may be off. Check the test name matches exactly.
Enable verbose mode: set `VERBOSE=true` in `.env`.

**Viewing screenshots**
Screenshots saved to `./reports/screenshots/` for every healing session. Open them to verify the page state the agent analyzed.

---

## Appendix: Selector Compatibility

| Type | Python Example | JS Example | Stability |
|---|---|---|---|
| ID | `page.fill("#id",...)` | `await page.fill('#id',...)` | High |
| Class | `page.click(".cls")` | `await page.click('.cls')` | Medium |
| Data attr | `page.locator("[data-testid='x']")` | `page.locator('[data-testid="x"]')` | Very High |
| Text | `page.locator("text=Sign In")` | `page.locator('text=Sign In')` | Medium |
| Role | `page.get_by_role("button",name="x")` | `page.getByRole('button',{name:'x'})` | High |

---

*Self-Healing Test Automation Agent v1.1.0*
*Python (pytest) + Node.js (@playwright/test)*
