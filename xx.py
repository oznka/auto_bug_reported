from playwright.sync_api import sync_playwright

def run():
    print("Starting Playwright...")
    with sync_playwright() as p:
        # If Chromium wasn't installed, this next line will crash with a clear error.
        browser = p.chromium.launch(headless=True) 
        
        page = browser.new_page()
        page.goto("https://example.com")
        
        print("✅ Success! Fetched page title:", page.title())
        browser.close()

if __name__ == "__main__":
    run()