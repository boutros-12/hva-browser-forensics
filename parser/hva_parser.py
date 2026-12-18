#!/usr/bin/env python3
"""hva_parser v2.0 - Chromium human-vs-agent attribution framework (frozen before the held-out evaluation).

Reads a Chromium profile (the folder that contains "Default/") and writes:
  timeline_l2t.csv  - unified timeline in Plaso's l2tcsv column layout (merges with `psort.py -o l2tcsv` output)
  timeline.jsonl    - the same events as JSON lines (Timesketch-friendly)
  attribution.json  - per-event labels, session indicators and a session verdict
  segments.json     - activity segments (sessions) with a verdict each, and a label for every navigation visit

Framework rules (v2.0, fixed on 2026-12-12 from the 23 development sessions only):
  R1 anchors: a visit with FROM_API, a download saved under an automation temp path, or a search-engine bot
     challenge page is an AGENT anchor; a visit with FROM_ADDRESS_BAR or an omnibox Shortcuts entry is a HUMAN anchor.
  R2 segments: activity is split into segments wherever two consecutive events are more than 30 minutes apart.
  R3 propagation: every other navigation visit takes the label of the closest earlier anchor in its segment;
     if there is none, the closest later anchor; if the segment has no anchor, it stays "undetermined".
  R4 segment verdict: agent if it has only agent anchors, human if only human anchors, mixed if both,
     inconclusive if none.
  R5 profile verdict: as in v1 (adds Network Action Predictor rows, which carry no timestamp, as human evidence).

Sources: History (visits, downloads, keyword_search_terms), Shortcuts, Network Action Predictor,
Login Data, Cookies, Web Data (autofill), Top Sites. Databases are copied before reading (read-only acquisition).
Usage: python3 hva_parser.py <profile_dir> <out_dir>
"""
import sys, os, json, csv, sqlite3, shutil, tempfile, datetime, statistics

VERSION = "2.0"
SEGMENT_GAP_S = 1800

CORE = {0:"LINK",1:"TYPED",2:"AUTO_BOOKMARK",3:"AUTO_SUBFRAME",4:"MANUAL_SUBFRAME",5:"GENERATED",
        6:"AUTO_TOPLEVEL",7:"FORM_SUBMIT",8:"RELOAD",9:"KEYWORD",10:"KEYWORD_GENERATED"}
QUAL = {0x01000000:"FORWARD_BACK",0x02000000:"FROM_ADDRESS_BAR",0x04000000:"HOME_PAGE",0x08000000:"FROM_API",
        0x10000000:"CHAIN_START",0x20000000:"CHAIN_END",0x40000000:"CLIENT_REDIRECT",0x80000000:"SERVER_REDIRECT"}
EPOCH = datetime.datetime(1601, 1, 1, tzinfo=datetime.timezone.utc)
AGENT_DL_PREFIXES = ("/tmp/playwright-artifacts-", "/tmp/browser-use-")

def ct(us): return EPOCH + datetime.timedelta(microseconds=int(us)) if us else None

def open_copy(path):
    if not os.path.exists(path): return None
    tmp = tempfile.mkdtemp(); dst = os.path.join(tmp, os.path.basename(path))
    shutil.copy2(path, dst)
    for ext in ("-journal", "-wal"):
        if os.path.exists(path + ext): shutil.copy2(path + ext, dst + ext)
    return sqlite3.connect(dst)

def rows(c, sql):
    if c is None: return []
    try: return c.execute(sql).fetchall()
    except sqlite3.Error: return []

def parse(profile):
    d = os.path.join(profile, "Default")
    h = open_copy(os.path.join(d, "History"))
    events = []
    for vt, url, title, tr in rows(h, "SELECT v.visit_time,u.url,u.title,v.transition FROM visits v JOIN urls u ON u.id=v.url ORDER BY v.visit_time"):
        tr &= 0xFFFFFFFF
        core = CORE.get(tr & 0xFF, str(tr & 0xFF)); quals = [n for b, n in QUAL.items() if tr & b]
        if "FROM_API" in quals: label = "agent:api-navigation"
        elif "FROM_ADDRESS_BAR" in quals: label = "human:address-bar"
        else: label = "undetermined"
        redirect_hop = ("SERVER_REDIRECT" in quals or "CLIENT_REDIRECT" in quals) and "CHAIN_START" not in quals
        events.append({"time": ct(vt), "source": "WEBHIST", "type": "Page Visited", "artifact": "History.visits",
                       "url": url, "title": title or "", "transition": core, "qualifiers": quals,
                       "label": label, "redirect_hop": redirect_hop})
    for st, tp, url, tb in rows(h, "SELECT d.start_time,d.target_path,c.url,d.total_bytes FROM downloads d JOIN downloads_url_chains c ON c.id=d.id"):
        label = "agent:automation-download-path" if (tp or "").startswith(AGENT_DL_PREFIXES) else "undetermined"
        events.append({"time": ct(st), "source": "WEBHIST", "type": "File Downloaded", "artifact": "History.downloads",
                       "url": url, "title": tp, "transition": "", "qualifiers": [], "label": label, "redirect_hop": False})
    for lt, term in rows(h, "SELECT u.last_visit_time,k.term FROM keyword_search_terms k JOIN urls u ON u.id=k.url_id"):
        events.append({"time": ct(lt), "source": "WEBHIST", "type": "Search Term", "artifact": "History.keyword_search_terms",
                       "url": "", "title": term, "transition": "", "qualifiers": [], "label": "undetermined", "redirect_hop": False})
    sc = rows(open_copy(os.path.join(d, "Shortcuts")), "SELECT last_access_time,text,url FROM omni_box_shortcuts")
    for lt, text, url in sc:
        events.append({"time": ct(lt), "source": "WEBHIST", "type": "Omnibox Shortcut", "artifact": "Shortcuts",
                       "url": url, "title": text, "transition": "", "qualifiers": [], "label": "human:omnibox-typing", "redirect_hop": False})
    nap = rows(open_copy(os.path.join(d, "Network Action Predictor")), "SELECT user_text,url FROM network_action_predictor")
    logins = rows(open_copy(os.path.join(d, "Login Data")), "SELECT date_created,origin_url,username_value FROM logins")
    for dc, url, user in logins:
        events.append({"time": ct(dc), "source": "WEBHIST", "type": "Saved Credential", "artifact": "Login Data",
                       "url": url, "title": user, "transition": "", "qualifiers": [], "label": "undetermined", "redirect_hop": False})
    cookies = rows(open_copy(os.path.join(d, "Cookies")), "SELECT creation_utc,host_key,name FROM cookies")
    for cu, host, name in cookies:
        events.append({"time": ct(cu), "source": "WEBHIST", "type": "Cookie Created", "artifact": "Cookies",
                       "url": host, "title": name, "transition": "", "qualifiers": [], "label": "undetermined", "redirect_hop": False})
    autofill = rows(open_copy(os.path.join(d, "Web Data")), "SELECT date_created,name,count FROM autofill")
    for dc, name, cnt in autofill:
        events.append({"time": datetime.datetime.fromtimestamp(dc, datetime.timezone.utc) if dc else None, "source": "WEBHIST",
                       "type": "Autofill Entry", "artifact": "Web Data.autofill", "url": "", "title": f"field={name} count={cnt}",
                       "transition": "", "qualifiers": [], "label": "undetermined", "redirect_hop": False})
    events = [e for e in events if e["time"] is not None]
    events.sort(key=lambda e: e["time"])
    nav = [e for e in events if e["artifact"] == "History.visits" and not e["redirect_hop"]]
    gaps = [(b["time"] - a["time"]).total_seconds() for a, b in zip(nav, nav[1:])]
    ind = {
        "visits": len(nav),
        "from_api_visits": sum(e["label"] == "agent:api-navigation" for e in nav),
        "address_bar_visits": sum(e["label"] == "human:address-bar" for e in nav),
        "automation_download_paths": sum(e["label"] == "agent:automation-download-path" for e in events),
        "omnibox_shortcuts": len(sc), "network_action_predictor_rows": len(nap),
        "search_engine_bot_challenge": sum("google.com/sorry/" in e["url"] for e in events),
        "median_gap_s": round(statistics.median(gaps), 3) if gaps else None,
    }
    agent_ev = ind["from_api_visits"] > 0 or ind["automation_download_paths"] > 0 or ind["search_engine_bot_challenge"] > 0
    human_ev = ind["address_bar_visits"] > 0 or ind["omnibox_shortcuts"] > 0 or ind["network_action_predictor_rows"] > 0
    verdict = "mixed/inconclusive" if agent_ev and human_ev else "agent" if agent_ev else "human" if human_ev else "inconclusive"
    return events, ind, verdict

def segment(events):
    """R1-R4. Returns (segments, visit_labels)."""
    def anchor(e):
        if e["artifact"] == "History.visits":
            if "FROM_API" in e["qualifiers"] or "google.com/sorry/" in e["url"]: return "agent"
            if "FROM_ADDRESS_BAR" in e["qualifiers"]: return "human"
        if e["label"] == "agent:automation-download-path": return "agent"
        if e["artifact"] == "Shortcuts": return "human"
        return None
    timed = [e for e in events if e["artifact"] in ("History.visits", "History.downloads", "Shortcuts")]
    segs, cur = [], []
    for e in timed:
        if cur and (e["time"] - cur[-1]["time"]).total_seconds() > SEGMENT_GAP_S: segs.append(cur); cur = []
        cur.append(e)
    if cur: segs.append(cur)
    out_segs, labels = [], []
    for i, sg in enumerate(segs):
        anchors = [(e["time"], anchor(e)) for e in sg if anchor(e)]
        kinds = {k for _, k in anchors}
        verdict = "mixed" if kinds == {"agent", "human"} else kinds.pop() if kinds else "inconclusive"
        for e in sg:
            if e["artifact"] != "History.visits" or e["redirect_hop"]: continue
            a = anchor(e)
            if a: lab, how = a, "anchor"
            else:
                before = [k for t, k in anchors if t <= e["time"]]
                after = [k for t, k in anchors if t > e["time"]]
                lab, how = (before[-1], "propagated") if before else (after[0], "propagated") if after else ("undetermined", "none")
            labels.append({"time": e["time"].isoformat(), "url": e["url"], "transition": e["transition"],
                           "qualifiers": e["qualifiers"], "segment": i, "label": lab, "basis": how})
        out_segs.append({"segment": i, "start": sg[0]["time"].isoformat(), "end": sg[-1]["time"].isoformat(),
                         "events": len(sg), "agent_anchors": sum(k == "agent" for _, k in anchors),
                         "human_anchors": sum(k == "human" for _, k in anchors), "verdict": verdict})
    return out_segs, labels

def write(events, ind, verdict, out):
    os.makedirs(out, exist_ok=True)
    cols = ["date","time","timezone","MACB","source","sourcetype","type","user","host","short","desc","version","filename","inode","notes","format","extra"]
    with open(os.path.join(out, "timeline_l2t.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(cols)
        for e in events:
            t = e["time"]
            w.writerow([t.strftime("%m/%d/%Y"), t.strftime("%H:%M:%S"), "UTC", "....", e["source"], "Chrome " + e["artifact"],
                        e["type"], "-", "-", (e["url"] or e["title"])[:80],
                        f'{e["url"]} {e["title"]} transition={e["transition"]} qualifiers={"|".join(e["qualifiers"])}'.strip(),
                        "2", e["artifact"], "-", e["label"], "hva_parser", f'microseconds:{t.microsecond}'])
    with open(os.path.join(out, "timeline.jsonl"), "w") as f:
        for e in events: f.write(json.dumps({**e, "time": e["time"].isoformat(), "datetime": e["time"].isoformat(), "message": e["type"] + " " + (e["url"] or e["title"]), "timestamp_desc": e["type"]}) + "\n")
    json.dump({"session_verdict": verdict, "indicators": ind,
               "rules": "agent if FROM_API visits, automation download paths or search-engine bot challenge; human if address-bar visits or omnibox databases; both -> mixed/inconclusive",
               "event_labels": {l: sum(e["label"] == l for e in events) for l in sorted({e["label"] for e in events})}},
              open(os.path.join(out, "attribution.json"), "w"), indent=2)
    segs, labels = segment(events)
    json.dump({"framework_version": VERSION, "segment_gap_s": SEGMENT_GAP_S, "segments": segs, "visit_labels": labels},
              open(os.path.join(out, "segments.json"), "w"), indent=2)

if __name__ == "__main__":
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    ev, ind, v = parse(sys.argv[1]); write(ev, ind, v, sys.argv[2])
    print(f"{len(ev)} events, profile verdict: {v}")
