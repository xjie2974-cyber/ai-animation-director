# V1.4 动作戏

本文件与 [可运行的《钟落》片单](bell-v14.json) 配套。运行 D route keyart duel perspective drawn_fx destruction multiref，按需读对应说明；取作画、镜头和节拍方法，保持用户指定的平台、人物和比例。D、M 路径和预算规则见 SKILL.md、operations.md。下文脚本均从技能 scripts 目录调用。离线演练只需 D init 0 "预览"，再运行 python -X utf8 plan.py 项目目录 片单.json。输出 UTF-8 保存到工作目录。零预算只做预览。

## 从原画到受力反馈

- 日系原画。用 html-anime-cel 检查剪影、主色、单块阴影、远近层级。片单顶层 art 填 palette 和 light，单镜 art 可覆盖。先画一幅有故事的关键姿态，近景留眼神，远景读轮廓。面部和铠甲以相同环境光着色，按需求保留笔触，避免机械地套用 HTML 线宽。
- 动作。用 action-scene-choreographer 设计双方的目的、试探、变招、失衡、反转。每个 combat 元素都必须说明攻击者和防守者，先手发力的支撑点，如何化解，怎样改变下一拍。动作强度从退让到反攻有起伏。不要让对手原地等待。普通 beats 给叙事节拍，combat 只补关键交锋。原创新片保留 beats，参考模式下 prompt 可直接描述整段连续性。预计同一个动作时以同一时间为准。
- 极端透视。film-cinematography-master 管理前景与视差。camera.move 用 skim、weapon、dodge、orbit、recoil 或 macro。near 指出要贴着什么通过，land 说明最后让观众看到什么。超广角将来物沿纵深推到镜头近端，避免将脸卡在畸变边缘；过轴用正面中性角或可辨地标。连续长镜头保持物理可通行。焦距是视觉提示。
- 特效作画。结合 html-anime-timing 和原 vfx，用镜头内从零开始的 start、contact、end 帧（end 不含），按片单 fps 换算时间。fx 可选 evade、parry、water、fire、slash、impact。peak 是强调帧数。把手、脚、武器的形变集中在接触前，接触后先读清姿势再放余波。建议一场一个最强冲击点。不要重复写相同 events；附加效果需服从同一接触帧。
- 环境破坏。seedance-vfx 管源头、介质、光照、衰减和残留。damage 可用 water、metal、stone、wood、glass。delay 为相对 contact 的帧数，target 是稳定的物件名。remains 记录破损，跨镜同名覆盖。换地点写 new_scene=true。固体可附 flight，用米、米每秒给 height 离落点高度、horizontal 水平速率、up 向上初速度。按 9.81 m/s² 无阻力抛体计算主碎片落地时间和水平位移，二次水花等用该落点设计。只用于编排，不能强制模型进行物理仿真。
- 多参考图。storyboard-video-prompt-cy 用于拆解资产角色。一次一张图只承担一种职责，无需制作固定宫格。先列必要参考，已有图优先。按下表书写独立画稿，避免给人物图加文字、分屏和取景框。冲击图不要代替人物图。缺图时按创作许可制作或使用已具备的部分。未授权付费时保留文字设计。

|角色键|参考图内容|
|---|---|
|hero|主角正侧面辨识特征、服装、用手|
|enemy|对手尺度、剪影与弱点|
|scene|空场地标、光向和背景层次|
|pose|双方接触姿态，明确发力脚及遮挡|
|impact|最强一击的墨块、反相和放射笔触|
|damage|命中后的碎片、水冠和缺口|
|style / prop|可选的用色样张或道具结构|

## 绑定与验收

1. D asset 名称 路径 特征 登记静图。shot.assets 按顺序列出版本哈希，shot.reference_roles 是以相同哈希为键、上表角色为值的字典。不要自行混写节点标签。多图时使用角色映射，assets 缺省时可先做无图文字预览。已有项目可继续沿用手工引用。
2. 默认编译输出参考图序号和 unbound_shots。已有明确画布授权时，在同一画布查找或上传图片，按回执制作 bindings.json，如 {"版本哈希":"i-真实节点号"}。核对上传文件为该版本，重新运行 python -X utf8 plan.py 项目目录 片单.json --bindings bindings.json。顺序由 assets 确定。使用最终 prompt 和 mapping.left_args 数组展开的 --left 参数建新视频节点，先不要加 --run。用数组调用 CLI，勿拼接成命令字符串。
3. libtv node 节点ID -p 画布UUID 的返回保存为 node.json。运行 python -X utf8 reference_map.py 已绑定编译结果.json 镜号 node.json 比对节点顺序、占位符、提示词、比例、时长与输入。发现不一致时修正并复核。budget_ready 仅反映本地预算。执行前沿用 operations.md 的核价、授权和单次提交规则。
4. 成片先用 M qc，再运行 python -X utf8 review_contact.py 编译结果.json 镜号 该镜头单独视频.mp4 检查目录。按实际帧率抽取准备、接触前、接触、强调末帧和收势。contacts.json 提供前后四分之一秒高反差黑白候选。对照图检查攻击是否擦过、防守是否接续、脸与武器是否错位、破损能否延续。原片若变帧率，用原始时间戳复核。没有候选并不证明没有效果。仅有用户明确要求时做本地后期，避免重复计费。

