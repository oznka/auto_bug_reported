"""
Project 4B — Visual regression checker
========================================
Captures a BASELINE using standard_user (known good).
Captures CURRENT screenshots using visual_user (has deliberate visual bugs).
Sends both to Claude side-by-side for each step.
Claude describes exactly what changed — layout shifts, wrong images, etc.

This simulates the real workflow: baseline = last release, current = this PR.

Run:
    python project_4b_visual_regression.py
"""
import os
import sys
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, Page
from utils.claude_vision import compare_screenshots

BASE_URL      = "https://www.saucedemo.com"
PASSWORD      = "secret_sauce"
BASELINE_DIR  = Path("screenshots/baseline")
CURRENT_DIR   = Path("screenshots/current")
REPORTS_DIR   = Path("reports")

for d in [BASELINE_DIR, CURRENT_DIR, REPORTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)


# ------------------------------------------------------------------ #
#  Shared flow — same steps run for both users                        #
# ------------------------------------------------------------------ #

def run_flow(page: Page, username: str, output_dir: Path):
    """Navigate the key pages and screenshot each one."""
    shots = {}

    # Login
    page.goto(BASE_URL)
    page.fill("#user-name", username)
    page.fill("#password", PASSWORD)
    page.click("#login-button")
    page.wait_for_url("**/inventory.html")
    path = output_dir / "inventory.png"
    page.screenshot(path=str(path), full_page=True)
    shots["inventory"] = path
    print(f"    📸 inventory.png")

    # Product detail
    page.click(".inventory_item:first-child .inventory_item_name")
    page.wait_for_selector(".inventory_details")
    path = output_dir / "product_detail.png"
    page.screenshot(path=str(path), full_page=True)
    shots["product_detail"] = path
    print(f"    📸 product_detail.png")

    # Cart (add item first)
    page.go_back()
    page.wait_for_selector(".inventory_list")
    page.click(".inventory_item:first-child button")
    page.click(".shopping_cart_link")
    page.wait_for_url("**/cart.html")
    path = output_dir / "cart.png"
    page.screenshot(path=str(path), full_page=True)
    shots["cart"] = path
    print(f"    📸 cart.png")

    return shots


# ------------------------------------------------------------------ #
#  Main                                                                #
# ------------------------------------------------------------------ #

def run():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("Error: ANTHROPIC_API_KEY environment variable not set.")

    print("\n=== Project 4B: Visual regression checker ===\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # --- Capture baseline (standard_user = known good) ---
        print("▶ Capturing BASELINE (standard_user)...")
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        baseline_shots = run_flow(page, "standard_user", BASELINE_DIR)
        page.close()

        # --- Capture current (visual_user = has deliberate visual bugs) ---
        print("\n▶ Capturing CURRENT (visual_user — has known visual bugs)...")
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        current_shots = run_flow(page, "visual_user", CURRENT_DIR)
        page.close()

        browser.close()

    # --- Compare each step ---
    print("\n▶ Sending to Claude for comparison...\n")
    results = []

    for step_name in baseline_shots:
        baseline = baseline_shots[step_name]
        current  = current_shots.get(step_name)

        if not current or not current.exists():
            print(f"  ⚠️  {step_name}: current screenshot missing, skipping")
            continue

        print(f"  Comparing: {step_name}...")
        result = compare_screenshots(baseline, current, step_name)
        results.append(result)

        if result["changed"]:
            print(f"  ⚠️  CHANGED ({result['severity'].upper()}):")
            for change in result["changes"]:
                print(f"      • {change}")
        else:
            print(f"  ✅ No changes detected")
        print()

    # --- Summary ---
    changed_steps = [r for r in results if r["changed"]]
    major = [r for r in changed_steps if r["severity"] == "major"]

    print("=" * 50)
    print(f"VISUAL REGRESSION SUMMARY")
    print(f"  Steps compared : {len(results)}")
    print(f"  Changed        : {len(changed_steps)}")
    print(f"  Major changes  : {len(major)}")
    print("=" * 50)

    # --- Save JSON report for Project 4C ---
    report_path = REPORTS_DIR / "regression_report.json"
    with open(report_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\n📄 Full report saved to: {report_path}")
    print("   (This is the input for Project 4C — auto bug reporter)\n")

    return results


if __name__ == "__main__":
    run()
