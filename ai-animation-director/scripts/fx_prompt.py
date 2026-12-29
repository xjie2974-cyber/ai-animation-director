"""Translate shot-local frame targets to model-facing timing directions."""
from effects import validate

DESCRIPTIONS = {
    "impact":"主体与背景化作强对比墨色剪影和放射笔触，下一帧若仍在段内则反转黑白，随即回到原色",
    "flash":"接触点短促闪光，亮度快速衰减并照亮附近表面",
    "lines":"透视速度线沿运动轴向画面边缘扫出，保留主体轮廓",
    "shake":"摄影机受力单次震动，反向回弹后迅速稳定",
    "echo":"主体沿刚才的运动路径留下逐层淡去的短残影",
    "smear":"高速运动部位沿速度方向瞬间拉长，接触时收回准确造型",
    "wave":"折射空气的环形冲击波从接触点扩散，周围尘雾随后被推开",
    "spark":"炽热碎屑沿受力方向飞散，受重力下坠并熄灭",
    "lightning":"有分叉的细白电芯瞬间击穿空气，边缘泛光照亮邻近材质",
    "hold":"保持命中姿态，主体短暂停顿，余势积蓄后释放",
    "ramp":"速度从快到慢再加速，保持轨迹和镜头连续，段末回到正常时间线",
    "hit":"同步一声短促撞击，瞬态清脆、低频有重量、余响自然衰减",
}

def direction(events, seconds, fps):
    if type(fps) is not int or not 1 <= fps <= 120:
        raise ValueError("Use an integer design fps in 1..120")
    validate(events, seconds*fps)
    lines=[f"以下是本镜头内的特效与声音节拍，按每秒{fps}帧设计。与主体动作同步，保持总时长和角色连续，画面不显示时间码。"]
    for event in sorted(events,key=lambda e:e["at"]):
        start=event["at"]
        frames=event.get("frames",1)
        kind=event["type"]
        if not event.get("strength",1):
            continue
        if kind=="hit":
            lines.append(f"{start/fps:.3f}秒起音")
        else:
            lines.append(f"{start/fps:.3f}–{(start+frames)/fps:.3f}秒")
        detail=[DESCRIPTIONS[kind]]
        if kind!="hit":
            detail.append(f"目标持续{frames}帧")
        if event.get("invert") and kind=="impact":
            detail.append("第一帧先反相")
        for key,label in [("center","起点"),("target","终点")]:
            if key in event:
                x,y=event[key]
                detail.append(f"{label}距画面左侧{x:.0%}、顶部{y:.0%}")
        if "color" in event:
            detail.append("光色"+event["color"])
        if "strength" in event:
            detail.append(f"相对强度{event['strength']:.0%}")
        lines.append("，".join(detail)+"。")
    return "\n".join(lines)

