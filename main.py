"""
Self-Healing Test Automation Agent
====================================
Entry point for the self-healing agent.

Usage:
    python main.py                        # Run full demo (v2 breaks tests, agent heals them)
    python main.py --test-only            # Only run tests (no healing)
    python main.py --heal-only            # Skip test run, directly heal from last failure
    python main.py --test-file tests/test_login.py   # Specific test file

Environment:
    Set ANTHROPIC_API_KEY in .env file before running.
"""

import os
import sys
import uuid
import argparse
import shutil
import time
import threading
from datetime import datetime

from dotenv import load_dotenv

# Load environment variables first
load_dotenv()

from agent.failure_detector import run_tests, parse_failures, print_failures_summary, TestFailure
from agent.healing_agent import heal_failure
from agent.reporter import (
    create_report, save_json_report, save_html_report, print_terminal_report, HealRecord
)

# ─────────────────────────────────────────────
# Rich Console (optional)
# ─────────────────────────────────────────────
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, TextColumn
    console = Console()
    HAS_RICH = True
except ImportError:
    HAS_RICH = False
    console = None


def print_banner():
    if HAS_RICH:
        console.print()
        console.print(Panel(
            "[bold blue]Self-Healing Test Automation Agent[/bold blue]\n"
            "[dim]Powered by Claude AI + LangGraph + Playwright[/dim]\n"
            "[dim]Built by SDET Engineer | Track A - QA/Testing AI Agents[/dim]",
            expand=False
        ))
        console.print()
    else:
        print("\n" + "="*60)
        print("  Self-Healing Test Automation Agent")
        print("  Powered by Claude AI + LangGraph + Playwright")
        print("="*60 + "\n")


def check_api_key():
    """Warn if API key is not set."""
    key = os.getenv("ANTHROPIC_API_KEY", "")
    if not key or key == "your-api-key-here":
        print("\n[WARNING] ANTHROPIC_API_KEY is not set in .env file.")
        print("  The agent will detect failures but cannot heal without the API key.")
        print("  Add your key to .env: ANTHROPIC_API_KEY=sk-ant-...\n")
        return False
    return True


def start_demo_server(version: str = "v2", port: int = 8765):
    """Start the demo app HTTP server."""
    from demo_app.server import start_server
    print(f"[Server] Starting demo app (version: {version}) on port {port}...")
    thread, server = start_server(port=port, version=version)
    time.sleep(0.5)  # Let server start
    return thread, server


def stop_demo_server(server, version: str, demo_dir: str):
    """Stop the server and restore original files."""
    from demo_app.server import restore_original
    server.shutdown()
    if version == "v2":
        restore_original(demo_dir)
    print("[Server] Demo server stopped.")


def run_phase(label: str):
    """Print a phase header."""
    if HAS_RICH:
        console.rule(f"[bold]{label}[/bold]")
    else:
        print(f"\n{'─'*60}")
        print(f"  {label}")
        print(f"{'─'*60}")


def main():
    parser = argparse.ArgumentParser(
        description="Self-Healing Test Automation Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                           Run full demo
  python main.py --port 9000               Use custom port
  python main.py --test-file tests/test_login.py   Specific test file
  python main.py --no-heal                 Run tests only, no healing
        """
    )
    parser.add_argument("--test-file", default="tests/test_login.py",
                        help="Test file to run (default: tests/test_login.py)")
    parser.add_argument("--port", type=int, default=8765,
                        help="Demo app port (default: 8765)")
    parser.add_argument("--no-heal", action="store_true",
                        help="Run tests only, do not attempt healing")
    parser.add_argument("--app-version", choices=["v1", "v2"], default="v2",
                        help="Demo app version: v1=working, v2=broken (default: v2)")
    parser.add_argument("--reports-dir", default="./reports",
                        help="Output directory for reports (default: ./reports)")

    args = parser.parse_args()

    # Setup
    print_banner()
    has_api_key = check_api_key()

    session_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + str(uuid.uuid4())[:8]
    started_at = datetime.now().isoformat()

    demo_dir = os.path.join(os.path.dirname(__file__), "demo_app")
    test_file = os.path.abspath(args.test_file)

    # ── Phase 1: Start Server ──
    run_phase("Phase 1: Starting Demo Application")
    thread, server = start_demo_server(version=args.app_version, port=args.port)
    print(f"[OK] App running at http://localhost:{args.port} (version: {args.app_version})")

    records: list[HealRecord] = []

    try:
        # ── Phase 2: Run Tests ──
        run_phase("Phase 2: Running Test Suite")
        print(f"[Test] Running: {args.test_file}")
        print(f"[Test] App version: {args.app_version} {'(selectors will break)' if args.app_version == 'v2' else '(all should pass)'}\n")

        passed, output = run_tests(test_file, port=args.port)

        if passed:
            print("\n[OK] All tests passed! No healing needed.")
            if HAS_RICH:
                console.print("[green]All tests passed.[/green]")
        else:
            print(f"\n[FAIL] Some tests failed.")

            # ── Phase 3: Parse Failures ──
            run_phase("Phase 3: Analyzing Failures")
            failures = parse_failures(output, test_file, port=args.port)
            print_failures_summary(failures)

            if not failures:
                print("[INFO] Could not parse failures from pytest output.")
                print("[RAW OUTPUT]\n", output[-3000:])
            elif args.no_heal:
                print("[INFO] --no-heal flag set. Skipping healing phase.")
            elif not has_api_key:
                print("[SKIP] Healing skipped — no API key configured.")
            else:
                # ── Phase 4: Heal Each Failure ──
                run_phase("Phase 4: Healing Failures")
                print(f"[Heal] Starting healing for {len(failures)} failure(s)...\n")

                for i, failure in enumerate(failures, 1):
                    print(f"[{i}/{len(failures)}] Healing: {failure.test_name}")
                    record = heal_failure(failure, port=args.port)
                    records.append(record)

                    if record.healed:
                        print(f"  [HEALED] {failure.test_name}: {record.broken_selector} -> {record.healed_selector}")
                    else:
                        print(f"  [FAILED] {failure.test_name}: Could not heal after {record.heal_attempts} attempts")

                # ── Phase 5: Verify All ──
                if records:
                    run_phase("Phase 5: Final Verification Run")
                    print("[Verify] Re-running full test suite after healing...\n")
                    passed_after, output_after = run_tests(test_file, port=args.port)
                    if passed_after:
                        print("[OK] All tests now passing after healing!")
                    else:
                        print("[WARN] Some tests still failing after healing.")

    finally:
        stop_demo_server(server, args.app_version, demo_dir)

    # ── Phase 6: Generate Reports ──
    run_phase("Phase 6: Generating Reports")
    os.makedirs(args.reports_dir, exist_ok=True)

    if records:
        report = create_report(session_id, test_file, records, started_at)

        json_path = save_json_report(report, args.reports_dir)
        html_path = save_html_report(report, args.reports_dir)

        print_terminal_report(report)

        print(f"[Reports]")
        print(f"  JSON: {json_path}")
        print(f"  HTML: {html_path}")
        print(f"\n  Open the HTML report in your browser to view full details.")
    else:
        print("[INFO] No healing records to report (tests passed or no API key).")

    print("\n[DONE] Self-healing agent session complete.\n")


if __name__ == "__main__":
    main()
