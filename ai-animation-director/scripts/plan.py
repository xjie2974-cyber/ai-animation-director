"""Build a reviewable shot manifest and resume queue. No remote calls."""
import argparse
import json
from pathlib import Path
from director import balance, connect, file_hash, points, require, route, digest
from battle import compile_direction, stages_for
from reference_map import bind_roles

def original_prompt(shot):
    beats = shot.get("beats")
    require(isinstance(beats, list) and beats, "Original shot needs timed beats")
    cursor = 0
    lines = [shot["prompt"].strip()]
    for beat in beats:
        end = beat.get("end")
        require(type(end) in (int, float) and cursor < end <= shot["seconds"],
                "Beat times must increase within the shot")
        parts = []
        for key in ("action", "camera", "sound"):
            text = beat.get(key)
            require(isinstance(text, str) and text.strip(), "Missing beat field: " + key)
            parts.append(text.strip())
        lines.extend([f"{cursor:g}–{end:g}秒", "。".join(parts)])
        cursor = end
    require(cursor == shot["seconds"], "Incomplete shot timeline")
    return "\n".join(lines)

def compile_plan(project, doc, bindings=None):
    db = connect(project)
    with db:
        budget = balance(db)
        jobs = {row["id"]: row for row in db.execute("SELECT * FROM jobs")}
        steps = {row["name"]: row for row in db.execute("SELECT * FROM steps")}
    stages = doc.get("stages") or ["cast","camera","action","magi","canvas","edit"]
    original = doc.get("mode") == "original" or "original" in stages
    if any(s.get("events") for s in doc.get("shots", [])) and "vfx" not in stages:
        stages = [*stages, "vfx"]
    if original:
        stages = ["original"] + [s for s in stages if s not in ("reference","original")]
    routes = route([*stages, *stages_for(doc)])
    scene = {}
    library = Path(doc.get("library",project)).resolve()
    ratio = doc["ratio"]
    require(ratio in ("16:9","9:16","4:3","3:4","1:1","21:9"),"Unsupported ratio")
    shots = doc["shots"]
    require(isinstance(shots,list) and shots, "Need at least one shot")
    ids = set()
    anchors = {}
    queue = []
    total = 0
    duration = 0
    unbound = []
    for shot in shots:
        name = shot["id"]
        require(isinstance(name,str) and name.strip() and name not in ids,"Missing or repeated shot ID")
        ids.add(name)
        seconds = shot["seconds"]
        require(type(seconds) is int and 4<=seconds<=30,"MAGI-2 duration must be 4 to 30 seconds")
        require(shot["prompt"].strip(),"Missing direction")
        prompt = original_prompt(shot) if original else shot["prompt"]
        if shot.get("new_scene"):
            scene.clear()
        extra, review = compile_direction(doc, shot, scene)
        if extra:
            prompt += "\n\n" + extra
        if shot.get("events"):
            from fx_prompt import direction
            prompt += "\n\n" + direction(shot["events"], seconds, doc.get("fps", 25))
        refs = []
        for key in shot.get("assets",[]):
            require(len(key)==64 and all(x in "0123456789abcdef" for x in key),"Invalid asset version")
            folder = library/"assets"/key
            payload = (folder/"card.json").read_bytes()
            require(digest(payload)==key,"Asset card changed")
            card = json.loads(payload)
            path = folder/("source"+card["ext"])
            require(path.suffix.lower() in {".png",".jpg",".jpeg",".webp"},"Use stills only")
            require(file_hash(path)==card["sha256"],"Asset changed")
            anchors[key] = {"file":str(path),"traits":card["traits"],"name":card["name"]}
            refs.append(key)
        require(len(refs)<=10 and len(set(refs))==len(refs),"Check image count or duplicates")
        mapping = None
        if "reference_roles" in shot:
            require(refs and "{{Node " not in prompt and "{{Image " not in prompt,
                    "Use assets with automatic role mapping, without manual node tags")
            prefix, mapping = bind_roles(shot, bindings)
            if not mapping["bound"]:
                unbound.append(name)
            prompt = prefix + "\n" + prompt
        require(len(prompt) <= 15000, "Shorten the MAGI-2 prompt")
        identity = [shot,ratio]
        if extra or mapping:
            identity.append(prompt)
        if shot.get("events"):
            identity.append(prompt)
        if original:
            identity.extend(["original",prompt])
        fingerprint = digest(json.dumps(identity,sort_keys=True,ensure_ascii=False).encode())
        checkpoint = name+"-"+fingerprint[:12]
        existing = steps.get(checkpoint)
        completed = existing and Path(existing["path"]).is_file() and file_hash(Path(existing["path"]))==existing["hash"]
        cost = points(shot["maximum"]) if "maximum" in shot else None
        state = "ready_for_review"
        if completed:
            state = "local_verified"
        elif name in jobs:
            state = "recover_or_review"
        elif cost is None:
            state = "quote_missing"
        else:
            total += cost
        queue.append(dict(id=name,start=duration,end=duration+seconds,state=state,checkpoint=checkpoint,
                          maximum=cost,assets=refs,prompt=prompt))
        if mapping:
            queue[-1]["mapping"] = mapping
        if review:
            queue[-1]["review"] = review
        duration += seconds
    if doc.get("single_take"):
        require(len(queue)==1,"Single take needs one shot")
    if "seconds" in doc:
        require(duration==doc["seconds"],"Timeline mismatch")
    return dict(routes=routes,assets=anchors,shots=queue,seconds=duration,ratio=ratio,
                unbound_shots=unbound, design_fps=doc.get("fps",25),
                budget=budget,known_new_maximum=total,
                budget_ready=total<=budget["available"] and all(
                    q["state"] in ("local_verified","ready_for_review") for q in queue))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("project",type=Path)
    p.add_argument("manifest",type=Path)
    p.add_argument("--bindings",type=Path,help="JSON mapping asset version to LibTV image node ID")
    args=p.parse_args()
    spec=json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    bindings = json.loads(args.bindings.read_text(encoding="utf-8-sig")) if args.bindings else None
    print(json.dumps(compile_plan(args.project,spec,bindings),ensure_ascii=False,indent=2))

