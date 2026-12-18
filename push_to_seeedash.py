r"""
Oxted display data pusher.

Fetches Oxted arrivals and departures from railinfo.uk, normalises them into a
flat JSON object with display-ready text, and pushes it to SenseCraft Seeedash
(Push to SenseCraft data source) for device 20246817.

Outbound only. Nothing is exposed to the internet.

Setup (PowerShell):
    $env:SEEED_API_KEY = "<key from Seeedash > Data > Push to SenseCraft>"
    python .\push_to_seeedash.py            # fetch and push once
    python .\push_to_seeedash.py --dry-run  # fetch, print payload, do not push

Never put the API key in this file or in the Obsidian vault.

Arrivals feed mapping (verified against National Rail, 18 Dec 2026):
    arrivals[].public_dep   = scheduled ARRIVAL time (HHMM)
    arrivals[].destination  = ORIGIN station
    arrivals[].etd          = expected time (HH:MM) when not on time
"""
import json, os, re, sys, time
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen

BASE = "https://api.railinfo.uk/boards/OXT/{}?limit=8"
PUSH_URL = "https://sensecraft-hmi-api.seeed.cc/api/v1/user/device/push_data"
DEVICE_ID = 20246817
ROWS = 4
LATE_MIN = 5  # delay at or above this is shown as LATE
STATE = Path(__file__).resolve().parent / "last_good.json"

NAME_FIXES = {"Central": "London Bridge"}  # feed label seen on the Uckfield line


def clean_name(raw):
    if not raw:
        return "?"
    n = re.sub(r"\s*\((?:C|Tps Indic\. Only)[^)]*\)", "", raw).strip()
    n = n.replace("(C)", "").strip()
    n = re.sub(r"^London ", "", n) if n.startswith("London Victoria") else n
    return NAME_FIXES.get(n, n)


def hhmm(v):
    v = (v or "").strip()
    if re.fullmatch(r"\d{4}", v):
        return v[:2] + ":" + v[2:]
    if re.fullmatch(r"\d{1,2}:\d{2}", v):
        return v.zfill(5)
    return "--:--"


def expected_and_status(r):
    sched = hhmm(r.get("public_dep"))
    if r.get("cancelled"):
        return "-", "CANCELLED"
    var = r.get("variation_min")
    etd = r.get("etd")
    exp = hhmm(etd) if etd and re.search(r"\d", str(etd)) else sched
    if isinstance(var, int) and var >= LATE_MIN:
        return exp, "LATE +%d" % var
    if isinstance(var, int) and var > 0:
        return exp, "+%d min" % var
    if isinstance(var, int) and var < 0:
        return exp, "Early"
    if r.get("status") in ("on_time", None) and var in (0, None):
        return exp, "On time"
    return exp, "Check"


def rows(feed, key):
    out = {}
    recs = feed.get("departures", [])[:ROWS]  # array is always named departures
    for i in range(1, ROWS + 1):
        r = recs[i - 1] if i <= len(recs) else None
        p = "%s%d_" % (key, i)
        if not r:
            for f in ("time", "name", "exp", "plat", "status"):
                out[p + f] = ""
            continue
        exp, status = expected_and_status(r)
        out[p + "time"] = hhmm(r.get("public_dep"))
        out[p + "name"] = clean_name(r.get("destination"))
        out[p + "exp"] = exp
        out[p + "plat"] = str(r.get("live_platform") or r.get("sched_platform") or "-")
        out[p + "status"] = status
    return out


def fetch(kind):
    req = Request(BASE.format(kind), headers={"Accept": "application/json", "User-Agent": "OxtedDisplay/1.0"})
    with urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read(200000))
    if data.get("kind") != kind or "departures" not in data:
        raise ValueError("unexpected response shape for " + kind)
    return data


def build(arr, dep, now, warning=""):
    p = {"updated": now.strftime("%H:%M"), "updated_date": now.strftime("%d %b"), "warning": warning}
    p.update(rows(arr, "arr"))
    p.update(rows(dep, "dep"))
    return p


def run(dry=False):
    now = datetime.now()
    try:
        arr, dep = fetch("arrivals"), fetch("departures")
        payload = build(arr, dep, now)
        STATE.write_text(json.dumps(payload), encoding="utf-8")
    except Exception as exc:  # keep last good rows, flag clearly
        if STATE.exists():
            payload = json.loads(STATE.read_text(encoding="utf-8"))
            payload["warning"] = "RAIL DATA UNAVAILABLE - last good %s" % payload.get("updated", "?")
        else:
            payload = {"updated": "--:--", "warning": "RAIL DATA UNAVAILABLE"}
        print("fetch failed:", type(exc).__name__, exc, file=sys.stderr)
    if dry:
        print(json.dumps(payload, indent=2))
        return 0
    key = os.environ.get("SEEED_API_KEY")
    if not key:
        print("SEEED_API_KEY is not set", file=sys.stderr)
        return 2
    body = json.dumps({"device_id": DEVICE_ID, "data": payload}).encode()
    req = Request(PUSH_URL, data=body, method="POST",
                  headers={"api-key": key, "Content-Type": "application/json"})
    with urlopen(req, timeout=20) as resp:
        print("pushed", resp.status, payload["updated"], payload["warning"] or "ok")
    return 0


if __name__ == "__main__":
    if "--loop" in sys.argv:  # optional: python push_to_seeedash.py --loop 10
        mins = int(sys.argv[sys.argv.index("--loop") + 1])
        while True:
            try:
                run()
            except Exception as e:
                print("push failed:", e, file=sys.stderr)
            time.sleep(mins * 60)
    sys.exit(run("--dry-run" in sys.argv))
