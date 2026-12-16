#!/usr/bin/env python3
"""Mechanical checks for a Seedance 2.5 prompt.

Usage:
    python3 validate_prompt.py prompt.txt [--duration 30]
    cat prompt.txt | python3 validate_prompt.py --duration 30

Checks timestamps, reference binding, dialogue placement hints, and
global prohibitions. It cannot judge creative quality.
"""

import argparse
import re
import sys

TIMESTAMP = re.compile(r"(\d+(?:\.\d+)?)\s*[-–—~]\s*(\d+(?:\.\d+)?)\s*s", re.IGNORECASE)
REFERENCE = re.compile(r"@\s*(图片|图|视频|音频|Image|Video|Audio)\s*(\d+)", re.IGNORECASE)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a Seedance 2.5 prompt")
    parser.add_argument("path", nargs="?", help="Prompt text file, or stdin when omitted")
    parser.add_argument("--duration", type=float, help="Expected total duration in seconds")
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
                errors.append(f"时间戳 {start}-{end}s 不是整秒，2.5 建议用整秒。")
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

    refs = REFERENCE.findall(text)
    if refs:
        seen = {(kind.lower(), num) for kind, num in refs}
        for kind, num in sorted(seen):
            mentions = [m for m in refs if m[0].lower() == kind and m[1] == num]
            if len(mentions) == 1:
                warnings.append(f"@{kind}{num} 只出现一次。确认已写清它的用途，人物再入画时可重复绑定。")

    if "字幕" not in text:
        warnings.append("没有提到字幕。不要字幕时，在段内和全局结尾各写一次。")
    if "bgm" not in text.lower() and "音乐" not in text and "配乐" not in text:
        warnings.append("没有提到音乐或 BGM。写清要什么音乐，或明确不要 BGM。")

    dialogue = re.findall(r"\{([^}]+)\}|“([^”]+)”", text)
    lines = [a or b for a, b in dialogue]
    for line in lines:
        if len(line) > 60:
            warnings.append(f"台词较长（{len(line)} 字），确认时长装得下：{line[:24]}…")

    for item in errors:
        print(f"ERROR: {item}")
    for item in warnings:
        print(f"WARN: {item}")
    if not errors and not warnings:
        print("OK: 机械检查通过。")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
