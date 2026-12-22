#!/usr/bin/env python3
"""
方案 B：16:9 横屏完整版（9:34）烧录电影级中文硬字幕（适用于抖音中视频 / 微信视频号横屏直发）
- 读取 EP01_AlarmClock_ZH.srt，用 Swift AppKit 批量生成 1920x150 透明字幕条 PNG
- 用 FFmpeg concat 拼成单条透明字幕流（qtrle），单次 overlay 到 1080p 横屏母版（极快、零内存爆炸）
- 输出：EP01_AlarmClock_ZH_1080p_SUB.mp4
"""

import json
import os
import re
import shutil
import subprocess

ZH_BASE = "/Users/hectorhe/万物进化/中文版/001-闹钟-中文"
IN_MP4 = os.path.join(ZH_BASE, "成片输出", "EP01_AlarmClock_ZH_1080p.mp4")
IN_SRT = os.path.join(ZH_BASE, "成片输出", "EP01_AlarmClock_ZH.srt")
OUT_MP4 = os.path.join(ZH_BASE, "成片输出", "EP01_AlarmClock_ZH_1080p_SUB.mp4")
TMP_DIR = os.path.join(ZH_BASE, "_long_sub_tmp")

SWIFT_RENDERER = r'''
import AppKit
import Foundation

struct SubItem: Decodable {
    let text: String
    let out: String
}
struct Cfg: Decodable {
    let blank_out: String
    let subs: [SubItem]
}

let cfg = try! JSONDecoder().decode(Cfg.self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
let W = 1920, H = 160

func makeRep() -> NSBitmapImageRep {
    return NSBitmapImageRep(
        bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H,
        bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
        colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0
    )!
}

// Blank transparent PNG
do {
    let rep = makeRep()
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    NSColor.clear.set()
    NSRect(x: 0, y: 0, width: W, height: H).fill()
    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: cfg.blank_out))
}

let font = NSFont(name: "PingFangSC-Semibold", size: 46) ?? NSFont.boldSystemFont(ofSize: 46)
let para = NSMutableParagraphStyle()
para.alignment = .center
para.lineSpacing = 8

let shadow = NSShadow()
shadow.shadowColor = NSColor(calibratedRed: 0, green: 0, blue: 0, alpha: 0.90)
shadow.shadowOffset = NSSize(width: 0, height: -3)
shadow.shadowBlurRadius = 8

let strokeColor = NSColor(calibratedRed: 0.03, green: 0.05, blue: 0.09, alpha: 1.0)
let fillColor = NSColor(calibratedRed: 0.99, green: 0.98, blue: 0.94, alpha: 1.0)

for item in cfg.subs {
    let rep = makeRep()
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    NSColor.clear.set()
    NSRect(x: 0, y: 0, width: W, height: H).fill()

    let sAttr = NSAttributedString(string: item.text, attributes: [
        .font: font, .paragraphStyle: para, .foregroundColor: strokeColor,
        .strokeColor: strokeColor, .strokeWidth: 10.0, .shadow: shadow
    ])
    let fAttr = NSAttributedString(string: item.text, attributes: [
        .font: font, .paragraphStyle: para, .foregroundColor: fillColor
    ])
    let box = sAttr.boundingRect(with: NSSize(width: 1680, height: 140), options: [.usesLineFragmentOrigin, .usesFontLeading])
    let y = (CGFloat(H) - box.height) / 2.0
    let drawRect = NSRect(x: 120, y: y, width: 1680, height: box.height + 12)

    let bgW = min(1760, box.width + 54)
    let bgH = box.height + 24
    let bgRect = NSRect(x: (CGFloat(W) - bgW) / 2.0, y: (CGFloat(H) - bgH) / 2.0 + 3, width: bgW, height: bgH)
    NSColor(calibratedRed: 0.03, green: 0.05, blue: 0.10, alpha: 0.54).setFill()
    NSBezierPath(roundedRect: bgRect, xRadius: 12, yRadius: 12).fill()

    sAttr.draw(in: drawRect)
    fAttr.draw(in: drawRect)
    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: item.out))
}
print("Rendered \(cfg.subs.count) long-form Chinese subtitle PNGs.")
'''


def parse_srt_time(ts):
    h, m, s_ms = ts.split(":")
    s, ms = s_ms.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def wrap_zh(text, max_chars=26):
    text = text.strip().replace("\n", "")
    if len(text) <= max_chars:
        return text
    # Split near center, preferring Chinese punctuation
    mid = len(text) // 2
    best = mid
    best_dist = 999
    for i, ch in enumerate(text):
        if ch in "，。！？；：——、" and 6 <= i <= len(text) - 5:
            d = abs(i - mid)
            if d < best_dist:
                best_dist = d
                best = i + 1
    return text[:best] + "\n" + text[best:]


def parse_srt(path):
    with open(path, "r", encoding="utf-8") as f:
        blocks = re.split(r"\n\s*\n", f.read().strip())
    entries = []
    for b in blocks:
        lines = b.strip().splitlines()
        if len(lines) < 3:
            continue
        m = re.match(r"(\d\d:\d\d:\d\d,\d\d\d)\s*-->\s*(\d\d:\d\d:\d\d,\d\d\d)", lines[1].strip())
        if not m:
            continue
        st = parse_srt_time(m.group(1))
        ed = parse_srt_time(m.group(2))
        txt = wrap_zh("".join(lines[2:]))
        entries.append((st, ed, txt))
    return entries


def get_duration(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", path]
    )
    return float(json.loads(out)["format"]["duration"])


def main():
    os.makedirs(TMP_DIR, exist_ok=True)
    entries = parse_srt(IN_SRT)
    vid_dur = get_duration(IN_MP4)
    blank_png = os.path.join(TMP_DIR, "blank.png")

    subs_cfg = []
    for i, (_, _, txt) in enumerate(entries):
        p = os.path.join(TMP_DIR, f"s_{i:03d}.png")
        subs_cfg.append({"text": txt, "out": p})

    cfg_path = os.path.join(TMP_DIR, "cfg.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump({"blank_out": blank_png, "subs": subs_cfg}, f, ensure_ascii=False)
    swift_path = os.path.join(TMP_DIR, "render.swift")
    bin_path = os.path.join(TMP_DIR, "render")
    with open(swift_path, "w", encoding="utf-8") as f:
        f.write(SWIFT_RENDERER)
    subprocess.run(["swiftc", swift_path, "-o", bin_path], check=True)
    subprocess.run([bin_path, cfg_path], check=True)

    # Build FFmpeg concat list for alpha subtitle track
    concat_txt = os.path.join(TMP_DIR, "sub_track.txt")
    cur = 0.0
    with open(concat_txt, "w", encoding="utf-8") as f:
        for i, (st, ed, _) in enumerate(entries):
            if st > cur + 0.01:
                f.write(f"file '{blank_png}'\nduration {st - cur:.4f}\n")
                cur = st
            dur = max(0.05, ed - cur)
            f.write(f"file '{subs_cfg[i]['out']}'\nduration {dur:.4f}\n")
            cur += dur
        if vid_dur > cur:
            f.write(f"file '{blank_png}'\nduration {vid_dur - cur + 1.0:.4f}\n")
        f.write(f"file '{blank_png}'\n")

    # Single-pass overlay of concat image stream onto 1080p video!
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", IN_MP4,
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-filter_complex", "[0:v][1:v]overlay=0:900:shortest=1[vout]",
        "-map", "[vout]", "-map", "0:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        OUT_MP4,
    ], check=True)
    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print("==> Plan B (16:9 Long-Form Hard Subtitles) DONE:", OUT_MP4)


if __name__ == "__main__":
    main()
