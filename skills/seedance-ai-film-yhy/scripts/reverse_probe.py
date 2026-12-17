#!/usr/bin/env python3
"""Probe a reference video for reverse breakdown.

Zero-dependency (python3 + ffmpeg/ffprobe). Extracts metadata, scene-cut
points, a storyboard contact sheet, and first/mid/last frames per shot.
It only reads the input video and writes images/JSON to --out.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = run(["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", "-show_streams", str(path)])
    if r.returncode != 0:
        sys.exit(f"ffprobe failed: {r.stderr.strip()}")
    data = json.loads(r.stdout)
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), {})
    audio = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    return {
        "duration_s": round(float(data["format"].get("duration", 0)), 2),
        "width": video.get("width"), "height": video.get("height"),
        "fps": video.get("avg_frame_rate"),
        "has_audio": audio is not None,
        "audio_codec": audio.get("codec_name") if audio else None,
    }


def scene_cuts(path, threshold):
    r = run(["ffmpeg", "-i", str(path), "-filter:v",
             f"select='gt(scene,{threshold})',showinfo",
             "-f", "null", "-"])
    cuts = []
    for line in r.stderr.splitlines():
        if "showinfo" in line and "pts_time:" in line:
            t = float(line.split("pts_time:")[1].split()[0])
            if t > 0.2:
                cuts.append(round(t, 2))
    return cuts


def extract_frame(path, t, out, width=480):
    run(["ffmpeg", "-y", "-ss", str(t), "-i", str(path),
         "-frames:v", "1", "-vf", f"scale={width}:-1", str(out)])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("video")
    ap.add_argument("--out", default="reverse-out")
    ap.add_argument("--scene-threshold", type=float, default=0.4,
                    help="0-1, lower = more cuts detected (default 0.4)")
    args = ap.parse_args()

    src = Path(args.video)
    if not src.exists():
        sys.exit(f"not found: {src}")
    out = Path(args.out)
    (out / "shots").mkdir(parents=True, exist_ok=True)

    info = probe(src)
    cuts = scene_cuts(src, args.scene_threshold)
    bounds = [0.0] + cuts + [info["duration_s"]]
    shots = [{"index": i + 1, "start_s": bounds[i], "end_s": bounds[i + 1],
              "duration_s": round(bounds[i + 1] - bounds[i], 2)}
             for i in range(len(bounds) - 1) if bounds[i + 1] - bounds[i] > 0.1]

    for shot in shots:
        mid = (shot["start_s"] + shot["end_s"]) / 2
        frames = []
        for label, t in [("first", shot["start_s"] + 0.05),
                         ("mid", mid),
                         ("last", max(shot["start_s"], shot["end_s"] - 0.2))]:
            f = out / "shots" / f"shot_{shot['index']:03d}_{label}.jpg"
            extract_frame(src, t, f)
            frames.append(str(f))
        shot["frames"] = frames

    # Storyboard: one mid-frame per shot tiled into a contact sheet.
    mids = [s["frames"][1] for s in shots]
    if mids:
        cols = min(6, len(mids))
        inputs, pads = [], []
        for i, m in enumerate(mids):
            inputs += ["-i", m]
            pads.append(f"[{i}:v]scale=480:270:force_original_aspect_ratio=decrease,"
                        f"pad=480:270:(ow-iw)/2:(oh-ih)/2[v{i}]")
        layout = "|".join(f"{(i % cols) * 480}_{(i // cols) * 270}"
                          for i in range(len(mids)))
        if len(mids) == 1:
            fc = pads[0].replace("[v0]", "")
        else:
            fc = ";".join(pads) + ";" + "".join(f"[v{i}]" for i in range(len(mids))) \
                + f"xstack=inputs={len(mids)}:layout={layout}"
        run(["ffmpeg", "-y", *inputs, "-filter_complex", fc,
             str(out / "storyboard.jpg")])

    (out / "probe.json").write_text(json.dumps(info, indent=2))
    (out / "shots.json").write_text(json.dumps(shots, indent=2))
    print(f"{info['duration_s']}s, {len(shots)} shots -> {out}/")
    for s in shots:
        print(f"  shot {s['index']:03d}: {s['start_s']:.2f}-{s['end_s']:.2f}s")


if __name__ == "__main__":
    main()
