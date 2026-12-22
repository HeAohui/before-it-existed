#!/usr/bin/env python3
"""
EP01 中文「三段式竖屏完整版」（9:34 · 1080x1920 · 抖音 / 微信视频号一键通发）
- 直接复用已调好 -14 LUFS 的 EP01_AlarmClock_ZH_1080p.mp4 与 EP01_AlarmClock_ZH.srt
- 100% 零裁切 16:9 电影画框（1080x608 + 暖金细描边）
- 顶部安全区复古杂志大标题 + 画面正下方黄金安全区大号中文硬字幕（避开底部标题栏）
- 输出：EP01_AlarmClock_ZH_Framed_Long_SUB.mp4
"""

import json
import os
import re
import shutil
import subprocess

ZH_BASE = "/Users/hectorhe/万物进化/中文版/001-闹钟-中文"
IN_MP4 = os.path.join(ZH_BASE, "成片输出", "EP01_AlarmClock_ZH_1080p.mp4")
IN_SRT = os.path.join(ZH_BASE, "成片输出", "EP01_AlarmClock_ZH.srt")
OUT_MP4 = os.path.join(ZH_BASE, "成片输出", "EP01_AlarmClock_ZH_Framed_Long_SUB.mp4")
TMP_DIR = os.path.join(ZH_BASE, "_framed_long_tmp")

SERIES_BADGE = "万物进化史 · EP01"
HEADER_TITLE = "古人没闹钟，怎么早起？"

SWIFT_RENDERER = r'''
import AppKit
import Foundation

struct SubItem: Decodable {
    let text: String
    let out: String
}
struct Cfg: Decodable {
    let badge: String
    let title: String
    let header_out: String
    let blank_out: String
    let subs: [SubItem]
}

let cfg = try! JSONDecoder().decode(Cfg.self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))

func makeRep(_ w: Int, _ h: Int) -> NSBitmapImageRep {
    return NSBitmapImageRep(
        bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h,
        bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
        colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0
    )!
}

let shadow = NSShadow()
shadow.shadowColor = NSColor(calibratedRed: 0, green: 0, blue: 0, alpha: 0.90)
shadow.shadowOffset = NSSize(width: 0, height: -5)
shadow.shadowBlurRadius = 12
let deepStroke = NSColor(calibratedRed: 0.03, green: 0.05, blue: 0.10, alpha: 1.0)
let pureWhite = NSColor(calibratedRed: 0.99, green: 0.98, blue: 0.95, alpha: 1.0)
let warmGold = NSColor(calibratedRed: 0.99, green: 0.78, blue: 0.28, alpha: 1.0)

// 1. Header PNG (1080x260)
do {
    let W = 1080, H = 260
    let rep = makeRep(W, H)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    NSColor.clear.set()
    NSRect(x: 0, y: 0, width: W, height: H).fill()

    let pillW: CGFloat = 330, pillH: CGFloat = 52
    let pillRect = NSRect(x: (CGFloat(W) - pillW)/2, y: 192, width: pillW, height: pillH)
    NSColor(calibratedRed: 0.95, green: 0.70, blue: 0.22, alpha: 0.96).setFill()
    NSBezierPath(roundedRect: pillRect, xRadius: 10, yRadius: 10).fill()

    let bFont = NSFont(name: "PingFangSC-Semibold", size: 30) ?? NSFont.boldSystemFont(ofSize: 30)
    let bPara = NSMutableParagraphStyle(); bPara.alignment = .center
    NSAttributedString(string: cfg.badge, attributes: [
        .font: bFont, .paragraphStyle: bPara,
        .foregroundColor: NSColor(calibratedRed: 0.05, green: 0.08, blue: 0.14, alpha: 1.0),
        .kern: 2.5
    ]).draw(in: NSRect(x: 0, y: 196, width: W, height: 44))

    let tFont = NSFont(name: "PingFangSC-Semibold", size: 78) ?? NSFont.boldSystemFont(ofSize: 78)
    let tPara = NSMutableParagraphStyle(); tPara.alignment = .center
    let tRect = NSRect(x: 20, y: 68, width: W - 40, height: 108)
    NSAttributedString(string: cfg.title, attributes: [
        .font: tFont, .paragraphStyle: tPara, .foregroundColor: deepStroke,
        .strokeColor: deepStroke, .strokeWidth: 14.0, .shadow: shadow
    ]).draw(in: tRect)
    NSAttributedString(string: cfg.title, attributes: [
        .font: tFont, .paragraphStyle: tPara, .foregroundColor: warmGold
    ]).draw(in: tRect)

    NSColor(calibratedRed: 0.96, green: 0.75, blue: 0.30, alpha: 0.65).setFill()
    NSRect(x: 340, y: 36, width: 400, height: 3).fill()

    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: cfg.header_out))
}

// 2. Blank Subtitle PNG (1080x240)
let SW = 1080, SH = 240
do {
    let rep = makeRep(SW, SH)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    NSColor.clear.set()
    NSRect(x: 0, y: 0, width: SW, height: SH).fill()
    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: cfg.blank_out))
}

// 3. Subtitle PNGs (1080x240)
let sFont = NSFont(name: "PingFangSC-Semibold", size: 50) ?? NSFont.boldSystemFont(ofSize: 50)
let sPara = NSMutableParagraphStyle()
sPara.alignment = .center
sPara.lineSpacing = 10

for item in cfg.subs {
    let rep = makeRep(SW, SH)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    NSColor.clear.set()
    NSRect(x: 0, y: 0, width: SW, height: SH).fill()

    let sAttr = NSAttributedString(string: item.text, attributes: [
        .font: sFont, .paragraphStyle: sPara, .foregroundColor: deepStroke,
        .strokeColor: deepStroke, .strokeWidth: 11.0, .shadow: shadow
    ])
    let fAttr = NSAttributedString(string: item.text, attributes: [
        .font: sFont, .paragraphStyle: sPara, .foregroundColor: pureWhite
    ])
    let box = sAttr.boundingRect(with: NSSize(width: 920, height: 220), options: [.usesLineFragmentOrigin, .usesFontLeading])
    let y = (CGFloat(SH) - box.height) / 2.0
    let drawRect = NSRect(x: 80, y: y, width: 920, height: box.height + 14)

    let bgW = min(980, box.width + 58)
    let bgH = box.height + 28
    let bgRect = NSRect(x: (CGFloat(SW) - bgW) / 2.0, y: (CGFloat(SH) - bgH) / 2.0 + 4, width: bgW, height: bgH)
    NSColor(calibratedRed: 0.04, green: 0.06, blue: 0.12, alpha: 0.56).setFill()
    NSBezierPath(roundedRect: bgRect, xRadius: 16, yRadius: 16).fill()

    sAttr.draw(in: drawRect)
    fAttr.draw(in: drawRect)
    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: item.out))
}
print("Rendered header + \(cfg.subs.count) vertical long-form subtitle PNGs.")
'''


def parse_srt_time(ts):
    h, m, s_ms = ts.split(":")
    s, ms = s_ms.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def wrap_zh_vertical(text, max_line=16):
    text = text.strip().replace("\n", "")
    if len(text) <= max_line:
        return text
    # Split cleanly into 2 balanced lines (or 3 if very long)
    if len(text) <= max_line * 2:
        mid = len(text) // 2
        best, best_d = mid, 999
        for i, ch in enumerate(text):
            if ch in "，。！？；：——、" and 4 <= i <= len(text) - 4:
                d = abs(i - mid)
                if d < best_d:
                    best_d, best = d, i + 1
        return text[:best] + "\n" + text[best:]
    # 3 lines fallback
    n = len(text)
    c1, c2 = n // 3, (2 * n) // 3
    return text[:c1] + "\n" + text[c1:c2] + "\n" + text[c2:]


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
        entries.append((parse_srt_time(m.group(1)), parse_srt_time(m.group(2)), wrap_zh_vertical("".join(lines[2:]))))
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
    header_png = os.path.join(TMP_DIR, "header.png")
    blank_png = os.path.join(TMP_DIR, "blank.png")

    subs_cfg = []
    for i, (_, _, txt) in enumerate(entries):
        subs_cfg.append({"text": txt, "out": os.path.join(TMP_DIR, f"s_{i:03d}.png")})

    cfg_path = os.path.join(TMP_DIR, "cfg.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump({
            "badge": SERIES_BADGE,
            "title": HEADER_TITLE,
            "header_out": header_png,
            "blank_out": blank_png,
            "subs": subs_cfg,
        }, f, ensure_ascii=False)

    swift_path = os.path.join(TMP_DIR, "render.swift")
    bin_path = os.path.join(TMP_DIR, "render")
    with open(swift_path, "w", encoding="utf-8") as f:
        f.write(SWIFT_RENDERER)
    subprocess.run(["swiftc", swift_path, "-o", bin_path], check=True)
    subprocess.run([bin_path, cfg_path], check=True)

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

    fc = ";".join([
        "[0:v]split=2[vbg][vfg]",
        "[vbg]scale=-1:1920:flags=bilinear,crop=1080:1920,gblur=sigma=28,eq=brightness=-0.22:saturation=0.75[bg]",
        "[vfg]scale=1080:608:flags=lanczos,pad=1080:614:0:3:color=#d9a648[fg]",
        "[bg][fg]overlay=0:497[c1]",
        "[c1][1:v]overlay=0:215:shortest=1[c2]",
        "[c2][2:v]overlay=0:1140:shortest=1[vout]",
    ])

    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", IN_MP4,
        "-loop", "1", "-i", header_png,
        "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "0:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        OUT_MP4,
    ], check=True)
    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print("==> 9:34 3-tier Framed Long-Form DONE:", OUT_MP4)


if __name__ == "__main__":
    main()
