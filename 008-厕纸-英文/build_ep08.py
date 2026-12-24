#!/usr/bin/env python3
"""
EP08 (Before Toilet Paper: What Ancient Humans Actually Used) — Full Automated Build Script
- Uses Volcengine Seed-TTS 3.0 `.timings.json` + `scripts/timeline_sync.py` (0.000s A/V/Sub drift!)
- Integrates 9 QA-vetted Veo 3.1-Lite dynamic clips (`S01, S03, S06 [0.0-4.6s], S08, S10, S15, S17, S18, S20`;
  `S12` uses spotless 2K still Ken Burns per QA because Veo lamp flared sideways at 1.4s).
- Outputs:
  1. EP08_BeforeToiletPaper_EN_1080p.mp4
  2. EP08_BeforeToiletPaper_EN.srt (directly from `.timings.json`)
  3. EP08_Thumbnail_EN_1280x720.jpg (v2 Left-text Right-focus layout)
  4. EP08_Shorts_EN_1080x1920.mp4 & EP08_Shorts_EN_1080x1920_SUB.mp4 (0s Veo hook + top banner + exact subs)
  5. EP08_AV_Sync_Audit.txt (full shot-to-sentence audit table)
"""

import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, "/Users/hectorhe/万物进化/scripts")
from timeline_sync import resolve_sentence_spans

BASE_DIR = "/Users/hectorhe/万物进化/008-厕纸-英文"
AUD_DIR = os.path.join(BASE_DIR, "素材-配音")
IMG_DIR = os.path.join(BASE_DIR, "素材-水粉图")
VID_DIR = os.path.join(BASE_DIR, "素材-动态视频")
OUT_DIR = os.path.join(BASE_DIR, "成片输出")
WORK_DIR = "/tmp/ep08_build_work"

FFMPEG = "/opt/homebrew/bin/ffmpeg"
FFPROBE = "/opt/homebrew/bin/ffprobe"
SWIFTC = "/Library/Developer/CommandLineTools/usr/bin/swiftc"
SDK = "/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk"
FPS = 24

os.makedirs(OUT_DIR, exist_ok=True)
if os.path.exists(WORK_DIR):
    shutil.rmtree(WORK_DIR)
os.makedirs(WORK_DIR, exist_ok=True)


def run(cmd):
    subprocess.run(cmd, check=True)


def get_duration(path):
    out = subprocess.check_output([
        FFPROBE, "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", path
    ]).decode().strip()
    return float(out)


def has_audio(path):
    out = subprocess.check_output([
        FFPROBE, "-v", "error", "-select_streams", "a",
        "-show_entries", "stream=codec_type", "-of", "csv=p=0", path
    ]).decode().strip()
    return bool(out)


def fmt_srt_time(sec):
    ms = max(0, int(round(sec * 1000)))
    h = ms // 3600000; ms %= 3600000
    m = ms // 60000; ms %= 60000
    s = ms // 1000; ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def make_video_clip_16x9(vid_name, out_p, start, end, sfx_vol=0.22):
    vid_path = os.path.join(VID_DIR, vid_name)
    dur = max(0.2, end - start)
    vf = f"scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,fps={FPS},format=yuv420p"
    if has_audio(vid_path):
        af = f"volume={sfx_vol:.3f},afade=t=in:st=0:d=0.12,afade=t=out:st={max(0,dur-0.20):.3f}:d=0.20"
        run([
            FFMPEG, "-y", "-v", "error",
            "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", vid_path,
            "-vf", vf, "-af", af,
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            out_p
        ])
    else:
        run([
            FFMPEG, "-y", "-v", "error",
            "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", vid_path,
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", vf, "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            out_p
        ])


def make_ken_burns_16x9(img_name, dur, out_p, mode="zoom_in"):
    img_path = os.path.join(IMG_DIR, img_name)
    frames = max(1, int(round(dur * FPS)))
    if mode == "zoom_in":
        zp = f"zoompan=z='1.0+0.09*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS}"
    elif mode == "zoom_out":
        zp = f"zoompan=z='1.09-0.09*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS}"
    elif mode == "pan_right":
        zp = f"zoompan=z='1.08':x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS}"
    else:
        zp = f"zoompan=z='1.08':x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)':d={frames}:s=1920x1080:fps={FPS}"
    vf = f"scale=3840:2160:force_original_aspect_ratio=increase:flags=lanczos,crop=3840:2160,{zp},format=yuv420p"
    run([
        FFMPEG, "-y", "-v", "error",
        "-loop", "1", "-i", img_path,
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-vf", vf, "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_p
    ])


def make_video_clip_9x16(vid_name, out_p, start, end, sfx_vol=0.22):
    vid_path = os.path.join(VID_DIR, vid_name)
    SW, SH = 1080, 1920
    dur = max(0.2, end - start)
    vf = f"scale=-1:{SH}:flags=lanczos,crop={SW}:{SH},fps={FPS},format=yuv420p"
    if has_audio(vid_path):
        af = f"volume={sfx_vol:.3f},afade=t=in:st=0:d=0.10,afade=t=out:st={max(0,dur-0.15):.3f}:d=0.15"
        run([
            FFMPEG, "-y", "-v", "error",
            "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", vid_path,
            "-vf", vf, "-af", af,
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            out_p
        ])
    else:
        run([
            FFMPEG, "-y", "-v", "error",
            "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", vid_path,
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", vf, "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            out_p
        ])


def make_ken_burns_9x16(img_name, dur, out_p, mode="zoom_in"):
    img_path = os.path.join(IMG_DIR, img_name)
    SW, SH = 1080, 1920
    frames = max(1, int(round(dur * FPS)))
    if mode == "zoom_in":
        zp = f"zoompan=z='1.0+0.10*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={SW}x{SH}:fps={FPS}"
    else:
        zp = f"zoompan=z='1.10-0.10*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={SW}x{SH}:fps={FPS}"
    vf = f"scale=-1:{SH*2}:flags=lanczos,crop={SW*2}:{SH*2},{zp},format=yuv420p"
    run([
        FFMPEG, "-y", "-v", "error",
        "-loop", "1", "-i", img_path,
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-vf", vf, "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_p
    ])


def concat_and_mix_act(clips, voice_mp3, out_mp4, pre_roll=0.0, fade_in=0.25, fade_out=0.25):
    list_f = os.path.join(WORK_DIR, "act_concat.txt")
    with open(list_f, "w") as f:
        for c in clips:
            f.write(f"file '{c}'\n")
    vis = os.path.join(WORK_DIR, "act_vis.mp4")
    run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_f, "-c", "copy", vis])
    v_dur = get_duration(vis)
    fade_vf = f"fade=t=in:st=0:d={fade_in:.2f},fade=t=out:st={max(0, v_dur - fade_out):.2f}:d={fade_out:.2f}"
    delay_ms = int(round(pre_roll * 1000))
    af = f"[1:a]adelay={delay_ms}|{delay_ms},volume=1.10[vo];[0:a][vo]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]"
    run([
        FFMPEG, "-y", "-v", "error",
        "-i", vis, "-i", voice_mp3,
        "-vf", fade_vf,
        "-filter_complex", af,
        "-map", "0:v:0", "-map", "[aout]",
        "-t", f"{v_dur:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_mp4
    ])


def build_thumbnail():
    print("==> Building EP08 v2 Thumbnail (NO TOILET PAPER?)...")
    src_img = os.path.join(IMG_DIR, "T01_ThumbnailBase.jpg")
    out_jpg = os.path.join(OUT_DIR, "EP08_Thumbnail_EN_1280x720.jpg")
    swift_src = os.path.join(WORK_DIR, "make_ep08_thumb.swift")

    code = f'''import AppKit
import Foundation

let srcPath = "{src_img}"
let outPath = "{out_jpg}"
let W: CGFloat = 1280, H: CGFloat = 720

guard let img = NSImage(contentsOfFile: srcPath) else {{
    fatalError("Could not load T01_ThumbnailBase.jpg")
}}

let rep = NSBitmapImageRep(
    bitmapDataPlanes: nil, pixelsWide: Int(W), pixelsHigh: Int(H),
    bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
    colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0
)!
NSGraphicsContext.saveGraphicsState()
let ctx = NSGraphicsContext(bitmapImageRep: rep)!
NSGraphicsContext.current = ctx
let cg = ctx.cgContext

NSColor(calibratedRed: 0.035, green: 0.065, blue: 0.125, alpha: 1.0).setFill()
NSRect(x: 0, y: 0, width: W, height: H).fill()

let srcSize = img.size
let scale = max(W / srcSize.width, H / srcSize.height)
let drawW = srcSize.width * scale
let drawH = srcSize.height * scale
img.draw(in: NSRect(x: (W - drawW) / 2.0, y: (H - drawH) / 2.0, width: drawW, height: drawH),
         from: NSRect(origin: .zero, size: srcSize),
         operation: .sourceOver, fraction: 1.0)

let colors = [
    NSColor(calibratedRed: 0.035, green: 0.065, blue: 0.125, alpha: 0.94).cgColor,
    NSColor(calibratedRed: 0.035, green: 0.065, blue: 0.125, alpha: 0.88).cgColor,
    NSColor(calibratedRed: 0.035, green: 0.065, blue: 0.125, alpha: 0.35).cgColor,
    NSColor(calibratedRed: 0.035, green: 0.065, blue: 0.125, alpha: 0.0).cgColor
] as CFArray
let locs: [CGFloat] = [0.0, 0.34, 0.46, 0.56]
let grad = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: colors, locations: locs)!
cg.drawLinearGradient(grad, start: CGPoint(x: 0, y: 0), end: CGPoint(x: W, y: 0), options: [])

let brandFont = NSFont(name: "HelveticaNeue-Bold", size: 28) ?? NSFont.boldSystemFont(ofSize: 28)
let brandAttrs: [NSAttributedString.Key: Any] = [
    .font: brandFont,
    .foregroundColor: NSColor(calibratedRed: 0.96, green: 0.85, blue: 0.48, alpha: 0.95),
    .kern: 3.5
]
NSAttributedString(string: "BEFORE IT EXISTED", attributes: brandAttrs).draw(at: NSPoint(x: 64, y: 560))

NSColor(calibratedRed: 0.96, green: 0.78, blue: 0.30, alpha: 1.0).setFill()
NSRect(x: 64, y: 540, width: 120, height: 6).fill()

let shadow = NSShadow()
shadow.shadowColor = NSColor(calibratedWhite: 0.0, alpha: 0.92)
shadow.shadowOffset = NSSize(width: 0, height: -8)
shadow.shadowBlurRadius = 16

let line1Font = NSFont(name: "HelveticaNeue-CondensedBlack", size: 118) ?? NSFont.boldSystemFont(ofSize: 112)
let line2Font = NSFont(name: "HelveticaNeue-CondensedBlack", size: 156) ?? NSFont.boldSystemFont(ofSize: 146)

let line1Attrs: [NSAttributedString.Key: Any] = [
    .font: line1Font,
    .foregroundColor: NSColor(calibratedRed: 0.99, green: 0.98, blue: 0.96, alpha: 1.0),
    .strokeColor: NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 1.0),
    .strokeWidth: -3.5, .shadow: shadow
]
let line2Attrs: [NSAttributedString.Key: Any] = [
    .font: line2Font,
    .foregroundColor: NSColor(calibratedRed: 1.0, green: 0.80, blue: 0.25, alpha: 1.0),
    .strokeColor: NSColor(calibratedRed: 0.02, green: 0.04, blue: 0.09, alpha: 1.0),
    .strokeWidth: -3.5, .shadow: shadow
]

NSAttributedString(string: "NO TOILET", attributes: line1Attrs).draw(at: NSPoint(x: 60, y: 365))
NSAttributedString(string: "PAPER?", attributes: line2Attrs).draw(at: NSPoint(x: 60, y: 175))

NSGraphicsContext.restoreGraphicsState()
let jpg = rep.representation(using: .jpeg, properties: [.compressionFactor: 0.94])!
try! jpg.write(to: URL(fileURLWithPath: outPath))
print("Saved EP08 Thumbnail:", outPath)
'''
    with open(swift_src, "w", encoding="utf-8") as f:
        f.write(code)
    run([SWIFTC, "-sdk", SDK, "-module-cache-path", "/tmp/swift_mod_cache", swift_src, "-o", "/tmp/make_ep08_thumb"])
    run(["/tmp/make_ep08_thumb"])


def build_long_form_and_srt():
    print("==> Building EP08 Long-Form 1080p (with 9 QA-vetted Veo clips) + Exact SRT + AV Sync Audit...")
    act_plan = [
        ("00_Hook", 0.20, 0.50, [
            {"lines": (0, 0), "label": "Roman communal sponge (Veo S01)", "clips": [
                {"type": "video", "src": "S01_RomanLatrineSponge.mp4", "start": 0.0, "end": 7.5, "sfx_vol": 0.22},
                {"type": "image", "src": "S01_RomanLatrineSponge.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (1, 1), "label": "Greek pottery shards pessoi (Veo S03)", "clips": [
                {"type": "video", "src": "S03_GreekPotteryPessoi.mp4", "start": 0.0, "end": 6.5, "sfx_vol": 0.20},
                {"type": "image", "src": "S03_GreekPotteryPessoi.jpg", "mode": "pan_right"},
            ]},
            {"lines": (2, 2), "label": "Colonial corncobs & catalog (Veo S10)", "clips": [
                {"type": "video", "src": "S10_ColonialOuthouseCatalog.mp4", "start": 0.0, "end": 5.0, "sfx_vol": 0.20},
                {"type": "image", "src": "S10_ColonialOuthouseCatalog.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (3, 3), "label": "1930s wood splinters hazard (Veo S17)", "clips": [
                {"type": "video", "src": "S17_WoodPulpSplinters.mp4", "start": 0.0, "end": 6.0, "sfx_vol": 0.22},
                {"type": "image", "src": "S17_WoodPulpSplinters.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (4, 5), "label": "Modern roll vs ancient struggle", "clips": [{"type": "image", "src": "S19_TwoPlyQuiltedCloud.jpg", "mode": "zoom_out"}]},
            {"lines": (6, 6), "label": "Evolution overview frieze", "clips": [{"type": "image", "src": "S21_EvolutionFrieze.jpg", "mode": "pan_right"}]},
        ]),
        ("01_Act1_AncientTools", 0.15, 0.50, [
            {"lines": (0, 2), "label": "Nature leaves, moss, stones, shells", "clips": [{"type": "image", "src": "S02_NatureLeavesStones.jpg", "mode": "zoom_in"}]},
            {"lines": (3, 5), "label": "Ancient Greek ceramic pessoi (Veo S03 + still)", "clips": [
                {"type": "video", "src": "S03_GreekPotteryPessoi.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.20},
                {"type": "image", "src": "S03_GreekPotteryPessoi.jpg", "mode": "zoom_out"},
            ]},
            {"lines": (6, 6), "label": "Roman marble public latrines", "clips": [{"type": "image", "src": "S04_RomanCitizensChatting.jpg", "mode": "pan_left"}]},
            {"lines": (7, 8), "label": "Xylospongium sponge on a stick (Veo S01 + still)", "clips": [
                {"type": "video", "src": "S01_RomanLatrineSponge.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S01_RomanLatrineSponge.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (9, 9), "label": "Shared sponge bacteria trap", "clips": [{"type": "image", "src": "S05_MicroscopicBacteriaGlow.jpg", "mode": "zoom_in"}]},
        ]),
        ("02_Act2_ChinaPaper", 0.15, 0.50, [
            {"lines": (0, 1), "label": "Sixth-century Chinese papermaking (Veo S06 QA-trim 0-4.6s + still)", "clips": [
                {"type": "video", "src": "S06_ChinesePaperWorkshop.mp4", "start": 0.0, "end": 4.6, "sfx_vol": 0.22},
                {"type": "image", "src": "S06_ChinesePaperWorkshop.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (2, 4), "label": "589 AD Yan Zhitui & Arab traveler", "clips": [{"type": "image", "src": "S07_ScholarDeskScrolls.jpg", "mode": "pan_right"}]},
            {"lines": (5, 8), "label": "1390s Ming imperial perfumed paper (Veo S08 + still)", "clips": [
                {"type": "video", "src": "S08_MingImperialPaper.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.20},
                {"type": "image", "src": "S08_MingImperialPaper.jpg", "mode": "zoom_out"},
            ]},
        ]),
        ("03_Act3_CorncobsAndCatalogs", 0.15, 0.50, [
            {"lines": (0, 1), "label": "Medieval nobles vs peasants", "clips": [{"type": "image", "src": "S09_MedievalNobleVsPeasant.jpg", "mode": "pan_right"}]},
            {"lines": (2, 6), "label": "Colonial corncobs & hanging almanac (Veo S10 + still)", "clips": [
                {"type": "video", "src": "S10_ColonialOuthouseCatalog.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.20},
                {"type": "image", "src": "S10_ColonialOuthouseCatalog.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (7, 9), "label": "1930s glossy Sears catalog fails", "clips": [{"type": "image", "src": "S11_GlossyCatalogSlide.jpg", "mode": "zoom_out"}]},
        ]),
        ("04_Act4_GayettyAndVictorianTaboo", 0.15, 0.50, [
            {"lines": (0, 4), "label": "1857 Gayetty medicated hemp paper (spotless 2K still per QA)", "clips": [
                {"type": "image", "src": "S12_GayettyMedicatedSheets.jpg", "mode": "zoom_in", "weight": 1.0},
                {"type": "image", "src": "S12_GayettyMedicatedSheets.jpg", "mode": "pan_right", "weight": 1.0},
            ]},
            {"lines": (5, 8), "label": "Victorian shop embarrassment", "clips": [{"type": "image", "src": "S13_VictorianShopEmbarrassment.jpg", "mode": "pan_left"}]},
        ]),
        ("05_Act5_PerforatedRollsAndSplinters", 0.15, 0.50, [
            {"lines": (0, 1), "label": "Indoor flush plumbing pipes", "clips": [{"type": "image", "src": "S14_IndoorPlumbingPipes.jpg", "mode": "zoom_in"}]},
            {"lines": (2, 4), "label": "1890 Scott rolls & 1891 Wheeler patent (Veo S15 + still)", "clips": [
                {"type": "video", "src": "S15_WheelerPerforatedRoll.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S15_WheelerPerforatedRoll.jpg", "mode": "pan_right"},
            ]},
            {"lines": (5, 5), "label": "Over vs Under patent debate", "clips": [{"type": "image", "src": "S16_OverVsUnderDebate.jpg", "mode": "zoom_in"}]},
            {"lines": (6, 7), "label": "1920s rough wood pulp splinters (Veo S17 + still)", "clips": [
                {"type": "video", "src": "S17_WoodPulpSplinters.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S17_WoodPulpSplinters.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (8, 9), "label": "1935 Northern splinter-free breakthrough (Veo S18 + still)", "clips": [
                {"type": "video", "src": "S18_NorthernSplinterFree.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.20},
                {"type": "image", "src": "S18_NorthernSplinterFree.jpg", "mode": "pan_right"},
            ]},
        ]),
        ("06_Act6_ModernComfortAndTeaser", 0.15, 2.00, [
            {"lines": (0, 1), "label": "1942 two-ply quilted softness", "clips": [{"type": "image", "src": "S19_TwoPlyQuiltedCloud.jpg", "mode": "zoom_in"}]},
            {"lines": (2, 2), "label": "Modern smart bidets & water cleansing (Veo S20 + still)", "clips": [
                {"type": "video", "src": "S20_ModernBidetSmart.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S20_ModernBidetSmart.jpg", "mode": "zoom_out"},
            ]},
            {"lines": (3, 5), "label": "Two-thousand-year evolution frieze", "clips": [{"type": "image", "src": "S21_EvolutionFrieze.jpg", "mode": "pan_left"}]},
            {"lines": (6, 6), "label": "EP09 Toothbrush evolution teaser", "clips": [{"type": "image", "src": "S22_EP09ToothbrushTeaser.jpg", "mode": "zoom_in"}]},
        ]),
    ]

    act_outputs = []
    act_starts = {}
    srt_entries = []
    audit_lines = ["=== EP08 AV SYNC AUDIT (0.000s Sentence-Bound · 9 Veo Clips) ==="]
    global_cursor = 0.0

    for act_name, pre_roll, post_pad, segments in act_plan:
        act_starts[act_name] = global_cursor
        mp3_path = os.path.join(AUD_DIR, f"{act_name}.mp3")
        timings_path = os.path.join(AUD_DIR, f"{act_name}.timings.json")
        resolved_clips, audit_rows, total_dur = resolve_sentence_spans(
            timings_path, segments, pre_roll=pre_roll, post_pad=post_pad
        )

        clip_files = []
        for idx, clip in enumerate(resolved_clips):
            out_c = os.path.join(WORK_DIR, f"{act_name}_c{idx:02d}.mp4")
            if clip["type"] == "video":
                make_video_clip_16x9(clip["src"], out_c, clip["start"], clip["end"], clip.get("sfx_vol", 0.22))
            else:
                make_ken_burns_16x9(clip["src"], clip["duration"], out_c, clip.get("mode", "zoom_in"))
            clip_files.append(out_c)

        act_mp4 = os.path.join(WORK_DIR, f"{act_name}_final.mp4")
        concat_and_mix_act(
            clip_files, mp3_path, act_mp4, pre_roll=pre_roll,
            fade_in=0.25, fade_out=0.65 if act_name == "06_Act6_ModernComfortAndTeaser" else 0.25
        )
        actual_act_dur = get_duration(act_mp4)
        act_outputs.append(act_mp4)

        with open(timings_path, "r", encoding="utf-8") as f:
            t_lines = json.load(f)["lines"]
        for tl in t_lines:
            st = global_cursor + pre_roll + tl["start"]
            en = global_cursor + pre_roll + tl["end"]
            srt_entries.append((st, en, tl["text"]))

        audit_lines.append(f"\n[{act_name}] Start={global_cursor:.2f}s | Dur={actual_act_dur:.2f}s")
        for row in audit_rows:
            g_st = global_cursor + row["start"]
            g_en = global_cursor + row["end"]
            audit_lines.append(
                f"  {g_st:6.2f}s - {g_en:6.2f}s | {row['assets']} | {row['label']} | {row['spoken']}"
            )
        global_cursor += actual_act_dur
        print(f"  Done {act_name} ({actual_act_dur:.2f}s)")

    final_mp4 = os.path.join(OUT_DIR, "EP08_BeforeToiletPaper_EN_1080p.mp4")
    list_f = os.path.join(WORK_DIR, "all_acts.txt")
    with open(list_f, "w") as f:
        for p in act_outputs:
            f.write(f"file '{p}'\n")
    run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_f, "-c", "copy", "-movflags", "+faststart", final_mp4])

    srt_path = os.path.join(OUT_DIR, "EP08_BeforeToiletPaper_EN.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, (st, en, txt) in enumerate(srt_entries, 1):
            f.write(f"{i}\n{fmt_srt_time(st)} --> {fmt_srt_time(en)}\n{txt}\n\n")

    audit_path = os.path.join(OUT_DIR, "EP08_AV_Sync_Audit.txt")
    with open(audit_path, "w", encoding="utf-8") as f:
        f.write("\n".join(audit_lines) + "\n")

    print(f"==> Long-Form DONE: {final_mp4} ({get_duration(final_mp4):.2f}s)")
    print("ACT_STARTS_JSON:", json.dumps({k: round(v, 2) for k, v in act_starts.items()}))
    return act_starts


def build_shorts():
    print("==> Building EP08 Shorts (40s · 0.0s Veo Dynamic Hook + Top Banner + Exact Timings Subs)...")
    mp3_path = os.path.join(AUD_DIR, "08_Shorts_EN.mp3")
    timings_path = os.path.join(AUD_DIR, "08_Shorts_EN.timings.json")

    segments = [
        {"lines": (0, 0), "label": "Roman communal sponge (Veo S01)", "clips": [
            {"type": "video", "src": "S01_RomanLatrineSponge.mp4", "start": 0.0, "end": 7.5, "sfx_vol": 0.22},
            {"type": "image", "src": "S01_RomanLatrineSponge.jpg", "mode": "zoom_in"},
        ]},
        {"lines": (1, 1), "label": "Vinegar bucket bacteria", "clips": [{"type": "image", "src": "S05_MicroscopicBacteriaGlow.jpg", "mode": "zoom_out"}]},
        {"lines": (2, 2), "label": "Greek pottery shards pessoi (Veo S03)", "clips": [
            {"type": "video", "src": "S03_GreekPotteryPessoi.mp4", "start": 0.0, "end": 6.5, "sfx_vol": 0.20},
            {"type": "image", "src": "S03_GreekPotteryPessoi.jpg", "mode": "zoom_in"},
        ]},
        {"lines": (3, 3), "label": "1930s wood splinters hazard (Veo S17)", "clips": [
            {"type": "video", "src": "S17_WoodPulpSplinters.mp4", "start": 0.0, "end": 6.5, "sfx_vol": 0.22},
            {"type": "image", "src": "S17_WoodPulpSplinters.jpg", "mode": "zoom_in"},
        ]},
        {"lines": (4, 4), "label": "1891 Over vs Under patent roll (Veo S15)", "clips": [
            {"type": "video", "src": "S15_WheelerPerforatedRoll.mp4", "start": 0.0, "end": 6.0, "sfx_vol": 0.22},
            {"type": "image", "src": "S16_OverVsUnderDebate.jpg", "mode": "zoom_out"},
        ]},
        {"lines": (5, 5), "label": "Evolution frieze CTA", "clips": [{"type": "image", "src": "S21_EvolutionFrieze.jpg", "mode": "zoom_in"}]},
    ]
    resolved_clips, _, _ = resolve_sentence_spans(timings_path, segments, pre_roll=0.05, post_pad=0.25)

    clip_files = []
    for idx, clip in enumerate(resolved_clips):
        out_c = os.path.join(WORK_DIR, f"sh_c{idx:02d}.mp4")
        if clip["type"] == "video":
            make_video_clip_9x16(clip["src"], out_c, clip["start"], clip["end"], clip.get("sfx_vol", 0.22))
        else:
            make_ken_burns_9x16(clip["src"], clip["duration"], out_c, clip.get("mode", "zoom_in"))
        clip_files.append(out_c)

    clean_s = os.path.join(OUT_DIR, "EP08_Shorts_EN_1080x1920.mp4")
    concat_and_mix_act(clip_files, mp3_path, clean_s, pre_roll=0.05, fade_in=0.10, fade_out=0.25)

    with open(timings_path, "r", encoding="utf-8") as f:
        t_lines = json.load(f)["lines"]

    formatted = [
        ("In ancient Rome, public restrooms\nshared ONE sponge on a stick!", True),
        ("You rinsed it in salty vinegar\nand passed it right along.", False),
        ("Ancient Greeks wiped with\njagged pottery shards!", True),
        ("Even early American toilet paper\nhid a painful flaw until 1935.", False),
        ("What lurked inside—and which\n1891 patent settled OVER vs UNDER?", True),
        ("Tap below for the full evolution!", True),
    ]

    sub_dir = os.path.join(WORK_DIR, "shorts_subs")
    os.makedirs(sub_dir, exist_ok=True)
    swift_src = os.path.join(WORK_DIR, "ep08_subs.swift")
    nl_esc = "\\n"
    swift_items = ",\n".join(
        '("{}", {})'.format(t.replace("\n", nl_esc).replace('"', '\\"'), "true" if g else "false")
        for t, g in formatted
    )
    code = f'''import AppKit
import Foundation

let outDir = "{sub_dir}"
let items: [(String, Bool)] = [
{swift_items}
]
let W = 1080, H = 1920

do {{
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)!
    NSColor.clear.setFill(); NSRect(x: 0, y: 0, width: W, height: H).fill()

    let pillRect = NSRect(x: 70, y: 1515, width: W - 140, height: 145)
    let pillPath = NSBezierPath(roundedRect: pillRect, xRadius: 28, yRadius: 28)
    NSColor(calibratedRed: 0.04, green: 0.07, blue: 0.14, alpha: 0.80).setFill()
    pillPath.fill()
    NSColor(calibratedRed: 1.0, green: 0.82, blue: 0.28, alpha: 0.88).setStroke()
    pillPath.lineWidth = 4
    pillPath.stroke()

    let tShadow = NSShadow()
    tShadow.shadowColor = NSColor(calibratedWhite: 0.0, alpha: 0.95)
    tShadow.shadowOffset = NSSize(width: 0, height: -5)
    tShadow.shadowBlurRadius = 10
    let tFont = NSFont(name: "HelveticaNeue-CondensedBlack", size: 78) ?? NSFont.boldSystemFont(ofSize: 74)
    let tPara = NSMutableParagraphStyle()
    tPara.alignment = .center

    let attrStr = NSMutableAttributedString()
    attrStr.append(NSAttributedString(string: "NO TOILET ", attributes: [
        .font: tFont,
        .foregroundColor: NSColor(calibratedRed: 0.99, green: 0.98, blue: 0.96, alpha: 1.0),
        .strokeColor: NSColor(calibratedRed: 0.03, green: 0.05, blue: 0.11, alpha: 1.0),
        .strokeWidth: -5.0, .shadow: tShadow, .paragraphStyle: tPara
    ]))
    attrStr.append(NSAttributedString(string: "PAPER?!", attributes: [
        .font: tFont,
        .foregroundColor: NSColor(calibratedRed: 1.0, green: 0.82, blue: 0.26, alpha: 1.0),
        .strokeColor: NSColor(calibratedRed: 0.03, green: 0.05, blue: 0.11, alpha: 1.0),
        .strokeWidth: -5.0, .shadow: tShadow, .paragraphStyle: tPara
    ]))
    attrStr.draw(in: NSRect(x: 70, y: 1528, width: W - 140, height: 115))
    NSGraphicsContext.restoreGraphicsState()
    let png = rep.representation(using: .png, properties: [:])!
    try! png.write(to: URL(fileURLWithPath: outDir + "/top_banner.png"))
}}

let shadow = NSShadow()
shadow.shadowColor = NSColor(calibratedWhite: 0.0, alpha: 0.92)
shadow.shadowOffset = NSSize(width: 0, height: -4)
shadow.shadowBlurRadius = 10
let font = NSFont(name: "HelveticaNeue-CondensedBlack", size: 60) ?? NSFont.boldSystemFont(ofSize: 56)
let para = NSMutableParagraphStyle()
para.alignment = .center
para.lineSpacing = 8

for (i, item) in items.enumerated() {{
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)!
    NSColor.clear.setFill(); NSRect(x: 0, y: 0, width: W, height: H).fill()
    let fillCol = item.1 ? NSColor(calibratedRed: 1.0, green: 0.84, blue: 0.34, alpha: 1.0) : NSColor(calibratedRed: 0.98, green: 0.97, blue: 0.94, alpha: 1.0)
    let attrs: [NSAttributedString.Key: Any] = [
        .font: font, .foregroundColor: fillCol,
        .strokeColor: NSColor(calibratedRed: 0.05, green: 0.07, blue: 0.13, alpha: 1.0),
        .strokeWidth: -5.5, .shadow: shadow, .paragraphStyle: para
    ]
    NSAttributedString(string: item.0, attributes: attrs).draw(in: NSRect(x: 70, y: 360, width: W - 140, height: 260))
    NSGraphicsContext.restoreGraphicsState()
    let png = rep.representation(using: .png, properties: [:])!
    try! png.write(to: URL(fileURLWithPath: String(format: "%@/sub_%02d.png", outDir, i)))
}}
'''
    with open(swift_src, "w", encoding="utf-8") as f:
        f.write(code)
    run([SWIFTC, "-sdk", SDK, "-module-cache-path", "/tmp/swift_mod_cache", swift_src, "-o", "/tmp/ep08_subs"])
    run(["/tmp/ep08_subs"])

    out_sub = os.path.join(OUT_DIR, "EP08_Shorts_EN_1080x1920_SUB.mp4")
    cmd = [FFMPEG, "-y", "-v", "error", "-i", clean_s, "-i", os.path.join(sub_dir, "top_banner.png")]
    for i in range(len(formatted)):
        cmd += ["-i", os.path.join(sub_dir, f"sub_{i:02d}.png")]

    fc_parts = ["[0:v][1:v]overlay=0:0[vtop]"]
    prev = "[vtop]"
    for i, tl in enumerate(t_lines):
        st = 0.05 + tl["start"]
        en = 0.05 + tl["end"] + 0.08
        out_lbl = f"[v{i}]" if i < len(t_lines) - 1 else "[vout]"
        fc_parts.append(f"{prev}[{i+2}:v]overlay=0:0:enable='between(t,{st:.3f},{en:.3f})'{out_lbl}")
        prev = out_lbl

    cmd += [
        "-filter_complex", ";".join(fc_parts),
        "-map", "[vout]", "-map", "0:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        out_sub
    ]
    run(cmd)
    print(f"==> Shorts DONE: {out_sub} ({get_duration(out_sub):.2f}s)")


if __name__ == "__main__":
    build_thumbnail()
    build_long_form_and_srt()
    build_shorts()
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("ALL EP08 OUTPUTS DONE!")
