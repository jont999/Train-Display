"""
Builds site/data.json for the Oxted display page.

Run by GitHub Actions every 5 minutes (see .github/workflows/pages.yml).

Main source: National Rail Live Arrival and Departure Boards (raildata.org.uk).
    RAILDATA_API_KEY  the product's Consumer key. Keep it in a GitHub secret.
    RAILDATA_URL      optional, endpoint from the product's Specification tab.
Fallback: the public railinfo.uk boards, used if there is no key or the call fails.

railinfo.uk arrivals feed mapping (verified against National Rail on 18 Dec 2026):
    public_dep  = scheduled ARRIVAL time (HHMM)
    destination = ORIGIN station
    etd         = expected time
The array in both railinfo.uk feeds is named "departures".
"""
import json, os, re, sys, time
from datetime import datetime, timezone
from urllib.request import Request, urlopen

try:
    from zoneinfo import ZoneInfo
    LONDON = ZoneInfo("Europe/London")
except Exception:  # pragma: no cover
    LONDON = None

BASE = "https://api.railinfo.uk/boards/OXT/{}?limit=8"
CRS = "OXT"
RAILDATA_DEFAULT = ("https://api1.raildata.org.uk/1010-live-arrival-and-departure-boards-arr-and-dep1_1"
                    "/LDBWS/api/20220120/GetArrDepBoardWithDetails/" + CRS)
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


def get_json(url, key=None, tries=2):
    req = Request(url, headers={"Accept": "application/json", "User-Agent": "OxtedDisplay/1.0"})
    if key:
        req.add_unredirected_header("x-apikey", key)  # never forwarded to another host
    for attempt in range(tries):
        try:
            with urlopen(req, timeout=20) as resp:
                return json.loads(resp.read(2000000))
        except (OSError, ValueError):
            if attempt == tries - 1:
                raise
            time.sleep(3)


def fetch(kind):
    data = get_json(BASE.format(kind))
    if data.get("kind") != kind or "departures" not in data:
        raise ValueError("unexpected response shape for " + kind)
    return data


def raildata_url(raw):
    """Accept the endpoint as copied from the Specification tab, with or without the station."""
    url = (raw or "").strip().split("?")[0].rstrip("/") or RAILDATA_DEFAULT
    if not url.startswith("https://"):
        raise ValueError("RAILDATA_URL must start with https://")
    url = re.sub(r"\{[^}]*\}$", CRS, url)
    if not url.endswith("/" + CRS):
        url += "/" + CRS
    return url + "?numRows=10&timeWindow=120"


def raildata_row(s, sched_key, est_key, place_key):
    sched, est = hhmm(s.get(sched_key)), (s.get(est_key) or "").strip()
    names = [clean_name(p.get("locationName")) for p in s.get(place_key) or []]
    exp, status, level = sched, "On time", "ok"
    est_time = hhmm(est.rstrip("*"))  # "*" marks an uncertain estimate
    if s.get("isCancelled") or est.lower() == "cancelled":
        exp, status, level = "-", "CANCELLED", "cancelled"
    elif est.lower() == "delayed":
        status, level = "DELAYED", "late"  # no estimate given, so keep the scheduled time
    elif est_time != "--:--" and sched != "--:--":
        exp = est_time
        mins = [int(t[:2]) * 60 + int(t[3:]) for t in (sched, est_time)]
        var = (mins[1] - mins[0] + 720) % 1440 - 720  # handles trains either side of midnight
        if var >= LATE_MIN:
            status, level = "LATE +%d" % var, "late"
        elif var > 0:
            status, level = "+%d min" % var, "minor"
        elif var < 0:
            status = "Early"
    elif est.lower() != "on time":
        status, level = "Check", "minor"
    return {"time": sched, "name": " & ".join(names) or "?", "exp": exp,
            "plat": str(s.get("platform") or "-"), "status": status, "level": level}


def origin_departure(s):
    """Scheduled departure from the train's first stop, the time Christina knows it by."""
    for group in s.get("previousCallingPoints") or []:
        points = group.get("callingPoint") if isinstance(group, dict) else group
        for p in points or []:
            t = hhmm(p.get("st"))
            if t != "--:--":
                return t
    return "--:--"


def raildata_boards(data):
    """Split the combined board. A through train has both times, so it is on both lists."""
    if data.get("crs") != CRS:
        raise ValueError("unexpected response shape from raildata.org.uk")
    trains = data.get("trainServices") or []  # null when no trains are due
    return ([dict(raildata_row(s, "sta", "eta", "origin"), dep=origin_departure(s))
             for s in trains if s.get("sta")][:ROWS],
            [raildata_row(s, "std", "etd", "destination") for s in trains if s.get("std")][:ROWS])


def load_boards():
    """Return (source, arrivals, departures), trying National Rail first."""
    key = os.environ.get("RAILDATA_API_KEY", "").strip()
    if key:
        try:
            return ("raildata.org.uk",) + raildata_boards(get_json(raildata_url(os.environ.get("RAILDATA_URL")), key))
        except Exception as e:
            # "::warning::" shows on the GitHub Actions run page. The key is not in these errors.
            print("::warning::raildata.org.uk failed, using railinfo.uk: %s %s" % (type(e).__name__, getattr(e, "code", "")))
    else:
        print("::warning::RAILDATA_API_KEY is not set, using railinfo.uk")
    return "railinfo.uk", board(fetch("arrivals")), board(fetch("departures"))


def payload_for(source, arrivals, departures, now_utc):
    local = now_utc.astimezone(LONDON) if LONDON else now_utc
    return {"generated": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "updated": local.strftime("%H:%M"),
            "source": source, "arrivals": arrivals, "departures": departures}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "site/data.json"
    payload = payload_for(*load_boards(), datetime.now(timezone.utc))
    with open(out, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1)
    print("wrote", out, payload["updated"], "from", payload["source"])
    for kind in ("arrivals", "departures"):  # shown in the workflow log, for checking
        for r in payload[kind]:
            print(" ", kind, r["time"], r["name"], "| dep", r.get("dep", "n/a"), "| exp", r["exp"], "| plat", r["plat"], "|", r["status"])
    if payload["source"] == "raildata.org.uk" and payload["arrivals"] and \
            all(r["dep"] == "--:--" for r in payload["arrivals"]):
        print("::warning::No departure times found in the arrivals. Check previousCallingPoints in the feed.")
