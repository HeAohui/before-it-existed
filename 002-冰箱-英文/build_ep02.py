#!/usr/bin/env python3
"""
EP02 Automated Video Assembly Pipeline (Python + FFmpeg + Swift Subtitles)
- Builds 1080p 24fps YouTube long-form video (EP02_BeforeRefrigerators_EN_1080p.mp4)
- Builds YouTube-ready English SRT subtitles (EP02_BeforeRefrigerators_EN.srt)
- Builds 56s 1080x1920 YouTube Shorts with burned-in editorial hard subtitles (EP02_Shorts_EN_1080x1920_SUB.mp4)
- Applies all 4 QA-logged glitch trims (S01, S13, S15, S20) and balances native SFX cleanly.
"""

import os
import json
import subprocess
import shutil

BASE = "/Users/hectorhe/万物进化/002-冰箱-英文"
IMG_DIR = os.path.join(BASE, "素材-水粉图")
VID_DIR = os.path.join(BASE, "素材-动态视频")
AUD_DIR = os.path.join(BASE, "素材-配音")
OUT_DIR = os.path.join(BASE, "成片输出")
WORK_DIR = os.path.join(BASE, "_build_tmp")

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


def make_ken_burns(img_name, duration, out_path, mode="zoom_in", base_scale=1.0):
    img_path = os.path.join(IMG_DIR, img_name)
    frames = max(1, int(round(duration * FPS)))
    pre_w, pre_h = 3840, 2160
    s0 = base_scale
    if mode == "zoom_in":
        z_expr = f"{s0:.3f}+0.08*on/{frames}"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "zoom_out":
        z_expr = f"{s0+0.08:.3f}-0.08*on/{frames}"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "pan_right":
        z_expr = f"{s0+0.10:.3f}"
        x_expr = f"(iw-iw/zoom)*on/{frames}"
        y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "pan_left":
        z_expr = f"{s0+0.10:.3f}"
        x_expr = f"(iw-iw/zoom)*(1-on/{frames})"
        y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "zoom_in_left":
        z_expr = f"{s0+0.04:.3f}+0.08*on/{frames}"
        x_expr = "(iw-iw/zoom)*0.25"
        y_expr = "ih/2-(ih/zoom/2)"
    elif mode == "zoom_in_right":
        z_expr = f"{s0+0.04:.3f}+0.08*on/{frames}"
        x_expr = "(iw-iw/zoom)*0.75"
        y_expr = "ih/2-(ih/zoom/2)"
    else:
        z_expr = f"{s0:.3f}+0.06*on/{frames}"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"

    vf = (
        f"scale={pre_w}:{pre_h}:flags=lanczos,"
        f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={W}x{H}:fps={FPS},"
        f"format=yuv420p"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-loop", "1", "-i", img_path,
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-vf", vf,
        "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_path
    ])


def make_video_clip(vid_name, out_path, start=0.0, end=None, sfx_vol=0.22):
    vid_path = os.path.join(VID_DIR, vid_name)
    dur = (end - start) if end is not None else (get_duration(vid_path) - start)
    vf = f"scale={W}:{H}:flags=lanczos,fps={FPS},format=yuv420p"
    af = f"volume={sfx_vol:.3f},afade=t=in:st=0:d=0.12,afade=t=out:st={max(0, dur - 0.20):.3f}:d=0.20"
    run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", vid_path,
        "-vf", vf, "-af", af,
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_path
    ])


def concat_clips(clip_paths, out_path, fade_in=0.25, fade_out=0.25):
    list_file = out_path + ".txt"
    with open(list_file, "w") as f:
        for p in clip_paths:
            f.write(f"file '{p}'\n")
    raw_out = out_path + ".raw.mp4"
    run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", list_file,
        "-c", "copy", raw_out
    ])
    total_d = get_duration(raw_out)
    vf_parts = []
    if fade_in > 0:
        vf_parts.append(f"fade=t=in:st=0:d={fade_in:.2f}")
    if fade_out > 0 and total_d > fade_out + 0.5:
        vf_parts.append(f"fade=t=out:st={total_d - fade_out:.3f}:d={fade_out:.2f}")
    if vf_parts:
        run([
            "ffmpeg", "-y", "-v", "error",
            "-i", raw_out,
            "-vf", ",".join(vf_parts),
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            out_path
        ])
        os.remove(raw_out)
    else:
        os.rename(raw_out, out_path)
    os.remove(list_file)


def mix_voiceover(visual_sfx_mp4, voice_mp3, out_path, voice_delay_ms=0):
    v_dur = get_duration(visual_sfx_mp4)
    if voice_delay_ms > 0:
        vo_filter = f"[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay={voice_delay_ms}|{voice_delay_ms},volume=1.10[vo]"
    else:
        vo_filter = "[1:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.10[vo]"
    fc = (
        f"[0:a]aresample=48000,aformat=channel_layouts=stereo[sfx];"
        f"{vo_filter};"
        f"[vo][sfx]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", visual_sfx_mp4,
        "-i", voice_mp3,
        "-filter_complex", fc,
        "-map", "0:v", "-map", "[aout]",
        "-t", f"{v_dur:.3f}",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_path
    ])


def build_long_form():
    print("==> Building EP02 Long-Form 1080p Video...")
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    act_audios = [
        ("00_Hook", os.path.join(AUD_DIR, "00_Hook.mp3")),
        ("01_Act1", os.path.join(AUD_DIR, "01_Act1_Preservation.mp3")),
        ("02_Act2", os.path.join(AUD_DIR, "02_Act2_Yakhchal.mp3")),
        ("03_Act3", os.path.join(AUD_DIR, "03_Act3_IceKing.mp3")),
        ("04_Act4", os.path.join(AUD_DIR, "04_Act4_Icebox.mp3")),
        ("05_Act5", os.path.join(AUD_DIR, "05_Act5_DeadlyFridge_Freon.mp3")),
        ("06_Act6", os.path.join(AUD_DIR, "06_Act6_ModernWorld.mp3")),
    ]
    durs = {name: get_duration(path) for name, path in act_audios}
    print("Audio durations:", {k: round(v, 2) for k, v in durs.items()})

    act_outputs = []
    act_starts = {}
    cursor = 0.0

    # --- ACT 00: HOOK (with 0.8s cool fridge hum pre-roll!) ---
    PRE_ROLL = 0.8
    d0 = durs["00_Hook"] + PRE_ROLL
    act_starts["00_Hook"] = cursor + PRE_ROLL
    c0 = []
    # S01 FIXED: 0.0-2.8s ONLY (cuts out 3-5s empty hand reach!)
    p = os.path.join(WORK_DIR, "a0_01.mp4"); make_video_clip("S01_MidnightFridge.mp4", p, 0.0, 2.8, 0.35); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_02.mp4"); make_ken_burns("S01_MidnightFridge.jpg", 6.5, p, "zoom_in"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_03.mp4"); make_ken_burns("S02_SummerSpoilage.jpg", 11.5, p, "zoom_in"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_04.mp4"); make_ken_burns("S05_YakhchalWide.jpg", 7.5, p, "zoom_in"); c0.append(p)
    # Fast-cut teaser montage (Yakhchal cutaway -> Ice ship -> Toxic fridge)
    p = os.path.join(WORK_DIR, "a0_05.mp4"); make_video_clip("S06_YakhchalCutaway.mp4", p, 0.0, 5.5, 0.18); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_06.mp4"); make_video_clip("S10_IceShipCutaway.mp4", p, 0.0, 6.0, 0.18); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_07.mp4"); make_video_clip("S15_MonitorTopLeak.mp4", p, 0.0, 4.8, 0.20); c0.append(p)
    rem = d0 - (2.8 + 6.5 + 11.5 + 7.5 + 5.5 + 6.0 + 4.8)
    p = os.path.join(WORK_DIR, "a0_08.mp4"); make_ken_burns("S21_CoolingPanorama.jpg", rem, p, "pan_right"); c0.append(p)
    v0 = os.path.join(WORK_DIR, "act0_vis.mp4"); concat_clips(c0, v0, 0.15, 0.25)
    o0 = os.path.join(WORK_DIR, "act0_final.mp4"); mix_voiceover(v0, act_audios[0][1], o0, int(PRE_ROLL * 1000))
    act_outputs.append(o0); cursor += get_duration(o0); print("  Done 00_Hook")

    # --- ACT 01: PRESERVATION (48.20s) ---
    act_starts["01_Act1"] = cursor; d1 = durs["01_Act1"]
    c1 = []
    p = os.path.join(WORK_DIR, "a1_01.mp4"); make_ken_burns("S03_SmokehouseSalt.jpg", 13.0, p, "zoom_in"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_02.mp4"); make_ken_burns("S04_RootCellar.jpg", 12.0, p, "zoom_in_left"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_03.mp4"); make_ken_burns("S02_SummerSpoilage.jpg", 12.0, p, "zoom_out"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_04.mp4"); make_ken_burns("S04_RootCellar.jpg", d1 - 37.0, p, "pan_right"); c1.append(p)
    v1 = os.path.join(WORK_DIR, "act1_vis.mp4"); concat_clips(c1, v1, 0.25, 0.25)
    o1 = os.path.join(WORK_DIR, "act1_final.mp4"); mix_voiceover(v1, act_audios[1][1], o1)
    act_outputs.append(o1); cursor += get_duration(o1); print("  Done 01_Act1")

    # --- ACT 02: YAKHCHAL (95.01s) ---
    act_starts["02_Act2"] = cursor; d2 = durs["02_Act2"]
    c2 = []
    p = os.path.join(WORK_DIR, "a2_01.mp4"); make_ken_burns("S05_YakhchalWide.jpg", 15.0, p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_02.mp4"); make_ken_burns("S06_YakhchalCutaway.jpg", 16.0, p, "zoom_in_left"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_03.mp4"); make_video_clip("S06_YakhchalCutaway.mp4", p, 0.0, 8.0, 0.22); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_04.mp4"); make_ken_burns("S06_YakhchalCutaway.jpg", 14.0, p, "zoom_in_right"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_05.mp4"); make_ken_burns("S07_PersianIceHarvest.jpg", 14.0, p, "pan_right"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_06.mp4"); make_ken_burns("S05_YakhchalWide.jpg", 12.0, p, "zoom_out"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_07.mp4"); make_ken_burns("S08_HumidPort.jpg", d2 - 79.0, p, "zoom_in"); c2.append(p)
    v2 = os.path.join(WORK_DIR, "act2_vis.mp4"); concat_clips(c2, v2, 0.25, 0.25)
    o2 = os.path.join(WORK_DIR, "act2_final.mp4"); mix_voiceover(v2, act_audios[2][1], o2)
    act_outputs.append(o2); cursor += get_duration(o2); print("  Done 02_Act2")

    # --- ACT 03: ICE KING (85.24s) ---
    act_starts["03_Act3"] = cursor; d3 = durs["03_Act3"]
    c3 = []
    p = os.path.join(WORK_DIR, "a3_01.mp4"); make_ken_burns("S09_IceHarvestPond.jpg", 12.0, p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_02.mp4"); make_video_clip("S09_IceHarvestPond.mp4", p, 0.0, 8.0, 0.22); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_03.mp4"); make_ken_burns("S10_IceShipCutaway.jpg", 14.0, p, "zoom_in_left"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_04.mp4"); make_video_clip("S10_IceShipCutaway.mp4", p, 0.0, 8.0, 0.22); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_05.mp4"); make_ken_burns("S11_CalcuttaIce.jpg", 15.0, p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_06.mp4"); make_ken_burns("S11_CalcuttaIce.jpg", 10.0, p, "pan_right"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_07.mp4"); make_ken_burns("S12_PollutedRiver.jpg", d3 - 67.0, p, "zoom_in"); c3.append(p)
    v3 = os.path.join(WORK_DIR, "act3_vis.mp4"); concat_clips(c3, v3, 0.25, 0.25)
    o3 = os.path.join(WORK_DIR, "act3_final.mp4"); mix_voiceover(v3, act_audios[3][1], o3)
    act_outputs.append(o3); cursor += get_duration(o3); print("  Done 03_Act3")

    # --- ACT 04: ICEBOX (57.63s) ---
    act_starts["04_Act4"] = cursor; d4 = durs["04_Act4"]
    c4 = []
    p = os.path.join(WORK_DIR, "a4_01.mp4"); make_ken_burns("S13_IcemanIcebox.jpg", 14.0, p, "zoom_in"); c4.append(p)
    # S13 FIXED: 0.0-5.8s ONLY (cuts out 6-7s tong morph!)
    p = os.path.join(WORK_DIR, "a4_02.mp4"); make_video_clip("S13_IcemanIcebox.mp4", p, 0.0, 5.8, 0.15); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_03.mp4"); make_ken_burns("S13_IcemanIcebox.jpg", 9.0, p, "zoom_out"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_04.mp4"); make_video_clip("S14_DripPan.mp4", p, 0.0, 8.0, 0.24); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_05.mp4"); make_ken_burns("S14_DripPan.jpg", d4 - 36.8, p, "zoom_in"); c4.append(p)
    v4 = os.path.join(WORK_DIR, "act4_vis.mp4"); concat_clips(c4, v4, 0.25, 0.25)
    o4 = os.path.join(WORK_DIR, "act4_final.mp4"); mix_voiceover(v4, act_audios[4][1], o4)
    act_outputs.append(o4); cursor += get_duration(o4); print("  Done 04_Act4")

    # --- ACT 05: DEADLY FRIDGES & FREON (109.71s) ---
    act_starts["05_Act5"] = cursor; d5 = durs["05_Act5"]
    c5 = []
    p = os.path.join(WORK_DIR, "a5_01.mp4"); make_ken_burns("S15_MonitorTopLeak.jpg", 14.0, p, "zoom_in"); c5.append(p)
    # S15 FIXED: 0.0-4.8s ONLY (cuts out 6-7s disappearing top compressor!)
    p = os.path.join(WORK_DIR, "a5_02.mp4"); make_video_clip("S15_MonitorTopLeak.mp4", p, 0.0, 4.8, 0.22); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_03.mp4"); make_ken_burns("S15_MonitorTopLeak.jpg", 13.0, p, "zoom_out"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_04.mp4"); make_ken_burns("S16_MidgleyFreonStage.jpg", 12.0, p, "zoom_in_right"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_05.mp4"); make_video_clip("S16_MidgleyFreonStage.mp4", p, 0.0, 8.0, 0.22); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_06.mp4"); make_ken_burns("S17_1950sKitchen.jpg", 13.0, p, "pan_right"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_07.mp4"); make_ken_burns("S18_OzoneHole.jpg", 13.0, p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_08.mp4"); make_video_clip("S18_OzoneHole.mp4", p, 0.0, 8.0, 0.20); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_09.mp4"); make_ken_burns("S19_MontrealProtocol.jpg", d5 - 85.8, p, "zoom_in"); c5.append(p)
    v5 = os.path.join(WORK_DIR, "act5_vis.mp4"); concat_clips(c5, v5, 0.25, 0.25)
    o5 = os.path.join(WORK_DIR, "act5_final.mp4"); mix_voiceover(v5, act_audios[5][1], o5)
    act_outputs.append(o5); cursor += get_duration(o5); print("  Done 05_Act5")

    # --- ACT 06: MODERN WORLD + EP03 TEASER (55.48s) ---
    act_starts["06_Act6"] = cursor; d6 = durs["06_Act6"]
    c6 = []
    # S20 FIXED: 0.0-4.2s ONLY (cuts out 5-7s closed-door light beam glitch!)
    p = os.path.join(WORK_DIR, "a6_01.mp4"); make_video_clip("S20_ModernEcoFridge.mp4", p, 0.0, 4.2, 0.20); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_02.mp4"); make_ken_burns("S20_ModernEcoFridge.jpg", 10.0, p, "zoom_out"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_03.mp4"); make_ken_burns("S21_CoolingPanorama.jpg", 13.0, p, "pan_right"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_04.mp4"); make_ken_burns("S21_CoolingPanorama.jpg", 13.0, p, "zoom_out"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_05.mp4"); make_ken_burns("S22_MirrorTeaserEP03.jpg", d6 - 40.2, p, "zoom_in"); c6.append(p)
    v6 = os.path.join(WORK_DIR, "act6_vis.mp4"); concat_clips(c6, v6, 0.25, 0.60)
    o6 = os.path.join(WORK_DIR, "act6_final.mp4"); mix_voiceover(v6, act_audios[6][1], o6)
    act_outputs.append(o6); cursor += get_duration(o6); print("  Done 06_Act6")

    final_mp4 = os.path.join(OUT_DIR, "EP02_BeforeRefrigerators_EN_1080p.mp4")
    list_file = os.path.join(WORK_DIR, "all_acts.txt")
    with open(list_file, "w") as f:
        for p in act_outputs:
            f.write(f"file '{p}'\n")
    run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", list_file,
        "-c", "copy", "-movflags", "+faststart",
        final_mp4
    ])
    print("==> Long-Form DONE:", final_mp4, f"({get_duration(final_mp4):.2f}s)")
    return act_starts, durs


def build_shorts_with_subs():
    print("==> Building 56s 9:16 YouTube Shorts + Burned-in Subtitles...")
    shorts_audio = os.path.join(AUD_DIR, "Shorts_EN.mp3")
    s_dur = get_duration(shorts_audio)
    print(f"  Shorts native audio duration: {s_dur:.2f}s (no speedup needed!)")

    SW, SH = 1080, 1920

    def v_clip(vid_name, out_p, start, end, sfx_vol=0.20):
        dur = end - start
        vf = f"scale=-1:{SH}:flags=lanczos,crop={SW}:{SH},fps={FPS},format=yuv420p"
        af = f"volume={sfx_vol:.3f},afade=t=in:st=0:d=0.1,afade=t=out:st={max(0,dur-0.15):.3f}:d=0.15"
        run([
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{start:.3f}", "-t", f"{dur:.3f}",
            "-i", os.path.join(VID_DIR, vid_name),
            "-vf", vf, "-af", af,
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            out_p
        ])

    def i_clip(img_name, out_p, dur):
        frames = max(1, int(round(dur * FPS)))
        vf = (
            f"scale=-1:{SH*2}:flags=lanczos,crop={SW*2}:{SH*2},"
            f"zoompan=z='1.0+0.08*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={SW}x{SH}:fps={FPS},"
            f"format=yuv420p"
        )
        run([
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-i", os.path.join(IMG_DIR, img_name),
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-vf", vf, "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            out_p
        ])

    sc = []
    # 0-5.0s: Hook (Yakhchal wide)
    p = os.path.join(WORK_DIR, "sh_01.mp4"); i_clip("S05_YakhchalWide.jpg", p, 5.0); sc.append(p)
    # 5.0-19.0s: Persian Yakhchal cutaway + ice harvest
    p = os.path.join(WORK_DIR, "sh_02.mp4"); v_clip("S06_YakhchalCutaway.mp4", p, 0.0, 8.0, 0.22); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_03.mp4"); i_clip("S07_PersianIceHarvest.jpg", p, 6.0); sc.append(p)
    # 19.0-31.0s: 1833 Ice King pond + sailing ship
    p = os.path.join(WORK_DIR, "sh_04.mp4"); v_clip("S09_IceHarvestPond.mp4", p, 0.0, 4.0, 0.20); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_05.mp4"); v_clip("S10_IceShipCutaway.mp4", p, 0.0, 8.0, 0.20); sc.append(p)
    # 31.0-49.0s: Deadly 1927 fridge (fixed 4.8s) -> Midgley Freon stage (6.2s) -> Ozone Hole (7.0s)
    p = os.path.join(WORK_DIR, "sh_06.mp4"); v_clip("S15_MonitorTopLeak.mp4", p, 0.0, 4.8, 0.22); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_07.mp4"); v_clip("S16_MidgleyFreonStage.mp4", p, 0.0, 6.2, 0.22); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_08.mp4"); v_clip("S18_OzoneHole.mp4", p, 0.0, 7.0, 0.20); sc.append(p)
    # Remaining (~7.2s): Modern fridge (fixed 4.2s) + Panorama CTA
    p = os.path.join(WORK_DIR, "sh_09.mp4"); v_clip("S20_ModernEcoFridge.mp4", p, 0.0, 4.2, 0.20); sc.append(p)
    used = 5.0 + 8.0 + 6.0 + 4.0 + 8.0 + 4.8 + 6.2 + 7.0 + 4.2
    rem = max(2.0, s_dur - used)
    p = os.path.join(WORK_DIR, "sh_10.mp4"); i_clip("S21_CoolingPanorama.jpg", p, rem); sc.append(p)

    vis_s = os.path.join(WORK_DIR, "shorts_vis.mp4")
    concat_clips(sc, vis_s, fade_in=0.10, fade_out=0.25)
    clean_s = os.path.join(OUT_DIR, "EP02_Shorts_EN_1080x1920.mp4")
    mix_voiceover(vis_s, shorts_audio, clean_s)

    # Render 17 editorial subtitle PNG cards via Swift CoreGraphics
    sub_dir = os.path.join(WORK_DIR, "shorts_subs")
    os.makedirs(sub_dir, exist_ok=True)
    swift_src = os.path.join(WORK_DIR, "ep02_subs.swift")
    sub_lines = [
        ("How did humans make ice\nin a 40°C desert—", True),
        ("two thousand years\nbefore refrigerators?", True),
        ("In ancient Persia, engineers built\ngiant mud-brick domes called Yakhchals.", False),
        ("On clear desert nights,\nshallow shaded pools radiated heat", False),
        ("straight into space\nand froze solid—", True),
        ("then workers buried the ice under\nthick clay mortar all summer.", False),
        ("Centuries later, in 1833,\na Boston 'Ice King'", True),
        ("packed 180 tons of frozen pond water\nin free sawdust", False),
        ("and sailed it across the equator\nto India—still frozen.", True),
        ("Then early electric fridges arrived...", False),
        ("and accidentally poisoned families\nwith leaking toxic gas.", True),
        ("In 1928, chemists invented\n'safe' Freon—", False),
        ("only to discover decades later\nit was tearing a hole", True),
        ("in Earth's ozone layer.", True),
        ("Tap below for the full wild evolution—", True),
        ("before you open your fridge tonight.", False),
    ]
    nl_esc = "\\n"
    swift_lines = ",\n".join(
        '("{}", {})'.format(t.replace("\n", nl_esc), "true" if p else "false")
        for t, p in sub_lines
    )
    with open(swift_src, "w", encoding="utf-8") as f:
        f.write(f'''import AppKit
import Foundation
let outDir = "{sub_dir}"
let items: [(String, Bool)] = [
{swift_lines}
]
let W = 1080, H = 1920
let shadow = NSShadow()
shadow.shadowColor = NSColor(calibratedWhite: 0.0, alpha: 0.92)
shadow.shadowOffset = NSSize(width: 0, height: -4)
shadow.shadowBlurRadius = 10
let font = NSFont(name: "HelveticaNeue-CondensedBlack", size: 64) ?? NSFont.boldSystemFont(ofSize: 60)
let para = NSMutableParagraphStyle()
para.alignment = .center
para.lineSpacing = 8
for (i, item) in items.enumerated() {{
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)!
    NSColor.clear.setFill(); NSRect(x: 0, y: 0, width: W, height: H).fill()
    let fillCol = item.1 ? NSColor(calibratedRed: 1.0, green: 0.88, blue: 0.44, alpha: 1.0) : NSColor(calibratedRed: 0.98, green: 0.97, blue: 0.94, alpha: 1.0)
    let attrs: [NSAttributedString.Key: Any] = [
        .font: font, .foregroundColor: fillCol,
        .strokeColor: NSColor(calibratedRed: 0.06, green: 0.08, blue: 0.13, alpha: 1.0),
        .strokeWidth: -5.5, .shadow: shadow, .paragraphStyle: para
    ]
    NSAttributedString(string: item.0, attributes: attrs).draw(in: NSRect(x: 70, y: 360, width: W - 140, height: 260))
    NSGraphicsContext.restoreGraphicsState()
    let png = rep.representation(using: .png, properties: [:])!
    try! png.write(to: URL(fileURLWithPath: String(format: "%@/sub_%02d.png", outDir, i)))
}}
''')
    run(["swiftc", swift_src, "-o", "/tmp/ep02_subs"])
    run(["/tmp/ep02_subs"])

    out_sub = os.path.join(OUT_DIR, "EP02_Shorts_EN_1080x1920_SUB.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", clean_s]
    for i in range(len(sub_lines)):
        cmd += ["-i", os.path.join(sub_dir, f"sub_{i:02d}.png")]
    total_chars = sum(len(t.replace("\n", " ")) for t, _ in sub_lines)
    fc_parts = []
    cur = 0.0
    prev = "[0:v]"
    for i, (txt, _) in enumerate(sub_lines):
        d = s_dur * (len(txt.replace("\n", " ")) / total_chars)
        out_lbl = f"[v{i}]" if i < len(sub_lines) - 1 else "[vout]"
        fc_parts.append(f"{prev}[{i+1}:v]overlay=0:0:enable='between(t,{cur:.3f},{cur+d-0.04:.3f})'{out_lbl}")
        prev = out_lbl
        cur += d
    cmd += [
        "-filter_complex", ";".join(fc_parts),
        "-map", "[vout]", "-map", "0:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        out_sub
    ]
    run(cmd)
    print("==> Shorts (Clean + Subtitled) DONE:", out_sub, f"({get_duration(out_sub):.2f}s)")


def fmt_srt_time(sec):
    ms = int(round(sec * 1000))
    h = ms // 3600000; ms %= 3600000
    m = ms // 60000; ms %= 60000
    s = ms // 1000; ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt(act_starts, durs):
    print("==> Building EP02 YouTube SRT Subtitles...")
    scripts = {
        "00_Hook": [
            "Open your fridge tonight, and you'll feel something so ordinary you barely notice it:",
            "cold air on demand.",
            "Yet for 99% of human history, cold wasn't a button you pressed.",
            "It was a season—one that vanished every spring, leaving milk to sour and meat to rot in hours.",
            "Which raises a wild question:",
            "Before refrigerators existed... how did humans keep ice frozen in the middle of a 40-degree desert?",
            "To conquer heat, ancient Persians built giant mud-brick domes that froze water without electricity.",
            "A bankrupt Boston entrepreneur shipped 180 tons of frozen pond water across the equator to India.",
            "And the first electric fridges were so deadly, they literally poisoned families in their sleep.",
            "Just like every great invention, each breakthrough was forced into existence by the fatal flaw of the one before it.",
        ],
        "01_Act1": [
            "Before humanity could manufacture cold, we fought food spoilage the hard way:",
            "we sucked all the moisture out of it.",
            "For thousands of years, if you wanted meat to survive the summer,",
            "you buried it in mountains of salt, dried it in the sun, or hung it over choking smoke.",
            "If you lived in a cooler climate, you dug a dark underground root cellar to borrow the steady chill of the earth.",
            "It kept people alive—barely.",
            "But the pain point was brutal: salted beef tasted like leather soaked in seawater.",
            "You couldn't preserve fresh milk, crisp fruit, or delicate herbs.",
            "And in hot climates, even a deep cellar turned warm by July.",
            "If you wanted real, refreshing ice in the blazing heat of summer... you needed a way to trap winter itself.",
        ],
        "02_Act2": [
            "Enter ancient Persia—where engineers pulled off something that still feels like magic.",
            "As far back as 400 BCE, Persian cooling technology mastered the art of making and storing ice in the scorching desert,",
            "evolving into towering mud-brick domes called Yakhchals—literally, \"ice pits.\"",
            "How on earth do you freeze water in a desert with zero electricity?",
            "First, builders erected a massive east-west shading wall to shield a shallow pool of water from the brutal daytime sun,",
            "fed by cool underground aqueducts called qanats.",
            "Then came the real physics trick: radiative sky cooling.",
            "On crystal-clear desert nights, heat radiates straight out into the freezing upper atmosphere so rapidly",
            "that shallow water freezes into thin sheets of ice—even when the surrounding air is slightly above freezing.",
            "At dawn, workers harvested those ice sheets and packed them deep beneath a conical dome up to two meters thick at the base,",
            "coated in sarooj—a waterproof insulating mortar blended from clay, sand, lime, ash, and even goat hair or egg whites.",
            "Inside, thousands of cubic meters of ice stayed frozen straight through 40-degree summers—",
            "giving Persian cities chilled drinks and frozen desserts millennia before electricity.",
            "Here was the catch: Yakhchals only worked in bone-dry deserts with freezing nights.",
            "In humid cities like London, New Orleans, or Calcutta, nature refused to cooperate.",
            "If you wanted ice there... you had to ship it from the frozen north.",
        ],
        "03_Act3": [
            "In 1806, a 22-year-old Boston businessman named Frederic Tudor proposed an idea so ridiculous that newspapers openly mocked him:",
            "he wanted to saw up frozen Massachusetts ponds and ship the ice to the Caribbean.",
            "His early voyages were financial disasters.",
            "Half the ice melted into warm bilge water before the ships even docked, landing Tudor in debtors' prison.",
            "Then he discovered a miracle material sitting right outside New England lumber mills for free: sawdust.",
            "Sawdust traps millions of tiny pockets of motionless air—",
            "creating a thermal blanket that slowed melting to a crawl without freezing the ice blocks into one solid lump.",
            "In 1833, Tudor gambled everything on the ultimate stunt.",
            "His ship, the Tuscan, sailed 180 tons of Massachusetts pond ice sixteen thousand miles—",
            "crossing the equator twice—all the way to Calcutta, India.",
            "Four months later, the cargo hold opened in the tropical heat...",
            "and over a hundred tons of New England winter were still rock solid.",
            "Tudor became the \"Ice King,\" launching a massive global ice trade.",
            "Until two ugly flaws broke the system: First, a single mild winter meant an ice shortage.",
            "Second, as 19th-century factories dumped sewage and soot into northern rivers,",
            "people realized they were chilling their drinks with polluted pond water.",
        ],
        "04_Act4": [
            "Meanwhile, inside ordinary homes, Tudor's ice trade had created a new kitchen staple: the icebox.",
            "It wasn't electric—it was literally an insulated wooden cabinet lined with tin or zinc.",
            "You placed a fifty-pound block of ice in the top compartment, and cold air sank down to chill the food below.",
            "Every few days, you hung a cardboard sign in your window telling the local iceman how many pounds you needed,",
            "and he hauled a dripping slab up your stairs with iron tongs.",
            "And every single owner hated the same thing: the drip pan.",
            "Because the ice was constantly melting, a metal tray sat underneath to catch the runoff.",
            "Forget to empty it for one day, and you woke up to a stinky, flooded kitchen floor.",
            "Worse, as the ice shrank, the temperature climbed—turning your icebox into a lukewarm breeding ground for bacteria.",
            "Humanity was desperate to ditch melting ice forever—and make cold directly inside the kitchen.",
        ],
        "05_Act5": [
            "By the 1920s, mechanical electric refrigerators finally arrived—",
            "led by icons like General Electric's 1927 Monitor Top, with its unmistakable round compressor sitting right on the roof.",
            "They worked brilliantly. No iceman. No drip pan.",
            "There was just one terrifying catch: they could kill you.",
            "Early home refrigerators pumped volatile, poisonous gases through their coils—",
            "ammonia, sulfur dioxide, and odorless methyl chloride.",
            "If a seal cracked or a pipe corroded in the middle of the night, toxic gas silently filled the house.",
            "During the 1920s, refrigerator leaks sent families to hospitals—and even killed people in their sleep.",
            "Terrified of losing the market, engineers raced to invent a safe refrigerant.",
            "In 1928, chemist Thomas Midgley, Jr. and his team synthesized a brand-new family of chemicals called CFCs—sold under the name Freon.",
            "To prove it was harmless, Midgley walked onstage in 1930, inhaled a deep lungful of Freon, and blew out a burning candle.",
            "The crowd erupted. Freon was non-toxic, non-flammable, and dirt cheap.",
            "Overnight, the deadly leaks vanished—and the electric refrigerator conquered the planet.",
            "Until scientists noticed a hidden catastrophe forty years later. Freon was too stable.",
            "Whenever an old fridge was scrapped, those indestructible molecules drifted all the way up into the stratosphere—",
            "where harsh sunlight shattered them, releasing chlorine atoms that chewed a massive hole right through Earth's ozone layer.",
            "The miracle that saved our kitchens was quietly stripping away the planet's sunscreen.",
            "In 1987, nations around the world united to sign the Montreal Protocol,",
            "banning CFCs and forcing engineers back to the drawing board one more time.",
        ],
        "06_Act6": [
            "Today, the fridge humming quietly in your kitchen runs on ozone-safe refrigerants—",
            "and its impact goes far beyond cold drinks.",
            "Mastering cold didn't just keep leftovers fresh.",
            "It ended seasonal famines, unlocked global food supply chains, preserved life-saving vaccines,",
            "and made megacities of tens of millions of people physically possible.",
            "All because humans refused to accept that winter had to melt.",
            "So the next time you open that glowing door at midnight for a cold snack...",
            "remember it took desert mud domes, sawdust-packed sailing ships, and a global treaty to save the sky just to keep your milk fresh.",
            "If you love tracing the hidden evolution of everyday things, subscribe—",
            "next time, we're uncovering how humanity first saw its own face, from still puddles and toxic Venetian glass...",
            "to a golden mirror staring 13 billion light-years across the universe.",
        ],
    }
    srt_path = os.path.join(OUT_DIR, "EP02_BeforeRefrigerators_EN.srt")
    idx = 1
    with open(srt_path, "w", encoding="utf-8") as f:
        for act_name, lines in scripts.items():
            start_t = act_starts[act_name]
            act_d = durs[act_name]
            total_chars = sum(len(x) for x in lines)
            cur = start_t
            for line in lines:
                seg_d = act_d * (len(line) / total_chars)
                f.write(f"{idx}\n{fmt_srt_time(cur)} --> {fmt_srt_time(cur + seg_d - 0.05)}\n{line}\n\n")
                cur += seg_d
                idx += 1
    print("==> SRT DONE:", srt_path)


if __name__ == "__main__":
    act_starts, durs = build_long_form()
    build_srt(act_starts, durs)
    build_shorts_with_subs()
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("ALL EP02 DONE! Outputs in:", OUT_DIR)
