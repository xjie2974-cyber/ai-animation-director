"""Scope image influence by asset version and verify LibTV node order before generation."""
import argparse
import json
from pathlib import Path
import re

from battle import ROLES
from director import require

NODE = re.compile(r"i-[a-zA-Z0-9_-]+")


def bind_roles(shot, bindings):
    refs = shot["assets"]
    roles = shot["reference_roles"]
    require(isinstance(roles, dict) and len(refs) >= 1 and set(refs) == set(roles),
            "reference_roles must cover exactly the listed asset versions")
    lines, links, items = [], [], []
    used = set()
    for i, key in enumerate(refs, start=1):
        role = roles[key]
        require(role in ROLES, f"Unknown image role: {role}")
        label, scope = ROLES[role]
        node = None
        tag = f"参考图{i}"
        if bindings is not None:
            node = bindings.get(key)
            require(isinstance(node, str) and NODE.fullmatch(node) and node not in used,
                    f"Missing, invalid or duplicate LibTV image node for image {i}")
            used.add(node)
            links.extend(["--left", node])
            tag = "{{Node " + node + "}}"
        lines.append(f"{tag}只约束{label}的{scope}。")
        items.append(dict(index=i, asset=key, role=role, node=node))
    return "\n".join(lines), dict(images=items, left_args=links, bound=bindings is not None)


def verify(compiled, shot_id, node):
    target = next((s for s in compiled["shots"] if s["id"] == shot_id), None)
    require(target and target.get("mapping", {}).get("bound"), "Compile with --bindings first")
    params = node["data"]["params"]
    refs = [entry["node"] for entry in target["mapping"]["images"]]
    order = [entry.get("nodeId") for entry in params["imageList"]]
    require(order == refs, "Linked image order differs from the shot")
    for key in ("imageListOrder", "mixedListOrder"):
        if params.get(key):
            require(params[key] == refs, f"{key} does not match references")
    settings = params["settings"]
    require(params["model"].lower() == "magi-2" and params["modeType"] == "mixed2video"
            and not params.get("videoList") and not params.get("audioList")
            and params.get("count") == 1 and settings["ratio"] == compiled["ratio"]
            and int(settings["duration"]) == target["end"] - target["start"],
            "Unexpected model, media input, count, ratio or duration")
    expected = target["prompt"]
    numbered = expected
    for i, ref in enumerate(refs, start=1):
        numbered = numbered.replace("{{Node " + ref + "}}", "{{Image " + str(i) + "}}")
    actual = params["prompt"].replace("\r\n","\n").strip()
    require(actual in [v.replace("\r\n","\n").strip() for v in (expected,numbered)],
            "Prompt or image placeholders changed")
    return {"shot":shot_id, "node":node.get("nodeKey"), "images":len(refs), "verified":True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("compiled", type=Path)
    parser.add_argument("shot_id")
    parser.add_argument("node_json", type=Path)
    args = parser.parse_args()
    plan = json.loads(args.compiled.read_text(encoding="utf-8-sig"))
    node = json.loads(args.node_json.read_text(encoding="utf-8-sig"))
    print(json.dumps(verify(plan, args.shot_id, node)))

