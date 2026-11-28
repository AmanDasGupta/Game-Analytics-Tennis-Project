from playwright.sync_api import sync_playwright
import time
import os

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    
    # 1. Ranking table scrolled
    page.goto("http://localhost:8501/Ranking_Analytics", wait_until="networkidle")
    time.sleep(3.5)
    page.locator('[data-testid="stDataFrame"]').first.scroll_into_view_if_needed()
    time.sleep(1.0)
    page.screenshot(path="docs/dashboard/screenshots/refinement/table_ranking_scrolled.png")
    
    # 2. Competition table scrolled
    page.goto("http://localhost:8501/Competition_Analytics", wait_until="networkidle")
    time.sleep(3.5)
    page.locator('[data-testid="stDataFrame"]').first.scroll_into_view_if_needed()
    time.sleep(1.0)
    page.screenshot(path="docs/dashboard/screenshots/refinement/table_competition_scrolled.png")
    
    browser.close()
print("Scrolled table screenshots taken!")
