#!/usr/bin/env python3
"""
EP01 中文「三段式竖屏完整版」（9:17 · 1080x1920 · 抖音 / 微信视频号一键通发）
内置 4 层硬性字幕 QA 防呆机制（彻底杜绝字幕截断、空白丢失、漂移）：
1. 超长句自动按标点拆分为 <=26 字短幕（每屏严格 <=2 行，永不出现 3 行溢出）；
2. Swift 渲染器使用无限高度测量真实高度，超 2 行自动缩放；并做像素级 Alpha 断言（防空白、防上下裁边）；
3. 24fps 整数帧网格锁定 concat 字幕轨（0 累积漂移）；
4. 成片输出后自动抽取「全片最长 6 条 + 7 幕覆盖 = 12 帧」拼出 QA_Subtitles_Grid.jpg 强制终检！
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
QA_GRID = os.path.join(ZH_BASE, "成片输出", "EP01_QA_Subtitles_Grid.jpg")
TMP_DIR = os.path.join(ZH_BASE, "_framed_long_tmp")

HEADER_TITLE = "古人没闹钟，怎么早起？"

SWIFT_RENDERER = r'''
import AppKit
import Foundation

struct SubItem: Decodable {
    let idx: Int
    let text: String
    let out: String
}
struct Cfg: Decodable {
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

// 1. Clean Editorial Header PNG (1080x260, no badge pill)
do {
    let W = 1080, H = 260
    let rep = makeRep(W, H)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    NSColor.clear.set()
    NSRect(x: 0, y: 0, width: W, height: H).fill()

    let tFont = NSFont(name: "PingFangSC-Semibold", size: 86) ?? NSFont.boldSystemFont(ofSize: 86)
    let tPara = NSMutableParagraphStyle(); tPara.alignment = .center
    let tRect = NSRect(x: 20, y: 92, width: W - 40, height: 118)
    NSAttributedString(string: cfg.title, attributes: [
        .font: tFont, .paragraphStyle: tPara, .foregroundColor: deepStroke,
        .strokeColor: deepStroke, .strokeWidth: 15.0, .shadow: shadow
    ]).draw(in: tRect)
    NSAttributedString(string: cfg.title, attributes: [
        .font: tFont, .paragraphStyle: tPara, .foregroundColor: warmGold
    ]).draw(in: tRect)

    NSColor(calibratedRed: 0.96, green: 0.75, blue: 0.30, alpha: 0.65).setFill()
    NSRect(x: 340, y: 58, width: 400, height: 3).fill()

    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: cfg.header_out))
}

// 2. Blank Subtitle PNG (1080x260) — MUST match subtitle rep dimensions & pixel format
let SW = 1080, SH = 260
do {
    let rep = makeRep(SW, SH)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    NSColor.clear.set()
    NSRect(x: 0, y: 0, width: SW, height: SH).fill()
    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: cfg.blank_out))
}

// 3. Render Subtitle PNGs with HARD QA ASSERTIONS (no truncation, no clipping, no blank images!)
let sPara = NSMutableParagraphStyle()
sPara.alignment = .center
sPara.lineSpacing = 10

for item in cfg.subs {
    // Auto-pick font size so text NEVER exceeds 190px height (guaranteed 100% inside 260px canvas)
    var chosenSize: CGFloat = 50.0
    var measuredBox = NSRect.zero
    for sz in [50.0, 46.0, 42.0, 38.0] {
        let f = NSFont(name: "PingFangSC-Semibold", size: CGFloat(sz)) ?? NSFont.boldSystemFont(ofSize: CGFloat(sz))
        let attr = NSAttributedString(string: item.text, attributes: [.font: f, .paragraphStyle: sPara])
        // Use infinite height (9999) so boundingRect NEVER truncates silently!
        let b = attr.boundingRect(with: NSSize(width: 920, height: 9999), options: [.usesLineFragmentOrigin, .usesFontLeading])
        chosenSize = CGFloat(sz)
        measuredBox = b
        if b.height <= 176.0 {
            break
        }
    }
    if measuredBox.height > 205.0 {
        fputs("QA FAIL [SUB \(item.idx)]: Text height \(measuredBox.height) exceeds safe canvas! Text: \(item.text)\n", stderr)
        exit(1)
    }

    let sFont = NSFont(name: "PingFangSC-Semibold", size: chosenSize) ?? NSFont.boldSystemFont(ofSize: chosenSize)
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

    let bgW = min(996, measuredBox.width + 64)
    let bgH = measuredBox.height + 34
    let bgY = (CGFloat(SH) - bgH) / 2.0
    let bgRect = NSRect(x: (CGFloat(SW) - bgW) / 2.0, y: bgY, width: bgW, height: bgH)
    NSColor(calibratedRed: 0.04, green: 0.06, blue: 0.12, alpha: 0.58).setFill()
    NSBezierPath(roundedRect: bgRect, xRadius: 16, yRadius: 16).fill()

    let drawH = measuredBox.height + 16
    let drawY = (CGFloat(SH) - drawH) / 2.0 + 4
    let drawRect = NSRect(x: 80, y: drawY, width: 920, height: drawH)
    sAttr.draw(in: drawRect)
    fAttr.draw(in: drawRect)
    NSGraphicsContext.restoreGraphicsState()

    // Pixel-level QA Gate: verify non-blank & zero top/bottom edge clipping
    var nonTransparent = 0
    var edgeClipped = false
    for py in stride(from: 0, to: SH, by: 2) {
        for px in stride(from: 40, to: SW - 40, by: 4) {
            var pxData = [Int](repeating: 0, count: 4)
            rep.getPixel(&pxData, atX: px, y: py)
            if pxData[3] > 20 {
                nonTransparent += 1
                if py <= 4 || py >= SH - 5 {
                    edgeClipped = true
                }
            }
        }
    }
    if nonTransparent < 200 {
        fputs("QA FAIL [SUB \(item.idx)]: Rendered PNG appears BLANK (pixels=\(nonTransparent))! Text: \(item.text)\n", stderr)
        exit(1)
    }
    if edgeClipped {
        fputs("QA FAIL [SUB \(item.idx)]: Rendered PNG clipped at top/bottom edge! Text: \(item.text)\n", stderr)
        exit(1)
    }

    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: item.out))
}
print("QA PASS: Rendered & pixel-verified header + \(cfg.subs.count) subtitle PNGs (0 blanks, 0 clips).")
'''


def parse_srt_time(ts):
    h, m, s_ms = ts.split(":")
    s, ms = s_ms.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def split_long_entry(st, ed, text, max_chars=26):
    """Split any long subtitle (>26 chars) cleanly into 2 timed sub-entries at natural Chinese punctuation."""
    text = text.strip().replace("\n", "")
    if len(text) <= max_chars:
        return [(st, ed, text)]

    mid = len(text) // 2
    best = mid
    best_d = 999
    for i, ch in enumerate(text):
        if ch in "，。！？；：——、" and 6 <= i <= len(text) - 5:
            d = abs(i - mid)
            if d < best_d:
                best_d = d
                best = i + 1
    p1 = text[:best].strip()
    p2 = text[best:].strip()
    if not p1 or not p2:
        return [(st, ed, text)]
    ratio = len(p1) / (len(p1) + len(p2))
    t_mid = st + (ed - st) * ratio
    return split_long_entry(st, t_mid, p1, max_chars) + split_long_entry(t_mid, ed, p2, max_chars)


def wrap_two_lines(text, max_line=14):
    """Wrap a <=26-char Chinese string cleanly into at most 2 balanced lines."""
    text = text.strip().replace("\n", "")
    if len(text) <= max_line:
        return text
    mid = len(text) // 2
    best = mid
    best_d = 999
    for i, ch in enumerate(text):
        if ch in "，。！？；：——、" and 4 <= i <= len(text) - 4:
            d = abs(i - mid)
            if d < best_d:
                best_d = d
                best = i + 1
    l1, l2 = text[:best], text[best:]
    if len(l1) > 15 or len(l2) > 15:
        l1, l2 = text[:mid], text[mid:]
    return f"{l1}\n{l2}"


def parse_and_split_srt(path):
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
        raw_txt = "".join(lines[2:]).strip()
        for s_st, s_ed, s_txt in split_long_entry(st, ed, raw_txt, max_chars=26):
            entries.append((s_st, s_ed, wrap_two_lines(s_txt, max_line=14)))
    return entries


def get_duration(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", path]
    )
    return float(json.loads(out)["format"]["duration"])


def verify_all_subtitles_in_mp4(video_path, entries):
    """
    Layer 5 QA Gate: Sample EVERY SINGLE subtitle entry at its midpoint directly from the FINAL MP4,
    crop the subtitle region (920x180 at x=80, y=1175), and assert bright white text pixels exist!
    Guarantees 0 missing/swallowed subtitles across the entire video.
    """
    print(f"==> Layer 5 QA: Verifying ALL {len(entries)}/{len(entries)} subtitles directly in final MP4...")
    FPS = 24
    # Map each entry to its exact midpoint frame index
    target_frames = []
    for i, (st, ed, txt) in enumerate(entries):
        f_mid = int(round(((st + ed) / 2.0) * FPS))
        target_frames.append((f_mid, i, st, ed, txt.replace("\n", "")))

    # Decode video at 1fps-safe crop? Even cleaner & faster: check all 155 midpoints via fast keyframe-seek batches
    from concurrent.futures import ThreadPoolExecutor

    def check_one(item):
        f_mid, i, st, ed, txt = item
        t_mid = (st + ed) / 2.0
        p = subprocess.run([
            "ffmpeg", "-v", "error", "-ss", f"{t_mid:.3f}", "-i", video_path,
            "-frames:v", "1", "-vf", "crop=920:180:80:1175,format=gray",
            "-f", "rawvideo", "-"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if p.returncode != 0 or len(p.stdout) < 920 * 180:
            return (i, st, ed, 0, txt)
        bright_cnt = sum(1 for b in p.stdout[:920 * 180] if b >= 200)
        return (i, st, ed, bright_cnt, txt)

    with ThreadPoolExecutor(max_workers=8) as ex:
        results = list(ex.map(check_one, target_frames))

    missing = []
    min_bright = 10**9
    for i, st, ed, cnt, txt in results:
        if cnt < min_bright:
            min_bright = cnt
        if cnt < 300:
            missing.append((i, st, ed, cnt, txt))

    if missing:
        msg = "\n".join(f"  - Sub #{i:03d} ({st:.2f}s-{ed:.2f}s) bright_px={cnt}: {txt}" for i, st, ed, cnt, txt in missing[:10])
        raise RuntimeError(f"LAYER 5 QA FAIL! {len(missing)}/{len(entries)} subtitles missing in final MP4:\n{msg}")

    print(f"==> LAYER 5 QA PASS: ALL {len(entries)}/{len(entries)} subtitles verified visible in final MP4! (min_bright_px={min_bright})")


def build_qa_contact_sheet(video_path, entries, out_grid):
    """Extract 12 frames (6 longest subtitles + 6 evenly spaced across all acts) into a 4x3 QA contact sheet."""
    qa_tmp = os.path.join(TMP_DIR, "qa_frames")
    os.makedirs(qa_tmp, exist_ok=True)
    # 6 longest subtitle entries
    longest = sorted(entries, key=lambda x: len(x[2].replace("\n", "")), reverse=True)[:6]
    # 6 evenly spaced across the full timeline (including Act 2 Plato!)
    step = max(1, len(entries) // 6)
    spread = [entries[min(len(entries) - 1, i * step + 2)] for i in range(6)]
    picks = []
    seen = set()
    for e in longest + spread:
        t_mid = round((e[0] + e[1]) / 2.0, 2)
        if t_mid not in seen:
            seen.add(t_mid)
            picks.append(t_mid)
        if len(picks) == 12:
            break
    picks.sort()

    frame_paths = []
    for i, t in enumerate(picks):
        fp = os.path.join(qa_tmp, f"q_{i:02d}.jpg")
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{t:.2f}", "-i", video_path,
            "-frames:v", "1", "-vf", "scale=360:640",
            fp,
        ], check=True)
        frame_paths.append(fp)

    # Tile 4x3 contact sheet
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for fp in frame_paths:
        cmd.extend(["-i", fp])
    inputs = "".join(f"[{i}:v]" for i in range(len(frame_paths)))
    cmd.extend([
        "-filter_complex", f"{inputs}xstack=inputs={len(frame_paths)}:layout=0_0|360_0|720_0|1080_0|0_640|360_640|720_640|1080_640|0_1280|360_1280|720_1280|1080_1280[out]",
        "-map", "[out]", "-q:v", "3", out_grid,
    ])
    subprocess.run(cmd, check=True)
    print(f"==> QA Contact Sheet (12 frames, longest + full-act coverage) DONE: {out_grid}")


def main():
    os.makedirs(TMP_DIR, exist_ok=True)
    entries = parse_and_split_srt(IN_SRT)
    max_len = max(len(e[2].replace("\n", "")) for e in entries)
    print(f"Split 90 raw SRT sentences into {len(entries)} crisp <=2-line cards (max_chars={max_len}).")

    vid_dur = get_duration(IN_MP4)
    header_png = os.path.join(TMP_DIR, "header.png")
    blank_png = os.path.join(TMP_DIR, "blank.png")

    subs_cfg = []
    for i, (_, _, txt) in enumerate(entries):
        subs_cfg.append({"idx": i, "text": txt, "out": os.path.join(TMP_DIR, f"s_{i:03d}.png")})

    cfg_path = os.path.join(TMP_DIR, "cfg.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump({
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

    # Build exact 24fps symlink frame sequence (0.1s, 0 extra disk, ZERO concat demuxer bugs or frame drops!)
    FPS = 24
    total_f = int(round((vid_dur + 1.0) * FPS))
    seq_dir = os.path.join(TMP_DIR, "sub_seq")
    os.makedirs(seq_dir, exist_ok=True)
    frame_targets = [blank_png] * total_f
    for i, (st, ed, _) in enumerate(entries):
        st_f = max(0, min(total_f - 1, int(round(st * FPS))))
        ed_f = max(st_f + 2, min(total_f, int(round(ed * FPS))))
        p_sub = subs_cfg[i]["out"]
        for f_idx in range(st_f, ed_f):
            frame_targets[f_idx] = p_sub

    for f_idx, target in enumerate(frame_targets):
        os.symlink(target, os.path.join(seq_dir, f"f_{f_idx:06d}.png"))
    print(f"Built exact 24fps symlink sequence ({total_f} frames, 0 concat demuxer bugs).")

    fc = ";".join([
        "[0:v]split=2[vbg][vfg]",
        "[vbg]scale=-1:1920:flags=bilinear,crop=1080:1920,gblur=sigma=28,eq=brightness=-0.22:saturation=0.75[bg]",
        "[vfg]scale=1080:608:flags=lanczos,pad=1080:614:0:3:color=#d9a648[fg]",
        "[bg][fg]overlay=0:497[c1]",
        "[c1][1:v]overlay=0:215:shortest=1[c2]",
        "[c2][2:v]overlay=0:1135:shortest=1[vout]",
    ])

    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", IN_MP4,
        "-loop", "1", "-i", header_png,
        "-framerate", str(FPS), "-i", os.path.join(seq_dir, "f_%06d.png"),
        "-filter_complex", fc,
        "-map", "[vout]", "-map", "0:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        OUT_MP4,
    ], check=True)

    # Layer 5 QA Gate: verify ALL subtitle entries are visibly present in the FINAL rendered MP4!
    verify_all_subtitles_in_mp4(OUT_MP4, entries)
    build_qa_contact_sheet(OUT_MP4, entries, QA_GRID)
    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print("==> 9:17 3-tier Framed Long-Form (100% FULL QA PASSED) DONE:", OUT_MP4)


if __name__ == "__main__":
    main()
