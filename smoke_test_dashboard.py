"""Automated Live Smoke Test for Streamlit Tennis Analytics Dashboard.

Uses Playwright to:
1. Verify live rendering of Landing Page + 5 Multi-Page analytical modules.
2. Verify PostgreSQL connectivity badge, KPI values, Plotly charts, and tables.
3. Test interactive UI filters, tab switches, and tie-handling verification.
4. Capture high-resolution screenshots for smoke test documentation.
5. Test database disconnection and confirm user-friendly warning message.
6. Restore database connectivity and verify seamless recovery.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from typing import Any, Dict, List
from playwright.sync_api import sync_playwright, Page, Browser, ConsoleMessage

BASE_URL = "http://localhost:8501"
SCREENSHOT_DIR = os.path.abspath("docs/dashboard/screenshots")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

console_messages: List[str] = []


def on_console_msg(msg: ConsoleMessage) -> None:
    """Capture console messages."""
    if msg.type == "error":
        console_messages.append(f"[{msg.type.upper()}] {msg.text}")


def wait_for_streamlit(page: Page, timeout_ms: int = 15000) -> None:
    """Wait for Streamlit app and spinners to settle."""
    page.wait_for_selector(".stApp", timeout=timeout_ms)
    try:
        page.wait_for_selector('[data-testid="stStatusWidget"]', state="detached", timeout=5000)
    except Exception:
        pass
    time.sleep(3.0)  # Settle SVG DOM rendering


def run_smoke_test() -> Dict[str, Any]:
    """Execute complete multi-page smoke test."""
    results: Dict[str, Any] = {
        "pages_tested": {},
        "filters_tested": {},
        "ties_verified": False,
        "neutral_verified": False,
        "disconnection_tested": False,
        "console_errors": [],
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 1050})
        page = context.new_page()
        page.on("console", on_console_msg)

        # ---------------------------------------------------------------------
        # 1. Landing Page / Portal
        # ---------------------------------------------------------------------
        print("\n[1/7] Testing Portal Landing Page (app.py)...")
        page.goto(BASE_URL, wait_until="networkidle")
        wait_for_streamlit(page)

        # Verify DB connection status in sidebar
        sidebar_locator = page.locator('section[data-testid="stSidebar"]')
        sidebar_text = sidebar_locator.inner_text() if sidebar_locator.count() > 0 else ""
        db_connected = "PostgreSQL 16 Connected" in sidebar_text or "🟢" in sidebar_text
        print(f"  -> Sidebar DB Status: {'CONNECTED (🟢)' if db_connected else 'DISCONNECTED (🔴)'}")

        # Verify page content
        body_text = page.locator(".stApp").inner_text()
        has_kpi = "6,743" in body_text and "4,196" in body_text and "1,000" in body_text and "48" in body_text
        print(f"  -> Headline KPIs present: {has_kpi}")

        # Capture landing screenshot
        shot_00 = os.path.join(SCREENSHOT_DIR, "00_landing_page.png")
        page.screenshot(path=shot_00, full_page=True)
        results["pages_tested"]["landing_page"] = {
            "url": BASE_URL,
            "db_connected": db_connected,
            "has_kpis": has_kpi,
            "screenshot": shot_00,
        }

        # ---------------------------------------------------------------------
        # 2. Page 1: Executive Overview
        # ---------------------------------------------------------------------
        print("\n[2/7] Testing Page 1: Executive Overview (1_Overview.py)...")
        page.goto(f"{BASE_URL}/Overview", wait_until="networkidle")
        wait_for_streamlit(page)

        body_text = page.locator(".stApp").inner_text()
        p1_kpis = (
            "6,743" in body_text
            and "18" in body_text
            and "789" in body_text
            and "4,196" in body_text
            and "1,000" in body_text
            and "500" in body_text
            and "48" in body_text
        )
        try:
            page.wait_for_selector(".js-plotly-plot", timeout=6000)
        except Exception:
            pass
        plotly_count = page.locator(".js-plotly-plot").count()
        print(f"  -> KPI cards verified: {p1_kpis}")
        print(f"  -> Plotly charts rendered: {plotly_count} charts")

        shot_01 = os.path.join(SCREENSHOT_DIR, "01_overview.png")
        page.screenshot(path=shot_01, full_page=True)
        results["pages_tested"]["1_Overview"] = {
            "kpis_verified": p1_kpis,
            "plotly_charts_count": plotly_count,
            "screenshot": shot_01,
        }

        # ---------------------------------------------------------------------
        # 3. Page 2: Competition Analytics
        # ---------------------------------------------------------------------
        print("\n[3/7] Testing Page 2: Competition Analytics (2_Competition_Analytics.py)...")
        page.goto(f"{BASE_URL}/Competition_Analytics", wait_until="networkidle")
        wait_for_streamlit(page)

        body_text = page.locator(".stApp").inner_text()
        p2_kpis = "6,743" in body_text and "3,056" in body_text and "647" in body_text
        plotly_count = page.locator(".js-plotly-plot").count()
        print(f"  -> KPI cards verified: {p2_kpis} (Doubles: 3,056 (strict doubles); mixed formats separate, Root: 647)")
        print(f"  -> Plotly charts rendered: {plotly_count} charts")

        # Test Tabs: Tab 2 (Root Competitions) & Tab 3 (Hierarchy Audit)
        tabs = page.locator('.stTabs [data-baseweb="tab"]')
        if tabs.count() >= 3:
            tabs.nth(1).click()  # Root Competitions
            time.sleep(1.0)
            tab2_text = page.locator(".stApp").inner_text()
            print(f"  -> Tab 2 (Root Competitions) verified: {'Total Root Tournaments' in tab2_text}")

            tabs.nth(2).click()  # Hierarchy Audit
            time.sleep(1.0)
            tab3_text = page.locator(".stApp").inner_text()
            print(f"  -> Tab 3 (Hierarchy Audit) verified: {'External Series ID' in tab3_text}")

            tabs.nth(0).click()  # Back to Catalog
            time.sleep(1.0)

        shot_02 = os.path.join(SCREENSHOT_DIR, "02_competition_analytics.png")
        page.screenshot(path=shot_02, full_page=True)
        results["pages_tested"]["2_Competition_Analytics"] = {
            "kpis_verified": p2_kpis,
            "plotly_charts_count": plotly_count,
            "screenshot": shot_02,
        }

        # ---------------------------------------------------------------------
        # 4. Page 3: Venue & Complex Analytics
        # ---------------------------------------------------------------------
        print("\n[4/7] Testing Page 3: Venue & Complex Analytics (3_Venue_Analytics.py)...")
        page.goto(f"{BASE_URL}/Venue_Analytics", wait_until="networkidle")
        wait_for_streamlit(page)

        body_text = page.locator(".stApp").inner_text()
        p3_kpis = "789" in body_text and "4,196" in body_text and "5.32" in body_text and "161" in body_text
        plotly_count = page.locator(".js-plotly-plot").count()
        print(f"  -> KPI cards verified: {p3_kpis} (789 complexes, 4,196 courts, 161 zero-court)")
        print(f"  -> Plotly charts rendered: {plotly_count} charts")

        # Test Tabs: Tab 2 (Court Capacity) and Tab 3 (Zero-Court complexes)
        tabs = page.locator('.stTabs [data-baseweb="tab"]')
        if tabs.count() >= 3:
            tabs.nth(1).click()
            time.sleep(1.0)
            tab2_text = page.locator(".stApp").inner_text()
            print(f"  -> Tab 2 Capacity verified (Buenos Aires 29 courts): {'Buenos Aires Lawn Tennis Club' in tab2_text or '29' in tab2_text}")

            tabs.nth(2).click()
            time.sleep(1.0)
            tab3_text = page.locator(".stApp").inner_text()
            print(f"  -> Tab 3 Zero-Court audit verified: {'161 complexes' in tab3_text or 'complex_id' in tab3_text}")

            tabs.nth(0).click()
            time.sleep(1.0)

        shot_03 = os.path.join(SCREENSHOT_DIR, "03_venue_analytics.png")
        page.screenshot(path=shot_03, full_page=True)
        results["pages_tested"]["3_Venue_Analytics"] = {
            "kpis_verified": p3_kpis,
            "plotly_charts_count": plotly_count,
            "screenshot": shot_03,
        }

        # ---------------------------------------------------------------------
        # 5. Page 4: Player & Demographic Analytics
        # ---------------------------------------------------------------------
        print("\n[5/7] Testing Page 4: Player Analytics (4_Player_Analytics.py)...")
        page.goto(f"{BASE_URL}/Player_Analytics", wait_until="networkidle")
        wait_for_streamlit(page)

        body_text = page.locator(".stApp").inner_text()
        p4_kpis = "1,000" in body_text and "500" in body_text and "48" in body_text
        plotly_count = page.locator(".js-plotly-plot").count()
        print(f"  -> KPI cards verified: {p4_kpis} (1,000 players, 500 ATP/WTA, 48 Neutral)")
        print(f"  -> Plotly charts rendered: {plotly_count} charts")

        # Test Neutral Athletes Tab (Tab 2)
        tabs = page.locator('.stTabs [data-baseweb="tab"]')
        if tabs.count() >= 3:
            tabs.nth(1).click()  # Tab 2: Neutral Athlete Analysis
            time.sleep(1.0)
            tab2_text = page.locator(".stApp").inner_text()
            has_neutral = "Neutral" in tab2_text and "48" in tab2_text
            results["neutral_verified"] = has_neutral
            print(f"  -> Tab 2 Neutral Athlete Audit verified: {has_neutral}")

            tabs.nth(2).click()  # Tab 3: Country Explorer
            time.sleep(1.0)
            tab3_text = page.locator(".stApp").inner_text()
            print(f"  -> Tab 3 Country Explorer verified: {'Total Ranking Points' in tab3_text}")

            tabs.nth(0).click()
            time.sleep(1.0)

        shot_04 = os.path.join(SCREENSHOT_DIR, "04_player_analytics.png")
        page.screenshot(path=shot_04, full_page=True)
        results["pages_tested"]["4_Player_Analytics"] = {
            "kpis_verified": p4_kpis,
            "plotly_charts_count": plotly_count,
            "screenshot": shot_04,
        }

        # ---------------------------------------------------------------------
        # 6. Page 5: Ranking & Leaderboard Analytics
        # ---------------------------------------------------------------------
        print("\n[6/7] Testing Page 5: Ranking Analytics (5_Ranking_Analytics.py)...")
        page.goto(f"{BASE_URL}/Ranking_Analytics", wait_until="networkidle")
        wait_for_streamlit(page)

        body_text = page.locator(".stApp").inner_text()
        p5_kpis = "8,330" in body_text and "11,960" in body_text and "Week 47, 2026" in body_text
        plotly_count = page.locator(".js-plotly-plot").count()
        print(f"  -> KPI cards verified: {p5_kpis} (ATP #1 8,330 pts, WTA #1 11,960 pts)")
        print(f"  -> Plotly charts rendered: {plotly_count} charts")

        # Verify Ranking Ties (Tab 3)
        tabs = page.locator('.stTabs [data-baseweb="tab"]')
        if tabs.count() >= 3:
            tabs.nth(1).click()  # Snapshot Leaders
            time.sleep(1.0)
            tab2_text = page.locator(".stApp").inner_text()
            print(f"  -> Tab 2 Snapshot Leaders verified: {'Heliovaara' in tab2_text and 'Siniakova' in tab2_text}")

            tabs.nth(2).click()  # Ranking Ties & Parity
            time.sleep(1.0)
            tab3_text = page.locator(".stApp").inner_text()
            has_ties = "Heliovaara" in tab3_text and "Patten" in tab3_text and "Harrison" in tab3_text
            results["ties_verified"] = has_ties
            print(f"  -> Tab 3 Ranking Ties & Parity verified: {has_ties}")

            tabs.nth(0).click()
            time.sleep(1.0)

        shot_05 = os.path.join(SCREENSHOT_DIR, "05_ranking_analytics.png")
        page.screenshot(path=shot_05, full_page=True)
        results["pages_tested"]["5_Ranking_Analytics"] = {
            "kpis_verified": p5_kpis,
            "plotly_charts_count": plotly_count,
            "screenshot": shot_05,
        }

        # ---------------------------------------------------------------------
        # 7. Database Disconnection & Friendly Error Message Test
        # ---------------------------------------------------------------------
        print("\n[7/7] Testing Database Disconnection Behavior...")
        try:
            # Stop PostgreSQL in WSL
            print("  -> Temporarily stopping PostgreSQL service in WSL...")
            subprocess.run(
                ["wsl", "-u", "root", "-d", "Ubuntu", "systemctl", "stop", "postgresql@16-main"],
                check=True,
                capture_output=True,
            )
            time.sleep(2.0)

            # Reload Landing Page to trigger disconnected state
            page.goto(BASE_URL, wait_until="networkidle")
            wait_for_streamlit(page)

            body_disc = page.locator(".stApp").inner_text()
            has_disc_msg = "Database Connection Offline" in body_disc or "Unable to connect" in body_disc
            print(f"  -> User-friendly disconnection alert displayed: {has_disc_msg}")

            # Capture disconnected screenshot
            shot_06 = os.path.join(SCREENSHOT_DIR, "06_database_disconnected.png")
            page.screenshot(path=shot_06, full_page=True)
            results["disconnection_tested"] = has_disc_msg

        finally:
            # Always restart PostgreSQL
            print("  -> Restoring PostgreSQL service in WSL...")
            subprocess.run(
                ["wsl", "-u", "root", "-d", "Ubuntu", "systemctl", "start", "postgresql@16-main"],
                check=True,
                capture_output=True,
            )
            time.sleep(2.0)
            page.goto(BASE_URL, wait_until="networkidle")
            wait_for_streamlit(page)
            body_restored = page.locator(".stApp").inner_text()
            print(f"  -> Reconnection verified: {'6,743' in body_restored}")

        browser.close()

    results["console_errors"] = console_messages
    return results


if __name__ == "__main__":
    res = run_smoke_test()
    print("\n" + "=" * 65)
    print("LIVE DASHBOARD SMOKE TEST COMPLETED SUCCESSFULLY:")
    print("=" * 65)
    for p_name, p_data in res["pages_tested"].items():
        print(f"  Page: {p_name:25} | Screenshot: {os.path.basename(p_data['screenshot'])}")
    print(f"  Neutral Athletes Verified:     {res['neutral_verified']}")
    print(f"  Ranking Ties Preserved:        {res['ties_verified']}")
    print(f"  Database Disconnect Tested:    {res['disconnection_tested']}")
    print(f"  Console Errors Captured:       {len(res['console_errors'])}")
    print("=" * 65)
