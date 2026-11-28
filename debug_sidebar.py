import asyncio
from playwright.async_api import async_playwright

async def inspect():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        page = await b.new_page()
        await page.goto("http://localhost:8501", wait_until="networkidle")
        await page.wait_for_timeout(4000)
        print("URL:", page.url)
        print("Title:", await page.title())
        sidebar = await page.locator("section[data-testid='stSidebar']").all()
        print("Sidebar count:", len(sidebar))
        if sidebar:
            print("Sidebar text:", repr(await sidebar[0].inner_text()))
        else:
            # check if sidebar is collapsed button
            collapsed = await page.locator("button[data-testid='stSidebarCollapseButton']").all()
            print("Collapsed button count:", len(collapsed))
        # Check any text containing TENNIS INTELLIGENCE
        ti = await page.locator("text=TENNIS INTELLIGENCE").all()
        print("TENNIS INTELLIGENCE matches:", len(ti))
        await b.close()

if __name__ == "__main__":
    asyncio.run(inspect())
