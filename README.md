# AI Self-Healing Test Automation Agent

> **Track A — QA/Testing AI Agents** | Built by SDET Engineer with 6+ years experience

An AI-powered agent that automatically detects and repairs broken Playwright test selectors — no human intervention required.

## What It Does

When a developer updates the UI and breaks your test selectors, this agent:

1. **Detects** which tests failed and which selectors broke
2. **Captures** the current page DOM and screenshot via Playwright
3. **Asks Claude AI** to identify the correct replacement selector
4. **Validates** the proposed selector on the live page
5. **Rewrites** your test file automatically (with backup)
6. **Verifies** the fix by re-running the test
7. **Reports** everything in JSON + HTML format

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| AI / LLM | Anthropic Claude (claude-sonnet-4-6) |
| Agent Framework | LangGraph |
| Browser Automation | Playwright |
| Test Runner | pytest |
| Reporting | Rich + HTML + JSON |

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt
playwright install chromium

# 2. Configure API key
cp .env.example .env
# Edit .env → add ANTHROPIC_API_KEY=sk-ant-...

# 3. Run full demo (v2 breaks tests, agent heals them)
python main.py
```

## Project Structure

```
self-healing-agent/
├── main.py                    # Entry point
├── agent/
│   ├── healing_agent.py       # LangGraph FSM core
│   ├── failure_detector.py    # pytest runner + failure parser
│   ├── dom_analyzer.py        # DOM capture + validation
│   ├── test_rewriter.py       # Test file patching
│   └── reporter.py            # JSON + HTML reports
├── tests/                     # Demo test suite
├── demo_app/                  # Demo web app (v1 + v2)
└── docs/                      # Enterprise + Technical docs (MD + PDF)
```

## CLI Usage

```bash
python main.py                              # Full demo
python main.py --no-heal                   # Run tests only
python main.py --app-version v1            # Run against working app
python main.py --test-file tests/test_login.py
```

## Documentation

- [Enterprise Onboarding Guide](docs/enterprise-onboarding.md)
- [Technical Guide](docs/technical-guide.md)

## Business Context

Part of the **AI Agents for QA/Testing** product line.

| Service | Price |
|---|---|
| Custom Build | $5,000 – $8,000 |
| Agent-as-a-Service | $500 – $1,000/month |
| Enterprise License | $8,000 + $800/month |

---

*Built with Python | LangGraph | Anthropic Claude | Playwright*
