"""LLM-agent run. browser-use (Claude) does every task card in the pinned Chromium with a fresh profile.
Needs ANTHROPIC_API_KEY in ~/hva/.env
Usage: ~/hva/venv/bin/python run_agent.py A01 [--model anthropic:claude-sonnet-5-5]
"""
import argparse, os, platform, asyncio, json, shutil
os.environ["ANONYMIZED_TELEMETRY"] = "false"; os.environ["BROWSER_USE_NO_UPDATE_CHECK"] = "1"
from common import HVA, CHROME, now, load_tasks, run_dir, write_truth

for line in open(os.path.join(HVA, ".env")):
    if "=" in line and not line.startswith("#"):
        k, v = line.strip().split("=", 1); os.environ.setdefault(k, v)
from browser_use import Agent, Browser

def transcript(messages):
    """Full agent transcript (every code cell + timestamps), with screenshots/base64 blobs left out."""
    try:
        from pydantic_ai.messages import ModelMessagesTypeAdapter
        data = ModelMessagesTypeAdapter.dump_python(messages, mode="json")
    except Exception as e:
        return {"unserialisable": repr(e)}
    def strip(x):
        if isinstance(x, dict): return {k: strip(v) for k, v in x.items()}
        if isinstance(x, list): return [strip(v) for v in x]
        if isinstance(x, str) and len(x) > 20000: return f"<omitted {len(x)} chars>"
        return x
    return strip(data)

ap = argparse.ArgumentParser(); ap.add_argument("run_id"); ap.add_argument("--model", default="anthropic:claude-sonnet-5-5")
a = ap.parse_args()
d = run_dir(a.run_id); prof = os.path.join(d, "profile")
os.makedirs(os.path.join(d, "downloads")); os.makedirs(os.path.join(d, "agent_transcripts"))

async def main():
    events, summary = [], []
    browser = Browser("chromium", executable_path=CHROME, user_data_dir=prof, headless=False, keep_alive=True)
    events.append({"time_utc": now(), "event": "browser_launch"})
    for t in load_tasks():
        print(f"[{t['id']}] {t['name']}")
        events.append({"time_utc": now(), "task": t["id"], "event": "start"})
        try:
            agent = Agent(t["text"], llm=a.model, browser=browser, judge=False)
            hist = await agent.run(max_steps=25)
            for f in hist.downloads:
                try: shutil.copy2(f, os.path.join(d, "downloads", f"{t['id']}_{os.path.basename(f)}"))
                except Exception as e: print("download copy:", e)
            json.dump(transcript(hist.messages), open(os.path.join(d, "agent_transcripts", f"{t['id']}.json"), "w"), indent=1)
            summary.append({"task": t["id"], "status": hist.status, "success": hist.success, "steps": hist.steps,
                            "duration_s": hist.duration_s, "cost_usd": hist.cost_usd, "usage": dict(hist.usage),
                            "downloads": [str(f) for f in hist.downloads], "final": hist.final_result(), "error": hist.error})
        except Exception as e:
            summary.append({"task": t["id"], "error": repr(e)})
            events.append({"time_utc": now(), "task": t["id"], "event": "error", "detail": repr(e)})
        events.append({"time_utc": now(), "task": t["id"], "event": "end"})
    try: await browser.stop()
    except Exception as e: print("stop:", e)
    events.append({"time_utc": now(), "event": "browser_exit"})
    write_truth(d, {"run_id": a.run_id, "actor": "agent", "framework": "browser-use", "model": a.model,
                    "chrome": CHROME, "host": platform.node()}, events)
    json.dump(summary, open(os.path.join(d, "agent_trace.json"), "w"), indent=2)
    print("Total cost USD:", round(sum((s.get("cost_usd") or 0) for s in summary), 4))

asyncio.run(main())
print(f"Saved {d}. Next: ~/hva/venv/bin/python collect.py {a.run_id}")
