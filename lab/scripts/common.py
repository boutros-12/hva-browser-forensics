import os, json, datetime, urllib.request
HVA = os.path.expanduser("~/hva")
CHROME = os.path.expanduser("~/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome")
LAB = "http://127.0.0.1:8080/"
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def load_tasks(): return json.load(open(os.path.join(HVA, "scripts", "tasks.json")))
def require_lab_site():
    try: urllib.request.urlopen(LAB, timeout=3).read()
    except Exception: raise SystemExit("Lab site is NOT running. Start it first: ~/hva/venv/bin/python lab_site.py")
def run_dir(run_id):
    require_lab_site()
    d = os.path.join(HVA, "runs", run_id)
    if os.path.exists(d): raise SystemExit(f"{d} already exists - pick a new run id")
    os.makedirs(d); return d
def write_truth(d, meta, events):
    json.dump({"meta": meta, "events": events}, open(os.path.join(d, "ground_truth.json"), "w"), indent=2)
