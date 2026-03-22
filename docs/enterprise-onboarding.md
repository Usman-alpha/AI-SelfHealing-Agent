# Self-Healing Test Automation Agent
## Enterprise Onboarding Guide

> **Version**: 1.1.0
> **Author**: SDET Engineer | AI Agent Developer
> **Last Updated**: March 2026
> **Supports**: Python (pytest) | Node.js (Playwright Test)

---

## Table of Contents

1. [What is the Self-Healing Agent?](#1-what-is-the-self-healing-agent)
2. [Framework Support](#2-framework-support)
3. [Business Problem It Solves](#3-business-problem-it-solves)
4. [How It Works](#4-how-it-works)
5. [System Requirements](#5-system-requirements)
6. [Installation & Setup](#6-installation--setup)
7. [Running Your First Heal Session](#7-running-your-first-heal-session)
8. [Understanding the Reports](#8-understanding-the-reports)
9. [Integrating with Your CI/CD Pipeline](#9-integrating-with-cicd)
10. [Pricing & Support Plans](#10-pricing--support-plans)
11. [FAQ](#11-faq)

---

## 1. What is the Self-Healing Agent?

The **Self-Healing Test Automation Agent** is an AI-powered system that automatically detects and repairs broken UI test selectors — without any human intervention.

It supports both **Python** (pytest + Playwright) and **Node.js** (Playwright Test with JavaScript or TypeScript) projects from a single installation.

### The Old Way (Without the Agent)

```
Developer updates UI  ->  Tests break overnight
     |
     v
QA Engineer opens 50 failing tests
     |
     v
Manually finds new selectors (2-3 days)
     |
     v
Manually updates each test file
```

**Result**: 2-5 days of engineering time lost. Pipeline blocked.

### The New Way (With the Agent)

```
Developer updates UI  ->  Tests break
     |
     v
Self-Healing Agent detects failures (seconds)
     |
     v
AI analyzes DOM and proposes new selectors (seconds)
     |
     v
Agent patches test files automatically (.py or .spec.js)
     |
     v
Agent verifies fixes by re-running tests
     |
     v
Full heal report generated (JSON + HTML)
```

**Result**: Tests healed in minutes. Engineers focus on building.

---

## 2. Framework Support

| Capability | Python (pytest) | Node.js (Playwright Test) |
|---|---|---|
| Test Runner | `pytest` | `npx playwright test` |
| Test Files | `test_*.py` | `*.spec.js` / `*.spec.ts` |
| Selector Healing | Yes | Yes |
| DOM Analysis | Yes (shared) | Yes (shared) |
| Claude AI Integration | Yes (shared) | Yes (shared) |
| File Rewriting | Python syntax | JavaScript/async syntax |
| Reports | Yes (shared) | Yes (shared) |
| CI/CD Integration | Yes | Yes |

Both frameworks use the **same AI healing brain** — Claude AI and LangGraph. Only the test runner and file rewriter differ.

---

## 3. Business Problem It Solves

### The Real Cost of Broken Tests

| Scenario | Without Agent | With Agent |
|---|---|---|
| 50 broken selectors | 3 days manual work | ~15 minutes |
| Daily deployments | Tests block every release | Tests heal automatically |
| Junior QA maintenance | $50-100/hr rework time | Near zero |
| Abandoned test suites | Tests deleted = no safety net | Tests stay alive |
| CI/CD failures | Deploy delayed 1-3 days | Pipeline stays green |

### Who Needs This

- **SaaS Companies** — Python backend (pytest) or Node.js frontend (spec.js) — covered
- **Full-Stack Teams** — Mixed Python + Node.js monorepos
- **QA Departments** — Any team running Playwright tests
- **Digital Agencies** — Managing test suites across multiple client frameworks
- **Enterprise** — Large test suites in either Python or TypeScript

---

## 4. How It Works

The agent runs a **5-step healing loop** regardless of framework:

### Step 1 - Detect
Runs your test suite (`pytest` or `npx playwright test`) and captures which tests failed and which selectors broke.

### Step 2 - Analyze
Opens the failing page in headless Chromium:
- Takes a screenshot
- Captures the full HTML/DOM structure
- Lists all interactive elements

### Step 3 - Ask AI
Sends context to Claude AI:
> "Selector `#login-btn` no longer exists. Here is the current DOM. What is the replacement?"

Claude responds with a healed selector, confidence level, and reasoning.

### Step 4 - Validate
Before touching any code, confirms the proposed selector actually exists on the live page.

### Step 5 - Repair & Verify
- Creates a backup of your test file
- Replaces the broken selector (handles Python and JavaScript syntax)
- Re-runs the test to confirm it passes
- Generates a heal report

---

## 5. System Requirements

### Minimum Requirements

| Component | Requirement |
|---|---|
| Operating System | Windows 10+, macOS 12+, Ubuntu 20.04+ |
| Python | 3.11 or higher (required for both frameworks) |
| Node.js | 18+ (only required for Node.js framework) |
| RAM | 4 GB minimum (8 GB recommended) |
| Internet | Required for Claude AI API calls |

### Required Accounts

| Service | Purpose | Cost |
|---|---|---|
| Anthropic API | Powers the AI healing intelligence | ~$0.01-0.05 per heal session |

### Supported Test Files

| Framework | Extensions |
|---|---|
| Python | `test_*.py`, `*_test.py` |
| Node.js | `*.spec.js`, `*.spec.ts`, `*.test.js`, `*.test.ts` |

---

## 6. Installation & Setup

### Step 1 - Install Python Dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### Step 2 - Configure API Key

```bash
cp .env.example .env
# Edit .env → ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
```

### Step 3 - For Node.js Projects (Optional)

Install the Node.js demo test dependencies:
```bash
cd tests_node && npm install && cd ..
```

For your own Node.js project — no extra install needed. The agent calls `npx playwright test` from your project directory.

### Step 4 - Verify Installation

```bash
# Test Python framework (all should pass)
python main.py --framework python --app-version v1 --no-heal

# Test Node.js framework (all should pass)
python main.py --framework nodejs --app-version v1 --no-heal
```

---

## 7. Running Your First Heal Session

### Python Demo

```bash
# Starts v2 (broken) app, runs Python tests, heals them
python main.py --framework python
```

### Node.js Demo

```bash
# Starts v2 (broken) app, runs JS tests, heals them
python main.py --framework nodejs
```

### Your Own Node.js Project

```bash
python main.py \
  --framework nodejs \
  --project-dir /path/to/your/project \
  --test-file /path/to/your/project/tests/login.spec.js \
  --base-url http://localhost:3000
```

**Expected output (both frameworks):**
```
Phase 1: Starting Demo Application
Phase 2: Running Test Suite
  [FAIL] 6 tests failed
Phase 3: Analyzing Failures
  [DETECTED] 6 test failure(s)
Phase 4: Healing Failures
  [HEALED] #username -> #user-email
  [HEALED] #password -> #user-password
  [HEALED] #login-btn -> .btn-signin
Phase 5: Final Verification
  [OK] All tests now passing!
Phase 6: Generating Reports
  HTML: ./reports/heal_report_*.html
```

---

## 8. Understanding the Reports

### HTML Report

Professional visual report showing:
- Summary dashboard (total/healed/failed/heal rate)
- Per-test healing details with before/after selectors
- AI reasoning for each decision
- Code diff (before/after in your test file)

### JSON Report

Machine-readable for CI/dashboards:
```json
{
  "session_id": "20260322_143022_a1b2c3d4",
  "total_failures": 6,
  "healed_count": 6,
  "records": [
    {
      "test_name": "test_login_valid_credentials",
      "broken_selector": "#login-btn",
      "healed_selector": ".btn-signin",
      "confidence": "high",
      "healed": true
    }
  ]
}
```

---

## 9. Integrating with CI/CD

### GitHub Actions — Python Project

```yaml
- name: Run tests with self-healing
  env:
    ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
  run: python self-healing-agent/main.py --framework python --test-file tests/
```

### GitHub Actions — Node.js Project

```yaml
- name: Run tests with self-healing
  env:
    ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
  run: |
    python self-healing-agent/main.py \
      --framework nodejs \
      --project-dir . \
      --test-file tests/login.spec.js \
      --base-url http://localhost:3000
```

### GitLab CI

```yaml
test-with-healing:
  script:
    - pip install -r self-healing-agent/requirements.txt
    - playwright install chromium
    - python self-healing-agent/main.py --framework $FRAMEWORK
  variables:
    ANTHROPIC_API_KEY: $ANTHROPIC_API_KEY
    FRAMEWORK: nodejs   # or python
```

---

## 10. Pricing & Support Plans

| Plan | Price | Includes |
|---|---|---|
| **Starter** | $2,000 one-time | Single framework (Python OR Node.js), email support |
| **Professional** | $5,000 one-time | Both frameworks, CI/CD integration, 30-day support |
| **Enterprise** | $8,000 + $800/month | Full customization, both frameworks, priority support |
| **SaaS Hosted** | $500/month | We run the agent, you get reports via API/email |

---

## 11. FAQ

**Q: Do I need Python even for Node.js projects?**
A: Yes — Python is the orchestrator brain. Node.js handles only the test runner. Both need to be installed on the machine.

**Q: Will it modify my .spec.js files?**
A: Yes, with a backup created first. Every change is verified by re-running the test before the backup is removed.

**Q: Does it handle TypeScript (.spec.ts)?**
A: Yes — the rewriter handles both `.spec.js` and `.spec.ts` files. The selector replacement is syntax-aware.

**Q: Can it run against my existing Playwright project without the demo app?**
A: Yes. Use `--project-dir`, `--test-file`, and `--base-url` to point at your running app.

**Q: What is the heal success rate?**
A: 85-95% for selector-based failures in both frameworks. Complex dynamic selectors may need human review.

---

## Getting Started Checklist

- [ ] Python 3.11+ installed
- [ ] Node.js 18+ installed (for Node.js projects)
- [ ] pip install -r requirements.txt
- [ ] playwright install chromium
- [ ] .env file configured with ANTHROPIC_API_KEY
- [ ] Python demo run completed
- [ ] Node.js demo run completed
- [ ] Pointed at your real project tests
- [ ] CI/CD integration configured

---

*Self-Healing Test Automation Agent v1.1.0*
*Supports: Python (pytest) | Node.js (@playwright/test)*
