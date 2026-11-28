"""Final Screenshot Capture Suite for Phase 5 Documentation.

Captures high-resolution 1920x1080 full-page screenshots of all 6 platform views
in both Dark Mode (Court Night) and Light Mode (Day Grand Slam).
"""

import asyncio
import os
from playwright.async_api import async_playwright

SCREENSHOT_DIR = "docs/final/screenshots"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

PAGES = [
    ("00_portal", "http://localhost:8501"),
    ("01_overview", "http://localhost:8501/Overview"),
    ("02_competition", "http://localhost:8501/Competition_Analytics"),
    ("03_venue", "http://localhost:8501/Venue_Analytics"),
    ("04_player", "http://localhost:8501/Player_Analytics"),
    ("05_ranking", "http://localhost:8501/Ranking_Analytics"),
]


async def capture_all():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()

        # 1. Dark Mode Suite
        print("=== Capturing Dark Mode Suite ===")
        for name, base_url in PAGES:
            target_url = f"{base_url}?theme=dark"
            print(f"Navigating to {name} (Dark)...")
            await page.goto(target_url, wait_until="networkidle", timeout=20000)
            await page.wait_for_timeout(3500)
            dest = os.path.join(SCREENSHOT_DIR, f"{name}_dark.png")
            await page.screenshot(path=dest, full_page=True)
            print(f"Saved: {dest}")

        # 2. Light Mode Suite
        print("\n=== Capturing Light Mode Suite ===")
        for name, base_url in PAGES:
            target_url = f"{base_url}?theme=light"
            print(f"Navigating to {name} (Light)...")
            await page.goto(target_url, wait_until="networkidle", timeout=20000)
            await page.wait_for_timeout(3500)
            dest = os.path.join(SCREENSHOT_DIR, f"{name}_light.png")
            await page.screenshot(path=dest, full_page=True)
            print(f"Saved: {dest}")

        await browser.close()
        print("\nAll final screenshots captured successfully!")


if __name__ == "__main__":
    asyncio.run(capture_all())
