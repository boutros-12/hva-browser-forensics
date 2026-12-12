"""Acquire evidence for one run: copy the profile, ground truth, agent trace, server-log slice; SHA-256 every file.
Usage: ~/hva/venv/bin/python collect.py H01            (right after the run)
       ~/hva/venv/bin/python collect.py H01 --tag history_hour   (after apply_deletion.py)
"""
import argparse, os, shutil, hashlib, json, glob
from common import HVA, now
ap = argparse.ArgumentParser(); ap.add_argument("run_id"); ap.add_argument("--tag"); a = ap.parse_args()
d = os.path.join(HVA, "runs", a.run_id)
truth = json.load(open(os.path.join(d, "ground_truth.json")))
ev = os.path.join(HVA, "evidence", a.run_id + (f"__{a.tag}" if a.tag else ""))
if os.path.exists(ev): raise SystemExit(f"{ev} exists")
shutil.copytree(os.path.join(d, "profile"), os.path.join(ev, "profile"), symlinks=True)
for f in ["ground_truth.json", "agent_trace.json"] + [os.path.basename(x) for x in glob.glob(os.path.join(d, "deletion_*.json"))]:
    if os.path.exists(os.path.join(d, f)): shutil.copy2(os.path.join(d, f), ev)
if os.path.isdir(os.path.join(d, "downloads")): shutil.copytree(os.path.join(d, "downloads"), os.path.join(ev, "downloads"))
if os.path.isdir(os.path.join(d, "agent_transcripts")): shutil.copytree(os.path.join(d, "agent_transcripts"), os.path.join(ev, "agent_transcripts"))
t0_, t1_ = truth["events"][0]["time_utc"], truth["events"][-1]["time_utc"]
home_dl = os.path.expanduser("~/Downloads")
if not a.tag and os.path.isdir(home_dl):  # human runs: Chromium saves to ~/Downloads; take files written during the run
    import datetime as _dt
    for f in os.listdir(home_dl):
        p = os.path.join(home_dl, f)
        m = _dt.datetime.fromtimestamp(os.path.getmtime(p), _dt.timezone.utc).isoformat()
        if os.path.isfile(p) and t0_ <= m <= t1_:
            os.makedirs(os.path.join(ev, "downloads"), exist_ok=True); shutil.copy2(p, os.path.join(ev, "downloads", f))
t0, t1 = truth["events"][0]["time_utc"], truth["events"][-1]["time_utc"]
log = os.path.join(HVA, "runs", "server_log.jsonl")
if os.path.exists(log) and not a.tag:
    with open(log) as src, open(os.path.join(ev, "server_log.jsonl"), "w") as dst:
        for line in src:
            if t0 <= json.loads(line)["time_utc"] <= t1: dst.write(line)
manifest = []
for root, _, files in os.walk(ev):
    for f in sorted(files):
        p = os.path.join(root, f)
        if os.path.islink(p): continue
        with open(p, "rb") as fh: manifest.append(f"{hashlib.sha256(fh.read()).hexdigest()}  {os.path.relpath(p, ev)}")
open(os.path.join(ev, "SHA256SUMS"), "w").write("\n".join(manifest) + "\n")
open(os.path.join(ev, "ACQUISITION.txt"), "w").write(f"run={a.run_id}\ntag={a.tag}\nacquired_utc={now()}\nfiles={len(manifest)}\n")
print(f"Evidence saved to {ev} ({len(manifest)} files hashed)")
