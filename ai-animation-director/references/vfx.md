# 特效导演 V1.2

默认全部交给 AI 生成。使用 D route vfx 获取七个技能，按镜头所需读取相关说明。先用 cinematic-vfx-director 确定起因、介质、传播和环境反馈；anime-animation-production 与 seedance-anime-action 提供冲击帧、拉伸和速度线；game-feel 决定预备、命中停顿与回弹；lightning-energy-skill-vfx 与 vfx-lightning 给出分叉、辉光和接触火花；vfx-video 提供图层与时序设计。将游戏引擎、Seedance 和合成器的术语转为当前模型能理解的画面描述。不要运行不相关引擎。

## AI 直出

参见同目录 impact.json 完整示例。只选镜头需要的效果。先确定一个动作接触点，将前摇、命中、余波放在同一条时间轴。每镜 events 用镜头内从零开始的输出帧编号。根字段 fps 是设计帧率，默认 25。执行 plan.py 后读取 shots 中最后编译的 prompt，逐字传到视频节点，再读回核对。不要把未编译草稿传给模型。把帧数换成可见时长说明，不强加模型不支持的开关。帧号是创作目标，生成结果可能偏移或忽略指令。声音按模型能力写入同一提示词。默认保留 AI 原片和原声，不再叠加本地特效或音效，不因偏差自动付费重抽。检查源片实际帧率和动作接触附近帧，逐项报告偏差。明显闪变需在交付说明标注。

每个事件有 type、at、frames（默认 1）。可设置 strength 0 到 1、center 和 target（左上原点，归一化坐标）、color（#RRGGBB）、seed（本地随机种子）、invert（冲击帧先反相）。结束帧不包含在内。hit 只指定起音帧。hold 和 ramp 不能相互重叠。静帧和变速只改变指定窗口内的画面，原声不跟随变速。

| type | 画面目标 |
|---|---|
| impact / flash | 黑白剪影冲击帧 / 短促闪光 |
| lines / smear / echo | 放射速度线 / 速度拉伸 / 残影 |
| hold / ramp / shake | 命中定格 / 两端快中间慢 / 震屏衰减 |
| wave / spark / lightning | 扩散冲击环 / 飞散火花 / 分叉电弧 |
| hit | 低频撞击声 |

## 仅在用户明确要本地后期时

提取单镜 events 到独立 JSON 对象，例如 {"events":[{"type":"impact","at":50,"frames":2},{"type":"hit","at":50}]}。按已下载的恒帧率实际帧号定位，先看命中帧，避免重复已有特效。python -X utf8 <技能目录>/scripts/vfx.py 原片.mp4 事件.json 新片.mp4。需要 OpenCV、NumPy、FFmpeg 和 FFprobe，偶数尺寸，输出新文件。先处理时间映射，再按列表顺序叠画面效果，hit 为本地合成音。原始音轨只取第一条。检查特效前后、重映射跳变与音画同步，M qc 后登记成片，保留原片。
