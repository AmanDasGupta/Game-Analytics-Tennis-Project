"""Capture High-Resolution Visual Refinement Screenshots for Tennis Intelligence Platform.

Captures screenshots at:
- 1920 x 1080 (Primary Desktop Target)
- 1440 x 900 (Laptop Standard Target)
- 1366 x 768 (Compact Desktop / Responsive Target)
"""

from __future__ import annotations

import os
import sys
import time
from playwright.sync_api import sync_playwright

BASE_URL = "http://localhost:8501"
OUTPUT_DIR = os.path.abspath("docs/dashboard/screenshots/refinement")
os.makedirs(OUTPUT_DIR, exist_ok=True)

PAGES = [
    ("", "00_landing_page.png", "Landing Page / Portal"),
    ("Overview", "01_overview.png", "Executive Overview"),
    ("Competition_Analytics", "02_competition_analytics.png", "Competition Analytics"),
    ("Venue_Analytics", "03_venue_analytics.png", "Venue & Complex Analytics"),
    ("Player_Analytics", "04_player_analytics.png", "Player & Demographic Analytics"),
    ("Ranking_Analytics", "05_ranking_analytics.png", "Ranking & Leaderboard Analytics"),
]


def wait_for_ready(page, timeout_sec: float = 4.0):
    page.wait_for_selector(".stApp", timeout=20000)
    try:
        page.wait_for_selector('[data-testid="stStatusWidget"]', state="detached", timeout=8000)
    except Exception:
        pass
    time.sleep(timeout_sec)


def main():
    print(f"Starting High-Resolution Refinement Screenshot Capture...")
    print(f"Output directory: {OUTPUT_DIR}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # -------------------------------------------------------------
        # 1. Primary Target: 1920 x 1080
        # -------------------------------------------------------------
        print("\n--- Capturing 1920 x 1080 Screenshots ---")
        context_1080 = browser.new_context(viewport={"width": 1920, "height": 1080})
        page = context_1080.new_page()

        for slug, filename, title in PAGES:
            url = f"{BASE_URL}/{slug}" if slug else BASE_URL
            print(f"Navigating to {title} ({url})...")
            page.goto(url, wait_until="networkidle")
            wait_for_ready(page, timeout_sec=3.5)

            out_path = os.path.join(OUTPUT_DIR, filename)
            page.screenshot(path=out_path, full_page=True)
            print(f"  [SAVED] {out_path} ({os.path.getsize(out_path):,} bytes)")

        # -------------------------------------------------------------
        # 2. Responsive Target: 1366 x 768
        # -------------------------------------------------------------
        print("\n--- Capturing 1366 x 768 Responsive Screenshots ---")
        context_768 = browser.new_context(viewport={"width": 1366, "height": 768})
        page_768 = context_768.new_page()

        page_768.goto(f"{BASE_URL}/Overview", wait_until="networkidle")
        wait_for_ready(page_768, timeout_sec=3.0)
        resp_overview = os.path.join(OUTPUT_DIR, "responsive_1366x768_overview.png")
        page_768.screenshot(path=resp_overview, full_page=True)
        print(f"  [SAVED] {resp_overview}")

        page_768.goto(f"{BASE_URL}/Ranking_Analytics", wait_until="networkidle")
        wait_for_ready(page_768, timeout_sec=3.0)
        resp_ranking = os.path.join(OUTPUT_DIR, "responsive_1366x768_ranking.png")
        page_768.screenshot(path=resp_ranking, full_page=True)
        print(f"  [SAVED] {resp_ranking}")

        # -------------------------------------------------------------
        # 3. Responsive Target: 1440 x 900
        # -------------------------------------------------------------
        print("\n--- Capturing 1440 x 900 Standard Laptop Screenshots ---")
        context_900 = browser.new_context(viewport={"width": 1440, "height": 900})
        page_900 = context_900.new_page()

        page_900.goto(f"{BASE_URL}/Competition_Analytics", wait_until="networkidle")
        wait_for_ready(page_900, timeout_sec=3.0)
        resp_comp = os.path.join(OUTPUT_DIR, "responsive_1440x900_competition.png")
        page_900.screenshot(path=resp_comp, full_page=True)
        print(f"  [SAVED] {resp_comp}")

        browser.close()

    print("\nRefinement screenshots captured successfully!")


if __name__ == "__main__":
    main()
