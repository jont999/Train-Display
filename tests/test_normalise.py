import sys, json
from datetime import datetime
sys.path.insert(0, ".")
import push_to_seeedash as p

def rec(t, d, plat, var=0, etd=None, canc=False, st="on_time"):
    return {"public_dep": t, "destination": d, "live_platform": plat, "sched_platform": None,
            "variation_min": var, "etd": etd, "cancelled": canc, "status": st}

arr = {"departures": [rec("1553","East Grinstead","1"), rec("1601","Victoria (C) (Tps Indic. Only)","2"),
                       rec("1619","Uckfield",None,7,"16:26",st="late"), rec("1635","Central","2",0,None,True,"cancelled")], "kind":"arrivals"}
dep = {"departures": [rec("1536","Uckfield","1",-1,"15:35",st="early")], "kind":"departures"}
out = p.build(arr, dep, datetime(2026,12,18,15,40))
assert out["arr1_time"]=="15:53" and out["arr1_status"]=="On time" and out["arr1_plat"]=="1"
assert out["arr2_name"]=="Victoria", out["arr2_name"]
assert out["arr3_exp"]=="16:26" and out["arr3_status"]=="LATE +7" and out["arr3_plat"]=="-"
assert out["arr4_name"]=="London Bridge" and out["arr4_status"]=="CANCELLED" and out["arr4_exp"]=="-"
assert out["dep1_status"]=="Early" and out["dep2_time"]==""
assert out["updated"]=="15:40" and out["warning"]==""
print("all normalisation tests passed")
