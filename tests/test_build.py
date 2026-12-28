import contextlib, io, sys
from datetime import datetime, timezone
sys.path.insert(0, ".")
import build_data as b

def rec(t, d, plat, var=0, etd=None, canc=False, st="on_time"):
    return {"public_dep": t, "destination": d, "live_platform": plat, "sched_platform": None,
            "variation_min": var, "etd": etd, "cancelled": canc, "status": st}

arr = {"departures": [rec("1553","East Grinstead","1"), rec("1601","Victoria (C) (Tps Indic. Only)","2"),
                       rec("1619","Uckfield",None,7,"16:26",st="late"), rec("1635","Central","2",0,None,True,"cancelled")]}
dep = {"departures": [rec("1536","Uckfield","1",2,"15:38",st="late")]}
o = b.payload_for("railinfo.uk", b.board(arr), b.board(dep), datetime(2026,12,18,15,40,tzinfo=timezone.utc))
a = o["arrivals"]
assert a[0] == {"time":"15:53","name":"East Grinstead","exp":"15:53","plat":"1","status":"On time","level":"ok"}
assert a[1]["name"] == "Victoria"
assert a[2]["status"] == "LATE +7" and a[2]["level"] == "late" and a[2]["plat"] == "-" and a[2]["exp"] == "16:26"
assert a[3]["name"] == "London Bridge" and a[3]["level"] == "cancelled" and a[3]["exp"] == "-"
assert o["departures"][0]["status"] == "+2 min" and len(o["departures"]) == 1
assert o["updated"] == "15:40" and o["generated"] == "2026-12-18T15:40:00Z"

# --- raildata.org.uk ---
def svc(sta=None, eta=None, std=None, etd=None, org="Uckfield", dst="London Bridge", **kw):
    return dict({"sta": sta, "eta": eta, "std": std, "etd": etd, "platform": "1", "isCancelled": False,
                 "origin": [{"locationName": org}], "destination": [{"locationName": dst}]}, **kw)

def prev(*times):
    return {"previousCallingPoints": [{"callingPoint": [{"locationName": "x", "st": t, "et": "On time"} for t in times]}]}

feed = {"crs": "OXT", "trainServices": [
    svc("15:53", "On time", "15:54", "15:56", **prev("15:02", "15:20")),                                   # through train: both lists
    svc("16:01", "16:08", org="London Victoria", platform=None),                 # terminates here
    svc(std="16:10", etd="Delayed", dst="London Victoria"),                      # starts here
    svc("16:19", "Cancelled", "16:20", "Cancelled", isCancelled=True),
    svc("23:58", "00:04", "00:01", "23:59")]}                                    # crosses midnight
A, D = b.raildata_boards(feed)
assert A[0] == {"time":"15:53","name":"Uckfield","exp":"15:53","plat":"1","status":"On time","level":"ok","dep":"15:02"}
assert A[1]["dep"] == "--:--" and "dep" not in D[0]          # no earlier stops, and departures are unchanged
assert b.origin_departure({"previousCallingPoints": [[{"st": "16:40"}]]}) == "16:40"   # list form
assert b.origin_departure({"previousCallingPoints": None}) == "--:--"
assert D[0] == {"time":"15:54","name":"London Bridge","exp":"15:56","plat":"1","status":"+2 min","level":"minor"}
assert (A[1]["name"], A[1]["exp"], A[1]["plat"], A[1]["status"]) == ("Victoria", "16:08", "-", "LATE +7")
assert (D[1]["name"], D[1]["exp"], D[1]["status"], D[1]["level"]) == ("Victoria", "16:10", "DELAYED", "late")
assert (A[2]["exp"], A[2]["level"]) == ("-", "cancelled")
assert (A[3]["status"], D[3]["status"]) == ("LATE +6", "Early")
assert len(A) == len(D) == 4
assert b.raildata_boards({"crs": "OXT", "trainServices": None}) == ([], [])

want = b.raildata_url("")
root = want.split("/OXT?")[0]
for raw in (root, root + "/", root + "/{crs}", root + "/OXT", root + "/OXT?numRows=3"):
    assert b.raildata_url(raw) == want, raw

# Source selection: use National Rail when it works, otherwise fall back
calls = []
def fake(url, key=None, tries=2):
    calls.append((url, key))
    if "raildata" in url:
        if isinstance(reply, Exception): raise reply
        return reply
    return dict(arr if "arrivals" in url else dep, kind="arrivals" if "arrivals" in url else "departures")
b.get_json = fake
b.os.environ.pop("RAILDATA_URL", None)
b.os.environ["RAILDATA_API_KEY"] = "test"
with contextlib.redirect_stdout(io.StringIO()):  # hide the expected fallback warnings
    reply = feed
    assert b.load_boards()[0] == "raildata.org.uk" and calls == [(want, "test")]
    for reply in (OSError("down"), {"fault": "bad key"}):
        calls.clear()
        assert b.load_boards()[0] == "railinfo.uk"
        assert all(k is None for u, k in calls if "railinfo" in u)   # key never sent to the fallback
    b.os.environ["RAILDATA_API_KEY"] = ""
    calls.clear()
    assert b.load_boards()[0] == "railinfo.uk" and len(calls) == 2
print("build_data tests passed")
