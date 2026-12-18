"""Start the pinned Chromium the way a user would (not through Playwright), with remote debugging on 127.0.0.1:9222."""
import subprocess, time, urllib.request, json
from common import CHROME
PORT = 9222
def launch(profile):
    proc = subprocess.Popen([CHROME, f"--user-data-dir={profile}", f"--remote-debugging-port={PORT}",
                             "--remote-debugging-address=127.0.0.1", "--no-first-run", "--no-default-browser-check", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1)); return proc, f"http://127.0.0.1:{PORT}"
        except Exception: time.sleep(0.5)
    proc.kill(); raise SystemExit("Chromium did not open its debugging port")
