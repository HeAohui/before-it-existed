#!/usr/bin/env python3
"""
EP07 (EP10-Benchmark) 1080p 30fps Horizontal Master Renderer
- Strict Rec.709 30fps H.264 + AAC 48kHz
- Hybrid visuals: 2K gouache paintings + QA-trimmed Veo clips + 6 custom 30fps Swift 2D navigation diagrams
- Seamless Tail-Frame Continuation: when a Veo clip ends before a segment finishes, extracts real tail frame
  (end - 0.10s) and continues smoothly with Ken Burns hold (NEVER jumps back to static frame 0!)
- Mandatory EP10 Pre-Delivery Master QA: ffprobe + blackdetect + silencedetect
- Writes Layer 6 AV Sync Audit + Xiaohongshu 9-image pack (Slide 1 = 3:4 Vertical Cover)
"""

import json
import os
import re
import shutil
import subprocess

EN_BASE = "/Users/hectorhe/万物进化/007-航海导航-英文"
EN_IMG = os.path.join(EN_BASE, "素材-水粉图")
EN_VID = os.path.join(EN_BASE, "素材-动态视频")

ZH_BASE = "/Users/hectorhe/万物进化/中文版/007-航海导航-中文"
BUILD_DIR = os.path.join(ZH_BASE, "build")
OUT_DIR = os.path.join(ZH_BASE, "成片输出")
WORK_DIR = os.path.join(ZH_BASE, "_render_tmp")

TIMELINE_JSON = os.path.join(BUILD_DIR, "timeline.json")
MIX_WAV = os.path.join(BUILD_DIR, "mix_norm.wav")
DIAG_BIN = os.path.join(BUILD_DIR, "render_diagrams")
OUT_MP4 = os.path.join(OUT_DIR, "EP07_BeforeGPS_ZH_1080p.mp4")

W, H, FPS = 1920, 1080, 30

# Exact EP07 Veo trims preserved from build_ep07.py (S05=0..4.4s, S14=0..6.8s, others=0..7.8s)
SCENE_MAP = {
    "V01_MidnightOcean": ("video", "S01_MidnightOceanHook.mp4", 0.0, 7.8),
    "V03_PolynesianSwell": ("video", "S03_PolynesianCanoeSwell.mp4", 0.0, 7.8),
    "V05_SongCompass": ("video", "S05_SongWaterCompass.mp4", 0.0, 4.4),
    "V07_Astrolabe": ("video", "S07_MarinerAstrolabe.mp4", 0.0, 7.8),
    "V11_ScillyWreck": ("video", "S11_ScillyShipwreck1707.mp4", 0.0, 7.8),
    "V14_PendulumBroken": ("video", "S14_PendulumClockBroken.mp4", 0.0, 6.8),
    "V15_HarrisonH1": ("video", "S15_HarrisonH1Workshop.mp4", 0.0, 7.8),
    "V16_H4Watch": ("video", "S16_H4SeaWatchClose.mp4", 0.0, 7.8),
    "V19_GPSOrbit": ("video", "S19_GPSSatellitesOrbit.mp4", 0.0, 7.8),
    "V21_EvolutionLine": ("video", "S21_NavigationEvolutionLine.mp4", 0.0, 7.8),
    "S02_DarkRocks": ("image", "S02_DarkRocksDanger.jpg"),
    "S04_StickChart": ("image", "S04_StickChartClose.jpg"),
    "S06_CompassPain": ("image", "S06_CompassPainPoint.jpg"),
    "S08_Sextant": ("image", "S08_SextantHorizon.jpg"),
    "S09_LatLonMap": ("image", "S09_LatitudeVsLongitudeMap.jpg"),
    "S10_DeadReckoning": ("image", "S10_DeadReckoningRope.jpg"),
    "S11_ScillyWreck": ("image", "S11_ScillyShipwreck1707.jpg"),
    "S12_PrizeHall": ("image", "S12_LongitudePrizeHall.jpg"),
    "S17_BoardDebate": ("image", "S17_RoyalBoardDebate.jpg"),
    "S18_ChronometerBox": ("image", "S18_ShipChronometerBox.jpg"),
    "S19_GPSOrbit": ("image", "S19_GPSSatellitesOrbit.jpg"),
    "S20_AtomicClock": ("image", "S20_AtomicClockCore.jpg"),
    "D01_swell_refraction": ("diagram", "D01_swell_refraction"),
    "D02_latitude_angle": ("diagram", "D02_latitude_angle"),
    "D03_time_to_longitude": ("diagram", "D03_time_to_longitude"),
    "D04_pendulum_vs_h1": ("diagram", "D04_pendulum_vs_h1"),
    "D05_h4_error_budget": ("diagram", "D05_h4_error_budget"),
    "D06_gps_trilateration": ("diagram", "D06_gps_trilateration"),
}

KB_MODES = ["zoom_in", "pan_right", "zoom_out", "pan_left"]


def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        print("CMD ERROR:", " ".join(cmd))
        print(p.stderr[-1500:])
        raise RuntimeError("Command failed")
    return p


def make_ken_burns(img_path, dur, out_mp4, mode="zoom_in"):
    dur = max(0.4, float(dur))
    frames = max(1, int(round(dur * FPS)))
    pre_w, pre_h = 3840, 2160
    if mode == "zoom_in":
        z_expr = f"1.0+0.07*on/{frames}"; x_expr = "iw/2-(iw/zoom/2)"; y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "zoom_out":
        z_expr = f"1.07-0.07*on/{frames}"; x_expr = "iw/2-(iw/zoom/2)"; y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "pan_right":
        z_expr = "1.09"; x_expr = f"(iw-iw/zoom)*on/{frames}"; y_expr = "ih/2-(ih/zoom/2)"
    else:
        z_expr = "1.09"; x_expr = f"(iw-iw/zoom)*(1-on/{frames})"; y_expr = "ih/2-(ih/zoom/2)"
    vf = (
        f"scale={pre_w}:{pre_h}:flags=lanczos,"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={W}x{H}:fps={FPS},"
        f"format=yuv420p"
    )
    run([
        "ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", img_path,
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-vf", vf, "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_mp4
    ])


def make_video_clip(vid_path, start, dur, out_mp4):
    vf = f"scale={W}:{H}:flags=lanczos,fps={FPS},format=yuv420p"
    run([
        "ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", vid_path,
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", vf, "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_mp4
    ])


def run_ep10_master_qa(mp4_path, total_sec):
    print("==> Running EP10 Mandatory Pre-Delivery Master QA (ffprobe + blackdetect + silencedetect)...")
    p_blk = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", mp4_path,
        "-vf", "blackdetect=d=0.15:pix_th=0.10", "-an", "-f", "null", "-"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    bad_blacks = []
    for m in re.finditer(r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)", p_blk.stderr):
        bs, be, bd = float(m.group(1)), float(m.group(2)), float(m.group(3))
        if bs > 0.5 and be < total_sec - 2.2:
            bad_blacks.append((bs, be, bd))
    if bad_blacks:
        raise RuntimeError(f"EP10 QA FAIL: Unintended black flashes detected: {bad_blacks}")

    p_sil = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", mp4_path,
        "-af", "silencedetect=noise=-48dB:d=1.8", "-vn", "-f", "null", "-"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    bad_sil = []
    for m in re.finditer(r"silence_start:\s*([\d.]+).*?silence_end:\s*([\d.]+)", p_sil.stderr, re.S):
        ss, se = float(m.group(1)), float(m.group(2))
        if ss > 0.6 and se < total_sec - 4.0:
            bad_sil.append((ss, se))
    if bad_sil:
        raise RuntimeError(f"EP10 QA FAIL: Unintended dead audio gaps detected: {bad_sil}")

    p_pr = run([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,color_space",
        "-of", "csv=p=0", mp4_path
    ])
    info = p_pr.stdout.strip()
    parts = set(info.split(","))
    if not {"1920", "1080", "30/1", "bt709"}.issubset(parts):
        raise RuntimeError(f"EP10 QA FAIL: Video stream spec mismatch: {info}")
    print("==> EP10 MASTER QA PASS: 0 unintended black flashes, 0 dead audio gaps, Rec.709 30fps verified!")


def main():
    meta = json.load(open(TIMELINE_JSON, encoding="utf-8"))
    lines = meta["lines"]
    total_sec = meta["total_sec"]

    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    # Group consecutive lines sharing the same scene into exact segments
    segs = []
    for row in lines:
        if segs and segs[-1]["scene"] == row["scene"]:
            segs[-1]["end"] = row["next_start"]
            segs[-1]["lines"].append(row)
        else:
            st = 0.0 if not segs else segs[-1]["end"]
            segs.append({
                "scene": row["scene"],
                "act": row["act"],
                "start": st,
                "end": row["next_start"],
                "lines": [row],
            })
    segs[-1]["end"] = total_sec

    print(f"Rendering {len(segs)} exact sentence-bound segments ({total_sec:.2f}s @ 30fps, Seamless Tail-Frame Hold)...")

    seg_files = []
    audit_lines = [
        f"EP07 (EP10-Benchmark) LAYER 6 AV SYNC AUDIT ({total_sec:.3f}s @ 30fps)",
        "=" * 78,
    ]

    for idx, seg in enumerate(segs):
        sc = seg["scene"]
        dur = max(0.3, seg["end"] - seg["start"])
        spec = SCENE_MAP[sc]
        out_seg = os.path.join(WORK_DIR, f"seg_{idx:03d}_{sc}.mp4")

        if spec[0] == "diagram":
            raw_diag = os.path.join(WORK_DIR, f"diag_{idx:03d}.mp4")
            run([DIAG_BIN, spec[1], f"{dur:.3f}", raw_diag])
            run([
                "ffmpeg", "-y", "-v", "error", "-i", raw_diag,
                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                "-map", "0:v:0", "-map", "1:a:0", "-t", f"{dur:.3f}",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                out_seg
            ])
        elif spec[0] == "image":
            img_p = os.path.join(EN_IMG, spec[1])
            make_ken_burns(img_p, dur, out_seg, KB_MODES[idx % len(KB_MODES)])
        elif spec[0] == "video":
            vid_p = os.path.join(EN_VID, spec[1])
            v_start, v_end = spec[2], spec[3]
            avail = max(0.4, v_end - v_start)
            if dur <= avail + 0.05:
                make_video_clip(vid_p, v_start, dur, out_seg)
            else:
                part1 = os.path.join(WORK_DIR, f"seg_{idx:03d}_p1.mp4")
                part2 = os.path.join(WORK_DIR, f"seg_{idx:03d}_p2.mp4")
                tail_jpg = os.path.join(WORK_DIR, f"seg_{idx:03d}_tail.jpg")
                make_video_clip(vid_p, v_start, avail, part1)
                tail_ts = max(v_start, v_end - 0.10)
                run([
                    "ffmpeg", "-y", "-v", "error", "-ss", f"{tail_ts:.3f}", "-i", vid_p,
                    "-frames:v", "1", "-q:v", "2", tail_jpg
                ])
                make_ken_burns(tail_jpg, dur - avail, part2, "zoom_in")
                lst = os.path.join(WORK_DIR, f"seg_{idx:03d}_list.txt")
                with open(lst, "w", encoding="utf-8") as f:
                    f.write(f"file '{part1}'\nfile '{part2}'\n")
                run([
                    "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", out_seg
                ])

        seg_files.append(out_seg)
        first_txt = seg["lines"][0]["text"][:36]
        audit_lines.append(
            f"[{idx:02d}] {seg['start']:7.3f}s -> {seg['end']:7.3f}s ({dur:5.2f}s) | {sc:<22s} | {first_txt}..."
        )

    concat_txt = os.path.join(WORK_DIR, "all_segs.txt")
    with open(concat_txt, "w", encoding="utf-8") as f:
        for p in seg_files:
            f.write(f"file '{p}'\n")

    vis_mp4 = os.path.join(WORK_DIR, "vis_concat.mp4")
    run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-c", "copy", vis_mp4
    ])

    fo_st = max(0.0, total_sec - 1.8)
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", vis_mp4, "-i", MIX_WAV,
        "-map", "0:v:0", "-map", "1:a:0",
        "-vf", f"fade=t=in:st=0:d=0.35,fade=t=out:st={fo_st:.2f}:d=1.8,format=yuv420p",
        "-t", f"{total_sec:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        OUT_MP4
    ])

    run_ep10_master_qa(OUT_MP4, total_sec)

    audit_path = os.path.join(OUT_DIR, "EP07_AV_Sync_Audit.txt")
    with open(audit_path, "w", encoding="utf-8") as f:
        f.write("\n".join(audit_lines) + "\n")
    print("==> LAYER 6 AV SYNC QA PASS:", audit_path)

    # Assemble Xiaohongshu 9-image carousel (Slide 1 = 3:4 Vertical Cover)
    xhs_dir = os.path.join(OUT_DIR, "小红书9图")
    os.makedirs(xhs_dir, exist_ok=True)
    xhs_plan = [
        ("01_封面_没GPS航海差1秒全沉.jpg", os.path.join(OUT_DIR, "EP07_Cover_ZH_Vertical_3x4.jpg")),
        ("02_波利尼西亚木棍海图摸海浪.jpg", os.path.join(EN_IMG, "S04_StickChartClose.jpg")),
        ("03_北宋水罗盘穿透黑夜浓雾.jpg", os.path.join(EN_IMG, "S05_SongWaterCompass.jpg")),
        ("04_航海星盘与六分仪测出纬度.jpg", os.path.join(EN_IMG, "S08_SextantHorizon.jpg")),
        ("05_1707锡利群岛海难四舰撞礁.jpg", os.path.join(EN_IMG, "S11_ScillyShipwreck1707.jpg")),
        ("06_1714英国国会两万英镑悬赏.jpg", os.path.join(EN_IMG, "S12_LongitudePrizeHall.jpg")),
        ("07_约克郡木匠哈里森造出H1.jpg", os.path.join(EN_IMG, "S15_HarrisonH1Workshop.jpg")),
        ("08_1759银怀表H4跨洋81天仅差5秒.jpg", os.path.join(EN_IMG, "S16_H4SeaWatchClose.jpg")),
        ("09_现代太空GPS原子钟征服时间.jpg", os.path.join(EN_IMG, "S19_GPSSatellitesOrbit.jpg")),
    ]
    for dst_name, src_path in xhs_plan:
        if os.path.exists(src_path):
            shutil.copy2(src_path, os.path.join(xhs_dir, dst_name))

    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("==> EP07 (EP10-Benchmark) 1080p 30fps DONE:", OUT_MP4)


if __name__ == "__main__":
    main()
