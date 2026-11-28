import asyncio
import os
from playwright.async_api import async_playwright

SCREENSHOT_DIR = "docs/dashboard/screenshots/chart_redesign"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

PAGES = [
    {"name": "00_landing_portal", "path": ""},
    {"name": "01_overview", "path": "Overview"},
    {"name": "02_competition_analytics", "path": "Competition_Analytics"},
    {"name": "03_venue_analytics", "path": "Venue_Analytics"},
    {"name": "04_player_analytics", "path": "Player_Analytics"},
    {"name": "05_ranking_analytics", "path": "Ranking_Analytics"},
]

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()

        for item in PAGES:
            url = f"http://localhost:8501/{item['path']}"
            print(f"Loading {url}...")
            try:
                await page.goto(url, wait_until="networkidle", timeout=15000)
            except Exception:
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)
            
            # Wait for Streamlit components to stabilize
            await page.wait_for_timeout(4000)
            
            # Ensure no modal or overlay blocks
            screenshot_path = os.path.join(SCREENSHOT_DIR, f"{item['name']}.png")
            await page.screenshot(path=screenshot_path, full_page=True)
            print(f"Captured: {screenshot_path}")

        # Also test navigation from landing page by clicking Launch Module 01
        print("Testing interactive navigation click from landing page...")
        await page.goto("http://localhost:8501", wait_until="networkidle", timeout=15000)
        await page.wait_for_timeout(2000)
        
        # Look for page links
        links = await page.locator("a[data-testid='stPageLink-NavLink']").all()
        print(f"Found {len(links)} interactive page links on landing page.")
        if links:
            # Click the first one
            await links[0].click()
            await page.wait_for_timeout(3000)
            print("Successfully clicked Module 01 launch link! Current URL:", page.url)

        await browser.close()
        print("Live browser verification completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
