"""Five visits to the live page, one after the other, each in a fresh browser: press both buttons and write down what the page says.
Then the width of every page on eleven screens.   python check_live.py [url]   needs: pip install playwright, and Chrome"""

import sys
import time

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else "https://shrug.edycu.dev"

with sync_playwright() as p:
    chrome = p.chromium.launch(channel="chrome")
    print(f"{URL}, {time.strftime('%Y-%m-%d %H:%M', time.gmtime())} UTC, Chrome {chrome.version}")
    for visit in range(1, 6):
        page = chrome.new_context().new_page()
        errors: list[str] = []
        page.on("console", lambda m, seen=errors: seen.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e, seen=errors: seen.append(str(e)))
        page.goto(URL)
        page.get_by_role("button", name="Run it alone").click()
        page.wait_for_selector(".where", timeout=60_000)
        alone = page.inner_text(".where")
        page.get_by_role("button", name="Run it after the other").click()
        page.wait_for_selector(".years", timeout=60_000)
        years, after, last = (
            page.inner_text(".years"),
            page.inner_text(".where"),
            page.inner_text(".terminal pre").splitlines()[-1],
        )
        print(
            f"visit {visit}: {alone} | {' '.join(years.split())} | {after} | {last} | errors: {len(errors)}"
        )
        page.context.close()
    page = chrome.new_page()
    for path in ("/", "/numbers", "/case/1"):
        wide = []
        for width in (320, 375, 390, 414, 768, 1024, 1100, 1280, 1440, 1920, 2560):
            page.set_viewport_size({"width": width, "height": 900})
            page.goto(URL + path)
            wide.append(page.evaluate("document.documentElement.scrollWidth - innerWidth"))
        print(f"{path}: sideways scroll on 320 to 2560 px: {wide}")
    chrome.close()
