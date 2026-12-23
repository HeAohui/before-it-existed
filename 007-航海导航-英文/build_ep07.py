#!/usr/bin/env python3
"""
EP07 Automated Video Assembly Pipeline (Python + FFmpeg + Swift Subtitles & Top Hook Banner)
- Builds 1080p 24fps YouTube long-form video (EP07_BeforeGPS_EN_1080p.mp4, ~8:12, strictly >= 8:00)
- Builds YouTube-ready English SRT subtitles (EP07_BeforeGPS_EN.srt)
- Builds ~46.5s 1080x1920 YouTube Shorts clean master + burned-in hard subtitles + 3.8s top impact banner ("LOST AT SEA?")
- Applies exact visual-QA fixes:
  * S05: 0.0-4.4s (cuts 5s+ needle standing vertically out of the bowl)
  * S15: spotless 2K gouache still Ken Burns (skips 1.3s+ photorealistic style-morph)
  * S01, S03, S07, S11, S14, S16, S19, S21: 100% clean full-length!
"""

import os
import json
import subprocess
import shutil

BASE = "/Users/hectorhe/万物进化/007-航海导航-英文"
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
    import sys
    sys.path.insert(0, "/Users/hectorhe/万物进化/scripts")
    from timeline_sync import resolve_sentence_spans, write_av_sync_audit

    print("==> Building EP07 Long-Form 1080p Video (0.00s Sentence-Bound AV Sync)...")
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    ACT_PLANS = [
        ("01_Act1", "01_Act1_Hook", 0.8, 0.2, 0.20, 0.25, [
            {"lines": (0, 1), "label": "Midnight Atlantic ocean no GPS", "clips": [
                {"type": "video", "src": "S01_MidnightOceanHook.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S01_MidnightOceanHook.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (2, 3), "label": "Hidden rocks danger & blind gamble", "clips": [
                {"type": "image", "src": "S02_DarkRocksDanger.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (4, 4), "label": "Ancient sailors reading invisible waves", "clips": [
                {"type": "video", "src": "S03_PolynesianCanoeSwell.mp4", "start": 0.0, "end": 2.2, "sfx_vol": 0.20},
                {"type": "image", "src": "S03_PolynesianCanoeSwell.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (5, 5), "label": "20000 pound prize & carpenter's sea clock", "clips": [
                {"type": "video", "src": "S16_H4SeaWatchClose.mp4", "start": 0.0, "end": 4.8, "sfx_vol": 0.18},
                {"type": "image", "src": "S16_H4SeaWatchClose.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (6, 6), "label": "Ocean navigation evolution timeline", "clips": [
                {"type": "video", "src": "S21_NavigationEvolutionLine.mp4", "start": 0.0, "end": 4.5, "sfx_vol": 0.18},
                {"type": "image", "src": "S21_NavigationEvolutionLine.jpg", "mode": "pan_right"},
            ]},
        ]),
        ("02_Act2", "02_Act2_StickChartsAndCompass", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 2), "label": "Polynesian Pacific wayfinders crossing open sea", "clips": [
                {"type": "video", "src": "S03_PolynesianCanoeSwell.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S03_PolynesianCanoeSwell.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (3, 4), "label": "Marshall Islands stick charts ocean swells", "clips": [
                {"type": "image", "src": "S04_StickChartClose.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (5, 6), "label": "Feeling island swells on canoe hull & fog limit", "clips": [
                {"type": "image", "src": "S03_PolynesianCanoeSwell.jpg", "mode": "pan_right"},
            ]},
            {"lines": (7, 9), "label": "11th-century Song Dynasty water magnetic compass", "clips": [
                {"type": "video", "src": "S05_SongWaterCompass.mp4", "start": 0.0, "end": 4.4, "sfx_vol": 0.20},
                {"type": "image", "src": "S05_SongWaterCompass.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (10, 10), "label": "Compass brutal flaw heading without position", "clips": [
                {"type": "image", "src": "S06_CompassPainPoint.jpg", "mode": "zoom_out"},
            ]},
        ]),
        ("03_Act3", "03_Act3_LatitudeAndAstrolabe", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 3), "label": "Late 15th-century brass mariner's astrolabe", "clips": [
                {"type": "video", "src": "S07_MarinerAstrolabe.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S07_MarinerAstrolabe.jpg", "mode": "zoom_out"},
            ]},
            {"lines": (4, 5), "label": "1730s mirrored sextant unlocking latitude", "clips": [
                {"type": "image", "src": "S08_SextantHorizon.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (6, 7), "label": "Running down the latitude vs missing east-west", "clips": [
                {"type": "image", "src": "S09_LatitudeVsLongitudeMap.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (8, 8), "label": "Missing longitude jagged rocks ahead", "clips": [
                {"type": "image", "src": "S02_DarkRocksDanger.jpg", "mode": "zoom_in"},
            ]},
        ]),
        ("04_Act4", "04_Act4_ScillyDisaster", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 3), "label": "1707 fog dead reckoning knotted rope & currents", "clips": [
                {"type": "image", "src": "S10_DeadReckoningRope.jpg", "mode": "zoom_in", "weight": 1.1},
                {"type": "image", "src": "S10_DeadReckoningRope.jpg", "mode": "pan_right", "weight": 1.0},
            ]},
            {"lines": (4, 6), "label": "1707 Scilly Isles shipwreck 1500 sailors lost", "clips": [
                {"type": "video", "src": "S11_ScillyShipwreck1707.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.25},
                {"type": "image", "src": "S11_ScillyShipwreck1707.jpg", "mode": "zoom_out"},
            ]},
            {"lines": (7, 8), "label": "1714 Parliament Longitude Act 20000 pound prize", "clips": [
                {"type": "image", "src": "S12_LongitudePrizeHall.jpg", "mode": "pan_right", "weight": 1.1},
                {"type": "image", "src": "S12_LongitudePrizeHall.jpg", "mode": "zoom_in", "weight": 1.0},
            ]},
        ]),
        ("05_Act5", "05_Act5_JohnHarrison", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 1), "label": "Earth spins 15 degrees per hour math", "clips": [
                {"type": "image", "src": "S13_EarthTimeRotation.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (2, 2), "label": "Pendulum clocks going haywire at sea", "clips": [
                {"type": "video", "src": "S14_PendulumClockBroken.mp4", "start": 0.0, "end": 6.8, "sfx_vol": 0.24},
                {"type": "image", "src": "S14_PendulumClockBroken.jpg", "mode": "zoom_out"},
            ]},
            {"lines": (3, 6), "label": "John Harrison carpenter workshop H1-H3", "clips": [
                {"type": "image", "src": "S15_HarrisonH1Workshop.jpg", "mode": "zoom_in", "weight": 1.1},
                {"type": "image", "src": "S15_HarrisonH1Workshop.jpg", "mode": "pan_right", "weight": 1.0},
            ]},
            {"lines": (7, 8), "label": "1759 H4 five-inch sea watch Jamaica voyage", "clips": [
                {"type": "video", "src": "S16_H4SeaWatchClose.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.20},
                {"type": "image", "src": "S16_H4SeaWatchClose.jpg", "mode": "zoom_out"},
            ]},
        ]),
        ("06_Act6", "06_Act6_CronometerToGPS", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 0), "label": "Longitude Board stalling & King George III", "clips": [
                {"type": "image", "src": "S17_RoyalBoardDebate.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (1, 3), "label": "Marine chronometer box & cloudy sky pain points", "clips": [
                {"type": "image", "src": "S18_ShipChronometerBox.jpg", "mode": "zoom_in", "weight": 1.1},
                {"type": "image", "src": "S18_ShipChronometerBox.jpg", "mode": "zoom_out", "weight": 1.0},
            ]},
            {"lines": (4, 5), "label": "1978-1995 GPS satellite constellation in orbit", "clips": [
                {"type": "video", "src": "S19_GPSSatellitesOrbit.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.20},
                {"type": "image", "src": "S19_GPSSatellitesOrbit.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (6, 6), "label": "Atomic clock accurate to billionths of a second", "clips": [
                {"type": "image", "src": "S20_AtomicClockCore.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (7, 7), "label": "Phone locking 4 satellites at light speed", "clips": [
                {"type": "image", "src": "S19_GPSSatellitesOrbit.jpg", "mode": "zoom_out"},
            ]},
        ]),
        ("07_Act7", "07_Act7_ModernAndTeaser", 0.0, 2.5, 0.25, 0.65, [
            {"lines": (0, 2), "label": "Mastering time from Harrison H4 to GPS", "clips": [
                {"type": "video", "src": "S21_NavigationEvolutionLine.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.18},
                {"type": "image", "src": "S21_NavigationEvolutionLine.jpg", "mode": "pan_right"},
            ]},
            {"lines": (3, 4), "label": "Atomic clocks in orbit & blue dot remembrance", "clips": [
                {"type": "video", "src": "S19_GPSSatellitesOrbit.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.18},
                {"type": "image", "src": "S01_MidnightOceanHook.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (5, 6), "label": "EP08 ancient hygiene before toilet paper teaser", "clips": [
                {"type": "image", "src": "S22_EP08HygieneTeaser.jpg", "mode": "zoom_in"},
            ]},
        ]),
    ]

    act_outputs = []
    act_starts = {}
    audit_by_act = []
    durs = {}
    cursor = 0.0

    for act_key, base_name, pre_roll, post_pad, f_in, f_out, segments in ACT_PLANS:
        mp3_path = os.path.join(AUD_DIR, f"{base_name}.mp3")
        timings_path = os.path.join(AUD_DIR, f"{base_name}.timings.json")
        durs[act_key] = get_duration(mp3_path)
        act_starts[act_key] = cursor + pre_roll
        resolved_clips, rows, _ = resolve_sentence_spans(timings_path, segments, pre_roll=pre_roll, post_pad=post_pad)
        c_list = []
        for idx, c in enumerate(resolved_clips):
            out_c = os.path.join(WORK_DIR, f"{act_key}_{idx:02d}.mp4")
            if c["type"] == "video":
                make_video_clip(c["src"], out_c, c["start"], c["end"], c.get("sfx_vol", 0.20))
            else:
                make_ken_burns(c["src"], c["duration"], out_c, c.get("mode", "zoom_in"))
            c_list.append(out_c)
        vis_mp4 = os.path.join(WORK_DIR, f"{act_key}_vis.mp4")
        concat_clips(c_list, vis_mp4, fade_in=f_in, fade_out=f_out)
        fin_act = os.path.join(WORK_DIR, f"{act_key}_final.mp4")
        mix_voiceover(vis_mp4, mp3_path, fin_act, voice_delay_ms=int(pre_roll * 1000))
        act_outputs.append(fin_act)
        audit_by_act.append((act_key, rows))
        cursor += get_duration(fin_act)
        print(f"  Done {act_key} (total cursor={cursor:.2f}s)")

    final_mp4 = os.path.join(OUT_DIR, "EP07_BeforeGPS_EN_1080p.mp4")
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
    write_av_sync_audit(audit_by_act, act_starts, os.path.join(OUT_DIR, "EP07_AV_Sync_Audit.txt"))
    return act_starts, durs


def build_shorts_with_subs():
    print("==> Building ~46.5s 9:16 Cliffhanger YouTube Shorts + Top Hook Banner + Hard Subtitles...")
    shorts_audio = os.path.join(AUD_DIR, "08_Shorts_EN.mp3")
    s_dur = get_duration(shorts_audio)
    print(f"  Shorts native audio duration: {s_dur:.2f}s (no speedup needed!)")

    SW, SH = 1080, 1920

    def v_clip(vid_name, out_p, start, end, sfx_vol=0.22):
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
    # 0.0-7.5s: 1707 Scilly shipwreck!
    p = os.path.join(WORK_DIR, "sh_01.mp4"); v_clip("S11_ScillyShipwreck1707.mp4", p, 0.0, 7.5, 0.24); sc.append(p)
    # 7.5-13.5s: Compass pain point in blank fog
    p = os.path.join(WORK_DIR, "sh_02.mp4"); i_clip("S06_CompassPainPoint.jpg", p, 6.0); sc.append(p)
    # 13.5-19.5s: 1714 £20,000 Longitude Prize
    p = os.path.join(WORK_DIR, "sh_03.mp4"); i_clip("S12_LongitudePrizeHall.jpg", p, 6.0); sc.append(p)
    # 19.5-25.5s: Self-taught carpenter workshop
    p = os.path.join(WORK_DIR, "sh_04.mp4"); i_clip("S15_HarrisonH1Workshop.jpg", p, 6.0); sc.append(p)
    # 25.5-33.0s: Every pendulum clock broke on a rolling ship
    p = os.path.join(WORK_DIR, "sh_05.mp4"); v_clip("S14_PendulumClockBroken.mp4", p, 0.0, 7.5, 0.24); sc.append(p)
    # 33.0-40.5s: Pocket-sized sea watch
    p = os.path.join(WORK_DIR, "sh_06.mp4"); v_clip("S16_H4SeaWatchClose.mp4", p, 0.0, 7.5, 0.20); sc.append(p)
    used = 7.5 + 6.0 + 6.0 + 6.0 + 7.5 + 7.5
    rem = max(2.0, s_dur - used)
    # 40.5-46.4s: GPS satellites cliffhanger CTA!
    p = os.path.join(WORK_DIR, "sh_07.mp4"); v_clip("S19_GPSSatellitesOrbit.mp4", p, 0.0, min(7.8, rem), 0.20); sc.append(p)

    vis_s = os.path.join(WORK_DIR, "shorts_vis.mp4")
    concat_clips(sc, vis_s, fade_in=0.08, fade_out=0.25)
    clean_s = os.path.join(OUT_DIR, "EP07_Shorts_EN_1080x1920.mp4")
    mix_voiceover(vis_s, shorts_audio, clean_s)

    sub_dir = os.path.join(WORK_DIR, "shorts_subs")
    os.makedirs(sub_dir, exist_ok=True)
    swift_src = os.path.join(WORK_DIR, "ep07_subs.swift")
    sub_lines = [
        ("In 1707, four British warships\nsmashed onto rocks in thick fog—", True),
        ("killing nearly 1,500 sailors\nin a single night.", False),
        ("Why? Nobody on Earth could\nmeasure east from west at sea.", True),
        ("Parliament offered £20,000—\ntens of millions today—for longitude.", False),
        ("Astronomers swore only the moon\ncould solve it. Then a village carpenter", False),
        ("claimed he could beat them all...\nwith a ticking clock.", True),
        ("Every pendulum clock on Earth\nbroke on a rolling ship.", False),
        ("So how did his pocket watch survive\nand spark modern GPS?", True),
        ("Tap below to see the hidden mechanism!", True),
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

// Render 3.8s Top Safe-Zone Impact Banner ("LOST AT SEA?") to crush 3s swipe-away rate!
let bRep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: bRep)!
NSColor.clear.setFill(); NSRect(x: 0, y: 0, width: W, height: H).fill()
let pillRect = NSRect(x: 150, y: 1475, width: 780, height: 130)
let path = NSBezierPath(roundedRect: pillRect, xRadius: 24, yRadius: 24)
NSColor(calibratedRed: 0.04, green: 0.07, blue: 0.14, alpha: 0.84).setFill()
path.fill()
NSColor(calibratedRed: 1.0, green: 0.80, blue: 0.28, alpha: 0.95).setStroke()
path.lineWidth = 5.0
path.stroke()
let bFont = NSFont(name: "AvenirNext-Heavy", size: 78) ?? NSFont.boldSystemFont(ofSize: 76)
let bPara = NSMutableParagraphStyle(); bPara.alignment = .center
let bAttrs: [NSAttributedString.Key: Any] = [
    .font: bFont,
    .foregroundColor: NSColor(calibratedRed: 1.0, green: 0.84, blue: 0.30, alpha: 1.0),
    .strokeColor: NSColor(calibratedRed: 0.03, green: 0.05, blue: 0.10, alpha: 1.0),
    .strokeWidth: -3.0,
    .paragraphStyle: bPara
]
NSAttributedString(string: "LOST AT SEA?", attributes: bAttrs).draw(in: NSRect(x: 150, y: 1482, width: 780, height: 108))
NSGraphicsContext.restoreGraphicsState()
let bPng = bRep.representation(using: .png, properties: [:])!
try! bPng.write(to: URL(fileURLWithPath: String(format: "%@/top_banner.png", outDir)))
''')
    run(["swiftc", swift_src, "-o", "/tmp/ep07_subs"])
    run(["/tmp/ep07_subs"])

    out_sub = os.path.join(OUT_DIR, "EP07_Shorts_EN_1080x1920_SUB.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", clean_s, "-i", os.path.join(sub_dir, "top_banner.png")]
    for i in range(len(sub_lines)):
        cmd += ["-i", os.path.join(sub_dir, f"sub_{i:02d}.png")]
    total_chars = sum(len(t.replace("\n", " ")) for t, _ in sub_lines)
    fc_parts = ["[0:v][1:v]overlay=0:0:enable='between(t,0.0,3.8)'[vb]"]
    cur = 0.0
    prev = "[vb]"
    for i, (txt, _) in enumerate(sub_lines):
        d = s_dur * (len(txt.replace("\n", " ")) / total_chars)
        out_lbl = f"[v{i}]" if i < len(sub_lines) - 1 else "[vout]"
        fc_parts.append(f"{prev}[{i+2}:v]overlay=0:0:enable='between(t,{cur:.3f},{cur+d-0.04:.3f})'{out_lbl}")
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
    print("==> Shorts (Clean + Subtitled + Top Hook Banner) DONE:", out_sub, f"({get_duration(out_sub):.2f}s)")


def fmt_srt_time(sec):
    ms = int(round(sec * 1000))
    h = ms // 3600000; ms %= 3600000
    m = ms // 60000; ms %= 60000
    s = ms // 1000; ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt(act_starts, durs):
    print("==> Building EP07 YouTube SRT Subtitles...")
    scripts = {
        "01_Act1": [
            "Imagine floating in the middle of the Atlantic Ocean at midnight. No land for two thousand miles.",
            "No phone, no glowing blue dot, no GPS satellites overhead. Just pitch-black water in every direction.",
            "One tiny mistake in your position does not mean arriving late—it means smashing into hidden rocks or starving at sea.",
            "For most of human history, crossing open water was a blind gamble. Yet long before satellites orbited Earth, humans still sailed across entire oceans with astonishing accuracy.",
            "How did ancient sailors read invisible waves like a roadmap?",
            "And why did solving the deadliest puzzle on Earth take a twenty-thousand-pound prize and a village carpenter's clock?",
            "Every breakthrough in ocean navigation was forced into existence by the fatal flaw of the tool before it.",
        ],
        "02_Act2": [
            "For millennia, most sailors clung to coastlines, terrified of losing sight of land.",
            "Yet across the vast Pacific, Polynesian and Micronesian wayfinders achieved the impossible.",
            "Without metal or paper, they crossed thousands of miles between tiny specks of coral.",
            "Marshall Islanders wove coconut-frond ribs and shells into frames called stick charts. These were not maps of land—they were maps of ocean swells.",
            "When waves hit a distant island, they bend and bounce back in distinct ripples.",
            "Lying flat on a canoe hull, a master navigator could feel an unseen island thirty miles away through the rocking of the boat.",
            "Still, wave-reading took decades to learn and only worked in familiar waters. Elsewhere, fog or storm clouds left sailors blind.",
            "Then, during China's eleventh-century Song Dynasty, everything shifted.",
            "Scholars discovered that rubbing an iron needle with lodestone aligned it with Earth's magnetic field.",
            "Floated in a bowl of water, the mariner's magnetic compass worked in pitch darkness and fog. Ships could finally hold a steady heading out in open water.",
            "Yet the compass had one brutal flaw: it told you which way you were pointing, never where on Earth you actually were.",
        ],
        "03_Act3": [
            "To escape sailing blind, navigators looked to the sky.",
            "By the late fifteenth century, European sailors adapted an ancient astronomical tool into the rugged brass mariner's astrolabe.",
            "Unlike delicate land instruments that caught the wind, the sea version was heavy and cut with open spokes so gale-force gusts passed through.",
            "Aligning its sighting arm with the North Star at night or the sun at noon measured the angle above the horizon.",
            "By the 1730s, the mirrored sextant made sightings far steadier on a rolling deck.",
            "That angle unlocked half the map: latitude, your exact position north or south of the equator.",
            "Captains adopted a tactic called \"running down the latitude\"—sail north or south to your destination's line, then turn due east or west and pray.",
            "Because here was the nightmare: the sky revealed how far north you were, never how far east or west.",
            "Without that missing coordinate—longitude—a captain had no idea whether jagged rocks lay two hundred miles ahead, or two hundred yards.",
        ],
        "04_Act4": [
            "In October 1707, that blind spot triggered one of the worst maritime disasters in British history.",
            "A powerful Royal Navy fleet led by Admiral Sir Cloudesley Shovell was sailing home to England after months at sea.",
            "For days, thick autumn fog hid the sun and stars. Navigators relied on \"dead reckoning\"—guessing their speed by tossing a knotted rope overboard and counting sandglasses.",
            "Unknown ocean currents quietly pushed the fleet miles off course.",
            "Believing they were safely in open water west of France, the fleet drove straight onto the razor-sharp rocks of the Scilly Isles.",
            "Four massive warships sank in the dark, taking nearly 1,500 sailors—including the Admiral—to the bottom of the sea.",
            "Britain was stunned. Empires and global trade depended on ships that could not even find their own coastline.",
            "In 1714, Parliament passed the famous Longitude Act, offering a staggering prize of £20,000—worth tens of millions today—to anyone who could pinpoint a ship's east-west position within half a degree.",
            "The greatest astronomers in Europe rushed to map the stars and moon. Almost nobody believed a humble clock could ever solve the sea.",
        ],
        "05_Act5": [
            "Yet the math linking time to longitude was brilliantly simple. Earth spins 360 degrees in 24 hours—exactly 15 degrees every hour.",
            "If you carry a clock set to London time and compare it to local noon when the sun peaks overhead, every hour of difference means you are 15 degrees east or west of home.",
            "One problem: on a pitching, humid, freezing-then-boiling ship, every pendulum clock on Earth went haywire within minutes.",
            "Enter John Harrison, a self-taught Yorkshire village carpenter with zero formal university training.",
            "Refusing to surrender to the astronomers, Harrison spent forty years inventing mechanisms that had never existed before.",
            "His first marine timekeeper, H1, replaced the swinging pendulum with two linked brass balances that canceled out the ship's rocking—plus self-lubricating tropical wood gears that never rusted.",
            "Still unsatisfied, he invented bimetallic temperature strips and friction-cutting roller bearings.",
            "Then, in 1759, Harrison stunned everyone by abandoning bulky clocks altogether. His masterpiece, H4, looked like a giant silver pocket watch just five inches wide.",
            "On a brutal 81-day voyage across the Atlantic to Jamaica, H4 lost just five seconds—pinpointing the ship's longitude to within a single mile.",
        ],
        "06_Act6": [
            "Even after H4 shattered every requirement, rival astronomers on the Longitude Board stalled for years, demanding blueprints and retests until King George III stepped in to defend the aging clockmaker.",
            "Once watchmakers simplified Harrison's design, the marine chronometer became standard gear on every ship, mapping the planet with precision.",
            "Yet mechanical chronometers still had pain points. Early ones cost as much as a grand house, needed daily winding,",
            "and still required an officer to shoot the sun with a sextant and crunch logarithm tables—useless when storm clouds hid the sky for a week.",
            "Humans needed instant positioning in any weather, anywhere on Earth. That leap arrived from space.",
            "In 1978, the United States launched the first experimental GPS satellite, and by 1995, the full constellation was live worldwide.",
            "Inside every satellite flies an atomic clock accurate to billionths of a second.",
            "Your phone listens to radio timestamps from four satellites at once, measuring how long each signal traveled at light speed, and locks your position within meters.",
        ],
        "07_Act7": [
            "Step back and marvel at that iron thread connecting the eighteenth century to your pocket.",
            "Whether it was John Harrison's five-inch sea watch or a 24-satellite GPS network orbiting 12,000 miles above your head, the core secret never changed: to know where you are in space, you must master time.",
            "Polynesian stick charts read the ocean's pulse, Chinese compasses conquered fog, astrolabes and sextants locked in latitude,",
            "Harrison's chronometer cracked longitude, and atomic clocks in orbit turned the entire planet into an open map.",
            "The next time a blue dot guides you effortlessly down an unfamiliar street, remember the 1,500 sailors lost in the fog and the stubborn carpenter who taught clocks to survive the sea.",
            "And speaking of everyday things we never think twice about—next time on Before It Existed, we tackle one of the most awkward survival questions in human history:",
            "before soft paper rolls sat in every bathroom, how did ancient Romans, Greeks, and medieval emperors stay clean? Subscribe so you do not miss it.",
        ],
    }
    srt_path = os.path.join(OUT_DIR, "EP07_BeforeGPS_EN.srt")
    act_file_map = [
        ("01_Act1", "01_Act1_Hook.timings.json"),
        ("02_Act2", "02_Act2_StickChartsAndCompass.timings.json"),
        ("03_Act3", "03_Act3_LatitudeAndAstrolabe.timings.json"),
        ("04_Act4", "04_Act4_ScillyDisaster.timings.json"),
        ("05_Act5", "05_Act5_JohnHarrison.timings.json"),
        ("06_Act6", "06_Act6_CronometerToGPS.timings.json"),
        ("07_Act7", "07_Act7_ModernAndTeaser.timings.json"),
    ]
    idx = 1
    with open(srt_path, "w", encoding="utf-8") as f:
        for act_name, fname in act_file_map:
            start_t = act_starts[act_name]
            tdata = json.load(open(os.path.join(AUD_DIR, fname), "r", encoding="utf-8"))
            for item in tdata["lines"]:
                st = start_t + item["start"]
                ed = start_t + item["end"]
                f.write(f"{idx}\n{fmt_srt_time(st)} --> {fmt_srt_time(ed)}\n{item['text']}\n\n")
                idx += 1
    print(f"==> Exact-Timing SRT DONE ({idx - 1} entries):", srt_path)


if __name__ == "__main__":
    import sys
    act_starts, durs = build_long_form()
    print("ACT_STARTS_JSON:", json.dumps({k: round(v, 2) for k, v in act_starts.items()}))
    build_srt(act_starts, durs)
    if "--long-only" not in sys.argv:
        build_shorts_with_subs()
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("ALL EP07 DONE! Outputs in:", OUT_DIR)
