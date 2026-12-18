"""RQ3 run: browser-use (Claude) does every task card under one browser configuration.
  headless       - the agent's Chromium runs with no window
  profile_reuse  - the agent launches a copy of a profile that already holds human browsing (seed: ~/hva/seed/profile)
  home_workspace - the agent's workspace (and so its download folder) is the user's home folder, not a /tmp folder
  cdp_attach     - Chromium is started normally with remote debugging and the agent attaches to it over CDP
Usage: ~/hva/venv/bin/python run_config.py CH01 --config headless
"""
import argparse, os, platform, asyncio, json, shutil
os.environ["ANONYMIZED_TELEMETRY"] = "false"; os.environ["BROWSER_USE_NO_UPDATE_CHECK"] = "1"
from common import HVA, CHROME, now, load_tasks, run_dir, write_truth
for line in open(os.path.join(HVA, ".env")):
    if "=" in line and not line.startswith("#"):
        k, v = line.strip().split("=", 1); os.environ.setdefault(k, v)
from browser_use import Agent, Browser
from run_agent_common import transcript

CONFIGS = ["headless", "profile_reuse", "home_workspace", "cdp_attach"]
ap = argparse.ArgumentParser(); ap.add_argument("run_id"); ap.add_argument("--config", required=True, choices=CONFIGS)
ap.add_argument("--model", default="anthropic:claude-sonnet-5-5"); a = ap.parse_args()
d = run_dir(a.run_id); prof = os.path.join(d, "profile")
os.makedirs(os.path.join(d, "downloads")); os.makedirs(os.path.join(d, "agent_transcripts"))
seed = os.path.join(HVA, "seed", "profile")
if a.config == "profile_reuse":
    if not os.path.isdir(seed): raise SystemExit("seed profile missing: " + seed)
    shutil.copytree(seed, prof, symlinks=True)

async def main():
    events, summary, proc = [], [], None
    if a.config == "cdp_attach":
        from cdp_chrome import launch
        proc, url = launch(prof); browser = Browser(cdp_url=url, keep_alive=True)
    else:
        browser = Browser("chromium", executable_path=CHROME, user_data_dir=prof, headless=(a.config == "headless"), keep_alive=True)
    workspace = os.path.expanduser("~") if a.config == "home_workspace" else None
    events.append({"time_utc": now(), "event": "browser_launch", "config": a.config})
    for t in load_tasks():
        print(f"[{t['id']}] {t['name']}")
        events.append({"time_utc": now(), "task": t["id"], "event": "start", "actor": "agent"})
        try:
            agent = Agent(t["text"], llm=a.model, browser=browser, judge=False, workspace=workspace)
            hist = await agent.run(max_steps=25)
            for f in hist.downloads:
                try: shutil.copy2(f, os.path.join(d, "downloads", f"{t['id']}_{os.path.basename(f)}"))
                except Exception as e: print("download copy:", e)
            json.dump(transcript(hist.messages), open(os.path.join(d, "agent_transcripts", f"{t['id']}.json"), "w"), indent=1)
            summary.append({"task": t["id"], "status": hist.status, "success": hist.success, "steps": hist.steps,
                            "duration_s": hist.duration_s, "cost_usd": hist.cost_usd, "downloads": [str(f) for f in hist.downloads],
                            "final": hist.final_result(), "error": hist.error})
        except Exception as e:
            summary.append({"task": t["id"], "error": repr(e)})
            events.append({"time_utc": now(), "task": t["id"], "event": "error", "detail": repr(e)})
        events.append({"time_utc": now(), "task": t["id"], "event": "end", "actor": "agent"})
    try: await browser.stop()
    except Exception as e: print("stop:", e)
    if proc:
        proc.terminate()
        try: proc.wait(timeout=20)
        except Exception: proc.kill()
    events.append({"time_utc": now(), "event": "browser_exit"})
    write_truth(d, {"run_id": a.run_id, "actor": "agent", "framework": "browser-use", "model": a.model, "config": a.config,
                    "seed_profile": seed if a.config == "profile_reuse" else None, "chrome": CHROME, "host": platform.node()}, events)
    json.dump(summary, open(os.path.join(d, "agent_trace.json"), "w"), indent=2)
    print("Total cost USD:", round(sum((s.get("cost_usd") or 0) for s in summary), 4))

asyncio.run(main())
print(f"Saved {d}. Next: ~/hva/venv/bin/python collect.py {a.run_id}")
