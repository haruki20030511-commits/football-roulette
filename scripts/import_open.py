import sys,json,hashlib
from pathlib import Path
from datetime import datetime,timezone
import duckdb
root=Path(sys.argv[1])
manifest_path=next(root.rglob("manifest.json"))
manifest=json.loads(manifest_path.read_text())
leagues={"ENG-PL":"Premier League","ESP-LL":"La Liga","DEU-BL":"Bundesliga","ITA-SA":"Serie A","FRA-L1":"Ligue 1"}
season="2026/27" if "2026/27" in manifest["seasons"] else "2025/26"
def read(table):
    meta=manifest["seasons"][season]["files"][table]
    path=manifest_path.parent/meta["path"]
    if hashlib.sha256(path.read_bytes()).hexdigest()!=meta["sha256"]:
        raise ValueError("Checksum mismatch")
    return duckdb.read_parquet(str(path))
players=[]
seen=set()
for row in read("squad").project("competition,club,player,player_qid,position,stint,source_lang,source_title,source_revid").fetchall():
    code,club,name,qid,pos,stint,lang,title,rev=row
    if code not in leagues or not name or not club: continue
    if season=="2026/27" and stint=="left_mid": continue
    key=(code,club,qid or name)
    if key in seen: continue
    seen.add(key)
    players.append(dict(id=qid or name,name=name,club=club,league=leagues[code],position=pos,source_lang=lang,source_title=title,source_revid=rev,stint=stint))
expected={(leagues[c],club) for c,club in read("club_season").project("competition,club").fetchall() if c in leagues}
actual={(p["league"],p["club"]) for p in players}
if not players or set(p["league"] for p in players)!=set(leagues.values()): raise ValueError("Missing league data")
out=dict(demo=False,season=season,updatedAt=datetime.now(timezone.utc).isoformat(),source="OpenFootballBase / Wikipedia contributors / Wikidata",license="CC BY-SA 4.0",sourceUrl="https://github.com/florentfougeres/OpenFootballBase-Data",partial=bool(expected-actual),missingClubs=sorted(expected-actual),players=players)
Path("players.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
print("Season:",season,"Players:",len(players),"Clubs:",len(actual),"Expected clubs:",len(expected))
