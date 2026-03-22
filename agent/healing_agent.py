"""
Self-Healing Agent - LangGraph Core
-------------------------------------
The autonomous healing loop:

  DETECT_CONTEXT
       |
       v
  ANALYZE_WITH_LLM  <-----------+
       |                        |
       v                        |
  VALIDATE_SELECTOR             |
       |                        |
    found? --No--> attempts < max? --Yes--+
       |
      Yes
       |
       v
  REWRITE_TEST
       |
       v
  VERIFY_FIX
       |
    passed? --No (retry)--> ANALYZE_WITH_LLM
       |
      Yes
       |
       v
    DONE (healed)
"""

import os
import time
import uuid
from typing import TypedDict, Optional, Annotated
from datetime import datetime

import anthropic
from dotenv import load_dotenv

from agent.failure_detector import TestFailure
from agent.dom_analyzer import (
    capture_page_context,
    get_simplified_dom,
    validate_selector,
    find_candidate_selectors,
    format_elements_for_llm,
)
from agent.test_rewriter import rewrite_test, restore_backup, RewriteResult
from agent.reporter import HealRecord

load_dotenv()

# Configuration
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
MAX_HEAL_ATTEMPTS = int(os.getenv("MAX_HEAL_ATTEMPTS", "3"))


# ─────────────────────────────────────────────
# LangGraph State Definition
# ─────────────────────────────────────────────

class HealingState(TypedDict):
    """State that flows through the LangGraph healing pipeline."""
    # Input (set at start)
    failure: TestFailure
    port: int

    # Context (set by detect_context node)
    dom_html: str
    simplified_dom: str
    interactive_elements: list[dict]
    screenshot_path: str
    candidate_selectors: list[str]

    # Healing state
    proposed_selector: str
    selector_valid: bool
    heal_attempts: int
    llm_reasoning: str
    confidence: str

    # Rewrite state
    rewrite_result: Optional[RewriteResult]
    backup_path: str

    # Verification
    verification_passed: bool

    # Output
    healed: bool
    error: str


# ─────────────────────────────────────────────
# Node Functions
# ─────────────────────────────────────────────

def node_detect_context(state: HealingState) -> HealingState:
    """
    Navigate to the failing page and capture:
    - Full DOM HTML
    - Interactive elements list
    - Screenshot
    - Candidate selectors (heuristic)
    """
    failure = state["failure"]
    port = state.get("port", 8765)

    print(f"  [1/5] Capturing page context for: {failure.test_name}")

    try:
        context = capture_page_context(
            page_url=failure.page_url,
            screenshot_dir="./reports/screenshots"
        )

        simplified = get_simplified_dom(context["dom_html"])
        candidates = find_candidate_selectors(context["dom_html"], failure.failed_selector)

        return {
            **state,
            "dom_html": context["dom_html"],
            "simplified_dom": simplified,
            "interactive_elements": context["interactive_elements"],
            "screenshot_path": context["screenshot_path"],
            "candidate_selectors": candidates,
        }
    except Exception as e:
        return {
            **state,
            "dom_html": "",
            "simplified_dom": "",
            "interactive_elements": [],
            "screenshot_path": "",
            "candidate_selectors": [],
            "error": f"Failed to capture page context: {e}",
        }


def node_analyze_with_llm(state: HealingState) -> HealingState:
    """
    Send failure context to Claude and get a proposed healed selector.
    """
    failure = state["failure"]
    attempt = state.get("heal_attempts", 0) + 1

    print(f"  [2/5] Asking Claude for healed selector (attempt {attempt}/{MAX_HEAL_ATTEMPTS})")

    if not ANTHROPIC_API_KEY:
        return {
            **state,
            "heal_attempts": attempt,
            "proposed_selector": "",
            "llm_reasoning": "No ANTHROPIC_API_KEY set. Please add it to .env file.",
            "confidence": "none",
            "error": "ANTHROPIC_API_KEY not configured",
        }

    elements_str = format_elements_for_llm(state.get("interactive_elements", []))
    candidates_str = "\n".join(f"  - {c}" for c in state.get("candidate_selectors", []))

    # Build the prompt
    system_prompt = """You are an expert test automation engineer specializing in self-healing Playwright tests.
Your job is to analyze broken CSS selectors and find the correct replacement based on the current DOM state.

You have deep knowledge of:
- CSS selectors (#id, .class, [attribute], tag)
- Playwright locator strategies (text=, role=, data-testid=, etc.)
- How UIs evolve over time and common selector migration patterns

Always respond in this exact JSON format:
{
  "healed_selector": "the_new_selector_here",
  "confidence": "high|medium|low",
  "reasoning": "Brief explanation of why this is the right replacement"
}"""

    user_prompt = f"""A Playwright test is failing because a selector no longer exists in the DOM.

TEST INFORMATION:
- Test Name: {failure.test_name}
- Error Type: {failure.error_type}
- Error Message: {failure.error_message}
- Broken Selector: {failure.failed_selector}
- Page URL: {failure.page_url}

{elements_str}

HEURISTIC CANDIDATE SELECTORS (may or may not be correct):
{candidates_str if candidates_str else "  None found"}

SIMPLIFIED DOM (current page HTML):
```html
{state.get('simplified_dom', 'DOM not available')[:4000]}
```

TASK:
1. Understand what the broken selector was trying to target (e.g., a login button, username input)
2. Find the equivalent element in the current DOM
3. Return the best CSS selector that:
   - Exists in the current DOM
   - Targets the same logical element
   - Is stable (prefer id > data-* > class > text > xpath)
4. Use Playwright-compatible selector syntax

Previous attempt: {state.get('proposed_selector', 'None')}
{f"(The previous selector did not work, try a different approach)" if attempt > 1 else ""}

Respond with JSON only."""

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        message = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=512,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}]
        )

        response_text = message.content[0].text.strip()

        # Parse JSON response
        import json
        import re

        # Extract JSON from response (handle markdown code blocks)
        json_match = re.search(r'\{[^{}]+\}', response_text, re.DOTALL)
        if json_match:
            result = json.loads(json_match.group())
            proposed = result.get("healed_selector", "").strip()
            confidence = result.get("confidence", "medium")
            reasoning = result.get("reasoning", "")
        else:
            proposed = ""
            confidence = "low"
            reasoning = response_text

        return {
            **state,
            "heal_attempts": attempt,
            "proposed_selector": proposed,
            "llm_reasoning": reasoning,
            "confidence": confidence,
        }

    except Exception as e:
        return {
            **state,
            "heal_attempts": attempt,
            "proposed_selector": "",
            "llm_reasoning": "",
            "confidence": "none",
            "error": f"LLM call failed: {e}",
        }


def node_validate_selector(state: HealingState) -> HealingState:
    """
    Verify the proposed selector exists on the live page before rewriting.
    """
    proposed = state.get("proposed_selector", "")
    failure = state["failure"]

    print(f"  [3/5] Validating selector: {proposed}")

    if not proposed:
        return {**state, "selector_valid": False}

    try:
        result = validate_selector(failure.page_url, proposed)
        valid = result["found"] and result.get("visible", False)

        if not valid and result["found"]:
            # Found but not visible — still accept it
            valid = result["found"]

        print(f"         -> {'Valid' if valid else 'Invalid'}: {result}")
        return {**state, "selector_valid": valid}

    except Exception as e:
        print(f"         -> Validation error: {e}")
        return {**state, "selector_valid": False}


def node_rewrite_test(state: HealingState) -> HealingState:
    """
    Patch the test file: replace broken selector with healed selector.
    """
    failure = state["failure"]
    healed_selector = state["proposed_selector"]

    print(f"  [4/5] Rewriting test file...")
    print(f"         {failure.failed_selector} -> {healed_selector}")

    result = rewrite_test(
        test_file=failure.test_file,
        test_name=failure.test_name,
        broken_selector=failure.failed_selector,
        healed_selector=healed_selector,
    )

    if result.success:
        print(f"         -> Made {result.replacements_made} replacement(s)")
    else:
        print(f"         -> Rewrite failed: {result.error}")

    return {
        **state,
        "rewrite_result": result,
        "backup_path": result.backup_path,
    }


def node_verify_fix(state: HealingState) -> HealingState:
    """
    Re-run the specific test to confirm the heal worked.
    """
    from agent.failure_detector import run_tests
    failure = state["failure"]
    port = state.get("port", 8765)

    print(f"  [5/5] Verifying fix by re-running test...")

    passed, output = run_tests(
        test_path=f"{failure.test_file}::{failure.test_name}",
        port=port,
    )

    if passed:
        print(f"         -> Test PASSED after healing!")
    else:
        print(f"         -> Test still failing. Will retry...")
        # Restore backup so we don't compound bad changes
        if state.get("backup_path"):
            restore_backup(state["backup_path"])

    return {
        **state,
        "verification_passed": passed,
        "healed": passed,
    }


# ─────────────────────────────────────────────
# Router Functions (Conditional Edges)
# ─────────────────────────────────────────────

def should_retry_or_fail(state: HealingState) -> str:
    """After validation: proceed to rewrite, retry LLM, or give up."""
    if state.get("selector_valid"):
        return "rewrite"

    attempts = state.get("heal_attempts", 0)
    if attempts < MAX_HEAL_ATTEMPTS:
        return "retry"

    return "give_up"


def should_verify_or_retry(state: HealingState) -> str:
    """After rewrite: verify if rewrite succeeded."""
    result = state.get("rewrite_result")
    if result and result.success:
        return "verify"
    return "give_up"


def verification_result(state: HealingState) -> str:
    """After verification: done or retry healing loop."""
    if state.get("verification_passed"):
        return "done"

    attempts = state.get("heal_attempts", 0)
    if attempts < MAX_HEAL_ATTEMPTS:
        return "retry"

    return "give_up"


# ─────────────────────────────────────────────
# Build the LangGraph
# ─────────────────────────────────────────────

def build_healing_graph():
    """Build and compile the LangGraph state machine."""
    try:
        from langgraph.graph import StateGraph, END

        graph = StateGraph(HealingState)

        # Add nodes
        graph.add_node("detect_context", node_detect_context)
        graph.add_node("analyze_with_llm", node_analyze_with_llm)
        graph.add_node("validate_selector", node_validate_selector)
        graph.add_node("rewrite_test", node_rewrite_test)
        graph.add_node("verify_fix", node_verify_fix)

        # Entry point
        graph.set_entry_point("detect_context")

        # Edges
        graph.add_edge("detect_context", "analyze_with_llm")
        graph.add_edge("analyze_with_llm", "validate_selector")

        graph.add_conditional_edges(
            "validate_selector",
            should_retry_or_fail,
            {
                "rewrite": "rewrite_test",
                "retry": "analyze_with_llm",
                "give_up": END,
            }
        )

        graph.add_conditional_edges(
            "rewrite_test",
            should_verify_or_retry,
            {
                "verify": "verify_fix",
                "give_up": END,
            }
        )

        graph.add_conditional_edges(
            "verify_fix",
            verification_result,
            {
                "done": END,
                "retry": "analyze_with_llm",
                "give_up": END,
            }
        )

        return graph.compile()

    except ImportError:
        # LangGraph not installed — use simple sequential fallback
        return None


# ─────────────────────────────────────────────
# Simple Sequential Fallback (no LangGraph)
# ─────────────────────────────────────────────

def heal_without_langgraph(state: HealingState) -> HealingState:
    """
    Sequential healing loop — used if LangGraph is not available.
    Same logic as the graph but executed imperatively.
    """
    state = node_detect_context(state)

    for attempt in range(MAX_HEAL_ATTEMPTS):
        state = node_analyze_with_llm(state)

        if not state.get("proposed_selector"):
            print(f"  No selector proposed. Giving up.")
            break

        state = node_validate_selector(state)

        if state.get("selector_valid"):
            state = node_rewrite_test(state)
            if state.get("rewrite_result") and state["rewrite_result"].success:
                state = node_verify_fix(state)
                if state.get("verification_passed"):
                    break
        else:
            print(f"  Selector invalid, retrying...")

    return state


# ─────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────

def heal_failure(failure: TestFailure, port: int = 8765) -> HealRecord:
    """
    Heal a single test failure.

    Args:
        failure: TestFailure object from failure_detector
        port: Demo app port

    Returns:
        HealRecord with outcome
    """
    start_time = time.time()

    print(f"\n[HEALING] {failure.test_name}")
    print(f"  Broken selector: {failure.failed_selector}")

    # Initial state
    initial_state: HealingState = {
        "failure": failure,
        "port": port,
        "dom_html": "",
        "simplified_dom": "",
        "interactive_elements": [],
        "screenshot_path": "",
        "candidate_selectors": [],
        "proposed_selector": "",
        "selector_valid": False,
        "heal_attempts": 0,
        "llm_reasoning": "",
        "confidence": "none",
        "rewrite_result": None,
        "backup_path": "",
        "verification_passed": False,
        "healed": False,
        "error": "",
    }

    # Try LangGraph first, fall back to sequential
    graph = build_healing_graph()

    if graph:
        try:
            final_state = graph.invoke(initial_state)
        except Exception as e:
            print(f"  LangGraph error: {e}. Falling back to sequential.")
            final_state = heal_without_langgraph(initial_state)
    else:
        final_state = heal_without_langgraph(initial_state)

    duration = time.time() - start_time
    rewrite = final_state.get("rewrite_result")

    return HealRecord(
        test_name=failure.test_name,
        test_file=failure.test_file,
        broken_selector=failure.failed_selector,
        healed_selector=final_state.get("proposed_selector", ""),
        heal_attempts=final_state.get("heal_attempts", 0),
        healed=final_state.get("healed", False),
        confidence=final_state.get("confidence", "none"),
        error_type=failure.error_type,
        error_message=failure.error_message,
        diff_lines=rewrite.diff_lines if rewrite else [],
        llm_reasoning=final_state.get("llm_reasoning", ""),
        duration_seconds=duration,
    )
