# 执行手册

命令缩写见上级 SKILL.md。用同一片单的固定目录执行所有 D 命令。数据库采用整数积分，向上取整。素材库可单独指定位置。检查 ffmpeg、ffprobe、Python 的 numpy、cv2 和本机 LibTV CLI。Windows 可用用户目录 .libtv/libtv.exe。

## 成本与防重

1. D estimate 30 20 --refs 0 --count 1 表示输出 30 秒、示例单价 20、参考视频 0 秒、1 份。先核对当前报价，包含视频输入时核对额外计费规则。图片、视频、音频与重做分别列出。区分账户余额、项目预算、平台实际扣款和本地估算。
2. 本地 D status 显示授权总额 cap，已核实 confirmed，待核实 reserved，可用 available。项目外消费不会自动同步。一次只处理一个全新节点。D inspect 画布UUID 节点ID 只读返回参数摘要与哈希。先用 libtv node 节点ID -p 画布UUID 检查原提示词、参考资源和所有收费设置。无法确定计价或状态时只做本地工作。
3. 实际发起前必须已有用户对这次任务的授权，核实同账号、同参数的有效平台费用上界和可用额度。D submit 画布UUID 节点ID 唯一镜号 哈希 最大积分 "上界依据及时间" --authorized 会再次读取、校验节点、原子预留后同步运行。参数里的上界由操作者核实，脚本不能锁住服务端价格或防止他人同时改画布。勿把模型时长、猜测单价或预算本身当报价。
4. 对其他收费环节使用 D reserve 唯一镜号 最大积分 "依据" --authorized 先锁定预算。只在新预留成功时执行一次已授权的外部操作，记录外部任务回执。仅支持有明确费用上界的操作。若有未决项，核实后再继续。任何命令失败都先看 status。无任务编号时保留预留，禁止盲目重试。
5. 原生 CLI 任务用 D recover 镜号 只读查画布。外部任务查原供应商。远端成功后直接复用并下载。用 libtv download -p 画布UUID -n 节点ID --watermark false -o 目标目录，按实际会员权限选择 watermark 标志。D settle 镜号 实扣整数 "账单日期及回执编号" 只用于已核实的最终账单。外部或中断任务仅在平台明确终结且金额确认时加 --closed。失败也可能扣费。超额要如实记账并停付，重做用新镜号和新节点，保留旧记录。数据库只记必要标识，不写密钥。

## 配乐与音效

先按事件列环境底、旋律节拍、拟音、对白，含起止时间、音源、强弱、空间、淡入淡出。使用现有素材或已授权的声音生成工具。需要原创音乐或拟音时，读取本机 audiogen 的 generate-audio 说明，用可用的 sound 工具生成独立音轨，标出时长、节拍、主奏、情绪发展和落点。若工具不可用，可用 FFmpeg 合成风声、扫频和鼓点，禁止把合成占位冒充指定录音。付费另计入授权。先听原声，避免叠加重复对白。

M mix 原片.mp4 cues.json 新片.mp4 可保留或移除原声，按秒延迟叠加多个音轨、限幅、末尾淡出并保留视频流。轨道相对 cues.json 定位，original_db 省略时去掉原声。示例

```json
{"original_db":-3,"tracks":[{"file":"score.wav","start":0,"db":-13},{"file":"wind.wav","start":1.24,"db":-6}]}
```

M qc 新片.mp4 检查目录 --seconds 30 --size 1920x1080 --audio。静音片省略 --audio。自动检查解码、时长、尺寸、音轨、突变、闪帧、近静止、极端曝光。阈值提示需要目视判断，变帧率时间用原始 PTS 复查。对照板以外用 ffmpeg -ss 秒 -i 视频 -frames:v 1 截图.png 补取接触前后帧。语义检查需由视觉模型结合角色卡完成，不能以无告警代替。

## 片单与自动检查

MAGI-2 制作在 D init 后，按下例写片单，运行 python -X utf8 <技能目录>/scripts/plan.py <项目目录> <片单.json>。输出是审核队列，按镜号顺序编排。不直接传给其他插件的批量脚本。按镜头生成的 checkpoint 名使用 D done 保存最终视频，重开时用相同片单再运行。local_verified 表示文件哈希通过，画面仍需验收。recover_or_review 表示已有同名账目，先核实；修改了已有付费镜头请保留原记录并用新编号。budget_ready 仅反映片单已知费用和本地账本。全片超额时先调整方案，不能擅自提交前几条。

示例为无报价的文本预览。assets 填 D library 的版本号，跨项目增加顶层 library 绝对路径。maximum 是供应商可验证的单条费用上界，未知时省略。按需求添加 reference、style 等阶段。

```json
{"ratio":"16:9","seconds":5,"single_take":true,"stages":["style","cast","camera","action","magi","canvas","edit"],"shots":[{"id":"S01","seconds":5,"assets":[],"prompt":"云层向两侧散开，摄影机穿过云隙，落在清晨的海面。"}]}
```
