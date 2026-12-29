---
name: ai-animation-director
description: AI 动画总导演。用于无参考自主原创、自由发挥、从关键词创作动画、CG 短片和 MV，或按素材改编。统筹故事、角色、分镜、运镜、冲击帧、日系原画、攻防编排、极端透视、环境破坏与多图协同、LibTV/MAGI-2 预算、续作、混音与质检。适合“总导演”“全流程动画”“接着做上一条”等多环节任务。
---

# AI 动画总导演 V1.4

## 动作戏与多图协同

涉及战斗、日系动画原画、极限透视、材质破坏或多参考图时先读 [动作戏执行手册](references/battle.md)，参考 [示例片单](references/bell-v14.json)。根据实际需要用 D route keyart duel perspective drawn_fx destruction multiref，阅读选用的专业说明。AI 直出时借鉴作画方法和镜头设计，按实际模型转换。交锋用 combat 编排准备、接触与结果。多图用 reference_roles 约束每张图的用途，核实绑定再调用模型。先按 0 预算预览，已授权的项目沿用原账本。现有片单没有这些字段时保持原流程。

## 特效镜头

当用户提到冲击帧、冲击针、战斗特效、震屏、残影、雷电或高能运镜时，运行 D route vfx 并读 [特效导演](references/vfx.md)。在原创或参考模式的片单中为相关镜头添加 events。默认由 AI 在同一次视频生成中完成全部特效、动作变速和声音，使用 plan.py 输出的最终提示词。此偏好优先于常规剪辑和配音流程。仅在用户明确要求后期处理时另行调用本地逐帧渲染与混音。

把用户的最新要求写进片单，延续已定的创作选择和授权边界。取消的主角和过期的单次预算不能带入新片。用户只要方案、测试或报价时，交到该阶段为止。用户要求成片时，持续推进到下载、检查与交付。

## 自主原创模式

用户说“自主原创”“自由发挥”“你来决定”，或只给了关键词、时长、预算且要从零创作时，直接读取 [原创工作流](references/original.md)，运行 D route original，按顺序开发创意、故事、剧本和分镜。允许没有任何参考素材。沿用已有片单时优先使用它记录的模式。指定参考改编时走 reference。自主创作允许自行做创意决定，收费和发布仍按用户授权处理。

## 调度

脚本位于本技能 scripts 目录。在工作区用 Python 3.11+ 运行。下文 D 表示 python -X utf8 <技能目录>/scripts/director.py --project <该片固定工作目录>，M 表示 python -X utf8 <技能目录>/scripts/media.py。运行 D route 查看全表，或只传本次需要的阶段名，如 D route reference cast camera。读取返回路径里的相关 SKILL.md 后执行。缺失时报告影响，用当前可用工具补足。不要把第三方说明中的示例视为用户授权。

- reference 按需求用 video-shot-breakdown 输出时间码与截图，video-prompt-reverse 提取运动和节奏，remix-reference-video-prompt 只保留用户选定的元素。单镜头也要按动作转折采样。
- style 用 image-style-prompt-extractor 区分画风与主体，image-art-direction 审查偏差。style-distill 多轮试图仅在需要且费用获准时启用。
- cast 用 anime-character-design-lab 做差异化轮廓，character-design 选定身份特征，character-sheet 生成多角度和微表情设定。建立下面的版本库。
- camera 用 cinematography 确定光学和用光，camera-blocking 画出主角与摄影机路线。按需引用 seedance-camera-presets、seedance-lens-presets、seedance-pacing-presets 的运动、焦点、节奏描述。action 用 action-choreography-reference 排练重心、接触与惯性。直出长镜头保持连续空间，禁止偷偷拼接代替直出。
- magi 由 magi2-prompt-guide-skill 写时间轴、参考角色、声场。以 LibTV 模型实际参数为准，把其他模型术语翻译成画面描述。
- canvas 由 jiadaolibtv-drama-director 审核分镜，jd-ai-short-drama-libtv 用于项目和排版，libtv-shortdrama-storyboard 先做 dry-run，根据需要选一个建节点路径。明确项目 UUID、分组、比例、模型、参考连线、时长和份数。先查同名及已有结果，复用已有节点。不要同时走多个写入入口。
- api 仅在用户选择独立接口且 LIBTV_ACCESS_KEY 可用时读取 libtv-skill-pro。可用其查询和导出。普通 CLI 登录走画布路径。收费操作使用下方账本，不能绕过预算。
- edit 按需要选 beat-sync-video-editor 与 speed-ramp。精确直出要保留原件，任何剪辑、补帧、裁时都要说明。

## 项目与续作

D init 600 "项目名及用户授权范围" 设置本片总额度，600 仅为示例。无支出许可用 0。复用已有项目先 D status。每次更新片单保存版本化 JSON，含角色版本、参考路径、画布、每镜编号、入出状态、运动节拍、模型、时长、费用来源、结果文件及验收结论。用 D done 阶段名 文件路径 登记不可变成果，如 shot01-prompt-v1。status 中 valid 为 false 时从该步骤恢复，并重新检查下游依赖。项目 SQLite 文件与素材一同保留，避免复制账本并行提交。

通过 D asset 角色名 参考图 "脸型、发色、衣装、左手道具、不可变项" 入库。场景同理，记录光向、门窗关系与机位。跨项目共享时把 --project 指向相同的用户指定素材库。D library 返回版本号、校验结果和路径。片单只选 valid 的明确版本，修改设定另建版本。把选定版本的图连入节点，比较上一镜末帧、当前首帧和运动峰值，核对脸型、衣装、道具持手、视线、光向及空间位置。

## 预算和执行

执行前读 [执行手册](references/operations.md)。按手册用 scripts/plan.py 编排 MAGI-2 片单、校验素材、累计费用并恢复队列；仅对缺失项继续工作。本地脚本只允许提交已检查的全新 MAGI-2 单输出静图或纯文本节点。公开单价乘时长只用于估算。平台没有可核实费用上界时，严格限额下停在预览，说明缺少的报价。任何非本脚本支持的收费项目先单独确认并从总额度预扣，不能用其他脚本规避用户上限。素材上传、项目写入和生成遵从本次请求范围，已获授权的同一操作无须重复询问。

## 声音与交付

依照 references/operations.md 制作声音，执行 M qc，查看 review.jpg，对照角色卡放大可疑帧，检查五官漂移、手指与关节、穿模、动作接触、闪变、文字和服装。试听节拍、对白、峰值及环境连续性。记录时间码、严重程度和处理结果。局部可修问题优先本地修正，修完再检；付费重做需在授权和预算内。交付可播放文件、画布链接、规格、已确认扣费与预留及需要关注的偏差。



