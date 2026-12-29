"""Local production ledger. Costs are integer points, never floating prices."""
import argparse
import hashlib
import json
import shutil
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGES = {
    "keyart": "html-anime-cel",
    "duel": "action-scene-choreographer",
    "perspective": "film-cinematography-master",
    "drawn_fx": "html-anime-timing",
    "destruction": "seedance-vfx",
    "multiref": "storyboard-video-prompt-cy",
    "vfx": "cinematic-vfx-director anime-animation-production seedance-anime-action vfx-video lightning-energy-skill-vfx game-feel vfx-lightning",
    "original": "short-film-development shotloom-story skill-script video-storyboard-gen",
    "reference": "video-shot-breakdown video-prompt-reverse remix-reference-video-prompt",
    "style": "image-style-prompt-extractor style-distill image-art-direction",
    "cast": "anime-character-design-lab character-design character-sheet",
    "camera": "cinematography camera-blocking seedance-camera-presets seedance-lens-presets seedance-pacing-presets",
    "action": "action-choreography-reference",
    "magi": "magi2-prompt-guide-skill",
    "canvas": "jiadaolibtv-drama-director libtv-shortdrama-storyboard jd-ai-short-drama-libtv",
    "api": "libtv-skill-pro",
    "edit": "beat-sync-video-editor speed-ramp"
}

def route(stages):
    paths = {}
    for stage in stages:
        require(stage in STAGES,"Unknown stage")
        for name in STAGES[stage].split():
            path = ROOT.parent / name / "SKILL.md"
            if not path.exists():
                path = Path.home() / ".codex" / "skills" / name / "SKILL.md"
            paths[name] = str(path) if path.is_file() else None
    return paths

def require(condition, message):
    if not condition:
        raise SystemExit(message)

def points(value):
    require(type(value) is int and value >= 0, "Expected nonnegative integer points")
    return value

def digest(data):
    return hashlib.sha256(data).hexdigest()

def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def connect(folder, create=False):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "production.sqlite"
    require(create or path.is_file(), "Use init first or reopen the existing project")
    db = sqlite3.connect(path, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("BEGIN IMMEDIATE")
    if create:
        db.execute("CREATE TABLE IF NOT EXISTS budget(cap INTEGER, brief TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, canvas TEXT, node TEXT, fingerprint TEXT, held INTEGER, actual INTEGER, phase TEXT, task TEXT, evidence TEXT, UNIQUE(canvas,node))")
        db.execute("CREATE TABLE IF NOT EXISTS steps(name TEXT PRIMARY KEY, path TEXT, hash TEXT)")
    return db

def balance(db):
    cap = db.execute("SELECT cap FROM budget").fetchone()[0]
    spent, held = db.execute("SELECT COALESCE(SUM(actual),0), COALESCE(SUM(CASE WHEN actual IS NULL THEN held ELSE 0 END),0) FROM jobs").fetchone()
    return dict(cap=cap, confirmed=spent, reserved=held, available=cap-spent-held)

def lookup(db, job):
    row = db.execute("SELECT * FROM jobs WHERE id=?", (job,)).fetchone()
    require(row, "Unknown job")
    return row

def cli(*args):
    exe = shutil.which("libtv") or str(Path.home()/".libtv"/"libtv.exe")
    result = subprocess.run([exe,*args], check=True, stdout=subprocess.PIPE, encoding="utf-8")
    return json.loads(result.stdout)

def inspect_node(canvas, node):
    result = cli("node",node,"-p",canvas)
    require(result.get("nodeKey")==node,"Wrong node")
    return result["data"]

def fingerprint(data):
    p = data["params"]
    require(data["type"]=="video" and str(p["model"]).lower()=="magi-2", "Only MAGI-2 video supported for automated dispatch")
    require(p.get("count")==1 and not p.get("videoList") and not p.get("audioList"), "Only one output, text or stills only")
    require(p.get("modeType") in ("mixed2video","text2video"),"Check input mode")
    duration = int(p["settings"]["duration"])
    require(4<=duration<=30 and str(duration)==str(p["settings"]["duration"]), "Invalid duration")
    require(not data.get("url") and not data.get("taskInfo"), "Use a fresh node with no task history")
    return digest(json.dumps(data,ensure_ascii=False,sort_keys=True).encode()),duration

def register(db, args):
    require(args.id and args.canvas and args.node and not any(x.startswith("-") for x in (args.canvas,args.node)), "Bad ID")
    require(not db.execute("SELECT 1 FROM jobs WHERE id=? OR (canvas=? AND node=?)",(args.id,args.canvas,args.node)).fetchone(),"Duplicate job or node. Check status")
    required = points(args.maximum)
    require(required>0 and args.evidence.strip(),"Need a verified maximum and source")
    require(required<=balance(db)["available"],"Over budget")
    db.execute("INSERT INTO jobs VALUES (?,?,?,?,?,NULL,?,NULL,?)",(args.id,args.canvas,args.node,args.hash,required,"pending",args.evidence))
    db.commit()

def record(db, job, task):
    require(task.get("taskId"),"Unknown remote outcome. Hold retained")
    state = "generated" if str(task.get("status"))=="2" else "check_remote"
    current=lookup(db,job)
    require(not current["task"] or current["task"]==str(task["taskId"]), "Conflicting task ID")
    db.execute("UPDATE jobs SET phase=?,task=? WHERE id=?",(state,str(task["taskId"]),job))

def checkpoint(db, args):
    path=args.file.resolve()
    db.execute("INSERT OR REPLACE INTO steps VALUES (?,?,?)",(args.name,str(path),file_hash(path)))

def asset(folder,args):
    require(args.file.is_file() and args.traits.strip(),"Need file and continuity notes")
    sig=file_hash(args.file)
    card=dict(name=args.name,traits=args.traits,sha256=sig,ext=args.file.suffix)
    payload=json.dumps(card,ensure_ascii=False,sort_keys=True).encode()
    key=digest(payload)
    dest=folder/"assets"/key
    dest.mkdir(parents=True,exist_ok=True)
    media=dest/("source"+args.file.suffix)
    if not media.exists():
        shutil.copyfile(args.file,media)
    require(file_hash(media)==sig,"Corrupt asset")
    (dest/"card.json").write_bytes(payload)
    return dict(version=key,path=str(media),**card)

def execute(a):
    folder=a.project.resolve()
    op=a.command
    if op=="route":
        return route(a.stages or STAGES)
    if op=="estimate":
        require(a.seconds>0 and a.refs>=0 and a.count>0,"Invalid input")
        import math
        return {"estimated_only":math.ceil((a.seconds+a.refs)*points(a.rate)*a.count)}
    if op=="asset":
        return asset(folder,a)
    if op=="library":
        cards=[]
        for path in folder.glob("assets/*/card.json"):
            card=json.loads(path.read_bytes())
            media=path.parent/("source"+card["ext"])
            cards.append(dict(**card,version=path.parent.name,path=str(media),valid=digest(path.read_bytes())==path.parent.name and media.is_file() and file_hash(media)==card["sha256"]))
        return cards
    if op in ("inspect","submit"):
        data=inspect_node(a.canvas,a.node)
        sig,seconds=fingerprint(data)
        if op=="inspect":
            return dict(hash=sig,seconds=seconds,settings=data["params"]["settings"],references=len(data["params"].get("imageList",[])))
        require(a.hash==sig and a.authorized,"Node changed or missing authorization")
    db=connect(folder,op=="init")
    with db:
        if op=="init":
            require(not db.execute("SELECT 1 FROM budget").fetchone(),"Project exists. Use status")
            db.execute("INSERT INTO budget VALUES (?,?)",(points(a.cap),a.brief))
        elif op=="done":
            checkpoint(db,a)
        elif op=="reserve":
            a.canvas="external"
            a.node=a.id
            a.hash=""
            register(db,a)
        elif op=="submit":
            register(db,a)
            # Persist the hold BEFORE any network side effect. Never retry a submission.
            result=cli("node",a.node,"-p",a.canvas,"--run")
            require(result.get("nodeKey")==a.node,"Unexpected response. Hold retained")
            db.execute("BEGIN IMMEDIATE")
            record(db,a.id,result)
        elif op=="recover":
            job=lookup(db,a.id)
            require(job["actual"] is None and job["canvas"]!="external","Use original external receipt or settled record")
            info=inspect_node(job["canvas"],job["node"]).get("taskInfo") or {}
            record(db,a.id,info)
        elif op=="settle":
            job=lookup(db,a.id)
            require(job["actual"] is None and a.receipt.strip(),"Already settled or no receipt")
            require(job["task"] or a.closed,"Check remote task first. Use --closed only with final provider confirmation")
            require(job["phase"]=="generated" or a.closed,"Remote task unresolved")
            db.execute("UPDATE jobs SET actual=?,evidence=evidence||?,phase=? WHERE id=?",
                       (points(a.actual)," | "+a.receipt,"settled" if job["phase"]=="generated" else "closed",a.id))
        return dict(budget=balance(db),brief=db.execute("SELECT brief FROM budget").fetchone()[0],
                    jobs=[dict(row) for row in db.execute("SELECT * FROM jobs")],
                    steps=[dict(**row,valid=Path(row["path"]).is_file() and file_hash(Path(row["path"]))==row["hash"]) for row in db.execute("SELECT * FROM steps")])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--project",type=Path,required=True)
    sub=p.add_subparsers(dest="command",required=True)
    route_cmd=sub.add_parser("route")
    route_cmd.add_argument("stages",nargs="*")
    init=sub.add_parser("init")
    init.add_argument("cap",type=int)
    init.add_argument("brief")
    sub.add_parser("status")
    sub.add_parser("library")
    for name in ("asset","done"):
        step=sub.add_parser(name)
        step.add_argument("name")
        step.add_argument("file",type=Path)
        if name=="asset":
            step.add_argument("traits")
    estimate=sub.add_parser("estimate")
    estimate.add_argument("seconds",type=int)
    estimate.add_argument("rate",type=int)
    estimate.add_argument("--refs",type=float,default=0)
    estimate.add_argument("--count",type=int,default=1)
    for name in ("inspect","submit"):
        cmd=sub.add_parser(name)
        cmd.add_argument("canvas")
        cmd.add_argument("node")
        if name=="submit":
            cmd.add_argument("id")
            cmd.add_argument("hash")
            cmd.add_argument("maximum",type=int)
            cmd.add_argument("evidence")
            cmd.add_argument("--authorized",action="store_true",required=True)
    reserve=sub.add_parser("reserve")
    reserve.add_argument("id")
    reserve.add_argument("maximum",type=int)
    reserve.add_argument("evidence")
    reserve.add_argument("--authorized",action="store_true",required=True)
    sub.add_parser("recover").add_argument("id")
    settle=sub.add_parser("settle")
    settle.add_argument("id")
    settle.add_argument("actual",type=int)
    settle.add_argument("receipt")
    settle.add_argument("--closed",action="store_true")
    print(json.dumps(execute(p.parse_args()),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()



