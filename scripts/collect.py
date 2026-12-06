import os,json,urllib.request,time
from pathlib import Path
from datetime import datetime,timezone
KEY=os.environ["API_FOOTBALL_KEY"]
SEASON=2025
LIMIT=80
used=0
leagues={39:"Premier League",140:"La Liga",78:"Bundesliga",135:"Serie A",61:"Ligue 1"}
def api(path):
    global used
    if used>=LIMIT: raise RuntimeError("Local request budget exhausted")
    used+=1
    req=urllib.request.Request("https://v3.football.api-sports.io/"+path,headers={"x-apisports-key":KEY})
    with urllib.request.urlopen(req,timeout=30) as r:
        d=json.load(r)
    if d.get("errors"): raise RuntimeError("API errors: "+str(d["errors"]).replace(KEY,"[redacted]"))
    time.sleep(6.2)
    return d
statefile=Path("collection-state.json")
state=json.loads(statefile.read_text()) if statefile.exists() else {}
if state.get("season")!=SEASON: state={"season":SEASON,"pages":{},"done":[],"players":[]}
def save():
    statefile.write_text(json.dumps(state,ensure_ascii=False,indent=2))
    if state["players"]:
        Path("players.json").write_text(json.dumps({"demo":False,"season":SEASON,"updatedAt":datetime.now(timezone.utc).isoformat(),"players":state["players"],"partial":len(state["done"])<len(leagues)},ensure_ascii=False,indent=2))
status=api("status")["response"]
quota=status.get("requests",{})
LIMIT=min(80,max(0,int(quota.get("limit_day",100))-int(quota.get("current",0))-5))
try:
    for lid,name in leagues.items():
        k=str(lid)
        if k in state["done"]: continue
        while used<LIMIT:
            page=state["pages"].get(k,1)
            d=api(f"players?league={lid}&season={SEASON}&page={page}")
            for item in d["response"]:
                p=item["player"]
                for s in item["statistics"]:
                    if s["league"]["id"]!=lid: continue
                    t=s["team"]
                    record={"id":p["id"],"name":p["name"],"club":t["name"],"league":name,"position":s["games"].get("position")}
                    if record not in state["players"]: state["players"].append(record)
            state["pages"][k]=page+1
            if page>=d["paging"]["total"]:
                state["done"].append(k)
                save()
                break
            save()
except Exception:
    save()
    raise
print("Players:",len(state["players"]),"Leagues completed:",len(state["done"]))
