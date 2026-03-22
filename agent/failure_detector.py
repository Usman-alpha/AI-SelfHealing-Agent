"""
Failure Detector Module
-----------------------
Runs pytest and captures structured failure information:
  - Which test failed
  - Which selector caused the failure
  - Error message and traceback
  - Test file path and line number
"""

import re
import subprocess
import sys
import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TestFailure:
    """Structured representation of a single test failure."""
    test_id: str               # e.g. tests/test_login.py::test_login_valid_credentials
    test_file: str             # Absolute path to test file
    test_name: str             # Function name only
    error_type: str            # e.g. TimeoutError, ElementNotFound
    error_message: str         # Full error message
    failed_selector: str       # The CSS/xpath selector that broke
    page_url: str              # URL the test was running on
    line_number: Optional[int] = None
    raw_output: str = ""


def run_tests(test_path: str, port: int = 8765, extra_args: list = None) -> tuple[bool, str]:
    """
    Run pytest and capture output.

    Args:
        test_path: Path to test file or directory
        port: Demo app port
        extra_args: Extra pytest arguments

    Returns:
        (passed: bool, output: str)
    """
    cmd = [
        sys.executable, "-m", "pytest",
        test_path,
        "--tb=short",
        "--no-header",
        "-v",
        f"--base-url=http://localhost:{port}",
    ]
    if extra_args:
        cmd.extend(extra_args)

    env = os.environ.copy()
    env["DEMO_PORT"] = str(port)

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        env=env,
        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )

    output = result.stdout + result.stderr
    passed = result.returncode == 0
    return passed, output


def parse_failures(pytest_output: str, test_file: str, port: int = 8765) -> list[TestFailure]:
    """
    Parse pytest output and extract structured failure information.

    Args:
        pytest_output: Raw pytest stdout/stderr
        test_file: Path to the test file that was run
        port: Demo app port (used to reconstruct page URL)

    Returns:
        List of TestFailure objects
    """
    failures = []
    base_url = f"http://localhost:{port}"

    # Split output into per-test failure blocks
    # pytest separates failures with "FAILED" lines and "_ test_name _" blocks
    failure_blocks = _split_failure_blocks(pytest_output)

    for block in failure_blocks:
        failure = _parse_single_failure(block, test_file, base_url)
        if failure:
            failures.append(failure)

    return failures


def _split_failure_blocks(output: str) -> list[str]:
    """Split pytest output into individual failure blocks."""
    blocks = []

    # Find FAILED lines
    failed_pattern = re.compile(r'^FAILED\s+(.+?)(?:\s+-\s+(.+))?$', re.MULTILINE)
    failed_matches = list(failed_pattern.finditer(output))

    if not failed_matches:
        return []

    # Also find the detailed failure sections
    # They appear as "_ _ _ test_name _ _ _" or "FAILURES" section
    section_pattern = re.compile(r'^_{3,}\s+(.+?)\s+_{3,}$', re.MULTILINE)
    sections = list(section_pattern.finditer(output))

    if sections:
        for i, section in enumerate(sections):
            start = section.start()
            end = sections[i + 1].start() if i + 1 < len(sections) else len(output)
            blocks.append(output[start:end])
    else:
        # Fallback: return the full output as one block
        blocks.append(output)

    return blocks


def _parse_single_failure(block: str, test_file: str, base_url: str) -> Optional[TestFailure]:
    """Parse a single failure block into a TestFailure object."""

    # Extract test name from block header
    header_match = re.search(r'_{3,}\s+(.+?)\s+_{3,}', block)
    if not header_match:
        return None

    test_name = header_match.group(1).strip()
    test_id = f"{test_file}::{test_name}"

    # Extract the error type
    error_type = "UnknownError"
    error_patterns = [
        (r'playwright\._impl\._errors\.TimeoutError', "TimeoutError"),
        (r'TimeoutError', "TimeoutError"),
        (r'playwright\._impl\._errors\.Error', "PlaywrightError"),
        (r'AssertionError', "AssertionError"),
        (r'Error: (.*?)$', None),  # generic
    ]

    for pattern, label in error_patterns:
        if re.search(pattern, block, re.MULTILINE):
            error_type = label if label else re.search(pattern, block, re.MULTILINE).group(1)
            break

    # Extract the error message
    error_message = ""
    # Look for the actual error line
    error_match = re.search(
        r'(E\s+.*(?:TimeoutError|Error|AssertionError|assert).*)',
        block, re.MULTILINE
    )
    if error_match:
        # Collect all "E " lines
        e_lines = re.findall(r'^E\s+(.+)$', block, re.MULTILINE)
        error_message = "\n".join(e_lines[:5])  # first 5 E-lines

    if not error_message:
        error_message = "Test failed - see raw output for details"

    # Extract the broken selector
    failed_selector = _extract_selector(block, error_message)

    # Extract line number
    line_match = re.search(r'test_\w+\.py:(\d+):', block)
    line_number = int(line_match.group(1)) if line_match else None

    # Determine page URL from test content (best effort)
    page_url = base_url  # default

    return TestFailure(
        test_id=test_id,
        test_file=test_file,
        test_name=test_name,
        error_type=error_type,
        error_message=error_message,
        failed_selector=failed_selector,
        page_url=page_url,
        line_number=line_number,
        raw_output=block,
    )


def _extract_selector(block: str, error_message: str) -> str:
    """
    Extract the CSS selector or locator that caused the failure.
    Searches the block for common Playwright selector patterns.
    """
    # Pattern: waiting for locator("#something") / locator(".something")
    locator_patterns = [
        r'locator\(["\']([^"\']+)["\']\)',
        r'fill\(["\']([^"\']+)["\']',
        r'click\(["\']([^"\']+)["\']',
        r'get_by_role\([^)]+\)',
        r'waiting for\s+(.+?)\s+to be',
        r'selector\s*["\']([^"\']+)["\']',
    ]

    for pattern in locator_patterns:
        match = re.search(pattern, block)
        if match:
            return match.group(1) if match.lastindex else match.group(0)

    # Try to extract from error message
    for pattern in locator_patterns:
        match = re.search(pattern, error_message)
        if match:
            return match.group(1) if match.lastindex else match.group(0)

    return "unknown-selector"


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
        print(f"     Message:  {f.error_message[:120]}...")
        print()
