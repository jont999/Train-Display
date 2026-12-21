import sys
from datetime import datetime, timezone
sys.path.insert(0, ".")
import build_data as b


def svc(sta=None, eta=None, std=None, etd=None, plat="1", origin="East Grinstead",
        dest="London Victoria", canc=False):
    return {"sta": sta, "eta": eta, "std": std, "etd": etd, "platform": plat, "isCancelled": canc,
            "origin": [{"locationName": origin}], "destination": [{"locationName": dest}]}


data = {"crs": "OXT", "generatedAt": "2026-12-18T15:40:00+00:00", "trainServices": [
    svc("15:53", "On time", "15:54", "15:56"),
    svc("16:01", "15:59", origin="London Victoria"),
    svc("16:19", "16:26", plat=None, origin="Uckfield"),
    svc("16:35", "Cancelled", canc=True),
    svc(std="16:40", etd="Delayed", dest="Uckfield"),
], "busServices": [svc("15:45", "On time", plat=None)]}
o = b.build(data, datetime(2026, 12, 18, 15, 40, tzinfo=timezone.utc))
a, d = o["arrivals"], o["departures"]
assert [r["time"] for r in a] == ["15:45", "15:53", "16:01", "16:19"]
assert a[0]["plat"] == "BUS"
assert a[1] == {"time": "15:53", "name": "East Grinstead", "exp": "15:53", "plat": "1",
                "status": "On time", "level": "ok"}
assert a[2]["name"] == "Victoria" and a[2]["status"] == "Early" and a[2]["exp"] == "15:59"
assert a[3]["status"] == "LATE +7" and a[3]["plat"] == "-"
assert d[0]["name"] == "Victoria" and d[0]["status"] == "+2 min"
assert d[1]["status"] == "DELAYED" and d[1]["exp"] == "-"

# Cancelled, and a delay that crosses midnight.
late = b.build({"generatedAt": "2026-12-18T23:50:00+00:00", "trainServices": [
    svc("00:10", "On time"), svc("23:58", "00:03"), svc("23:59", "Cancelled", canc=True)]},
    datetime(2026, 12, 18, 23, 50, tzinfo=timezone.utc))["arrivals"]
assert [r["time"] for r in late] == ["23:58", "23:59", "00:10"]
assert late[0]["status"] == "LATE +5"
assert late[1]["level"] == "cancelled" and late[1]["exp"] == "-"

empty = b.build({"generatedAt": "2026-12-18T02:00:00+00:00", "trainServices": None},
                datetime(2026, 12, 18, 2, 0, tzinfo=timezone.utc))
assert empty["arrivals"] == [] and empty["departures"] == []
assert o["updated"] == "15:40" and o["generated"] == "2026-12-18T15:40:00Z"
print("build_data tests passed")
