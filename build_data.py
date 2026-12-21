"""
Builds site/data.json for the Oxted display page.

Run by GitHub Actions (see .github/workflows/pages.yml).
Reads National Rail's Live Arrival and Departure Boards from the Rail Data
Marketplace. Needs the product's consumer key in the RDM_API_KEY environment
variable (a GitHub Actions secret). Never put the key in this repository.
"""
import json, os, re, sys
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

try:
    from zoneinfo import ZoneInfo
    LONDON = ZoneInfo("Europe/London")
except Exception:  # pragma: no cover
    LONDON = None

# The product's "Specification" tab on raildata.org.uk shows the exact URL.
# Set RDM_BASE_URL if yours differs from this one.
BASE = ("https://api1.raildata.org.uk/"
        "1010-live-arrival-and-departure-boards-arr-and-dep1_1/LDBWS/api/20220120")
CRS = "OXT"
ROWS = 4
LATE_MIN = 5


def clean_name(places):
    """Turns the feed's origin or destination list into one short name."""
    names = [p.get("locationName") for p in places or [] if p.get("locationName")]
    if not names:
        return "?"
    short = ["Victoria" if n == "London Victoria" else n for n in names]
    return " & ".join(short)


def mins(v):
    m = re.fullmatch(r"(\d{2}):(\d{2})", v or "")
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def row(service, sched, expected, places, bus=False):
    exp, status, level = sched, "Check", "minor"
    text = (expected or "").strip()
    if service.get("isCancelled") or text == "Cancelled":
        exp, status, level = "-", "CANCELLED", "cancelled"
    elif text == "On time":
        status, level = "On time", "ok"
    elif text == "Delayed":
        exp, status, level = "-", "DELAYED", "late"
    elif mins(text) is not None:
        # Wrap so that 23:58 to 00:03 counts as +5, not -1435.
        diff = (mins(text) - mins(sched) + 720) % 1440 - 720
        exp = text
        if diff >= LATE_MIN:
            status, level = "LATE +%d" % diff, "late"
        elif diff > 0:
            status, level = "+%d min" % diff, "minor"
        elif diff < 0:
            status, level = "Early", "ok"
        else:
            status, level = "On time", "ok"
    return {"time": sched, "name": clean_name(places), "exp": exp,
            "plat": "BUS" if bus else str(service.get("platform") or "-"),
            "status": status, "level": level}


def board(data, sched_key, expected_key, places_key):
    """Trains and replacement buses that have a time for this direction, soonest first."""
    now = mins(data.get("generatedAt", "")[11:16]) or 0
    found = []
    for key, bus in (("trainServices", False), ("busServices", True)):
        for s in data.get(key) or []:
            sched = s.get(sched_key)
            if mins(sched) is None:
                continue
            # Minutes from now, allowing for late trains and midnight.
            order = (mins(sched) - now + 180) % 1440
            found.append((order, row(s, sched, s.get(expected_key), s.get(places_key), bus)))
    found.sort(key=lambda pair: pair[0])
    return [r for _, r in found[:ROWS]]


def fetch():
    key = os.environ.get("RDM_API_KEY", "").strip()
    if not key:
        sys.exit("RDM_API_KEY is not set. Add it under Settings > Secrets and variables > Actions.")
    base = (os.environ.get("RDM_BASE_URL") or BASE).rstrip("/")
    query = urlencode({"numRows": 10, "timeWindow": 120})
    req = Request("%s/GetArrDepBoardWithDetails/%s?%s" % (base, CRS, query),
                  headers={"x-apikey": key, "Accept": "application/json", "User-Agent": "OxtedDisplay/1.0"})
    with urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read(2000000))
    if data.get("crs") != CRS or not data.get("generatedAt"):
        raise ValueError("unexpected response shape")
    return data


def build(data, now_utc):
    local = now_utc.astimezone(LONDON) if LONDON else now_utc
    return {"generated": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "updated": local.strftime("%H:%M"),
            "arrivals": board(data, "sta", "eta", "origin"),
            "departures": board(data, "std", "etd", "destination")}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "site/data.json"
    payload = build(fetch(), datetime.now(timezone.utc))
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1)
    print("wrote", out, payload["updated"])
