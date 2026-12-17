# Seedance 2.5 Prompt Director-yhy

专注于 **Seedance 2.5**（即梦 / Dreamina）提示词的 skill 插件。把一句梗概、一个剧本或一条粗糙提示词，变成模型能逐秒执行的拍摄说明。

## 为什么专为 2.5 写

Seedance 2.5 和 2.0 的提示词写法不一样。这个 skill 按 2.5 的能力组织：

- **整秒时间戳控制**：动作和转场卡到具体秒数，不再靠镜头编号猜时机。
- **30 秒单次生成、延长到 60 秒、超长模式 30-180 秒**：三种时长分别有对应结构。
- **50 个多模态参考槽**：图片 30、视频 10、音频 10，逐个绑定用途，防止换脸、双胞胎和串位。
- **原生音画一体**：台词、音效、音乐、字幕用标记区分，声音按听到的顺序写。
- **智能编辑和视频延长**：改什么、从 A 到 B、生效时间段、保留什么，都有固定公式。
- **真人人物公式**：年龄种族、皮肤质感、面部细节、眼神、发型、服装材质、体型气质，专治 AI 脸。

## 它做什么

- 剧情拆解：一句话梗概、人物欲望、冲突、转折、结尾、场次与台词。
- 资产锁：人物、场景、道具固定措辞全片复用。
- 分段提示词：四段式公式，素材描述、一句话概述、时间轴情节、全局补充。
- 风险自检：手部特写、口型同步、穿门转场等高风险镜头提前标记。
- 机械校验：附带脚本检查时间戳、总时长、参考绑定和禁止项。
- **参考视频反推**（v0.3.0 新增）：给一条参考视频，自动探针切镜、生成故事板与逐镜三联帧，拆出镜头语言、节奏曲线和声音进出点，再映射成 Seedance 2.5 四段式提示词；支持换主体改编，人物换成自己的资产锁。

## 安装

### Claude Code

把本仓库作为插件加载，skill 位于 `skills/seedance-ai-film-yhy/`。

### 手动

```bash
cp -r skills/seedance-ai-film-yhy ~/.claude/skills/
```

其他支持 SKILL.md 的 agent 同理。正文是纯 Markdown，不绑定某一家模型。

## 用法

```text
题材：都市爱情
时长：30秒
画幅：2.39:1
故事梗概：暴雨夜，女主在咖啡馆等一个不会来的人，结尾她决定自己走进雨里。
想要的感觉：写实电影感，冷暖对比，结尾留白。
参考素材：@图片1 女主，@图片2 咖啡馆，@音频1 女主声线
```

你会得到：生成设置建议、可直接粘贴的提示词、资产锁、风险自检。完整示例见 [examples/rainy-cafe.md](examples/rainy-cafe.md)。

也可以直接丢一条现有提示词，让它按 2.5 规范优化和审计；或丢一条参考视频，让它拆镜反推成 Seedance 提示词（探针脚本：`skills/seedance-ai-film-yhy/scripts/reverse_probe.py`，零依赖，只需 ffmpeg）。

## 校验脚本

```bash
python3 skills/seedance-ai-film-yhy/scripts/validate_prompt.py prompt.txt --duration 30
```

检查整秒时间戳、时间轴连续性、总时长、参考素材绑定、字幕和 BGM 禁止项、过长台词。

## 资料来源

规格和公式依据即梦官方手册整理并改写：[即梦 Seedance 2.5 使用手册](https://jimeng.jianying.com/tutorials/seedance-2-5)。平台规则变化时以官方手册为准。

参考视频反推拆解的方法受开源项目 [GPT-code-video-skills](https://github.com/zhenbai123/GPT-code-video-skills)（MIT）与 rea-video 的逆向拆解思路启发，相关文件为面向 Seedance 2.5 的原创改写。

## 许可证

MIT。见 [LICENSE](LICENSE)。
