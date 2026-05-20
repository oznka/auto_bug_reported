"""
claude_vision.py — shared helpers for sending screenshots to Claude.

Used by all three Phase 4 projects. Two main functions:
  - analyze_flow()       : send labelled steps, get QA analysis back
  - compare_screenshots(): send before/after sets, get regression report back
"""
import base64
from anthropic import Anthropic


def screenshot_to_base64(screenshot_bytes: bytes) -> str:
    return base64.standard_b64encode(screenshot_bytes).decode("utf-8")


def analyze_flow(steps: list[dict]) -> str:
    """
    Send a sequence of labelled screenshots to Claude for visual QA analysis.

    Args:
        steps: list of dicts with keys:
               "step"       — human label e.g. "Step 1: Login page"
               "screenshot" — raw PNG bytes from page.screenshot()
    Returns:
        Claude's analysis as a plain text string.
    """
    client = Anthropic()
    content = []

    for step in steps:
        content.append({"type": "text", "text": f"\n--- {step['step']} ---"})
        content.append({
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/png",
                "data": screenshot_to_base64(step["screenshot"])
            }
        })

    content.append({
        "type": "text",
        "text": """You are a QA engineer reviewing screenshots of a user flow.

For each screenshot analyse what you see and report:
1. Any visual bugs, broken layouts, or missing UI elements
2. Any error messages or unexpected states
3. Anything a real user would find confusing or broken

Format your response exactly like this for each step:

STEP N — [step name]
Status: ✅ Looks correct | ⚠️ Minor issue | ❌ Bug found
Finding: [one sentence describing what you see]
Detail: [specific issue description, or "None" if clean]

Then finish with:

SUMMARY
Bugs found: [number]
[bullet list of each bug with severity: Critical / High / Medium / Low]"""
    })

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        messages=[{"role": "user", "content": content}]
    )
    return response.content[0].text


def compare_screenshots(before: list[dict], after: list[dict]) -> str:
    """
    Send before/after screenshot sets to Claude for visual regression analysis.

    Args:
        before: list of {"name": str, "screenshot": bytes}
        after:  list of {"name": str, "screenshot": bytes}
    Returns:
        Claude's regression report as a plain text string.
    """
    client = Anthropic()
    content = []

    content.append({"type": "text", "text": "## BEFORE — baseline screenshots\n"})
    for s in before:
        content.append({"type": "text", "text": f"Before: {s['name']}"})
        content.append({
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/png",
                "data": screenshot_to_base64(s["screenshot"])
            }
        })

    content.append({"type": "text", "text": "\n## AFTER — post-change screenshots\n"})
    for s in after:
        content.append({"type": "text", "text": f"After: {s['name']}"})
        content.append({
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": "image/png",
                "data": screenshot_to_base64(s["screenshot"])
            }
        })

    content.append({
        "type": "text",
        "text": """Compare the BEFORE and AFTER screenshots carefully.

For each visual difference you spot, report:

CHANGE N: [short description]
Screens affected: [which page/screenshot]
Type: Intentional UI change | Potential regression | Cannot determine
Reason: [one sentence explaining your assessment]

Then finish with:

REGRESSION RISK: Low / Medium / High
Reason: [one sentence]
Recommended action: [what the QA team should do next]"""
    })

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        messages=[{"role": "user", "content": content}]
    )
    return response.content[0].text
