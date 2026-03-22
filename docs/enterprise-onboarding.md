# Self-Healing Test Automation Agent
## Enterprise Onboarding Guide

> **Version**: 1.0.0
> **Author**: SDET Engineer | AI Agent Developer
> **Last Updated**: March 2026
> **Support**: Available via enterprise retainer plan

---

## Table of Contents

1. [What is the Self-Healing Agent?](#1-what-is-the-self-healing-agent)
2. [Business Problem It Solves](#2-business-problem-it-solves)
3. [How It Works - Non-Technical Overview](#3-how-it-works)
4. [System Requirements](#4-system-requirements)
5. [Installation & Setup](#5-installation--setup)
6. [Running Your First Heal Session](#6-running-your-first-heal-session)
7. [Understanding the Reports](#7-understanding-the-reports)
8. [Integrating with Your CI/CD Pipeline](#8-integrating-with-cicd)
9. [Pricing & Support Plans](#9-pricing--support-plans)
10. [FAQ](#10-faq)

---

## 1. What is the Self-Healing Agent?

The **Self-Healing Test Automation Agent** is an AI-powered system that automatically detects and repairs broken UI test selectors — without any human intervention.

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
     |
     v
Commits, pipeline runs again
```

**Result**: 2-5 days of engineering time lost. Pipeline blocked. Team frustrated.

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
Agent patches test files automatically
     |
     v
Agent verifies fixes by re-running tests
     |
     v
Full heal report generated
```

**Result**: Tests healed in minutes. Engineers focus on building, not fixing tests.

---

## 2. Business Problem It Solves

### The Real Cost of Broken Tests

| Scenario | Without Agent | With Agent |
|---|---|---|
| 50 broken selectors | 3 days manual work | ~15 minutes |
| Daily deployments | Tests block every release | Tests heal automatically |
| Junior QA maintenance | $50-100/hr rework time | Near zero |
| Abandoned test suites | Tests deleted = no safety net | Tests stay alive |
| CI/CD failures | Deploy delayed 1-3 days | Pipeline stays green |

### Who Needs This

- **SaaS Companies** running frequent deployments (daily/weekly releases)
- **E-Commerce Platforms** with constantly updated UI/UX
- **FinTech & HealthTech** companies with compliance-critical test coverage
- **Digital Agencies** maintaining test suites for multiple clients
- **Enterprise QA Departments** with large Playwright/Selenium test suites

---

## 3. How It Works

The agent runs a **5-step healing loop** for each broken test:

### Step 1 - Detect
The agent runs your test suite and intercepts failures. It captures:
- Which test failed and why
- Which HTML element selector broke
- The URL where the failure occurred

### Step 2 - Analyze
The agent opens the failing page in a headless browser and:
- Takes a screenshot of the current page
- Captures the full HTML structure (DOM)
- Lists all interactive elements (buttons, inputs, links)

### Step 3 - Ask AI
The agent sends all captured context to Claude AI with the question:
> "This selector `#login-btn` no longer exists. Looking at the current page DOM, what is the correct replacement selector?"

Claude analyzes the page and responds with:
- The healed selector (e.g., `.btn-signin`)
- Confidence level (high/medium/low)
- Reasoning for the choice

### Step 4 - Validate
Before touching your code, the agent verifies the proposed selector:
- Opens the page in a real browser
- Confirms the new selector finds the element
- Confirms the element is visible and interactable

### Step 5 - Repair & Verify
The agent:
- Creates a backup of your test file
- Replaces the broken selector with the validated one
- Re-runs the specific test to confirm it passes
- Generates a detailed heal report

---

## 4. System Requirements

### Minimum Requirements

| Component | Requirement |
|---|---|
| Operating System | Windows 10+, macOS 12+, Ubuntu 20.04+ |
| Python | 3.11 or higher |
| RAM | 4 GB minimum (8 GB recommended) |
| Storage | 2 GB free space |
| Internet | Required for AI API calls |

### Required Accounts

| Service | Purpose | Cost |
|---|---|---|
| Anthropic API | Powers the AI healing intelligence | Pay per use (~$0.01-0.05 per heal) |
| (Optional) LangSmith | Agent monitoring and tracing | Free tier available |

### Supported Test Frameworks

- **Playwright** (Python) - Primary support
- **Playwright** (TypeScript/JavaScript) - Planned Q2 2026
- **Selenium** (Python) - Planned Q3 2026

---

## 5. Installation & Setup

### Step 1 - Get the Agent

```bash
# Clone or extract the agent to your server
cd /your/projects/directory
# Extract self-healing-agent.zip OR receive via delivery
```

### Step 2 - Install Python Dependencies

```bash
cd self-healing-agent
pip install -r requirements.txt
```

### Step 3 - Install Playwright Browsers

```bash
playwright install chromium
```

### Step 4 - Configure API Key

```bash
# Copy the example environment file
cp .env.example .env

# Open .env and add your Anthropic API key
# ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
```

> **Where to get your API key**: Log in to console.anthropic.com > Settings > API Keys > Create Key

### Step 5 - Point Agent at Your Tests

Edit `.env` to configure your test suite path:

```bash
# .env file
ANTHROPIC_API_KEY=sk-ant-api03-your-key-here
MAX_HEAL_ATTEMPTS=3
REPORTS_DIR=./reports
```

### Step 6 - Verify Installation

```bash
python main.py --app-version v1 --no-heal
```

You should see all tests passing on the v1 (original) demo app. Installation is complete.

---

## 6. Running Your First Heal Session

### Demo Run (Recommended First Step)

The agent comes with a built-in demo that simulates a UI update breaking tests:

```bash
# Run the full demo:
# 1. Starts demo app with v2 (broken) UI
# 2. Runs tests (they fail)
# 3. Agent heals them automatically
# 4. Generates report

python main.py
```

**Expected output:**
```
Phase 1: Starting Demo Application
  [OK] App running at http://localhost:8765 (version: v2)

Phase 2: Running Test Suite
  [FAIL] 6 tests failed

Phase 3: Analyzing Failures
  [DETECTED] 6 test failure(s)

Phase 4: Healing Failures
  [1/6] Healing: test_login_valid_credentials
    [HEALED] #username -> #user-email
    [HEALED] #password -> #user-password
    [HEALED] #login-btn -> .btn-signin

Phase 5: Final Verification Run
  [OK] All tests now passing after healing!

Phase 6: Generating Reports
  HTML: ./reports/heal_report_20260322_001.html
```

### Running Against Your Own Tests

```bash
python main.py \
  --test-file /path/to/your/tests/test_suite.py \
  --port 3000
```

---

## 7. Understanding the Reports

After each healing session, the agent generates three reports:

### Terminal Report
Shown immediately in your console with color-coded results.

### JSON Report (`reports/heal_report_*.json`)
Machine-readable report for integration with your dashboards:
```json
{
  "session_id": "20260322_143022_a1b2c3d4",
  "total_failures": 6,
  "healed_count": 6,
  "failed_to_heal": 0,
  "records": [
    {
      "test_name": "test_login_valid_credentials",
      "broken_selector": "#login-btn",
      "healed_selector": ".btn-signin",
      "confidence": "high",
      "healed": true,
      "duration_seconds": 4.2
    }
  ]
}
```

### HTML Report (`reports/heal_report_*.html`)
Professional visual report showing:
- Summary dashboard (total/healed/failed/heal rate)
- Per-test healing details with before/after selectors
- AI reasoning for each healing decision
- Code diff showing exactly what was changed

Open this in any browser — ideal for sharing with management or clients.

---

## 8. Integrating with CI/CD

### GitHub Actions

```yaml
# .github/workflows/test-with-healing.yml
name: Tests with Self-Healing

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install -r self-healing-agent/requirements.txt
          playwright install chromium

      - name: Run tests with self-healing
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: python self-healing-agent/main.py --test-file tests/

      - name: Upload heal report
        uses: actions/upload-artifact@v3
        if: always()
        with:
          name: heal-report
          path: reports/
```

### GitLab CI

```yaml
# .gitlab-ci.yml
test-with-healing:
  image: python:3.11
  script:
    - pip install -r self-healing-agent/requirements.txt
    - playwright install chromium
    - python self-healing-agent/main.py --test-file tests/
  artifacts:
    paths:
      - reports/
    when: always
  variables:
    ANTHROPIC_API_KEY: $ANTHROPIC_API_KEY
```

### Jenkins Pipeline

```groovy
pipeline {
    agent any
    environment {
        ANTHROPIC_API_KEY = credentials('anthropic-api-key')
    }
    stages {
        stage('Test with Self-Healing') {
            steps {
                sh 'pip install -r self-healing-agent/requirements.txt'
                sh 'playwright install chromium'
                sh 'python self-healing-agent/main.py --test-file tests/'
            }
        }
    }
    post {
        always {
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
        }
    }
}
```

---

## 9. Pricing & Support Plans

### Licensing Options

| Plan | Price | Includes |
|---|---|---|
| **Starter** | $2,000 one-time | Agent codebase, 1 test suite integration, email support |
| **Professional** | $5,000 one-time | Starter + CI/CD integration, 3 suite integrations, 30-day support |
| **Enterprise** | $8,000 one-time + $800/month | Full customization, unlimited suites, priority support, monthly updates |
| **SaaS Hosted** | $500/month | We run the agent, you get reports via API/email |

### What's Included in All Plans

- Full Python source code
- Enterprise onboarding documentation (this guide)
- Technical integration guide
- Demo application and test suite
- 1-hour onboarding call

### API Cost Estimate

The agent uses Claude AI API. Typical costs:
- Simple selector heal (1 test): ~$0.01
- Full suite of 50 tests: ~$0.50-$1.00
- Monthly usage (daily deployments): ~$15-30/month

---

## 10. FAQ

**Q: Will the agent modify my test files without permission?**
A: The agent always creates a backup (`.bak` file) before modifying any test file. You can use `--no-heal` flag to run in analysis-only mode.

**Q: What if the agent heals a test incorrectly?**
A: Every heal is verified by re-running the actual test. If the test still fails after the heal, the agent restores the backup automatically. False positives (wrong selector that makes a test pass incorrectly) are rare but possible — we recommend human review of heal reports.

**Q: Does the agent store our test code or page data?**
A: No data is stored on our servers. The agent runs locally in your environment. Only the broken selector context and DOM snapshot are sent to Anthropic's API (covered by Anthropic's data policy).

**Q: Can it heal tests written in TypeScript/JavaScript?**
A: Python Playwright support is production-ready. TypeScript support is on the Q2 2026 roadmap.

**Q: How does it handle authentication-protected pages?**
A: The agent can be configured with session cookies or environment-based credentials to access protected pages. See the Technical Guide for details.

**Q: What is the heal success rate?**
A: In testing, the agent heals 85-95% of selector-based failures. The remaining 5-15% are complex cases (dynamic IDs, heavy JavaScript rendering) that require human review.

---

## Getting Started Checklist

- [ ] Python 3.11+ installed
- [ ] pip install -r requirements.txt completed
- [ ] playwright install chromium completed
- [ ] .env file created with ANTHROPIC_API_KEY
- [ ] Demo run completed (python main.py)
- [ ] Reports directory reviewed
- [ ] CI/CD integration configured
- [ ] First real test suite run completed

---

*Self-Healing Test Automation Agent v1.0.0 - Enterprise Edition*
*For support: Refer to your enterprise support plan*
