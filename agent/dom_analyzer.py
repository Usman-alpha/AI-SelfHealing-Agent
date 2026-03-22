"""
DOM Analyzer Module
-------------------
Uses Playwright to:
  1. Navigate to the page where the test failed
  2. Capture a full DOM snapshot
  3. Take a screenshot
  4. Validate proposed selectors against the live DOM
  5. Find semantically similar elements to a broken selector
"""

import os
import base64
from datetime import datetime
from typing import Optional
from bs4 import BeautifulSoup


def capture_page_context(page_url: str, screenshot_dir: str = "./reports/screenshots") -> dict:
    """
    Navigate to a URL and capture full context for LLM analysis.

    Args:
        page_url: URL to navigate to
        screenshot_dir: Directory to save screenshots

    Returns:
        dict with dom_html, screenshot_path, interactive_elements
    """
    from playwright.sync_api import sync_playwright

    os.makedirs(screenshot_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    screenshot_path = os.path.join(screenshot_dir, f"page_{timestamp}.png")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1280, "height": 720})
        page = context.new_page()

        try:
            page.goto(page_url, wait_until="networkidle", timeout=10000)
        except Exception:
            page.goto(page_url, timeout=10000)

        # Get full DOM HTML
        dom_html = page.content()

        # Take screenshot
        page.screenshot(path=screenshot_path, full_page=True)

        # Extract interactive elements summary
        interactive_elements = _extract_interactive_elements(page)

        browser.close()

    return {
        "dom_html": dom_html,
        "screenshot_path": screenshot_path,
        "interactive_elements": interactive_elements,
        "page_url": page_url,
    }


def _extract_interactive_elements(page) -> list[dict]:
    """
    Extract all interactive elements from the page with their attributes.
    Returns a structured list for LLM consumption.
    """
    elements = []

    # Get all inputs, buttons, selects, links, and form elements
    handles = page.query_selector_all("input, button, select, textarea, a, [role='button'], [onclick]")

    for handle in handles[:50]:  # cap at 50 to keep context manageable
        try:
            tag = handle.evaluate("el => el.tagName.toLowerCase()")
            el_id = handle.get_attribute("id") or ""
            el_class = handle.get_attribute("class") or ""
            el_type = handle.get_attribute("type") or ""
            el_name = handle.get_attribute("name") or ""
            el_placeholder = handle.get_attribute("placeholder") or ""
            el_text = handle.inner_text().strip()[:80] or ""
            el_role = handle.get_attribute("role") or ""
            el_data = {k: v for k, v in {
                "data-action": handle.get_attribute("data-action"),
                "data-testid": handle.get_attribute("data-testid"),
            }.items() if v}

            element_info = {
                "tag": tag,
                "id": el_id,
                "class": el_class,
                "type": el_type,
                "name": el_name,
                "placeholder": el_placeholder,
                "text": el_text,
                "role": el_role,
                **el_data,
            }
            # Remove empty keys
            element_info = {k: v for k, v in element_info.items() if v}
            elements.append(element_info)
        except Exception:
            continue

    return elements


def get_simplified_dom(dom_html: str, max_chars: int = 8000) -> str:
    """
    Simplify DOM HTML for LLM consumption.
    Removes scripts, styles, and non-essential content.
    Focuses on form elements and interactive parts.

    Args:
        dom_html: Full HTML string
        max_chars: Maximum characters to return

    Returns:
        Simplified HTML string
    """
    soup = BeautifulSoup(dom_html, "html.parser")

    # Remove noise
    for tag in soup.find_all(["script", "style", "noscript", "meta", "link"]):
        tag.decompose()

    # Keep only body content
    body = soup.find("body")
    if body:
        simplified = str(body)
    else:
        simplified = str(soup)

    # Truncate if needed
    if len(simplified) > max_chars:
        simplified = simplified[:max_chars] + "\n... [DOM truncated]"

    return simplified


def validate_selector(page_url: str, selector: str) -> dict:
    """
    Check if a CSS selector exists and is visible on the live page.

    Args:
        page_url: URL to check against
        selector: CSS selector to validate

    Returns:
        dict with: found (bool), visible (bool), element_info (dict)
    """
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        try:
            page.goto(page_url, wait_until="networkidle", timeout=10000)
        except Exception:
            page.goto(page_url, timeout=10000)

        try:
            # Check if element exists
            element = page.query_selector(selector)
            if not element:
                browser.close()
                return {"found": False, "visible": False, "element_info": {}}

            # Check visibility
            visible = element.is_visible()

            # Get element info
            info = {
                "tag": element.evaluate("el => el.tagName.toLowerCase()"),
                "id": element.get_attribute("id") or "",
                "class": element.get_attribute("class") or "",
                "text": element.inner_text().strip()[:50],
            }

            browser.close()
            return {"found": True, "visible": visible, "element_info": info}

        except Exception as e:
            browser.close()
            return {"found": False, "visible": False, "error": str(e), "element_info": {}}


def find_candidate_selectors(dom_html: str, broken_selector: str) -> list[str]:
    """
    Heuristic search for elements that could be the replacement for a broken selector.
    Used as supplementary input to the LLM.

    Args:
        dom_html: Full HTML of the page
        broken_selector: The selector that no longer works

    Returns:
        List of candidate CSS selectors
    """
    soup = BeautifulSoup(dom_html, "html.parser")
    candidates = []

    # Extract the target from broken selector
    # e.g. "#login-btn" -> "login" and "btn"
    selector_clean = broken_selector.lstrip("#.").replace("-", " ").replace("_", " ")
    keywords = selector_clean.lower().split()

    # Search all interactive elements
    for el in soup.find_all(["input", "button", "a", "select"]):
        score = 0
        el_str = str(el).lower()

        for keyword in keywords:
            if keyword in el_str:
                score += 1

        if score > 0:
            # Build selector from element attributes
            el_id = el.get("id", "")
            el_class = " ".join(el.get("class", []))
            el_type = el.get("type", "")
            el_name = el.get("name", "")
            el_text = el.get_text(strip=True)[:30]

            if el_id:
                candidates.append((score + 2, f"#{el_id}"))
            if el_class:
                first_class = el.get("class", [])[0] if el.get("class") else ""
                if first_class:
                    candidates.append((score + 1, f".{first_class}"))
            if el_name:
                candidates.append((score, f"[name='{el_name}']"))
            if el_text:
                candidates.append((score, f"text={el_text}"))

    # Sort by score, deduplicate
    candidates.sort(key=lambda x: x[0], reverse=True)
    seen = set()
    unique = []
    for _, sel in candidates:
        if sel not in seen:
            seen.add(sel)
            unique.append(sel)

    return unique[:8]  # return top 8 candidates


def format_elements_for_llm(elements: list[dict]) -> str:
    """Format interactive elements list as a readable string for the LLM prompt."""
    if not elements:
        return "No interactive elements found."

    lines = ["Interactive elements found on the page:"]
    for i, el in enumerate(elements, 1):
        parts = []
        for key, val in el.items():
            if val:
                parts.append(f'{key}="{val}"')
        lines.append(f"  {i}. <{el.get('tag', '?')} {' '.join(parts[1:])}>")

    return "\n".join(lines)
