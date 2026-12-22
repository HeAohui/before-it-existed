#!/usr/bin/env python3
"""
EP02 Chinese Edition Automated Video Assembly Pipeline (Python + FFmpeg)
- Reuses 100% of English master visuals (002-冰箱-英文) with zero duplication
- Preserves all 4 English QA trims (S01 0-2.8s, S13 0-5.8s, S15 0-4.8s, S20 0-4.2s)
- Integrates 2 Chinese parallel gouache illustrations (CN01 Warring States Bronze Ice Vessel, CN02 Ming/Qing Wooden Ice Chest)
- Uses exact per-sentence physical timings (.timings.json) for 0.000s-drift Chinese SRT
- Outputs:
  1. EP02_BeforeRefrigerators_ZH_1080p.mp4 (1080p 24fps, -14 LUFS)
  2. EP02_BeforeRefrigerators_ZH.srt (0-drift Chinese SRT)
  3. 小红书9图/ (Curated 9-image gouache carousel pack)
"""

import json
import os
import re
import shutil
import subprocess

EN_BASE = "/Users/hectorhe/万物进化/002-冰箱-英文"
EN_IMG_DIR = os.path.join(EN_BASE, "素材-水粉图")
EN_VID_DIR = os.path.join(EN_BASE, "素材-动态视频")

ZH_BASE = "/Users/hectorhe/万物进化/中文版/002-冰箱-中文"
CN_IMG_DIR = os.path.join(ZH_BASE, "素材-中国补充图")
AUD_DIR = os.path.join(ZH_BASE, "素材-中文配音")
OUT_DIR = os.path.join(ZH_BASE, "成片输出")
WORK_DIR = os.path.join(ZH_BASE, "_build_tmp")

FPS = 24
W, H = 1920, 1080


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
    if os.path.isabs(img_name):
        return img_name
    p_cn = os.path.join(CN_IMG_DIR, img_name)
    return p_cn if os.path.exists(p_cn) else os.path.join(EN_IMG_DIR, img_name)


def make_ken_burns(img_name, duration, out_path, mode="zoom_in", base_scale=1.0):
    duration = max(1.0, float(duration))
    img_path = resolve_img(img_name)
    frames = max(1, int(round(duration * FPS)))
    pre_w, pre_h = 3840, 2160
    s0 = base_scale
    if mode == "zoom_in":
        z_expr = f"{s0:.3f}+0.08*on/{frames}"; x_expr = "iw/2-(iw/zoom/2)"; y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "zoom_out":
        z_expr = f"{s0+0.08:.3f}-0.08*on/{frames}"; x_expr = "iw/2-(iw/zoom/2)"; y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "pan_right":
        z_expr = f"{s0+0.10:.3f}"; x_expr = f"(iw-iw/zoom)*on/{frames}"; y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "pan_left":
        z_expr = f"{s0+0.10:.3f}"; x_expr = f"(iw-iw/zoom)*(1-on/{frames})"; y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "zoom_in_left":
        z_expr = f"{s0+0.04:.3f}+0.08*on/{frames}"; x_expr = "(iw-iw/zoom)*0.25"; y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "zoom_in_right":
        z_expr = f"{s0+0.04:.3f}+0.08*on/{frames}"; x_expr = "(iw-iw/zoom)*0.75"; y_expr = "ih/2-(ih/zoom/2)"
    else:
        z_expr = f"{s0:.3f}+0.06*on/{frames}"; x_expr = "iw/2-(iw/zoom/2)"; y_expr = "ih/2-(ih/zoom/2)"

    vf = (
        f"scale={pre_w}:{pre_h}:flags=lanczos,"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={W}x{H}:fps={FPS},"
        f"format=yuv420p"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-loop", "1", "-i", img_path,
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-vf", vf, "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_path,
    ])


def make_video_clip(vid_name, out_path, start=0.0, end=None, sfx_vol=0.22):
    vid_path = os.path.join(EN_VID_DIR, vid_name)
    dur = (end - start) if end is not None else (get_duration(vid_path) - start)
    vf = f"scale={W}:{H}:flags=lanczos,fps={FPS},format=yuv420p"
    af = f"volume={sfx_vol:.3f},afade=t=in:st=0:d=0.12,afade=t=out:st={max(0, dur - 0.20):.3f}:d=0.20"
    run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", vid_path,
        "-vf", vf, "-af", af,
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_path,
    ])


def concat_clips(clip_paths, out_path, fade_in=0.25, fade_out=0.25):
    list_file = out_path + ".txt"
    with open(list_file, "w") as f:
        for p in clip_paths:
            f.write(f"file '{p}'\n")
    raw_out = out_path + ".raw.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", raw_out])
    total_d = get_duration(raw_out)
    vf_parts = []
    if fade_in > 0:
        vf_parts.append(f"fade=t=in:st=0:d={fade_in:.2f}")
    if fade_out > 0 and total_d > fade_out + 0.5:
        vf_parts.append(f"fade=t=out:st={total_d - fade_out:.3f}:d={fade_out:.2f}")
    if vf_parts:
        run([
            "ffmpeg", "-y", "-v", "error", "-i", raw_out,
            "-vf", ",".join(vf_parts),
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:a", "copy", out_path,
        ])
        os.remove(raw_out)
    else:
        os.rename(raw_out, out_path)
    os.remove(list_file)


def mix_voiceover(visual_sfx_mp4, voice_mp3, out_path, voice_delay_ms=0):
    v_dur = get_duration(visual_sfx_mp4)
    if voice_delay_ms > 0:
        vo_filter = f"[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay={voice_delay_ms}|{voice_delay_ms},apad,volume=1.12[vo]"
    else:
        vo_filter = "[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,volume=1.12[vo]"
    fc = (
        f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad[sfx];"
        f"{vo_filter};"
        f"[vo][sfx]amix=inputs=2:duration=shortest:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]"
    )
    run([
        "ffmpeg", "-y", "-v", "error", "-i", visual_sfx_mp4, "-i", voice_mp3,
        "-filter_complex", fc, "-map", "0:v", "-map", "[aout]",
        "-t", f"{v_dur:.3f}", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_path,
    ])


def normalize_loudness(in_mp4, out_mp4, target_i=-14.0, target_tp=-1.0, target_lra=7.0):
    print(f"==> Running 2-pass loudness normalization (target {target_i} LUFS)...")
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
        "-avoid_negative_ts", "make_zero", "-movflags", "+faststart",
        out_mp4,
    ])


def allocate_durations(total_dur, fixed_durs, flex_weights):
    rem = max(len(flex_weights) * 1.5, total_dur - sum(fixed_durs))
    w_sum = sum(flex_weights)
    return [rem * (w / w_sum) for w in flex_weights]


def build_long_form():
    print("==> Building EP02 Chinese Long-Form 1080p Video...")
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    act_audios = [
        ("00_Hook", os.path.join(AUD_DIR, "00_Hook.mp3")),
        ("01_Act1", os.path.join(AUD_DIR, "01_Act1_Preservation.mp3")),
        ("02_Act2", os.path.join(AUD_DIR, "02_Act2_Yakhchal_China.mp3")),
        ("03_Act3", os.path.join(AUD_DIR, "03_Act3_IceKing.mp3")),
        ("04_Act4", os.path.join(AUD_DIR, "04_Act4_Icebox_China.mp3")),
        ("05_Act5", os.path.join(AUD_DIR, "05_Act5_DeadlyFridge_Freon.mp3")),
        ("06_Act6", os.path.join(AUD_DIR, "06_Act6_ModernWorld.mp3")),
    ]
    durs = {name: get_duration(path) for name, path in act_audios}
    print("EP02 Chinese Audio durations:", {k: round(v, 2) for k, v in durs.items()})

    act_outputs = []
    act_starts = {}
    cursor = 0.0

    # --- ACT 00: HOOK (0.8s cool fridge hum pre-roll) ---
    PRE_ROLL = 0.8
    d0 = durs["00_Hook"] + PRE_ROLL
    act_starts["00_Hook"] = cursor + PRE_ROLL
    # Fixed videos: S01(2.8) + S06(5.5) + S10(5.5) + S15(4.8) = 18.6s
    f0 = allocate_durations(d0, [2.8, 5.5, 5.5, 4.8], [1.1, 1.5, 1.1, 1.1, 1.2])
    c0 = []
    p = os.path.join(WORK_DIR, "a0_01.mp4"); make_video_clip("S01_MidnightFridge.mp4", p, 0.0, 2.8, 0.35); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_02.mp4"); make_ken_burns("S01_MidnightFridge.jpg", f0[0], p, "zoom_in"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_03.mp4"); make_ken_burns("S02_SummerSpoilage.jpg", f0[1], p, "zoom_in"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_04.mp4"); make_ken_burns("S05_YakhchalWide.jpg", f0[2], p, "zoom_in"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_05.mp4"); make_video_clip("S06_YakhchalCutaway.mp4", p, 0.0, 5.5, 0.18); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_06cn.mp4"); make_ken_burns("CN01_ChineseBronzeIceBox.jpg", f0[3], p, "zoom_in"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_07.mp4"); make_video_clip("S10_IceShipCutaway.mp4", p, 0.0, 5.5, 0.18); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_08.mp4"); make_video_clip("S15_MonitorTopLeak.mp4", p, 0.0, 4.8, 0.20); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_09.mp4"); make_ken_burns("S21_CoolingPanorama.jpg", f0[4], p, "pan_right"); c0.append(p)
    v0 = os.path.join(WORK_DIR, "act0_vis.mp4"); concat_clips(c0, v0, 0.15, 0.25)
    o0 = os.path.join(WORK_DIR, "act0_final.mp4"); mix_voiceover(v0, act_audios[0][1], o0, int(PRE_ROLL * 1000))
    act_outputs.append(o0); cursor += get_duration(o0); print("  Done 00_Hook")

    # --- ACT 01: PRESERVATION ---
    act_starts["01_Act1"] = cursor; d1 = durs["01_Act1"]
    f1 = allocate_durations(d1, [], [1.3, 1.2, 1.2, 1.1])
    c1 = []
    p = os.path.join(WORK_DIR, "a1_01.mp4"); make_ken_burns("S03_SmokehouseSalt.jpg", f1[0], p, "zoom_in"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_02.mp4"); make_ken_burns("S04_RootCellar.jpg", f1[1], p, "zoom_in_left"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_03.mp4"); make_ken_burns("S02_SummerSpoilage.jpg", f1[2], p, "zoom_out"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_04.mp4"); make_ken_burns("S04_RootCellar.jpg", f1[3], p, "pan_right"); c1.append(p)
    v1 = os.path.join(WORK_DIR, "act1_vis.mp4"); concat_clips(c1, v1, 0.25, 0.25)
    o1 = os.path.join(WORK_DIR, "act1_final.mp4"); mix_voiceover(v1, act_audios[1][1], o1)
    act_outputs.append(o1); cursor += get_duration(o1); print("  Done 01_Act1")

    # --- ACT 02: PERSIAN YAKHCHAL + CHINESE BRONZE ICE VESSEL (CN01) ---
    act_starts["02_Act2"] = cursor; d2 = durs["02_Act2"]
    f2 = allocate_durations(d2, [8.0], [1.2, 1.3, 1.1, 1.2, 1.4, 1.3, 1.3])
    c2 = []
    p = os.path.join(WORK_DIR, "a2_01.mp4"); make_ken_burns("S05_YakhchalWide.jpg", f2[0], p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_02.mp4"); make_ken_burns("S06_YakhchalCutaway.jpg", f2[1], p, "zoom_in_left"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_03.mp4"); make_video_clip("S06_YakhchalCutaway.mp4", p, 0.0, 8.0, 0.22); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_04.mp4"); make_ken_burns("S06_YakhchalCutaway.jpg", f2[2], p, "zoom_in_right"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_05.mp4"); make_ken_burns("S07_PersianIceHarvest.jpg", f2[3], p, "pan_right"); c2.append(p)
    # Chinese parallel: Warring States Bronze Ice Vessel (Zeng Hou Yi Bingjian)
    p = os.path.join(WORK_DIR, "a2_06cn.mp4"); make_ken_burns("CN01_ChineseBronzeIceBox.jpg", f2[4], p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_07cn.mp4"); make_ken_burns("CN01_ChineseBronzeIceBox.jpg", f2[5], p, "zoom_in_right"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_08.mp4"); make_ken_burns("S08_HumidPort.jpg", f2[6], p, "zoom_in"); c2.append(p)
    v2 = os.path.join(WORK_DIR, "act2_vis.mp4"); concat_clips(c2, v2, 0.25, 0.25)
    o2 = os.path.join(WORK_DIR, "act2_final.mp4"); mix_voiceover(v2, act_audios[2][1], o2)
    act_outputs.append(o2); cursor += get_duration(o2); print("  Done 02_Act2")

    # --- ACT 03: ICE KING ---
    act_starts["03_Act3"] = cursor; d3 = durs["03_Act3"]
    f3 = allocate_durations(d3, [8.0, 8.0], [1.1, 1.3, 1.3, 1.0, 1.4])
    c3 = []
    p = os.path.join(WORK_DIR, "a3_01.mp4"); make_ken_burns("S09_IceHarvestPond.jpg", f3[0], p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_02.mp4"); make_video_clip("S09_IceHarvestPond.mp4", p, 0.0, 8.0, 0.22); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_03.mp4"); make_ken_burns("S10_IceShipCutaway.jpg", f3[1], p, "zoom_in_left"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_04.mp4"); make_video_clip("S10_IceShipCutaway.mp4", p, 0.0, 8.0, 0.22); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_05.mp4"); make_ken_burns("S11_CalcuttaIce.jpg", f3[2], p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_06.mp4"); make_ken_burns("S11_CalcuttaIce.jpg", f3[3], p, "pan_right"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_07.mp4"); make_ken_burns("S12_PollutedRiver.jpg", f3[4], p, "zoom_in"); c3.append(p)
    v3 = os.path.join(WORK_DIR, "act3_vis.mp4"); concat_clips(c3, v3, 0.25, 0.25)
    o3 = os.path.join(WORK_DIR, "act3_final.mp4"); mix_voiceover(v3, act_audios[3][1], o3)
    act_outputs.append(o3); cursor += get_duration(o3); print("  Done 03_Act3")

    # --- ACT 04: ICEBOX + MING/QING WOODEN ICE CHEST (CN02) ---
    act_starts["04_Act4"] = cursor; d4 = durs["04_Act4"]
    # Fixed videos: S13(5.8) + S14(8.0) = 13.8s
    f4 = allocate_durations(d4, [5.8, 8.0], [1.1, 1.3, 1.2, 1.0, 1.4])
    c4 = []
    p = os.path.join(WORK_DIR, "a4_01.mp4"); make_ken_burns("S13_IcemanIcebox.jpg", f4[0], p, "zoom_in"); c4.append(p)
    # Chinese parallel: Ming/Qing Cypress Wooden Ice Chest
    p = os.path.join(WORK_DIR, "a4_02cn.mp4"); make_ken_burns("CN02_QingWoodenIceChest.jpg", f4[1], p, "zoom_in"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_03cn.mp4"); make_ken_burns("CN02_QingWoodenIceChest.jpg", f4[2], p, "pan_right"); c4.append(p)
    # S13 FIXED: 0.0-5.8s ONLY
    p = os.path.join(WORK_DIR, "a4_04.mp4"); make_video_clip("S13_IcemanIcebox.mp4", p, 0.0, 5.8, 0.15); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_05.mp4"); make_ken_burns("S13_IcemanIcebox.jpg", f4[3], p, "zoom_out"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_06.mp4"); make_video_clip("S14_DripPan.mp4", p, 0.0, 8.0, 0.24); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_07.mp4"); make_ken_burns("S14_DripPan.jpg", f4[4], p, "zoom_in"); c4.append(p)
    v4 = os.path.join(WORK_DIR, "act4_vis.mp4"); concat_clips(c4, v4, 0.25, 0.25)
    o4 = os.path.join(WORK_DIR, "act4_final.mp4"); mix_voiceover(v4, act_audios[4][1], o4)
    act_outputs.append(o4); cursor += get_duration(o4); print("  Done 04_Act4")

    # --- ACT 05: DEADLY FRIDGES & FREON ---
    act_starts["05_Act5"] = cursor; d5 = durs["05_Act5"]
    # Fixed videos: S15(4.8) + S16(8.0) + S18(8.0) = 20.8s
    f5 = allocate_durations(d5, [4.8, 8.0, 8.0], [1.2, 1.2, 1.1, 1.2, 1.2, 1.5])
    c5 = []
    p = os.path.join(WORK_DIR, "a5_01.mp4"); make_ken_burns("S15_MonitorTopLeak.jpg", f5[0], p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_02.mp4"); make_video_clip("S15_MonitorTopLeak.mp4", p, 0.0, 4.8, 0.22); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_03.mp4"); make_ken_burns("S15_MonitorTopLeak.jpg", f5[1], p, "zoom_out"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_04.mp4"); make_ken_burns("S16_MidgleyFreonStage.jpg", f5[2], p, "zoom_in_right"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_05.mp4"); make_video_clip("S16_MidgleyFreonStage.mp4", p, 0.0, 8.0, 0.22); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_06.mp4"); make_ken_burns("S17_1950sKitchen.jpg", f5[3], p, "pan_right"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_07.mp4"); make_ken_burns("S18_OzoneHole.jpg", f5[4], p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_08.mp4"); make_video_clip("S18_OzoneHole.mp4", p, 0.0, 8.0, 0.20); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_09.mp4"); make_ken_burns("S19_MontrealProtocol.jpg", f5[5], p, "zoom_in"); c5.append(p)
    v5 = os.path.join(WORK_DIR, "act5_vis.mp4"); concat_clips(c5, v5, 0.25, 0.25)
    o5 = os.path.join(WORK_DIR, "act5_final.mp4"); mix_voiceover(v5, act_audios[5][1], o5)
    act_outputs.append(o5); cursor += get_duration(o5); print("  Done 05_Act5")

    # --- ACT 06: MODERN WORLD + EP03 MIRROR TEASER ---
    act_starts["06_Act6"] = cursor; d6 = durs["06_Act6"]
    END_PAD = 3.5
    f6 = allocate_durations(d6 + END_PAD, [4.2], [1.0, 1.3, 1.3, 1.5])
    c6 = []
    # S20 FIXED: 0.0-4.2s ONLY
    p = os.path.join(WORK_DIR, "a6_01.mp4"); make_video_clip("S20_ModernEcoFridge.mp4", p, 0.0, 4.2, 0.20); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_02.mp4"); make_ken_burns("S20_ModernEcoFridge.jpg", f6[0], p, "zoom_out"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_03.mp4"); make_ken_burns("S21_CoolingPanorama.jpg", f6[1], p, "pan_right"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_04.mp4"); make_ken_burns("S21_CoolingPanorama.jpg", f6[2], p, "zoom_out"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_05.mp4"); make_ken_burns("S22_MirrorTeaserEP03.jpg", f6[3], p, "zoom_in"); c6.append(p)
    v6 = os.path.join(WORK_DIR, "act6_vis.mp4"); concat_clips(c6, v6, 0.25, 1.50)
    o6 = os.path.join(WORK_DIR, "act6_final.mp4"); mix_voiceover(v6, act_audios[6][1], o6)
    act_outputs.append(o6); cursor += get_duration(o6); print("  Done 06_Act6")

    raw_final_mp4 = os.path.join(WORK_DIR, "EP02_ZH_raw.mp4")
    final_mp4 = os.path.join(OUT_DIR, "EP02_BeforeRefrigerators_ZH_1080p.mp4")
    list_file = os.path.join(WORK_DIR, "all_acts.txt")
    with open(list_file, "w") as f:
        for p in act_outputs:
            f.write(f"file '{p}'\n")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", raw_final_mp4])
    normalize_loudness(raw_final_mp4, final_mp4)
    print("==> EP02 Chinese Long-Form DONE:", final_mp4, f"({get_duration(final_mp4):.2f}s)")
    print("ACT_STARTS_JSON:", json.dumps({k: round(v, 2) for k, v in act_starts.items()}))
    return act_starts


def fmt_srt_time(sec):
    ms = int(round(sec * 1000))
    h = ms // 3600000; ms %= 3600000
    m = ms // 60000; ms %= 60000
    s = ms // 1000; ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_exact_srt(act_starts):
    act_file_map = [
        ("00_Hook", "00_Hook.timings.json"),
        ("01_Act1", "01_Act1_Preservation.timings.json"),
        ("02_Act2", "02_Act2_Yakhchal_China.timings.json"),
        ("03_Act3", "03_Act3_IceKing.timings.json"),
        ("04_Act4", "04_Act4_Icebox_China.timings.json"),
        ("05_Act5", "05_Act5_DeadlyFridge_Freon.timings.json"),
        ("06_Act6", "06_Act6_ModernWorld.timings.json"),
    ]
    srt_path = os.path.join(OUT_DIR, "EP02_BeforeRefrigerators_ZH.srt")
    idx = 1
    with open(srt_path, "w", encoding="utf-8") as f:
        for act_name, fname in act_file_map:
            start_t = act_starts[act_name]
            with open(os.path.join(AUD_DIR, fname), "r", encoding="utf-8") as jf:
                tdata = json.load(jf)
            for item in tdata["lines"]:
                st = start_t + item["start"]
                ed = start_t + item["end"]
                f.write(f"{idx}\n{fmt_srt_time(st)} --> {fmt_srt_time(ed)}\n{item['text']}\n\n")
                idx += 1
    print(f"==> EP02 Exact-Timing Chinese SRT DONE ({idx - 1} entries):", srt_path)


def pack_xiaohongshu_images():
    xhs_dir = os.path.join(OUT_DIR, "小红书9图")
    os.makedirs(xhs_dir, exist_ok=True)
    picks = [
        ("01_封面_沙漠波斯冰窖.jpg", "S05_YakhchalWide.jpg"),
        ("02_波斯冰窖物理剖面.jpg", "S06_YakhchalCutaway.jpg"),
        ("03_战国曾侯乙铜冰鉴.jpg", "CN01_ChineseBronzeIceBox.jpg"),
        ("04_1806冬日锯湖冰.jpg", "S09_IceHarvestPond.jpg"),
        ("05_1833锯末跨洋运冰船.jpg", "S10_IceShipCutaway.jpg"),
        ("06_明清柏木冰柜.jpg", "CN02_QingWoodenIceChest.jpg"),
        ("07_19世纪欧美送冰工.jpg", "S13_IcemanIcebox.jpg"),
        ("08_1927毒气电冰箱.jpg", "S15_MonitorTopLeak.jpg"),
        ("09_氟利昂与南极臭氧洞.jpg", "S18_OzoneHole.jpg"),
    ]
    for dst_name, src_name in picks:
        src = resolve_img(src_name)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(xhs_dir, dst_name))
    print("==> Xiaohongshu 9-image pack DONE:", xhs_dir)


if __name__ == "__main__":
    act_starts = build_long_form()
    build_exact_srt(act_starts)
    pack_xiaohongshu_images()
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("ALL EP02 CHINESE BASE OUTPUTS DONE! Dir:", OUT_DIR)
