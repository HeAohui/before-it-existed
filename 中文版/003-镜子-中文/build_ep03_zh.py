#!/usr/bin/env python3
"""
EP03 Chinese Edition Automated Video Assembly Pipeline (Sentence-Bound 0.00s AV Sync!)
- Uses scripts/timeline_sync.py to lock EVERY shot boundary to exact sentence timestamps
  in `.timings.json` (0.00s drift between narration, subtitles, and visuals).
- Preserves all 4 English QA trims (S01 0-6.5s, S09 3.8-7.8s, S18 0-6.0s, S20 0-4.8s)
- Outputs:
  1. EP03_BeforeMirrors_ZH_1080p.mp4 (1080p 24fps, -14 LUFS)
  2. EP03_BeforeMirrors_ZH.srt (0-drift Chinese SRT)
  3. EP03_AV_Sync_Audit.txt (Layer 6 Audio-Visual Sync QA report)
"""

import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, "/Users/hectorhe/万物进化/scripts")
from timeline_sync import resolve_sentence_spans, write_av_sync_audit

EN_BASE = "/Users/hectorhe/万物进化/003-镜子-英文"
EN_IMG_DIR = os.path.join(EN_BASE, "素材-水粉图")
EN_VID_DIR = os.path.join(EN_BASE, "素材-动态视频")

ZH_BASE = "/Users/hectorhe/万物进化/中文版/003-镜子-中文"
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
    duration = max(0.5, float(duration))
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


def render_act_from_plan(act_key, base_name, segments, pre_roll=0.0, post_pad=0.0, fade_in=0.25, fade_out=0.25):
    timings_path = os.path.join(AUD_DIR, f"{base_name}.timings.json")
    mp3_path = os.path.join(AUD_DIR, f"{base_name}.mp3")
    resolved_clips, audit_rows, _ = resolve_sentence_spans(
        timings_path, segments, pre_roll=pre_roll, post_pad=post_pad
    )
    clip_paths = []
    for idx, c in enumerate(resolved_clips):
        out_c = os.path.join(WORK_DIR, f"{act_key}_{idx:02d}.mp4")
        if c["type"] == "video":
            make_video_clip(c["src"], out_c, c["start"], c["end"], c.get("sfx_vol", 0.22))
        else:
            make_ken_burns(c["src"], c["duration"], out_c, c.get("mode", "zoom_in"))
        clip_paths.append(out_c)

    vis_mp4 = os.path.join(WORK_DIR, f"{act_key}_vis.mp4")
    concat_clips(clip_paths, vis_mp4, fade_in=fade_in, fade_out=fade_out)
    final_act = os.path.join(WORK_DIR, f"{act_key}_final.mp4")
    mix_voiceover(vis_mp4, mp3_path, final_act, voice_delay_ms=int(pre_roll * 1000))
    return final_act, audit_rows


def build_long_form():
    print("==> Building EP03 Chinese Long-Form (0.00s Sentence-Bound AV Sync)...")
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    ACT_PLANS = [
        ("00_Hook", "00_Hook", 0.8, 0.2, 0.20, 0.25, [
            {"lines": (0, 2), "label": "清晨擦雾照镜子与人类历史真相", "clips": [
                {"type": "video", "src": "S01_SteamMirrorHook.mp4", "start": 0.0, "end": 6.5, "sfx_vol": 0.25},
                {"type": "image", "src": "S01_SteamMirrorHook.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (3, 3), "label": "古人怎么看自己长相水洼倒影", "clips": [
                {"type": "video", "src": "S03_PuddleRipple.mp4", "start": 0.0, "end": 5.0, "sfx_vol": 0.20},
                {"type": "image", "src": "S03_PuddleRipple.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (4, 4), "label": "石器时代打磨火山黑曜石", "clips": [
                {"type": "image", "src": "S05_ObsidianDarkFace.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (5, 5), "label": "中国古代青铜镜工艺", "clips": [
                {"type": "image", "src": "CN02_ChineseMirrorPolisher.jpg", "mode": "pan_right"},
            ]},
            {"lines": (6, 6), "label": "威尼斯孤岛软禁与刺客追杀", "clips": [
                {"type": "image", "src": "S02_MuranoMidnightGondola.jpg", "mode": "pan_right"},
            ]},
            {"lines": (7, 7), "label": "19世纪化学镀银终结剧毒水银", "clips": [
                {"type": "video", "src": "S13_LiebigSilverReaction.mp4", "start": 0.0, "end": 5.2, "sfx_vol": 0.20},
                {"type": "image", "src": "S13_LiebigSilverReaction.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (8, 8), "label": "镜子千年进化全景", "clips": [
                {"type": "image", "src": "S19_MirrorEvolutionPanorama.jpg", "mode": "pan_right"},
            ]},
        ]),
        ("01_Act1", "01_Act1_Obsidian", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 4), "label": "静止水面涟漪带不走", "clips": [
                {"type": "video", "src": "S03_PuddleRipple.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S03_PuddleRipple.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (5, 8), "label": "8000年前安纳托利亚打磨黑曜石", "clips": [
                {"type": "image", "src": "S04_ObsidianGrinding.jpg", "mode": "pan_right", "weight": 1.2},
                {"type": "image", "src": "S04_ObsidianGrinding.jpg", "mode": "zoom_in_left", "weight": 1.0},
            ]},
            {"lines": (9, 11), "label": "黑曜石太黑只能看模糊黑影", "clips": [
                {"type": "image", "src": "S05_ObsidianDarkFace.jpg", "mode": "zoom_in"},
            ]},
        ]),
        ("02_Act2", "02_Act2_Bronze_China", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 2), "label": "古埃及太阳圆盘青铜镜", "clips": [
                {"type": "image", "src": "S06_EgyptianBronzeMirror.jpg", "mode": "zoom_in", "weight": 1.1},
                {"type": "video", "src": "S06_EgyptianBronzeMirror.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S06_EgyptianBronzeMirror.jpg", "mode": "pan_left", "weight": 1.0},
            ]},
            {"lines": (3, 8), "label": "中国齐家文化与西汉透光镜奇观", "clips": [
                {"type": "image", "src": "S06_EgyptianBronzeMirror.jpg", "mode": "zoom_in_right", "weight": 1.0},
                {"type": "image", "src": "CN02_ChineseMirrorPolisher.jpg", "mode": "zoom_in", "weight": 1.2},
            ]},
            {"lines": (9, 11), "label": "金属镜哈哈镜变形与氧化铜锈", "clips": [
                {"type": "image", "src": "S07_TarnishedBronze.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (12, 14), "label": "中国街头磨镜匠与玄锡磨镜药", "clips": [
                {"type": "image", "src": "CN02_ChineseMirrorPolisher.jpg", "mode": "zoom_in_left", "weight": 1.1},
                {"type": "image", "src": "CN02_ChineseMirrorPolisher.jpg", "mode": "pan_right", "weight": 1.0},
            ]},
            {"lines": (15, 16), "label": "四千年困境与玻璃封存金属解法", "clips": [
                {"type": "image", "src": "S08_MuranoIslandFortress.jpg", "mode": "zoom_in"},
            ]},
        ]),
        ("03_Act3", "03_Act3_Venice", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 2), "label": "1291威尼斯孤岛穆拉诺软禁工匠", "clips": [
                {"type": "image", "src": "S08_MuranoIslandFortress.jpg", "mode": "pan_right"},
            ]},
            {"lines": (3, 5), "label": "锡箔液态水银锡汞齐压平板玻璃", "clips": [
                {"type": "image", "src": "S09_MercuryAmalgamPour.jpg", "mode": "zoom_in"},
                {"type": "video", "src": "S09_MercuryAmalgamPour.mp4", "start": 3.8, "end": 7.8, "sfx_vol": 0.22},
            ]},
            {"lines": (6, 7), "label": "史上第一面高清镜贵过战舰", "clips": [
                {"type": "image", "src": "S10_VenetianWonder.jpg", "mode": "zoom_in_right"},
            ]},
            {"lines": (8, 9), "label": "元老院血腥铁律派刺客跨国追杀", "clips": [
                {"type": "image", "src": "S02_MuranoMidnightGondola.jpg", "mode": "pan_left"},
            ]},
            {"lines": (10, 12), "label": "路易十四商业间谍战与凡尔赛宫357面镜厅", "clips": [
                {"type": "image", "src": "S11_VersaillesHallOfMirrors.jpg", "mode": "zoom_in", "weight": 1.1},
                {"type": "video", "src": "S11_VersaillesHallOfMirrors.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S11_VersaillesHallOfMirrors.jpg", "mode": "zoom_out", "weight": 1.0},
            ]},
            {"lines": (13, 16), "label": "水银蒸气毒害工匠手抖掉牙发疯", "clips": [
                {"type": "image", "src": "S12_MercuryPoisonedCraftsman.jpg", "mode": "zoom_in", "weight": 1.0},
                {"type": "image", "src": "S12_MercuryPoisonedCraftsman.jpg", "mode": "zoom_out", "weight": 1.0},
            ]},
        ]),
        ("04_Act4", "04_Act4_Silver", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 3), "label": "1835李比希实验室银镜反应零水银", "clips": [
                {"type": "image", "src": "S13_LiebigSilverReaction.jpg", "mode": "zoom_in"},
                {"type": "video", "src": "S13_LiebigSilverReaction.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.24},
            ]},
            {"lines": (4, 5), "label": "工厂流水线量产价格暴跌", "clips": [
                {"type": "image", "src": "S14_FactorySilverMirrors.jpg", "mode": "pan_right"},
            ]},
            {"lines": (6, 7), "label": "普通人历史上第一次看清自己的脸", "clips": [
                {"type": "image", "src": "S15_OrdinaryHomeMirror.jpg", "mode": "zoom_in", "weight": 1.0},
                {"type": "image", "src": "S15_OrdinaryHomeMirror.jpg", "mode": "zoom_out", "weight": 1.0},
            ]},
        ]),
        ("05_Act5", "05_Act5_JWST", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 2), "label": "现代真空镀铝与激光天文光学", "clips": [
                {"type": "video", "src": "S16_AluminumVacuumChamber.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S16_AluminumVacuumChamber.jpg", "mode": "zoom_out"},
            ]},
            {"lines": (3, 4), "label": "詹姆斯韦伯太空望远镜18块六边形铍镜", "clips": [
                {"type": "image", "src": "S17_JWSTUnfoldingSpace.jpg", "mode": "zoom_in"},
                {"type": "video", "src": "S17_JWSTUnfoldingSpace.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
            ]},
            {"lines": (5, 6), "label": "100纳米厚24K纯金总重不到50克", "clips": [
                {"type": "video", "src": "S18_GoldBerylliumCutaway.mp4", "start": 0.0, "end": 6.0, "sfx_vol": 0.22},
                {"type": "image", "src": "S18_GoldBerylliumCutaway.jpg", "mode": "zoom_out"},
            ]},
            {"lines": (7, 7), "label": "黄金完美反射深空红外星光", "clips": [
                {"type": "image", "src": "S20_CosmicDawnReflection.jpg", "mode": "zoom_in"},
            ]},
        ]),
        ("06_Act6", "06_Act6_ModernWorld", 0.0, 3.0, 0.25, 1.40, [
            {"lines": (0, 3), "label": "从8000年前水洼到130亿光年外宇宙黎明", "clips": [
                {"type": "video", "src": "S20_CosmicDawnReflection.mp4", "start": 0.0, "end": 4.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S19_MirrorEvolutionPanorama.jpg", "mode": "pan_right"},
            ]},
            {"lines": (4, 5), "label": "明天早上擦掉浴室镜子水雾", "clips": [
                {"type": "image", "src": "S21_MorningMirrorCosmos.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (6, 7), "label": "关注引导与下期锁与钥匙进化史预告", "clips": [
                {"type": "image", "src": "S22_EP04LockTeaser.jpg", "mode": "zoom_in"},
            ]},
        ]),
    ]

    act_outputs = []
    act_starts = {}
    audit_by_act = []
    cursor = 0.0

    for act_key, base_name, pre_roll, post_pad, f_in, f_out, segments in ACT_PLANS:
        act_starts[act_key] = cursor + pre_roll
        out_mp4, rows = render_act_from_plan(act_key, base_name, segments, pre_roll, post_pad, f_in, f_out)
        act_outputs.append(out_mp4)
        audit_by_act.append((act_key, rows))
        cursor += get_duration(out_mp4)
        print(f"  Done {act_key} (total cursor={cursor:.2f}s)")

    raw_final_mp4 = os.path.join(WORK_DIR, "EP03_ZH_raw.mp4")
    final_mp4 = os.path.join(OUT_DIR, "EP03_BeforeMirrors_ZH_1080p.mp4")
    list_file = os.path.join(WORK_DIR, "all_acts.txt")
    with open(list_file, "w") as f:
        for p in act_outputs:
            f.write(f"file '{p}'\n")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", raw_final_mp4])
    normalize_loudness(raw_final_mp4, final_mp4)
    print("==> EP03 Chinese Long-Form DONE:", final_mp4, f"({get_duration(final_mp4):.2f}s)")
    print("ACT_STARTS_JSON:", json.dumps({k: round(v, 2) for k, v in act_starts.items()}))
    write_av_sync_audit(audit_by_act, act_starts, os.path.join(OUT_DIR, "EP03_AV_Sync_Audit.txt"))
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
        ("01_Act1", "01_Act1_Obsidian.timings.json"),
        ("02_Act2", "02_Act2_Bronze_China.timings.json"),
        ("03_Act3", "03_Act3_Venice.timings.json"),
        ("04_Act4", "04_Act4_Silver.timings.json"),
        ("05_Act5", "05_Act5_JWST.timings.json"),
        ("06_Act6", "06_Act6_ModernWorld.timings.json"),
    ]
    srt_path = os.path.join(OUT_DIR, "EP03_BeforeMirrors_ZH.srt")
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
    print(f"==> EP03 Exact-Timing Chinese SRT DONE ({idx - 1} entries):", srt_path)


if __name__ == "__main__":
    act_starts = build_long_form()
    build_exact_srt(act_starts)
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    print("ALL EP03 CHINESE SENTENCE-SYNCED OUTPUTS DONE! Dir:", OUT_DIR)
