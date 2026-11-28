"""Capture app screenshots for the reports (needs the app running on localhost:8501 and playwright).
Run: streamlit run app.py   then   python scripts/screenshot_app.py R008
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
rid = sys.argv[1] if len(sys.argv) > 1 else "R008"
out = ROOT / "results" / "cp3"

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1300, "height": 3000})
    pg.goto("http://localhost:8501", wait_until="networkidle")
    pg.get_by_text("Use a sample").click()
    pg.wait_for_timeout(1500)
    pg.get_by_role("combobox").last.click()
    pg.keyboard.type(rid)
    pg.keyboard.press("Enter")
    pg.get_by_text("What to learn next").wait_for(timeout=180000)
    pg.wait_for_timeout(2500)
    pg.screenshot(path=str(out / f"app_{rid}_full.png"))
    b.close()
print("saved", out)
