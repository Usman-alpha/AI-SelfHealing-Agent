"""
Test Rewriter - Node.js / JavaScript Edition
----------------------------------------------
Safely patches JavaScript/TypeScript Playwright test files.
Handles async/await syntax, single/double/backtick quotes.

Supported Playwright JS patterns:
  await page.fill('#selector', value)
  await page.click('#selector')
  await page.locator('#selector')
  await page.locator('#selector').click()
  await expect(page.locator('#selector')).toBeVisible()
  const el = page.locator('#selector')
"""

import os
import re
import shutil
from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class RewriteResult:
    """Result of a JavaScript test rewrite operation."""
    success: bool
    test_file: str
    test_name: str
    broken_selector: str
    healed_selector: str
    replacements_made: int
    backup_path: str
    diff_lines: list[str]
    error: Optional[str] = None


def rewrite_test(
    test_file: str,
    test_name: str,
    broken_selector: str,
    healed_selector: str,
) -> RewriteResult:
    """
    Replace broken_selector with healed_selector in the given JS test.

    Args:
        test_file: Absolute path to the .spec.js / .spec.ts file
        test_name: Test title (from test('title', ...) or it('title', ...))
        broken_selector: Selector that needs replacing
        healed_selector: New working selector

    Returns:
        RewriteResult with outcome details
    """
    if not os.path.exists(test_file):
        return RewriteResult(
            success=False,
            test_file=test_file,
            test_name=test_name,
            broken_selector=broken_selector,
            healed_selector=healed_selector,
            replacements_made=0,
            backup_path="",
            diff_lines=[],
            error=f"Test file not found: {test_file}",
        )

    with open(test_file, "r", encoding="utf-8") as f:
        original_content = f.read()

    # Create backup
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{test_file}.bak_{timestamp}"
    shutil.copy2(test_file, backup_path)

    # Patch
    patched_content, replacements, diff_lines = _patch_js_content(
        original_content, test_name, broken_selector, healed_selector
    )

    if replacements == 0:
        os.remove(backup_path)
        return RewriteResult(
            success=False,
            test_file=test_file,
            test_name=test_name,
            broken_selector=broken_selector,
            healed_selector=healed_selector,
            replacements_made=0,
            backup_path="",
            diff_lines=[],
            error=f"Selector '{broken_selector}' not found in test '{test_name}'",
        )

    with open(test_file, "w", encoding="utf-8") as f:
        f.write(patched_content)

    return RewriteResult(
        success=True,
        test_file=test_file,
        test_name=test_name,
        broken_selector=broken_selector,
        healed_selector=healed_selector,
        replacements_made=replacements,
        backup_path=backup_path,
        diff_lines=diff_lines,
    )


def _patch_js_content(
    content: str,
    test_name: str,
    broken_selector: str,
    healed_selector: str,
) -> tuple[str, int, list[str]]:
    """
    Find the JS test function and replace broken_selector with healed_selector.

    Handles:
      test('title', async ({ page }) => { ... })
      it('title', async ({ page }) => { ... })
      test.only('title', ...)
      test.skip('title', ...)
    """
    lines = content.split("\n")
    patched_lines = []
    diff_lines = []
    replacements = 0

    in_target_test = False
    brace_depth = 0
    test_started = False

    # Escape test name for regex (handles special chars in test titles)
    escaped_name = re.escape(test_name)

    # Pattern to detect test block opening:
    # test('title', ...) / it('title', ...) / test.only(...) / test.skip(...)
    test_open_pattern = re.compile(
        r'''(?:test(?:\.only|\.skip|\.fixme)?|it)\s*\(\s*['"` ]''' +
        escaped_name +
        r'''['"` ]\s*,'''
    )

    for line_num, line in enumerate(lines):
        # Detect start of our target test
        if not in_target_test and test_open_pattern.search(line):
            in_target_test = True
            test_started = True
            brace_depth = line.count("{") - line.count("}")
            patched_lines.append(line)
            continue

        if in_target_test:
            brace_depth += line.count("{") - line.count("}")

            # End of test block
            if test_started and brace_depth <= 0:
                in_target_test = False

            # Replace selector in this line
            if broken_selector in line:
                new_line = _replace_selector_in_js_line(line, broken_selector, healed_selector)
                if new_line != line:
                    diff_lines.append(f"  Line {line_num + 1}:")
                    diff_lines.append(f"  - {line.rstrip()}")
                    diff_lines.append(f"  + {new_line.rstrip()}")
                    replacements += 1
                    patched_lines.append(new_line)
                    continue

        patched_lines.append(line)

    # Fallback: global replace if function-scoped found nothing
    if replacements == 0:
        return _global_replace(content, broken_selector, healed_selector, diff_lines)

    return "\n".join(patched_lines), replacements, diff_lines


def _replace_selector_in_js_line(line: str, broken: str, healed: str) -> str:
    """
    Replace broken selector with healed selector in a single JS line.
    Handles all quote styles: single ', double ", backtick `
    """
    for quote in ["'", '"', "`"]:
        target = f"{quote}{broken}{quote}"
        if target in line:
            return line.replace(target, f"{quote}{healed}{quote}", 1)

    # Fallback plain replacement
    if broken in line:
        return line.replace(broken, healed, 1)

    return line


def _global_replace(
    content: str,
    broken: str,
    healed: str,
    diff_lines: list[str],
) -> tuple[str, int, list[str]]:
    """Global replacement across entire file as fallback."""
    count = 0
    lines = content.split("\n")
    patched = []

    for i, line in enumerate(lines):
        if broken in line:
            new_line = _replace_selector_in_js_line(line, broken, healed)
            if new_line != line:
                diff_lines.append(f"  Line {i + 1} (global):")
                diff_lines.append(f"  - {line.rstrip()}")
                diff_lines.append(f"  + {new_line.rstrip()}")
                count += 1
                patched.append(new_line)
                continue
        patched.append(line)

    return "\n".join(patched), count, diff_lines


def restore_backup(backup_path: str) -> bool:
    """Restore a test file from its backup."""
    if not os.path.exists(backup_path):
        return False
    original_path = re.sub(r'\.bak_\d{8}_\d{6}$', '', backup_path)
    shutil.copy2(backup_path, original_path)
    os.remove(backup_path)
    return True


def cleanup_backups(test_file: str) -> int:
    """Remove all backup files for a given test file."""
    directory = os.path.dirname(test_file)
    filename = os.path.basename(test_file)
    count = 0
    for f in os.listdir(directory):
        if f.startswith(filename) and ".bak_" in f:
            os.remove(os.path.join(directory, f))
            count += 1
    return count
