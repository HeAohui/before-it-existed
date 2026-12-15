#!/usr/bin/env python3
"""
EP01 Automated Video Assembly Pipeline (Python + FFmpeg)
- Builds 1080p 24fps YouTube long-form video (EP01_AlarmClock_EN_1080p.mp4)
- Builds 58s 1080x1920 YouTube Shorts (EP01_Shorts_EN_1080x1920.mp4)
- Generates YouTube-ready English SRT subtitles (EP01_AlarmClock_EN.srt)
- Applies all QA-logged glitch fixes (S01, S10, S12, S13) and ducks native SFX cleanly.
"""

import os
import re
import sys
import json
import subprocess
import tempfile
import shutil

BASE = "/Users/hectorhe/万物进化/001-闹钟-英文"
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


def extract_frame(vid_name, time_sec, out_jpg):
    """Extract a crisp high-res frame from a dynamic video clip for seamless tail-frame Ken Burns."""
    vid_path = os.path.join(VID_DIR, vid_name)
    run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{time_sec:.3f}", "-i", vid_path,
        "-frames:v", "1", "-q:v", "2",
        out_jpg
    ])
    return out_jpg


def make_ken_burns(img_name, duration, out_path, mode="zoom_in", base_scale=1.0):
    """Render a smooth 1080p 24fps Ken Burns clip from a static gouache image (silent audio track)."""
    img_path = img_name if os.path.isabs(img_name) else os.path.join(IMG_DIR, img_name)
    frames = max(1, int(round(duration * FPS)))
    # Pre-scale to 2x for jitter-free subpixel zoompan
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
    elif mode == "pan_up":
        z_expr = f"{s0+0.10:.3f}"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = f"(ih-ih/zoom)*(1-on/{frames})"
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
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_path
    ])


def make_video_clip(vid_name, out_path, start=0.0, end=None, sfx_vol=0.22, fade_out_audio_at=None):
    """Trim, upscale to 1080p 24fps, and level-adjust a dynamic Veo clip."""
    vid_path = os.path.join(VID_DIR, vid_name)
    dur = (end - start) if end is not None else (get_duration(vid_path) - start)
    vf = f"scale={W}:{H}:flags=lanczos,fps={FPS},format=yuv420p"
    af_parts = [f"volume={sfx_vol:.3f}", "afade=t=in:st=0:d=0.12"]
    if fade_out_audio_at is not None and fade_out_audio_at < dur:
        af_parts.append(f"afade=t=out:st={max(0, fade_out_audio_at - 0.25):.3f}:d=0.25")
        af_parts.append(f"volume=enable='gte(t,{fade_out_audio_at:.3f})':volume=0")
    else:
        af_parts.append(f"afade=t=out:st={max(0, dur - 0.20):.3f}:d=0.20")
    af = ",".join(af_parts)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", vid_path,
        "-vf", vf, "-af", af,
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        out_path
    ]
    run(cmd)


def concat_clips(clip_paths, out_path, fade_in=0.25, fade_out=0.25):
    """Concatenate normalized clips seamlessly with gentle act boundary fades."""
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
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-c:a", "copy",
            out_path
        ])
        os.remove(raw_out)
    else:
        os.rename(raw_out, out_path)
    os.remove(list_file)


def mix_voiceover(visual_sfx_mp4, voice_mp3, out_path, voice_delay_ms=0):
    """Mix crisp narrator voiceover on top of visual+SFX track cleanly."""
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


def normalize_loudness(in_mp4, out_mp4, target_i=-14.0, target_tp=-1.0, target_lra=7.0):
    """Two-pass EBU R128 loudness normalization to YouTube standard (-14 LUFS / -1.0 dBTP)."""
    print(f"==> Running 2-pass loudness normalization (target {target_i} LUFS, TP {target_tp} dBTP)...")
    p1 = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", in_mp4,
        "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json",
        "-f", "null", "-"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError("Failed to parse loudnorm stats:\n" + p1.stderr[-1000:])
    stats = json.loads(m.group(0))
    print(f"  Measured input loudness: I={stats['input_i']} LUFS, TP={stats['input_tp']} dBTP, LRA={stats['input_lra']} LU")
    ln_filter = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:linear=true:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}"
    )
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", in_mp4,
        "-c:v", "copy",
        "-af", ln_filter,
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-avoid_negative_ts", "make_zero",
        "-movflags", "+faststart",
        out_mp4
    ])


def build_long_form():
    print("==> Building Long-Form 1080p Video...")
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    # Locate Hook audio (supports both 00_Hook.mp3.mp3 and 00_Hook.mp3)
    hook_audio = os.path.join(AUD_DIR, "00_Hook.mp3.mp3")
    if not os.path.exists(hook_audio):
        hook_audio = os.path.join(AUD_DIR, "00_Hook.mp3")

    act_audios = [
        ("00_Hook", hook_audio),
        ("01_Act1", os.path.join(AUD_DIR, "01_Act1_Nature.mp3")),
        ("02_Act2", os.path.join(AUD_DIR, "02_Act2_Plato.mp3")),
        ("03_Act3", os.path.join(AUD_DIR, "03_Act3_Candle.mp3")),
        ("04_Act4", os.path.join(AUD_DIR, "04_Act4_KnockerUpper.mp3")),
        ("05_Act5", os.path.join(AUD_DIR, "05_Act5_Mechanical_Snooze.mp3")),
        ("06_Act6", os.path.join(AUD_DIR, "06_Act6_FullCircle.mp3")),
    ]
    durs = {name: get_duration(path) for name, path in act_audios}
    print("Audio durations:", {k: round(v, 2) for k, v in durs.items()})

    act_outputs = []
    act_starts = {}
    cursor = 0.0

    # --- ACT 00: HOOK (with 1.2s phone-ring pre-roll!) ---
    PRE_ROLL = 1.2
    act0_total = durs["00_Hook"] + PRE_ROLL
    act_starts["00_Hook"] = cursor + PRE_ROLL
    c0 = []
    # S01 FIXED: 0.0-1.1 (ringing) -> 3.0-6.45 (hand slams phone off, cut cleanly before 6.625s fade-to-black)
    p = os.path.join(WORK_DIR, "a0_01a.mp4")
    make_video_clip("S01_SmartphoneHook.mp4", p, start=0.0, end=1.1, sfx_vol=0.72)
    c0.append(p)
    p = os.path.join(WORK_DIR, "a0_01b.mp4")
    make_video_clip("S01_SmartphoneHook.mp4", p, start=3.0, end=6.45, sfx_vol=0.35, fade_out_audio_at=1.5)
    c0.append(p)
    # Cut directly to waking city skyline instead of repeating static phone image
    p = os.path.join(WORK_DIR, "a0_02.mp4")
    make_ken_burns("S02_CitySkyline.jpg", 5.45, p, "zoom_out")
    c0.append(p)
    p = os.path.join(WORK_DIR, "a0_03.mp4")
    make_ken_burns("S02_CitySkyline.jpg", 5.2, p, "pan_right")
    c0.append(p)
    p = os.path.join(WORK_DIR, "a0_04.mp4")
    make_ken_burns("S03_GiantClockMist.jpg", 7.6, p, "zoom_in")
    c0.append(p)
    # Fast-cut teaser montage (S09 whistle -> S12 nail clang -> S15 knocker-upper)
    p = os.path.join(WORK_DIR, "a0_05.mp4")
    make_video_clip("S09_PlatoCutaway.mp4", p, start=4.0, end=7.8, sfx_vol=0.18)
    c0.append(p)
    p = os.path.join(WORK_DIR, "a0_06.mp4")
    make_video_clip("S12_CandleNailDrop.mp4", p, start=5.8, end=7.8, sfx_vol=0.30)
    c0.append(p)
    p = os.path.join(WORK_DIR, "a0_07.mp4")
    make_video_clip("S15_KnockerUpper.mp4", p, start=1.5, end=7.1, sfx_vol=0.18)
    c0.append(p)
    rem = act0_total - (1.1 + 3.45 + 5.45 + 5.2 + 7.6 + 3.8 + 2.0 + 5.6)
    p = os.path.join(WORK_DIR, "a0_08.mp4")
    make_ken_burns("S03_GiantClockMist.jpg", rem, p, "zoom_out")
    c0.append(p)
    v0 = os.path.join(WORK_DIR, "act0_vis.mp4")
    concat_clips(c0, v0, fade_in=0.15, fade_out=0.25)
    o0 = os.path.join(WORK_DIR, "act0_final.mp4")
    mix_voiceover(v0, hook_audio, o0, voice_delay_ms=int(PRE_ROLL * 1000))
    act_outputs.append(o0)
    cursor += get_duration(o0)
    print("  Done 00_Hook")

    # --- ACT 01: NATURE ---
    act_starts["01_Act1"] = cursor
    d1 = durs["01_Act1"]
    c1 = []
    p = os.path.join(WORK_DIR, "a1_01.mp4")
    make_video_clip("S05_RoosterDawn.mp4", p, start=0.0, end=8.0, sfx_vol=0.26)
    c1.append(p)
    s05_tail = extract_frame("S05_RoosterDawn.mp4", 7.90, os.path.join(WORK_DIR, "s05_tail.jpg"))
    p = os.path.join(WORK_DIR, "a1_02.mp4")
    make_ken_burns(s05_tail, 10.0, p, "pan_right")
    c1.append(p)
    p = os.path.join(WORK_DIR, "a1_03.mp4")
    make_ken_burns("S06_WaterGourd.jpg", 9.0, p, "zoom_in")
    c1.append(p)
    p = os.path.join(WORK_DIR, "a1_04.mp4")
    make_ken_burns("S06_WaterGourd.jpg", 9.0, p, "zoom_in_left")
    c1.append(p)
    p = os.path.join(WORK_DIR, "a1_05.mp4")
    make_ken_burns("S07_WinterCityDawn.jpg", 11.0, p, "zoom_in")
    c1.append(p)
    p = os.path.join(WORK_DIR, "a1_06.mp4")
    make_ken_burns("S07_WinterCityDawn.jpg", d1 - 47.0, p, "pan_right")
    c1.append(p)
    v1 = os.path.join(WORK_DIR, "act1_vis.mp4")
    concat_clips(c1, v1, fade_in=0.25, fade_out=0.25)
    o1 = os.path.join(WORK_DIR, "act1_final.mp4")
    mix_voiceover(v1, act_audios[1][1], o1)
    act_outputs.append(o1)
    cursor += get_duration(o1)
    print("  Done 01_Act1")

    # --- ACT 02: PLATO ---
    act_starts["02_Act2"] = cursor
    d2 = durs["02_Act2"]
    c2 = []
    p = os.path.join(WORK_DIR, "a2_01.mp4")
    make_ken_burns("S08_PlatoAcademy.jpg", 11.0, p, "zoom_in")
    c2.append(p)
    p = os.path.join(WORK_DIR, "a2_02.mp4")
    make_ken_burns("S08_PlatoAcademy.jpg", 10.0, p, "pan_right")
    c2.append(p)
    p = os.path.join(WORK_DIR, "a2_03.mp4")
    make_ken_burns("S09_PlatoCutaway.jpg", 13.0, p, "zoom_in")
    c2.append(p)
    p = os.path.join(WORK_DIR, "a2_04.mp4")
    make_video_clip("S09_PlatoCutaway.mp4", p, start=0.0, end=8.0, sfx_vol=0.24)
    c2.append(p)
    s09_tail = extract_frame("S09_PlatoCutaway.mp4", 7.90, os.path.join(WORK_DIR, "s09_tail.jpg"))
    p = os.path.join(WORK_DIR, "a2_05.mp4")
    make_ken_burns(s09_tail, 6.0, p, "zoom_out")
    c2.append(p)
    # S10 FIXED: base_scale=1.04 cleanly crops off the thin cream border!
    p = os.path.join(WORK_DIR, "a2_06.mp4")
    make_ken_burns("S10_FrozenWaterClock.jpg", 12.0, p, "zoom_in_left", base_scale=1.04)
    c2.append(p)
    p = os.path.join(WORK_DIR, "a2_07.mp4")
    make_ken_burns("S10_FrozenWaterClock.jpg", d2 - 60.0, p, "zoom_in_right", base_scale=1.04)
    c2.append(p)
    v2 = os.path.join(WORK_DIR, "act2_vis.mp4")
    concat_clips(c2, v2, fade_in=0.25, fade_out=0.25)
    o2 = os.path.join(WORK_DIR, "act2_final.mp4")
    mix_voiceover(v2, act_audios[2][1], o2)
    act_outputs.append(o2)
    cursor += get_duration(o2)
    print("  Done 02_Act2")

    # --- ACT 03: CANDLE (with S12 & S13 fixes!) ---
    act_starts["03_Act3"] = cursor
    d3 = durs["03_Act3"]
    c3 = []
    p = os.path.join(WORK_DIR, "a3_01.mp4")
    make_ken_burns("S11_MedievalCandle.jpg", 12.0, p, "zoom_in")
    c3.append(p)
    p = os.path.join(WORK_DIR, "a3_02.mp4")
    make_ken_burns("S11_MedievalCandle.jpg", 12.0, p, "zoom_in_left")
    c3.append(p)
    p = os.path.join(WORK_DIR, "a3_03.mp4")
    make_ken_burns("S12_CandleNailDrop.jpg", 8.5, p, "zoom_in")
    c3.append(p)
    # S12 FIXED: 0:00-0:04.2 (melting) -> hard cut to 0:05.8-0:07.8 (splash + CLANG), removing 0:05 nail flip!
    p = os.path.join(WORK_DIR, "a3_04a.mp4")
    make_video_clip("S12_CandleNailDrop.mp4", p, start=0.0, end=4.2, sfx_vol=0.14)
    c3.append(p)
    p = os.path.join(WORK_DIR, "a3_04b.mp4")
    make_video_clip("S12_CandleNailDrop.mp4", p, start=5.8, end=7.8, sfx_vol=0.40)
    c3.append(p)
    # S13 FIXED: 0:00-0:05.0 ONLY, removing 0:05.2-0:07 disappearing curtain!
    p = os.path.join(WORK_DIR, "a3_05.mp4")
    make_video_clip("S13_CandleFireRisk.mp4", p, start=0.0, end=5.0, sfx_vol=0.22)
    c3.append(p)
    p = os.path.join(WORK_DIR, "a3_06.mp4")
    make_ken_burns("S13_CandleFireRisk.jpg", 16.3, p, "zoom_in_right")
    c3.append(p)
    p = os.path.join(WORK_DIR, "a3_07.mp4")
    make_ken_burns("S11_MedievalCandle.jpg", d3 - 60.0, p, "zoom_out")
    c3.append(p)
    v3 = os.path.join(WORK_DIR, "act3_vis.mp4")
    concat_clips(c3, v3, fade_in=0.25, fade_out=0.25)
    o3 = os.path.join(WORK_DIR, "act3_final.mp4")
    mix_voiceover(v3, act_audios[3][1], o3)
    act_outputs.append(o3)
    cursor += get_duration(o3)
    print("  Done 03_Act3")

    # --- ACT 04: KNOCKER-UPPER ---
    act_starts["04_Act4"] = cursor
    d4 = durs["04_Act4"]
    c4 = []
    p = os.path.join(WORK_DIR, "a4_01.mp4")
    make_ken_burns("S14_VictorianFactory.jpg", 12.0, p, "zoom_in")
    c4.append(p)
    p = os.path.join(WORK_DIR, "a4_02.mp4")
    make_ken_burns("S14_VictorianFactory.jpg", 12.0, p, "pan_right")
    c4.append(p)
    # Shifted S15 animation to 39.5-47.5s inside Act4 (~4:43.2-4:51.2) so "Tap. Tap. Tap." lands on the window-tapping close-up!
    p = os.path.join(WORK_DIR, "a4_03.mp4")
    make_ken_burns("S15_KnockerUpper.jpg", 15.5, p, "pan_up")
    c4.append(p)
    p = os.path.join(WORK_DIR, "a4_04.mp4")
    make_video_clip("S15_KnockerUpper.mp4", p, start=0.0, end=8.0, sfx_vol=0.20)
    c4.append(p)
    s15_tail = extract_frame("S15_KnockerUpper.mp4", 7.90, os.path.join(WORK_DIR, "s15_tail.jpg"))
    p = os.path.join(WORK_DIR, "a4_05.mp4")
    make_ken_burns(s15_tail, 6.5, p, "zoom_out")
    c4.append(p)
    p = os.path.join(WORK_DIR, "a4_06.mp4")
    make_ken_burns("S16_KnockerUpperHome.jpg", 13.0, p, "pan_left")
    c4.append(p)
    p = os.path.join(WORK_DIR, "a4_07.mp4")
    make_ken_burns("S16_KnockerUpperHome.jpg", d4 - 67.0, p, "zoom_in")
    c4.append(p)
    v4 = os.path.join(WORK_DIR, "act4_vis.mp4")
    concat_clips(c4, v4, fade_in=0.25, fade_out=0.25)
    o4 = os.path.join(WORK_DIR, "act4_final.mp4")
    mix_voiceover(v4, act_audios[4][1], o4)
    act_outputs.append(o4)
    cursor += get_duration(o4)
    print("  Done 04_Act4")

    # --- ACT 05: MECHANICAL & SNOOZE ---
    act_starts["05_Act5"] = cursor
    d5 = durs["05_Act5"]
    c5 = []
    p = os.path.join(WORK_DIR, "a5_01.mp4")
    make_ken_burns("S17_LeviHutchins1787.jpg", 14.0, p, "zoom_in")
    c5.append(p)
    p = os.path.join(WORK_DIR, "a5_02.mp4")
    make_ken_burns("S17_LeviHutchins1787.jpg", 13.0, p, "zoom_in_right")
    c5.append(p)
    p = os.path.join(WORK_DIR, "a5_03.mp4")
    make_video_clip("S18_MechanicalGears.mp4", p, start=0.0, end=8.0, sfx_vol=0.22)
    c5.append(p)
    s18_tail = extract_frame("S18_MechanicalGears.mp4", 7.90, os.path.join(WORK_DIR, "s18_tail.jpg"))
    p = os.path.join(WORK_DIR, "a5_04.mp4")
    make_ken_burns(s18_tail, 7.0, p, "zoom_out")
    c5.append(p)
    p = os.path.join(WORK_DIR, "a5_05.mp4")
    make_video_clip("S19_TwinBellClock.mp4", p, start=0.0, end=8.0, sfx_vol=0.20)
    c5.append(p)
    p = os.path.join(WORK_DIR, "a5_06.mp4")
    make_ken_burns("S20_StartledSleeper.jpg", 13.0, p, "zoom_in")
    c5.append(p)
    p = os.path.join(WORK_DIR, "a5_07.mp4")
    make_video_clip("S21_Snooze1956.mp4", p, start=0.0, end=8.0, sfx_vol=0.26)
    c5.append(p)
    s21_tail = extract_frame("S21_Snooze1956.mp4", 7.90, os.path.join(WORK_DIR, "s21_tail.jpg"))
    p = os.path.join(WORK_DIR, "a5_08.mp4")
    make_ken_burns(s21_tail, 13.0, p, "zoom_in_left")
    c5.append(p)
    p = os.path.join(WORK_DIR, "a5_09.mp4")
    make_ken_burns(s21_tail, d5 - 84.0, p, "zoom_out")
    c5.append(p)
    v5 = os.path.join(WORK_DIR, "act5_vis.mp4")
    concat_clips(c5, v5, fade_in=0.25, fade_out=0.25)
    o5 = os.path.join(WORK_DIR, "act5_final.mp4")
    mix_voiceover(v5, act_audios[5][1], o5)
    act_outputs.append(o5)
    cursor += get_duration(o5)
    print("  Done 05_Act5")

    # --- ACT 06: FULL CIRCLE ---
    act_starts["06_Act6"] = cursor
    d6 = durs["06_Act6"]
    c6 = []
    p = os.path.join(WORK_DIR, "a6_01.mp4")
    make_ken_burns("S01_SmartphoneHook.jpg", 7.5, p, "zoom_out")
    c6.append(p)
    p = os.path.join(WORK_DIR, "a6_02.mp4")
    make_video_clip("S22_SunriseLamp.mp4", p, start=0.0, end=8.0, sfx_vol=0.25)
    c6.append(p)
    s22_tail = extract_frame("S22_SunriseLamp.mp4", 7.90, os.path.join(WORK_DIR, "s22_tail.jpg"))
    p = os.path.join(WORK_DIR, "a6_03.mp4")
    make_ken_burns(s22_tail, 9.0, p, "zoom_out")
    c6.append(p)
    p = os.path.join(WORK_DIR, "a6_04.mp4")
    make_ken_burns("S23_EvolutionPanorama.jpg", 13.0, p, "pan_right")
    c6.append(p)
    p = os.path.join(WORK_DIR, "a6_05.mp4")
    make_ken_burns("S23_EvolutionPanorama.jpg", 13.0, p, "zoom_out")
    c6.append(p)
    # Add +4.0s gentle breathing room at the end for YouTube End Screen cards
    END_PAD = 4.0
    p = os.path.join(WORK_DIR, "a6_06.mp4")
    make_ken_burns("S24_PersianIceTeaser.jpg", d6 - 50.5 + END_PAD, p, "zoom_in")
    c6.append(p)
    v6 = os.path.join(WORK_DIR, "act6_vis.mp4")
    concat_clips(c6, v6, fade_in=0.25, fade_out=1.50)
    o6 = os.path.join(WORK_DIR, "act6_final.mp4")
    mix_voiceover(v6, act_audios[6][1], o6)
    act_outputs.append(o6)
    cursor += get_duration(o6)
    print("  Done 06_Act6")

    # --- FINAL CONCAT + 2-PASS LOUDNESS NORMALIZATION (-14 LUFS) ---
    raw_final_mp4 = os.path.join(WORK_DIR, "EP01_raw_concat.mp4")
    final_mp4 = os.path.join(OUT_DIR, "EP01_AlarmClock_EN_1080p.mp4")
    list_file = os.path.join(WORK_DIR, "all_acts.txt")
    with open(list_file, "w") as f:
        for p in act_outputs:
            f.write(f"file '{p}'\n")
    run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", list_file,
        "-c", "copy",
        raw_final_mp4
    ])
    normalize_loudness(raw_final_mp4, final_mp4, target_i=-14.0, target_tp=-1.0, target_lra=7.0)
    print("==> Long-Form DONE:", final_mp4, f"({get_duration(final_mp4):.2f}s)")
    return act_starts, durs


def build_shorts():
    print("==> Building 58s 9:16 YouTube Shorts...")
    shorts_audio = os.path.join(AUD_DIR, "Shorts_EN.mp3")
    fast_audio = os.path.join(WORK_DIR, "shorts_fast.m4a")
    # Gentle 1.06x tempo brings 61.65s -> ~58.15s cleanly under 60s
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", shorts_audio,
        "-af", "atempo=1.06,aresample=48000,aformat=channel_layouts=stereo",
        "-c:a", "aac", "-b:a", "192k",
        fast_audio
    ])
    s_dur = get_duration(fast_audio)
    print(f"  Shorts adjusted audio duration: {s_dur:.2f}s")

    SW, SH = 1080, 1920

    def v_clip(vid_name, out_p, start, end, sfx_vol=0.20):
        dur = end - start
        # Center-crop 16:9 to 9:16 cleanly with lanczos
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
    # 0-4.2s: Hook (S12 candle nail drop fixed -> CLANG!)
    p = os.path.join(WORK_DIR, "sh_01a.mp4"); v_clip("S12_CandleNailDrop.mp4", p, 2.2, 4.2, 0.15); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_01b.mp4"); v_clip("S12_CandleNailDrop.mp4", p, 5.8, 7.8, 0.35); sc.append(p)
    # 4.2-15.2s: Plato (S08 + S09 video)
    p = os.path.join(WORK_DIR, "sh_02.mp4"); i_clip("S08_PlatoAcademy.jpg", p, 3.0); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_03.mp4"); v_clip("S09_PlatoCutaway.mp4", p, 0.0, 8.0, 0.22); sc.append(p)
    # 15.2-26.2s: Medieval candle & fire risk (S11 + S12 + S13 fixed)
    p = os.path.join(WORK_DIR, "sh_04.mp4"); i_clip("S11_MedievalCandle.jpg", p, 3.0); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_05.mp4"); v_clip("S12_CandleNailDrop.mp4", p, 5.8, 7.8, 0.35); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_06.mp4"); v_clip("S13_CandleFireRisk.mp4", p, 0.0, 5.0, 0.20); sc.append(p)
    # 26.2-40.2s: Knocker-upper (S14 + S15 + S16)
    p = os.path.join(WORK_DIR, "sh_07.mp4"); i_clip("S14_VictorianFactory.jpg", p, 3.0); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_08.mp4"); v_clip("S15_KnockerUpper.mp4", p, 0.0, 8.0, 0.20); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_09.mp4"); i_clip("S16_KnockerUpperHome.jpg", p, 3.0); sc.append(p)
    # 40.2-53.2s: Mechanical -> Twin bell -> Sunrise lamp
    p = os.path.join(WORK_DIR, "sh_10.mp4"); i_clip("S17_LeviHutchins1787.jpg", p, 3.0); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_11.mp4"); v_clip("S18_MechanicalGears.mp4", p, 0.0, 3.5, 0.20); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_12.mp4"); v_clip("S19_TwinBellClock.mp4", p, 0.0, 3.0, 0.20); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_13.mp4"); v_clip("S22_SunriseLamp.mp4", p, 0.0, 4.5, 0.22); sc.append(p)
    # Remaining: Panorama CTA
    used = 2.0 + 2.0 + 3.0 + 8.0 + 3.0 + 2.0 + 5.0 + 3.0 + 8.0 + 3.0 + 3.0 + 3.5 + 3.0 + 4.5
    rem = max(2.0, s_dur - used)
    p = os.path.join(WORK_DIR, "sh_14.mp4"); i_clip("S23_EvolutionPanorama.jpg", p, rem); sc.append(p)

    vis_s = os.path.join(WORK_DIR, "shorts_vis.mp4")
    concat_clips(sc, vis_s, fade_in=0.10, fade_out=0.30)
    out_s = os.path.join(OUT_DIR, "EP01_Shorts_EN_1080x1920.mp4")
    mix_voiceover(vis_s, fast_audio, out_s)
    print("==> Shorts DONE:", out_s, f"({get_duration(out_s):.2f}s)")


def fmt_srt_time(sec):
    ms = int(round(sec * 1000))
    h = ms // 3600000
    ms %= 3600000
    m = ms // 60000
    ms %= 60000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt(act_starts, durs):
    """Generate clean, proportionally timed YouTube SRT subtitles synced to every act."""
    print("==> Building YouTube SRT Subtitles...")
    scripts = {
        "00_Hook": [
            "If your heart rate just spiked... I'm sorry.",
            "Every morning, billions of us are violently dragged out of sleep by a tiny glass rectangle.",
            "We hate it. Yet without it, modern life would completely collapse.",
            "Which raises a weirdly simple question:",
            "Before alarm clocks existed... how did anyone ever wake up on time?",
            "Because for thousands of years, humans didn't just hope for the best.",
            "To beat sleep, we built hydraulic whistles, rigged candles with falling nails,",
            "and even paid strangers to shoot dried peas at our bedroom windows.",
            "And the craziest part?",
            "Every single invention was triggered by the fatal flaw of the one before it.",
        ],
        "01_Act1": [
            "For most of human history, you didn't need a clock to wake up—",
            "you had the sun, and you had roosters.",
            "In an agrarian world, that was usually enough.",
            "You worked when it was light, and you slept when it was dark.",
            "And if you really needed to wake up before dawn—say, for a hunt or a long journey—",
            "some ancient societies and Indigenous groups used the oldest biological hack on Earth:",
            "they drank a massive amount of water right before bed.",
            "Your body can ignore a gentle sunrise. It cannot ignore a full bladder.",
            "Here was the problem: Nature is terrible at schedules.",
            "In winter, the sun rises hours later.",
            "On a cloudy morning, a rooster might crow whenever it feels like it.",
            "And drinking water is a rough guess at best.",
            "As soon as human societies built cities, schools, and strict morning appointments,",
            "\"somewhere around sunrise\" stopped being good enough.",
            "Humanity needed a machine that could measure the night—and scream when time was up.",
        ],
        "02_Act2": [
            "Enter ancient Greece—and one of history's most famous philosophers: Plato.",
            "According to ancient accounts, Plato had a classic teacher problem:",
            "his students at the Academy kept sleeping through his dawn lectures.",
            "So around the 4th century BCE, he engineered what many historians consider",
            "the world's first mechanical alarm: a modified water clock, or clepsydra.",
            "The physics were brilliantly simple.",
            "Water dripped at a steady rate from an upper ceramic vessel into a sealed lower chamber.",
            "All night long, the water level rose.",
            "Just before dawn, it reached a siphon tube, rushing rapidly into a final vessel—",
            "and forcing all the trapped air out through a bronze whistle.",
            "Imagine waking up to a giant ceramic tea kettle screaming in your courtyard.",
            "So why didn't everyone own one?",
            "Because Plato's water whistle was huge, expensive, and required constant calibration.",
            "Water evaporates in summer, freezes in winter, and leaks if your pottery isn't airtight.",
            "It was a luxury toy for Athenian elites—not a solution for ordinary people.",
            "Humanity needed an alarm that was cheap, portable, and could sit right next to your bed.",
        ],
        "03_Act3": [
            "If you couldn't afford flowing water, you turned to something almost every household already had: fire.",
            "By the Middle Ages, people were using candle clocks—",
            "tall wax candles marked with evenly spaced horizontal lines.",
            "As the wax burned down from one mark to the next, you knew an hour had passed.",
            "Turning that into an alarm took one tiny, genius addition: an iron nail.",
            "Before going to sleep, you calculated how many hours you wanted to rest,",
            "pushed a heavy nail into the wax at that exact mark,",
            "and placed a metal plate or basin underneath.",
            "Hours later, the flame melted past the nail. Gravity took over...",
            "and the nail dropped onto the metal dish—waking you up in the pitch dark.",
            "It was cheap. It was clever. And it had two terrifying flaws.",
            "First, you only got one clang.",
            "If you were a heavy sleeper and missed that single sound, you were sleeping until noon.",
            "Second—you were literally leaving an open flame burning unattended in a wooden bedroom while you slept.",
            "One draft, one knocked-over candle, and your alarm clock became a house fire.",
            "For centuries, this awkward truce with sleep held.",
            "Until the 18th century changed everything—and turned being five minutes late into a crime.",
        ],
        "04_Act4": [
            "The Industrial Revolution didn't just invent factories. It invented punctuality.",
            "For the first time in history, millions of workers couldn't start their day with the sun.",
            "The factory whistle blew at 5:00 AM sharp—rain, snow, or darkness.",
            "If you were late, you lost your wages. Or your job.",
            "There was just one problem: early mechanical clocks were still wildly expensive.",
            "A factory worker simply couldn't afford one.",
            "So Britain and Ireland came up with one of the strangest professions in history: the Knocker-Upper.",
            "For a few pence a week, a human alarm clock would walk the foggy pre-dawn streets",
            "carrying a long, flexible bamboo pole—or in some towns, a hollow tube used as a pea shooter",
            "to fire dried peas at upper-story windows.",
            "Tap. Tap. Tap.",
            "And unlike a falling candle nail, a knocker-upper didn't leave after one sound.",
            "They stood outside in the freezing mist and kept tapping until you opened the curtain and proved you were awake.",
            "Which immediately sparked a legendary British riddle—even turned into a tongue-twister:",
            "\"Who wakes up the knocker-upper?\"",
            "The surprisingly grim answer: usually, nobody.",
            "Most knocker-uppers simply stayed awake all night, worked their dawn route, and slept during the day.",
            "It worked—for over a century.",
            "But paying a human being every single morning was never going to last once machines got cheap.",
        ],
        "05_Act5": [
            "Ironically, the machine that would eventually kill the knocker-upper had already been invented—with one hilarious catch.",
            "In 1787, an American clockmaker named Levi Hutchins built the first personal mechanical alarm clock,",
            "tucked inside a tall pine cabinet.",
            "The catch? Hutchins didn't build it to sell. He built it strictly for himself—",
            "and because he always woke up at 4:00 AM, the clock was hard-wired to ring only at 4:00 AM.",
            "You couldn't change the time. Not by a single minute.",
            "It took another sixty years—until 1847—for French inventor Antoine Redier",
            "to patent the first adjustable mechanical alarm clock, finally letting ordinary people choose their own wake-up hour.",
            "By the late 1800s and early 1900s, mass production kicked in.",
            "Companies flooded the market with affordable twin-bell mechanical alarm clocks.",
            "They were loud, ruthless, and put the last knocker-uppers out of business for good.",
            "And that created a brand-new pain point: They were too brutal.",
            "Humans had conquered oversleeping—only to discover we despised being jolted awake like a fire drill.",
            "So in 1956, General Electric-Telechron introduced a tiny button that would ruin our willpower forever:",
            "the Snooze button.",
            "You've probably heard the viral myth that snooze is 9 minutes because old gears \"couldn't do 10.\"",
            "In reality, the earliest snooze models actually gave you closer to 15 minutes—",
            "until clockmakers realized 15 minutes let people sink right back into deep sleep.",
            "Compressing it to roughly 9 minutes kept you hovering in light sleep,",
            "worked cleanly with single-digit mechanics, and stuck around so firmly that decades later,",
            "smartphone makers simply copied it as tradition.",
        ],
        "06_Act6": [
            "Today, the bedside clock has mostly vanished into our smartphones.",
            "Yet look at the latest wave of wake-up tech:",
            "sleep-tracking rings that wait for your lightest sleep cycle,",
            "and smart sunrise lamps that gradually fill your bedroom with warm golden light thirty minutes before you wake.",
            "Think about that irony for a second.",
            "We spent two thousand years inventing water whistles, burning candles, bamboo poles, and shrieking metal bells—",
            "all to escape the unpredictability of the sun...",
            "Only to use our most advanced technology to simulate a sunrise all over again.",
            "Because the evolution of the alarm clock isn't really a story about gears or bells.",
            "It's the story of how humanity went from living by nature's rhythm—to living by the minute.",
            "So tomorrow morning, when you slam that snooze button...",
            "at least be grateful nobody's shooting peas at your window.",
            "If you enjoyed seeing how one everyday object evolved across millennia, subscribe—",
            "next time, we're uncovering how humans kept ice frozen in the middle of a 40°C (104°F) desert,",
            "thousands of years before the refrigerator.",
        ],
    }

    def wrap_subtitle(text, max_chars=42):
        """Wrap long subtitle lines cleanly into balanced 2-line captions (<=42 chars/line)."""
        if len(text) <= max_chars:
            return text
        words = text.split(" ")
        best_split = None
        best_score = 10**9
        for i in range(1, len(words)):
            l1 = " ".join(words[:i])
            l2 = " ".join(words[i:])
            overflow = max(0, len(l1) - max_chars) + max(0, len(l2) - max_chars)
            balance = abs(len(l1) - len(l2))
            punct_bonus = -8 if l1[-1] in ",;—:.!?" else 0
            score = overflow * 20 + balance + punct_bonus
            if score < best_score:
                best_score = score
                best_split = (l1, l2)
        return f"{best_split[0]}\n{best_split[1]}" if best_split else text

    srt_path = os.path.join(OUT_DIR, "EP01_AlarmClock_EN.srt")
    idx = 1
    with open(srt_path, "w", encoding="utf-8") as f:
        for act_name, lines in scripts.items():
            start_t = act_starts[act_name]
            act_d = durs[act_name]
            total_chars = sum(len(x) for x in lines)
            cur = start_t
            for line in lines:
                seg_d = act_d * (len(line) / total_chars)
                wrapped = wrap_subtitle(line, max_chars=42)
                f.write(f"{idx}\n{fmt_srt_time(cur)} --> {fmt_srt_time(cur + seg_d - 0.05)}\n{wrapped}\n\n")
                cur += seg_d
                idx += 1
    print("==> SRT DONE:", srt_path)


if __name__ == "__main__":
    act_starts, durs = build_long_form()
    build_srt(act_starts, durs)
    if "--all" in sys.argv:
        build_shorts()
    # Clean up temporary intermediate chunks
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("ALL DONE! Outputs in:", OUT_DIR)
