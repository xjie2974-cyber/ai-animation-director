# AI 动画总导演 V1.4

在 Codex 中从一句创意或参考素材开始，规划角色、分镜、运镜和特效，生成可审阅的动画提示词，并记录每个镜头的预算和进度。

V1.4 新增日系原画、双人攻防、极端透视、手绘特效节奏、环境破坏和多参考图协同。可查看[动作戏手册](ai-animation-director/references/battle.md)和[《钟落》片单](ai-animation-director/references/bell-v14.json)。

## 安装

从 Releases 下载 ai-animation-director-v1.4.zip，解压到 ~/.codex/skills/，确认文件位于 ~/.codex/skills/ai-animation-director/SKILL.md。已有旧版时先备份。也可以直接复制本仓库的 ai-animation-director 目录。重启 Codex 后打开新会话。

使用 Python 3.11 或更高版本。在 ai-animation-director 目录中运行下面的命令安装依赖并预览示例。请为示例使用新的工作目录。

~~~sh
python -m pip install -r requirements.txt
python -X utf8 scripts/director.py --project ../bell-preview init 0 "本地预览"
python -X utf8 scripts/plan.py ../bell-preview references/bell-v14.json
~~~

预览只输出制作计划和预算信息。零预算时，付费镜头会被标记为预算不足。也可以直接对 Codex 说

> 用 AI 动画总导演设计一场雨夜钟楼决斗。列出每次攻防的动作、机位、冲击帧和环境变化。只预览，不提交生成。

## 可选功能

- [39 个外部技能及来源](ai-animation-director/references/skills.md)按需安装到同级目录。压缩包不含第三方技能代码或本地兼容性修改。
- 本地媒体处理需要 FFmpeg 和 FFprobe。使用 LibTV 生成视频需另行安装并登录 LibTV CLI，项目按 1.2.2 版编写。MAGI-2 实际扣费由平台决定，本地预算无法锁定价格。
- 详见[使用说明](ai-animation-director/SKILL.md)。项目素材、账户凭据和费用账本请放在仓库外。
