"""Test database disconnection and graceful recovery in Streamlit UI."""

import os
import subprocess
import time
from playwright.sync_api import sync_playwright

BASE_URL = "http://localhost:8501"
SCREENSHOT_PATH = os.path.abspath("docs/dashboard/screenshots/06_database_disconnected.png")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 1000})

    try:
        print("Stopping PostgreSQL in WSL...")
        subprocess.run(["wsl", "-u", "root", "-d", "Ubuntu", "systemctl", "stop", "postgresql@16-main"], check=True)
        time.sleep(2)

        print("Navigating to dashboard with database down...")
        page.goto(BASE_URL, wait_until="networkidle")
        time.sleep(7)  # Allow 5s psycopg connection timeout to trigger Streamlit error branch

        text = page.locator(".stApp").inner_text()
        print("Page text snippet when DB down:\n", text[:400])

        has_error = "Database Connection Offline" in text or "Database Disconnected" in text
        print("User-friendly error detected:", has_error)

        page.screenshot(path=SCREENSHOT_PATH, full_page=True)
        print("Saved screenshot to:", SCREENSHOT_PATH)

    finally:
        print("Restarting PostgreSQL in WSL...")
        subprocess.run(["wsl", "-u", "root", "-d", "Ubuntu", "systemctl", "start", "postgresql@16-main"], check=True)
        time.sleep(3)
        page.goto(BASE_URL, wait_until="networkidle")
        time.sleep(4)
        restored_text = page.locator(".stApp").inner_text()
        print("Page text snippet when restored:\n", restored_text[:200])
        print("Reconnection verified:", "PostgreSQL 16 Connected" in restored_text or "6,743" in restored_text)
        browser.close()
