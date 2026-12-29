"""Local visual inspection and time-coded audio mix. Never contacts a provider."""
import argparse
import json
import math
import subprocess
from pathlib import Path
import cv2
import numpy as np

def probe(path):
    raw=subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)])
    data=json.loads(raw)
    video=next(s for s in data["streams"] if s["codec_type"]=="video")
    return {"width":video["width"],"height":video["height"],"duration":float(data["format"]["duration"]),
            "audio":any(s["codec_type"]=="audio" for s in data["streams"])}

def qc(source,out,seconds,size,require_audio):
    out.mkdir(exist_ok=True,parents=True)
    report=probe(source)
    cap=cv2.VideoCapture(str(source))
    fps=cap.get(cv2.CAP_PROP_FPS)
    if not fps>0:
        raise ValueError("No readable video")
    alerts=[]
    previous=None
    frozen=0
    images=[]
    count=0
    last_delta=0
    interval=max(1,round(fps*report["duration"]/15))
    def flag(label,t):
        alerts.append([label,round(t,3)])
    while True:
        ok,frame=cap.read()
        if not ok:
            break
        t=count/fps
        gray=cv2.cvtColor(cv2.resize(frame,(160,90),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
        mean=float(gray.mean())
        if mean<5 or mean>250:
            flag("exposure",t)
        if previous is not None:
            distance=float(cv2.absdiff(previous,gray).mean())
            delta=mean-float(previous.mean())
            frozen=frozen+1 if distance<0.55 else 0
            if frozen==math.ceil(fps*0.5):
                flag("possible_freeze",t-0.5)
            if distance>48:
                flag("cut_or_jump",t)
            if abs(delta)>22 and delta*last_delta< -484:
                flag("possible_flash",t-1/fps)
            last_delta=delta
        if count%interval==0 and len(images)<16:
            scale=min(320/frame.shape[1],192/frame.shape[0])
            tile=np.zeros((192,320,3),np.uint8)
            resized=cv2.resize(frame,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
            h,w=resized.shape[:2]
            tile[:h,:w]=resized
            cv2.putText(tile,f"{t:.2f}s",(6,184),0,.5,(0,220,255),1,cv2.LINE_AA)
            images.append(tile)
        previous=gray
        count+=1
    cap.release()
    if not images:
        raise ValueError("Empty video")
    while len(images)%4:
        images.append(np.zeros_like(images[0]))
    grid=np.vstack([np.hstack(images[i:i+4]) for i in range(0,len(images),4)])
    cv2.imencode(".jpg",grid)[1].tofile(str(out/"review.jpg"))
    if seconds and abs(report["duration"]-seconds)>1/fps+0.001:
        flag("duration",0)
    if size and size!=f"{report['width']}x{report['height']}":
        flag("dimensions",0)
    if require_audio and not report["audio"]:
        flag("missing_audio",0)
    if abs(count/fps-report["duration"])>max(.1,2/fps):
        flag("check_timing_or_vfr",0)
    check=subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(source),"-f","null","-"])
    if check.returncode:
        flag("decode",0)
    report.update(fps=fps,frames=count,alerts=alerts,review="Inspect identity, anatomy, intersections, sound and any flagged frames")
    (out/"qc.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report

def mix(source,cues,target):
    info=probe(source)
    spec=json.loads(cues.read_text(encoding="utf-8-sig"))
    args=["ffmpeg","-v","error","-n","-i",str(source)]
    tracks=[]
    def add(index,start,db):
        if not 0<=start<info["duration"] or not -100<=db<=12:
            raise ValueError("Invalid cue time or level")
        delay=round(1000*start)
        tracks.append(f"[{index}:a:0]aresample=48000,volume={db}dB,adelay={delay}:all=1[a{index}]")
    if info["audio"] and spec.get("original_db") is not None:
        add(0,0,float(spec["original_db"]))
    for index,cue in enumerate(spec["tracks"],1):
        media=(cues.parent/cue["file"]).resolve(strict=True)
        args.extend(["-i",str(media)])
        add(index,float(cue["start"]),float(cue["db"]))
    if not tracks:
        raise ValueError("No audio")
    labels="".join(t[t.rindex("["):] for t in tracks)
    duration=info["duration"]
    tracks.append(f"{labels}amix=inputs={len(tracks)}:normalize=0:duration=longest,alimiter=limit=0.89:level=false:latency=1,apad,atrim=duration={duration},afade=t=out:st={max(duration-.12,0)}:d=0.12[mix]")
    args.extend(["-filter_complex",";".join(tracks),"-map","0:v:0","-map","[mix]","-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",str(target)])
    subprocess.run(args,check=True)
    return probe(target)

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    ops=cli.add_subparsers(dest="op",required=True)
    check=ops.add_parser("qc")
    check.add_argument("source",type=Path)
    check.add_argument("out",type=Path)
    check.add_argument("--seconds",type=float)
    check.add_argument("--size")
    check.add_argument("--audio",action="store_true")
    audio=ops.add_parser("mix")
    audio.add_argument("source",type=Path)
    audio.add_argument("cues",type=Path)
    audio.add_argument("target",type=Path)
    a=cli.parse_args()
    result=mix(a.source,a.cues,a.target) if a.op=="mix" else qc(a.source,a.out,a.seconds,a.size,a.audio)
    print(json.dumps(result,ensure_ascii=False))

