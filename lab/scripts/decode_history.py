"""Decode a Chromium profile's History visits incl. transition qualifier flags.
Usage: python decode_history.py ~/hva/runs/<run-name>
"""
import os, sys, sqlite3, shutil, tempfile, datetime
CORE = {0:"LINK",1:"TYPED",2:"AUTO_BOOKMARK",3:"AUTO_SUBFRAME",4:"MANUAL_SUBFRAME",5:"GENERATED",
        6:"AUTO_TOPLEVEL",7:"FORM_SUBMIT",8:"RELOAD",9:"KEYWORD",10:"KEYWORD_GENERATED"}
QUAL = {0x00800000:"BLOCKED",0x01000000:"FORWARD_BACK",0x02000000:"FROM_ADDRESS_BAR",0x04000000:"HOME_PAGE",
        0x08000000:"FROM_API",0x10000000:"CHAIN_START",0x20000000:"CHAIN_END",
        0x40000000:"CLIENT_REDIRECT",0x80000000:"SERVER_REDIRECT"}
prof = os.path.expanduser(sys.argv[1])
tmp = tempfile.mkdtemp()
for f in ("History", "History-journal", "History-wal"):
    src = os.path.join(prof, "Default", f)
    if os.path.exists(src): shutil.copy(src, tmp)
db = sqlite3.connect(os.path.join(tmp, "History"))
print(f"{'time_utc':27} {'core':12} qualifiers / url")
for vt, url, tr in db.execute("SELECT v.visit_time,u.url,v.transition FROM visits v JOIN urls u ON u.id=v.url ORDER BY v.visit_time"):
    tr &= 0xFFFFFFFF
    q = ",".join(n for b, n in QUAL.items() if tr & b)
    print(f"{(datetime.datetime(1601,1,1)+datetime.timedelta(microseconds=vt)).isoformat():27} {CORE.get(tr & 0xFF, tr & 0xFF):12} {q} {url}")
