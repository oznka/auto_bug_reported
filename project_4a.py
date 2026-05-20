"""
Project 4A — Screenshot flow with Claude vision analysis.

What this does:
  1. Launches a headless Chromium browser via Playwright
  2. Walks through a login → secure area → logout flow
  3. Takes a screenshot at every step
  4. Sends each screenshot to Claude and asks "does this look right?"
  5. Prints a full visual QA report at the end

Test site: https://the-internet.herokuapp.com
Credentials: admin / admin (this is a public test site — these are the real credentials)

Run:
  python project_4a.py
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
from claude_vision import analyze_step

SITE      = "https://the-internet.herokuapp.com"
SHOTS_DIR = Path("screenshots/4a")
SHOTS_DIR.mkdir(parents=True, exist_ok=True)


def shot(page, filename: str) -> Path:
    """Take a full-page screenshot and return its path."""
    path = SHOTS_DIR / filename
    page.screenshot(path=str(path), full_page=True)
    return path


def run():
    results: list[tuple[str, str, Path]] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page    = browser.new_page(viewport={"width": 1280, "height": 800})

        # ── Step 1: Login page loads ──────────────────────────────────────
        print("Step 1  Navigating to login page...")
        page.goto(f"{SITE}/login")
        page.wait_for_load_state("networkidle")
        path = shot(page, "01_login_page.png")
        results.append(("Login page loaded", path,
            "The login form should be visible with username and password fields "
            "and a login button. No error messages should be present."))

        # ── Step 2: Enter valid credentials ───────────────────────────────
        print("Step 2  Entering credentials...")
        page.fill("#username", "admin")
        page.fill("#password", "admin")
        path = shot(page, "02_credentials_entered.png")
        results.append(("Credentials entered", path,
            "Both username and password fields should be filled. "
            "The form should not have submitted yet."))

        # ── Step 3: Submit and expect success ─────────────────────────────
        print("Step 3  Submitting login form...")
        page.click("button[type='submit']")
        page.wait_for_load_state("networkidle")
        path = shot(page, "03_post_login.png")
        results.append(("After login submitted", path,
            "Should show a success flash message and a secure area page. "
            "No error message should be visible."))

        # ── Step 4: Trigger a failed login ────────────────────────────────
        print("Step 4  Testing failed login (wrong password)...")
        page.goto(f"{SITE}/login")
        page.fill("#username", "admin")
        page.fill("#password", "wrongpassword")
        page.click("button[type='submit']")
        page.wait_for_load_state("networkidle")
        path = shot(page, "04_failed_login.png")
        results.append(("Failed login attempt", path,
            "Should show a clear error message stating credentials are wrong. "
            "The user must NOT be logged in. The form should still be visible."))

        # ── Step 5: Logout ────────────────────────────────────────────────
        print("Step 5  Logging in again then logging out...")
        page.goto(f"{SITE}/login")
        page.fill("#username", "admin")
        page.fill("#password", "admin")
        page.click("button[type='submit']")
        page.wait_for_load_state("networkidle")
        page.click("a[href='/logout']")
        page.wait_for_load_state("networkidle")
        path = shot(page, "05_logged_out.png")
        results.append(("After logout", path,
            "Should redirect back to the login page with a logout confirmation "
            "message. The secure area must not be accessible."))

        browser.close()

    # ── Claude analysis ───────────────────────────────────────────────────
    print("\nSending screenshots to Claude for visual analysis...\n")
    print("=" * 60)
    print("VISUAL QA REPORT — Project 4A")
    print("=" * 60)

    issues_found = 0
    for step_name, screenshot_path, step_context in results:
        print(f"\n▶ {step_name}")
        print(f"  Screenshot: {screenshot_path.name}")
        analysis = analyze_step(screenshot_path, step_context)
        print(f"\n{analysis}")
        if "No" in analysis[:50] or "ISSUES" in analysis.upper():
            issues_found += 1
        print("-" * 60)

    print(f"\n✓ Flow complete — {len(results)} steps analysed")
    print(f"⚠ Potential issues flagged by Claude: {issues_found}")
    print(f"\nScreenshots saved to: {SHOTS_DIR.resolve()}")


if __name__ == "__main__":
    run()
