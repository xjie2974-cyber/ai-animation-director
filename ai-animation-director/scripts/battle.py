"""Compile hand-drawn action direction into shot-local prompts and review cues."""
import math
from director import require

CAMERAS = {
    "skim": "14mm感，贴地掠进，近处倒影急退，远柱缓移",
    "weapon": "18mm感，沿兵器侧方并行，刃尖逼近画边时从外侧让开",
    "dodge": "20mm感，沿攻击线外侧迎向来物，横移让出近景，露出闪避路线",
    "orbit": "24mm感，沿腾跃外弧绕过肩后，远景地标交代换向",
    "recoil": "28mm感，接触时稳住一瞬，再随冲力后退并回稳",
    "macro": "微距感，透过带折射的近物移焦，后景人物轮廓始终可读",
}
FX = {
    "evade": "擦身处只留短促气流和发梢滞后，重击声留给真正接触的物体",
    "parry": "交点迸出向擦动方向偏斜的火星，器械弹开，火星迅速变暗",
    "water": "白色水膜先裹住接触面，边缘破成大小不同的透光水滴，细雾最后散去",
    "fire": "橙红外焰顺风撕裂，亮黄火芯照亮背光面，余烬变暗上浮",
    "slash": "刃背带出一笔弧形留白，锋线先消失，后方空气再沿弧线分开",
    "impact": "接触处笔触非对称贯穿画边，墨块沿受力轴扭曲主体剪影，黑白反相后恢复本色",
}
MATERIALS = {
    "water": ("水面压低，弧形水冠向外翻卷", "水膜碎成折射环境的粗滴和细雾，回落激起次级涟漪"),
    "stone": ("受力点崩出棱角，裂缝沿石缝分叉", "大块先落地弹跳，细砂和背光粉尘滞留"),
    "metal": ("铆钉沿受力线弹出，薄板屈曲，亮边随角度闪一下", "重甲片翻转砸下，落地后滑移，轻碎片散落"),
    "glass": ("接触处泛白，放射裂纹延至边缘", "大片反光旋落，细晶闪过前景"),
    "wood": ("木纹方向先裂，长木刺随梁身弯折", "断木坠下反弹，木屑缓慢飘落"),
}
ROLES = {
    "hero": ("主角", "脸型、服饰和随身物件，动作按分镜"),
    "enemy": ("对手", "体量、轮廓及材质，姿态按攻防改变"),
    "scene": ("场景", "建筑方位、地标及光向，忽略图中人物"),
    "pose": ("姿势", "重心、关节和透视缩短，忽略脸与服装"),
    "impact": ("冲击原画", "只在命中瞬间采用墨线与负形，不影响常态画风"),
    "damage": ("破坏效果", "材料断裂和碎片散布，破坏只在受力后发生"),
    "style": ("美术", "用色、线条、明暗分区，忽略人物与事件"),
    "prop": ("道具", "外形与尺寸，持握方式按动作变化"),
}


def field(obj, key):
    value = obj.get(key)
    require(isinstance(value, str) and value.strip(), f"Missing text: {key}")
    return value.strip()


def art_direction(art):
    require(isinstance(art, dict), "art must specify palette and light")
    palette, light = field(art, "palette"), field(art, "light")
    return (f"原画基准：{palette}。主光{light}。"
            "近景轮廓笔压有轻重，内线收细；用一块清晰的阴影交代体积，"
            "金属以少量色块和断续高光表现。远景用手绘空气透视压低反差。"
            "环境反光落在皮肤、衣褶和道具同侧。表演保留关键姿势，爆发段加密动作画。")


def artwork(doc, shot):
    return shot.get("art", doc.get("art"))


def stages_for(doc):
    shots = doc["shots"]
    stages = []
    if any(artwork(doc, shot) is not None for shot in shots):
        stages.append("keyart")
    if any("combat" in shot for shot in shots):
        stages.extend(["duel", "perspective", "drawn_fx", "action", "camera", "vfx"])
    if any(beat.get("damage") for shot in shots for beat in shot.get("combat", [])):
        stages.append("destruction")
    if any("reference_roles" in shot for shot in shots):
        stages.append("multiref")
    return stages


def flight_note(flight, onset, end, fps):
    """Estimate fragment landing time and horizontal travel in SI units."""
    height, vx, vy = (flight.get(k) for k in ("height", "horizontal", "up"))
    require(all(type(v) in (int, float) and math.isfinite(v) for v in (height,vx,vy))
            and height >= 0 and vx >= 0, "Invalid fragment height or velocity")
    gravity = 9.81
    duration = (vy + math.sqrt(vy*vy + 2*gravity*height))/gravity
    landing = onset + round(duration*fps)
    require(onset < landing < end, "Fragment landing outside exchange; adjust arc or window")
    return (f"主碎片按抛物线飞出，在{landing/fps:.3f}秒落地，"
            f"水平位移约{vx*duration:.1f}米，落点触发二次反应。")


def damage_cues(items, contact, end, fps, scene):
    """Schedule material responses after contact and carry their visible residue forward."""
    require(isinstance(items, list), "damage must be an array")
    notes = []
    for item in sorted(items, key=lambda value: value.get("delay",0)):
        material = field(item, "material")
        require(material in MATERIALS, f"Unsupported material {material}")
        target, axis, remains = (field(item, k) for k in ("target", "direction", "remains"))
        delay = item.get("delay", 0)
        require(type(delay) is int and delay >= 0, "Damage delay must be frames >= 0")
        onset = contact + delay
        require(onset + 1 < end, "Damage starts too late for the reaction")
        first, last = MATERIALS[material]
        # End the initial deformation within the shot, leaving time for debris travel.
        split = onset + min(max(1, round(fps * .16)), (end - onset) // 2)
        flight = ""
        if "flight" in item:
            require(material != "water", "Use flight on a solid fragment")
            flight = flight_note(item["flight"], onset, end, fps)
        notes.append(f"{onset/fps:.3f}秒，{target}向{axis}传力，{first}。"
                     f"{split/fps:.3f}秒起，{last}。{flight}此后保留{remains}。")
        scene[target] = remains
    return notes


def combat_direction(shot, fps, scene):
    require(type(fps) is int and 1 <= fps <= 120, "Invalid design fps")
    beats = shot["combat"]
    require(isinstance(beats, list) and beats, "Provide one or more exchanges")
    lines, review = [], []
    previous = 0
    for beat in beats:
        start, contact, end = (beat.get(k) for k in ("start", "contact", "end"))
        require(all(type(v) is int for v in (start, contact, end))
                and previous <= start < contact < end <= fps * shot["seconds"],
                "Overlapping or invalid exchange frames (start <= frame < end)")
        attacker, defender = field(beat, "attacker"), field(beat, "defender")
        require(attacker != defender, "Attacker and defender must differ")
        camera = beat.get("camera")
        require(isinstance(camera, dict), "Provide a camera route")
        lens = field(camera, "move")
        require(lens in CAMERAS, f"Unknown camera move {lens}")
        near, exit_view = field(camera, "near"), field(camera, "land")
        fx = field(beat, "fx")
        require(fx in FX, f"Unknown hand-drawn effect {fx}")
        peak = beat.get("peak", 2 if fx == "impact" else 1)
        require(type(peak) is int and 0 < peak <= end-contact, "Effect extends past exchange")
        for e in shot.get("events", []):
            if e["type"] == "impact" and start <= e["at"] < end:
                require(fx == "impact" and e["at"] == contact and e.get("frames",1) == peak,
                        "Impact event conflicts with combat contact or length")
        approach = field(beat, "attack")
        response = field(beat, "response")
        outcome = field(beat, "result")
        lines.extend([
            f"{start/fps:.3f}–{end/fps:.3f}秒",
            f"{attacker}从{field(beat,'windup')}发力，{approach}。{defender}{response}。",
            f"摄影：{CAMERAS[lens]}。让{near}擦过前景，落在{exit_view}。",
            f"{contact/fps:.3f}秒，{FX[fx]}。强调{peak}帧，{field(beat,'sound')}。{outcome}。",
        ])
        lines.extend(damage_cues(beat.get("damage", []), contact, end, fps, scene))
        review.append(dict(frame=contact, seconds=contact/fps, effect=fx, peak=peak,
                           check=[start, contact-1, contact, contact+peak-1, end-1],
                           outcome=outcome, landing=exit_view, residue=dict(scene)))
        previous = end
    return "\n".join(lines), review


def compile_direction(doc, shot, scene):
    parts, cues = [], []
    art = artwork(doc, shot)
    if art is not None:
        parts.append(art_direction(art))
    if scene:
        parts.append("承接上一镜：" + "，".join(f"{k}保留{v}" for k,v in scene.items()) + "。")
    if "combat" in shot:
        text, cues = combat_direction(shot, doc.get("fps",25), scene)
        parts.append(text)
    return "\n".join(parts), cues

