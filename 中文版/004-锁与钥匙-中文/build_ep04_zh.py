#!/usr/bin/env python3
"""
EP04 Chinese Edition Automated Video Assembly Pipeline (0.00s Sentence-Bound AV Sync + Broadcast BGM!)
- Uses scripts/timeline_sync.py for exact sentence-bound visual cutting (0.00s AV drift)
- Mixes calibrated royalty-free documentary BGM via scripts/bgm_mixer.py (long_doc_bed.mp3, -26dB, 3.5kHz LP)
- Preserves all 4 English QA glitch trims (S01 0-5.2s, S04 0-2.2s, S06 3.0-7.8s, S09 0-2.2s; skips buggy S13 video)
- Integrates Chinese parallel gouache illustration (CN01_ChineseSpringPadlock.jpg if present)
- Outputs:
  1. EP04_BeforeKeys_ZH_1080p.mp4 (1080p 24fps, -14 LUFS + calibrated BGM)
  2. EP04_BeforeKeys_ZH.srt (0-drift Chinese SRT)
  3. EP04_AV_Sync_Audit.txt (Layer 6 Audio-Visual Sync QA report)
  4. 小红书9图/ (Curated 9-image gouache carousel pack with 3:4 cover as image 01)
"""

import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, "/Users/hectorhe/万物进化/scripts")
from timeline_sync import resolve_sentence_spans, write_av_sync_audit
from bgm_mixer import mix_bgm

EN_BASE = "/Users/hectorhe/万物进化/004-锁与钥匙-英文"
EN_IMG_DIR = os.path.join(EN_BASE, "素材-水粉图")
EN_VID_DIR = os.path.join(EN_BASE, "素材-动态视频")

ZH_BASE = "/Users/hectorhe/万物进化/中文版/004-锁与钥匙-中文"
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
    print("==> Building EP04 Chinese Long-Form (0.00s Sentence-Bound AV Sync + BGM)...")
    os.makedirs(WORK_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)

    has_cn01 = os.path.exists(os.path.join(CN_IMG_DIR, "CN01_ChineseSpringPadlock.jpg"))
    cn01_img = "CN01_ChineseSpringPadlock.jpg" if has_cn01 else "S07_MedievalWardedCutaway.jpg"

    ACT_PLANS = [
        ("00_Hook", "00_Hook", 0.8, 0.2, 0.20, 0.25, [
            {"lines": (0, 2), "label": "每天出门插钥匙锁门与防盗门锁芯", "clips": [
                {"type": "video", "src": "S01_ModernBrassKeyHook.mp4", "start": 0.0, "end": 5.2, "sfx_vol": 0.26},
                {"type": "image", "src": "S01_ModernBrassKeyHook.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (3, 4), "label": "发明家与大盗千年斗智斗勇", "clips": [
                {"type": "image", "src": "S02_BurglarVsInventor.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (5, 5), "label": "肩扛巨型牙刷木钥匙与汉唐铜簧锁", "clips": [
                {"type": "image", "src": "S05_ToothbrushKeyShoulder.jpg", "mode": "pan_right", "weight": 1.0},
                {"type": "image", "src": cn01_img, "mode": "zoom_in", "weight": 1.0},
            ]},
            {"lines": (6, 6), "label": "铁丝破罗马锁与67年伦敦挑战锁", "clips": [
                {"type": "video", "src": "S08_SkeletonKeyBypass.mp4", "start": 0.0, "end": 4.2, "sfx_vol": 0.20},
                {"type": "video", "src": "S11_HobbsCrystalPalace.mp4", "start": 0.0, "end": 4.2, "sfx_vol": 0.20},
                {"type": "image", "src": "S11_HobbsCrystalPalace.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (7, 7), "label": "锁具千年进化全景", "clips": [
                {"type": "image", "src": "S17_LockEvolutionPanorama.jpg", "mode": "pan_right"},
            ]},
        ]),
        ("01_Act1", "01_Act1_EgyptianLock", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 2), "label": "花式绳结封条一刀割断", "clips": [
                {"type": "image", "src": "S03_RopeKnotKnife.jpg", "mode": "zoom_in"},
                {"type": "video", "src": "S03_RopeKnotKnife.mp4", "start": 0.0, "end": 7.5, "sfx_vol": 0.24},
            ]},
            {"lines": (3, 8), "label": "公元前700年亚述与古埃及木制弹子锁原理", "clips": [
                {"type": "image", "src": "S04_EgyptianWoodenLock.jpg", "mode": "zoom_in", "weight": 1.1},
                {"type": "video", "src": "S04_EgyptianWoodenLock.mp4", "start": 0.0, "end": 2.2, "sfx_vol": 0.24},
                {"type": "image", "src": "S04_EgyptianWoodenLock.jpg", "mode": "zoom_out", "weight": 1.0},
            ]},
            {"lines": (9, 10), "label": "半米长巨型牙刷木钥匙扛在肩上", "clips": [
                {"type": "image", "src": "S05_ToothbrushKeyShoulder.jpg", "mode": "pan_right"},
            ]},
            {"lines": (11, 12), "label": "木头发胀腐烂与斧头劈裂", "clips": [
                {"type": "image", "src": "S20_WoodRotAxeFlaw.jpg", "mode": "zoom_in"},
            ]},
        ]),
        ("02_Act2", "02_Act2_Roman_China", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 1), "label": "古罗马青铜金属锁与指环钥匙", "clips": [
                {"type": "image", "src": "S06_RomanRingKey.jpg", "mode": "zoom_in"},
                {"type": "video", "src": "S06_RomanRingKey.mp4", "start": 3.0, "end": 7.8, "sfx_vol": 0.22},
            ]},
            {"lines": (2, 4), "label": "欧洲中世纪哥特障碍片铁锁", "clips": [
                {"type": "image", "src": "S07_MedievalWardedCutaway.jpg", "mode": "zoom_in", "weight": 1.1},
                {"type": "image", "src": "S07_MedievalWardedCutaway.jpg", "mode": "zoom_out", "weight": 1.0},
            ]},
            {"lines": (5, 9), "label": "中国汉唐金属铜簧广锁与唐宋藏诗密码锁", "clips": [
                {"type": "image", "src": cn01_img, "mode": "zoom_in", "weight": 1.2},
                {"type": "image", "src": cn01_img, "mode": "pan_right", "weight": 1.0},
            ]},
            {"lines": (10, 14), "label": "万能骨架钥匙秒破欧洲障碍锁", "clips": [
                {"type": "video", "src": "S08_SkeletonKeyBypass.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.24},
                {"type": "image", "src": "S08_SkeletonKeyBypass.jpg", "mode": "zoom_in"},
            ]},
        ]),
        ("03_Act3", "03_Act3_BramahHobbs", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 0), "label": "工业革命银行金库财富剧增", "clips": [
                {"type": "image", "src": "S21_IndustrialBankVaults.jpg", "mode": "pan_right"},
            ]},
            {"lines": (1, 2), "label": "1778罗伯特巴伦双作用杠杆弹子锁", "clips": [
                {"type": "image", "src": "S09_BarronLeverLock.jpg", "mode": "zoom_in"},
                {"type": "video", "src": "S09_BarronLeverLock.mp4", "start": 0.0, "end": 2.2, "sfx_vol": 0.24},
            ]},
            {"lines": (3, 7), "label": "1784布拉马圆柱锁与67年200几尼橱窗悬赏", "clips": [
                {"type": "image", "src": "S10_BramahWindowChallenge.jpg", "mode": "zoom_in", "weight": 1.1},
                {"type": "image", "src": "S10_BramahWindowChallenge.jpg", "mode": "pan_left", "weight": 1.0},
            ]},
            {"lines": (8, 10), "label": "1851伦敦水晶宫霍布斯51小时当众破锁", "clips": [
                {"type": "image", "src": "S11_HobbsCrystalPalace.jpg", "mode": "zoom_in"},
                {"type": "video", "src": "S11_HobbsCrystalPalace.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
            ]},
            {"lines": (11, 11), "label": "大开锁争议后的残酷现实", "clips": [
                {"type": "image", "src": "S02_BurglarVsInventor.jpg", "mode": "zoom_out"},
            ]},
        ]),
        ("04_Act4", "04_Act4_YaleCylinder", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 3), "label": "耶鲁父子与肖像画家复兴古埃及木锁", "clips": [
                {"type": "image", "src": "S12_YalePainterStudio.jpg", "mode": "zoom_in", "weight": 1.1},
                {"type": "image", "src": "S12_YalePainterStudio.jpg", "mode": "pan_right", "weight": 1.0},
            ]},
            {"lines": (4, 6), "label": "五根弹簧双截金属弹子对齐剪切线", "clips": [
                {"type": "image", "src": "S13_YaleCylinderCutaway.jpg", "mode": "zoom_in", "weight": 1.1},
                {"type": "video", "src": "S01_ModernBrassKeyHook.mp4", "start": 0.0, "end": 5.2, "sfx_vol": 0.24},
                {"type": "image", "src": "S13_YaleCylinderCutaway.jpg", "mode": "zoom_out", "weight": 1.0},
            ]},
            {"lines": (7, 8), "label": "揣进裤兜统治全球数十亿防盗门", "clips": [
                {"type": "image", "src": "S14_PocketKeyEveryday.jpg", "mode": "zoom_in"},
            ]},
        ]),
        ("05_Act5", "05_Act5_ModernSmart", 0.0, 0.2, 0.25, 0.25, [
            {"lines": (0, 1), "label": "银行金库无锁孔多转盘机械密码锁", "clips": [
                {"type": "video", "src": "S15_BankVaultDial.mp4", "start": 0.0, "end": 7.8, "sfx_vol": 0.22},
                {"type": "image", "src": "S15_BankVaultDial.jpg", "mode": "zoom_out"},
            ]},
            {"lines": (2, 2), "label": "指纹识别与手机感应智能门锁", "clips": [
                {"type": "video", "src": "S16_SmartLockBiometric.mp4", "start": 0.0, "end": 7.5, "sfx_vol": 0.22},
                {"type": "image", "src": "S16_SmartLockBiometric.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (3, 4), "label": "256位加密信号与千年一致的底层逻辑", "clips": [
                {"type": "image", "src": "S22_CryptoPatternLock.jpg", "mode": "zoom_in"},
            ]},
        ]),
        ("06_Act6", "06_Act6_ModernWorld", 0.0, 3.0, 0.25, 1.40, [
            {"lines": (0, 1), "label": "锁具千年进化全景图", "clips": [
                {"type": "image", "src": "S17_LockEvolutionPanorama.jpg", "mode": "pan_right"},
            ]},
            {"lines": (2, 3), "label": "今晚回家咔哒一声守护万家灯火", "clips": [
                {"type": "image", "src": "S18_EveningHomeSafe.jpg", "mode": "zoom_in"},
            ]},
            {"lines": (4, 5), "label": "关注引导与下期摩天大楼奥蒂斯电梯预告", "clips": [
                {"type": "image", "src": "S19_EP05OtisElevatorTeaser.jpg", "mode": "zoom_in"},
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

    raw_final_mp4 = os.path.join(WORK_DIR, "EP04_ZH_raw.mp4")
    bgm_final_mp4 = os.path.join(WORK_DIR, "EP04_ZH_bgm.mp4")
    final_mp4 = os.path.join(OUT_DIR, "EP04_BeforeKeys_ZH_1080p.mp4")
    list_file = os.path.join(WORK_DIR, "all_acts.txt")
    with open(list_file, "w") as f:
        for p in act_outputs:
            f.write(f"file '{p}'\n")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", list_file, "-c", "copy", raw_final_mp4])

    print("==> Mixing calibrated documentary BGM (long_doc_bed.mp3, -26dB, 3.5kHz LP)...")
    mix_bgm(raw_final_mp4, bgm_final_mp4, mode="long")

    normalize_loudness(bgm_final_mp4, final_mp4)
    print("==> EP04 Chinese Long-Form (with BGM) DONE:", final_mp4, f"({get_duration(final_mp4):.2f}s)")
    print("ACT_STARTS_JSON:", json.dumps({k: round(v, 2) for k, v in act_starts.items()}))
    write_av_sync_audit(audit_by_act, act_starts, os.path.join(OUT_DIR, "EP04_AV_Sync_Audit.txt"))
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
        ("01_Act1", "01_Act1_EgyptianLock.timings.json"),
        ("02_Act2", "02_Act2_Roman_China.timings.json"),
        ("03_Act3", "03_Act3_BramahHobbs.timings.json"),
        ("04_Act4", "04_Act4_YaleCylinder.timings.json"),
        ("05_Act5", "05_Act5_ModernSmart.timings.json"),
        ("06_Act6", "06_Act6_ModernWorld.timings.json"),
    ]
    srt_path = os.path.join(OUT_DIR, "EP04_BeforeKeys_ZH.srt")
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
    print(f"==> EP04 Exact-Timing Chinese SRT DONE ({idx - 1} entries):", srt_path)


def pack_xiaohongshu_images():
    xhs_dir = os.path.join(OUT_DIR, "小红书9图")
    os.makedirs(xhs_dir, exist_ok=True)
    v_cover = os.path.join(OUT_DIR, "EP04_Cover_ZH_Vertical_3x4.jpg")
    has_cn01 = os.path.exists(os.path.join(CN_IMG_DIR, "CN01_ChineseSpringPadlock.jpg"))
    picks = [
        ("01_封面_古人锁门扛牙刷.jpg", v_cover if os.path.exists(v_cover) else "S05_ToothbrushKeyShoulder.jpg"),
        ("02_古埃及木制弹子锁剖面.jpg", "S04_EgyptianWoodenLock.jpg"),
        ("03_古罗马贵族青铜指环钥匙.jpg", "S06_RomanRingKey.jpg"),
        ("04_中国汉唐铜簧广锁剖面.jpg", "CN01_ChineseSpringPadlock.jpg" if has_cn01 else "S07_MedievalWardedCutaway.jpg"),
        ("05_万能骨架钥匙秒破欧洲锁.jpg", "S08_SkeletonKeyBypass.jpg"),
        ("06_1790伦敦200几尼挑战锁.jpg", "S10_BramahWindowChallenge.jpg"),
        ("07_1851水晶宫51小时破锁大战.jpg", "S11_HobbsCrystalPalace.jpg"),
        ("08_1865耶鲁五弹子剪切线剖面.jpg", "S13_YaleCylinderCutaway.jpg"),
        ("09_256位加密现代智能门锁.jpg", "S22_CryptoPatternLock.jpg"),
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
    print("ALL EP04 CHINESE (BGM + 0s AV SYNC) BASE OUTPUTS DONE! Dir:", OUT_DIR)
