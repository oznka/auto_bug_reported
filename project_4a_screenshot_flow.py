"""
Project 4A — Screenshot flow analyser
======================================
Automates a login → browse → add to cart → logout flow on SauceDemo.
Takes a screenshot at every step.
Sends each screenshot to Claude and asks: "does anything look broken?"
Prints a pass/fail report at the end.

Run:
    python project_4a_screenshot_flow.py
"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, Page
from utils.claude_vision import analyze_step

BASE_URL   = "https://www.saucedemo.com"
USERNAME   = "standard_user"
PASSWORD   = "secret_sauce"
SHOTS_DIR  = Path("screenshots/current")
SHOTS_DIR.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------------ #
#  Step helpers                                                        #
# ------------------------------------------------------------------ #

def screenshot(page: Page, name: str) -> Path:
    path = SHOTS_DIR / f"{name}.png"
    page.screenshot(path=str(path), full_page=True)
    print(f"  📸 {name}.png")
    return path

def step_login(page: Page) -> Path:
    page.goto(BASE_URL)
    page.fill("#user-name", USERNAME)
    page.fill("#password", PASSWORD)
    page.click("#login-button")
    page.wait_for_url("**/inventory.html")
    return screenshot(page, "01_logged_in_inventory")


def step_browse_product(page: Page) -> Path:
    page.click(".inventory_item:first-child .inventory_item_name")
    page.wait_for_selector(".inventory_details")
    return screenshot(page, "02_product_detail")


def step_add_to_cart(page: Page) -> Path:
    page.click("button[data-test^='add-to-cart']")
    return screenshot(page, "03_added_to_cart")


def step_open_cart(page: Page) -> Path:
    page.click(".shopping_cart_link")
    page.wait_for_url("**/cart.html")
    return screenshot(page, "04_cart_page")


def step_begin_checkout(page: Page) -> Path:
    page.click("#checkout")
    page.wait_for_url("**/checkout-step-one.html")
    page.fill("#first-name", "QA")
    page.fill("#last-name",  "Tester")
    page.fill("#postal-code", "EC1A 1BB")
    return screenshot(page, "05_checkout_details")


def step_checkout_overview(page: Page) -> Path:
    page.click("#continue")
    page.wait_for_url("**/checkout-step-two.html")
    return screenshot(page, "06_checkout_overview")


def step_logout(page: Page) -> Path:
    page.click("#react-burger-menu-btn")
    page.wait_for_timeout(1000)
    page.wait_for_selector("#logout_sidebar_link")
    return screenshot(page, "07_menu_open")
    # (we don't actually complete logout so the session stays for other projects)


STEPS = [
    ("login",             step_login,             "User logs in — inventory page should show product grid"),
    ("product detail",    step_browse_product,    "Product detail page — image, name, price, and Add to Cart button visible"),
    ("add to cart",       step_add_to_cart,       "Item added — cart badge should increment to 1"),
    ("cart page",         step_open_cart,         "Cart page — item listed with correct name and price"),
    ("checkout details",  step_begin_checkout,    "Checkout step 1 — form filled with name and postcode"),
    ("checkout overview", step_checkout_overview, "Checkout step 2 — order summary visible before placing"),
    ("logout menu",       step_logout,            "Side menu open — logout link visible"),
]


# ------------------------------------------------------------------ #
#  Main                                                                #
# ------------------------------------------------------------------ #

def run():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("Error: ANTHROPIC_API_KEY environment variable not set.")

    print("\n=== Project 4A: Screenshot flow analyser ===\n")
    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page    = browser.new_page(viewport={"width": 1280, "height": 800})

        for name, step_fn, context in STEPS:
            print(f"▶ {name}")
            image_path = step_fn(page)
            result     =  analyze_step(image_path, name, context)
            results.append(result)
            icon = "✅" if result["verdict"] == "PASS" else "❌"
            print(f"  {icon} {result['verdict']}: {result['detail']}\n")

        browser.close()

    # ---- Summary report ----
    passed = sum(1 for r in results if r["verdict"] == "PASS")
    failed = len(results) - passed
    print("=" * 50)
    print(f"RESULTS:  {passed} passed  |  {failed} failed  |  {len(results)} total")
    print("=" * 50)

    if failed:
        print("\nFailed steps:")
        for r in results:
            if r["verdict"] == "FAIL":
                print(f"  ✗ {r['step']}: {r['detail']}")

    return results


if __name__ == "__main__":
    run()
