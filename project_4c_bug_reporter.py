"""
Project 4C — Auto bug reporter
================================
Reads the regression_report.json produced by Project 4B.
For every step where Claude detected changes:
  - Formats a GitHub Issue (title, body, labels, screenshot references)
  - Either pushes it to GitHub (if token configured) or prints the dry-run payload

This is the last piece of the Phase 4 pipeline:
    Playwright captures → Claude analyses → GitHub Issue created

Prerequisites:
  - Run project_4b_visual_regression.py first (generates reports/regression_report.json)
  - Set GITHUB_TOKEN and GITHUB_REPO env vars to push real issues
    (without them, the script runs in dry-run mode and prints the payloads)

Run:
    python project_4c_bug_reporter.py

With GitHub push:
    GITHUB_TOKEN=ghp_xxx GITHUB_REPO=yourname/yourrepo python project_4c_bug_reporter.py
"""
import os
import json
from pathlib import Path
from utils.github_reporter import format_issue, push_to_github

REPORT_PATH = Path("reports/regression_report.json")


def run():
    if not REPORT_PATH.exists():
        print("❌ No regression report found.")
        print("   Run project_4b_visual_regression.py first.\n")
        return

    with open(REPORT_PATH) as f:
        results = json.load(f)

    regressions = [r for r in results if r.get("changed")]

    if not regressions:
        print("✅ No regressions found in report — nothing to report.\n")
        return

    github_token = os.environ.get("GITHUB_TOKEN")
    github_repo  = os.environ.get("GITHUB_REPO")
    dry_run      = not (github_token and github_repo)

    print("\n=== Project 4C: Auto bug reporter ===\n")
    print(f"Found {len(regressions)} regression(s) to report.")
    if dry_run:
        print("ℹ️  DRY RUN — set GITHUB_TOKEN and GITHUB_REPO to push real issues.\n")
    else:
        print(f"🚀 Pushing to GitHub repo: {github_repo}\n")

    created = []

    for result in regressions:
        step     = result["step"]
        severity = result["severity"]
        print(f"▶ {step}  [{severity.upper()}]")

        payload = format_issue(result)

        if dry_run:
            # ---- Print what would be sent ----
            print(f"\n  {'─'*46}")
            print(f"  TITLE:  {payload['title']}")
            print(f"  LABELS: {', '.join(payload['labels'])}")
            print(f"\n  BODY PREVIEW (first 400 chars):")
            print("  " + payload["body"][:400].replace("\n", "\n  "))
            print(f"  {'─'*46}\n")
            created.append({"step": step, "dry_run": True, "title": payload["title"]})

        else:
            # ---- Push to GitHub ----
            try:
                result_info = push_to_github(payload, github_repo, github_token)
                print(f"  ✅ Issue #{result_info['number']} created: {result_info['url']}\n")
                created.append({
                    "step": step,
                    "dry_run": False,
                    "issue_number": result_info["number"],
                    "url": result_info["url"],
                })
            except RuntimeError as e:
                print(f"  ❌ Failed to create issue: {e}\n")

    print("=" * 50)
    print(f"REPORT:  {len(created)} issue(s) {'formatted' if dry_run else 'created'}")
    print("=" * 50)

    # Save created issues log
    log_path = Path("reports/issues_created.json")
    with open(log_path, "w") as f:
        json.dump(created, f, indent=2)
    print(f"\n📄 Issues log saved to: {log_path}\n")


if __name__ == "__main__":
    run()
