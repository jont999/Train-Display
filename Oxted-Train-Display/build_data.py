"""
Builds site/data.json for the Oxted display page.

Run by GitHub Actions every 5 minutes (see .github/workflows/pages.yml).
Reads the public railinfo.uk boards. No secrets are used or needed.

Arrivals feed mapping (verified against National Rail on 18 Dec 2026):
    public_dep  = scheduled ARRIVAL time (HHMM)
    destination = ORIGIN station
    etd         = expected time
The array in both feeds is named "departures".
"""
import json, re, sys
from datetime import datetime, timezone
from urllib.request import Request, urlopen

try:
    from zoneinfo import ZoneInfo
    LONDON = ZoneInfo("Europe/London")
except Exception:  # pragma: no cover
    LONDON = None

BASE = "https://api.railinfo.uk/boards/OXT/{}?limit=8"
ROWS = 4
LATE_MIN = 5
NAME_FIXES = {"Central": "London Bridge"}


def clean_name(raw):
    if not raw:
        return "?"
    n = re.sub(r"\s*\((?:C|Tps Indic\. Only)[^)]*\)", "", raw).strip()
    n = n.replace("(C)", "").strip()
    if n.startswith("London Victoria"):
        n = "Victoria"
    return NAME_FIXES.get(n, n)


def hhmm(v):
    v = (v or "").strip()
    if re.fullmatch(r"\d{4}", v):
        return v[:2] + ":" + v[2:]
    if re.fullmatch(r"\d{1,2}:\d{2}", v):
        return v.zfill(5)
    return "--:--"


def row(r):
    sched = hhmm(r.get("public_dep"))
    var, etd = r.get("variation_min"), r.get("etd")
    exp = hhmm(etd) if etd and re.search(r"\d", str(etd)) else sched
    if r.get("cancelled"):
        exp, status, level = "-", "CANCELLED", "cancelled"
    elif isinstance(var, int) and var >= LATE_MIN:
        status, level = "LATE +%d" % var, "late"
    elif isinstance(var, int) and var > 0:
        status, level = "+%d min" % var, "minor"
    elif isinstance(var, int) and var < 0:
        status, level = "Early", "ok"
    elif var in (0, None) and r.get("status") in ("on_time", None):
        status, level = "On time", "ok"
    else:
        status, level = "Check", "minor"
    return {"time": sched, "name": clean_name(r.get("destination")), "exp": exp,
            "plat": str(r.get("live_platform") or r.get("sched_platform") or "-"),
            "status": status, "level": level}


def board(feed):
    return [row(r) for r in feed.get("departures", [])[:ROWS]]


def fetch(kind):
    req = Request(BASE.format(kind), headers={"Accept": "application/json", "User-Agent": "OxtedDisplay/1.0"})
    with urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read(200000))
    if data.get("kind") != kind or "departures" not in data:
        raise ValueError("unexpected response shape for " + kind)
    return data


def build(arr, dep, now_utc):
    local = now_utc.astimezone(LONDON) if LONDON else now_utc
    return {"generated": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "updated": local.strftime("%H:%M"),
            "arrivals": board(arr), "departures": board(dep)}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "site/data.json"
    payload = build(fetch("arrivals"), fetch("departures"), datetime.now(timezone.utc))
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1)
    print("wrote", out, payload["updated"])
