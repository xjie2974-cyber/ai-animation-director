"""Frame-local VFX for decoded BGR frames. All geometry uses normalized anchors."""
import math
import cv2
import numpy as np

KINDS = {"impact", "flash", "lines", "shake", "echo", "smear", "wave",
         "spark", "lightning", "hold", "ramp", "hit"}

def validate(events, count):
    if not isinstance(events, list) or not events:
        raise ValueError("Provide a nonempty events list")
    end = -1
    for e in events:
        if not isinstance(e, dict) or e.get("type") not in KINDS:
            raise ValueError(f"Unknown event: {e}")
        allowed = {"type","at","frames","center","strength","seed","color","target","invert"}
        if set(e) - allowed:
            raise ValueError(f"Unknown keys: {set(e)-allowed}")
        start, n = e.get("at"), e.get("frames",1)
        if type(start) is not int or type(n) is not int or start < 0 or n < 1 or start+n > count:
            raise ValueError(f"Frame range outside 0..{count-1}: {e}")
        for name in ("center","target"):
            pair = e.get(name,[.5,.5])
            if len(pair)!=2 or not all(0<=x<=1 for x in pair):
                raise ValueError("Use normalized x,y in [0,1]")
        if not 0<=e.get("strength",1)<=1 or type(e.get("seed",0)) is not int or e.get("seed",0)<0:
            raise ValueError("Bad strength or seed")
        if len(bytes.fromhex(e.get("color","ffffff").lstrip("#")))!=3:
            raise ValueError("Use #RRGGBB")
        if e["type"]=="hit" and n!=1:
            raise ValueError("A hit is one onset. Omit frames.")
    for e in sorted(events,key=lambda x:x["at"]):
        if e["type"] in ("ramp","hold"):
            if e["at"]<end:
                raise ValueError("Overlapping retiming windows")
            end=e["at"]+e.get("frames",1)

def source_index(i, events):
    for e in events:
        j = i-e["at"]
        n = e.get("frames",1)
        if not 0<=j<n:
            continue
        if e["type"]=="hold":
            return e["at"]
        if e["type"]=="ramp" and n>1:
            # Slow in the middle, fast at the edges, both endpoints fixed.
            t=j/(n-1)
            return i+round(e.get("strength",1)*(n-1)*math.sin(2*math.pi*t)/(2*math.pi))
    return i

def rays(layer, origin, scale, rng, color):
    for _ in range(100):
        angle=rng.uniform(0,math.tau)
        unit=np.array([math.cos(angle),math.sin(angle)])
        normal=np.array([-unit[1],unit[0]])
        start=origin+unit*scale*rng.uniform(.17,.85)
        tip=start+unit*scale*rng.uniform(.15,.85)
        width=normal*scale*rng.uniform(.0006,.005)
        cv2.fillConvexPoly(layer,np.int32([start,tip+width,tip-width]),color,cv2.LINE_AA)

def apply(frame, history, e, i):
    kind=e["type"]
    j=i-e["at"]
    n=e.get("frames",1)
    strength=e.get("strength",1)
    if not 0<=j<n or kind in ("hold","ramp","hit") or not strength:
        return frame
    h,w=frame.shape[:2]
    s=min(w,h)
    origin=np.array(e.get("center",[.5,.5]))*[w-1,h-1]
    rng=np.random.default_rng(e.get("seed",e["at"]))
    t=j/n
    color=tuple(bytes.fromhex(e.get("color","fbe4ac").lstrip("#"))[::-1])
    layer=np.zeros_like(frame)
    if kind=="impact":
        gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
        _,mask=cv2.threshold(gray,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
        mask[cv2.Canny(gray,60,140)>0]=0
        rays(mask,origin,s,rng,0)
        if (j%2==1) != bool(e.get("invert",False)):
            mask=255-mask
        return cv2.addWeighted(frame,1-strength,cv2.cvtColor(mask,cv2.COLOR_GRAY2BGR),strength,0)
    if kind=="flash":
        layer[:]=color
        alpha=strength*(1-t)**2
        return cv2.addWeighted(frame,1-alpha,layer,alpha,0)
    if kind=="shake":
        a=strength*s*.032*(1-t)**2
        m=np.float32([[1,0,a*math.cos(2.7*j)],[0,1,a*.7*math.sin(4*j+.5)]])
        return cv2.warpAffine(frame,m,(w,h),borderMode=cv2.BORDER_REFLECT_101)
    if kind=="echo":
        for k,old in enumerate(reversed(history)):
            alpha=.32*strength/(k+1)
            frame=cv2.addWeighted(frame,1-alpha,old,alpha,0)
        return frame
    if kind=="smear":
        for z in (.025,.055,.10):
            m=cv2.getRotationMatrix2D(tuple(origin),0,1+z*strength)
            enlarged=cv2.warpAffine(frame,m,(w,h))
            frame=cv2.addWeighted(frame,.72,enlarged,.28,0)
        return frame
    if kind=="wave":
        y,x=np.indices((h,w),dtype=np.float32)
        dx,dy=x-origin[0].item(),y-origin[1].item()
        radius=np.hypot(dx,dy)
        distance=(radius-(.05+.85*t)*s)/(.038*s)
        ring=np.exp(-distance**2)
        displacement=ring*s*.043*strength*(1-t)/np.maximum(radius,1)
        frame=cv2.remap(frame,x-dx*displacement,y-dy*displacement,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
        layer[:]=(ring[:,:,None]*np.array(color)*.45).astype(np.uint8)
    if kind=="lines":
        rays(layer,origin,s*(1+.17*math.sin(j*2)),rng,color)
    if kind=="spark":
        for _ in range(92):
            angle=rng.uniform(0,math.tau)
            velocity=s*rng.uniform(.10,.85)*np.array([math.cos(angle),math.sin(angle)])
            p=origin+velocity*(t+.05)+[0,.23*s*t*t]
            tail=p-velocity*rng.uniform(.02,.14)
            cv2.line(layer,tuple(np.int32(p)),tuple(np.int32(tail)),color,max(1,round(s/460)),cv2.LINE_AA)
    if kind=="lightning":
        target=np.array(e.get("target",[.85,.12]))*[w-1,h-1]
        rng=np.random.default_rng(e.get("seed",e["at"])+j//2)
        path=np.linspace(origin,target,39)
        path[1:-1]+=rng.normal(0,s*.018,(37,2))
        cv2.polylines(layer,[path.astype(np.int32)],False,color,max(2,round(s/175)),cv2.LINE_AA)
        for p in path[4:-4:6]:
            branch=p+np.cumsum(rng.normal(0,s*.026,(7,2)),axis=0)
            cv2.polylines(layer,[np.vstack([p,branch]).astype(np.int32)],False,color,1,cv2.LINE_AA)
        layer=cv2.addWeighted(layer,1,cv2.GaussianBlur(layer,(0,0),s*.009),2,0)
        cv2.polylines(layer,[path.astype(np.int32)],False,(255,255,255),max(1,round(s/490)),cv2.LINE_AA)
    return cv2.addWeighted(frame,1,layer,strength*(1-t),0)

