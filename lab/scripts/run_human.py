"""Human run. Opens the pinned Chromium with a fresh profile and walks you through every task card.
Press Enter right BEFORE you start a task and right AFTER you finish it (that is the ground truth).
Usage: ~/hva/venv/bin/python run_human.py H01 --participant P01
"""
import argparse, subprocess, os, platform
from common import CHROME, now, load_tasks, run_dir, write_truth

ap = argparse.ArgumentParser(); ap.add_argument("run_id"); ap.add_argument("--participant", default="P01")
a = ap.parse_args()
d = run_dir(a.run_id); prof = os.path.join(d, "profile")
events = [{"time_utc": now(), "event": "browser_launch"}]
proc = subprocess.Popen([CHROME, f"--user-data-dir={prof}", "--no-first-run", "--no-default-browser-check", "about:blank"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(f"Run {a.run_id} - participant {a.participant}. Do each task in the browser window.\n")
for t in load_tasks():
    print(f"[{t['id']}] {t['name']}\n    {t['text']}")
    input("    Press Enter to START... "); events.append({"time_utc": now(), "task": t["id"], "event": "start"})
    input("    Press Enter when DONE...  "); events.append({"time_utc": now(), "task": t["id"], "event": "end"})
    note = input("    Any mistake or deviation? Type it, or just press Enter: ").strip()
    if note: events.append({"time_utc": now(), "task": t["id"], "event": "note", "detail": note})
    print()
input("All tasks done. Close the browser window yourself, then press Enter... ")
proc.wait(); events.append({"time_utc": now(), "event": "browser_exit"})
write_truth(d, {"run_id": a.run_id, "actor": "human", "participant": a.participant, "chrome": CHROME,
                "host": platform.node()}, events)
print(f"Saved {d}. Next: ~/hva/venv/bin/python collect.py {a.run_id}")
