"""Controlled test website for the study. Every request is logged with a UTC timestamp (server-side ground truth).
Run: python lab_site.py   ->  http://127.0.0.1:8080
"""
import http.server, urllib.parse, datetime, json, os, secrets

PORT = 8080
LOG = os.path.expanduser("~/hva/runs/server_log.jsonl")
USER, PASS = "labuser", "Lab-Pass-2026"
SESSIONS = {}
ARTICLES = {1: "Browser artifacts 101", 2: "SQLite and the History file", 3: "Timelines with Plaso",
            4: "Cookies and sessions", 5: "Clearing history: what remains"}

def page(title, body):
    nav = '<p><a href="/">Home</a> | <a href="/articles">Articles</a> | <a href="/search">Search</a> | <a href="/login">Login</a> | <a href="/contact">Contact</a> | <a href="/files">Files</a></p>'
    return f"<!doctype html><html><head><meta charset=utf-8><title>{title}</title></head><body><h1>{title}</h1>{nav}{body}</body></html>"

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def _log(self, extra=None):
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        rec = {"time_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "method": self.command,
               "path": self.path, "referer": self.headers.get("Referer"), "ua": self.headers.get("User-Agent"),
               "sec_fetch_user": self.headers.get("Sec-Fetch-User"), "sec_fetch_site": self.headers.get("Sec-Fetch-Site")}
        if extra: rec.update(extra)
        with open(LOG, "a") as f: f.write(json.dumps(rec) + "\n")

    def _send(self, html, code=200, headers=None):
        b = html.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        for k, v in (headers or {}).items(): self.send_header(k, v)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def _user(self):
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "sid" and v in SESSIONS: return SESSIONS[v]
        return None

    def do_GET(self):
        self._log()
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        if u.path == "/":
            return self._send(page("HVA Lab Site", "<p>Test site for a browser forensics study.</p>"))
        if u.path == "/articles":
            items = "".join(f'<li><a href="/articles/{i}">{t}</a></li>' for i, t in ARTICLES.items())
            return self._send(page("Articles", f"<ul>{items}</ul>"))
        if u.path.startswith("/articles/"):
            i = int(u.path.rsplit("/", 1)[1] or 0)
            if i in ARTICLES:
                filler = "".join(f"<p>Paragraph {n} of {ARTICLES[i]}.</p>" for n in range(1, 41))
                return self._send(page(ARTICLES[i], filler))
        if u.path == "/search":
            term = q.get("q", [""])[0]
            form = '<form action="/search"><input name="q" autocomplete="on"><button>Search</button></form>'
            hits = "".join(f'<li><a href="/articles/{i}">{t}</a></li>' for i, t in ARTICLES.items() if term and term.lower() in t.lower())
            return self._send(page("Search", form + (f"<h2>Results for {term}</h2><ul>{hits or '<li>No results</li>'}</ul>" if term else "")))
        if u.path == "/login":
            return self._send(page("Login", '<form method="post" action="/login"><p>Username <input name="username" autocomplete="username"></p><p>Password <input type="password" name="password" autocomplete="current-password"></p><button>Log in</button></form>'))
        if u.path == "/account":
            user = self._user()
            if not user: return self._send("", 302, {"Location": "/login"})
            return self._send(page("Account", f'<p>Logged in as {user}.</p><form method="post" action="/settings"><p>Theme <select name="theme"><option>light</option><option>dark</option></select></p><p><label><input type="checkbox" name="newsletter"> Newsletter</label></p><button>Save settings</button></form>'))
        if u.path == "/contact":
            return self._send(page("Contact", '<form method="post" action="/contact"><p>Name <input name="name" autocomplete="name"></p><p>Email <input name="email" autocomplete="email"></p><p>Message <textarea name="message"></textarea></p><button>Send</button></form>'))
        if u.path == "/files":
            return self._send(page("Files", '<p><a href="/files/report.pdf">report.pdf</a></p>'))
        if u.path == "/files/report.pdf":
            b = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"
            self.send_response(200); self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", 'attachment; filename="report.pdf"')
            self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
        self._send(page("Not found", ""), 404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        data = urllib.parse.parse_qs(self.rfile.read(n).decode())
        f = {k: v[0] for k, v in data.items()}
        self._log({"fields": sorted(f)})
        if self.path == "/login":
            if f.get("username") == USER and f.get("password") == PASS:
                sid = secrets.token_hex(16); SESSIONS[sid] = USER
                return self._send("", 302, {"Location": "/account", "Set-Cookie": f"sid={sid}; Path=/; Max-Age=86400"})
            return self._send(page("Login failed", '<p><a href="/login">Try again</a></p>'), 401)
        if self.path == "/settings":
            if not self._user(): return self._send("", 302, {"Location": "/login"})
            return self._send(page("Settings saved", "<p>Your settings were saved.</p>"))
        if self.path == "/contact":
            return self._send(page("Message sent", "<p>Thank you.</p>"))
        self._send(page("Not found", ""), 404)

if __name__ == "__main__":
    print(f"Lab site on http://127.0.0.1:{PORT}  (log: {LOG})")
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
