"""Compare planned exchange timing with the delivered video, without altering it."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from director import require


def review(plan, shot_id, movie, target):
    shot = next((s for s in plan["shots"] if s["id"] == shot_id), None)
    require(shot and shot.get("review"), "No combat cues for this shot")
    cap = cv2.VideoCapture(str(movie))
    rate = cap.get(cv2.CAP_PROP_FPS)
    count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    require(rate > 0 and count, "Cannot decode video")
    design = plan["design_fps"]
    target.mkdir(parents=True, exist_ok=True)
    report = []
    try:
        for index, cue in enumerate(shot["review"], 1):
            frames = [round(frame * rate / design) for frame in cue["check"]]
            hit = frames[2]
            radius = max(3, round(.25 * rate))
            window = set(range(max(0, hit-radius), min(count, hit+radius+1)))
            require(all(0 <= f < count for f in frames), "Clip too short for planned contact")
            images = {}
            mono = []
            for number in sorted(window.union(frames)):
                if round(cap.get(cv2.CAP_PROP_POS_FRAMES)) != number:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, number)
                ok, frame = cap.read()
                require(ok, f"Decode failed at frame {number}")
                thumb = cv2.resize(frame, (240, 135), interpolation=cv2.INTER_AREA)
                if number in window and cue["effect"] == "impact":
                    contrast = float(cv2.cvtColor(thumb, cv2.COLOR_BGR2GRAY).std())
                    color = float(thumb.std(axis=2).mean())
                    if contrast > 40 and color < 10:
                        mono.append(number)
                if number in frames:
                    h, w = frame.shape[:2]
                    scale = min(336/w, 194/h)
                    pic = cv2.resize(frame, (round(w*scale),round(h*scale)), interpolation=cv2.INTER_AREA)
                    tile = np.zeros((226,336,3),np.uint8)
                    y, x = (194-pic.shape[0])//2, (336-pic.shape[1])//2
                    tile[y:y+pic.shape[0],x:x+pic.shape[1]] = pic
                    cv2.putText(tile, f"F{number}  {number/rate:.3f}s", (9,217),
                                cv2.FONT_HERSHEY_SIMPLEX, .58, (220,220,220), 1, cv2.LINE_AA)
                    images[number] = tile
            path = target/f"contact-{index:02d}.jpg"
            cv2.imencode(".jpg",np.hstack([images[f] for f in frames]))[1].tofile(str(path))
            report.append(dict(cue=cue, sample_frames=frames, contact_sheet=path.name,
                               high_contrast_mono_candidates=mono))
    finally:
        cap.release()
    result = dict(source_fps=rate, design_fps=design, frames=count, exchanges=report)
    (target/"contacts.json").write_text(json.dumps(result, ensure_ascii=False,indent=2),encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("compiled",type=Path)
    parser.add_argument("shot_id")
    parser.add_argument("movie",type=Path)
    parser.add_argument("target",type=Path)
    args = parser.parse_args()
    plan = json.loads(args.compiled.read_text(encoding="utf-8-sig"))
    print(json.dumps(review(plan,args.shot_id,args.movie,args.target),ensure_ascii=False))

