"""
utils/claude_vision.py

Shared helper for sending screenshots to Claude's vision API.
Used by all three Phase 4 projects.
"""
import base64
import os
from pathlib import Path
import anthropic


def _encode_image(image_path: Path) -> str:
    """Convert a PNG file to a base64 string for the API."""
    with open(image_path, "rb") as f:
        return base64.standard_b64encode(f.read()).decode("utf-8")


def analyze_step(image_path: Path, step_name: str, context: str = "") -> dict:
    """
    Send a single screenshot to Claude and ask if anything looks broken.

    Returns a dict with:
      - step: the step name
      - verdict: "PASS" or "FAIL"
      - detail: Claude's explanation
    """
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    prompt = f"""You are a QA engineer reviewing a screenshot from an automated browser test.

Step: '{step_name}'
Site: SauceDemo (ecommerce practice site)
{f'Context: {context}' if context else ''}

Look at this screenshot carefully. Does anything look visually broken, 
misaligned, missing, or unexpected for this step?

Respond in this exact format:
VERDICT: PASS or FAIL
DETAIL: one or two sentences explaining what you see (or what is wrong)"""

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=300,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": _encode_image(image_path),
                    },
                },
                {"type": "text", "text": prompt}
            ],
        }]
    )

    text = response.content[0].text
    verdict = "FAIL" if "VERDICT: FAIL" in text else "PASS"
    detail = text.split("DETAIL:")[-1].strip() if "DETAIL:" in text else text.strip()

    return {"step": step_name, "verdict": verdict, "detail": detail, "image": str(image_path)}


def compare_screenshots(baseline_path: Path, current_path: Path, step_name: str) -> dict:
    """
    Send two screenshots to Claude side-by-side and ask it to
    describe any visual differences — used in Project 4B.

    Returns a dict with:
      - step: the step name
      - changed: True/False
      - severity: "none" / "minor" / "major"
      - changes: list of change descriptions
    """
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    prompt = """You are a QA engineer doing visual regression testing.

You will see TWO screenshots of the same page step.
  Image 1 = BASELINE (known good)
  Image 2 = CURRENT  (potentially broken)

Compare them carefully and list every visual difference you can see:
layout shifts, missing elements, wrong images, colour changes,
text changes, spacing issues, broken icons.

Respond in this exact format:
CHANGED: YES or NO
SEVERITY: none / minor / major
CHANGES:
- change 1
- change 2
(write 'none' if no changes)"""

    response = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=500,
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": "BASELINE screenshot:"},
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": _encode_image(baseline_path),
                    },
                },
                {"type": "text", "text": "CURRENT screenshot:"},
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": _encode_image(current_path),
                    },
                },
                {"type": "text", "text": prompt}
            ],
        }]
    )

    text = response.content[0].text
    changed = "CHANGED: YES" in text
    severity = "none"
    for level in ["major", "minor"]:
        if level in text.lower():
            severity = level
            break

    changes = []
    if "CHANGES:" in text:
        raw = text.split("CHANGES:")[-1].strip()
        changes = [
            line.lstrip("- ").strip()
            for line in raw.splitlines()
            if line.strip() and line.strip() != "none"
        ]

    return {
        "step": step_name,
        "changed": changed,
        "severity": severity,
        "changes": changes,
        "baseline": str(baseline_path),
        "current": str(current_path),
    }
