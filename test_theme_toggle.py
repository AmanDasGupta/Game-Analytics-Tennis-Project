import asyncio
import os
from playwright.async_api import async_playwright

SCREENSHOT_DIR = "docs/dashboard/screenshots/theme_modes"
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()

        print("1. Opening landing page in initial Dark Mode...")
        await page.goto("http://localhost:8501", wait_until="networkidle", timeout=15000)
        await page.wait_for_timeout(3000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "00_dark_portal.png"), full_page=True)
        print("Captured: 00_dark_portal.png")

        print("2. Clicking '☀️ Light Mode' in sidebar...")
        light_radio = page.locator("label:has-text('Light Mode')")
        await light_radio.click()
        await page.wait_for_timeout(4000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "00_light_portal.png"), full_page=True)
        print("Captured: 00_light_portal.png")

        print("3. Navigating to Overview in Light Mode via sidebar...")
        overview_link = page.locator("a[data-testid='stSidebarNavLink']:has-text('Overview')")
        if await overview_link.count() > 0:
            await overview_link.click()
        else:
            await page.goto("http://localhost:8501/Overview?theme=light", wait_until="networkidle")
        await page.wait_for_timeout(4000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "01_light_overview.png"), full_page=True)
        print("Captured: 01_light_overview.png")

        print("4. Navigating to Ranking Analytics in Light Mode via sidebar...")
        ranking_link = page.locator("a[data-testid='stSidebarNavLink']:has-text('Ranking Analytics')")
        if await ranking_link.count() > 0:
            await ranking_link.click()
        else:
            await page.goto("http://localhost:8501/Ranking_Analytics?theme=light", wait_until="networkidle")
        await page.wait_for_timeout(4000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "05_light_ranking.png"), full_page=True)
        print("Captured: 05_light_ranking.png")

        print("5. Switching back to '🌙 Dark Mode' in sidebar...")
        dark_radio = page.locator("label:has-text('Dark Mode')")
        await dark_radio.click()
        await page.wait_for_timeout(4000)
        await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "05_dark_ranking_restored.png"), full_page=True)
        print("Captured: 05_dark_ranking_restored.png")

        await browser.close()
        print("Theme mode toggle test completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
