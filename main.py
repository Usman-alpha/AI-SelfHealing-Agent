"""
Self-Healing Test Automation Agent
====================================
Supports both Python (pytest) and Node.js (Playwright Test) projects.

Usage:
    python main.py                                   # Full demo, auto-detects framework
    python main.py --framework python                # Force Python/pytest
    python main.py --framework nodejs                # Force Node.js/Playwright Test
    python main.py --test-file tests/test_login.py  # Python test file
    python main.py --test-file tests_node/test_login.spec.js  # JS test file
    python main.py --project-dir /path/to/node/project       # Node.js project root

Environment:
    Set ANTHROPIC_API_KEY in .env file before running.
"""

import os
import sys
import uuid
import argparse
import time
from datetime import datetime

from dotenv import load_dotenv
load_dotenv()

from agent.reporter import (
    create_report, save_json_report, save_html_report,
    print_terminal_report, HealRecord
)

try:
    from rich.console import Console
    from rich.panel import Panel
    console = Console()
    HAS_RICH = True
except ImportError:
    HAS_RICH = False
    console = None


# ─────────────────────────────────────────────
# Framework Detection
# ─────────────────────────────────────────────

def detect_framework(test_file: str) -> str:
    """
    Auto-detect framework from test file extension.
    .py  -> python
    .js / .ts / .spec.js / .spec.ts -> nodejs
    """
    ext = os.path.splitext(test_file)[1].lower()
    if ext in (".js", ".ts", ".mjs", ".cjs"):
        return "nodejs"
    return "python"


# ─────────────────────────────────────────────
# Healing - shared across both frameworks
# ─────────────────────────────────────────────

def heal_failure_node(failure, port: int, project_dir: str) -> HealRecord:
    """Heal a single Node.js test failure using the Python orchestrator."""
    import time
    from agent.dom_analyzer import (
        capture_page_context, get_simplified_dom,
        validate_selector, find_candidate_selectors, format_elements_for_llm
    )
    from agent.test_rewriter_node import rewrite_test, restore_backup
    from agent.failure_detector_node import run_single_test
    import anthropic
    import json
    import re

    start_time = time.time()
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
    MAX_ATTEMPTS = int(os.getenv("MAX_HEAL_ATTEMPTS", "3"))

    print(f"\n[HEALING] {failure.test_name}")
    print(f"  Broken selector: {failure.failed_selector}")

    healed = False
    proposed_selector = ""
    confidence = "none"
    reasoning = ""
    rewrite_result = None
    attempts = 0

    # Capture page context once
    print(f"  [1/5] Capturing page context...")
    try:
        context = capture_page_context(failure.page_url, "./reports/screenshots")
        simplified_dom = get_simplified_dom(context["dom_html"])
        elements = context["interactive_elements"]
        candidates = find_candidate_selectors(context["dom_html"], failure.failed_selector)
    except Exception as e:
        simplified_dom = ""
        elements = []
        candidates = []
        print(f"  Context capture failed: {e}")

    for attempt in range(1, MAX_ATTEMPTS + 1):
        attempts = attempt
        print(f"  [2/5] Asking Claude for healed selector (attempt {attempt}/{MAX_ATTEMPTS})")

        if not ANTHROPIC_API_KEY:
            reasoning = "No ANTHROPIC_API_KEY set."
            break

        elements_str = format_elements_for_llm(elements)
        candidates_str = "\n".join(f"  - {c}" for c in candidates)

        system_prompt = """You are an expert test automation engineer specializing in self-healing Playwright tests.
Analyze broken selectors and find correct replacements from the current DOM.
Always respond in this exact JSON format:
{"healed_selector": "the_new_selector", "confidence": "high|medium|low", "reasoning": "brief explanation"}"""

        user_prompt = f"""A Playwright JavaScript test is failing because a selector no longer exists.

TEST: {failure.test_name}
ERROR TYPE: {failure.error_type}
ERROR: {failure.error_message}
BROKEN SELECTOR: {failure.failed_selector}
PAGE URL: {failure.page_url}

{elements_str}

CANDIDATES:
{candidates_str or '  None found'}

DOM (current page):
```html
{simplified_dom[:4000]}
```

Previous attempt selector: {proposed_selector or 'None'}
{f'(Previous selector did not work, try a different approach)' if attempt > 1 else ''}

Return JSON only."""

        try:
            client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
            message = client.messages.create(
                model=CLAUDE_MODEL,
                max_tokens=512,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}]
            )
            response_text = message.content[0].text.strip()
            json_match = re.search(r'\{[^{}]+\}', response_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                proposed_selector = result.get("healed_selector", "").strip()
                confidence = result.get("confidence", "medium")
                reasoning = result.get("reasoning", "")
            else:
                proposed_selector = ""
                confidence = "low"
        except Exception as e:
            print(f"  LLM call failed: {e}")
            break

        if not proposed_selector:
            continue

        # Validate
        print(f"  [3/5] Validating: {proposed_selector}")
        try:
            validation = validate_selector(failure.page_url, proposed_selector)
            if not (validation["found"]):
                print(f"  Selector not found on page, retrying...")
                continue
        except Exception as e:
            print(f"  Validation error: {e}, proceeding anyway...")

        # Rewrite
        print(f"  [4/5] Rewriting test file...")
        rewrite_result = rewrite_test(
            test_file=failure.test_file,
            test_name=failure.test_name,
            broken_selector=failure.failed_selector,
            healed_selector=proposed_selector,
        )

        if not rewrite_result.success:
            print(f"  Rewrite failed: {rewrite_result.error}")
            continue

        # Verify
        print(f"  [5/5] Verifying fix...")
        passed, _ = run_single_test(failure.test_file, failure.test_name, project_dir)
        if passed:
            print(f"  [HEALED] {failure.test_name}: {failure.failed_selector} -> {proposed_selector}")
            healed = True
            break
        else:
            print(f"  Test still failing, restoring backup and retrying...")
            if rewrite_result.backup_path:
                restore_backup(rewrite_result.backup_path)

    duration = time.time() - start_time
    return HealRecord(
        test_name=failure.test_name,
        test_file=failure.test_file,
        broken_selector=failure.failed_selector,
        healed_selector=proposed_selector if healed else "",
        heal_attempts=attempts,
        healed=healed,
        confidence=confidence,
        error_type=failure.error_type,
        error_message=failure.error_message,
        diff_lines=rewrite_result.diff_lines if rewrite_result else [],
        llm_reasoning=reasoning,
        duration_seconds=duration,
    )


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────

def print_banner():
    if HAS_RICH:
        console.print()
        console.print(Panel(
            "[bold blue]Self-Healing Test Automation Agent[/bold blue]\n"
            "[dim]Powered by Claude AI + LangGraph + Playwright[/dim]\n"
            "[dim]Supports: Python (pytest) | Node.js (Playwright Test)[/dim]",
            expand=False
        ))
        console.print()
    else:
        print("\n" + "="*60)
        print("  Self-Healing Test Automation Agent")
        print("  Python + Node.js Dual Framework Edition")
        print("="*60 + "\n")


def run_phase(label: str):
    if HAS_RICH:
        console.rule(f"[bold]{label}[/bold]")
    else:
        print(f"\n{'─'*60}\n  {label}\n{'─'*60}")


def check_api_key() -> bool:
    key = os.getenv("ANTHROPIC_API_KEY", "")
    if not key or key == "your-api-key-here":
        print("\n[WARNING] ANTHROPIC_API_KEY not set in .env")
        print("  The agent will detect failures but cannot heal without it.\n")
        return False
    return True


def start_demo_server(version: str, port: int):
    from demo_app.server import start_server
    print(f"[Server] Starting demo app (version: {version}) on port {port}...")
    thread, server = start_server(port=port, version=version)
    time.sleep(0.5)
    return thread, server


def stop_demo_server(server, version: str):
    from demo_app.server import restore_original
    server.shutdown()
    if version == "v2":
        restore_original(os.path.join(os.path.dirname(__file__), "demo_app"))
    print("[Server] Demo server stopped.")


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Self-Healing Test Automation Agent — Python + Node.js",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Framework Examples:
  python main.py                                        Auto-detect, full demo
  python main.py --framework python                     Force Python/pytest
  python main.py --framework nodejs                     Force Node.js/Playwright Test

Test File Examples:
  python main.py --test-file tests/test_login.py        Python test
  python main.py --test-file tests_node/test_login.spec.js   JS test

Node.js Project Examples:
  python main.py --framework nodejs --project-dir /my/node/app --test-file src/tests/login.spec.js
        """
    )
    parser.add_argument("--framework", choices=["auto", "python", "nodejs"], default="auto",
                        help="Test framework: auto (detect from file), python, nodejs (default: auto)")
    parser.add_argument("--test-file", default=None,
                        help="Test file path (default: auto-selected based on framework)")
    parser.add_argument("--project-dir", default=None,
                        help="Node.js project root directory (where package.json lives)")
    parser.add_argument("--port", type=int, default=8765,
                        help="Demo app port (default: 8765)")
    parser.add_argument("--no-heal", action="store_true",
                        help="Run tests only, skip healing")
    parser.add_argument("--app-version", choices=["v1", "v2"], default="v2",
                        help="Demo app version: v1=working, v2=broken (default: v2)")
    parser.add_argument("--base-url", default=None,
                        help="Base URL of your app (for Node.js projects, overrides demo server)")
    parser.add_argument("--reports-dir", default="./reports",
                        help="Reports output directory (default: ./reports)")

    args = parser.parse_args()

    print_banner()
    has_api_key = check_api_key()

    session_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + str(uuid.uuid4())[:8]
    started_at = datetime.now().isoformat()
    records: list[HealRecord] = []

    # ── Resolve framework ──
    framework = args.framework

    # Set default test file based on framework
    if args.test_file is None:
        if framework == "nodejs":
            args.test_file = "tests_node/test_login.spec.js"
        elif framework == "python":
            args.test_file = "tests/test_login.py"
        else:
            args.test_file = "tests/test_login.py"  # default demo

    if framework == "auto":
        framework = detect_framework(args.test_file)

    test_file = os.path.abspath(args.test_file)

    print(f"[Config] Framework:  {framework.upper()}")
    print(f"[Config] Test file:  {args.test_file}")
    print(f"[Config] App version: {args.app_version}")

    # ── Start demo server (unless user has their own app) ──
    use_demo_server = args.base_url is None
    server = None

    if use_demo_server:
        run_phase("Phase 1: Starting Demo Application")
        _, server = start_demo_server(args.app_version, args.port)
        base_url = f"http://localhost:{args.port}"
        print(f"[OK] App at {base_url} (version: {args.app_version})")
    else:
        base_url = args.base_url
        print(f"[Config] Using your app at: {base_url}")

    try:
        # ── Phase 2: Run Tests ──
        run_phase("Phase 2: Running Test Suite")

        if framework == "python":
            from agent.failure_detector import run_tests, parse_failures, print_failures_summary
            print(f"[Test] Runner: pytest\n")
            passed, output = run_tests(test_file, port=args.port)
            json_report = {}
        else:
            from agent.failure_detector_node import (
                run_tests, parse_failures, print_failures_summary
            )
            project_dir = args.project_dir or os.path.dirname(test_file)
            print(f"[Test] Runner: npx playwright test")
            print(f"[Test] Project: {project_dir}\n")
            passed, output, json_report = run_tests(test_file, project_dir=project_dir)

        if passed:
            print("\n[OK] All tests passed! No healing needed.")
        else:
            print(f"\n[FAIL] Some tests failed.")

            # ── Phase 3: Parse Failures ──
            run_phase("Phase 3: Analyzing Failures")

            if framework == "python":
                failures = parse_failures(output, test_file, port=args.port)
            else:
                failures = parse_failures(output, json_report, test_file, base_url=base_url)

            print_failures_summary(failures)

            if not failures:
                print("[INFO] Could not parse failures. Raw output:")
                print(output[-2000:])
            elif args.no_heal:
                print("[INFO] --no-heal flag set. Skipping healing.")
            elif not has_api_key:
                print("[SKIP] Healing skipped — no API key configured.")
            else:
                # ── Phase 4: Heal ──
                run_phase("Phase 4: Healing Failures")
                print(f"[Heal] Healing {len(failures)} failure(s)...\n")

                for i, failure in enumerate(failures, 1):
                    print(f"[{i}/{len(failures)}] {failure.test_name}")

                    if framework == "python":
                        from agent.healing_agent import heal_failure
                        record = heal_failure(failure, port=args.port)
                    else:
                        record = heal_failure_node(
                            failure,
                            port=args.port,
                            project_dir=args.project_dir or os.path.dirname(test_file)
                        )

                    records.append(record)
                    status = "[HEALED]" if record.healed else "[FAILED]"
                    print(f"  {status} {record.broken_selector} -> {record.healed_selector or 'N/A'}")

                # ── Phase 5: Final Verification ──
                run_phase("Phase 5: Final Verification")
                if framework == "python":
                    from agent.failure_detector import run_tests as _run
                    passed_after, _ = _run(test_file, port=args.port)
                else:
                    from agent.failure_detector_node import run_tests as _run
                    passed_after, _, _ = _run(
                        test_file,
                        project_dir=args.project_dir or os.path.dirname(test_file)
                    )

                if passed_after:
                    print("[OK] All tests passing after healing!")
                else:
                    print("[WARN] Some tests still failing after healing.")

    finally:
        if server:
            stop_demo_server(server, args.app_version)

    # ── Phase 6: Reports ──
    run_phase("Phase 6: Generating Reports")
    os.makedirs(args.reports_dir, exist_ok=True)

    if records:
        report = create_report(session_id, test_file, records, started_at)
        json_path = save_json_report(report, args.reports_dir)
        html_path = save_html_report(report, args.reports_dir)
        print_terminal_report(report)
        print(f"[Reports]  JSON: {json_path}")
        print(f"           HTML: {html_path}")
    else:
        print("[INFO] No healing records (tests passed or no API key).")

    print("\n[DONE] Self-healing agent session complete.\n")


if __name__ == "__main__":
    main()
