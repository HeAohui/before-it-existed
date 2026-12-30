#!/usr/bin/env python3
"""
EP06 (EP10-Benchmark) Chinese Edition Voiceover & Unified Timeline Generator
- Native Chinese cadence (zero translationese), 0-5s counter-intuitive hook, strict causal chain, full-circle ending
- Includes verified Chinese parallel history node (明清“叆叇”水晶眼镜与苏州苏作眼镜工艺)
- Synthesizes every line via Volcengine 云舟 3.0 (`seed-tts-2.0`) with exact physical durations
- Outputs:
  1. 素材-中文配音/Voice-ZH.wav (48 kHz mono master VO)
  2. build/timeline.json (unified exact start/end/next_start/scene timeline)
  3. 成片输出/EP06_BeforeGlasses_ZH.srt (0.000s-drift Chinese SRT)
"""

import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, "/Users/hectorhe/万物进化/scripts")
from volc_tts import synthesize_to_mp3, get_audio_duration

BASE = "/Users/hectorhe/万物进化/中文版/006-眼镜-中文"
AUD_DIR = os.path.join(BASE, "素材-中文配音")
BUILD_DIR = os.path.join(BASE, "build")
OUT_DIR = os.path.join(BASE, "成片输出")
CACHE_DIR = os.path.join(AUD_DIR, "_lines_cache")

# (act, scene_id, gap_after_sec, text)
# D01..D06 = 30fps custom 2D optical mechanism diagrams (labeled 原理示意图)
# V* = QA-trimmed Veo clips (with seamless tail-frame hold if needed!)
# S* = 2K gouache paintings
SCRIPT = [
    # --- HOOK (0-5s counter-intuitive physical anomaly, zero channel intro!) ---
    ("Hook", "V01_BlurryStreet", 0.25, "如果明天一觉醒来，地球上所有眼镜突然全部消失，会发生什么？"),
    ("Hook", "V01_BlurryStreet", 0.25, "街上的路牌瞬间糊成一团色块，房间对面熟人的脸看不清五官，手机和合同全都变成天书。"),
    ("Hook", "S02_Watchmaker", 0.25, "今天全球超过一半人靠镜片看清世界，但在人类绝大部分历史里，视力模糊根本无药可救。"),
    ("Hook", "S02_Watchmaker", 0.25, "只要过了四十岁，不管你是顶级钟表匠、抄经僧还是大学者，都只能眼睁睁看着自己的手艺一点点糊掉。"),
    ("Hook", "V05_ReadingStone", 0.25, "那么在现代眼镜诞生之前，几十亿模糊眼到底是怎么活下来的？"),
    ("Hook", "S19_SoftLens", 0.45, "一块沉甸甸的水晶石头，又是怎么一步步进化成直接贴在眼球上的隐形镜片的？"),

    # --- ACT 1: ROMAN GLOBES, ALHAZEN & MEDIEVAL READING STONES ---
    ("Act1", "S03_RomanGlobe", 0.25, "在有人敢把镜片架上鼻梁之前，古人只能借大自然的土办法。"),
    ("Act1", "S03_RomanGlobe", 0.25, "古罗马富人往玻璃球里灌满清水，隔着水球放大书卷上的小字；还有人透过抛光绿宝石眯眼看东西缓解疲劳。"),
    ("Act1", "V04_CairoOptics", 0.25, "真正的光学转折点，发生在十一世纪的开罗。"),
    ("Act1", "D01_alhazen_light", 0.25, "阿拉伯学者伊本·海赛姆写下划时代的《光学书》，彻底推翻了流传一千年的错觉。"),
    ("Act1", "D01_alhazen_light", 0.25, "过去人们一直以为眼睛会向外发射隐形射线去“摸”物体；他用实验证明恰恰相反——是光线从物体反弹进人眼，而一块弧形透明玻璃就能把光线折弯放大。"),
    ("Act1", "V05_ReadingStone", 0.25, "他的手稿译成拉丁文传进欧洲后，中世纪修道士立刻把水晶和绿柱石磨成光滑的半球体，叫做“阅读石”。"),
    ("Act1", "D02_reading_stone", 0.25, "把阅读石直接压在羊皮纸上，密密麻麻的小字瞬间放大得清清楚楚，对老花眼的抄经僧来说简直像魔法。"),
    ("Act1", "D02_reading_stone", 0.25, "可它的痛点一眼就能看穿：只要把石头从纸面抬高两厘米，文字立刻扭曲成一团乱麻。"),
    ("Act1", "S06_StonePain", 0.45, "你得逐字逐行推着石头挪动，看一页书胳膊就酸得发抖——更别指望它帮你认出街对面的熟人。人类需要能离开书桌、跟着眼睛走的镜片。"),

    # --- ACT 2: 1286 ITALIAN RIVET SPECTACLES, CONCAVE LENSES & MING/QING CHINA ---
    ("Act2", "V07_VeniceGlass", 0.25, "大约在 1286 年，意大利北部的比萨或玻璃之都威尼斯，一位无名工匠改变了人类文明。"),
    ("Act2", "S08_RivetClose", 0.25, "他不再把大水晶压在书上，而是把两片凸透镜分别嵌进木头或牛角圆框，再用一颗铁铆钉把两条短柄铰接在一起。"),
    ("Act2", "S08_RivetClose", 0.25, "史上第一副可佩戴的“铆钉眼镜”就此诞生！1305 年意大利修士在布道中盛赞这门不到二十年的手艺是世间绝技。"),
    ("Act2", "S08_RivetClose", 0.25, "老工匠和学者一夜之间多出了十几二十年的黄金职业寿命，历史学家甚至认为它直接加速了文艺复兴。"),
    ("Act2", "V09_PinchFall", 0.25, "可早期铆钉眼镜藏着两个让人抓狂的死穴：第一，它根本没有镜腿！"),
    ("Act2", "S09_PinchFall", 0.25, "佩戴者只能用力夹痛鼻梁、用手举着，或者在脑后拴上绑着小铅球的丝带——只要打一个喷嚏，天价镜片就哗啦摔碎在石板上。"),
    ("Act2", "D03_concave_convex", 0.25, "第二，早期凸透镜只向外凸起，只能救老花眼；如果你是近视眼，超过一臂远的世界依然雾蒙蒙一片。"),
    ("Act2", "D03_concave_convex", 0.25, "人类足足又等了一百五十年，直到十五世纪中叶，工匠才磨出向内凹陷的凹透镜，把散焦的远方光线重新拉回视网膜。"),
    ("Act2", "S11_StrapsPinceNez", 0.45, "而几乎同一时期，明代中国也出现了水晶磨制的“叆叇”，到了清初苏州更发展出享誉全国的苏作水晶眼镜，用系绳挂耳或配铜丝脚来稳住镜框。"),

    # --- ACT 3: 1727 LONDON TEMPLE ARMS ---
    ("Act3", "S11_StrapsPinceNez", 0.25, "在欧洲，意大利铆钉眼镜之后整整四百多年，戴眼镜一直像在鼻梁上走钢丝。"),
    ("Act3", "S11_StrapsPinceNez", 0.25, "人们试过皮带绑脑门、弹簧鼻夹夹出两道红印，尴尬到很多体面人出门根本不敢拿出来戴。"),
    ("Act3", "V12_TempleArms", 0.25, "直到 1727 年前后，伦敦眼镜商爱德华·斯卡利特推广了一个简单到极致的升级：刚性镜腿。"),
    ("Act3", "S12_TempleArms", 0.25, "两根硬金属杆向后延伸轻轻贴住太阳穴，很快工匠又加上铰链和弯钩挂在耳后——人类历史上第一次彻底解放双手！"),
    ("Act3", "S13_NewspaperCrowd", 0.45, "随着廉价玻璃和印刷报纸普及，眼镜从宫廷走进了寻常街巷；可整天戴着眼镜，很快又暴露出一个让人崩溃的新烦恼。"),

    # --- ACT 4: 1784 BENJAMIN FRANKLIN BIFOCALS ---
    ("Act4", "S14_ParisDinner", 0.25, "1784 年，七十八岁的本杰明·富兰克林在巴黎当外交官，每天都被同一件小事逼疯。"),
    ("Act4", "S14_ParisDinner", 0.25, "他看手里的信需要老花镜，抬头看餐桌对面的法国宾客又得换远视镜，一顿饭下来两副眼镜来回摘戴手忙脚乱。"),
    ("Act4", "V15_SliceBifocal", 0.25, "忍无可忍的富兰克林把两副眼镜直接带给巴黎眼镜匠，下了一道大胆命令：把四片镜片全从正中间拦腰锯开，上下拼进同一副镜框！"),
    ("Act4", "D04_bifocal_split", 0.25, "上半片看远处宾客的口型，下半片看面前的餐盘和信纸——眼球上下轻轻一扫，一副眼镜顶两副。"),
    ("Act4", "S16_BifocalView", 0.45, "“双光眼镜”终结了换镜噩梦，可镜框依然在下雨天起雾、出汗时滑落、运动时碎裂。人类忍不住发问：能不能把镜框彻底扔掉？"),

    # --- ACT 5: 1888 GLASS CONTACTS, 1961 PRAGUE HYDROGEL & 1990s LASIK ---
    ("Act5", "V17_GlassContact", 0.25, "1888 年，德国眼科医生阿道夫·菲克做出了史上第一副能用的隐形眼镜——材料不是软塑料，而是沉甸甸的吹制玻璃！"),
    ("Act5", "D05_glass_vs_hydrogel", 0.25, "这只巨大的玻璃壳盖住了整个黑眼珠和大部分眼白，看东西确实清楚了，但实心玻璃彻底堵死了角膜呼吸所需的氧气。"),
    ("Act5", "D05_glass_vs_hydrogel", 0.25, "佩戴者撑不过两小时，眼睛就会灼痛充血、视线起雾，只能含泪抠出来。"),
    ("Act5", "V18_KitchenHydrogel", 0.25, "整整七十年后，奇迹诞生在布拉格一张普通的厨房餐桌上。"),
    ("Act5", "V18_KitchenHydrogel", 0.25, "1961 年，捷克化学家奥托·维赫特尔发明了亲水透氧的“水凝胶”；实验室经费被砍后，他竟然在家里用儿子的金属拼装玩具和自行车发电机，搭出一台离心铸造机！"),
    ("Act5", "D05_glass_vs_hydrogel", 0.25, "液态凝胶在高速旋转中甩出了人类第一批软性隐形眼镜——既含水又透氧，贴在眼球上轻若无物。"),
    ("Act5", "S19_SoftLens", 0.25, "而到了二十世纪九十年代，人类干脆连镜片都不要了。"),
    ("Act5", "D06_lasik_cornea", 0.25, "LASIK 准分子激光手术直接用紫外冷激光微米级气化角膜组织，把一副永久镜片直接雕刻在活体眼睛里。"),
    ("Act5", "V20_LasikLaser", 0.45, "从压在纸上的水晶球，到贴在眼球的软凝胶，再到用光束重塑眼睛本身——每一步都是被上一个痛点逼出来的。"),

    # --- ACT 6: FULL-CIRCLE ENDING + EP07 NAVIGATION TEASER ---
    ("Act6", "S21_OpticalTimeline", 0.25, "回头看这一千年的接力赛：阅读石解放了眯眼，却把人拴在书桌；铆钉眼镜抬起镜片，却夹痛鼻梁；镜腿解放双手，双光省去换镜，水凝胶抹去镜框，激光重塑眼球。"),
    ("Act6", "V01_BlurryStreet", 0.25, "明天早上，当你伸手架上眼镜、或者眨眼戴上软镜，看着世界在眼前瞬间变得锐利清晰的那一秒，不妨记住这群跟模糊抗争了一千年的修道士、玻璃匠和厨房反叛者。"),
    ("Act6", "S22_EP07Teaser", 0.25, "当人类终于看清了眼前与地平线，大海深处还有一道更致命的难题："),
    ("Act6", "S22_EP07Teaser", 3.50, "在 GPS 卫星升空之前，水手们怎么在漆黑无边的大洋里不迷路？从波利尼西亚海浪木棒图、宋代水浮指南针，到一块赢得两万英镑悬赏的木匠怀表——欢迎关注，我们下期见！"),
]


def fmt_srt_time(sec):
    ms = int(round(sec * 1000))
    h = ms // 3600000; ms %= 3600000
    m = ms // 60000; ms %= 60000
    s = ms // 1000; ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    os.makedirs(AUD_DIR, exist_ok=True)
    os.makedirs(BUILD_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(CACHE_DIR, exist_ok=True)

    total_chars = sum(len(x[3]) for x in SCRIPT)
    print(f"Synthesizing EP06 (EP10-Benchmark, {len(SCRIPT)} lines, {total_chars} chars, est RMB {total_chars / 10000 * 1.5:.2f})...")

    PRE_ROLL = 0.45
    cursor = PRE_ROLL
    timeline_lines = []
    concat_parts = []

    with tempfile.TemporaryDirectory() as td:
        pre_wav = os.path.join(td, "pre.wav")
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
            "-t", f"{PRE_ROLL:.3f}", "-c:a", "pcm_s16le", pre_wav
        ], check=True)
        concat_parts.append(pre_wav)

        for idx, (act, scene, gap_after, text) in enumerate(SCRIPT):
            raw_mp3 = os.path.join(CACHE_DIR, f"l_{idx:03d}.mp3")
            clean_wav = os.path.join(CACHE_DIR, f"l_{idx:03d}.wav")
            if not os.path.exists(clean_wav):
                if not os.path.exists(raw_mp3):
                    synthesize_to_mp3(text, raw_mp3)
                subprocess.run([
                    "ffmpeg", "-y", "-v", "error", "-i", raw_mp3,
                    "-af", "silenceremove=start_periods=1:start_silence=0.04:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB,areverse",
                    "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", clean_wav
                ], check=True)
            dur = get_audio_duration(clean_wav)
            st = round(cursor, 3)
            ed = round(cursor + dur, 3)
            nxt = round(ed + gap_after, 3)

            timeline_lines.append({
                "idx": idx,
                "act": act,
                "scene": scene,
                "text": text,
                "start": st,
                "end": ed,
                "dur": round(dur, 3),
                "next_start": nxt,
            })
            concat_parts.append(clean_wav)

            gap_wav = os.path.join(td, f"gap_{idx:03d}.wav")
            subprocess.run([
                "ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
                "-t", f"{gap_after:.3f}", "-c:a", "pcm_s16le", gap_wav
            ], check=True)
            concat_parts.append(gap_wav)
            cursor = nxt
            if (idx + 1) % 10 == 0 or idx == len(SCRIPT) - 1:
                print(f"  Synthesized {idx + 1}/{len(SCRIPT)} lines (t={cursor:.2f}s)", flush=True)

        lst = os.path.join(td, "concat.txt")
        with open(lst, "w") as f:
            for p in concat_parts:
                f.write(f"file '{p}'\n")
        voice_wav = os.path.join(AUD_DIR, "Voice-ZH.wav")
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
            "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", voice_wav
        ], check=True)

    total_sec = round(get_audio_duration(voice_wav), 3)
    meta = {
        "total_sec": total_sec,
        "sample_rate": 48000,
        "lines": timeline_lines,
    }
    tl_path = os.path.join(BUILD_DIR, "timeline.json")
    with open(tl_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    srt_path = os.path.join(OUT_DIR, "EP06_BeforeGlasses_ZH.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, row in enumerate(timeline_lines, 1):
            f.write(f"{i}\n{fmt_srt_time(row['start'])} --> {fmt_srt_time(row['end'])}\n{row['text']}\n\n")

    act_starts = {}
    for row in timeline_lines:
        if row["act"] not in act_starts:
            act_starts[row["act"]] = row["start"]
    print(f"DONE! Voice-ZH.wav ({total_sec:.2f}s), timeline.json, SRT ({len(timeline_lines)} lines).")
    print("ACT_STARTS_JSON:", json.dumps(act_starts))


if __name__ == "__main__":
    main()
