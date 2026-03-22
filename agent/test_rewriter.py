"""
Test Rewriter Module
--------------------
Safely patches test files to replace broken selectors with healed ones.

Strategy:
  1. Read the test file
  2. Create a backup (.bak)
  3. Find all occurrences of the broken selector in the specific test function
  4. Replace with the healed selector
  5. Write back the patched file
  6. Return diff summary for reporting
"""

import os
import re
import shutil
from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class RewriteResult:
    """Result of a test rewrite operation."""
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
    Replace broken_selector with healed_selector in the given test function.

    Args:
        test_file: Absolute path to the test file
        test_name: Name of the test function to patch
        broken_selector: Selector that needs to be replaced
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

    # Read original content
    with open(test_file, "r", encoding="utf-8") as f:
        original_content = f.read()

    # Create backup
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{test_file}.bak_{timestamp}"
    shutil.copy2(test_file, backup_path)

    # Patch the content
    patched_content, replacements, diff_lines = _patch_content(
        original_content, test_name, broken_selector, healed_selector
    )

    if replacements == 0:
        # Nothing was replaced — broken selector not found in this test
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

    # Write patched content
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


def _patch_content(
    content: str,
    test_name: str,
    broken_selector: str,
    healed_selector: str,
) -> tuple[str, int, list[str]]:
    """
    Find the test function in content and replace broken_selector with healed_selector.

    Returns:
        (patched_content, replacement_count, diff_lines)
    """
    lines = content.split("\n")
    patched_lines = []
    diff_lines = []
    replacements = 0

    # Find the test function boundaries
    in_target_function = False
    function_indent = 0

    # Escape the broken selector for use in regex
    # Handle CSS selectors: #id, .class, [attr], text=..., etc.
    escaped_selector = re.escape(broken_selector)

    for line_num, line in enumerate(lines):
        # Detect function start
        func_match = re.match(r'^(\s*)def\s+' + re.escape(test_name) + r'\s*\(', line)
        if func_match:
            in_target_function = True
            function_indent = len(func_match.group(1))
            patched_lines.append(line)
            continue

        # Detect function end (next function at same or lower indent)
        if in_target_function:
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                current_indent = len(line) - len(line.lstrip())
                # Next def/class at same or lower indentation = function ended
                if (re.match(r'(def |class )', stripped) and
                        current_indent <= function_indent and
                        not stripped.startswith('"""')):
                    in_target_function = False

        # Replace selector in this line if we're in the target function
        if in_target_function and broken_selector in line:
            new_line = _replace_selector_in_line(line, broken_selector, healed_selector)
            if new_line != line:
                diff_lines.append(f"  Line {line_num + 1}:")
                diff_lines.append(f"  - {line.rstrip()}")
                diff_lines.append(f"  + {new_line.rstrip()}")
                replacements += 1
                patched_lines.append(new_line)
                continue

        patched_lines.append(line)

    # If target function spans to end of file, replacements may still be 0
    # Try a global replace as fallback (whole-file scope)
    if replacements == 0:
        patched_content = "\n".join(patched_lines)
        new_content, count = _global_replace(content, broken_selector, healed_selector, diff_lines)
        return new_content, count, diff_lines

    return "\n".join(patched_lines), replacements, diff_lines


def _replace_selector_in_line(line: str, broken: str, healed: str) -> str:
    """
    Replace broken selector with healed selector in a single line.
    Handles various Playwright call patterns.
    """
    # Direct string replacement (handles quoted selectors)
    # Try different quote styles
    for quote in ['"', "'"]:
        if f'{quote}{broken}{quote}' in line:
            return line.replace(f'{quote}{broken}{quote}', f'{quote}{healed}{quote}', 1)

    # Fallback: plain replacement
    if broken in line:
        return line.replace(broken, healed, 1)

    return line


def _global_replace(
    content: str,
    broken: str,
    healed: str,
    diff_lines: list[str],
) -> tuple[str, int]:
    """
    Global replacement across entire file as fallback.
    Used when function-scoped replacement finds nothing.
    """
    count = 0
    lines = content.split("\n")
    patched = []
    for i, line in enumerate(lines):
        if broken in line:
            new_line = _replace_selector_in_line(line, broken, healed)
            if new_line != line:
                diff_lines.append(f"  Line {i + 1} (global):")
                diff_lines.append(f"  - {line.rstrip()}")
                diff_lines.append(f"  + {new_line.rstrip()}")
                count += 1
                patched.append(new_line)
                continue
        patched.append(line)
    return "\n".join(patched), count


def restore_backup(backup_path: str) -> bool:
    """
    Restore a test file from its backup.

    Args:
        backup_path: Path to the .bak file

    Returns:
        True if restored successfully
    """
    if not os.path.exists(backup_path):
        return False

    original_path = re.sub(r'\.bak_\d{8}_\d{6}$', '', backup_path)
    shutil.copy2(backup_path, original_path)
    os.remove(backup_path)
    return True


def cleanup_backups(test_file: str) -> int:
    """
    Remove all backup files for a given test file.

    Returns:
        Number of backups removed
    """
    directory = os.path.dirname(test_file)
    filename = os.path.basename(test_file)
    count = 0

    for f in os.listdir(directory):
        if f.startswith(filename) and ".bak_" in f:
            os.remove(os.path.join(directory, f))
            count += 1

    return count
