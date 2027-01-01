#!/usr/bin/env python3
"""
EP07 (EP10-Benchmark) Chinese Edition Voiceover & Unified Timeline Generator
- Native Chinese cadence (zero translationese), 0-5s counter-intuitive hook, strict causal chain, full-circle ending
- Includes verified Chinese navigation nodes (北宋沈括/朱彧水罗盘 & 明代郑和《过洋牵星图》牵星板)
- Synthesizes every line via Volcengine 云舟 3.0 (`seed-tts-2.0`) with exact physical durations
- Outputs:
  1. 素材-中文配音/Voice-ZH.wav (48 kHz mono master VO)
  2. build/timeline.json (unified exact start/end/next_start/scene timeline)
  3. 成片输出/EP07_BeforeGPS_ZH.srt (0.000s-drift Chinese SRT)
"""

import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, "/Users/hectorhe/万物进化/scripts")
from volc_tts import synthesize_to_mp3, get_audio_duration

BASE = "/Users/hectorhe/万物进化/中文版/007-航海导航-中文"
AUD_DIR = os.path.join(BASE, "素材-中文配音")
BUILD_DIR = os.path.join(BASE, "build")
OUT_DIR = os.path.join(BASE, "成片输出")
CACHE_DIR = os.path.join(AUD_DIR, "_lines_cache")

# (act, scene_id, gap_after_sec, text)
# D01..D06 = 30fps custom 2D navigation mechanism diagrams (labeled 原理示意图)
# V* = QA-trimmed Veo clips (with seamless tail-frame hold if needed!)
# S* = 2K gouache paintings
SCRIPT = [
    # --- HOOK (0-5s counter-intuitive survival anomaly, zero channel intro!) ---
    ("Hook", "V01_MidnightOcean", 0.25, "想象半夜十二点，你漂在大西洋正中央，四周两千海里内连一块陆地都没有。"),
    ("Hook", "V01_MidnightOcean", 0.25, "没有手机，没有发亮的蓝点，头顶也没有一颗 GPS 卫星，只有伸手不见五指的黑水。"),
    ("Hook", "S02_DarkRocks", 0.25, "在这种地方，位置算错一点点可不是迟到几分钟，而是直接撞上暗礁、船毁人亡。"),
    ("Hook", "V03_PolynesianSwell", 0.25, "在人类绝大部分历史里，驶离海岸线就像蒙着眼睛走钢丝。"),
    ("Hook", "V16_H4Watch", 0.25, "可早在卫星上天前，古人就已经能精准横渡整片大洋——甚至靠一块木匠造的怀表破解了史上最致命的航海难题。"),
    ("Hook", "V21_EvolutionLine", 0.45, "从用身体“摸”海浪的独木舟，到太空里的原子钟，每一次导航升级，都是被上一个致命缺陷逼出来的。"),

    # --- ACT 1: POLYNESIAN STICK CHARTS & SONG DYNASTY WATER COMPASS ---
    ("Act1", "V03_PolynesianSwell", 0.25, "几千年来，绝大多数水手只敢贴着海岸线航行，生怕一失去陆地视野就彻底迷失。"),
    ("Act1", "S04_StickChart", 0.25, "但在浩瀚的太平洋上，波利尼西亚和马绍尔群岛的航海家却完成了不可思议的壮举。"),
    ("Act1", "D01_swell_refraction", 0.25, "他们没有金属也没有纸张，只用椰子叶中脉和贝壳编出“木棍海图”——它画的不是陆地，而是海浪的波形。"),
    ("Act1", "D01_swell_refraction", 0.25, "当大洋涌浪撞上远方岛屿，会产生独特的折弯和反射波纹；老航海家平躺在独木舟船底，单靠船身晃动就能提前三十海里“摸”出看不见的小岛。"),
    ("Act1", "S04_StickChart", 0.25, "可这门绝技得学上几十年，换片陌生海域就完全失灵；一旦遇上浓雾暴风，水手照样两眼一抹黑。"),
    ("Act1", "V05_SongCompass", 0.25, "直到十一世纪的中国北宋，局面才被彻底改写。"),
    ("Act1", "V05_SongCompass", 0.25, "沈括在《梦溪笔谈》里记载了磁石磨针的指南原理，很快宋代远洋商船就把磁针浮在水碗里做成“水罗盘”——无论浓雾还是黑夜，指针永远稳稳指向南北。"),
    ("Act1", "S06_CompassPain", 0.45, "水罗盘让船队终于敢闯进深海，但它藏着一个残酷死穴：它只告诉你“船头朝哪”，却从不告诉你“你此刻在地球哪儿”。"),

    # --- ACT 2: ZHENG HE STAR CHARTS, ASTROLABE, SEXTANT & LATITUDE HALF-MAP ---
    ("Act2", "V07_Astrolabe", 0.25, "为了摆脱盲航，东西方水手不约而同抬起头，向星空要坐标。"),
    ("Act2", "D02_latitude_angle", 0.25, "早在十五世纪初，明代郑和七下西洋就带着十二块大小不同的乌木“牵星板”，用“几指高”量出北极星离海平面的高度，绘出传奇的《过洋牵星图》。"),
    ("Act2", "V07_Astrolabe", 0.25, "几乎同一时期，欧洲水手把天文星盘改造成沉重的镂空铜盘，让狂风从孔洞穿过；到了 1730 年代，带反射镜的六分仪让摇晃甲板上的测角更加精准。"),
    ("Act2", "D02_latitude_angle", 0.25, "量出北极星或正午太阳的仰角，就锁死了地图的一半秘密：纬度——也就是你在赤道以北或以南的精确位置。"),
    ("Act2", "S08_Sextant", 0.25, "船长们发明了“顺着纬度跑”的战术：先往南北开到目标城市的纬度线，再掉头死磕正东或正西，剩下全靠祈祷。"),
    ("Act2", "S09_LatLonMap", 0.45, "因为噩梦来了：星空只告诉你有多偏北，却完全算不出你偏东还是偏西。缺了“经度”这个坐标，船长根本不知道暗礁在两百海里外，还是两百米外。"),

    # --- ACT 3: 1707 SCILLY NAVAL DISASTER & £20,000 LONGITUDE PRIZE ---
    ("Act3", "S10_DeadReckoning", 0.25, "没有经度工具，水手只能靠“航位推算”硬猜：往海里扔一根打结的绳子配合沙漏估船速，再凭感觉画海图。"),
    ("Act3", "V11_ScillyWreck", 0.25, "1707 年 10 月，这个盲区酿成了英国海军史上最惨烈的灾难之一。"),
    ("Act3", "V11_ScillyWreck", 0.25, "皇家海军上将肖维尔率领庞大舰队凯旋归国，连日浓雾遮住了太阳和星辰，暗中涌动的洋流悄悄把舰队推偏了航线。"),
    ("Act3", "S11_ScillyWreck", 0.25, "指挥官们以为自己正安全行驶在法国以西的深海，结果四艘巨型战舰在黑夜中一头撞上锡利群岛刀锋般的暗礁，近一千五百名水手连同上将葬身海底。"),
    ("Act3", "S12_PrizeHall", 0.25, "整个英国震惊了：号称日不落的海上帝国，连自己家门口的海岸线都找不准。"),
    ("Act3", "S12_PrizeHall", 0.45, "1714 年英国国会颁布《经度法案》，开出惊人的两万英镑天价悬赏——相当于今天数千万人民币！全欧洲顶级天文学家一拥而上狂算月球轨迹，几乎没人相信一块破钟表能解决大海的难题。"),

    # --- ACT 4: EARTH CLOCK LAW & CARPENTER JOHN HARRISON (H1 -> H4) ---
    ("Act4", "D03_time_to_longitude", 0.25, "其实用时间算经度的数学原理简单到令人拍案：地球 24 小时自转 360 度，正好每小时转 15 度。"),
    ("Act4", "D03_time_to_longitude", 0.25, "只要船上带着一块始终精准显示伦敦母港时间的钟，再对照当地正午太阳升到最高点的时刻，每差一小时，就代表你偏离母港整整 15 度经度！"),
    ("Act4", "V14_PendulumBroken", 0.25, "听起来天衣无缝，可现实狠狠打脸：在剧烈摇晃、忽冷忽热又满是海盐雾气的帆船上，当时地球上所有的摆钟几分钟内就会彻底停摆或乱走。"),
    ("Act4", "V15_HarrisonH1", 0.25, "这时，一个没上过一天大学的约克郡乡村木匠站了出来——他叫约翰·哈里森。"),
    ("Act4", "D04_pendulum_vs_h1", 0.25, "面对天文学家的嘲笑，哈里森整整花了四十年死磕机械奇迹。他的第一代航海钟 H1 彻底扔掉了钟摆，改用两根反向耦合的黄铜平衡杆互相抵消船体颠簸，还用自带天然油脂的热带硬木做齿轮防生锈。"),
    ("Act4", "V15_HarrisonH1", 0.25, "为了对抗海上温差和摩擦，他又亲手发明了双金属温补片和滚珠轴承的雏形。"),
    ("Act4", "V16_H4Watch", 0.25, "到了 1759 年，哈里森干脆抛弃了笨重的大座钟，端出震撼世界的终极杰作 H4——它居然只有一块巴掌大的银质大怀表那么大！"),
    ("Act4", "D05_h4_error_budget", 0.45, "1761 年，H4 随船横渡大西洋颠簸八十一天抵达牙买加，全程竟然只慢了短短五秒，把经度误差死死压在一海里左右，远超国会定下的两分钟红线！"),

    # --- ACT 5: FROM MARINE CHRONOMETER TO ORBITAL GPS ATOMIC CLOCKS ---
    ("Act5", "S17_BoardDebate", 0.25, "即便铁证如山，由竞争对手天文学家把持的经度委员会依然百般刁难，硬是拖了十几年，直到英王乔治三世亲自出面撑腰，年迈的哈里森才拿到应得的荣誉与奖金。"),
    ("Act5", "S18_ChronometerBox", 0.25, "后来制表师简化了他的结构，航海天文钟成了每艘远洋巨轮的标准配置，人类第一次画出了精准的世界海图。"),
    ("Act5", "S18_ChronometerBox", 0.25, "可机械航海钟依然有痛点：早期一台贵得堪比豪宅，每天要人工上弦，还得在晴天举着六分仪测太阳、查对数表——碰上连阴雨一周照样抓瞎。"),
    ("Act5", "V19_GPSOrbit", 0.25, "人类想要的是全天候、不分阴晴、随时随地一秒定位。这一次，答案飞上了两万公里高的太空。"),
    ("Act5", "S20_AtomicClock", 0.25, "1978 年首颗实验 GPS 卫星升空，1995 年全球星座正式满编运行。每颗卫星肚子里的核心武器，是一台精确到十亿分之一秒的原子钟。"),
    ("Act5", "D06_gps_trilateration", 0.45, "你的手机同时接收至少四颗卫星发来的光速无线电时间戳，算清每束信号跑了多少纳秒，瞬间就能把你在地球上的坐标锁死到几米之内。"),

    # --- ACT 6: FULL-CIRCLE ENDING (3.5s CLEAN BREATHING ROOM) ---
    ("Act6", "V21_EvolutionLine", 0.25, "退后一步看这条贯穿三百年的铁律：无论是哈里森手里那块五英寸银怀表，还是头顶两万公里高速飞行的 GPS 卫星，底层的终极秘密从未改变——"),
    ("Act6", "V21_EvolutionLine", 0.25, "想要知道自己在空间的哪儿，人类必须先彻底征服时间。"),
    ("Act6", "V01_MidnightOcean", 0.25, "波利尼西亚木棍海图读懂海浪脉搏，中国水罗盘穿透迷雾，牵星板与六分仪锁死纬度，哈里森怀表劈开经度，太空原子钟最终把整颗星球摊成一张透明地图。"),
    ("Act6", "S19_GPSOrbit", 3.50, "下次当你低头跟着手机上那个发亮的小蓝点穿过陌生街区时，不妨记住 1707 年葬身浓雾的一千五百名水手，和那个教会时钟征服大海的倔强木匠。"),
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
    print(f"Synthesizing EP07 (EP10-Benchmark, {len(SCRIPT)} lines, {total_chars} chars, est RMB {total_chars / 10000 * 1.5:.2f})...")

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
                print(f"  Synthesized {idx + 1}/{len(SCRIPT)} lines (t={cursor:.2f}s)")

        concat_txt = os.path.join(td, "concat.txt")
        with open(concat_txt, "w", encoding="utf-8") as f:
            for p in concat_parts:
                f.write(f"file '{p}'\n")
        master_wav = os.path.join(AUD_DIR, "Voice-ZH.wav")
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_txt,
            "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", master_wav
        ], check=True)

    act_starts = {}
    for row in timeline_lines:
        if row["act"] not in act_starts:
            act_starts[row["act"]] = row["start"]

    meta = {
        "episode": "EP07",
        "title": "航海导航进化史",
        "total_sec": round(cursor, 3),
        "pre_roll": PRE_ROLL,
        "act_starts": act_starts,
        "lines": timeline_lines,
    }
    tl_path = os.path.join(BUILD_DIR, "timeline.json")
    with open(tl_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)

    srt_path = os.path.join(OUT_DIR, "EP07_BeforeGPS_ZH.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, row in enumerate(timeline_lines, 1):
            f.write(f"{i}\n{fmt_srt_time(row['start'])} --> {fmt_srt_time(row['end'])}\n{row['text']}\n\n")

    print(f"DONE! Voice-ZH.wav ({cursor:.2f}s), timeline.json, SRT ({len(timeline_lines)} lines).")
    print("ACT_STARTS_JSON:", json.dumps(act_starts, ensure_ascii=False))


if __name__ == "__main__":
    main()
