"""
Failure Detector - Node.js / Playwright Test Edition
------------------------------------------------------
Runs `npx playwright test` and captures structured failure information
from JavaScript/TypeScript Playwright test files.

Uses Playwright's built-in JSON reporter for reliable parsing.
"""

import re
import subprocess
import sys
import os
import json
import tempfile
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TestFailure:
    """Structured representation of a single test failure (Node.js edition)."""
    test_id: str               # e.g. tests_node/test_login.spec.js:test_login_valid_credentials
    test_file: str             # Absolute path to the .spec.js file
    test_name: str             # Test title
    error_type: str            # TimeoutError, AssertionError, etc.
    error_message: str         # Full error message
    failed_selector: str       # The CSS/locator selector that broke
    page_url: str              # URL the test was on
    line_number: Optional[int] = None
    raw_output: str = ""


def run_tests(
    test_path: str,
    project_dir: str = None,
    extra_args: list = None,
) -> tuple[bool, str, dict]:
    """
    Run `npx playwright test` and capture output + JSON report.

    Args:
        test_path: Path to test file or directory
        project_dir: Root of the Node.js project (where package.json lives)
        extra_args: Extra playwright test arguments

    Returns:
        (passed: bool, raw_output: str, json_report: dict)
    """
    if project_dir is None:
        project_dir = _find_project_root(test_path)

    # Write JSON report to a temp file
    json_report_path = os.path.join(tempfile.gettempdir(), "pw_heal_report.json")

    cmd = [
        "npx", "playwright", "test",
        test_path,
        f"--reporter=json",
        "--reporter=line",
    ]
    if extra_args:
        cmd.extend(extra_args)

    env = os.environ.copy()
    env["PLAYWRIGHT_JSON_OUTPUT_NAME"] = json_report_path

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        env=env,
        cwd=project_dir or os.getcwd(),
    )

    raw_output = result.stdout + result.stderr
    passed = result.returncode == 0

    # Load JSON report if it exists
    json_report = {}
    if os.path.exists(json_report_path):
        try:
            with open(json_report_path, "r", encoding="utf-8") as f:
                json_report = json.load(f)
        except Exception:
            pass

    return passed, raw_output, json_report


def run_single_test(
    test_file: str,
    test_name: str,
    project_dir: str = None,
) -> tuple[bool, str]:
    """
    Run a single test by name for verification after healing.

    Args:
        test_file: Path to the .spec.js file
        test_name: Exact test title to run
        project_dir: Node.js project root

    Returns:
        (passed: bool, output: str)
    """
    if project_dir is None:
        project_dir = _find_project_root(test_file)

    cmd = [
        "npx", "playwright", "test",
        test_file,
        "--grep", re.escape(test_name),
        "--reporter=line",
    ]

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=project_dir or os.getcwd(),
    )

    return result.returncode == 0, result.stdout + result.stderr


def parse_failures(
    raw_output: str,
    json_report: dict,
    test_file: str,
    base_url: str = "http://localhost:3000",
) -> list[TestFailure]:
    """
    Parse Playwright Test output/JSON report into TestFailure objects.

    Args:
        raw_output: Raw stdout/stderr from npx playwright test
        json_report: Parsed JSON reporter output
        test_file: Path to the test file
        base_url: Base URL of the app under test

    Returns:
        List of TestFailure objects
    """
    failures = []

    # Try JSON report first (most reliable)
    if json_report:
        failures = _parse_from_json_report(json_report, test_file, base_url)

    # Fallback to text parsing if JSON report is empty
    if not failures:
        failures = _parse_from_text_output(raw_output, test_file, base_url)

    return failures


def _parse_from_json_report(
    report: dict,
    test_file: str,
    base_url: str,
) -> list[TestFailure]:
    """Parse failures from Playwright Test JSON reporter output."""
    failures = []

    suites = report.get("suites", [])
    for suite in suites:
        failures.extend(_walk_suite(suite, test_file, base_url))

    return failures


def _walk_suite(suite: dict, test_file: str, base_url: str) -> list[TestFailure]:
    """Recursively walk suite tree to find failed tests."""
    failures = []

    for spec in suite.get("specs", []):
        for test in spec.get("tests", []):
            if test.get("status") in ("unexpected", "failed"):
                results = test.get("results", [])
                for result in results:
                    if result.get("status") == "failed":
                        error = result.get("error", {})
                        message = error.get("message", "")
                        stack = error.get("stack", "")
                        full_error = message + "\n" + stack

                        # Extract selector from error message
                        selector = _extract_selector_from_error(full_error)

                        # Get line number from stack
                        line_number = _extract_line_number(stack, test_file)

                        failures.append(TestFailure(
                            test_id=f"{test_file}::{spec.get('title', '')}",
                            test_file=test_file,
                            test_name=spec.get("title", "unknown"),
                            error_type=_classify_error(message),
                            error_message=message[:500],
                            failed_selector=selector,
                            page_url=base_url,
                            line_number=line_number,
                            raw_output=full_error[:1000],
                        ))
                        break  # one failure record per spec

    for child_suite in suite.get("suites", []):
        failures.extend(_walk_suite(child_suite, test_file, base_url))

    return failures


def _parse_from_text_output(
    output: str,
    test_file: str,
    base_url: str,
) -> list[TestFailure]:
    """
    Fallback: parse failures from raw Playwright Test text output.
    Handles the default line/list reporter format.
    """
    failures = []

    # Find FAILED blocks: "● test name"
    blocks = re.split(r'\n\s*●\s+', output)

    for block in blocks[1:]:  # skip first (before first ●)
        lines = block.strip().split('\n')
        test_name = lines[0].strip().rstrip(':').strip()

        error_message = "\n".join(lines[1:20])
        selector = _extract_selector_from_error(error_message)
        line_number = _extract_line_number(error_message, test_file)

        failures.append(TestFailure(
            test_id=f"{test_file}::{test_name}",
            test_file=test_file,
            test_name=test_name,
            error_type=_classify_error(error_message),
            error_message=error_message[:500],
            failed_selector=selector,
            page_url=base_url,
            line_number=line_number,
            raw_output=block[:1000],
        ))

    return failures


def _extract_selector_from_error(error_text: str) -> str:
    """Extract the CSS/locator selector from a Playwright error message."""
    patterns = [
        # locator('#id') or locator(".class")
        r'locator\(["\`]([^"\'`]+)["\`]\)',
        # page.fill('#id', ...) or page.click('#id')
        r'(?:fill|click|check|uncheck|selectOption|hover|focus|tap)\s*\(\s*["\`]([^"\'`]+)["\`]',
        # waiting for locator('#id') to be visible
        r'waiting for\s+(?:locator|getByRole|getByText)\(["\`]([^"\'`]+)["\`]\)',
        # Timeout exceeded while waiting for element "#id"
        r'element\s+["\`]([^"\'`]+)["\`]',
        # locator('#id') resolved to ...
        r'Locator@\s*["\`]([^"\'`]+)["\`]',
        # page.locator('#id')
        r'page\.locator\(["\`]([^"\'`]+)["\`]\)',
    ]

    for pattern in patterns:
        match = re.search(pattern, error_text, re.IGNORECASE)
        if match:
            return match.group(1).strip()

    return "unknown-selector"


def _classify_error(message: str) -> str:
    """Classify the error type from the message."""
    msg_lower = message.lower()
    if "timeout" in msg_lower:
        return "TimeoutError"
    if "strict mode violation" in msg_lower:
        return "StrictModeError"
    if "element is not visible" in msg_lower:
        return "NotVisibleError"
    if "expect" in msg_lower or "tobe" in msg_lower.replace(" ", ""):
        return "AssertionError"
    return "PlaywrightError"


def _extract_line_number(text: str, test_file: str) -> Optional[int]:
    """Extract line number from error stack trace."""
    filename = os.path.basename(test_file)
    pattern = re.compile(
        rf'{re.escape(filename)}:(\d+)(?::\d+)?'
    )
    match = pattern.search(text)
    if match:
        return int(match.group(1))

    # Generic line number pattern
    match = re.search(r':(\d+):\d+\)', text)
    if match:
        return int(match.group(1))

    return None


def _find_project_root(test_path: str) -> str:
    """Walk up from test_path to find the directory containing package.json."""
    current = os.path.dirname(os.path.abspath(test_path))
    while current != os.path.dirname(current):
        if os.path.exists(os.path.join(current, "package.json")):
            return current
        current = os.path.dirname(current)
    return os.getcwd()


def print_failures_summary(failures: list[TestFailure]) -> None:
    """Print a human-readable summary of detected failures."""
    if not failures:
        print("[OK] No failures detected.")
        return

    print(f"\n[DETECTED] {len(failures)} test failure(s):\n")
    for i, f in enumerate(failures, 1):
        print(f"  {i}. {f.test_name}")
        print(f"     Type:     {f.error_type}")
        print(f"     Selector: {f.failed_selector}")
        print(f"     Message:  {f.error_message[:120]}")
        print()
