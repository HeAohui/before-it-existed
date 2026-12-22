#!/usr/bin/env python3
"""
方案 A：9:16 竖屏「三段式电影画框」零裁切精华版（抖音 / 视频号 / 小红书最优形态）
- 100% 保留 16:9 完整构图（不切任何一毫米原画！）
- 动态高斯模糊暗调氛围背景
- 顶部安全区复古杂志大标题
- 画面正下方黄金字幕区（Y=1145..1340，彻底避开抖音/视频号底部标题和右侧按钮）
"""

import json
import os
import re
import shutil
import subprocess

EN_BASE = "/Users/hectorhe/万物进化/001-闹钟-英文"
EN_IMG_DIR = os.path.join(EN_BASE, "素材-水粉图")
EN_VID_DIR = os.path.join(EN_BASE, "素材-动态视频")

ZH_BASE = "/Users/hectorhe/万物进化/中文版/001-闹钟-中文"
CN_IMG_DIR = os.path.join(ZH_BASE, "素材-中国补充图")
AUD_DIR = os.path.join(ZH_BASE, "素材-中文配音")
OUT_DIR = os.path.join(ZH_BASE, "成片输出")
WORK_DIR = os.path.join(ZH_BASE, "_framed_shorts_tmp")

FPS = 24
W16, H16 = 1080, 608  # Exact 16:9 movie frame inside 1080x1920
SW, SH = 1080, 1920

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

SWIFT_ASSETS = r'''
import AppKit
import Foundation

struct SubItem: Decodable {
    let text: String
    let out: String
}
struct Config: Decodable {
    let header_out: String
    let subs: [SubItem]
}

let cfgPath = CommandLine.arguments[1]
let cfg = try! JSONDecoder().decode(Config.self, from: Data(contentsOf: URL(fileURLWithPath: cfgPath)))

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

// 1. Render Top Editorial Header PNG (1080x260)
do {
    let W = 1080, H = 260
    let rep = makeRep(W, H)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    NSColor.clear.set()
    NSRect(x: 0, y: 0, width: W, height: H).fill()

    // Gold series pill
    let pillW: CGFloat = 330, pillH: CGFloat = 52
    let pillRect = NSRect(x: (CGFloat(W) - pillW)/2, y: 192, width: pillW, height: pillH)
    NSColor(calibratedRed: 0.95, green: 0.70, blue: 0.22, alpha: 0.96).setFill()
    NSBezierPath(roundedRect: pillRect, xRadius: 10, yRadius: 10).fill()

    let bFont = NSFont(name: "PingFangSC-Semibold", size: 30) ?? NSFont.boldSystemFont(ofSize: 30)
    let bPara = NSMutableParagraphStyle(); bPara.alignment = .center
    NSAttributedString(string: "万物进化史 · EP01", attributes: [
        .font: bFont, .paragraphStyle: bPara,
        .foregroundColor: NSColor(calibratedRed: 0.05, green: 0.08, blue: 0.14, alpha: 1.0),
        .kern: 2.5
    ]).draw(in: NSRect(x: 0, y: 196, width: W, height: 44))

    // Main title
    let tFont = NSFont(name: "PingFangSC-Semibold", size: 78) ?? NSFont.boldSystemFont(ofSize: 78)
    let tPara = NSMutableParagraphStyle(); tPara.alignment = .center
    let titleText = "古人没闹钟，怎么早起？"
    let tRect = NSRect(x: 20, y: 68, width: W - 40, height: 108)
    NSAttributedString(string: titleText, attributes: [
        .font: tFont, .paragraphStyle: tPara, .foregroundColor: deepStroke,
        .strokeColor: deepStroke, .strokeWidth: 14.0, .shadow: shadow
    ]).draw(in: tRect)
    NSAttributedString(string: titleText, attributes: [
        .font: tFont, .paragraphStyle: tPara, .foregroundColor: warmGold
    ]).draw(in: tRect)

    // Thin gold divider accent below header
    NSColor(calibratedRed: 0.96, green: 0.75, blue: 0.30, alpha: 0.65).setFill()
    NSRect(x: 340, y: 36, width: 400, height: 3).fill()

    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: cfg.header_out))
}

// 2. Render Subtitle PNGs (1080x220)
let sFont = NSFont(name: "PingFangSC-Semibold", size: 54) ?? NSFont.boldSystemFont(ofSize: 54)
let sPara = NSMutableParagraphStyle()
sPara.alignment = .center
sPara.lineSpacing = 10

for item in cfg.subs {
    let W = 1080, H = 220
    let rep = makeRep(W, H)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
    NSColor.clear.set()
    NSRect(x: 0, y: 0, width: W, height: H).fill()

    let sAttr = NSAttributedString(string: item.text, attributes: [
        .font: sFont, .paragraphStyle: sPara, .foregroundColor: deepStroke,
        .strokeColor: deepStroke, .strokeWidth: 12.0, .shadow: shadow
    ])
    let fAttr = NSAttributedString(string: item.text, attributes: [
        .font: sFont, .paragraphStyle: sPara, .foregroundColor: pureWhite
    ])
    let box = sAttr.boundingRect(with: NSSize(width: 920, height: 200), options: [.usesLineFragmentOrigin, .usesFontLeading])
    let y = (CGFloat(H) - box.height) / 2.0
    let drawRect = NSRect(x: 80, y: y, width: 920, height: box.height + 14)

    let bgW = min(980, box.width + 60)
    let bgH = box.height + 30
    let bgRect = NSRect(x: (CGFloat(W) - bgW) / 2.0, y: (CGFloat(H) - bgH) / 2.0 + 4, width: bgW, height: bgH)
    NSColor(calibratedRed: 0.04, green: 0.06, blue: 0.12, alpha: 0.56).setFill()
    NSBezierPath(roundedRect: bgRect, xRadius: 16, yRadius: 16).fill()

    sAttr.draw(in: drawRect)
    fAttr.draw(in: drawRect)
    NSGraphicsContext.restoreGraphicsState()
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: item.out))
}
print("Rendered header + \(cfg.subs.count) framed subtitle PNGs.")
'''


def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        print("FFMPEG ERROR:", " ".join(cmd))
        print(p.stderr[-1500:])
        raise RuntimeError("Command failed")
    return p


def get_duration(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", path]
    )
    return float(json.loads(out)["format"]["duration"])


def resolve_img(img_name):
    p_cn = os.path.join(CN_IMG_DIR, img_name)
    return p_cn if os.path.exists(p_cn) else os.path.join(EN_IMG_DIR, img_name)


def allocate_durations(total_dur, fixed_durs, flex_weights):
    rem = max(len(flex_weights) * 1.5, total_dur - sum(fixed_durs))
    w_sum = sum(flex_weights)
    return [rem * (w / w_sum) for w in flex_weights]


def normalize_loudness(in_mp4, out_mp4, target_i=-14.0, target_tp=-1.0, target_lra=7.0):
    p1 = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", in_mp4,
        "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json",
        "-f", "null", "-",
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    stats = json.loads(m.group(0))
    ln = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:linear=true:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}"
    )
    run([
        "ffmpeg", "-y", "-v", "error", "-i", in_mp4,
        "-c:v", "copy", "-af", ln,
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", out_mp4,
    ])


def main():
    os.makedirs(WORK_DIR, exist_ok=True)
    shorts_audio = os.path.join(AUD_DIR, "07_Shorts_ZH.mp3")
    s_dur = get_duration(shorts_audio)

    # Step 1: Assemble uncropped 16:9 master reel (1080x608)
    def v_clip(vid_name, out_p, start, end, sfx_vol=0.20):
        dur = end - start
        vf = f"scale={W16}:{H16}:flags=lanczos,fps={FPS},format=yuv420p"
        af = f"volume={sfx_vol:.3f},afade=t=in:st=0:d=0.1,afade=t=out:st={max(0,dur-0.15):.3f}:d=0.15"
        run([
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{start:.3f}", "-t", f"{dur:.3f}",
            "-i", os.path.join(EN_VID_DIR, vid_name),
            "-vf", vf, "-af", af,
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", out_p,
        ])

    def i_clip(img_name, out_p, dur):
        dur = max(1.0, float(dur))
        frames = max(1, int(round(dur * FPS)))
        vf = (
            f"scale={W16*2}:{H16*2}:flags=lanczos,"
            f"zoompan=z='1.0+0.06*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W16}x{H16}:fps={FPS},"
            f"format=yuv420p"
        )
        run([
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-i", resolve_img(img_name),
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-vf", vf, "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", out_p,
        ])

    flex_s = allocate_durations(s_dur, [2.0, 2.0, 7.5, 2.0, 4.5, 7.5, 3.5, 3.0, 4.5], [1.0, 1.6, 1.6, 1.1, 1.3])
    sc = []
    p = os.path.join(WORK_DIR, "f_01a.mp4"); v_clip("S12_CandleNailDrop.mp4", p, 2.2, 4.2, 0.15); sc.append(p)
    p = os.path.join(WORK_DIR, "f_01b.mp4"); v_clip("S12_CandleNailDrop.mp4", p, 5.8, 7.8, 0.35); sc.append(p)
    p = os.path.join(WORK_DIR, "f_02.mp4"); i_clip("S08_PlatoAcademy.jpg", p, flex_s[0]); sc.append(p)
    p = os.path.join(WORK_DIR, "f_03.mp4"); v_clip("S09_PlatoCutaway.mp4", p, 0.0, 7.5, 0.22); sc.append(p)
    p = os.path.join(WORK_DIR, "f_04.mp4"); v_clip("S12_CandleNailDrop.mp4", p, 5.8, 7.8, 0.35); sc.append(p)
    p = os.path.join(WORK_DIR, "f_05cn.mp4"); i_clip("CN01_DragonIncenseAlarm.jpg", p, flex_s[1]); sc.append(p)
    p = os.path.join(WORK_DIR, "f_06.mp4"); v_clip("S13_CandleFireRisk.mp4", p, 0.0, 4.5, 0.20); sc.append(p)
    p = os.path.join(WORK_DIR, "f_07cn.mp4"); i_clip("CN02_NightWatchman.jpg", p, flex_s[2]); sc.append(p)
    p = os.path.join(WORK_DIR, "f_08.mp4"); v_clip("S15_KnockerUpper.mp4", p, 0.0, 7.5, 0.20); sc.append(p)
    p = os.path.join(WORK_DIR, "f_09.mp4"); i_clip("S17_LeviHutchins1787.jpg", p, flex_s[3]); sc.append(p)
    p = os.path.join(WORK_DIR, "f_10.mp4"); v_clip("S18_MechanicalGears.mp4", p, 0.0, 3.5, 0.20); sc.append(p)
    p = os.path.join(WORK_DIR, "f_11.mp4"); v_clip("S19_TwinBellClock.mp4", p, 0.0, 3.0, 0.20); sc.append(p)
    p = os.path.join(WORK_DIR, "f_12.mp4"); v_clip("S22_SunriseLamp.mp4", p, 0.0, 4.5, 0.22); sc.append(p)
    p = os.path.join(WORK_DIR, "f_13.mp4"); i_clip("S23_EvolutionPanorama.jpg", p, flex_s[4]); sc.append(p)

    list_file = os.path.join(WORK_DIR, "list.txt")
    with open(list_file, "w") as f:
        for clip in sc:
            f.write(f"file '{clip}'\n")
    reel_16x9 = os.path.join(WORK_DIR, "reel_16x9.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", reel_16x9])

    # Step 2: Render Header + Subtitle PNGs via Swift
    header_png = os.path.join(WORK_DIR, "header.png")
    reel_dur = get_duration(reel_16x9)
    weights = [len(x.replace("\n", "")) for x in LINES]
    total_w = sum(weights)
    subs_cfg = []
    timings = []
    cur = 0.08
    usable = reel_dur - 0.30
    for i, (line, w) in enumerate(zip(LINES, weights)):
        seg = usable * (w / total_w)
        p_png = os.path.join(WORK_DIR, f"sub_{i:02d}.png")
        subs_cfg.append({"text": line, "out": p_png})
        timings.append((p_png, cur, cur + seg - 0.04))
        cur += seg

    cfg_path = os.path.join(WORK_DIR, "cfg.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump({"header_out": header_png, "subs": subs_cfg}, f, ensure_ascii=False, indent=2)
    swift_path = os.path.join(WORK_DIR, "render.swift")
    bin_path = os.path.join(WORK_DIR, "render")
    with open(swift_path, "w", encoding="utf-8") as f:
        f.write(SWIFT_ASSETS)
    subprocess.run(["swiftc", swift_path, "-o", bin_path], check=True)
    subprocess.run([bin_path, cfg_path], check=True)

    # Step 3: Compose 3-tier 9:16 video using -loop 1 for header and concat demuxer for subtitles (100% reliable)
    blank_png = os.path.join(WORK_DIR, "blank_sub.png")
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black@0.0:s=1080x220:d=0.1,format=rgba", "-frames:v", "1", blank_png])
    sub_concat = os.path.join(WORK_DIR, "sub_concat.txt")
    c_t = 0.0
    with open(sub_concat, "w", encoding="utf-8") as f:
        for p_png, st, ed in timings:
            if st > c_t + 0.01:
                f.write(f"file '{blank_png}'\nduration {st - c_t:.4f}\n")
                c_t = st
            f.write(f"file '{p_png}'\nduration {max(0.05, ed - c_t):.4f}\n")
            c_t = ed
        if reel_dur > c_t:
            f.write(f"file '{blank_png}'\nduration {reel_dur - c_t + 1.0:.4f}\n")
        f.write(f"file '{blank_png}'\n")

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", reel_16x9,
        "-i", shorts_audio,
        "-loop", "1", "-i", header_png,
        "-f", "concat", "-safe", "0", "-i", sub_concat,
    ]
    fc = [
        f"[0:v]split=2[vbg][vfg]",
        f"[vbg]scale=-1:{SH}:flags=bilinear,crop={SW}:{SH},gblur=sigma=28,eq=brightness=-0.22:saturation=0.75[bg]",
        f"[vfg]pad={W16}:{H16+6}:0:3:color=#d9a648[fg]",
        f"[bg][fg]overlay=0:497[c1]",
        f"[c1][2:v]overlay=0:215:shortest=1[c2]",
        f"[c2][3:v]overlay=0:1145:shortest=1[vout]",
        "[0:a]aresample=48000,aformat=channel_layouts=stereo,apad[sfx]",
        "[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,volume=1.12[vo]",
        "[vo][sfx]amix=inputs=2:duration=shortest:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]",
    ]

    raw_out = os.path.join(WORK_DIR, "framed_raw.mp4")
    final_out = os.path.join(OUT_DIR, "EP01_Shorts_ZH_Framed_SUB.mp4")
    cmd.extend([
        "-filter_complex", ";".join(fc),
        "-map", "[vout]", "-map", "[aout]",
        "-t", f"{reel_dur:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        raw_out,
    ])
    run(cmd)
    normalize_loudness(raw_out, final_out)
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("==> Plan A (3-tier Framed Shorts) DONE:", final_out)


if __name__ == "__main__":
    main()
