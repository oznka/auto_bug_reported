"""
Project 4A — Visual flow testing with Playwright + Claude vision.

What this script does:
  1. Automates a full user flow on saucedemo.com (a QA practice site)
  2. Takes a screenshot after every meaningful action
  3. Sends all screenshots to Claude with a QA analysis prompt
  4. Prints and saves Claude's findings

The flow: login → products page → add to cart → view cart → logout

Run:
    python 4a_visual_flow.py

Requirements:
    ANTHROPIC_API_KEY must be set as an environment variable.
    playwright install chromium   (run once to download the browser)
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
from claude_vision import analyze_flow

SCREENSHOTS_DIR = Path("screenshots/4a")
SITE = "https://www.saucedemo.com"


def run():
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    steps = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})

        # ── Step 1: Load login page ──────────────────────────────────────
        print("▶ Step 1: Loading login page...")
        page.goto(SITE)
        page.wait_for_load_state("networkidle")
        shot = page.screenshot(full_page=True)
        (SCREENSHOTS_DIR / "step1_login_page.png").write_bytes(shot)
        steps.append({"step": "Step 1: Login page loaded", "screenshot": shot})

        # ── Step 2: Enter credentials ────────────────────────────────────
        print("▶ Step 2: Entering credentials...")
        page.fill("#user-name", "standard_user")
        page.fill("#password", "secret_sauce")
        shot = page.screenshot(full_page=True)
        (SCREENSHOTS_DIR / "step2_credentials_filled.png").write_bytes(shot)
        steps.append({"step": "Step 2: Credentials entered", "screenshot": shot})

        # ── Step 3: Submit login ─────────────────────────────────────────
        print("▶ Step 3: Submitting login...")
        page.click("#login-button")
        page.wait_for_load_state("networkidle")
        shot = page.screenshot(full_page=True)
        (SCREENSHOTS_DIR / "step3_products_page.png").write_bytes(shot)
        steps.append({"step": "Step 3: Products page after login", "screenshot": shot})

        # ── Step 4: Add item to cart ─────────────────────────────────────
        print("▶ Step 4: Adding first item to cart...")
        page.locator(".btn_inventory").first.click()
        shot = page.screenshot(full_page=True)
        (SCREENSHOTS_DIR / "step4_item_added.png").write_bytes(shot)
        steps.append({"step": "Step 4: Item added — cart badge should show 1", "screenshot": shot})

        # ── Step 5: Open cart ────────────────────────────────────────────
        print("▶ Step 5: Opening cart...")
        page.click(".shopping_cart_link")
        page.wait_for_load_state("networkidle")
        shot = page.screenshot(full_page=True)
        (SCREENSHOTS_DIR / "step5_cart.png").write_bytes(shot)
        steps.append({"step": "Step 5: Cart page with one item", "screenshot": shot})

        # ── Step 6: Logout ───────────────────────────────────────────────
        print("▶ Step 6: Logging out via burger menu...")
        page.click("#react-burger-menu-btn")
        page.wait_for_selector("#logout_sidebar_link", state="visible")
        page.click("#logout_sidebar_link")
        page.wait_for_load_state("networkidle")
        shot = page.screenshot(full_page=True)
        (SCREENSHOTS_DIR / "step6_after_logout.png").write_bytes(shot)
        steps.append({"step": "Step 6: After logout — should return to login page", "screenshot": shot})

        browser.close()

    print(f"\n✅ Flow complete — {len(steps)} screenshots saved to {SCREENSHOTS_DIR}/")
    print("🤖 Sending to Claude for visual analysis...\n")

    analysis = analyze_flow(steps)

    print("=" * 60)
    print("CLAUDE VISUAL QA REPORT — 4A")
    print("=" * 60)
    print(analysis)

    report_path = SCREENSHOTS_DIR / "analysis_report.txt"
    report_path.write_text(analysis)
    print(f"\n📄 Full report saved to {report_path}")


if __name__ == "__main__":
    run()
