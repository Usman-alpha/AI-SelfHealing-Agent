# Setup Guide — New Machine

## Prerequisites

- Python 3.11 or higher
- Node.js 18+ (only required for Node.js framework support)
- npm (comes with Node.js)

---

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

---

## Step 4: Choose Your Framework

### Option A — Python Project (pytest)

```bash
python main.py --framework python
```

Points at the built-in Python demo test suite (`tests/`).

### Option B — Node.js Project (Playwright Test)

```bash
# Install Node.js test dependencies for the demo suite
cd tests_node && npm install && cd ..

# Run Node.js demo
python main.py --framework nodejs
```

Points at the built-in Node.js demo test suite (`tests_node/`).

### Option C — Your Own Node.js Project

```bash
python main.py \
  --framework nodejs \
  --project-dir /path/to/your/node/project \
  --test-file /path/to/your/node/project/tests/login.spec.js \
  --base-url http://localhost:3000
```

- `--project-dir` = folder containing your `package.json`
- `--test-file` = the `.spec.js` or `.spec.ts` file to heal
- `--base-url` = where your app is running

---

## Step 5: View Reports

After each run, reports are in `./reports/`:
- `heal_report_*.html` — Open in browser for visual summary
- `heal_report_*.json` — Machine-readable, for CI/dashboards

---

## CLI Quick Reference

| Command | Description |
|---|---|
| `python main.py` | Full demo (auto-detect framework) |
| `python main.py --framework python` | Python/pytest mode |
| `python main.py --framework nodejs` | Node.js/Playwright Test mode |
| `python main.py --no-heal` | Run tests only, no healing |
| `python main.py --app-version v1` | Run against working demo app |
| `python main.py --port 3000` | Custom port |
| `python docs/generate_docs.py` | Regenerate PDF docs |

---

## Node.js Adapter — How It Works

The agent uses Python as the orchestrator brain and calls Node.js as a subprocess:

```
Python (brain)
    |
    ├── runs: npx playwright test --reporter=json
    ├── parses: Playwright Test JSON output
    ├── sends DOM to Claude AI
    ├── rewrites: .spec.js files (async/await syntax)
    └── verifies: reruns the specific test
```

Your machine needs both Python and Node.js installed.
The LangGraph + Claude AI healing logic is identical for both frameworks.

---

*Self-Healing Test Automation Agent v1.1.0*
*Supports: Python (pytest) | Node.js (@playwright/test)*
