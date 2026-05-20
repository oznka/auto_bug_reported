"""
Project 4C — Automated bug reporter.

What this script does:
  1. Runs a flow using saucedemo's problem_user account
     (this account has real, intentional visual bugs built into the site —
      product images are all wrong, and some interactions are broken)
  2. Sends screenshots to Claude for visual QA analysis
  3. Asks Claude to extract structured bug reports as JSON
  4. Formats each bug as a GitHub Issue
  5. Either saves them locally OR pushes them to your GitHub repo

The two-step Claude call is the key pattern:
  Call 1: "Here are screenshots — what looks broken?"  (vision)
  Call 2: "From that analysis, extract structured JSON bug reports"  (text)

Run (saves locally):
    python 4c_bug_reporter.py

Run (pushes to GitHub):
    export ANTHROPIC_API_KEY=sk-...
    export GITHUB_TOKEN=ghp_...
    export GITHUB_REPO=yourusername/yourrepo
    python 4c_bug_reporter.py
"""
import os
import json
import re
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright
from claude_vision import analyze_flow
from anthropic import Anthropic

SCREENSHOTS_DIR = Path("screenshots/4c")
SITE = "https://www.saucedemo.com"


# ── Step 1: Capture the flow ─────────────────────────────────────────────────

def capture_buggy_flow() -> list[dict]:
    """
    Run the flow as problem_user — a saucedemo account that has intentional
    visual bugs: wrong product images, broken sort, broken add-to-cart.
    Perfect for demonstrating AI bug detection.
    """
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    steps = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})

        # Login as problem_user
        print("▶ Logging in as problem_user (intentionally buggy account)...")
        page.goto(SITE)
        page.fill("#user-name", "problem_user")
        page.fill("#password", "secret_sauce")
        page.click("#login-button")
        page.wait_for_load_state("networkidle")

        shot = page.screenshot(full_page=True)
        path = SCREENSHOTS_DIR / "step1_products.png"
        path.write_bytes(shot)
        steps.append({
            "step": "Step 1: Products page as problem_user",
            "screenshot": shot,
            "path": str(path)
        })

        # Try to add an item
        print("▶ Adding item to cart...")
        page.locator(".btn_inventory").first.click()
        shot = page.screenshot(full_page=True)
        path = SCREENSHOTS_DIR / "step2_add_to_cart.png"
        path.write_bytes(shot)
        steps.append({
            "step": "Step 2: After clicking Add to Cart",
            "screenshot": shot,
            "path": str(path)
        })

        # Open cart
        print("▶ Opening cart...")
        page.click(".shopping_cart_link")
        page.wait_for_load_state("networkidle")
        shot = page.screenshot(full_page=True)
        path = SCREENSHOTS_DIR / "step3_cart.png"
        path.write_bytes(shot)
        steps.append({
            "step": "Step 3: Cart page",
            "screenshot": shot,
            "path": str(path)
        })

        # Try sort dropdown on products page
        print("▶ Testing sort dropdown...")
        page.go_back()
        page.wait_for_load_state("networkidle")
        page.select_option(".product_sort_container", "za")
        shot = page.screenshot(full_page=True)
        path = SCREENSHOTS_DIR / "step4_sort_za.png"
        path.write_bytes(shot)
        steps.append({
            "step": "Step 4: Products sorted Z→A (check if sort actually worked)",
            "screenshot": shot,
            "path": str(path)
        })

        browser.close()

    print(f"✅ {len(steps)} screenshots captured → {SCREENSHOTS_DIR}/")
    return steps


# ── Step 2: Claude call 1 — visual analysis ──────────────────────────────────

# (uses analyze_flow from claude_vision.py)


# ── Step 3: Claude call 2 — extract structured bug JSON ──────────────────────

def extract_bugs_as_json(analysis: str) -> list[dict]:
    """
    Feed Claude's own analysis text back to it and ask for structured JSON.
    This is the 'chaining' pattern: output of call 1 becomes input of call 2.
    """
    client = Anthropic()

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        messages=[{
            "role": "user",
            "content": f"""You wrote this QA analysis of a user flow:

{analysis}

Extract every bug or issue (any item marked ⚠️ or ❌) and return ONLY a JSON array.
Each object must have exactly these keys:
  "title"               : short bug title, max 80 characters
  "severity"            : one of "critical" | "high" | "medium" | "low"
  "step"                : which step the bug was found in
  "description"         : one paragraph describing the bug clearly
  "steps_to_reproduce"  : array of step strings
  "expected"            : what should happen
  "actual"              : what actually happened

Return raw JSON only — no markdown fences, no explanation, no preamble."""
        }]
    )

    raw = response.content[0].text.strip()
    # Strip markdown fences if the model adds them despite instructions
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()

    try:
        bugs = json.loads(raw)
        return bugs if isinstance(bugs, list) else []
    except json.JSONDecodeError as e:
        print(f"⚠️  JSON parse failed: {e}")
        print("Raw response:", raw[:300])
        return []


# ── Step 4: Format as GitHub Issues ──────────────────────────────────────────

SEVERITY_LABELS = {
    "critical": ["bug", "severity: critical"],
    "high":     ["bug", "severity: high"],
    "medium":   ["bug", "severity: medium"],
    "low":      ["bug", "severity: low"],
}


def format_as_github_issue(bug: dict, screenshot_path: str | None = None) -> dict:
    steps_md = "\n".join(
        f"{i + 1}. {s}" for i, s in enumerate(bug.get("steps_to_reproduce", []))
    )
    screenshot_line = (
        f"\n\n**Evidence screenshot:** `{screenshot_path}`"
        if screenshot_path else ""
    )

    body = f"""## Bug report
*Auto-generated by Claude AI QA pipeline — {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}*

**Found in:** {bug.get('step', 'Unknown')}
**Severity:** `{bug.get('severity', 'medium').upper()}`

---

### Description
{bug.get('description', '')}

### Steps to reproduce
{steps_md}

### Expected behaviour
{bug.get('expected', '')}

### Actual behaviour
{bug.get('actual', '')}
{screenshot_line}

---
*This issue was automatically created by the AI QA pipeline. Please verify before acting.*"""

    severity = bug.get("severity", "medium")
    return {
        "title":  f"[{severity.upper()}] {bug['title']}",
        "body":   body,
        "labels": SEVERITY_LABELS.get(severity, ["bug"]),
    }


# ── Step 5: Push to GitHub (optional) ────────────────────────────────────────

def push_to_github(issue_payload: dict, repo: str, token: str) -> dict:
    import requests
    response = requests.post(
        f"https://api.github.com/repos/{repo}/issues",
        json=issue_payload,
        headers={
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
        }
    )
    return response.json()


# ── Main ──────────────────────────────────────────────────────────────────────

def run():
    # 1. Capture screenshots
    steps = capture_buggy_flow()

    # 2. Claude call 1: visual analysis
    print("\n🤖 Claude call 1 — visual analysis of screenshots...")
    analysis = analyze_flow(steps)
    print("\n" + "=" * 60)
    print("VISUAL ANALYSIS")
    print("=" * 60)
    print(analysis)

    # 3. Claude call 2: extract structured bugs
    print("\n🤖 Claude call 2 — extracting structured bug reports...")
    bugs = extract_bugs_as_json(analysis)

    if not bugs:
        print("✅ No bugs extracted. Either the flow was clean or JSON parsing failed.")
        return

    print(f"\n🐛 {len(bugs)} bug(s) extracted.")

    # 4. Format as GitHub Issues
    formatted = []
    for bug in bugs:
        screenshot = steps[0].get("path") if steps else None
        formatted.append(format_as_github_issue(bug, screenshot))

    # 5. Push to GitHub or save locally
    token = os.getenv("GITHUB_TOKEN")
    repo  = os.getenv("GITHUB_REPO")  # e.g. "your-username/your-repo"

    if token and repo:
        print(f"\n📤 Pushing {len(formatted)} issue(s) to GitHub → {repo}")
        for issue in formatted:
            result = push_to_github(issue, repo, token)
            if "html_url" in result:
                print(f"  ✅ Created: {result['html_url']}")
            else:
                print(f"  ❌ Failed: {result.get('message', 'Unknown error')}")
    else:
        print("\n💡 GITHUB_TOKEN / GITHUB_REPO not set — saving issues locally.")
        print("   To push to GitHub: export GITHUB_TOKEN=ghp_... GITHUB_REPO=owner/repo\n")

        out_path = SCREENSHOTS_DIR / "bug_reports.json"
        out_path.write_text(json.dumps(formatted, indent=2))
        print(f"💾 Saved to {out_path}\n")

        for i, issue in enumerate(formatted, 1):
            print(f"{'─' * 60}")
            print(f"ISSUE {i}: {issue['title']}")
            print(f"Labels: {issue['labels']}")
            print(f"{'─' * 60}")
            print(issue["body"])
            print()


if __name__ == "__main__":
    run()
