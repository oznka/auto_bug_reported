# Phase 4 — Headless Browser Testing with Playwright + Claude Vision

Three projects that build on each other into a complete visual QA pipeline.

---

## Setup

```bash
pip install -r requirements.txt
playwright install chromium

export ANTHROPIC_API_KEY=your_key_here
```

---

## The test site: SauceDemo

URL: https://www.saucedemo.com

SauceDemo is built specifically for test automation practice.
It has special users that trigger different failure modes:

| Username           | Behaviour                                      |
|--------------------|------------------------------------------------|
| standard_user      | Everything works — this is your baseline       |
| visual_user        | Has deliberate visual bugs (wrong images, etc) |
| locked_out_user    | Cannot log in — account locked                 |
| problem_user       | Broken functionality throughout                |
| performance_glitch_user | Slow responses                            |

Password for all users: `secret_sauce`

---

## Project 4A — Screenshot flow analyser

Automates: login → product → cart → checkout → menu
Screenshots every step, sends each to Claude:
  "Does anything look broken at this step?"

```bash
python project_4a_screenshot_flow.py
```

What you learn:
- How Playwright navigates pages and takes screenshots
- How to send an image to Claude's vision API in Python
- How to structure a pass/fail verdict from a Claude response

---

## Project 4B — Visual regression checker

Captures baseline screenshots with standard_user (known good).
Captures current screenshots with visual_user (has real visual bugs).
Sends both to Claude for each step:
  "What changed between these two screenshots?"

```bash
python project_4b_visual_regression.py
```

What you learn:
- The baseline/current pattern used in real visual regression CI
- How to send two images in one Claude request for comparison
- How to save structured regression results as JSON for downstream use

Output: reports/regression_report.json

---

## Project 4C — Auto bug reporter

Reads reports/regression_report.json from Project 4B.
For every regression found, formats a GitHub Issue and
either prints it (dry run) or pushes it to your repo.

```bash
# Dry run — just prints the issue payloads
python project_4c_bug_reporter.py

# Real push to GitHub
export GITHUB_TOKEN=ghp_yourtoken
export GITHUB_REPO=yourname/yourrepo
python project_4c_bug_reporter.py
```

What you learn:
- How to format structured data as a GitHub Issue
- How to call the GitHub API with Python's urllib (no extra dependencies)
- How to build an end-to-end pipeline: browser → vision AI → issue tracker

---

## Full pipeline (run in order)

```bash
# Step 1: Capture and analyse single-user flow
python project_4a_screenshot_flow.py

# Step 2: Capture baseline vs current, compare with Claude
python project_4b_visual_regression.py

# Step 3: Auto-report any regressions as GitHub Issues
python project_4c_bug_reporter.py
```

---

## Project structure

```
qa_phase4/
├── project_4a_screenshot_flow.py
├── project_4b_visual_regression.py
├── project_4c_bug_reporter.py
├── utils/
│   ├── claude_vision.py       # Shared: analyze_step() and compare_screenshots()
│   └── github_reporter.py     # Shared: format_issue() and push_to_github()
├── screenshots/
│   ├── baseline/              # standard_user screenshots (Project 4B)
│   └── current/               # visual_user screenshots (4A + 4B)
├── reports/
│   ├── regression_report.json # Output of 4B, input of 4C
│   └── issues_created.json    # Log of issues pushed in 4C
└── requirements.txt
```

---

## What to try after completing the three projects

1. Swap visual_user for problem_user and see what Claude notices
2. Run 4A against locked_out_user — what does Claude say about the error screen?
3. Add a fourth step to 4A (checkout confirmation page)
4. Extend 4C to post to a Slack channel instead of GitHub
