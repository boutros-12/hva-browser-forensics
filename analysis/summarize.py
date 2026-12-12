import json, statistics as st, collections, sys
R = json.load(open(sys.argv[1]))
runs = R["runs"]
groups = collections.defaultdict(list)
for k, v in runs.items(): groups[v["actor"]].append((k, v))
def m(x): return round(st.mean(x), 2) if x else None
def md(x): return round(st.median(x), 2) if x else None
print("=== per actor ===")
for a, lst in groups.items():
    nav = [v["visits_nav"] for _, v in lst]
    api = sum(v["from_api"] for _, v in lst); tot = sum(v["visits_nav"] for _, v in lst)
    fab = sum(v["from_address_bar"] for _, v in lst)
    rec_m = sum(v["matched"] for _, v in lst); rec_t = sum(v["server_pages"] for _, v in lst)
    errs = [abs(e) for _, v in lst for e in v["ts_err_ms"]]
    gaps = [g for _, v in lst for g in v["gaps_s"]]
    cores = collections.Counter()
    for _, v in lst: cores.update(v["core_counts"])
    print(a, "runs", len(lst), "nav visits mean", m(nav), "total", tot,
          "| FROM_API", api, f"({100*api/tot:.1f}%)", "FROM_ADDRESS_BAR", fab,
          "| recovery", rec_m, "/", rec_t, f"= {100*rec_m/rec_t:.1f}%",
          "| |ts err| ms mean", m(errs), "median", md(errs), "max", round(max(errs),1) if errs else None,
          "| gap s median", md(gaps), "mean", m(gaps), "sd", round(st.pstdev(gaps),2), "min", round(min(gaps),3), "max", round(max(gaps),1))
    print("   cores", dict(cores))
    print("   captcha", sum(v["captcha"] for _, v in lst), "wiki", sum(v["wikipedia"] for _, v in lst),
          "| downloads paths", collections.Counter(d["target_path"].split("/")[1] + "/" + d["target_path"].split("/")[2] if d["target_path"] else "?" for _, v in lst for d in v["downloads"]),
          "| autofill", [v["autofill_entries"] for _, v in lst], "| lab cookies", [len(v["cookies_lab"]) for _, v in lst])
    print("   unmatched", sum(len(v["unmatched"]) for _, v in lst), collections.Counter(u for _, v in lst for u in v["unmatched"]).most_common(6))
    print("   run sec", [round(v["run_seconds"]) for _, v in lst], "errors", [v["errors"] for _, v in lst if v["errors"]][:3], "notes", [v["notes"] for _, v in lst if v["notes"]])
