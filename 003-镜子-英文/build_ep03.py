#!/usr/bin/env python3
"""
EP03 Automated Video Assembly Pipeline (Python + FFmpeg + Swift Subtitles)
- Builds 1080p 24fps YouTube long-form video (EP03_BeforeMirrors_EN_1080p.mp4, ~8:04)
- Builds YouTube-ready English SRT subtitles (EP03_BeforeMirrors_EN.srt)
- Builds 53s 1080x1920 YouTube Shorts with burned-in editorial hard subtitles (EP03_Shorts_EN_1080x1920_SUB.mp4)
- Applies all 4 QA-logged glitch trims (S01, S09, S18, S20) and balances native SFX cleanly.
"""

import os
import json
import subprocess
import shutil

BASE = "/Users/hectorhe/万物进化/003-镜子-英文"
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
    print("==> Building EP03 Long-Form 1080p Video...")
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    act_audios = [
        ("00_Hook", os.path.join(AUD_DIR, "00_Hook.mp3")),
        ("01_Act1", os.path.join(AUD_DIR, "01_Act1_Obsidian.mp3")),
        ("02_Act2", os.path.join(AUD_DIR, "02_Act2_Bronze.mp3")),
        ("03_Act3", os.path.join(AUD_DIR, "03_Act3_Venice.mp3")),
        ("04_Act4", os.path.join(AUD_DIR, "04_Act4_Silver.mp3")),
        ("05_Act5", os.path.join(AUD_DIR, "05_Act5_JWST.mp3")),
        ("06_Act6", os.path.join(AUD_DIR, "06_Act6_ModernWorld.mp3")),
    ]
    durs = {name: get_duration(path) for name, path in act_audios}
    print("Audio durations:", {k: round(v, 2) for k, v in durs.items()})

    act_outputs = []
    act_starts = {}
    cursor = 0.0

    # --- ACT 00: HOOK (50.72s + 0.8s pre-roll + 0.6s breath = 52.12s) ---
    PRE_ROLL = 0.8
    d0 = durs["00_Hook"] + PRE_ROLL + 0.6
    act_starts["00_Hook"] = cursor + PRE_ROLL
    c0 = []
    # S01 FIXED: 0.0-6.5s ONLY (cuts out 7.4s cloth reflection glitch)
    p = os.path.join(WORK_DIR, "a0_01.mp4"); make_video_clip("S01_SteamMirrorHook.mp4", p, 0.0, 6.5, 0.25); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_02.mp4"); make_ken_burns("S01_SteamMirrorHook.jpg", 8.5, p, "zoom_in"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_03.mp4"); make_video_clip("S03_PuddleRipple.mp4", p, 0.0, 7.5, 0.20); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_04.mp4"); make_ken_burns("S05_ObsidianDarkFace.jpg", 6.5, p, "zoom_in"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_05.mp4"); make_ken_burns("S02_MuranoMidnightGondola.jpg", 6.5, p, "pan_right"); c0.append(p)
    p = os.path.join(WORK_DIR, "a0_06.mp4"); make_video_clip("S13_LiebigSilverReaction.mp4", p, 0.0, 6.5, 0.20); c0.append(p)
    rem = d0 - (6.5 + 8.5 + 7.5 + 6.5 + 6.5 + 6.5)
    p = os.path.join(WORK_DIR, "a0_07.mp4"); make_ken_burns("S19_MirrorEvolutionPanorama.jpg", rem, p, "pan_right"); c0.append(p)
    v0 = os.path.join(WORK_DIR, "act0_vis.mp4"); concat_clips(c0, v0, 0.20, 0.25)
    o0 = os.path.join(WORK_DIR, "act0_final.mp4"); mix_voiceover(v0, act_audios[0][1], o0, voice_delay_ms=int(PRE_ROLL * 1000))
    act_outputs.append(o0); cursor += get_duration(o0); print("  Done 00_Hook")

    # --- ACT 01: WATER & OBSIDIAN (64.24s + 0.8s breath = 65.04s) ---
    act_starts["01_Act1"] = cursor; d1 = durs["01_Act1"] + 0.8
    c1 = []
    p = os.path.join(WORK_DIR, "a1_01.mp4"); make_video_clip("S03_PuddleRipple.mp4", p, 0.0, 7.8, 0.22); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_02.mp4"); make_ken_burns("S03_PuddleRipple.jpg", 13.0, p, "zoom_in"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_03.mp4"); make_ken_burns("S04_ObsidianGrinding.jpg", 15.0, p, "pan_right"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_04.mp4"); make_ken_burns("S04_ObsidianGrinding.jpg", 11.0, p, "zoom_in_left"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_05.mp4"); make_ken_burns("S05_ObsidianDarkFace.jpg", d1 - 46.8, p, "zoom_in"); c1.append(p)
    v1 = os.path.join(WORK_DIR, "act1_vis.mp4"); concat_clips(c1, v1, 0.25, 0.25)
    o1 = os.path.join(WORK_DIR, "act1_final.mp4"); mix_voiceover(v1, act_audios[1][1], o1)
    act_outputs.append(o1); cursor += get_duration(o1); print("  Done 01_Act1")

    # --- ACT 02: BRONZE MIRRORS (77.04s + 0.8s breath = 77.84s) ---
    act_starts["02_Act2"] = cursor; d2 = durs["02_Act2"] + 0.8
    c2 = []
    p = os.path.join(WORK_DIR, "a2_01.mp4"); make_ken_burns("S06_EgyptianBronzeMirror.jpg", 12.0, p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_02.mp4"); make_video_clip("S06_EgyptianBronzeMirror.mp4", p, 0.0, 7.8, 0.22); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_03.mp4"); make_ken_burns("S06_EgyptianBronzeMirror.jpg", 14.0, p, "pan_left"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_04.mp4"); make_ken_burns("S07_TarnishedBronze.jpg", 16.0, p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_05.mp4"); make_ken_burns("S07_TarnishedBronze.jpg", 14.0, p, "zoom_out"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_06.mp4"); make_ken_burns("S08_MuranoIslandFortress.jpg", d2 - 63.8, p, "zoom_in"); c2.append(p)
    v2 = os.path.join(WORK_DIR, "act2_vis.mp4"); concat_clips(c2, v2, 0.25, 0.25)
    o2 = os.path.join(WORK_DIR, "act2_final.mp4"); mix_voiceover(v2, act_audios[2][1], o2)
    act_outputs.append(o2); cursor += get_duration(o2); print("  Done 02_Act2")

    # --- ACT 03: VENICE MURANO & VERSAILLES (108.80s + 0.8s breath = 109.60s) ---
    act_starts["03_Act3"] = cursor; d3 = durs["03_Act3"] + 0.8
    c3 = []
    p = os.path.join(WORK_DIR, "a3_01.mp4"); make_ken_burns("S08_MuranoIslandFortress.jpg", 14.0, p, "pan_right"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_02.mp4"); make_ken_burns("S09_MercuryAmalgamPour.jpg", 10.0, p, "zoom_in"); c3.append(p)
    # S09 FIXED: 3.8-7.8s ONLY (cuts out 2.8s background board pop-in)
    p = os.path.join(WORK_DIR, "a3_03.mp4"); make_video_clip("S09_MercuryAmalgamPour.mp4", p, 3.8, 7.8, 0.22); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_04.mp4"); make_ken_burns("S10_VenetianWonder.jpg", 16.0, p, "zoom_in_right"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_05.mp4"); make_ken_burns("S02_MuranoMidnightGondola.jpg", 14.0, p, "pan_left"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_06.mp4"); make_ken_burns("S11_VersaillesHallOfMirrors.jpg", 10.0, p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_07.mp4"); make_video_clip("S11_VersaillesHallOfMirrors.mp4", p, 0.0, 7.8, 0.22); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_08.mp4"); make_ken_burns("S12_MercuryPoisonedCraftsman.jpg", 16.0, p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_09.mp4"); make_ken_burns("S12_MercuryPoisonedCraftsman.jpg", d3 - 91.8, p, "zoom_out"); c3.append(p)
    v3 = os.path.join(WORK_DIR, "act3_vis.mp4"); concat_clips(c3, v3, 0.25, 0.25)
    o3 = os.path.join(WORK_DIR, "act3_final.mp4"); mix_voiceover(v3, act_audios[3][1], o3)
    act_outputs.append(o3); cursor += get_duration(o3); print("  Done 03_Act3")

    # --- ACT 04: 1835 LIEBIG SILVER MIRROR (58.40s + 0.8s breath = 59.20s) ---
    act_starts["04_Act4"] = cursor; d4 = durs["04_Act4"] + 0.8
    c4 = []
    p = os.path.join(WORK_DIR, "a4_01.mp4"); make_ken_burns("S13_LiebigSilverReaction.jpg", 10.0, p, "zoom_in"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_02.mp4"); make_video_clip("S13_LiebigSilverReaction.mp4", p, 0.0, 7.8, 0.24); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_03.mp4"); make_ken_burns("S14_FactorySilverMirrors.jpg", 14.0, p, "pan_right"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_04.mp4"); make_ken_burns("S15_OrdinaryHomeMirror.jpg", 14.0, p, "zoom_in"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_05.mp4"); make_ken_burns("S15_OrdinaryHomeMirror.jpg", d4 - 45.8, p, "zoom_out"); c4.append(p)
    v4 = os.path.join(WORK_DIR, "act4_vis.mp4"); concat_clips(c4, v4, 0.25, 0.25)
    o4 = os.path.join(WORK_DIR, "act4_final.mp4"); mix_voiceover(v4, act_audios[4][1], o4)
    act_outputs.append(o4); cursor += get_duration(o4); print("  Done 04_Act4")

    # --- ACT 05: ALUMINUM & JWST (65.44s + 0.8s breath = 66.24s) ---
    act_starts["05_Act5"] = cursor; d5 = durs["05_Act5"] + 0.8
    c5 = []
    p = os.path.join(WORK_DIR, "a5_01.mp4"); make_video_clip("S16_AluminumVacuumChamber.mp4", p, 0.0, 7.8, 0.22); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_02.mp4"); make_ken_burns("S16_AluminumVacuumChamber.jpg", 10.0, p, "zoom_out"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_03.mp4"); make_ken_burns("S17_JWSTUnfoldingSpace.jpg", 10.0, p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_04.mp4"); make_video_clip("S17_JWSTUnfoldingSpace.mp4", p, 0.0, 7.8, 0.22); c5.append(p)
    # S18 FIXED: 0.0-6.0s ONLY (cuts out 7.0s gold sheet split glitch)
    p = os.path.join(WORK_DIR, "a5_05.mp4"); make_video_clip("S18_GoldBerylliumCutaway.mp4", p, 0.0, 6.0, 0.22); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_06.mp4"); make_ken_burns("S18_GoldBerylliumCutaway.jpg", 12.0, p, "zoom_out"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_07.mp4"); make_ken_burns("S20_CosmicDawnReflection.jpg", d5 - 53.6, p, "zoom_in"); c5.append(p)
    v5 = os.path.join(WORK_DIR, "act5_vis.mp4"); concat_clips(c5, v5, 0.25, 0.25)
    o5 = os.path.join(WORK_DIR, "act5_final.mp4"); mix_voiceover(v5, act_audios[5][1], o5)
    act_outputs.append(o5); cursor += get_duration(o5); print("  Done 05_Act5")

    # --- ACT 06: FROM PUDDLES TO COSMOS + EP04 TEASER (51.76s + 2.6s outro hold = 54.36s) ---
    act_starts["06_Act6"] = cursor; d6 = durs["06_Act6"] + 2.6
    c6 = []
    # S20 FIXED: 0.0-4.8s ONLY (cuts out 5.6s secondary-mirror morph glitch)
    p = os.path.join(WORK_DIR, "a6_01.mp4"); make_video_clip("S20_CosmicDawnReflection.mp4", p, 0.0, 4.8, 0.22); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_02.mp4"); make_ken_burns("S19_MirrorEvolutionPanorama.jpg", 14.0, p, "pan_right"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_03.mp4"); make_ken_burns("S21_MorningMirrorCosmos.jpg", 15.0, p, "zoom_in"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_04.mp4"); make_ken_burns("S22_EP04LockTeaser.jpg", d6 - 33.8, p, "zoom_in"); c6.append(p)
    v6 = os.path.join(WORK_DIR, "act6_vis.mp4"); concat_clips(c6, v6, 0.25, 0.65)
    o6 = os.path.join(WORK_DIR, "act6_final.mp4"); mix_voiceover(v6, act_audios[6][1], o6)
    act_outputs.append(o6); cursor += get_duration(o6); print("  Done 06_Act6")

    final_mp4 = os.path.join(OUT_DIR, "EP03_BeforeMirrors_EN_1080p.mp4")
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
    print("==> Building 53s 9:16 YouTube Shorts + Burned-in Subtitles...")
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
    # 0-6.2s: Hook (S01 Steam mirror reveal, fixed <= 6.5s)
    p = os.path.join(WORK_DIR, "sh_01.mp4"); v_clip("S01_SteamMirrorHook.mp4", p, 0.0, 6.2, 0.22); sc.append(p)
    # 6.2-11.2s: Obsidian dark mirror
    p = os.path.join(WORK_DIR, "sh_02.mp4"); i_clip("S05_ObsidianDarkFace.jpg", p, 5.0); sc.append(p)
    # 11.2-17.2s: Egyptian bronze mirror
    p = os.path.join(WORK_DIR, "sh_03.mp4"); v_clip("S06_EgyptianBronzeMirror.mp4", p, 0.0, 6.0, 0.20); sc.append(p)
    # 17.2-21.2s: Venetian mercury pour (fixed 3.8-7.8s)
    p = os.path.join(WORK_DIR, "sh_04.mp4"); v_clip("S09_MercuryAmalgamPour.mp4", p, 3.8, 7.8, 0.20); sc.append(p)
    # 21.2-29.0s: Versailles Hall of Mirrors
    p = os.path.join(WORK_DIR, "sh_05.mp4"); v_clip("S11_VersaillesHallOfMirrors.mp4", p, 0.0, 7.8, 0.20); sc.append(p)
    # 29.0-36.8s: Liebig 1835 Silver mirror magic
    p = os.path.join(WORK_DIR, "sh_06.mp4"); v_clip("S13_LiebigSilverReaction.mp4", p, 0.0, 7.8, 0.22); sc.append(p)
    # 36.8-44.6s: JWST unfolding space
    p = os.path.join(WORK_DIR, "sh_07.mp4"); v_clip("S17_JWSTUnfoldingSpace.mp4", p, 0.0, 7.8, 0.20); sc.append(p)
    # 44.6-49.4s: Cosmic dawn reflection (fixed 0.0-4.8s)
    p = os.path.join(WORK_DIR, "sh_08.mp4"); v_clip("S20_CosmicDawnReflection.mp4", p, 0.0, 4.8, 0.20); sc.append(p)
    used = 6.2 + 5.0 + 6.0 + 4.0 + 7.8 + 7.8 + 7.8 + 4.8
    rem = max(2.0, s_dur - used)
    p = os.path.join(WORK_DIR, "sh_09.mp4"); i_clip("S19_MirrorEvolutionPanorama.jpg", p, rem); sc.append(p)

    vis_s = os.path.join(WORK_DIR, "shorts_vis.mp4")
    concat_clips(sc, vis_s, fade_in=0.10, fade_out=0.25)
    clean_s = os.path.join(OUT_DIR, "EP03_Shorts_EN_1080x1920.mp4")
    mix_voiceover(vis_s, shorts_audio, clean_s)

    # Render editorial subtitle PNG cards via Swift CoreGraphics
    sub_dir = os.path.join(WORK_DIR, "shorts_subs")
    os.makedirs(sub_dir, exist_ok=True)
    swift_src = os.path.join(WORK_DIR, "ep03_subs.swift")
    sub_lines = [
        ("For almost all of human history,", False),
        ("most people died never knowing\nwhat their own face looked like.", True),
        ("8,000 years ago, humans polished\npitch-black volcanic rock", False),
        ("just to glimpse a dark shadow.", False),
        ("Then ancient Egypt hammered\nbronze discs—", False),
        ("until humidity turned them\ngreen and foggy in days.", True),
        ("In the 1500s, Venice cracked it:\nclear glass + liquid mercury.", True),
        ("One mirror cost more\nthan a warship—", True),
        ("and Venice sent assassins after\nany glassmaker who escaped.", True),
        ("In 1835, a German chemistry trick\nusing liquid silver", False),
        ("ended the mercury poison and\nput a mirror in every home.", True),
        ("Today, that quest evolved into\nthe James Webb Space Telescope—", False),
        ("18 golden hexagons staring\n13 billion light-years across time.", True),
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
let font = NSFont(name: "HelveticaNeue-CondensedBlack", size: 64) ?? NSFont.boldSystemFont(ofSize: 60)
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
    run(["swiftc", swift_src, "-o", "/tmp/ep03_subs"])
    run(["/tmp/ep03_subs"])

    out_sub = os.path.join(OUT_DIR, "EP03_Shorts_EN_1080x1920_SUB.mp4")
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
    print("==> Building EP03 YouTube SRT Subtitles...")
    scripts = {
        "00_Hook": [
            "Every morning, before you even speak a word, you look straight into a pane of glass—and check your own face.",
            "It feels so ordinary we forget a surreal truth:",
            "for almost all of human history, most people lived their entire lives without ever truly knowing what they looked like.",
            "Which raises a strangely haunting question: Before modern mirrors existed... how did humans ever see their own face?",
            "To chase a clear reflection, Stone Age artisans polished razor-sharp volcanic rock.",
            "Renaissance Venice locked its mirror makers on an island—and sent assassins after anyone who tried to escape.",
            "And a 19th-century chemistry trick finally ended a deadly poison that was driving craftsmen mad.",
            "And just like every great invention, each breakthrough was forced into existence by the fatal flaw of the one before it.",
        ],
        "01_Act1": [
            "Humanity's very first mirror wasn't invented at all—it was still water.",
            "A quiet pond, a rainwater puddle, or a dark stone bowl filled to the brim.",
            "It worked... for about three seconds.",
            "The slightest breeze, a falling leaf, or even your own breath shattered your face into ripples.",
            "And you obviously couldn't carry a pond in your pocket.",
            "So around 6000 BCE—eight thousand years ago, in Neolithic Anatolia—",
            "humans built the earliest known manufactured mirrors out of obsidian, a pitch-black volcanic glass.",
            "Artisans spent countless hours grinding jagged volcanic rock with sand and abrasives until it turned glassy smooth.",
            "For the first time, you could hold your own reflection in your hand.",
            "Here was the catch: obsidian is jet black.",
            "Looking into it was like staring into a dark shadow—you could make out the outline of your head, maybe the glint of an eye, and almost nothing else.",
            "If humanity wanted a brighter reflection, stone wasn't going to cut it.",
        ],
        "02_Act2": [
            "Enter metallurgy. Between 4000 and 2900 BCE,",
            "craftsmen in ancient Mesopotamia and Egypt began hammering and polishing discs of copper and bronze—and later, for the ultra-wealthy, silver.",
            "In ancient Egypt, circular bronze mirrors were so treasured they were linked to the sun disk itself,",
            "fitted with carved ivory or wooden handles and buried beside their owners for the afterlife.",
            "Compared to black volcanic stone, polished bronze felt miraculous.",
            "You could finally see warm highlights, jewelry, and bold eye makeup.",
            "Until two infuriating flaws ruined the illusion.",
            "First, metal mirrors were heavy, tiny, and slightly warped—turning your face into a funhouse distortion.",
            "Second, bare copper and bronze tarnished relentlessly.",
            "Within days of touching humid air, the shiny disc oxidized into a dull, murky green-brown slab.",
            "To see yourself clearly, you had to scrub it constantly with sand or pumice—which slowly scratched the surface right back to fog.",
            "For four thousand years, humanity was stuck staring at blurry, fading reflections.",
            "The only fix was to trap a brilliant metal surface behind crystal-clear glass, where air could never touch it.",
        ],
        "03_Act3": [
            "That breakthrough happened in Venice—and it sparked one of the wildest industrial espionage wars in history.",
            "Starting in 1291, the Venetian Republic forced all its glassmakers onto the isolated island of Murano.",
            "Officially, it was to prevent fires. In reality, it was a gilded prison to guard Venice's most lucrative state secret.",
            "By the early 1500s, Murano artisans perfected a breathtaking technique:",
            "they laid down a sheet of flat tin foil, poured liquid mercury over it to form a dazzling tin-mercury amalgam,",
            "and slid a pane of ultra-clear Venetian glass on top.",
            "For the first time in human history, a mirror showed a razor-sharp, lifelike face.",
            "People wept seeing themselves clearly for the first time.",
            "A single Venetian mirror could cost more than a Renaissance masterpiece—or an entire warship.",
            "Venice protected that monopoly with brutal laws. Any glassmaker who fled abroad had his family imprisoned.",
            "If he still refused to return, the Senate sent assassins to kill him.",
            "In the 1660s, France's King Louis XIV grew furious at draining his treasury to Venice.",
            "His finance minister launched a daring covert operation—smuggling Murano glassmakers out of Italy under French royal protection.",
            "Their stolen craft built the dazzling Hall of Mirrors at Versailles,",
            "lined with 357 massive mirrors that shattered Venice's monopoly forever.",
            "Yet the Venetian method still carried two fatal flaws:",
            "mirrors remained astronomically expensive—and worse, they were slowly killing the men who made them.",
            "Breathing mercury vapor day after day gave mirror makers violent tremors, rotting teeth, and permanent brain damage.",
            "Humanity needed a mirror without poison.",
        ],
        "04_Act4": [
            "Salvation arrived in 1835, from a German chemist named Justus von Liebig.",
            "Working in his laboratory, Liebig discovered a remarkably clean chemical reaction:",
            "by pouring a liquid solution of silver nitrate and a reducing sugar onto clean glass,",
            "a microscopic layer of pure metallic silver bonded straight to the surface—automatically, evenly, and with zero mercury.",
            "No toxic fumes. No shaking hands. No secret island monopoly.",
            "Within decades, factories were mass-producing crystal-clear silvered mirrors at a fraction of the old cost.",
            "For the very first time in three hundred thousand years of human history,",
            "ordinary people—not just kings and nobles—knew exactly what their own face looked like.",
            "It quietly reshaped human psychology, grooming, self-portraits, and even architecture.",
            "Suddenly, a clear reflection wasn't a royal treasure. It was just a piece of furniture on the wall.",
        ],
        "05_Act5": [
            "Once humanity mastered mirrors, we realized they weren't just for looking at ourselves—they were for bending light itself.",
            "Modern household mirrors swapped silver for ultra-thin vacuum-coated aluminum, cheaper and tougher than ever.",
            "Meanwhile, scientists pushed mirror engineering to the edge of physics—building lasers, microscopes, and giant telescopes.",
            "And the ultimate descendant of that 8,000-year-old piece of black volcanic rock is floating a million miles from Earth right now:",
            "the James Webb Space Telescope.",
            "Its primary mirror isn't glass at all.",
            "It's 18 hexagonal segments of ultra-lightweight beryllium, coated in a microscopic layer of 24-karat gold just 100 nanometers thick—about six hundred atoms deep.",
            "Across twenty-five square meters of mirror, the entire telescope uses less than 50 grams of gold—roughly the weight of a single golf ball.",
            "Why gold instead of silver? Because silver fades in the deep infrared light stretched across an expanding universe—while gold reflects infrared almost perfectly.",
        ],
        "06_Act6": [
            "Think about that journey.",
            "Eight thousand years ago, we couldn't even look at our own nose without a breeze erasing it from a puddle.",
            "Today, a golden mirror we built out of pure chemistry and physics is staring more than 13 billion light-years back in time—",
            "showing humanity the reflection of the universe's very first galaxies.",
            "All because we refused to settle for a blurry image.",
            "So tomorrow morning, when you wipe the steam off your bathroom mirror...",
            "remember it took volcanic rock, Venetian assassins, and a 19th-century chemistry lab just to show you who's looking back.",
            "If you love uncovering the hidden evolution of everyday things, subscribe—",
            "next time, we're unlocking the surprising history of locks and keys,",
            "and how a 4,000-year-old ancient Egyptian wooden contraption invented the exact same mechanism still guarding your front door today.",
        ],
    }
    srt_path = os.path.join(OUT_DIR, "EP03_BeforeMirrors_EN.srt")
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
    print("ALL EP03 DONE! Outputs in:", OUT_DIR)
