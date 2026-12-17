#!/usr/bin/env python3
"""
EP06 Automated Video Assembly Pipeline (Python + FFmpeg + Swift Subtitles)
- Builds 1080p 24fps YouTube long-form video (EP06_BeforeGlasses_EN_1080p.mp4, ~8:31, strictly >= 8:00)
- Builds YouTube-ready English SRT subtitles (EP06_BeforeGlasses_EN.srt)
- Builds ~49s 1080x1920 YouTube Shorts clean master + burned-in hard subtitles (EP06_Shorts_EN_1080x1920_SUB.mp4)
- Applies exact visual-QA trims:
  * S07: 0.0-4.6s (cuts 5s+ spurious temple arms & candle)
  * S09: 0.0-3.2s (cuts 3.5s+ impossible second bounce-up)
  * S15: 5.6-7.8s + 2K still (cuts 1.5-5.0s third hand)
  * S17: 0.0-1.8s + 2K still (cuts 2.5s+ glass shell inflation)
  * S01, S04, S05, S12 (silent), S18, S20: 100% clean full-length!
"""

import os
import json
import subprocess
import shutil

BASE = "/Users/hectorhe/万物进化/006-眼镜-英文"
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


def has_audio(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0", path]
    ).decode().strip()
    return bool(out)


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
    if has_audio(vid_path):
        af = f"volume={sfx_vol:.3f},afade=t=in:st=0:d=0.12,afade=t=out:st={max(0, dur - 0.20):.3f}:d=0.20"
        run([
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", vid_path,
            "-vf", vf, "-af", af,
            "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            out_path
        ])
    else:
        run([
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", vid_path,
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-map", "0:v:0", "-map", "1:a:0",
            "-vf", vf, "-t", f"{dur:.3f}",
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
    print("==> Building EP06 Long-Form 1080p Video...")
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    act_audios = [
        ("01_Act1", os.path.join(AUD_DIR, "01_Act1_Hook.mp3")),
        ("02_Act2", os.path.join(AUD_DIR, "02_Act2_ReadingStones.mp3")),
        ("03_Act3", os.path.join(AUD_DIR, "03_Act3_RivetSpectacles.mp3")),
        ("04_Act4", os.path.join(AUD_DIR, "04_Act4_TempleArms.mp3")),
        ("05_Act5", os.path.join(AUD_DIR, "05_Act5_Bifocals.mp3")),
        ("06_Act6", os.path.join(AUD_DIR, "06_Act6_ContactsAndLasik.mp3")),
        ("07_Act7", os.path.join(AUD_DIR, "07_Act7_ModernAndTeaser.mp3")),
    ]
    durs = {name: get_duration(path) for name, path in act_audios}
    print("Audio durations:", {k: round(v, 2) for k, v in durs.items()})

    act_outputs = []
    act_starts = {}
    cursor = 0.0

    # --- ACT 01: HOOK (~45.20s + 0.8s pre-roll + 0.6s breath = 46.60s) ---
    PRE_ROLL = 0.8
    d1 = durs["01_Act1"] + PRE_ROLL + 0.6
    act_starts["01_Act1"] = cursor + PRE_ROLL
    c1 = []
    p = os.path.join(WORK_DIR, "a1_01.mp4"); make_video_clip("S01_BlurryStreetHook.mp4", p, 0.0, 7.8, 0.20); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_02.mp4"); make_ken_burns("S01_BlurryStreetHook.jpg", 8.0, p, "zoom_in"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_03.mp4"); make_ken_burns("S02_AgingWatchmaker.jpg", 12.0, p, "zoom_in"); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_04.mp4"); make_video_clip("S05_MonkReadingStone.mp4", p, 0.0, 7.8, 0.18); c1.append(p)
    p = os.path.join(WORK_DIR, "a1_05.mp4"); make_ken_burns("S21_OpticalEvolutionTimeline.jpg", d1 - 35.6, p, "pan_right"); c1.append(p)
    v1 = os.path.join(WORK_DIR, "act1_vis.mp4"); concat_clips(c1, v1, 0.20, 0.25)
    o1 = os.path.join(WORK_DIR, "act1_final.mp4"); mix_voiceover(v1, act_audios[0][1], o1, voice_delay_ms=int(PRE_ROLL * 1000))
    act_outputs.append(o1); cursor += get_duration(o1); print("  Done 01_Act1")

    # --- ACT 02: READING STONES & ALHAZEN (~84.72s + 0.7s = 85.42s) ---
    act_starts["02_Act2"] = cursor; d2 = durs["02_Act2"] + 0.7
    c2 = []
    p = os.path.join(WORK_DIR, "a2_01.mp4"); make_ken_burns("S03_RomanWaterGlobe.jpg", 14.0, p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_02.mp4"); make_video_clip("S04_CairoOpticsStudy.mp4", p, 0.0, 7.8, 0.20); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_03.mp4"); make_ken_burns("S04_CairoOpticsStudy.jpg", 14.0, p, "zoom_out"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_04.mp4"); make_video_clip("S05_MonkReadingStone.mp4", p, 0.0, 7.8, 0.20); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_05.mp4"); make_ken_burns("S05_MonkReadingStone.jpg", 13.0, p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_06.mp4"); make_ken_burns("S06_ReadingStonePainPoint.jpg", 14.0, p, "zoom_in"); c2.append(p)
    p = os.path.join(WORK_DIR, "a2_07.mp4"); make_ken_burns("S06_ReadingStonePainPoint.jpg", d2 - 70.6, p, "zoom_out"); c2.append(p)
    v2 = os.path.join(WORK_DIR, "act2_vis.mp4"); concat_clips(c2, v2, 0.25, 0.25)
    o2 = os.path.join(WORK_DIR, "act2_final.mp4"); mix_voiceover(v2, act_audios[1][1], o2)
    act_outputs.append(o2); cursor += get_duration(o2); print("  Done 02_Act2")

    # --- ACT 03: 1286 ITALIAN RIVET SPECTACLES (~88.08s + 0.7s = 88.78s) ---
    act_starts["03_Act3"] = cursor; d3 = durs["03_Act3"] + 0.7
    c3 = []
    # S07 QA trim: 0.0-4.6s (cuts 5s+ spurious temple arms & candle)
    p = os.path.join(WORK_DIR, "a3_01.mp4"); make_video_clip("S07_VeniceGlassWorkshop.mp4", p, 0.0, 4.6, 0.20); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_02.mp4"); make_ken_burns("S07_VeniceGlassWorkshop.jpg", 13.0, p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_03.mp4"); make_ken_burns("S08_RivetSpectaclesClose.jpg", 16.0, p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_04.mp4"); make_ken_burns("S08_RivetSpectaclesClose.jpg", 12.0, p, "zoom_out"); c3.append(p)
    # S09 QA trim: 0.0-3.2s (cuts 3.5s+ impossible second bounce-up)
    p = os.path.join(WORK_DIR, "a3_05.mp4"); make_video_clip("S09_PinchingNoseFall.mp4", p, 0.0, 3.2, 0.22); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_06.mp4"); make_ken_burns("S09_PinchingNoseFall.jpg", 14.0, p, "zoom_in"); c3.append(p)
    p = os.path.join(WORK_DIR, "a3_07.mp4"); make_ken_burns("S10_ConcaveVsConvex.jpg", d3 - 62.8, p, "pan_right"); c3.append(p)
    v3 = os.path.join(WORK_DIR, "act3_vis.mp4"); concat_clips(c3, v3, 0.25, 0.25)
    o3 = os.path.join(WORK_DIR, "act3_final.mp4"); mix_voiceover(v3, act_audios[2][1], o3)
    act_outputs.append(o3); cursor += get_duration(o3); print("  Done 03_Act3")

    # --- ACT 04: 1727 TEMPLE ARMS (~66.88s + 0.7s = 67.58s) ---
    act_starts["04_Act4"] = cursor; d4 = durs["04_Act4"] + 0.7
    c4 = []
    p = os.path.join(WORK_DIR, "a4_01.mp4"); make_ken_burns("S11_AwkwardStrapsPinceNez.jpg", 15.0, p, "pan_right"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_02.mp4"); make_ken_burns("S11_AwkwardStrapsPinceNez.jpg", 10.0, p, "zoom_in"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_03.mp4"); make_video_clip("S12_LondonTempleArms.mp4", p, 0.0, 7.8, 0.20); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_04.mp4"); make_ken_burns("S12_LondonTempleArms.jpg", 14.0, p, "zoom_in"); c4.append(p)
    p = os.path.join(WORK_DIR, "a4_05.mp4"); make_ken_burns("S13_NewspaperCrowdGlasses.jpg", d4 - 46.8, p, "pan_left"); c4.append(p)
    v4 = os.path.join(WORK_DIR, "act4_vis.mp4"); concat_clips(c4, v4, 0.25, 0.25)
    o4 = os.path.join(WORK_DIR, "act4_final.mp4"); mix_voiceover(v4, act_audios[3][1], o4)
    act_outputs.append(o4); cursor += get_duration(o4); print("  Done 04_Act4")

    # --- ACT 05: 1784 BENJAMIN FRANKLIN BIFOCALS (~67.28s + 0.7s = 67.98s) ---
    act_starts["05_Act5"] = cursor; d5 = durs["05_Act5"] + 0.7
    c5 = []
    p = os.path.join(WORK_DIR, "a5_01.mp4"); make_ken_burns("S14_ParisDinnerJuggling.jpg", 16.0, p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_02.mp4"); make_ken_burns("S14_ParisDinnerJuggling.jpg", 10.0, p, "pan_right"); c5.append(p)
    # S15 QA trim: spotless 2K still + clean 5.6-7.8s tail (cuts 1.5-5.0s third hand)
    p = os.path.join(WORK_DIR, "a5_03.mp4"); make_ken_burns("S15_SlicingLensesBifocal.jpg", 13.0, p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_04.mp4"); make_video_clip("S15_SlicingLensesBifocal.mp4", p, 5.6, 7.8, 0.18); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_05.mp4"); make_ken_burns("S16_BifocalPerspective.jpg", 14.0, p, "zoom_in"); c5.append(p)
    p = os.path.join(WORK_DIR, "a5_06.mp4"); make_ken_burns("S16_BifocalPerspective.jpg", d5 - 55.2, p, "zoom_out"); c5.append(p)
    v5 = os.path.join(WORK_DIR, "act5_vis.mp4"); concat_clips(c5, v5, 0.25, 0.25)
    o5 = os.path.join(WORK_DIR, "act5_final.mp4"); mix_voiceover(v5, act_audios[4][1], o5)
    act_outputs.append(o5); cursor += get_duration(o5); print("  Done 05_Act5")

    # --- ACT 06: 1888 GLASS CONTACTS, 1961 HYDROGEL & LASIK (~79.92s + 0.7s = 80.62s) ---
    act_starts["06_Act6"] = cursor; d6 = durs["06_Act6"] + 0.7
    c6 = []
    # S17 QA trim: 0.0-1.8s + spotless 2K still (cuts 2.5s+ glass shell inflation)
    p = os.path.join(WORK_DIR, "a6_01.mp4"); make_video_clip("S17_BlownGlassContact.mp4", p, 0.0, 1.8, 0.20); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_02.mp4"); make_ken_burns("S17_BlownGlassContact.jpg", 16.0, p, "zoom_in"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_03.mp4"); make_video_clip("S18_KitchenTableHydrogel.mp4", p, 0.0, 7.8, 0.22); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_04.mp4"); make_ken_burns("S18_KitchenTableHydrogel.jpg", 14.0, p, "zoom_out"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_05.mp4"); make_ken_burns("S19_SoftLensFingertip.jpg", 15.0, p, "zoom_in"); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_06.mp4"); make_video_clip("S20_LasikLaserBeam.mp4", p, 0.0, 7.8, 0.20); c6.append(p)
    p = os.path.join(WORK_DIR, "a6_07.mp4"); make_ken_burns("S20_LasikLaserBeam.jpg", d6 - 62.4, p, "zoom_out"); c6.append(p)
    v6 = os.path.join(WORK_DIR, "act6_vis.mp4"); concat_clips(c6, v6, 0.25, 0.25)
    o6 = os.path.join(WORK_DIR, "act6_final.mp4"); mix_voiceover(v6, act_audios[5][1], o6)
    act_outputs.append(o6); cursor += get_duration(o6); print("  Done 06_Act6")

    # --- ACT 07: THOUSAND-YEAR CHAIN + EP07 NAVIGATION TEASER (~71.52s + 2.5s outro = 74.02s) ---
    act_starts["07_Act7"] = cursor; d7 = durs["07_Act7"] + 2.5
    c7 = []
    p = os.path.join(WORK_DIR, "a7_01.mp4"); make_ken_burns("S21_OpticalEvolutionTimeline.jpg", 18.0, p, "pan_right"); c7.append(p)
    p = os.path.join(WORK_DIR, "a7_02.mp4"); make_video_clip("S01_BlurryStreetHook.mp4", p, 0.0, 7.8, 0.18); c7.append(p)
    p = os.path.join(WORK_DIR, "a7_03.mp4"); make_ken_burns("S19_SoftLensFingertip.jpg", 16.0, p, "zoom_out"); c7.append(p)
    p = os.path.join(WORK_DIR, "a7_04.mp4"); make_ken_burns("S21_OpticalEvolutionTimeline.jpg", 12.0, p, "pan_left"); c7.append(p)
    p = os.path.join(WORK_DIR, "a7_05.mp4"); make_ken_burns("S22_EP07NavigationTeaser.jpg", d7 - 53.8, p, "zoom_in"); c7.append(p)
    v7 = os.path.join(WORK_DIR, "act7_vis.mp4"); concat_clips(c7, v7, 0.25, 0.65)
    o7 = os.path.join(WORK_DIR, "act7_final.mp4"); mix_voiceover(v7, act_audios[6][1], o7)
    act_outputs.append(o7); cursor += get_duration(o7); print("  Done 07_Act7")

    final_mp4 = os.path.join(OUT_DIR, "EP06_BeforeGlasses_EN_1080p.mp4")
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
    print("==> Building ~49s 9:16 YouTube Shorts + Burned-in Subtitles...")
    shorts_audio = os.path.join(AUD_DIR, "08_Shorts_EN.mp3")
    s_dur = get_duration(shorts_audio)
    print(f"  Shorts native audio duration: {s_dur:.2f}s (no speedup needed!)")

    SW, SH = 1080, 1920

    def v_clip(vid_name, out_p, start, end, sfx_vol=0.20):
        vid_path = os.path.join(VID_DIR, vid_name)
        dur = end - start
        vf = f"scale=-1:{SH}:flags=lanczos,crop={SW}:{SH},fps={FPS},format=yuv420p"
        if has_audio(vid_path):
            af = f"volume={sfx_vol:.3f},afade=t=in:st=0:d=0.1,afade=t=out:st={max(0,dur-0.15):.3f}:d=0.15"
            run([
                "ffmpeg", "-y", "-v", "error",
                "-ss", f"{start:.3f}", "-t", f"{dur:.3f}",
                "-i", vid_path,
                "-vf", vf, "-af", af,
                "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                out_p
            ])
        else:
            run([
                "ffmpeg", "-y", "-v", "error",
                "-ss", f"{start:.3f}", "-t", f"{dur:.3f}",
                "-i", vid_path,
                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                "-map", "0:v:0", "-map", "1:a:0",
                "-vf", vf, "-t", f"{dur:.3f}",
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
    # 0-6.0s: Blurry street hook
    p = os.path.join(WORK_DIR, "sh_01.mp4"); v_clip("S01_BlurryStreetHook.mp4", p, 0.0, 6.0, 0.20); sc.append(p)
    # 6.0-13.0s: Monk reading stone
    p = os.path.join(WORK_DIR, "sh_02.mp4"); v_clip("S05_MonkReadingStone.mp4", p, 0.0, 7.0, 0.20); sc.append(p)
    # 13.0-17.6s: 1286 Italian rivet spectacles (QA trimmed 0.0-4.6s)
    p = os.path.join(WORK_DIR, "sh_03.mp4"); v_clip("S07_VeniceGlassWorkshop.mp4", p, 0.0, 4.6, 0.20); sc.append(p)
    # 17.6-20.8s: No earpieces nose pinch (QA trimmed 0.0-3.2s)
    p = os.path.join(WORK_DIR, "sh_04.mp4"); v_clip("S09_PinchingNoseFall.mp4", p, 0.0, 3.2, 0.22); sc.append(p)
    # 20.8-27.8s: 1727 temple arms
    p = os.path.join(WORK_DIR, "sh_05.mp4"); v_clip("S12_LondonTempleArms.mp4", p, 0.0, 7.0, 0.20); sc.append(p)
    # 27.8-34.8s: 1784 Franklin bifocals still
    p = os.path.join(WORK_DIR, "sh_06.mp4"); i_clip("S16_BifocalPerspective.jpg", p, 7.0); sc.append(p)
    # 34.8-40.8s: Blown glass contact shell still
    p = os.path.join(WORK_DIR, "sh_07.mp4"); i_clip("S17_BlownGlassContact.jpg", p, 6.0); sc.append(p)
    used = 6.0 + 7.0 + 4.6 + 3.2 + 7.0 + 7.0 + 6.0
    rem = max(2.0, s_dur - used)
    # 40.8-48.9s: 1961 kitchen-table hydrogel spinner!
    p = os.path.join(WORK_DIR, "sh_08.mp4"); v_clip("S18_KitchenTableHydrogel.mp4", p, 0.0, min(7.8, rem), 0.22); sc.append(p)
    if rem > 7.8:
        p = os.path.join(WORK_DIR, "sh_09.mp4"); i_clip("S19_SoftLensFingertip.jpg", p, rem - 7.8); sc.append(p)

    vis_s = os.path.join(WORK_DIR, "shorts_vis.mp4")
    concat_clips(sc, vis_s, fade_in=0.10, fade_out=0.25)
    clean_s = os.path.join(OUT_DIR, "EP06_Shorts_EN_1080x1920.mp4")
    mix_voiceover(vis_s, shorts_audio, clean_s)

    sub_dir = os.path.join(WORK_DIR, "shorts_subs")
    os.makedirs(sub_dir, exist_ok=True)
    swift_src = os.path.join(WORK_DIR, "ep06_subs.swift")
    sub_lines = [
        ("Before glasses existed, how did\nbillions of blurry-eyed people survive?", True),
        ("In the 11th century, medieval monks\nplaced crystal domes onto books.", False),
        ("Lift one an inch, and every word\nvanished into a blur.", True),
        ("Around 1286, Italian glassmakers linked\ntwo tiny lenses with an iron rivet.", False),
        ("Brilliant—except there were\nno earpieces!", True),
        ("You had to pinch them onto your nose\nuntil 1727, when temple arms freed our hands.", False),
        ("Then in 1784, Benjamin Franklin sliced\nboth lenses in half to invent bifocals.", True),
        ("From glass shells that suffocated eyes\nto soft lenses spun on a toy motor—", False),
        ("Watch the full story linked below!", True),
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
    run(["swiftc", swift_src, "-o", "/tmp/ep06_subs"])
    run(["/tmp/ep06_subs"])

    out_sub = os.path.join(OUT_DIR, "EP06_Shorts_EN_1080x1920_SUB.mp4")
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
    print("==> Building EP06 YouTube SRT Subtitles...")
    scripts = {
        "01_Act1": [
            "Imagine waking up tomorrow in a world where eyeglasses simply vanished.",
            "Street signs smear into color. Faces across the room blur out. Every book, phone, and contract turns unreadable.",
            "Today, over half of humanity relies on lenses to sharpen the world. Yet for ninety-nine percent of history, blurry vision had no cure.",
            "If you were a watchmaker, a scribe, or a scholar, turning forty meant watching your career melt out of focus.",
            "So how did billions of blurry-eyed humans survive before glasses?",
            "And how did a dome of polished quartz evolve into a lens you can slip straight onto your eyeball?",
            "The answer is a thousand-year relay race against one stubborn flaw in human biology.",
        ],
        "02_Act2": [
            "Before anyone balanced lenses on a nose, people tried whatever nature offered.",
            "Wealthy Romans peered through water-filled glass globes to magnify tiny letters, while some squinted through polished emeralds to soothe tired eyes.",
            "The real breakthrough arrived in eleventh-century Cairo.",
            "Arab scholar Ibn al-Haytham—known in Europe as Alhazen—wrote the landmark Book of Optics.",
            "For a thousand years, thinkers argued that eyes shot invisible beams outward to touch objects.",
            "Alhazen proved the opposite: light bounces off objects and enters the eye.",
            "He also showed how a curved slice of clear glass bends light to magnify whatever lies beneath it.",
            "Once translated into Latin, medieval European monks put his math to work.",
            "They ground quartz, rock crystal, and beryl into smooth domes called reading stones.",
            "Placed flat on parchment, a reading stone turned cramped ink into crisp, giant letters. For aging scribes, it felt like magic.",
            "Yet it carried a glaring pain point. A reading stone only worked when pressed flat against a page.",
            "Lift it an inch, and the image warped into nonsense. Sliding it word by word made your arm ache.",
            "Worse, it could never help you see across a room or recognize a face down the street.",
            "Humans needed lenses that could leave the desk and travel with the eyes.",
        ],
        "03_Act3": [
            "Around 1286, in northern Italy—near Pisa or the glassmaking hub of Venice—an unknown craftsman changed civilization.",
            "Instead of placing one heavy crystal on a page, he set two convex glass lenses into rings of wood, horn, or leather, and joined their handles with a single iron rivet.",
            "These were the first wearable glasses, called rivet spectacles.",
            "In 1305, Italian friar Giordano da Pisa praised them in a sermon, marveling that a craft under twenty years old was already the finest on earth.",
            "Overnight, aging artisans, merchants, and scholars gained decades of productive life.",
            "Historians even credit spectacles with accelerating the Renaissance, letting older minds keep reading, copying, and inventing.",
            "Yet early spectacles had two maddening flaws. First, they had no arms to stay on your face.",
            "Wearers pinched the bridge painfully onto their nose, held them up by hand, or tied silk ribbons weighted with tiny lead balls behind their ears.",
            "Sneeze once, and your expensive lenses shattered on the stone floor.",
            "Second, early convex lenses only curved outward to fix farsightedness. If you were nearsighted, anything past arm's length stayed a hopeless haze.",
            "It took another hundred and fifty years—until the mid-fifteenth century—before glassmakers ground inward-curving concave lenses, finally bringing distant horizons into sharp focus.",
        ],
        "04_Act4": [
            "For over four centuries after Italy's breakthrough, wearing glasses remained a balancing act.",
            "People tried leather straps, heavy metal headbands, and spring-loaded nose pinchers called pince-nez that left red dents on every bridge.",
            "Glasses worked, yet looked awkward enough that many hid them in public.",
            "Then, around 1727, London optician Edward Scarlett popularized a simple upgrade: rigid sidepieces called temple arms.",
            "Instead of gripping the nose like a vise, these straight rods reached back to press gently against the temples, ending in flat spiral loops.",
            "Soon, craftsmen added hinges and curved hooks that tucked behind the ears.",
            "For the first time in history, spectacles stayed put while you walked, worked, or leaned over a bench—completely hands-free.",
            "That tiny hinge turned eyewear from a clumsy desk tool into an everyday part of the human face.",
            "With cheaper glass and booming printed newspapers, glasses spread from royal courts to ordinary workshops.",
            "Yet wearing glasses all day quickly exposed a brand-new annoyance.",
        ],
        "05_Act5": [
            "By 1784, seventy-eight-year-old Benjamin Franklin was living in Paris as an American diplomat—and he was deeply annoyed.",
            "Like millions of older adults, he needed one pair of glasses to read a letter in his lap, and another pair to see a dinner guest across the table.",
            "Constantly swapping frames drove him mad. In a letter to a friend, he complained he could not tell what he was eating and who was speaking at the same time.",
            "So Franklin brought both pairs to a Parisian optician with a bold order: slice every lens straight across the middle, and mount half of each inside one frame.",
            "Distance glass went on top; reading glass went on the bottom.",
            "With a quick flick of the eyes—up for the room, down for the page—one pair did the job of two.",
            "Franklin had invented bifocals, boasting he could now follow French dinner chatter because he could watch people's lips while still seeing his plate.",
            "Bifocals ended the two-pair juggling act, yet one dream lingered.",
            "Glasses still fogged in rain, slipped down sweaty noses, and shattered during sports. What if we could ditch the frame altogether?",
        ],
        "06_Act6": [
            "That question sparked one of the wildest experiments in medical history.",
            "In 1888, German ophthalmologist Adolf Eugen Fick crafted the first working contact lenses—not from soft plastic, but from heavy blown glass.",
            "These giant scleral shells covered both the iris and most of the white of the eye. They sharpened sight, at a brutal price.",
            "Solid glass blocked oxygen from reaching the cornea, suffocating the eye. Wearers barely lasted two hours before burning pain and cloudy fog forced them out.",
            "Seventy years later, salvation arrived on a kitchen table in Prague.",
            "In 1961, Czech chemist Otto Wichterle invented a water-loving polymer called hydrogel. When officials cut his lab funding, he refused to quit.",
            "He built a spinning caster at home from a children's metal building set and a bicycle dynamo, spinning liquid gel into the first soft contact lenses.",
            "Because hydrogel absorbed water and let oxygen pass through, lenses finally felt weightless.",
            "Then, in the 1990s, vision correction went even further with LASIK.",
            "Instead of placing glass or gel before the eye, doctors used an ultraviolet excimer laser to vaporize microscopic layers of the cornea, sculpting a permanent lens directly into living tissue.",
        ],
        "07_Act7": [
            "Step back and look at that thousand-year chain. Every breakthrough solved one frustration and immediately exposed the next.",
            "Reading stones freed scribes from squint-inducing ink, but chained them to the desk. Italian rivet spectacles lifted lenses into the air, yet pinched noses in pain.",
            "Temple arms freed our hands, bifocals ended frame-swapping, hydrogel erased the frames, and lasers reshaped the eye itself.",
            "Today, engineers are pushing further, building liquid-crystal lenses that shift focus electronically and featherweight smart glasses that weave digital data into our field of view.",
            "The next time you slide on glasses or blink through soft contacts, remember the monks, glassmakers, diplomats, and kitchen-table rebels who fought for every crisp edge you see.",
            "Now that humans could see the horizon clearly, a bigger puzzle waited beyond the shore.",
            "Before GPS satellites orbited Earth, how did sailors cross pitch-black oceans without getting lost?",
            "From Polynesian stick charts and spinning iron needles to a wooden clock that conquered longitude, that is our story next time on Before It Existed. Subscribe so you do not miss it.",
        ],
    }
    srt_path = os.path.join(OUT_DIR, "EP06_BeforeGlasses_EN.srt")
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
    print("ALL EP06 DONE! Outputs in:", OUT_DIR)
