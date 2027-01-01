#!/usr/bin/env python3
"""Mechanical checks for a Seedance prompt (v0.8.5).

Usage:
    python3 validate_prompt.py prompt.txt --duration 15 --assets 4  # duration=单元秒数
    cat prompt.txt | python3 validate_prompt.py --duration 30

--mode feedable (default, the deliverable): single-unit density band
200-330 chars/sec (15s: 3000-5000, 30s: 6000-10000), hard cap 15000.
Below the band floor warns density不足 (补字段细节, not padding);
above the band ceiling warns about attention dilution. Without a
positive --duration only the 15000 hard cap is checked. Asset count
and dialogue share are reported as numbers/reference only (no asset
cap, dialogue share set by the scene), never judged as over-limit.
--mode director: optional master breakdown density/field checks.
Density problems are warnings, not hard failures. Continuity checks
warn when start/end state, axis, eyeline, left/right hand, prop state,
or emotion signals are missing, and when bare emotion adjectives
（悲伤地/愤怒地 etc.) appear without observable signals nearby.
Asset binding uses numbered references (@图片1/@视频1/@音频1 style)
matching the upload order in the asset list (A01=@图片1, A02=@图片2, ...).
Defect-registry machine checks (v0.6.3, references/defect-registry.md)
warn on: subtitle prohibition missing or single mention (D01), watermark
prohibition missing (D02), aspect-ratio declaration missing (D25),
left/right hand not both specified (D16), start/end state missing
(D15), asset binding missing in director mode (D04/D09), readable-text
prohibition missing when signs/vehicles/ packaging mentioned (D21).
It cannot judge creative quality.
"""

import argparse
import re
import sys

TIMESTAMP = re.compile(r"(\d+(?:\.\d+)?)\s*[-–—~]\s*(\d+(?:\.\d+)?)\s*s", re.IGNORECASE)
# Numbered reference binding: @图片N/@视频N/@音频N, matching upload order.
REFERENCE = re.compile(r"@\s*((?:图片|图|视频|音频|Image|Video|Audio)\s*\d+)", re.IGNORECASE)
SEGMENT = re.compile(r"(\d+(?:\.\d+)?)\s*[-–—~]\s*(\d+(?:\.\d+)?)\s*s", re.IGNORECASE)

# Director-mode required fields: label -> keywords, any one hit counts.
REQUIRED_FIELDS = {
    "景别": ["特写", "近景", "中景", "全景", "远景"],
    "焦段感": ["mm", "焦段", "广角", "长焦"],
    "机位": ["机位", "贴地", "平视", "俯拍", "仰拍", "过肩", "腰高", "膝高"],
    "运镜": ["推", "拉", "摇", "横移", "跟拍", "环绕", "固定机位", "运镜"],
    "构图": ["构图", "三分", "留白", "前景", "纵深"],
    "动作/表情/视线": ["视线", "表情", "眉头", "嘴角", "抬手", "转身", "步"],
    "服装道具": ["服装", "风衣", "外套", "道具", "手里", "握"],
    "环境": ["环境", "背景", "地面", "雨", "雾", "街道", "室内"],
    "光线": ["光源", "色温", "暖光", "冷光", "逆光", "明暗比", "K "],
    "色彩": ["色彩", "色调", "冷暖", "饱和"],
    "声音": ["环境声", "音效", "台词", "音乐", "雨声", "声"],
    "转场": ["转场", "切镜", "硬切", "叠化", "遮罩", "不切镜", "一镜到底"],
    "禁止项": ["不要", "禁止", "不能出现"],
}
VAGUE_WORDS = ["电影感", "氛围感", "高级感", "唯美", "震撼", "流畅的运镜"]
EMOTION_WORDS = ["悲伤地", "愤怒地", "开心地", "深情地", "绝望地", "感动地", "痛苦地", "焦急地"]
SIGNAL_HINTS = ["视线", "眼神", "眨眼", "嘴角", "喉结", "呼吸", "手指", "攥", "肩膀", "下颌", "眉头", "吞咽"]
CONTINUITY_FIELDS = {
    "起始状态": ["起始状态", "段首状态", "开始时"],
    "结束状态": ["结束状态", "段末状态", "结尾状态"],
    "轴线/左右": ["轴线", "画面左", "画面右"],
    "视线方向": ["视线"],
    "左右手": ["左手", "右手"],
    "物品状态": ["台账", "杯柄", "朝向", "满杯", "合拢", "开着", "关着", "状态"],
    "情绪信号": SIGNAL_HINTS,
}
PARAM_HINTS = ["mm", "K", "色温", "明暗比", "三分", "贴地", "平视", "俯拍", "仰拍"]


def char_count(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def density_checks(text: str, duration: float | None, mode: str) -> list[str]:
    warnings: list[str] = []
    chars = char_count(text)
    if mode == "director":
        if duration:
            floor = int(duration * 270)  # ~300 chars/s target, -10% tolerance
            target = int(duration * 300)
            if chars < floor:
                warnings.append(
                    f"详案密度不足：{chars} 字，{duration:g}s 目标约 {target} 字"
                    f"（约300字/秒，下限 {floor} 字）。多半有机位、光线、声音没交代，补参数不要凑形容词。"
                )
            else:
                warnings.append(f"详案密度：{chars} 字，约 {chars / duration:.0f} 字/秒。")
        # Per-segment required-field check.
        parts = SEGMENT.split(text)
        # split yields [pre, start, end, body, start, end, body, ...]
        for i in range(1, len(parts) - 2, 3):
            label = f"{parts[i]}-{parts[i + 1]}s"
            body = parts[i + 2]
            missing = [
                name for name, kws in REQUIRED_FIELDS.items()
                if not any(kw in body for kw in kws)
            ]
            if missing:
                warnings.append(f"{label} 段缺必填项：{'、'.join(missing)}。")
        for word in VAGUE_WORDS:
            for m in re.finditer(re.escape(word), text):
                window = text[max(0, m.start() - 40): m.end() + 40]
                if not any(h in window for h in PARAM_HINTS):
                    warnings.append(f"虚词「{word}」附近没有可执行参数（焦段/色温/光比/构图），落到数值再交付。")
                    break
    elif mode == "feedable":
        hi = 15000
        if chars > hi:
            warnings.append(f"投喂版 {chars} 字符，超过硬上限 {hi}。删复述不删硬性标准。")
        elif duration and duration > 0:
            floor = int(duration * 200)
            ceiling = int(duration * 330)
            if chars < floor:
                warnings.append(
                    f"投喂版密度不足：{chars} 字符，{duration:g}s 区间 {floor}-{ceiling} 字"
                    f"（每秒200-330字）。补字段细节（机位/动作/表情/光线/声音）到下限以上，不凑形容词不复述。"
                )
            elif chars > ceiling:
                warnings.append(
                    f"投喂版 {chars} 字符，高于 {duration:g}s 区间上限 {ceiling} 字"
                    f"（每秒200-330字）。删复述防注意力稀释，不删连续性锁。"
                )
            else:
                warnings.append(
                    f"投喂版密度：{chars} 字符，约 {chars / duration:.0f} 字/秒，"
                    f"在 {duration:g}s 区间 {floor}-{ceiling} 字内。"
                )
        else:
            warnings.append(
                f"投喂版 {chars} 字符，硬上限 {hi} 内；未给 --duration，"
                "密度区间（每秒200-330字）未机检，传 --duration <单元秒数> 再查。"
            )
    return warnings


def continuity_checks(text: str, mode: str | None) -> list[str]:
    warnings: list[str] = []
    # Whole-text presence: director breakdowns must carry all fields;
    if not REFERENCE.search(text):
        warnings.append("提示词没有 @图片N 绑定：资产没被点名等于没上传。")
    # feedable prompts at least start/end state hints when multi-segment.
    stamps = TIMESTAMP.findall(text)
    multi = len(stamps) >= 2
    if mode == "director" or multi:
        for name, kws in CONTINUITY_FIELDS.items():
            if not any(kw in text for kw in kws):
                warnings.append(f"连续性缺项：全文没写「{name}」。物品位置、人物左右、状态继承靠它防穿帮，补上再交付。")
    # Per-segment: director segments should carry state + eyeline.
    if mode == "director":
        parts = SEGMENT.split(text)
        for i in range(1, len(parts) - 2, 3):
            label = f"{parts[i]}-{parts[i + 1]}s"
            body = parts[i + 2]
            missing = [n for n in ("起始状态", "结束状态", "视线方向", "情绪信号")
                       if not any(kw in body for kw in CONTINUITY_FIELDS[n])]
            if missing:
                warnings.append(f"{label} 段连续性/表演缺项：{'、'.join(missing)}。")
    for word in EMOTION_WORDS:
        for m in re.finditer(re.escape(word), text):
            window = text[max(0, m.start() - 60): m.end() + 60]
            hits = sum(1 for h in SIGNAL_HINTS if h in window)
            if hits < 2:
                warnings.append(f"情绪词「{word}」附近具体信号不足（视线/嘴角/呼吸/手指等至少 2 个），落到可拍信号再交付。")
                break
    return warnings


def defect_registry_checks(text: str, mode: str | None) -> list[str]:
    """Machine-checkable subset of references/defect-registry.md."""
    warnings: list[str] = []
    # D01 subtitle/title text generated into frame
    sub_mentions = text.count("字幕")
    if sub_mentions == 0:
        warnings.append("D01 缺陷风险：全文没提字幕禁止。段内+全局各写一次不要字幕，标题字后期加。")
    elif sub_mentions == 1:
        warnings.append("D01 缺陷风险：字幕禁止只出现一次。台词段与全局结尾各强调一次。")
    if ("{" in text or "台词" in text) and "无文字" not in text and "不要字幕" not in text:
        warnings.append("D01 缺陷风险：有台词但没写画面无文字/不要字幕，台词段是字幕高发区。")
    # D02 watermark / corner logo
    if "水印" not in text:
        warnings.append("D02 缺陷风险：没写不要水印/角标，资产图与主提示词双重禁止。")
    # D25 aspect ratio declaration
    if not re.search(r"(16\s*[:：]\s*9|9\s*[:：]\s*16|2\.39\s*[:：]\s*1|4\s*[:：]\s*3|1\s*[:：]\s*1|画幅)", text):
        warnings.append("D25 缺陷风险：没声明画幅（如16:9/9:16/2.39:1），资产图画幅须与成片一致。")
    # D16 left/right hand
    if "左手" not in text or "右手" not in text:
        warnings.append("D16 缺陷风险：左右手未双写，持物手分工写死防交换。")
    # D15 start/end state inheritance
    if "起始状态" not in text and "段首状态" not in text:
        warnings.append("D15 缺陷风险：没写起始状态，道具消失/瞬移靠状态继承防。")
    if "结束状态" not in text and "段末状态" not in text and "结尾状态" not in text:
        warnings.append("D15 缺陷风险：没写结束状态，下一段无从继承。")
    # D04/D09 asset binding in director mode
    if not REFERENCE.search(text):
        warnings.append("D04/D09 缺陷风险：无 @图片N 绑定，脸与空间必漂。")
    # D21 readable text on signs/vehicles/packaging
    if any(k in text for k in ("招牌", "车身", "车牌", "包装", "柜号", "屏幕", "标识", "号码", "票面")) and "模糊不可读" not in text and "无可读" not in text:
        warnings.append("D21 缺陷风险：提到招牌/车身/包装但没写文字模糊不可读，资产图先预模糊。")
    # D03 currency
    if any(k in text for k in ("纸币", "硬币", "钞票")) and "人民币" not in text and "模糊" not in text:
        warnings.append("D03 缺陷风险：货币出镜但没锁本地样式/模糊文字，配道具特写资产。")
    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a Seedance prompt v0.8.5")
    parser.add_argument("path", nargs="?", help="Prompt text file, or stdin when omitted")
    parser.add_argument("--duration", type=float, help="Expected total duration in seconds")
    parser.add_argument("--mode", choices=["director", "feedable"], default="feedable", help="feedable = deliverable unit (default); director = optional master")
    parser.add_argument("--assets", type=int, help="Asset image count (reported only; no asset cap)")
    parser.add_argument("--total-duration", type=float, help="Full film duration (kept for compatibility; no longer used for an asset cap)")
    args = parser.parse_args()

    text = open(args.path, encoding="utf-8").read() if args.path else sys.stdin.read()
    errors: list[str] = []
    warnings: list[str] = []

    stamps = [(float(a), float(b)) for a, b in TIMESTAMP.findall(text)]
    if not stamps:
        warnings.append("没有找到时间戳。超过约 10 秒的提示词建议按整秒分段。")
    else:
        for start, end in stamps:
            if start != int(start) or end != int(end):
                warnings.append(f"时间戳 {start}-{end}s 非整秒：只许声音先行类0.5秒切点，其余用整秒。")
            if end <= start:
                errors.append(f"时间戳 {start}-{end}s 结束不晚于开始。")
        ordered = sorted(stamps)
        for (_, prev_end), (start, _) in zip(ordered, ordered[1:]):
            if start < prev_end:
                errors.append(f"时间段重叠：{start}s 开始时上一段到 {prev_end}s 才结束。")
            elif start > prev_end:
                warnings.append(f"时间轴有空档：{prev_end}s 到 {start}s 没有描述。")
        total = max(end for _, end in stamps)
        if args.duration and abs(total - args.duration) > 0.01:
            errors.append(f"时间轴总时长 {total:g}s 与预期 {args.duration:g}s 不一致。")
        if total > 30 and "超长" not in text and not args.duration:
            warnings.append("总时长超过 30 秒。确认使用超长视频模式，并在开头重述时长和画幅。")

    refs = [r.rstrip(".-") for r in REFERENCE.findall(text)]

    if "字幕" not in text:
        warnings.append("没有提到字幕。不要字幕时，在段内和全局结尾各写一次。")
    if "bgm" not in text.lower() and "音乐" not in text and "配乐" not in text:
        warnings.append("没有提到音乐或 BGM。写清要什么音乐，或明确不要 BGM。")

    dialogue = re.findall(r"\{([^}]+)\}", text)
    lines = dialogue
    for line in lines:
        if len(line) > 60:
            warnings.append(f"台词较长（{len(line)} 字），确认时长装得下：{line[:24]}…")

    if args.assets is not None:
        # No asset cap (since v0.8.2). Report the count only; whether each asset
        # earns its place is judged by the three gates in asset-package.md.
        warnings.append(
            f"资产 {args.assets} 张（不设张数上限，仅报告数值）。"
            "逐张确认过三关：删了会穿帮、投喂版点名用途、本身能生成干净。"
        )
    if lines and args.duration:
        speak = sum(len(l) for l in lines) / 4.0  # ~4 chars/sec spoken
        share = speak / args.duration
        # Dialogue share is set by the scene, not a hard line (since v0.8.2).
        # 40% is kept only as the old reference line for a sanity check.
        if share > 0.40:
            warnings.append(
                f"台词估算 {speak:.0f}s，占 {share:.0%}（仅报告数值；高于旧版40%参考线，"
                "占比按戏定，确认停顿/动作/反应留白够不够，不够再拆句或延时长）。"
            )
        else:
            warnings.append(f"台词估算 {speak:.0f}s，占 {share:.0%}（仅报告数值，占比按戏定）。")
    if args.mode:
        warnings.extend(density_checks(text, args.duration, args.mode))
    warnings.extend(continuity_checks(text, args.mode))
    warnings.extend(defect_registry_checks(text, args.mode))
    if args.assets == 0:
        warnings = [w for w in warnings if "绑定" not in w and "D04/D09" not in w]
        warnings.append("纯文生模式：无资产，脸与空间靠文字锁，预期漂移高于有资产，只用于试方向。")

    for item in errors:
        print(f"ERROR: {item}")
    for item in warnings:
        print(f"WARN: {item}")
    if not errors and not warnings:
        print("OK: 机械检查通过。")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
