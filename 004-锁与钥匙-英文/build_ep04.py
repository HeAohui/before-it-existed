#!/usr/bin/env python3
"""
EP04 Automated Video Assembly Pipeline (Python + FFmpeg + Swift Subtitles)
- Builds 1080p 24fps YouTube long-form video (EP04_BeforeKeys_EN_1080p.mp4, ~8:15)
- Builds YouTube-ready English SRT subtitles (EP04_BeforeKeys_EN.srt)
- Builds 57s 1080x1920 YouTube Shorts with burned-in editorial hard subtitles (EP04_Shorts_EN_1080x1920_SUB.mp4)
- Applies all QA-logged glitch trims (S01, S04, S06, S09; skips buggy S13 video in favor of clean S13 still + S01 pin cutaway).
"""

import os
import json
import subprocess
import shutil

BASE = "/Users/hectorhe/万物进化/004-锁与钥匙-英文"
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


def mix_voiceover(visual_sfx_mp4, voice_mp3, out_path, voice_delay_ms=0, atempo=1.0):
    v_dur = get_duration(visual_sfx_mp4)
    tempo_f = f"atempo={atempo:.4f}," if abs(atempo - 1.0) > 0.001 else ""
    if voice_delay_ms > 0:
        vo_filter = f"[1:a]{tempo_f}aresample=48000,aformat=channel_layouts=stereo,adelay={voice_delay_ms}|{voice_delay_ms},apad,volume=1.10[vo]"
    else:
        vo_filter = f"[1:a]{tempo_f}aresample=48000,aformat=channel_layouts=stereo,apad,volume=1.10[vo]"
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
    print("==> Building EP04 Long-Form 1080p Video...")
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    act_audios = [
        ("00_Hook", os.path.join(AUD_DIR, "00_Hook.mp3")),
        ("01_Act1", os.path.join(AUD_DIR, "01_Act1_EgyptianLock.mp3")),
        ("02_Act2", os.path.join(AUD_DIR, "02_Act2_RomanWarded.mp3")),
        ("03_Act3", os.path.join(AUD_DIR, "03_Act3_BramahHobbs.mp3")),
        ("04_Act4", os.path.join(AUD_DIR, "04_Act4_YaleCylinder.mp3")),
        ("05_Act5", os.path.join(AUD_DIR, "05_Act5_ModernSmart.mp3")),
        ("06_Act6", os.path.join(AUD_DIR, "06_Act6_ModernWorld.mp3")),
    ]
    durs = {name: get_duration(path) for name, path in act_audios}
    print("Audio durations:", {k: round(v, 2) for k, v in durs.items()})

    act_outputs = []
    act_starts = {}
    cursor = 0.0

    # --- ACT 00: HOOK (55.84s + 0.8s pre-roll + 0.6s breath = 57.24s) ---
    PRE_ROLL = 0.8
    d0 = durs["00_Hook"] + PRE_ROLL + 0.6
    act_starts["00_Hook"] = cursor + PRE_ROLL
    c0 = []
    # S01 FIXED: 0.0-5.2s ONLY (cuts 7.0s key poke-out)
    p = os.path.join(WORK_DIR, "a0_01.mp4"); make_video_clip("S01_ModernBrassKeyHook.mp4", p, 0.0, 5.2, 0.28); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_02.mp4"); make_ken_burns("S02_BurglarVsInventor.jpg", 11.0, p, "zoom_in"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_03.mp4"); make_ken_burns("S05_ToothbrushKeyShoulder.jpg", 10.0, p, "pan_right"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_04.mp4"); make_video_clip("S08_SkeletonKeyBypass.mp4", p, 0.0, 7.8, 0.20); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_05.mp4"); make_video_clip("S11_HobbsCrystalPalace.mp4", p, 0.0, 7.8, 0.20); c0.append(p)
    rem = d0 - (5.2 + 11.0 + 10.0 + 7.8 + 7.8)
    p = os.path.join(WORK_DIR, "a0_06.mp4"); make_ken_burns("S17_LockEvolutionPanorama.jpg", rem, p, "pan_right"); c0.append(p)
    v0 = os.path.join(WORK_DIR, "act0_vis.mp4"); concat_clips(c0, v0, 0.20, 0.25)
    o0 = os.path.join(WORK_DIR, "act0_final.mp4"); mix_voiceover(v0, act_audios[0][1], o0, voice_delay_ms=int(PRE_ROLL * 1000))
    act_outputs.append(o0); cursor += get_duration(o0); print("  Done 00_Hook")

    # --- ACT 01: KNOTS & EGYPTIAN WOODEN PIN LOCK (85.60s + 0.6s = 86.20s) ---
    act_starts["01_Act1"] = cursor; d1 = durs["01_Act1"] + 0.6
    c1 = []
    p = os.path.join(WORK_DIR, "a1_01.mp4"); make_ken_burns("S03_RopeKnotKnife.jpg", 9.0, p, "zoom_in"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_02.mp4"); make_video_clip("S03_RopeKnotKnife.mp4", p, 0.0, 7.5, 0.24); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_03.mp4"); make_ken_burns("S04_EgyptianWoodenLock.jpg", 18.0, p, "zoom_in"); c1.append(p)
    # S04 FIXED: 0.0-2.2s ONLY (cuts 2.8s handle morph)
    p = os.path.join(WORK_DIR, "a1_04.mp4"); make_video_clip("S04_EgyptianWoodenLock.mp4", p, 0.0, 2.2, 0.24); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_05.mp4"); make_ken_burns("S04_EgyptianWoodenLock.jpg", 15.0, p, "zoom_out"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_06.mp4"); make_ken_burns("S05_ToothbrushKeyShoulder.jpg", 17.0, p, "pan_right"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_07.mp4"); make_ken_burns("S20_WoodRotAxeFlaw.jpg", d1 - 68.7, p, "zoom_in"); c1.append(p)
    v1 = os.path.join(WORK_DIR, "act1_vis.mp4"); concat_clips(c1, v1, 0.25, 0.25)
    o1 = os.path.join(WORK_DIR, "act1_final.mp4"); mix_voiceover(v1, act_audios[1][1], o1)
    act_outputs.append(o1); cursor += get_duration(o1); print("  Done 01_Act1")

    # --- ACT 02: ROMAN RING KEYS & SKELETON KEY DISASTER (73.12s + 0.6s = 73.72s) ---
    act_starts["02_Act2"] = cursor; d2 = durs["02_Act2"] + 0.6
    c2 = []
    p = os.path.join(WORK_DIR, "a2_01.mp4"); make_ken_burns("S06_RomanRingKey.jpg", 12.0, p, "zoom_in"); c2.append(p)
    # S06 FIXED: 3.0-7.8s ONLY (cuts 1.8s extra hand glitch)
    p = os.path.join(WORK_DIR, "a2_02.mp4"); make_video_clip("S06_RomanRingKey.mp4", p, 3.0, 7.8, 0.22); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_03.mp4"); make_ken_burns("S07_MedievalWardedCutaway.jpg", 16.0, p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_04.mp4"); make_ken_burns("S07_MedievalWardedCutaway.jpg", 13.0, p, "zoom_out"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_05.mp4"); make_video_clip("S08_SkeletonKeyBypass.mp4", p, 0.0, 7.8, 0.24); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_06.mp4"); make_ken_burns("S08_SkeletonKeyBypass.jpg", d2 - 53.6, p, "zoom_in"); c2.append(p)
    v2 = os.path.join(WORK_DIR, "act2_vis.mp4"); concat_clips(c2, v2, 0.25, 0.25)
    o2 = os.path.join(WORK_DIR, "act2_final.mp4"); mix_voiceover(v2, act_audios[2][1], o2)
    act_outputs.append(o2); cursor += get_duration(o2); print("  Done 02_Act2")

    # --- ACT 03: BARRON, BRAMAH 67-YEAR CHALLENGE & HOBBS 1851 (101.60s + 0.6s = 102.20s) ---
    act_starts["03_Act3"] = cursor; d3 = durs["03_Act3"] + 0.6
    c3 = []
    p = os.path.join(WORK_DIR, "a3_01.mp4"); make_ken_burns("S21_IndustrialBankVaults.jpg", 11.0, p, "pan_right"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_02.mp4"); make_ken_burns("S09_BarronLeverLock.jpg", 15.0, p, "zoom_in"); c3.append(p)
    # S09 FIXED: 0.0-2.2s ONLY (cuts 2.8s lever stack / 7.0s bolt shoot-out)
    p = os.path.join(WORK_DIR, "a3_03.mp4"); make_video_clip("S09_BarronLeverLock.mp4", p, 0.0, 2.2, 0.24); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_04.mp4"); make_ken_burns("S10_BramahWindowChallenge.jpg", 18.0, p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_05.mp4"); make_ken_burns("S10_BramahWindowChallenge.jpg", 15.0, p, "pan_left"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_06.mp4"); make_ken_burns("S11_HobbsCrystalPalace.jpg", 14.0, p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_07.mp4"); make_video_clip("S11_HobbsCrystalPalace.mp4", p, 0.0, 7.8, 0.22); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_08.mp4"); make_ken_burns("S02_BurglarVsInventor.jpg", d3 - 83.0, p, "zoom_out"); c3.append(p)
    v3 = os.path.join(WORK_DIR, "act3_vis.mp4"); concat_clips(c3, v3, 0.25, 0.25)
    o3 = os.path.join(WORK_DIR, "act3_final.mp4"); mix_voiceover(v3, act_audios[3][1], o3)
    act_outputs.append(o3); cursor += get_duration(o3); print("  Done 03_Act3")

    # --- ACT 04: 1848-1865 LINUS YALE SR. & JR. (77.28s + 0.6s = 77.88s) ---
    act_starts["04_Act4"] = cursor; d4 = durs["04_Act4"] + 0.6
    c4 = []
    p = os.path.join(WORK_DIR, "a4_01.mp4"); make_ken_burns("S12_YalePainterStudio.jpg", 16.0, p, "zoom_in"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_02.mp4"); make_ken_burns("S12_YalePainterStudio.jpg", 14.0, p, "pan_right"); c4.append(p)
    # Use spotless 2K S13 still + clean S01 pin-cylinder animation (skipping buggy S13 video)
    p = os.path.join(WORK_DIR, "a4_03.mp4"); make_ken_burns("S13_YaleCylinderCutaway.jpg", 16.0, p, "zoom_in"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_04.mp4"); make_video_clip("S01_ModernBrassKeyHook.mp4", p, 0.0, 5.2, 0.24); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_05.mp4"); make_ken_burns("S13_YaleCylinderCutaway.jpg", 11.0, p, "zoom_out"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_06.mp4"); make_ken_burns("S14_PocketKeyEveryday.jpg", d4 - 62.2, p, "zoom_in"); c4.append(p)
    v4 = os.path.join(WORK_DIR, "act4_vis.mp4"); concat_clips(c4, v4, 0.25, 0.25)
    o4 = os.path.join(WORK_DIR, "act4_final.mp4"); mix_voiceover(v4, act_audios[4][1], o4)
    act_outputs.append(o4); cursor += get_duration(o4); print("  Done 04_Act4")

    # --- ACT 05: VAULT DIALS & SMART LOCKS (43.20s + 0.6s = 43.80s) ---
    act_starts["05_Act5"] = cursor; d5 = durs["05_Act5"] + 0.6
    c5 = []
    p = os.path.join(WORK_DIR, "a5_01.mp4"); make_video_clip("S15_BankVaultDial.mp4", p, 0.0, 7.8, 0.22); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_02.mp4"); make_ken_burns("S15_BankVaultDial.jpg", 8.0, p, "zoom_out"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_03.mp4"); make_video_clip("S16_SmartLockBiometric.mp4", p, 0.0, 7.5, 0.22); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_04.mp4"); make_ken_burns("S22_CryptoPatternLock.jpg", d5 - 23.3, p, "zoom_in"); c5.append(p)
    v5 = os.path.join(WORK_DIR, "act5_vis.mp4"); concat_clips(c5, v5, 0.25, 0.25)
    o5 = os.path.join(WORK_DIR, "act5_final.mp4"); mix_voiceover(v5, act_audios[5][1], o5)
    act_outputs.append(o5); cursor += get_duration(o5); print("  Done 05_Act5")

    # --- ACT 06: UNBROKEN CHAIN + EP05 SKYSCRAPER TEASER (51.28s + 2.5s outro hold = 53.78s) ---
    act_starts["06_Act6"] = cursor; d6 = durs["06_Act6"] + 2.5
    c6 = []
    p = os.path.join(WORK_DIR, "a6_01.mp4"); make_ken_burns("S17_LockEvolutionPanorama.jpg", 16.0, p, "pan_right"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_02.mp4"); make_ken_burns("S18_EveningHomeSafe.jpg", 16.0, p, "zoom_in"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_03.mp4"); make_ken_burns("S19_EP05OtisElevatorTeaser.jpg", d6 - 32.0, p, "zoom_in"); c6.append(p)
    v6 = os.path.join(WORK_DIR, "act6_vis.mp4"); concat_clips(c6, v6, 0.25, 0.65)
    o6 = os.path.join(WORK_DIR, "act6_final.mp4"); mix_voiceover(v6, act_audios[6][1], o6)
    act_outputs.append(o6); cursor += get_duration(o6); print("  Done 06_Act6")

    final_mp4 = os.path.join(OUT_DIR, "EP04_BeforeKeys_EN_1080p.mp4")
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
    print("==> Building 57s 9:16 YouTube Shorts + Burned-in Subtitles...")
    shorts_audio = os.path.join(AUD_DIR, "Shorts_EN.mp3")
    raw_dur = get_duration(shorts_audio)
    TEMPO = 1.035 if raw_dur > 58.0 else 1.0
    s_dur = raw_dur / TEMPO
    print(f"  Shorts raw={raw_dur:.2f}s -> tempo={TEMPO:.3f} -> target={s_dur:.2f}s (safely <60s!)")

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
    # 0-5.2s: Hook (S01 Brass key cylinder cutaway)
    p = os.path.join(WORK_DIR, "sh_01.mp4"); v_clip("S01_ModernBrassKeyHook.mp4", p, 0.0, 5.2, 0.24); sc.append(p)
    # 5.2-11.2s: Ancient Egyptian wooden lock + giant toothbrush key
    p = os.path.join(WORK_DIR, "sh_02.mp4"); i_clip("S04_EgyptianWoodenLock.jpg", p, 4.0); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_03.mp4"); i_clip("S05_ToothbrushKeyShoulder.jpg", p, 4.0); sc.append(p)
    # 13.2-18.0s: Roman ring key (fixed 3.0-7.8s)
    p = os.path.join(WORK_DIR, "sh_04.mp4"); v_clip("S06_RomanRingKey.mp4", p, 3.0, 7.8, 0.20); sc.append(p)
    # 18.0-25.8s: Skeleton key bypass
    p = os.path.join(WORK_DIR, "sh_05.mp4"); v_clip("S08_SkeletonKeyBypass.mp4", p, 0.0, 7.8, 0.22); sc.append(p)
    # 25.8-31.8s: Bramah shop window challenge
    p = os.path.join(WORK_DIR, "sh_06.mp4"); i_clip("S10_BramahWindowChallenge.jpg", p, 6.0); sc.append(p)
    # 31.8-39.6s: Hobbs picks lock at 1851 Crystal Palace
    p = os.path.join(WORK_DIR, "sh_07.mp4"); v_clip("S11_HobbsCrystalPalace.mp4", p, 0.0, 7.8, 0.22); sc.append(p)
    # 39.6-46.6s: Yale cylinder cutaway still + Smart lock biometric
    p = os.path.join(WORK_DIR, "sh_08.mp4"); i_clip("S13_YaleCylinderCutaway.jpg", p, 6.5); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_09.mp4"); v_clip("S16_SmartLockBiometric.mp4", p, 0.0, 6.5, 0.20); sc.append(p)
    used = 5.2 + 4.0 + 4.0 + 4.8 + 7.8 + 6.0 + 7.8 + 6.5 + 6.5
    rem = max(2.0, s_dur - used)
    p = os.path.join(WORK_DIR, "sh_10.mp4"); i_clip("S17_LockEvolutionPanorama.jpg", p, rem); sc.append(p)

    vis_s = os.path.join(WORK_DIR, "shorts_vis.mp4")
    concat_clips(sc, vis_s, fade_in=0.10, fade_out=0.25)
    clean_s = os.path.join(OUT_DIR, "EP04_Shorts_EN_1080x1920.mp4")
    mix_voiceover(vis_s, shorts_audio, clean_s, atempo=TEMPO)

    # Render editorial subtitle PNG cards via Swift CoreGraphics
    sub_dir = os.path.join(WORK_DIR, "shorts_subs")
    os.makedirs(sub_dir, exist_ok=True)
    swift_src = os.path.join(WORK_DIR, "ep04_subs.swift")
    sub_lines = [
        ("The tiny brass key in your pocket\nisn't a modern invention—", False),
        ("its core trick is\nthousands of years old.", True),
        ("Ancient Egypt used giant\nwooden pin locks—", False),
        ("opened by two-foot wooden keys\nshaped like toothbrushes.", True),
        ("Later, Romans wore tiny\nbronze ring-keys on their fingers.", False),
        ("The flaw? Thieves filed a key\ninto a 'skeleton key'", True),
        ("and opened castles in seconds.", True),
        ("In 1790, a London locksmith hung\nan 'unpickable' challenge lock.", False),
        ("It survived 67 straight years—", True),
        ("until an American cracked it\nin 51 hours in 1851.", True),
        ("Then in 1865, a former painter\nnamed Linus Yale Jr.", False),
        ("shrank that ancient Egyptian pin lock\ninto a pocket brass cylinder—", True),
        ("the exact lock still guarding\nyour front door today.", False),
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
    run(["swiftc", swift_src, "-o", "/tmp/ep04_subs"])
    run(["/tmp/ep04_subs"])

    out_sub = os.path.join(OUT_DIR, "EP04_Shorts_EN_1080x1920_SUB.mp4")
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
    print("==> Building EP04 YouTube SRT Subtitles...")
    scripts = {
        "00_Hook": [
            "Every single time you leave your house, you trust everything you own to a tiny strip of jagged metal—barely two inches long.",
            "You turn it, hear a crisp click, and walk away without a second thought.",
            "Yet that tiny brass cylinder hiding inside your front door isn't a modern invention at all.",
            "Its core idea is thousands of years old—and it took an epic, centuries-long arms race between brilliant inventors and ruthless burglars to get there.",
            "Which raises a fascinating question: Before modern keys existed... how did humans ever keep anything locked up?",
            "From giant wooden keys you carried over your shoulder like a club,",
            "to Roman finger-ring keys defeated by a single piece of filed wire,",
            "to a Victorian \"unpickable\" lock that survived 67 years until one obsessive American broke it in public—",
            "every lock in history was forced into existence by the fatal flaw of the one before it.",
        ],
        "01_Act1": [
            "Humanity's very first \"lock\" wasn't metal or wood—it was a complicated knot.",
            "Ancient merchants tied treasure chests and granaries with intricate woven ropes, sometimes stamped with wet clay seals.",
            "It worked as a tamper alarm... until someone realized the obvious fatal flaw: a knife cuts any knot in half a second.",
            "To truly stop intruders, humanity needed a barrier that could only be moved from the inside—by someone holding a matching secret pattern.",
            "That genius leap happened in the ancient Near East and Egypt.",
            "The earliest surviving physical example was excavated from an Assyrian palace at Khorsabad, dating back to around 700 BCE—",
            "though the design became so iconic across Pharaonic Egypt that history remembers it as the \"Egyptian lock.\"",
            "Inside a massive wooden bolt sat vertical holes. When you slid the bolt shut, loose wooden pins dropped down into those holes, jamming the door solid.",
            "To unlock it, you reached through a slot with a giant wooden key shaped like an oversized toothbrush—",
            "with pegs matching the exact pattern of the pins—lifted them up, and pulled the bolt free.",
            "Here was the catch: these wooden locks were gigantic—some keys were two feet long and had to be slung over your shoulder.",
            "Worse, wood rotted in damp weather, swelled shut in the rain, and could be smashed apart with an axe. Humanity needed locks made of metal.",
        ],
        "02_Act2": [
            "Enter the ancient Romans.",
            "Roman smiths shrank the bulky wooden lock down into rugged iron and bronze.",
            "Locks became so compact that wealthy Romans wore tiny bronze ring-keys right on their fingers—a brilliant blend of jewelry and everyday security.",
            "To keep unauthorized keys out, Roman and medieval locksmiths relied on wards—fixed concentric metal walls and obstacles riveted inside the keyhole.",
            "Your key had to have matching notches cut into its blade just to rotate past those barriers.",
            "By the Middle Ages, blacksmiths built gorgeous, towering gothic iron locks with dozens of intricate wards. They looked invincible.",
            "Until burglars discovered one hilariously simple flaw:",
            "a warded lock didn't actually check the shape of your key—it only blocked metal that bumped into the obstacles.",
            "So thieves simply took a blank key and filed away the entire middle, leaving only a bare wire tip.",
            "They called it the skeleton key. It glided straight past every fixed ward like a ghost—opening whole castles and strongboxes in seconds.",
            "For over a thousand years, metal locks were mostly theater. Security needed moving parts that demanded precision.",
        ],
        "03_Act3": [
            "As the Industrial Revolution filled banks and cities with unprecedented wealth, the arms race exploded.",
            "In 1778, an English inventor named Robert Barron patented the double-acting tumbler lock.",
            "Instead of fixed obstacles, his lock used internal metal levers that had to be lifted to an exact height.",
            "Lift a lever too low—or even a millimeter too high—and the bolt slammed shut against a notch. Skeleton keys were suddenly useless.",
            "Six years later, in 1784, master engineer Joseph Bramah took precision even further, inventing a radical cylindrical lock using notched sliding metal wafers.",
            "Bramah was so confident his lock was invincible that in 1790, he placed a gleaming \"Challenge Lock\" in the window of his London shop—",
            "offering 200 guineas, a small fortune, to anyone who could pick it.",
            "Decade after decade passed. Master thieves failed. Rival locksmiths gave up. For 67 straight years, Bramah's lock stood undefeated.",
            "Until 1851. During the Great Exhibition in London's Crystal Palace,",
            "a quiet American locksmith named Alfred Charles Hobbs stepped up and publicly picked both the famous Chubb Detector Lock and Bramah's unpickable challenge lock.",
            "It took Hobbs 51 hours spread across 16 days—but when that bolt finally slid open, it triggered the famous \"Great Lock Controversy.\"",
            "The verdict shocked the world: even the most complex, hand-crafted bank locks could be defeated—",
            "and worse, they were far too expensive and bulky for ordinary homes.",
        ],
        "04_Act4": [
            "The ultimate answer didn't come from making locks bigger or more complicated. It came from looking back four thousand years.",
            "In 1848, an American bank-lock maker named Linus Yale Senior became fascinated by the ancient Egyptian wooden pin lock—",
            "and began shrinking its falling-pin principle into precision metal.",
            "After his father's death, his son—Linus Yale Junior, who had originally trained as a portrait painter—took the idea and achieved mechanical perfection.",
            "Between 1861 and 1865, Yale Junior patented the pin-tumbler cylinder lock paired with a tiny, flat serrated key.",
            "Here was the magic: inside a compact brass cylinder sat five tiny spring-loaded metal pins, each split into two pieces at different lengths.",
            "Without the right key, the pins blocked the inner cylinder from turning.",
            "Slide in the flat jagged key, and every single split pin lifted to its exact height—lining up cleanly along an invisible shear line so the cylinder spun effortlessly.",
            "It was cheap to mass-produce, tough to pick, and small enough to slip into a trouser pocket.",
            "Almost overnight, a 4,000-year-old ancient wooden contraption became the standard lock on billions of front doors across the planet.",
        ],
        "05_Act5": [
            "Of course, the arms race never truly stopped.",
            "For banks, engineers invented multi-wheel combination locks with no keyhole at all—eliminating lockpicks and gunpowder attacks in one stroke.",
            "Later came magnetic hotel keycards, electronic keypads, fingerprint scanners, and smartphones that unlock your front door the moment you walk up the steps.",
            "Yet look closer at what's happening inside that sleek modern smart lock.",
            "Whether it's matching five jagged notches on a brass key, or matching a 256-bit cryptographic code beamed from your phone,",
            "the fundamental logic hasn't changed since the ancient Near East: only one exact hidden pattern aligns the barrier and lets you through.",
        ],
        "06_Act6": [
            "Every lock on Earth is a physical monument to human trust—and human cleverness.",
            "What started as a simple rope knot evolved into shoulder-sized wooden keys, Roman finger rings, a 67-year Victorian duel,",
            "and finally a tiny strip of brass that quietly guards our entire lives.",
            "So tonight, when you slide your key into your front door and hear that familiar click...",
            "remember you're still using a mechanical trick first dreamed up before the Roman Empire even existed.",
            "If you love tracing the hidden evolution of everyday things, subscribe—",
            "next time, we're looking up, to uncover how humanity climbed out of caves and mud-brick huts,",
            "and why modern skyscrapers couldn't exist until two completely different inventions collided:",
            "cheap steel... and a man who cut his own elevator cable in front of a terrified crowd.",
        ],
    }
    srt_path = os.path.join(OUT_DIR, "EP04_BeforeKeys_EN.srt")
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
    build_shorts_with_subs()
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("ALL EP04 DONE! Outputs in:", OUT_DIR)
