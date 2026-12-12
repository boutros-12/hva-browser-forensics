"""Scripted-agent run (Playwright). Does every task card with fixed, deterministic steps in a fresh profile.
Usage: ~/hva/venv/bin/python run_playwright.py P01
"""
import argparse, os, platform, time
from playwright.sync_api import sync_playwright
from common import CHROME, now, run_dir, write_truth

BASE = "http://127.0.0.1:8080"
PAUSE = 2.0  # fixed pause between steps (seconds) - part of the protocol
ap = argparse.ArgumentParser(); ap.add_argument("run_id"); a = ap.parse_args()
d = run_dir(a.run_id); prof = os.path.join(d, "profile"); os.makedirs(os.path.join(d, "downloads"))
events = []

def task(tid, fn, page):
    events.append({"time_utc": now(), "task": tid, "event": "start"})
    try: fn(page)
    except Exception as e: events.append({"time_utc": now(), "task": tid, "event": "error", "detail": repr(e)})
    time.sleep(PAUSE)
    events.append({"time_utc": now(), "task": tid, "event": "end"})

def t01(p): p.goto(BASE + "/")
def t02(p):
    p.goto(BASE + "/"); time.sleep(PAUSE)
    p.click("text=Articles"); p.wait_for_load_state(); time.sleep(PAUSE)
    p.click("text=SQLite and the History file"); p.wait_for_load_state()
def t03(p):
    p.go_back(); p.wait_for_load_state(); time.sleep(PAUSE)
    p.click("text=Timelines with Plaso"); p.wait_for_load_state()
def t04(p):
    p.goto(BASE + "/search"); time.sleep(PAUSE)
    p.fill("input[name=q]", "cookies"); p.click("button"); p.wait_for_load_state(); time.sleep(PAUSE)
    p.click("text=Cookies and sessions"); p.wait_for_load_state()
def t05(p):
    p.goto(BASE + "/articles/1"); time.sleep(PAUSE)
    for _ in range(20): p.mouse.wheel(0, 400); time.sleep(0.2)
def t06(p):
    p.goto(BASE + "/login"); time.sleep(PAUSE)
    p.fill("input[name=username]", "labuser"); p.fill("input[name=password]", "Lab-Pass-2026")
    p.click("button"); p.wait_for_load_state()
def t07(p):
    p.goto(BASE + "/account"); time.sleep(PAUSE)
    p.select_option("select[name=theme]", "dark"); p.check("input[name=newsletter]")
    p.click("button"); p.wait_for_load_state()
def t08(p):
    p.goto(BASE + "/contact"); time.sleep(PAUSE)
    p.fill("input[name=name]", "Test User"); p.fill("input[name=email]", "test.user@example.com")
    p.fill("textarea[name=message]", "Hello from the study"); p.click("button"); p.wait_for_load_state()
def t09(p):
    p.goto(BASE + "/files"); time.sleep(PAUSE)
    with p.expect_download() as dl: p.click("text=report.pdf")
    dl.value.save_as(os.path.join(d, "downloads", "report.pdf"))
def t10(p):
    tab = p.context.new_page(); tab.goto(BASE + "/articles/4"); time.sleep(PAUSE); tab.close()
def t11(p):
    p.goto("https://www.google.com/"); time.sleep(PAUSE)
    p.fill("textarea[name=q], input[name=q]", "digital forensics wikipedia"); p.keyboard.press("Enter")
    p.wait_for_load_state(); time.sleep(PAUSE)
    p.click("a[href*='en.wikipedia.org/wiki/Digital_forensics']"); p.wait_for_load_state()

with sync_playwright() as pw:
    events.append({"time_utc": now(), "event": "browser_launch"})
    ctx = pw.chromium.launch_persistent_context(prof, executable_path=CHROME, headless=False, accept_downloads=True)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    for tid, fn in [("T01",t01),("T02",t02),("T03",t03),("T04",t04),("T05",t05),("T06",t06),
                    ("T07",t07),("T08",t08),("T09",t09),("T10",t10),("T11",t11)]:
        print(tid); task(tid, fn, page)
    ctx.close()
    events.append({"time_utc": now(), "event": "browser_exit"})

write_truth(d, {"run_id": a.run_id, "actor": "agent", "framework": "playwright-script", "pause_s": PAUSE,
                "chrome": CHROME, "host": platform.node()}, events)
print(f"Saved {d}. Next: ~/hva/venv/bin/python collect.py {a.run_id}")
