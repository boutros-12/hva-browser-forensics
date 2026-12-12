"""HVA study analysis: computes all metrics from collected evidence.
Usage: python3 -I analyze.py <evidence_dir> <out_dir>
"""
import sys, os, json, sqlite3, shutil, tempfile, datetime, statistics, re, collections, glob

EV, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
CORE = {0:"LINK",1:"TYPED",2:"AUTO_BOOKMARK",3:"AUTO_SUBFRAME",4:"MANUAL_SUBFRAME",5:"GENERATED",
        6:"AUTO_TOPLEVEL",7:"FORM_SUBMIT",8:"RELOAD",9:"KEYWORD",10:"KEYWORD_GENERATED"}
QUAL = {0x00800000:"BLOCKED",0x01000000:"FORWARD_BACK",0x02000000:"FROM_ADDRESS_BAR",0x04000000:"HOME_PAGE",
        0x08000000:"FROM_API",0x10000000:"CHAIN_START",0x20000000:"CHAIN_END",
        0x40000000:"CLIENT_REDIRECT",0x80000000:"SERVER_REDIRECT"}
EPOCH = datetime.datetime(1601, 1, 1, tzinfo=datetime.timezone.utc)
LAB = "http://127.0.0.1:8080"

def ctime(us): return EPOCH + datetime.timedelta(microseconds=us)
def ptime(s): return datetime.datetime.fromisoformat(s)

def db(path):
    if not os.path.exists(path): return None
    tmp = tempfile.mkdtemp(); dst = os.path.join(tmp, "db")
    shutil.copy(path, dst)
    for ext in ("-journal", "-wal"):
        if os.path.exists(path + ext): shutil.copy(path + ext, dst + ext)
    c = sqlite3.connect(dst); return c

def q(c, sql):
    try: return c.execute(sql).fetchall()
    except Exception: return []

def visits(prof):
    c = db(os.path.join(prof, "Default", "History"))
    if not c: return []
    out = []
    for vt, url, tr in q(c, "SELECT v.visit_time,u.url,v.transition FROM visits v JOIN urls u ON u.id=v.url ORDER BY v.visit_time"):
        tr &= 0xFFFFFFFF
        out.append({"t": ctime(vt), "url": url, "core": CORE.get(tr & 0xFF, str(tr & 0xFF)),
                    "quals": [n for b, n in QUAL.items() if tr & b]})
    return out

def actor(run): return {"H": "human", "S": "playwright", "A": "browser-use"}[run[0]]

base_runs = sorted(d for d in os.listdir(EV) if "__" not in d)
results = {"runs": {}}
all_visit_rows = []

for run in base_runs:
    d = os.path.join(EV, run); prof = os.path.join(d, "profile")
    gt = json.load(open(os.path.join(d, "ground_truth.json")))
    vs = visits(prof)
    # user-initiated top-level visits: drop pure redirect hops (CHAIN_END+redirect without CHAIN_START)
    nav = [v for v in vs if not (("SERVER_REDIRECT" in v["quals"] or "CLIENT_REDIRECT" in v["quals"]) and "CHAIN_START" not in v["quals"])]
    for v in nav:
        all_visit_rows.append({"run": run, "actor": actor(run), "time": v["t"].isoformat(), "core": v["core"],
                               "quals": ",".join(v["quals"]), "url": v["url"][:200]})
    # server log ground truth: top-level document GETs/POSTs on lab site (exclude favicon)
    srv = []
    lp = os.path.join(d, "server_log.jsonl")
    if os.path.exists(lp):
        for line in open(lp):
            r = json.loads(line)
            if r["path"].startswith("/favicon"): continue
            srv.append(r)
    # recovery: each server request that produced a page (GET non-file, POST) -> matching History visit
    matched, deltas, unmatched = 0, [], []
    lab_visits = [v for v in vs if v["url"].startswith(LAB)]
    used = set()
    for r in srv:
        if r["path"] == "/files/report.pdf": continue  # download, checked separately
        url = LAB + r["path"]
        rt = ptime(r["time_utc"])
        best = None
        for i, v in enumerate(lab_visits):
            if i in used: continue
            if v["url"] == url and abs((v["t"] - rt).total_seconds()) <= 5:
                if best is None or abs((v["t"] - rt).total_seconds()) < abs((lab_visits[best]["t"] - rt).total_seconds()): best = i
        if best is not None:
            used.add(best); matched += 1; deltas.append((lab_visits[best]["t"] - rt).total_seconds() * 1000)
        else:
            unmatched.append(r["method"] + " " + r["path"])
    hc = db(os.path.join(prof, "Default", "History"))
    dls = q(hc, "SELECT target_path, url, total_bytes, start_time FROM downloads d JOIN downloads_url_chains c ON c.id=d.id") if hc else []
    srv_dl = [r for r in srv if r["path"] == "/files/report.pdf"]
    gaps = [(b["t"] - a["t"]).total_seconds() for a, b in zip(nav, nav[1:])]
    cc = db(os.path.join(prof, "Default", "Cookies"))
    cookies = q(cc, "SELECT host_key, name FROM cookies") if cc else []
    wd = db(os.path.join(prof, "Default", "Web Data"))
    autofill = q(wd, "SELECT name, count FROM autofill") if wd else []
    ev = gt["events"]
    t_start, t_end = ptime(ev[0]["time_utc"]), ptime(ev[-1]["time_utc"])
    task_dur = {}
    starts = {e["task"]: ptime(e["time_utc"]) for e in ev if e.get("event") == "start"}
    for e in ev:
        if e.get("event") == "end" and e["task"] in starts:
            task_dur[e["task"]] = (ptime(e["time_utc"]) - starts[e["task"]]).total_seconds()
    results["runs"][run] = {
        "actor": actor(run), "visits_all": len(vs), "visits_nav": len(nav),
        "core_counts": dict(collections.Counter(v["core"] for v in nav)),
        "from_api": sum("FROM_API" in v["quals"] for v in nav),
        "from_address_bar": sum("FROM_ADDRESS_BAR" in v["quals"] for v in nav),
        "captcha": any("google.com/sorry" in v["url"] for v in vs),
        "wikipedia": any("wikipedia.org/wiki/Digital_forensics" in v["url"] for v in vs),
        "server_requests": len(srv), "server_pages": len([r for r in srv if r["path"] != "/files/report.pdf"]),
        "matched": matched, "unmatched": unmatched, "ts_err_ms": deltas,
        "downloads": [{"target_path": t, "url": u, "bytes": b} for t, u, b, s in dls],
        "server_download_requests": len(srv_dl),
        "gaps_s": gaps, "cookies_lab": [n for h, n in cookies if "127.0.0.1" in h],
        "autofill_entries": len(autofill), "run_seconds": (t_end - t_start).total_seconds(), "task_seconds": task_dur,
        "errors": [e.get("task") for e in ev if e.get("event") == "error"],
        "notes": [e.get("detail") for e in ev if e.get("event") == "note"],
    }

# ---------- deletion survival across artifacts ----------
def grep_dir(path, needle):
    hits = 0
    for root, _, files in os.walk(path):
        for f in files:
            p = os.path.join(root, f)
            try:
                with open(p, "rb") as fh:
                    if needle in fh.read(): hits += 1
            except Exception: pass
    return hits

ARTS = {"History (visits table)": None, "History (downloads table)": None, "History file raw bytes": "History",
        "Favicons": "Favicons", "Top Sites": "Top Sites", "Shortcuts": "Shortcuts",
        "Network Action Predictor": "Network Action Predictor", "Visited Links": "Visited Links",
        "Sessions": "Sessions", "Cache": "Cache", "Cookies (127.0.0.1)": None}
deletion = {}
for d in sorted(x for x in os.listdir(EV) if "__" in x):
    run, tag = d.split("__")
    prof = os.path.join(EV, d, "profile", "Default"); pre = os.path.join(EV, run, "profile", "Default")
    row = {"tag": tag, "actor": actor(run)}
    for name, rel in ARTS.items():
        def present(base):
            if name == "History (visits table)":
                c = db(os.path.join(base, "History")); return len(q(c, "SELECT 1 FROM visits v JOIN urls u ON u.id=v.url WHERE u.url LIKE 'http://127.0.0.1:8080%'")) if c else 0
            if name == "History (downloads table)":
                c = db(os.path.join(base, "History")); return len(q(c, "SELECT 1 FROM downloads")) if c else 0
            if name == "Cookies (127.0.0.1)":
                c = db(os.path.join(base, "Cookies")); return len(q(c, "SELECT 1 FROM cookies WHERE host_key LIKE '%127.0.0.1%'")) if c else 0
            p = os.path.join(base, rel)
            if os.path.isdir(p): return grep_dir(p, b"127.0.0.1:8080/articles")
            if os.path.exists(p): return open(p, "rb").read().count(b"127.0.0.1:8080/articles")
            return 0
        row[name] = {"before": present(pre), "after": present(prof)}
    deletion[d] = row
results["deletion"] = deletion

json.dump(results, open(os.path.join(OUT, "results.json"), "w"), indent=1, default=str)
import csv
with open(os.path.join(OUT, "visits_all_runs.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(all_visit_rows[0].keys())); w.writeheader(); w.writerows(all_visit_rows)
print("ok", len(base_runs), "runs,", len(all_visit_rows), "nav visits,", len(deletion), "deletion pairs")
