#!/usr/bin/env python3
"""
EP05 Automated Video Assembly Pipeline (Python + FFmpeg + Swift Subtitles)
- Builds 1080p 24fps YouTube long-form video (EP05_Skyscrapers_EN_1080p.mp4, ~7:05)
- Builds YouTube-ready English SRT subtitles (EP05_Skyscrapers_EN.srt)
- Builds 55s 1080x1920 YouTube Shorts with burned-in editorial hard subtitles (EP05_Shorts_EN_1080x1920_SUB.mp4)
- Applies QA trim on S08 (0.0-1.8s + clean 2K still); all other 9 Veo clips verified 100% clean full-length!
"""

import os
import json
import subprocess
import shutil

BASE = "/Users/hectorhe/万物进化/005-摩天大楼-英文"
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
        vo_filter = f"[1:a]aresample=48000,aformat=channel_layouts=stereo,adelay={voice_delay_ms}|{voice_delay_ms},apad,volume=1.10[vo]"
    else:
        vo_filter = "[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,volume=1.10[vo]"
    fc = (
        f"[0:a]aresample=48000,aformat=channel_layouts=stereo,apad[sfx];"
        f"{vo_filter};"
        f"[vo][sfx]amix=inputs=2:duration=shortest:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]"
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
    print("==> Building EP05 Long-Form 1080p Video...")
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    act_audios = [
        ("00_Hook", os.path.join(AUD_DIR, "00_Hook.mp3")),
        ("01_Act1", os.path.join(AUD_DIR, "01_Act1_MasonryLimit.mp3")),
        ("02_Act2", os.path.join(AUD_DIR, "02_Act2_OtisElevator.mp3")),
        ("03_Act3", os.path.join(AUD_DIR, "03_Act3_SteelSkeleton.mp3")),
        ("04_Act4", os.path.join(AUD_DIR, "04_Act4_WindAndBurj.mp3")),
        ("05_Act5", os.path.join(AUD_DIR, "05_Act5_VerticalCities.mp3")),
        ("06_Act6", os.path.join(AUD_DIR, "06_Act6_ModernWorld.mp3")),
    ]
    durs = {name: get_duration(path) for name, path in act_audios}
    print("Audio durations:", {k: round(v, 2) for k, v in durs.items()})

    act_outputs = []
    act_starts = {}
    cursor = 0.0

    # --- ACT 00: HOOK (54.00s + 0.8s pre-roll + 0.6s breath = 55.40s) ---
    PRE_ROLL = 0.8
    d0 = durs["00_Hook"] + PRE_ROLL + 0.6
    act_starts["00_Hook"] = cursor + PRE_ROLL
    c0 = []
    p = os.path.join(WORK_DIR, "a0_01.mp4"); make_video_clip("S01_SkyscraperCloudsHook.mp4", p, 0.0, 7.8, 0.22); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_02.mp4"); make_ken_burns("S02_GravityCeilingSplit.jpg", 12.0, p, "zoom_in"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_03.mp4"); make_video_clip("S09_BessemerSteelFurnace.mp4", p, 0.0, 7.8, 0.22); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_04.mp4"); make_video_clip("S07_OtisAxeStunt.mp4", p, 0.0, 7.8, 0.22); c0.append(p)
    rem = d0 - (7.8 + 12.0 + 7.8 + 7.8)
    p = os.path.join(WORK_DIR, "a0_05.mp4"); make_ken_burns("S16_HousingPanorama.jpg", rem, p, "pan_right"); c0.append(p)
    v0 = os.path.join(WORK_DIR, "act0_vis.mp4"); concat_clips(c0, v0, 0.20, 0.25)
    o0 = os.path.join(WORK_DIR, "act0_final.mp4"); mix_voiceover(v0, act_audios[0][1], o0, voice_delay_ms=int(PRE_ROLL * 1000))
    act_outputs.append(o0); cursor += get_duration(o0); print("  Done 00_Hook")

    # --- ACT 01: CAVES TO 6-FOOT MONADNOCK BRICK WALLS (70.40s + 0.7s = 71.10s) ---
    act_starts["01_Act1"] = cursor; d1 = durs["01_Act1"] + 0.7
    c1 = []
    p = os.path.join(WORK_DIR, "a1_01.mp4"); make_ken_burns("S03_IceAgeCaveFire.jpg", 11.0, p, "zoom_in"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_02.mp4"); make_ken_burns("S19_MammothBoneTent.jpg", 10.0, p, "pan_right"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_03.mp4"); make_ken_burns("S04_RomanInsulaeStreet.jpg", 13.0, p, "zoom_in"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_04.mp4"); make_ken_burns("S05_MonadnockThickWall.jpg", 14.0, p, "zoom_in"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_05.mp4"); make_video_clip("S05_MonadnockThickWall.mp4", p, 0.0, 7.8, 0.20); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_06.mp4"); make_ken_burns("S05_MonadnockThickWall.jpg", d1 - 55.8, p, "zoom_out"); c1.append(p)
    v1 = os.path.join(WORK_DIR, "act1_vis.mp4"); concat_clips(c1, v1, 0.25, 0.25)
    o1 = os.path.join(WORK_DIR, "act1_final.mp4"); mix_voiceover(v1, act_audios[1][1], o1)
    act_outputs.append(o1); cursor += get_duration(o1); print("  Done 01_Act1")

    # --- ACT 02: 1854 ELISHA OTIS SAFETY ELEVATOR (85.12s + 0.7s = 85.82s) ---
    act_starts["02_Act2"] = cursor; d2 = durs["02_Act2"] + 0.7
    c2 = []
    p = os.path.join(WORK_DIR, "a2_01.mp4"); make_ken_burns("S06_ExhaustedStairs.jpg", 15.0, p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_02.mp4"); make_ken_burns("S06_ExhaustedStairs.jpg", 12.0, p, "zoom_out"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_03.mp4"); make_ken_burns("S07_OtisAxeStunt.jpg", 13.0, p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_04.mp4"); make_video_clip("S07_OtisAxeStunt.mp4", p, 0.0, 7.8, 0.26); c2.append(p)
    # S08 FIXED: 0.0-1.8s rope snap + spotless 2K still Ken Burns (cuts 2.8s spring morph)
    p = os.path.join(WORK_DIR, "a2_05.mp4"); make_video_clip("S08_OtisRatchetBrake.mp4", p, 0.0, 1.8, 0.24); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_06.mp4"); make_ken_burns("S08_OtisRatchetBrake.jpg", 16.0, p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_07.mp4"); make_ken_burns("S20_PenthouseInversion.jpg", d2 - 65.6, p, "zoom_in"); c2.append(p)
    v2 = os.path.join(WORK_DIR, "act2_vis.mp4"); concat_clips(c2, v2, 0.25, 0.25)
    o2 = os.path.join(WORK_DIR, "act2_final.mp4"); mix_voiceover(v2, act_audios[2][1], o2)
    act_outputs.append(o2); cursor += get_duration(o2); print("  Done 02_Act2")

    # --- ACT 03: 1856 BESSEMER STEEL & 1885 HOME INSURANCE SKELETON (76.16s + 0.7s = 76.86s) ---
    act_starts["03_Act3"] = cursor; d3 = durs["03_Act3"] + 0.7
    c3 = []
    p = os.path.join(WORK_DIR, "a3_01.mp4"); make_ken_burns("S09_BessemerSteelFurnace.jpg", 11.0, p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_02.mp4"); make_video_clip("S09_BessemerSteelFurnace.mp4", p, 0.0, 7.8, 0.24); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_03.mp4"); make_ken_burns("S21_ChicagoRebuilding.jpg", 14.0, p, "pan_right"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_04.mp4"); make_ken_burns("S10_HomeInsuranceSkeleton.jpg", 12.0, p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_05.mp4"); make_video_clip("S10_HomeInsuranceSkeleton.mp4", p, 0.0, 7.8, 0.22); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_06.mp4"); make_ken_burns("S11_BrickVsSteelCutaway.jpg", d3 - 52.6, p, "zoom_in"); c3.append(p)
    v3 = os.path.join(WORK_DIR, "act3_vis.mp4"); concat_clips(c3, v3, 0.25, 0.25)
    o3 = os.path.join(WORK_DIR, "act3_final.mp4"); mix_voiceover(v3, act_audios[3][1], o3)
    act_outputs.append(o3); cursor += get_duration(o3); print("  Done 03_Act3")

    # --- ACT 04: ART DECO, WIND DAMPERS & 828M BURJ KHALIFA (63.44s + 0.7s = 64.14s) ---
    act_starts["04_Act4"] = cursor; d4 = durs["04_Act4"] + 0.7
    c4 = []
    p = os.path.join(WORK_DIR, "a4_01.mp4"); make_video_clip("S12_ArtDecoIronworkers.mp4", p, 0.0, 7.8, 0.22); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_02.mp4"); make_ken_burns("S12_ArtDecoIronworkers.jpg", 9.0, p, "zoom_out"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_03.mp4"); make_video_clip("S13_WindDamperPendulum.mp4", p, 0.0, 7.8, 0.22); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_04.mp4"); make_ken_burns("S13_WindDamperPendulum.jpg", 12.0, p, "zoom_in"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_05.mp4"); make_video_clip("S14_BurjKhalifaClouds.mp4", p, 0.0, 7.8, 0.22); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_06.mp4"); make_ken_burns("S22_HighSpeedElevator.jpg", d4 - 44.4, p, "zoom_in"); c4.append(p)
    v4 = os.path.join(WORK_DIR, "act4_vis.mp4"); concat_clips(c4, v4, 0.25, 0.25)
    o4 = os.path.join(WORK_DIR, "act4_final.mp4"); mix_voiceover(v4, act_audios[4][1], o4)
    act_outputs.append(o4); cursor += get_duration(o4); print("  Done 04_Act4")

    # --- ACT 05: ELEVATOR CABLE LIMIT (500M->1KM) & VERTICAL CITIES (86.64s + 0.7s = 87.34s) ---
    act_starts["05_Act5"] = cursor; d5 = durs["05_Act5"] + 0.7
    c5 = []
    p = os.path.join(WORK_DIR, "a5_01.mp4"); make_ken_burns("S22_HighSpeedElevator.jpg", 16.0, p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_02.mp4"); make_ken_burns("S14_BurjKhalifaClouds.jpg", 15.0, p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_03.mp4"); make_ken_burns("S22_HighSpeedElevator.jpg", 15.0, p, "zoom_out"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_04.mp4"); make_ken_burns("S15_VerticalGreenCity.jpg", 18.0, p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_05.mp4"); make_ken_burns("S16_HousingPanorama.jpg", d5 - 64.0, p, "pan_right"); c5.append(p)
    v5 = os.path.join(WORK_DIR, "act5_vis.mp4"); concat_clips(c5, v5, 0.25, 0.25)
    o5 = os.path.join(WORK_DIR, "act5_final.mp4"); mix_voiceover(v5, act_audios[5][1], o5)
    act_outputs.append(o5); cursor += get_duration(o5); print("  Done 05_Act5")

    # --- ACT 06: LOOKING UP + EP06 EYEGLASSES TEASER (59.44s + 2.5s outro hold = 61.94s) ---
    act_starts["06_Act6"] = cursor; d6 = durs["06_Act6"] + 2.5
    c6 = []
    p = os.path.join(WORK_DIR, "a6_01.mp4"); make_ken_burns("S16_HousingPanorama.jpg", 14.0, p, "pan_left"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_02.mp4"); make_video_clip("S17_PenthouseSunsetView.mp4", p, 0.0, 7.8, 0.22); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_03.mp4"); make_ken_burns("S17_PenthouseSunsetView.jpg", 16.0, p, "zoom_out"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_04.mp4"); make_ken_burns("S18_EP06GlassesTeaser.jpg", d6 - 37.8, p, "zoom_in"); c6.append(p)
    v6 = os.path.join(WORK_DIR, "act6_vis.mp4"); concat_clips(c6, v6, 0.25, 0.65)
    o6 = os.path.join(WORK_DIR, "act6_final.mp4"); mix_voiceover(v6, act_audios[6][1], o6)
    act_outputs.append(o6); cursor += get_duration(o6); print("  Done 06_Act6")

    final_mp4 = os.path.join(OUT_DIR, "EP05_Skyscrapers_EN_1080p.mp4")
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
    print("==> Building 55s 9:16 YouTube Shorts + Burned-in Subtitles...")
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
    # 0-7.0s: Hook skyscrapers clouds
    p = os.path.join(WORK_DIR, "sh_01.mp4"); v_clip("S01_SkyscraperCloudsHook.mp4", p, 0.0, 7.0, 0.20); sc.append(p)
    # 7.0-14.8s: Monadnock 6-foot thick brick walls
    p = os.path.join(WORK_DIR, "sh_02.mp4"); v_clip("S05_MonadnockThickWall.mp4", p, 0.0, 7.8, 0.20); sc.append(p)
    # 14.8-20.8s: Exhausted 6-story stairs
    p = os.path.join(WORK_DIR, "sh_03.mp4"); i_clip("S06_ExhaustedStairs.jpg", p, 6.0); sc.append(p)
    # 20.8-28.6s: 1854 Otis axe stunt!
    p = os.path.join(WORK_DIR, "sh_04.mp4"); v_clip("S07_OtisAxeStunt.mp4", p, 0.0, 7.8, 0.24); sc.append(p)
    # 28.6-34.6s: Otis ratchet safety brake still
    p = os.path.join(WORK_DIR, "sh_05.mp4"); i_clip("S08_OtisRatchetBrake.jpg", p, 6.0); sc.append(p)
    # 34.6-41.6s: 1856 Bessemer steel converter
    p = os.path.join(WORK_DIR, "sh_06.mp4"); v_clip("S09_BessemerSteelFurnace.mp4", p, 0.0, 7.0, 0.22); sc.append(p)
    # 41.6-48.6s: 1885 Steel skeleton
    p = os.path.join(WORK_DIR, "sh_07.mp4"); v_clip("S10_HomeInsuranceSkeleton.mp4", p, 0.0, 7.0, 0.20); sc.append(p)
    used = 7.0 + 7.8 + 6.0 + 7.8 + 6.0 + 7.0 + 7.0
    rem = max(2.0, s_dur - used)
    # 48.6-54.7s: Burj Khalifa clouds!
    p = os.path.join(WORK_DIR, "sh_08.mp4"); v_clip("S14_BurjKhalifaClouds.mp4", p, 0.0, min(7.8, rem), 0.20); sc.append(p)

    vis_s = os.path.join(WORK_DIR, "shorts_vis.mp4")
    concat_clips(sc, vis_s, fade_in=0.10, fade_out=0.25)
    clean_s = os.path.join(OUT_DIR, "EP05_Shorts_EN_1080x1920.mp4")
    mix_voiceover(vis_s, shorts_audio, clean_s)

    sub_dir = os.path.join(WORK_DIR, "shorts_subs")
    os.makedirs(sub_dir, exist_ok=True)
    swift_src = os.path.join(WORK_DIR, "ep05_subs.swift")
    sub_lines = [
        ("For 5,000 years, humans could barely\nbuild higher than six stories—", False),
        ("until two wild 1850s\ninventions collided.", True),
        ("First, brick walls hit a brutal limit:", False),
        ("Chicago's 16-story Monadnock needed\n6-foot-thick brick walls on floor one.", True),
        ("Second, nobody wanted to climb stairs—", False),
        ("and early elevators plunged\nif a rope snapped.", True),
        ("Then in 1854, Elisha Otis stood\non a suspended elevator in New York", False),
        ("and ordered his assistant\nto cut the rope with an axe.", True),
        ("His spring safety brake caught in inches—", True),
        ("inventing the passenger elevator\nand the luxury penthouse overnight.", False),
        ("Two years later, cheap Bessemer steel\nunlocked internal steel skeletons—", False),
        ("launching us to 828-meter\ncloud-piercing towers.", True),
        ("Tap below for the full evolution.", True),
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
let font = NSFont(name: "HelveticaNeue-CondensedBlack", size: 62) ?? NSFont.boldSystemFont(ofSize: 58)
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
''')
    run(["swiftc", swift_src, "-o", "/tmp/ep05_subs"])
    run(["/tmp/ep05_subs"])

    out_sub = os.path.join(OUT_DIR, "EP05_Shorts_EN_1080x1920_SUB.mp4")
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
    print("==> Building EP05 YouTube SRT Subtitles...")
    scripts = {
        "00_Hook": [
            "Look up in any modern city, and you'll see towers of glass and steel punching straight through the clouds—without a second thought.",
            "Yet for five thousand years of civilization, humans could barely build higher than five or six stories.",
            "Not because we lacked imagination... but because gravity and exhaustion trapped us near the ground.",
            "Which raises a wild engineering question: How did humanity climb out of caves and mud huts—",
            "and why couldn't skyscrapers exist until two completely different inventions collided in the 1850s?",
            "One was a fiery blast of air that turned brittle iron into cheap steel.",
            "The other was a fearless inventor who stood on a suspended platform in front of a terrified New York crowd—",
            "and ordered his assistant to cut the rope with an axe.",
            "Just like every great breakthrough, each leap upward was forced into existence by the fatal flaw of the one before it.",
        ],
        "01_Act1": [
            "Our very first homes weren't built at all—they were caves. Safe from storms and predators, until you had to follow migrating herds across open plains.",
            "So early humans built portable tents of mammoth bone and animal hide.",
            "Once farming let us settle down, we stacked sun-dried mud bricks, timber, and later carved stone and Roman concrete—",
            "creating the world's first apartment blocks, rising four or five stories tall.",
            "And right there, human cities hit a brutal ceiling. For millennia, almost every building worked the exact same way: load-bearing walls.",
            "The outer brick or stone walls carried the entire weight of the roof and every floor above.",
            "Want to build higher? You had to make the bottom walls thicker and thicker so the building wouldn't crush itself.",
            "By 1891, Chicago's Monadnock Building pushed brick to its absolute physical limit.",
            "To reach just 16 stories, its ground-floor brick walls had to be nearly six feet thick—eating up priceless street-level space and turning windows into narrow fortress slits.",
            "Build much higher with brick, and the ground floor would literally become a solid block of stone with no room left inside.",
        ],
        "02_Act2": [
            "Even if architects had figured out how to build a twenty-story tower in 1850, nobody would have rented the upper floors.",
            "Before elevators, climbing six flights of stairs in heavy boots with groceries and coal was misery.",
            "In 19th-century cities, the wealthiest families lived on the second floor—while the top floors were the cheapest, most undesirable garrets in town.",
            "Steam hoists already existed for lifting heavy warehouse freight, but people were terrified to ride them. If a rope snapped, the platform plummeted straight to the basement.",
            "Then came May 1854, at the New York World's Fair inside the Crystal Palace.",
            "An inventor named Elisha Graves Otis rode an open elevator platform high above a packed crowd.",
            "Then, to everyone's horror, he shouted for his assistant to cut the single hoisting rope with an axe.",
            "The rope snapped. The crowd gasped. The platform dropped... just a couple of inches—and locked dead in midair.",
            "The secret was brilliantly simple: a stiff wagon spring held two iron teeth away from notched rails as long as the rope pulled tight.",
            "The instant the rope broke, the spring snapped outward, jamming the teeth into the rails.",
            "Otis tipped his hat and calmly declared: \"All safe, gentlemen, all safe!\"",
            "Overnight, Otis flipped real estate upside down—turning the dreaded top floor into the luxury penthouse.",
        ],
        "03_Act3": [
            "Now humanity could ride up to the sky safely—we just needed a way to build up there without six-foot-thick walls.",
            "Just two years after Otis's stunt, in 1856, British inventor Henry Bessemer patented a revolutionary furnace that blasted cold air straight through molten pig iron—",
            "burning away impurities in minutes and mass-producing strong, flexible, affordable steel for the first time in history.",
            "Steel was a structural miracle: far lighter than stone, yet absurdly strong under both crushing weight and fierce wind.",
            "Then in 1885, in rapidly rebuilding Chicago, architect William Le Baron Jenney put all the pieces together in the ten-story Home Insurance Building—",
            "widely celebrated as the world's first modern metal-frame skyscraper.",
            "Instead of making thick outer walls hold up the building, Jenney built an internal iron-and-steel skeleton—like a giant birdcage—to carry the entire weight.",
            "The outer brick and stone became nothing more than a thin \"curtain wall\" hung onto the frame just to keep out rain and wind.",
            "Suddenly, ground-floor walls shrank from six feet thick to a few inches. Giant glass windows flooded offices with daylight. Gravity's ancient ceiling was shattered.",
        ],
        "04_Act4": [
            "Once steel skeletons and safety elevators joined forces, cities erupted vertically.",
            "By the 1930s, Manhattan's steel frames soared past a hundred stories—from the gleaming Art Deco spire of the Chrysler Building to the Empire State Building.",
            "Yet climbing higher unlocked a brand-new enemy: the wind.",
            "Half a kilometer above the ground, howling gusts slam into a tower like invisible ocean waves—making tall steel frames sway enough to give office workers motion sickness.",
            "Engineers fought back with sculpted aerodynamics, deep concrete-and-steel cores, and massive hundred-ton pendulum dampers suspended near the top of supertall towers to cancel out the sway.",
            "That evolution reached its breathtaking peak in 2010 with Dubai's Burj Khalifa—soaring 828 meters, more than half a mile straight into the sky,",
            "stabilized by a stepped Y-shaped buttressed core that confuses swirling winds, and served by double-deck elevators rocketing upward at ten meters every second.",
        ],
        "05_Act5": [
            "Yet even in the twenty-first century, gravity had one last sneaky trap waiting for us—inside the elevator shaft itself.",
            "Traditional braided steel elevator cables are tremendously strong, but they are also brutally heavy.",
            "Once a single elevator shaft stretches past roughly 500 meters—about sixteen hundred feet—",
            "a steel cable becomes so massive that it spends almost all of its strength just holding up its own dead weight.",
            "That's why passengers in megatall towers have long been forced to step out halfway up at a mid-air \"sky lobby\" and transfer to a second elevator.",
            "To shatter even that barrier, modern engineers replaced round steel ropes with flat ribbons of ultra-light carbon fiber—",
            "up to eighty to ninety percent lighter than steel, doubling a single continuous elevator ride to a full kilometer while cutting the sway caused by fierce high-altitude storms.",
            "And that relentless vertical engineering didn't just reshape city skylines—it rewired how humanity shares the planet.",
            "By stacking millions of homes, offices, sky gardens, and transit hubs vertically onto tiny footprints of land,",
            "high-rise cities allowed modern civilization to flourish without paving over every forest and farm around them.",
            "All because two completely separate problems—how to carry crushing weight, and how to lift humans without falling—",
            "found their answers within twenty-four months of each other in the 1850s.",
        ],
        "06_Act6": [
            "Think about how far we've climbed.",
            "For thousands of years, human shelter meant huddling inside stone caves, stacking sun-dried mud bricks,",
            "and accepting that six stories of stairs was the natural limit of the world.",
            "Today, entire vertical neighborhoods float half a mile above the ground—",
            "held up by slender steel bones, steadied by hundred-ton pendulums, and linked to the earth by carbon-fiber ribbons.",
            "So the next time you step into an elevator, press floor forty, and feel that effortless silent glide upward...",
            "remember it took five thousand years of crushing brick walls, a roaring steel furnace, and a brave inventor cutting his own rope just to let us live in the sky.",
            "If you love tracing the hidden evolution of everyday things, subscribe—",
            "next time, we're looking right in front of our eyes, to uncover how billions of blurry-eyed humans survived before eyeglasses existed...",
            "from medieval crystal \"reading stones\" to Benjamin Franklin slicing two lenses in half.",
        ],
    }
    srt_path = os.path.join(OUT_DIR, "EP05_Skyscrapers_EN.srt")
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
    print("ACT_STARTS_JSON:", json.dumps({k: round(v, 2) for k, v in act_starts.items()}))
    build_srt(act_starts, durs)
    if not os.path.exists(os.path.join(OUT_DIR, "EP05_Shorts_EN_1080x1920_SUB.mp4")):
        build_shorts_with_subs()
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("ALL EP05 DONE! Outputs in:", OUT_DIR)
