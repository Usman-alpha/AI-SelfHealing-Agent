# AI Self-Healing Test Automation Agent

> **Track A — QA/Testing AI Agents** | Built by SDET Engineer with 6+ years experience

An AI-powered agent that automatically detects and repairs broken Playwright test selectors.
**Supports both Python (pytest) and Node.js (Playwright Test) projects.**

## What It Does

When a developer updates the UI and breaks your test selectors, this agent:

1. **Detects** which tests failed and which selectors broke
2. **Captures** the current page DOM and screenshot via Playwright
3. **Asks Claude AI** to identify the correct replacement selector
4. **Validates** the proposed selector on the live page
5. **Rewrites** your test file automatically (with backup)
6. **Verifies** the fix by re-running the test
7. **Reports** everything in JSON + HTML format

## Framework Support

| Framework | Language | Test Runner | Test Files |
|---|---|---|---|
| **Python** | Python 3.11+ | `pytest` | `test_*.py` |
| **Node.js** | JavaScript / TypeScript | `npx playwright test` | `*.spec.js` / `*.spec.ts` |

The **healing brain** (Claude AI + LangGraph) is shared across both frameworks.

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| AI / LLM | Anthropic Claude (claude-sonnet-4-6) |
| Agent Framework | LangGraph |
| Browser Automation | Playwright |
| Python Test Runner | pytest |
| Node.js Test Runner | @playwright/test |
| Reporting | Rich + HTML + JSON |

## Quick Start

```bash
# 1. Install Python dependencies
pip install -r requirements.txt
playwright install chromium

# 2. Configure API key
cp .env.example .env
# Edit .env → add ANTHROPIC_API_KEY=sk-ant-...

# 3a. Run Python demo
python main.py --framework python

# 3b. Run Node.js demo
python main.py --framework nodejs

# 3c. Run against your own Node.js project
python main.py --framework nodejs \
  --project-dir /path/to/your/node/project \
  --test-file src/tests/login.spec.js \
  --base-url http://localhost:3000
```

## Project Structure

```
self-healing-agent/
├── main.py                          Entry point (auto-detects framework)
├── agent/
│   ├── healing_agent.py             LangGraph FSM (Python framework)
│   ├── failure_detector.py          Python/pytest runner + parser
│   ├── failure_detector_node.py     Node.js/Playwright Test runner + parser
│   ├── dom_analyzer.py              DOM capture + validation (shared)
│   ├── test_rewriter.py             Python test file patcher
│   ├── test_rewriter_node.py        JavaScript test file patcher
│   └── reporter.py                  JSON + HTML reports (shared)
├── tests/                           Python demo test suite
├── tests_node/                      Node.js demo test suite
├── demo_app/                        Demo web app (v1 + v2)
└── docs/                            Enterprise + Technical docs (MD + PDF)
```

## CLI Reference

```bash
# Framework selection
python main.py --framework auto      # Auto-detect from file extension (default)
python main.py --framework python    # Force Python/pytest
python main.py --framework nodejs    # Force Node.js/Playwright Test

# Test targeting
python main.py --test-file tests/test_login.py
python main.py --test-file tests_node/test_login.spec.js

# Node.js project integration
python main.py --framework nodejs \
  --project-dir /path/to/node/project \
  --test-file src/tests/login.spec.js \
  --base-url http://localhost:3000

# Other options
python main.py --no-heal             Run tests only, skip healing
python main.py --app-version v1      Run against working demo app
python main.py --port 3000           Use custom port
```

## Documentation

- [Enterprise Onboarding Guide](docs/enterprise-onboarding.md)
- [Technical Guide](docs/technical-guide.md)
- [Setup Guide](SETUP.md)

## Business Context

Part of the **AI Agents for QA/Testing** product line.

| Service | Price |
|---|---|
| Custom Build (Python or Node.js) | $5,000 – $8,000 |
| Agent-as-a-Service | $500 – $1,000/month |
| Enterprise License (both frameworks) | $8,000 + $800/month |

---

*Built with Python | LangGraph | Anthropic Claude | Playwright*
*Supports: Python pytest | Node.js @playwright/test*
