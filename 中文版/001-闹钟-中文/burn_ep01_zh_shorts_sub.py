#!/usr/bin/env python3
"""
Burn crisp editorial Chinese hard subtitles onto EP01_Shorts_ZH_1080x1920.mp4
using macOS Swift AppKit PNG rendering + FFmpeg overlay.
Safe zone: Y=1390..1580 (avoids Douyin / WeChat Channels bottom & right UI overlays).
"""

import json
import os
import shutil
import subprocess

ZH_BASE = "/Users/hectorhe/万物进化/中文版/001-闹钟-中文"
IN_MP4 = os.path.join(ZH_BASE, "成片输出", "EP01_Shorts_ZH_1080x1920.mp4")
OUT_MP4 = os.path.join(ZH_BASE, "成片输出", "EP01_Shorts_ZH_1080x1920_SUB.mp4")
TMP_DIR = os.path.join(ZH_BASE, "_shorts_subs")

LINES = [
    "闹钟发明之前，\n古人到底怎么保证不迟到？",
    "两千多年前的古希腊，\n柏拉图为了治学生早课迟到，",
    "造了一台水压汽笛——\n滴水一整夜，天亮靠气压尖叫。",
    "可水钟太贵了，\n中世纪普通人在蜡烛里插铁钉，",
    "中国古人更雅致，\n把铜球用丝线挂在线香上。",
    "烧到刻度，哐当一声砸进铜盘——\n只响一下，还容易把房子点了。",
    "于是“人肉闹钟”上场了。",
    "中国街头有官府敲锣报时的\n打更人；",
    "而工业革命时期的英国，\n诞生了按户收费的“敲窗人”，",
    "凌晨五点拿长竹竿甚至吹豆枪，\n朝你二楼玻璃发射干豌豆。",
    "那谁来叫醒敲窗人？\n没人，他们只能熬通宵。",
    "1787年第一台个人机械闹钟诞生，\n却被焊死只能凌晨四点响；",
    "六十年后，才终于能自由调时间。",
    "兜了一大圈，今天最火的日出灯，\n又在模拟我们逃离两千年的太阳。",
    "完整版进化史主页已更，点个关注，\n下期看古人没冰箱怎么造冰！",
]

SWIFT_RENDERER = r'''
import AppKit
import Foundation

struct SubItem: Decodable {
    let idx: Int
    let text: String
    let out: String
}

let jsonPath = CommandLine.arguments[1]
let data = try! Data(contentsOf: URL(fileURLWithPath: jsonPath))
let items = try! JSONDecoder().decode([SubItem].self, from: data)

let W = 1080
let H = 260

let font = NSFont(name: "PingFangSC-Semibold", size: 58) ?? NSFont.boldSystemFont(ofSize: 58)
let para = NSMutableParagraphStyle()
para.alignment = .center
para.lineSpacing = 12

let shadow = NSShadow()
shadow.shadowColor = NSColor(calibratedRed: 0, green: 0, blue: 0, alpha: 0.92)
shadow.shadowOffset = NSSize(width: 0, height: -4)
shadow.shadowBlurRadius = 10

let strokeColor = NSColor(calibratedRed: 0.04, green: 0.05, blue: 0.09, alpha: 1.0)
let fillColor = NSColor(calibratedRed: 0.99, green: 0.97, blue: 0.91, alpha: 1.0)

for item in items {
    let rep = NSBitmapImageRep(
        bitmapDataPlanes: nil,
        pixelsWide: W,
        pixelsHigh: H,
        bitsPerSample: 8,
        samplesPerPixel: 4,
        hasAlpha: true,
        isPlanar: false,
        colorSpaceName: .deviceRGB,
        bytesPerRow: 0,
        bitsPerPixel: 0
    )!
    NSGraphicsContext.saveGraphicsState()
    let ctx = NSGraphicsContext(bitmapImageRep: rep)!
    NSGraphicsContext.current = ctx
    NSColor.clear.set()
    NSRect(x: 0, y: 0, width: W, height: H).fill()

    let strokeAttrs: [NSAttributedString.Key: Any] = [
        .font: font,
        .paragraphStyle: para,
        .foregroundColor: strokeColor,
        .strokeColor: strokeColor,
        .strokeWidth: 14.0,
        .shadow: shadow
    ]
    let fillAttrs: [NSAttributedString.Key: Any] = [
        .font: font,
        .paragraphStyle: para,
        .foregroundColor: fillColor
    ]

    let sAttr = NSAttributedString(string: item.text, attributes: strokeAttrs)
    let fAttr = NSAttributedString(string: item.text, attributes: fillAttrs)
    let box = sAttr.boundingRect(with: NSSize(width: 920, height: 240), options: [.usesLineFragmentOrigin, .usesFontLeading])
    let y = (CGFloat(H) - box.height) / 2.0
    let drawRect = NSRect(x: 80, y: y, width: 920, height: box.height + 16)

    // Soft translucent pill behind text for guaranteed contrast
    let bgW = min(980, box.width + 64)
    let bgH = box.height + 34
    let bgRect = NSRect(x: (CGFloat(W) - bgW) / 2.0, y: (CGFloat(H) - bgH) / 2.0 + 4, width: bgW, height: bgH)
    let bgPath = NSBezierPath(roundedRect: bgRect, xRadius: 18, yRadius: 18)
    NSColor(calibratedRed: 0.04, green: 0.06, blue: 0.11, alpha: 0.52).setFill()
    bgPath.fill()

    sAttr.draw(in: drawRect)
    fAttr.draw(in: drawRect)

    NSGraphicsContext.restoreGraphicsState()
    let png = rep.representation(using: .png, properties: [:])!
    try! png.write(to: URL(fileURLWithPath: item.out))
}
print("Rendered \(items.count) subtitle PNGs cleanly.")
'''


def get_duration(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", path]
    )
    return float(json.loads(out)["format"]["duration"])


def main():
    os.makedirs(TMP_DIR, exist_ok=True)
    dur = get_duration(IN_MP4)
    # Allocate proportional timestamps cleanly across duration
    weights = [len(x.replace("\n", "")) for x in LINES]
    total_w = sum(weights)
    items = []
    timings = []
    cur = 0.08
    usable = dur - 0.30
    for i, (line, w) in enumerate(zip(LINES, weights)):
        seg = usable * (w / total_w)
        png_path = os.path.join(TMP_DIR, f"sub_{i:02d}.png")
        items.append({"idx": i, "text": line, "out": png_path})
        timings.append((png_path, cur, cur + seg - 0.04))
        cur += seg

    json_path = os.path.join(TMP_DIR, "subs.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    swift_path = os.path.join(TMP_DIR, "render_subs.swift")
    bin_path = os.path.join(TMP_DIR, "render_subs")
    with open(swift_path, "w", encoding="utf-8") as f:
        f.write(SWIFT_RENDERER)

    subprocess.run(["swiftc", swift_path, "-o", bin_path], check=True)
    subprocess.run([bin_path, json_path], check=True)

    # Overlay all PNGs via FFmpeg filter_complex
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", IN_MP4]
    for png_path, _, _ in timings:
        cmd.extend(["-i", png_path])

    fc_parts = []
    prev = "[0:v]"
    for idx, (_, st, ed) in enumerate(timings):
        inp = f"[{idx + 1}:v]"
        out = f"[v{idx}]" if idx < len(timings) - 1 else "[vout]"
        fc_parts.append(
            f"{prev}{inp}overlay=0:1360:enable='between(t,{st:.3f},{ed:.3f})'{out}"
        )
        prev = out

    cmd.extend([
        "-filter_complex", ";".join(fc_parts),
        "-map", "[vout]", "-map", "0:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        OUT_MP4,
    ])
    subprocess.run(cmd, check=True)
    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print("==> Burned Chinese Shorts Subtitles DONE:", OUT_MP4)


if __name__ == "__main__":
    main()
