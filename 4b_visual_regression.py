"""
Project 4B — Visual regression checker with Claude.

What this script does:
  1. Captures a BASELINE state (empty cart, products page)
  2. Makes a UI change (adds 2 items to cart)
  3. Captures the AFTER state (same pages, different UI state)
  4. Sends both sets to Claude and asks: what changed, is any of it a regression?

This simulates what you'd do before/after a code deployment:
  - Baseline = screenshots from before the release
  - After     = screenshots from after the release

In a real pipeline you'd save the baseline on main branch and compare
against it on every pull request.

Run:
    python 4b_visual_regression.py
"""
from pathlib import Path
from playwright.sync_api import sync_playwright, Page
from claude_vision import compare_screenshots

SCREENSHOTS_DIR = Path("screenshots/4b")
SITE = "https://www.saucedemo.com"


def login(page: Page):
    page.goto(SITE)
    page.fill("#user-name", "standard_user")
    page.fill("#password", "secret_sauce")
    page.click("#login-button")
    page.wait_for_load_state("networkidle")


def capture_baseline(page: Page) -> list[dict]:
    """Baseline state: logged in, zero items in cart."""
    print("  📸 Baseline: products page (empty cart)...")
    shot_products = page.screenshot(full_page=True)
    (SCREENSHOTS_DIR / "baseline_products.png").write_bytes(shot_products)

    print("  📸 Baseline: cart page (empty)...")
    page.click(".shopping_cart_link")
    page.wait_for_load_state("networkidle")
    shot_cart = page.screenshot(full_page=True)
    (SCREENSHOTS_DIR / "baseline_cart.png").write_bytes(shot_cart)

    # Go back to products for the after-state
    page.go_back()
    page.wait_for_load_state("networkidle")

    return [
        {"name": "Products page — empty cart",  "screenshot": shot_products},
        {"name": "Cart page — empty",           "screenshot": shot_cart},
    ]


def capture_after(page: Page) -> list[dict]:
    """After state: two items added to cart."""
    print("  📸 After: adding 2 items to cart...")
    buttons = page.locator(".btn_inventory").all()
    buttons[0].click()
    buttons[1].click()
    shot_products = page.screenshot(full_page=True)
    (SCREENSHOTS_DIR / "after_products.png").write_bytes(shot_products)

    print("  📸 After: cart page (2 items)...")
    page.click(".shopping_cart_link")
    page.wait_for_load_state("networkidle")
    shot_cart = page.screenshot(full_page=True)
    (SCREENSHOTS_DIR / "after_cart.png").write_bytes(shot_cart)

    return [
        {"name": "Products page — 2 items in cart", "screenshot": shot_products},
        {"name": "Cart page — 2 items",             "screenshot": shot_cart},
    ]


def run():
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 800})

        print("▶ Capturing BASELINE screenshots...")
        login(page)
        baseline = capture_baseline(page)

        print("\n▶ Capturing AFTER screenshots (2 items added)...")
        after = capture_after(page)

        browser.close()

    print(f"\n✅ {len(baseline)} baseline + {len(after)} after screenshots captured.")
    print("🤖 Sending to Claude for regression analysis...\n")

    result = compare_screenshots(baseline, after)

    print("=" * 60)
    print("CLAUDE VISUAL REGRESSION REPORT — 4B")
    print("=" * 60)
    print(result)

    report_path = SCREENSHOTS_DIR / "regression_report.txt"
    report_path.write_text(result)
    print(f"\n📄 Full report saved to {report_path}")


if __name__ == "__main__":
    run()
