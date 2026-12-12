"""Anti-forensics step, done AFTER a run and AFTER its first collection.
Opens the run's own profile in the same Chromium; the operator clears history through the browser UI.
Usage: ~/hva/venv/bin/python apply_deletion.py H01 history_hour|history_all
Then:  ~/hva/venv/bin/python collect.py H01 --tag history_hour
"""
import sys, os, json, subprocess
from common import HVA, CHROME, now
run, method = sys.argv[1], sys.argv[2]
RANGE = {"history_hour": "Last hour", "history_all": "All time"}[method]
d = os.path.join(HVA, "runs", run); prof = os.path.join(d, "profile")
if not os.path.exists(os.path.join(HVA, "evidence", run)): raise SystemExit("Collect the run first: collect.py " + run)
print(f"""In the browser that opens:
 1. Press Ctrl+Shift+Delete (Delete browsing data).
 2. Time range: {RANGE}
 3. Tick ONLY 'Browsing history'. Untick cookies and cached images/files.
 4. Click Delete data.
 5. Close the browser window.""")
rec = {"run_id": run, "method": method, "time_range": RANGE, "events": [{"time_utc": now(), "event": "browser_launch"}]}
subprocess.run([CHROME, f"--user-data-dir={prof}", "--no-first-run", "--no-default-browser-check", "chrome://settings/clearBrowserData"],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
rec["events"].append({"time_utc": now(), "event": "browser_exit"})
json.dump(rec, open(os.path.join(d, f"deletion_{method}.json"), "w"), indent=2)
print(f"Saved. Next: ~/hva/venv/bin/python collect.py {run} --tag {method}")
