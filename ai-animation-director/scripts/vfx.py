"""Apply a validated timeline to a constant-frame-rate clip."""
import argparse
from collections import deque
from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess
import tempfile
import wave
import cv2
import numpy as np
from effects import apply, source_index, validate

def timing(source):
    raw=subprocess.check_output(["ffprobe","-v","error","-show_entries",
        "stream=codec_type,avg_frame_rate,start_time:frame=best_effort_timestamp_time",
        "-select_streams","v:0","-of","json",str(source)])
    info=json.loads(raw)
    fps=Fraction(info["streams"][0]["avg_frame_rate"])
    pts=[float(f["best_effort_timestamp_time"]) for f in info["frames"]]
    if not pts or fps<=0 or any(abs((p-pts[0])*float(fps)-i)>.08 for i,p in enumerate(pts)):
        raise ValueError("Expected constant frame rate. Normalize variable-rate footage first.")
    return fps,len(pts)

def make_hits(events,count,fps,path):
    rate=48000
    samples=np.zeros(round(count*rate/fps),np.float32)
    for e in events:
        start=round(e["at"]*rate/fps)
        length=min(int(rate*.48),len(samples)-start)
        t=np.arange(length)/rate
        noise=np.random.default_rng(e.get("seed",start)).normal(0,.17,length)
        low=.7*np.sin(2*np.pi*(48*t+4*(1-np.exp(-48*t))))
        samples[start:start+length]+=e.get("strength",1)*(low*np.exp(-12*t)+noise*np.exp(-78*t))
    with wave.open(str(path),"wb") as stream:
        stream.setparams((1,2,rate,0,"NONE",""))
        stream.writeframes((np.clip(samples,-.97,.97)*32767).astype("<i2").tobytes())

def render(source,events,target):
    if target.exists() or target.suffix.lower()!=".mp4":
        raise ValueError("Choose a new MP4 path")
    fps,count=timing(source)
    validate(events,count)
    hits=[e for e in events if e["type"]=="hit"]
    audio=subprocess.check_output(["ffprobe","-v","error","-select_streams","a:0",
        "-show_entries","stream=index","-of","csv=p=0",str(source)]).strip()
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        movie=Path(tmp)/"render.mp4"
        sound=Path(tmp)/"hits.wav"
        cap=cv2.VideoCapture(str(source))
        try:
            ok,raw=cap.read()
            if not ok:
                raise ValueError("Cannot decode input")
            h,w=raw.shape[:2]
            if h%2 or w%2:
                raise ValueError("Use even dimensions for yuv420p")
            args=["ffmpeg","-v","error","-f","rawvideo","-pix_fmt","bgr24","-s",
                  f"{w}x{h}","-framerate",str(fps),"-i","pipe:0","-i",str(source)]
            if hits:
                make_hits(hits,count,fps,sound)
                args+=["-i",str(sound)]
                graph="[2:a]aformat=channel_layouts=stereo[hit];"
                if audio:
                    graph+="[1:a:0][hit]amix=inputs=2:normalize=0:duration=longest,"
                else:
                    graph+="[hit]"
                graph+=f"alimiter=limit=0.92:level=false:latency=1,atrim=duration={float(count/fps)}[out]"
                args+=["-filter_complex",graph,"-map","0:v","-map","[out]","-c:a","aac","-b:a","192k"]
            elif audio:
                args+=["-map","0:v","-map","1:a:0","-c:a","aac","-b:a","192k","-t",str(float(count/fps))]
            else:
                args+=["-map","0:v"]
            args+=["-c:v","libx264","-preset","fast","-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(movie)]
            history=deque(maxlen=4)
            pos=0
            with subprocess.Popen(args,stdin=subprocess.PIPE) as enc:
                for i in range(count):
                    wanted=source_index(i,events)
                    while pos<wanted:
                        ok,raw=cap.read()
                        if not ok:
                            raise ValueError(f"Missing frame {pos+1}")
                        pos+=1
                    frame=raw
                    for event in events:
                        frame=apply(frame,history,event,i)
                    enc.stdin.write(frame.tobytes())
                    history.append(raw)
            if enc.returncode:
                raise RuntimeError("FFmpeg encode failed")
        finally:
            cap.release()
        if timing(movie)!=(fps,count):
            raise ValueError("Output timing differs")
        if os.name=="nt":
            movie.rename(target)
        else:
            os.link(movie,target)
    return dict(output=str(target),fps=str(fps),frames=count,events=len(events),hits=len(hits))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("timeline",type=Path)
    p.add_argument("target",type=Path)
    a=p.parse_args()
    spec=json.loads(a.timeline.read_text(encoding="utf-8-sig"))
    print(json.dumps(render(a.source,spec["events"],a.target),ensure_ascii=False))

