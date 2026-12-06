import os,json,urllib.request,time
from pathlib import Path
from datetime import datetime,timezone
KEY=os.environ["API_FOOTBALL_KEY"]
LIMIT=80
used=0
def api(path):
    global used
    if used>=LIMIT: raise RuntimeError("Local request budget exhausted")
    used+=1
    req=urllib.request.Request("https://v3.football.api-sports.io/"+path,headers={"x-apisports-key":KEY})
    with urllib.request.urlopen(req,timeout=30) as r:
        d=json.load(r)
    if d.get("errors"): raise RuntimeError("API returned errors")
    time.sleep(6.2)
    return d["response"]
statefile=Path("collection-state.json")
state=json.loads(statefile.read_text()) if statefile.exists() else {"teams":{},"done":[],"players":[]}
# Initial scope: five major European leagues, current season when available.
leagues={39:"Premier League",140:"La Liga",78:"Bundesliga",135:"Serie A",61:"Ligue 1"}
def save():
    statefile.write_text(json.dumps(state,ensure_ascii=False,indent=2))
    if state["players"]:
        Path("players.json").write_text(json.dumps({"demo":False,"updatedAt":datetime.now(timezone.utc).isoformat(),"players":state["players"],"partial":len(state["done"])<len(state["teams"])},ensure_ascii=False,indent=2))
status=api("status")
# Status endpoint returns an object.
quota=status.get("requests",{})
LIMIT=min(80,max(0,int(quota.get("limit_day",100))-int(quota.get("current",0))-5))
try:
    for lid,name in leagues.items():
        if any(t["league"]==name for t in state["teams"].values()): continue
        info=api(f"leagues?id={lid}&current=true")
        if not info: continue
        season=next(s["year"] for s in info[0]["seasons"] if s["current"])
        for item in api(f"teams?league={lid}&season={season}"):
            t=item["team"]
            state["teams"][str(t["id"])]={"club":t["name"],"league":name}
        save()
    for tid,t in state["teams"].items():
        if tid in state["done"] or used>=LIMIT: continue
        squad=api(f"players/squads?team={tid}")
        if not squad or not squad[0].get("players"): continue
        for p in squad[0]["players"]:
            state["players"].append({"id":p["id"],"name":p["name"],**t,"position":p.get("position")})
        state["done"].append(tid)
        save()
except Exception as e:
    print("Collection paused:",type(e).__name__,str(e))
    save()
    raise
print("Teams completed:",len(state["done"]),"/",len(state["teams"]))
