# Setup Guide — New Machine

## Step 1: Install Python Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Install Playwright Browser

```bash
playwright install chromium
```

## Step 3: Configure API Key

```bash
cp .env.example .env
```

Open `.env` and set your Anthropic API key:

```
ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
```

Get your key from: https://console.anthropic.com/settings/keys

## Step 4: Run the Demo

```bash
python main.py
```

This will:
- Start the demo app (v2 — broken UI)
- Run the test suite (tests fail)
- Agent detects failures and asks Claude AI to heal them
- Tests get rewritten automatically
- HTML report generated in `./reports/`

## Step 5: Adapt for Node.js / JavaScript Playwright

This agent is currently built for **Python Playwright + pytest**.

If your project uses **Node.js + JavaScript Playwright**, ask Claude Code (or any AI) to adapt it with this prompt:

> "I have a self-healing test agent in the `self-healing-agent/` folder.
> It currently runs Python pytest. I need you to adapt it to work with
> my Node.js Playwright project which uses JavaScript test files (.spec.js).
> The test runner is `npx playwright test`. Please update:
> - `agent/failure_detector.py` to run `npx playwright test` and parse its output
> - `agent/test_rewriter.py` to handle JavaScript/async syntax
> Point it at my test folder: [your test folder path here]"

---

## CLI Reference

| Command | Description |
|---|---|
| `python main.py` | Full demo (v2 broken app, agent heals) |
| `python main.py --app-version v1` | Run against working app (all pass) |
| `python main.py --no-heal` | Run tests only, skip healing |
| `python main.py --test-file path/to/tests` | Point at your own test file |
| `python main.py --port 3000` | Use a custom port |
| `python docs/generate_docs.py` | Regenerate PDF documentation |

## Reports

After each run, reports are saved to `./reports/`:
- `heal_report_*.html` — Open in browser, visual summary
- `heal_report_*.json` — Machine-readable, for dashboards/CI

---

*Self-Healing Test Automation Agent v1.0.0*
