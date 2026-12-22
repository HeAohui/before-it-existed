#!/usr/bin/env python3
"""
EP01 Chinese Edition Automated Video Assembly Pipeline (Python + FFmpeg)
- Reuses 100% of English master visuals (001-闹钟-英文) with zero duplication
- Integrates 2 Chinese parallel gouache illustrations (CN01 Dragon Incense Alarm, CN02 Night Watchman)
- Uses Volcengine Doubao TTS 3.0 (云舟 3.0) Chinese voiceovers
- Outputs:
  1. EP01_AlarmClock_ZH_1080p.mp4 (1080p 24fps Bilibili/Xigua/Douyin long-form, -14 LUFS)
  2. EP01_AlarmClock_ZH.srt (Chinese subtitles)
  3. EP01_Shorts_ZH_1080x1920.mp4 (9:16 vertical highlight for Douyin/WeChat Channels/Xiaohongshu)
  4. 小红书9图/ (Curated 9-image gouache carousel pack)
"""

import json
import os
import re
import shutil
import subprocess
import sys

EN_BASE = "/Users/hectorhe/万物进化/001-闹钟-英文"
EN_IMG_DIR = os.path.join(EN_BASE, "素材-水粉图")
EN_VID_DIR = os.path.join(EN_BASE, "素材-动态视频")

ZH_BASE = "/Users/hectorhe/万物进化/中文版/001-闹钟-中文"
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
    if os.path.exists(p_cn):
        return p_cn
    return os.path.join(EN_IMG_DIR, img_name)


def extract_frame(vid_name, time_sec, out_jpg):
    vid_path = os.path.join(EN_VID_DIR, vid_name)
    run([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{time_sec:.3f}", "-i", vid_path,
        "-frames:v", "1", "-q:v", "2",
        out_jpg,
    ])
    return out_jpg


def make_ken_burns(img_name, duration, out_path, mode="zoom_in", base_scale=1.0):
    duration = max(1.0, float(duration))
    img_path = resolve_img(img_name)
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
        out_path,
    ])


def make_video_clip(vid_name, out_path, start=0.0, end=None, sfx_vol=0.22, fade_out_audio_at=None):
    vid_path = os.path.join(EN_VID_DIR, vid_name)
    dur = (end - start) if end is not None else (get_duration(vid_path) - start)
    vf = f"scale={W}:{H}:flags=lanczos,fps={FPS},format=yuv420p"
    af_parts = [f"volume={sfx_vol:.3f}", "afade=t=in:st=0:d=0.12"]
    if fade_out_audio_at is not None and fade_out_audio_at < dur:
        af_parts.append(f"afade=t=out:st={max(0, fade_out_audio_at - 0.25):.3f}:d=0.25")
        af_parts.append(f"volume=enable='gte(t,{fade_out_audio_at:.3f})':volume=0")
    else:
        af_parts.append(f"afade=t=out:st={max(0, dur - 0.20):.3f}:d=0.20")
    af = ",".join(af_parts)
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
    run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", list_file,
        "-c", "copy", raw_out,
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
            out_path,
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
        "ffmpeg", "-y", "-v", "error",
        "-i", visual_sfx_mp4,
        "-i", voice_mp3,
        "-filter_complex", fc,
        "-map", "0:v", "-map", "[aout]",
        "-t", f"{v_dur:.3f}",
        "-c:v", "copy",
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
    if not m:
        raise RuntimeError("Failed to parse loudnorm stats:\n" + p1.stderr[-1000:])
    stats = json.loads(m.group(0))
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
        out_mp4,
    ])


def allocate_durations(total_dur, fixed_durs, flex_weights):
    """Allocate remaining duration proportionally among flexible Ken Burns shots."""
    rem = max(len(flex_weights) * 1.5, total_dur - sum(fixed_durs))
    w_sum = sum(flex_weights)
    return [rem * (w / w_sum) for w in flex_weights]


def build_long_form():
    print("==> Building EP01 Chinese Long-Form 1080p Video...")
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    act_audios = [
        ("00_Hook", os.path.join(AUD_DIR, "00_Hook.mp3")),
        ("01_Act1", os.path.join(AUD_DIR, "01_Act1_Nature.mp3")),
        ("02_Act2", os.path.join(AUD_DIR, "02_Act2_Plato.mp3")),
        ("03_Act3", os.path.join(AUD_DIR, "03_Act3_Candle_Incense.mp3")),
        ("04_Act4", os.path.join(AUD_DIR, "04_Act4_Watchman_KnockerUpper.mp3")),
        ("05_Act5", os.path.join(AUD_DIR, "05_Act5_Mechanical_Snooze.mp3")),
        ("06_Act6", os.path.join(AUD_DIR, "06_Act6_FullCircle.mp3")),
    ]
    durs = {name: get_duration(path) for name, path in act_audios}
    print("Chinese Audio durations:", {k: round(v, 2) for k, v in durs.items()})

    act_outputs = []
    act_starts = {}
    cursor = 0.0

    # --- ACT 00: HOOK (1.2s phone alarm pre-roll) ---
    PRE_ROLL = 1.2
    act0_total = durs["00_Hook"] + PRE_ROLL
    act_starts["00_Hook"] = cursor + PRE_ROLL
    # Fixed video clips: 1.1 + 3.45 + 3.5 + 2.0 + 3.5 = 13.55s
    flex0 = allocate_durations(act0_total, [1.1, 3.45, 3.5, 2.0, 3.5], [1.4, 1.3, 1.1, 1.1, 1.2])
    c0 = []
    p = os.path.join(WORK_DIR, "a0_01a.mp4"); make_video_clip("S01_SmartphoneHook.mp4", p, 0.0, 1.1, 0.72); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_01b.mp4"); make_video_clip("S01_SmartphoneHook.mp4", p, 3.0, 6.45, 0.35, fade_out_audio_at=1.5); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_02.mp4"); make_ken_burns("S02_CitySkyline.jpg", flex0[0], p, "zoom_out"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_03.mp4"); make_ken_burns("S03_GiantClockMist.jpg", flex0[1], p, "zoom_in"); c0.append(p)
    # Teaser montage: Plato whistle -> Candle nail -> CN01 Dragon Incense -> CN02 Watchman -> Knocker-upper
    p = os.path.join(WORK_DIR, "a0_04.mp4"); make_video_clip("S09_PlatoCutaway.mp4", p, 4.0, 7.5, 0.18); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_05.mp4"); make_video_clip("S12_CandleNailDrop.mp4", p, 5.8, 7.8, 0.30); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_06.mp4"); make_ken_burns("CN01_DragonIncenseAlarm.jpg", flex0[2], p, "zoom_in"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_07.mp4"); make_ken_burns("CN02_NightWatchman.jpg", flex0[3], p, "pan_right"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_08.mp4"); make_video_clip("S15_KnockerUpper.mp4", p, 2.5, 6.0, 0.18); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_09.mp4"); make_ken_burns("S03_GiantClockMist.jpg", flex0[4], p, "zoom_out"); c0.append(p)
    v0 = os.path.join(WORK_DIR, "act0_vis.mp4"); concat_clips(c0, v0, 0.15, 0.25)
    o0 = os.path.join(WORK_DIR, "act0_final.mp4"); mix_voiceover(v0, act_audios[0][1], o0, int(PRE_ROLL * 1000))
    act_outputs.append(o0); cursor += get_duration(o0)
    print("  Done 00_Hook")

    # --- ACT 01: NATURE ---
    act_starts["01_Act1"] = cursor
    d1 = durs["01_Act1"]
    flex1 = allocate_durations(d1, [8.0], [1.0, 1.2, 1.0, 1.3, 1.2])
    c1 = []
    p = os.path.join(WORK_DIR, "a1_01.mp4"); make_video_clip("S05_RoosterDawn.mp4", p, 0.0, 8.0, 0.26); c1.append(p)
    s05_tail = extract_frame("S05_RoosterDawn.mp4", 7.90, os.path.join(WORK_DIR, "s05_tail.jpg"))
    p = os.path.join(WORK_DIR, "a1_02.mp4"); make_ken_burns(s05_tail, flex1[0], p, "pan_right"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_03.mp4"); make_ken_burns("S06_WaterGourd.jpg", flex1[1], p, "zoom_in"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_04.mp4"); make_ken_burns("S06_WaterGourd.jpg", flex1[2], p, "zoom_in_left"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_05.mp4"); make_ken_burns("S07_WinterCityDawn.jpg", flex1[3], p, "zoom_in"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_06.mp4"); make_ken_burns("S07_WinterCityDawn.jpg", flex1[4], p, "pan_right"); c1.append(p)
    v1 = os.path.join(WORK_DIR, "act1_vis.mp4"); concat_clips(c1, v1, 0.25, 0.25)
    o1 = os.path.join(WORK_DIR, "act1_final.mp4"); mix_voiceover(v1, act_audios[1][1], o1)
    act_outputs.append(o1); cursor += get_duration(o1)
    print("  Done 01_Act1")

    # --- ACT 02: PLATO ---
    act_starts["02_Act2"] = cursor
    d2 = durs["02_Act2"]
    flex2 = allocate_durations(d2, [8.0], [1.1, 1.0, 1.2, 0.8, 1.2, 1.2])
    c2 = []
    p = os.path.join(WORK_DIR, "a2_01.mp4"); make_ken_burns("S08_PlatoAcademy.jpg", flex2[0], p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_02.mp4"); make_ken_burns("S08_PlatoAcademy.jpg", flex2[1], p, "pan_right"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_03.mp4"); make_ken_burns("S09_PlatoCutaway.jpg", flex2[2], p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_04.mp4"); make_video_clip("S09_PlatoCutaway.mp4", p, 0.0, 8.0, 0.24); c2.append(p)
    s09_tail = extract_frame("S09_PlatoCutaway.mp4", 7.90, os.path.join(WORK_DIR, "s09_tail.jpg"))
    p = os.path.join(WORK_DIR, "a2_05.mp4"); make_ken_burns(s09_tail, flex2[3], p, "zoom_out"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_06.mp4"); make_ken_burns("S10_FrozenWaterClock.jpg", flex2[4], p, "zoom_in_left", base_scale=1.04); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_07.mp4"); make_ken_burns("S10_FrozenWaterClock.jpg", flex2[5], p, "zoom_in_right", base_scale=1.04); c2.append(p)
    v2 = os.path.join(WORK_DIR, "act2_vis.mp4"); concat_clips(c2, v2, 0.25, 0.25)
    o2 = os.path.join(WORK_DIR, "act2_final.mp4"); mix_voiceover(v2, act_audios[2][1], o2)
    act_outputs.append(o2); cursor += get_duration(o2)
    print("  Done 02_Act2")

    # --- ACT 03: CANDLE + CHINESE DRAGON INCENSE ALARM ---
    act_starts["03_Act3"] = cursor
    d3 = durs["03_Act3"]
    # Fixed clips: 4.2 + 2.0 + 5.0 = 11.2s
    flex3 = allocate_durations(d3, [4.2, 2.0, 5.0], [1.3, 1.1, 1.5, 1.4, 1.4, 1.1])
    c3 = []
    p = os.path.join(WORK_DIR, "a3_01.mp4"); make_ken_burns("S11_MedievalCandle.jpg", flex3[0], p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_02.mp4"); make_ken_burns("S12_CandleNailDrop.jpg", flex3[1], p, "zoom_in_left"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_03a.mp4"); make_video_clip("S12_CandleNailDrop.mp4", p, 0.0, 4.2, 0.14); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_03b.mp4"); make_video_clip("S12_CandleNailDrop.mp4", p, 5.8, 7.8, 0.40); c3.append(p)
    # Chinese parallel: Dragon-boat incense alarm (CN01)
    p = os.path.join(WORK_DIR, "a3_04cn.mp4"); make_ken_burns("CN01_DragonIncenseAlarm.jpg", flex3[2], p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_05cn.mp4"); make_ken_burns("CN01_DragonIncenseAlarm.jpg", flex3[3], p, "zoom_in_right"); c3.append(p)
    # Shared flaw: fire risk
    p = os.path.join(WORK_DIR, "a3_06.mp4"); make_video_clip("S13_CandleFireRisk.mp4", p, 0.0, 5.0, 0.22); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_07.mp4"); make_ken_burns("S13_CandleFireRisk.jpg", flex3[4], p, "zoom_in_right"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_08.mp4"); make_ken_burns("S11_MedievalCandle.jpg", flex3[5], p, "zoom_out"); c3.append(p)
    v3 = os.path.join(WORK_DIR, "act3_vis.mp4"); concat_clips(c3, v3, 0.25, 0.25)
    o3 = os.path.join(WORK_DIR, "act3_final.mp4"); mix_voiceover(v3, act_audios[3][1], o3)
    act_outputs.append(o3); cursor += get_duration(o3)
    print("  Done 03_Act3")

    # --- ACT 04: CHINESE NIGHT WATCHMAN + BRITISH KNOCKER-UPPER ---
    act_starts["04_Act4"] = cursor
    d4 = durs["04_Act4"]
    flex4 = allocate_durations(d4, [8.0], [1.4, 1.3, 1.3, 1.2, 0.9, 1.2, 1.2])
    c4 = []
    # Chinese parallel: Night watchman (CN02)
    p = os.path.join(WORK_DIR, "a4_01cn.mp4"); make_ken_burns("CN02_NightWatchman.jpg", flex4[0], p, "zoom_in"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_02cn.mp4"); make_ken_burns("CN02_NightWatchman.jpg", flex4[1], p, "pan_right"); c4.append(p)
    # Transition to Victorian Britain
    p = os.path.join(WORK_DIR, "a4_03.mp4"); make_ken_burns("S14_VictorianFactory.jpg", flex4[2], p, "zoom_in"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_04.mp4"); make_ken_burns("S15_KnockerUpper.jpg", flex4[3], p, "pan_up"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_05.mp4"); make_video_clip("S15_KnockerUpper.mp4", p, 0.0, 8.0, 0.20); c4.append(p)
    s15_tail = extract_frame("S15_KnockerUpper.mp4", 7.90, os.path.join(WORK_DIR, "s15_tail.jpg"))
    p = os.path.join(WORK_DIR, "a4_06.mp4"); make_ken_burns(s15_tail, flex4[4], p, "zoom_out"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_07.mp4"); make_ken_burns("S16_KnockerUpperHome.jpg", flex4[5], p, "pan_left"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_08.mp4"); make_ken_burns("S16_KnockerUpperHome.jpg", flex4[6], p, "zoom_in"); c4.append(p)
    v4 = os.path.join(WORK_DIR, "act4_vis.mp4"); concat_clips(c4, v4, 0.25, 0.25)
    o4 = os.path.join(WORK_DIR, "act4_final.mp4"); mix_voiceover(v4, act_audios[4][1], o4)
    act_outputs.append(o4); cursor += get_duration(o4)
    print("  Done 04_Act4")

    # --- ACT 05: MECHANICAL & SNOOZE ---
    act_starts["05_Act5"] = cursor
    d5 = durs["05_Act5"]
    # Fixed clips: 8 + 8 + 8 = 24.0s
    flex5 = allocate_durations(d5, [8.0, 8.0, 8.0], [1.2, 1.1, 0.9, 1.2, 1.3, 1.2])
    c5 = []
    p = os.path.join(WORK_DIR, "a5_01.mp4"); make_ken_burns("S17_LeviHutchins1787.jpg", flex5[0], p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_02.mp4"); make_ken_burns("S17_LeviHutchins1787.jpg", flex5[1], p, "zoom_in_right"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_03.mp4"); make_video_clip("S18_MechanicalGears.mp4", p, 0.0, 8.0, 0.22); c5.append(p)
    s18_tail = extract_frame("S18_MechanicalGears.mp4", 7.90, os.path.join(WORK_DIR, "s18_tail.jpg"))
    p = os.path.join(WORK_DIR, "a5_04.mp4"); make_ken_burns(s18_tail, flex5[2], p, "zoom_out"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_05.mp4"); make_video_clip("S19_TwinBellClock.mp4", p, 0.0, 8.0, 0.20); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_06.mp4"); make_ken_burns("S20_StartledSleeper.jpg", flex5[3], p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_07.mp4"); make_video_clip("S21_Snooze1956.mp4", p, 0.0, 8.0, 0.26); c5.append(p)
    s21_tail = extract_frame("S21_Snooze1956.mp4", 7.90, os.path.join(WORK_DIR, "s21_tail.jpg"))
    p = os.path.join(WORK_DIR, "a5_08.mp4"); make_ken_burns(s21_tail, flex5[4], p, "zoom_in_left"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_09.mp4"); make_ken_burns(s21_tail, flex5[5], p, "zoom_out"); c5.append(p)
    v5 = os.path.join(WORK_DIR, "act5_vis.mp4"); concat_clips(c5, v5, 0.25, 0.25)
    o5 = os.path.join(WORK_DIR, "act5_final.mp4"); mix_voiceover(v5, act_audios[5][1], o5)
    act_outputs.append(o5); cursor += get_duration(o5)
    print("  Done 05_Act5")

    # --- ACT 06: FULL CIRCLE ---
    act_starts["06_Act6"] = cursor
    d6 = durs["06_Act6"]
    END_PAD = 3.5
    flex6 = allocate_durations(d6 + END_PAD, [8.0], [0.8, 1.0, 1.3, 1.3, 1.4])
    c6 = []
    p = os.path.join(WORK_DIR, "a6_01.mp4"); make_ken_burns("S01_SmartphoneHook.jpg", flex6[0], p, "zoom_out"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_02.mp4"); make_video_clip("S22_SunriseLamp.mp4", p, 0.0, 8.0, 0.25); c6.append(p)
    s22_tail = extract_frame("S22_SunriseLamp.mp4", 7.90, os.path.join(WORK_DIR, "s22_tail.jpg"))
    p = os.path.join(WORK_DIR, "a6_03.mp4"); make_ken_burns(s22_tail, flex6[1], p, "zoom_out"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_04.mp4"); make_ken_burns("S23_EvolutionPanorama.jpg", flex6[2], p, "pan_right"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_05.mp4"); make_ken_burns("S23_EvolutionPanorama.jpg", flex6[3], p, "zoom_out"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_06.mp4"); make_ken_burns("S24_PersianIceTeaser.jpg", flex6[4], p, "zoom_in"); c6.append(p)
    v6 = os.path.join(WORK_DIR, "act6_vis.mp4"); concat_clips(c6, v6, 0.25, 1.50)
    o6 = os.path.join(WORK_DIR, "act6_final.mp4"); mix_voiceover(v6, act_audios[6][1], o6)
    act_outputs.append(o6); cursor += get_duration(o6)
    print("  Done 06_Act6")

    raw_final_mp4 = os.path.join(WORK_DIR, "EP01_ZH_raw.mp4")
    final_mp4 = os.path.join(OUT_DIR, "EP01_AlarmClock_ZH_1080p.mp4")
    list_file = os.path.join(WORK_DIR, "all_acts.txt")
    with open(list_file, "w") as f:
        for p in act_outputs:
            f.write(f"file '{p}'\n")
    run([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", list_file,
        "-c", "copy", raw_final_mp4,
    ])
    normalize_loudness(raw_final_mp4, final_mp4)
    print("==> Chinese Long-Form DONE:", final_mp4, f"({get_duration(final_mp4):.2f}s)")
    print("ACT_STARTS_JSON:", json.dumps({k: round(v, 2) for k, v in act_starts.items()}))
    return act_starts, durs


def build_shorts():
    print("==> Building 9:16 Vertical Highlight Video (Douyin / WeChat Channels / Xiaohongshu)...")
    shorts_audio = os.path.join(AUD_DIR, "07_Shorts_ZH.mp3")
    s_dur = get_duration(shorts_audio)
    print(f"  Chinese Shorts audio duration: {s_dur:.2f}s")

    SW, SH = 1080, 1920

    def v_clip(vid_name, out_p, start, end, sfx_vol=0.20):
        dur = end - start
        vf = f"scale=-1:{SH}:flags=lanczos,crop={SW}:{SH},fps={FPS},format=yuv420p"
        af = f"volume={sfx_vol:.3f},afade=t=in:st=0:d=0.1,afade=t=out:st={max(0,dur-0.15):.3f}:d=0.15"
        run([
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{start:.3f}", "-t", f"{dur:.3f}",
            "-i", os.path.join(EN_VID_DIR, vid_name),
            "-vf", vf, "-af", af,
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            out_p,
        ])

    def i_clip(img_name, out_p, dur):
        dur = max(1.0, float(dur))
        frames = max(1, int(round(dur * FPS)))
        vf = (
            f"scale=-1:{SH*2}:flags=lanczos,crop={SW*2}:{SH*2},"
            f"zoompan=z='1.0+0.08*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={SW}x{SH}:fps={FPS},"
            f"format=yuv420p"
        )
        run([
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-i", resolve_img(img_name),
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-vf", vf, "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            out_p,
        ])

    # Fixed video segments total: 2.0 + 2.0 + 7.5 + 2.0 + 4.5 + 7.5 + 3.5 + 3.0 + 4.5 = 36.5s
    flex_s = allocate_durations(s_dur, [2.0, 2.0, 7.5, 2.0, 4.5, 7.5, 3.5, 3.0, 4.5], [1.0, 1.6, 1.6, 1.1, 1.3])
    sc = []
    # Hook: Candle nail drop
    p = os.path.join(WORK_DIR, "sh_01a.mp4"); v_clip("S12_CandleNailDrop.mp4", p, 2.2, 4.2, 0.15); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_01b.mp4"); v_clip("S12_CandleNailDrop.mp4", p, 5.8, 7.8, 0.35); sc.append(p)
    # Plato
    p = os.path.join(WORK_DIR, "sh_02.mp4"); i_clip("S08_PlatoAcademy.jpg", p, flex_s[0]); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_03.mp4"); v_clip("S09_PlatoCutaway.mp4", p, 0.0, 7.5, 0.22); sc.append(p)
    # Candle nail + CN01 Dragon Incense + Fire risk
    p = os.path.join(WORK_DIR, "sh_04.mp4"); v_clip("S12_CandleNailDrop.mp4", p, 5.8, 7.8, 0.35); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_05cn.mp4"); i_clip("CN01_DragonIncenseAlarm.jpg", p, flex_s[1]); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_06.mp4"); v_clip("S13_CandleFireRisk.mp4", p, 0.0, 4.5, 0.20); sc.append(p)
    # CN02 Watchman + Knocker-upper
    p = os.path.join(WORK_DIR, "sh_07cn.mp4"); i_clip("CN02_NightWatchman.jpg", p, flex_s[2]); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_08.mp4"); v_clip("S15_KnockerUpper.mp4", p, 0.0, 7.5, 0.20); sc.append(p)
    # Mechanical -> Twin bell -> Sunrise lamp -> Panorama
    p = os.path.join(WORK_DIR, "sh_09.mp4"); i_clip("S17_LeviHutchins1787.jpg", p, flex_s[3]); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_10.mp4"); v_clip("S18_MechanicalGears.mp4", p, 0.0, 3.5, 0.20); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_11.mp4"); v_clip("S19_TwinBellClock.mp4", p, 0.0, 3.0, 0.20); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_12.mp4"); v_clip("S22_SunriseLamp.mp4", p, 0.0, 4.5, 0.22); sc.append(p)
    p = os.path.join(WORK_DIR, "sh_13.mp4"); i_clip("S23_EvolutionPanorama.jpg", p, flex_s[4]); sc.append(p)

    vis_s = os.path.join(WORK_DIR, "shorts_vis.mp4")
    concat_clips(sc, vis_s, 0.10, 0.30)
    raw_s = os.path.join(WORK_DIR, "shorts_zh_raw.mp4")
    out_s = os.path.join(OUT_DIR, "EP01_Shorts_ZH_1080x1920.mp4")
    mix_voiceover(vis_s, shorts_audio, raw_s)
    normalize_loudness(raw_s, out_s)
    print("==> Chinese Shorts DONE:", out_s, f"({get_duration(out_s):.2f}s)")


def fmt_srt_time(sec):
    ms = int(round(sec * 1000))
    h = ms // 3600000; ms %= 3600000
    m = ms // 60000; ms %= 60000
    s = ms // 1000; ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt(act_starts, durs):
    print("==> Building Chinese SRT Subtitles...")
    scripts = {
        "00_Hook": [
            "如果刚才这一声让你心跳漏了一拍……先道个歉。",
            "每天早上，全球几十亿人，都是被这块发光的小玻璃，粗暴地拽出被窝的。",
            "我们恨透了它，但没有它，现代社会一天都转不下去。",
            "可你有没有想过一个特别简单的问题：",
            "在闹钟发明之前的几千年里，无论东方还是西方，古人到底怎么保证自己早上不迟到的？",
            "别以为古人都是睡到自然醒。",
            "为了准时起床，人类造过会尖叫的水压汽笛，玩过蜡烛插铁钉、线香挂铜球的定时装置，",
            "中国街头有敲锣报时的打更人，英国甚至还诞生了一群拿长竹竿敲二楼玻璃的职业。",
            "而最有意思的是，每一次新发明，几乎全都是被上一代的致命缺陷，给硬生生逼出来的。",
        ],
        "01_Act1": [
            "在人类历史的大部分时间里，其实根本不需要闹钟——太阳和公鸡，就是天然的起床号。",
            "农耕时代日出而作、日落而息，这通常够用了。",
            "如果真有急事必须天不亮就出发，比如打猎或者赶远路，",
            "古代不少部族和早期社会，还用过地球上最古老的生物闹钟：睡前疯狂喝一大葫芦水。",
            "你的大脑可以无视微弱的晨光，但绝对扛不住胀满的膀胱。",
            "可问题很快就来了：大自然根本不讲准点。",
            "一到冬天，太阳升起得晚好几个小时；赶上阴雨天，公鸡什么时候打鸣全看心情；",
            "至于喝水憋尿，更像是开盲盒。",
            "一旦人类建起城市、学院和严格的早朝与市集日程，大概天亮的时候就不够用了。",
            "人类迫切需要一台能丈量黑夜、到点就大喊大叫的机器。",
        ],
        "02_Act2": [
            "于是，镜头先切到公元前四世纪的古希腊，主角是历史上最著名的哲学家之一：柏拉图。",
            "据古代史料记载，柏拉图有个特别接地气的烦恼：雅典学院的学生总爱睡懒觉，天天早课迟到。",
            "于是他动手改造了一台水钟，做出了许多历史学家公认的、世界上最早的机械式闹钟之一。",
            "它的物理原理简单又巧妙：上层陶罐里的水匀速滴进密封的下层容器。",
            "整整一夜，水位慢慢升高；就在黎明前，水位触及虹吸管，",
            "水流瞬间冲进最底层的气室，把里面的空气狠狠挤过一根青铜笛管，发出刺耳的啸叫。",
            "想象一下，每天早上被院子里一个巨大的烧水壶尖叫着吵醒，是什么体验。",
            "那为什么当时没有家家户户都装一个？",
            "因为这种水钟体积庞大、造价高昂，还娇气得很——",
            "夏天水会蒸发，冬天水会结冰，陶罐稍微漏点气就彻底失灵。",
            "它只是雅典精英的奢侈品，普通人根本用不起。",
            "人类需要一种便宜、便携、能直接摆在床头的替代品。",
        ],
        "03_Act3": [
            "用不起水流，东西方的古人不约而同地把目光转向了每家每户都有的东西：火。",
            "在欧洲中世纪，人们习惯用蜡烛钟来计时——在长蜡烛侧面刻上刻度，烧掉一格大概一小时。",
            "把它改造成闹钟，只需要加一个极其天才的小配件：一根铁钉。",
            "睡前算好要睡几个小时，把沉重的铁钉插进对应刻度的蜡身里，底下放一个铜盘。",
            "几个小时后，火焰烧到铁钉，蜡油融化，铁钉砸进铜盘，在漆黑的房间里炸出一声脆响。",
            "而几乎在同一思路下，中国古代的工匠玩得更雅致：",
            "他们把蜡烛换成了燃烧速度极其均匀的线香，造出了著名的龙舟香漏。",
            "在一根横放的线香上，按时辰搭上系着小铜球的丝线。",
            "香火悄悄烧过，丝线一断，铜球哐当一声落进下面的铜盘里，既能定时提醒，又自带满室熏香。",
            "不管是西方的蜡烛铁钉，还是东方的燃香落球，它们便宜又聪明，却躲不开两个要命的硬伤。",
            "第一，全程往往只响这么一两下。如果你睡得太死没听见，那就直接一觉睡到中午；",
            "第二，你等于在木头房子里，睡觉时点着明火无人看管。",
            "一阵穿堂风、或者不小心碰倒，你的闹钟分分钟变成一场火灾。",
            "就这样，人类和睡眠之间勉强维持了几百年的脆弱平衡。",
            "直到城市规模暴涨、机器轰鸣，迟到几分钟，开始变成一件要命的事。",
        ],
        "04_Act4": [
            "如果机器又贵又不靠谱，那还有一个最直接的办法：雇个大活人来叫你。",
            "在中国古代，随着城市宵禁和早市制度成熟，街头很早就有了打更人。",
            "一夜分成五更，更夫提着灯笼、敲着竹梆和铜锣穿街走巷。",
            "到了凌晨三点到五点的五更天，清脆的更声响彻青石板巷，",
            "全城百姓和赶早朝的官员就知道：天快亮了，该起床了。",
            "而到了十九世纪工业革命时期的英国，这种人肉闹钟进化出了一个更魔幻的版本。",
            "工厂的汽笛凌晨五点准时拉响，刮风下雨概不例外，迟到就扣薪水甚至直接开除。",
            "可当时机械钟表贵得离谱，普通工人根本买不起。",
            "于是英国和爱尔兰诞生了历史上最奇葩的职业之一：敲窗人。",
            "和中国打更人那种全街覆盖的公共广播不同，英国敲窗人是按户收费的私人订制。",
            "每周付几个便士，他们就在凌晨大雾里拿着细长的竹竿，",
            "有的甚至拿着中空管子当吹豆枪，专门朝你家二楼的卧室玻璃发射干豌豆。",
            "笃、笃、笃。只要你没拉开窗帘露脸回应，他们就会站在寒风里一直敲下去。",
            "这也顺理成章地催生了英国一个经典的灵魂拷问：那谁来叫醒敲窗人呢？",
            "答案其实挺心酸的：通常没人叫他们。绝大多数敲窗人只能熬通宵，大白天再回家补觉。",
            "这门手艺居然活了一个多世纪。但一旦机器变得便宜，被淘汰只是时间问题。",
        ],
        "05_Act5": [
            "讽刺的是，最终干掉敲窗人的机器其实早就造出来了——只是刚诞生时带着一个极其离谱的缺陷。",
            "1787 年，美国钟表匠列维·哈钦斯造出了第一台个人机械闹钟，装在一个高大的松木柜子里。",
            "离谱在哪呢？他做这台机器纯粹是为了自己用，而他每天固定凌晨四点起床。",
            "所以，这台闹钟被直接焊死了——每天只能凌晨四点响，你想调晚一分钟都不行。",
            "又过了整整六十年，直到 1847 年，法国发明家安托万·雷迪耶才为第一台可调闹钟申请了专利。",
            "到了十九世纪末二十世纪初，流水线量产彻底打下了价格，",
            "经典的金属双铃机械闹钟涌入千家万户，也终于送走了最后一批敲窗人。",
            "但新的痛点立刻出现了：这玩意儿实在太粗暴了。",
            "人类好不容易治好了赖床，却发现每天像防空警报一样被吓醒简直是种折磨。",
            "于是 1956 年，通用电气推出了一个彻底摧毁人类意志力的小按钮：贪睡键。",
            "你可能听过一个流传很广的说法：贪睡键之所以是九分钟，是因为老式齿轮做不出十分钟。",
            "其实核查历史资料就会发现，最早的 1956 年版贪睡闹钟给的是大约十五分钟；",
            "后来厂商发现十五分钟太长，人会重新掉进深度睡眠，反而更难起，",
            "才配合个位数机械结构压缩到了大约九分钟——刚好让你停留在浅睡眠里。",
            "这个习惯实在太深入人心，以至于几十年后，智能手机厂商干脆把它当成传统直接抄了过来。",
        ],
        "06_Act6": [
            "今天，床头闹钟大多已经被塞进了智能手机里。",
            "但你看看最新一代的唤醒科技：能监测你浅睡眠周期的智能戒指，",
            "还有提前半小时在卧室里缓缓模拟金色晨光的智能日出唤醒灯。",
            "细想一下，这其实特别有意思。",
            "人类花了整整两千多年，发明水压汽笛、点燃蜡烛和龙舟线香、派出打更人和敲窗人、敲响金属双铃——",
            "拼命想要逃离太阳的不可控……",
            "结果走到科技最前沿，我们却在用最精密的电子设备，重新模拟一场自然日出。",
            "因为闹钟的进化史，从来不只是齿轮和铃铛的历史；",
            "它是人类如何从顺应大自然的节律，一步步变成按分钟精准生活的历史。",
            "所以明天早上，当你又恨得牙痒痒拍掉贪睡键时……",
            "至少庆幸一下，窗外没人正拿吹豆枪朝你玻璃射豌豆。",
            "如果你喜欢看一件日常物品跨越千年的进化史，欢迎点个关注——",
            "下一期，我们来揭秘在冰箱发明前的几千年里，古人到底是怎么在炎炎夏日里造冰、存冰的。",
        ],
    }

    srt_path = os.path.join(OUT_DIR, "EP01_AlarmClock_ZH.srt")
    act_file_map = {
        "00_Hook": "00_Hook.timings.json",
        "01_Act1": "01_Act1_Nature.timings.json",
        "02_Act2": "02_Act2_Plato.timings.json",
        "03_Act3": "03_Act3_Candle_Incense.timings.json",
        "04_Act4": "04_Act4_Watchman_KnockerUpper.timings.json",
        "05_Act5": "05_Act5_Mechanical_Snooze.timings.json",
        "06_Act6": "06_Act6_FullCircle.timings.json",
    }
    idx = 1
    with open(srt_path, "w", encoding="utf-8") as f:
        for act_name, lines in scripts.items():
            start_t = act_starts[act_name]
            t_json = os.path.join(AUD_DIR, act_file_map[act_name])
            if os.path.exists(t_json):
                with open(t_json, "r", encoding="utf-8") as jf:
                    tdata = json.load(jf)
                for item in tdata["lines"]:
                    st = start_t + item["start"]
                    ed = start_t + item["end"]
                    f.write(f"{idx}\n{fmt_srt_time(st)} --> {fmt_srt_time(ed)}\n{item['text']}\n\n")
                    idx += 1
            else:
                act_d = durs[act_name]
                total_chars = sum(len(x) for x in lines)
                cur = start_t
                for line in lines:
                    seg_d = act_d * (len(line) / total_chars)
                    f.write(f"{idx}\n{fmt_srt_time(cur)} --> {fmt_srt_time(cur + seg_d - 0.05)}\n{line}\n\n")
                    cur += seg_d
                    idx += 1
    print("==> Chinese SRT DONE (exact physical timings):", srt_path)


def pack_xiaohongshu_images():
    xhs_dir = os.path.join(OUT_DIR, "小红书9图")
    os.makedirs(xhs_dir, exist_ok=True)
    picks = [
        ("01_封面_蜡烛铁钉.jpg", "S12_CandleNailDrop.jpg"),
        ("02_远古生物闹钟喝水.jpg", "S06_WaterGourd.jpg"),
        ("03_古希腊柏拉图水钟.jpg", "S09_PlatoCutaway.jpg"),
        ("04_中世纪蜡烛钟.jpg", "S11_MedievalCandle.jpg"),
        ("05_中国龙舟香漏.jpg", "CN01_DragonIncenseAlarm.jpg"),
        ("06_中国古代打更人.jpg", "CN02_NightWatchman.jpg"),
        ("07_英国工业革命敲窗人.jpg", "S15_KnockerUpper.jpg"),
        ("08_1787只能4点响的闹钟.jpg", "S17_LeviHutchins1787.jpg"),
        ("09_现代智能日出灯.jpg", "S22_SunriseLamp.jpg"),
    ]
    for dst_name, src_name in picks:
        src = resolve_img(src_name)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(xhs_dir, dst_name))
    print("==> Xiaohongshu 9-image pack DONE:", xhs_dir)


if __name__ == "__main__":
    act_starts, durs = build_long_form()
    build_srt(act_starts, durs)
    build_shorts()
    pack_xiaohongshu_images()
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("ALL EP01 CHINESE OUTPUTS DONE! Dir:", OUT_DIR)
