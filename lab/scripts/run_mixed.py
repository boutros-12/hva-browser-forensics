"""RQ4 mixed session: a human and the browser-use agent share ONE Chromium window.
Chromium is started normally with remote debugging; the agent attaches to it over CDP for its tasks.
  --order HA : the human does tasks 1..k, then the agent does the rest
  --order AH : the agent does tasks 1..k, then the human continues in the same window
For human tasks, press Enter right BEFORE you start and right AFTER you finish (that is the ground truth).
Usage: ~/hva/venv/bin/python run_mixed.py MX01 --order HA --handoff 5 --participant P01
"""
import argparse, os, platform, asyncio, json, shutil
os.environ["ANONYMIZED_TELEMETRY"] = "false"; os.environ["BROWSER_USE_NO_UPDATE_CHECK"] = "1"
from common import HVA, CHROME, now, load_tasks, run_dir, write_truth
for line in open(os.path.join(HVA, ".env")):
    if "=" in line and not line.startswith("#"):
        k, v = line.strip().split("=", 1); os.environ.setdefault(k, v)
from browser_use import Agent, Browser
from run_agent_common import transcript
from cdp_chrome import launch

ap = argparse.ArgumentParser(); ap.add_argument("run_id"); ap.add_argument("--order", required=True, choices=["HA", "AH"])
ap.add_argument("--handoff", type=int, required=True); ap.add_argument("--participant", default="P01")
ap.add_argument("--model", default="anthropic:claude-sonnet-5-5"); a = ap.parse_args()
tasks = load_tasks()
if not 1 <= a.handoff < len(tasks): raise SystemExit("handoff must be between 1 and 10")
d = run_dir(a.run_id); prof = os.path.join(d, "profile")
os.makedirs(os.path.join(d, "downloads")); os.makedirs(os.path.join(d, "agent_transcripts"))

async def main():
    events, summary, browser = [], [], None
    proc, url = launch(prof)
    events.append({"time_utc": now(), "event": "browser_launch"})
    first, second = ("human", "agent") if a.order == "HA" else ("agent", "human")
    print(f"Run {a.run_id} - participant {a.participant} - order {a.order} - handoff after task {a.handoff}\n")
    for i, t in enumerate(tasks, 1):
        actor = first if i <= a.handoff else second
        if i == a.handoff + 1:
            print("=" * 60 + f"\nHANDOFF: the {second} continues in the SAME browser window.\n" + "=" * 60)
            events.append({"time_utc": now(), "event": "handoff", "to": second})
        print(f"[{t['id']}] {t['name']}  ({actor.upper()})")
        if actor == "human":
            print(f"    {t['text']}")
            input("    Press Enter to START... "); events.append({"time_utc": now(), "task": t["id"], "event": "start", "actor": "human"})
            input("    Press Enter when DONE...  "); events.append({"time_utc": now(), "task": t["id"], "event": "end", "actor": "human"})
            note = input("    Any mistake or deviation? Type it, or just press Enter: ").strip()
            if note: events.append({"time_utc": now(), "task": t["id"], "event": "note", "detail": note})
        else:
            print("    The agent is working - do not touch the browser.")
            if browser is None: browser = Browser(cdp_url=url, keep_alive=True)
            events.append({"time_utc": now(), "task": t["id"], "event": "start", "actor": "agent"})
            try:
                hist = await Agent(t["text"], llm=a.model, browser=browser, judge=False).run(max_steps=25)
                for f in hist.downloads:
                    try: shutil.copy2(f, os.path.join(d, "downloads", f"{t['id']}_{os.path.basename(f)}"))
                    except Exception as e: print("download copy:", e)
                json.dump(transcript(hist.messages), open(os.path.join(d, "agent_transcripts", f"{t['id']}.json"), "w"), indent=1)
                summary.append({"task": t["id"], "status": hist.status, "success": hist.success, "steps": hist.steps,
                                "duration_s": hist.duration_s, "cost_usd": hist.cost_usd, "final": hist.final_result(), "error": hist.error})
            except Exception as e:
                summary.append({"task": t["id"], "error": repr(e)})
                events.append({"time_utc": now(), "task": t["id"], "event": "error", "detail": repr(e)})
            events.append({"time_utc": now(), "task": t["id"], "event": "end", "actor": "agent"})
        print()
    if browser is not None:
        try: await browser.stop()
        except Exception as e: print("stop:", e)
    input("All tasks done. Close the browser window yourself, then press Enter... ")
    try: proc.wait(timeout=30)
    except Exception: proc.terminate()
    events.append({"time_utc": now(), "event": "browser_exit"})
    write_truth(d, {"run_id": a.run_id, "actor": "mixed", "order": a.order, "handoff_after_task": a.handoff,
                    "participant": a.participant, "framework": "browser-use", "model": a.model, "chrome": CHROME,
                    "host": platform.node()}, events)
    json.dump(summary, open(os.path.join(d, "agent_trace.json"), "w"), indent=2)
    print("Agent cost USD:", round(sum((s.get("cost_usd") or 0) for s in summary), 4))

asyncio.run(main())
print(f"Saved {d}. Tell Claude it is finished.")
