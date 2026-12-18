import sys
from datetime import datetime, timezone
sys.path.insert(0, ".")
import build_data as b

def rec(t, d, plat, var=0, etd=None, canc=False, st="on_time"):
    return {"public_dep": t, "destination": d, "live_platform": plat, "sched_platform": None,
            "variation_min": var, "etd": etd, "cancelled": canc, "status": st}

arr = {"departures": [rec("1553","East Grinstead","1"), rec("1601","Victoria (C) (Tps Indic. Only)","2"),
                       rec("1619","Uckfield",None,7,"16:26",st="late"), rec("1635","Central","2",0,None,True,"cancelled")]}
dep = {"departures": [rec("1536","Uckfield","1",2,"15:38",st="late")]}
o = b.build(arr, dep, datetime(2026,12,18,15,40,tzinfo=timezone.utc))
a = o["arrivals"]
assert a[0] == {"time":"15:53","name":"East Grinstead","exp":"15:53","plat":"1","status":"On time","level":"ok"}
assert a[1]["name"] == "Victoria"
assert a[2]["status"] == "LATE +7" and a[2]["level"] == "late" and a[2]["plat"] == "-" and a[2]["exp"] == "16:26"
assert a[3]["name"] == "London Bridge" and a[3]["level"] == "cancelled" and a[3]["exp"] == "-"
assert o["departures"][0]["status"] == "+2 min" and len(o["departures"]) == 1
assert o["updated"] == "15:40" and o["generated"] == "2026-12-18T15:40:00Z"
print("build_data tests passed")
