#!/usr/bin/env python3
"""
EP05-Ultimate Chinese Edition Voiceover & Unified Timeline Generator
- Synthesizes every sentence via Volcengine 云舟 3.0 (`seed-tts-2.0`) with exact physical durations
- Maps every sentence 1-to-1 to a visual scene (gouache painting, Veo clip, or 30fps 2D mechanism diagram)
- Outputs:
  1. 素材-中文配音/Voice-ZH.wav (48 kHz mono master VO)
  2. build/timeline.json (unified EP09-Ultimate timeline with exact start/end/next_start/scene)
  3. 成片输出/EP05_Skyscrapers_ZH.srt (0.000s-drift Chinese SRT)
"""

import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, "/Users/hectorhe/万物进化/scripts")
from volc_tts import synthesize_to_mp3, get_audio_duration

BASE = "/Users/hectorhe/万物进化/中文版/005-摩天大楼-中文"
AUD_DIR = os.path.join(BASE, "素材-中文配音")
BUILD_DIR = os.path.join(BASE, "build")
OUT_DIR = os.path.join(BASE, "成片输出")
CACHE_DIR = os.path.join(AUD_DIR, "_lines_cache")

# (act, scene_id, gap_after_sec, text)
# Scenes starting with "D" are 30fps custom 2D animated engineering diagrams!
# Scenes starting with "V" are Veo dynamic clips (with QA trims), "S"/"CN" are 2K gouache paintings.
SCRIPT = [
    # --- HOOK (Cold-open 3s mystery!) ---
    ("Hook", "V07_OtisAxe", 0.35, "1854 年的纽约水晶宫，一个男人站在一百多英尺高的悬空平台上，亲手命助手拿斧子砍断头顶唯一的吊绳。"),
    ("Hook", "D03_otis_brake", 0.30, "绳子崩断，全场尖叫——可平台只往下坠了几厘米，竟然死死定在了半空！"),
    ("Hook", "V01_Skyscraper", 0.30, "今天你在任何一座大城市抬头，都能看到玻璃和钢铁筑成的摩天大楼直插云霄。"),
    ("Hook", "S02_GravitySplit", 0.25, "但在此之前整整五千年里，人类盖房子几乎从来没能超过五六层。"),
    ("Hook", "S02_GravitySplit", 0.25, "不是古人缺乏想象力，而是地心引力和双腿的疲惫，把全人类死死按在了地面上。"),
    ("Hook", "V09_Bessemer", 0.25, "直到十九世纪五十年代，两项八竿子打不着的发明前后脚撞在了一起："),
    ("Hook", "S16_Panorama", 0.45, "一座能把脆铁瞬间吹成廉价钢铁的烈焰熔炉，和一个敢在全城人面前砍断自己电梯缆绳的发明家。"),

    # --- ACT 1: CAVES, BRICK WALL LIMIT & CHINA'S 1056 YINGXIAN WOODEN PAGODA ---
    ("Act1", "S03_CaveFire", 0.25, "人类最早的家根本不是盖出来的，而是天然山洞——能遮风挡雨，直到你必须跟着迁徙的兽群离开。"),
    ("Act1", "S19_MammothTent", 0.25, "于是古人用猛犸象骨和兽皮搭起便携帐篷；农耕定居后，又堆起了晒干的泥砖、石块和古罗马混凝土。"),
    ("Act1", "S04_RomanStreet", 0.25, "两千年前的古罗马已经盖出了四五层高的集合公寓，可人类城市也就此撞上了一堵看不见的物理天花板。"),
    ("Act1", "D01_brick_trap", 0.25, "几千年来，西方砖石建筑全靠同一个笨办法撑起重量：承重墙。"),
    ("Act1", "D01_brick_trap", 0.25, "楼顶和每一层地板的重量，全靠最外圈的砖墙硬扛。想往上多盖一层，底层的墙就得加厚一圈，否则整栋楼会被自己压塌。"),
    ("Act1", "V05_Monadnock", 0.25, "1891 年，芝加哥的莫纳德诺克大楼把砖石承重推到了物理极限："),
    ("Act1", "D01_brick_trap", 0.30, "为了盖到仅仅十六层，它的一楼砖墙竟然厚达一米八——几乎吃光了黄金底商，窗户被挤成了窄窄的堡垒枪眼。"),
    ("Act1", "S05_Monadnock", 0.35, "再往上多盖几层，一楼干脆就变成了一整块实心砖疙瘩，连人都进不去。"),
    ("Act1", "CN01_Yingxian", 0.25, "不过在东方，中国古人其实早就用另一套思路挑战过高度极限。"),
    ("Act1", "CN01_Yingxian", 0.25, "公元 1056 年辽代建成的山西应县木塔，不用一根铁钉，竟然拔地而起六十七点三一米，相当于二十多层楼高！"),
    ("Act1", "D02_yingxian_dougong", 0.25, "它的秘诀是全木榫卯加五十四种复杂斗拱——地震和狂风袭来时，斗拱像柔性弹簧一样层层错动卸力，让它屹立近千年不倒。"),
    ("Act1", "D02_yingxian_dougong", 0.45, "但巨型原木极其稀缺且怕火，现代大都市想要成片盖出百层高楼，必须先翻过另一座被遗忘的大山。"),

    # --- ACT 2: 1854 ELISHA OTIS SAFETY ELEVATOR & PENTHOUSE INVERSION ---
    ("Act2", "S06_Stairs", 0.25, "就算 1850 年的建筑师真盖出了二十层高楼，也压根没人愿意租上面的楼层。"),
    ("Act2", "D04_floor_inversion", 0.25, "在没有电梯的年代，提着煤桶和菜篮每天爬六层楼梯简直是酷刑。当时最有钱的富豪都住二楼，顶楼反而是最便宜、最闷热的穷人阁楼。"),
    ("Act2", "S06_Stairs", 0.25, "虽然工厂早有了蒸汽货运升降机，但没人敢坐——只要吊绳一断，轿厢就会像石头一样砸进地下室。"),
    ("Act2", "V07_OtisAxe", 0.25, "直到 1854 年 5 月，纽约水晶宫博览会上，发明家伊莱沙·奥蒂斯上演了史上最硬核的一场发布会。"),
    ("Act2", "V07_OtisAxe", 0.25, "他自己站在高空敞开式升降平台上，当着惊恐的人群，大喊助手挥斧砍断了唯一的主吊绳。"),
    ("Act2", "D03_otis_brake", 0.25, "秘密简单得令人拍案叫绝：只要吊绳紧绷，一根硬钢片弹簧就被拉弯，让两侧铁齿远离导轨；"),
    ("Act2", "D03_otis_brake", 0.25, "吊绳崩断的毫秒之间，弹簧猛然弹直，两根粗铁齿“咔哒”死死咬进两侧锯齿铁轨，把坠落瞬间锁死！"),
    ("Act2", "S08_OtisBrake", 0.25, "奥蒂斯淡定地摘下礼帽向全场致意，留下那句名言：“各位先生，绝对安全！”"),
    ("Act2", "D04_floor_inversion", 0.45, "一夜之间，人类房地产的价值逻辑被彻底倒转——曾经人人嫌弃的顶层阁楼，摇身一变成了俯瞰全城的天价空中豪宅。"),

    # --- ACT 3: 1856 BESSEMER STEEL & 1885 HOME INSURANCE CURTAIN WALL ---
    ("Act3", "V09_Bessemer", 0.25, "人类终于能安全飞上高空了，现在只差最后一块拼图：怎么盖高楼，又不用砌一米八厚的砖墙？"),
    ("Act3", "V09_Bessemer", 0.25, "就在奥蒂斯砍断缆绳仅仅两年后，1856 年，英国人亨利·贝塞麦发明了转炉炼钢法。"),
    ("Act3", "S09_Bessemer", 0.25, "向滚烫的铁水里猛吹冷空气，几分钟烧光杂质，人类历史上第一次实现了高强度结构钢的廉价量产。"),
    ("Act3", "S21_Chicago", 0.25, "钢铁比石头轻得多，却同时扛得住恐怖重压和狂风拉扯。"),
    ("Act3", "V10_Skeleton", 0.25, "1885 年，在浴火重生的芝加哥，建筑师威廉·詹尼把所有拼图合二为一，建起了世界第一座现代金属框架摩天大楼——家庭保险大厦。"),
    ("Act3", "D05_curtain_wall", 0.25, "他彻底抛弃了厚重承重墙，改用一根根钢铁梁柱在内部搭出一座坚固的“钢铁鸟笼”扛住全部重量；"),
    ("Act3", "D05_curtain_wall", 0.25, "外面的砖石和玻璃退化成薄薄一层“幕墙”，像窗帘一样挂在钢架外头，只负责挡风遮雨。"),
    ("Act3", "S11_BrickVsSteel", 0.45, "底层墙厚从一米八骤减到十几厘米，整面整面的落地玻璃把阳光洒满房间，困扰人类五千年的重力封印彻底破碎。"),

    # --- ACT 4: ART DECO, HIGH-ALTITUDE WIND, TMD & 828M BURJ KHALIFA ---
    ("Act4", "V12_Ironworkers", 0.25, "当钢铁骨架遇上安全电梯，城市开始疯狂向天空爆发。"),
    ("Act4", "S12_Ironworkers", 0.25, "到了二十世纪三十年代，纽约曼哈顿的克莱斯勒大厦和帝国大厦已经一举冲破一百层。"),
    ("Act4", "D06_wind_damper", 0.25, "可爬得越高，一个全新的隐形敌人出现了：高空狂风。"),
    ("Act4", "D06_wind_damper", 0.25, "在离地半公里的空中，狂风像巨浪一样拍打大楼，足以让整栋钢塔左右晃动，甚至让写字楼里的人像晕船一样恶心。"),
    ("Act4", "V13_WindDamper", 0.25, "工程师的反击堪称硬核美学：在摩天大楼顶部吊起一颗重达几百吨的巨型黄金钢球——调谐质量阻尼器，风往左吹、钢球往右摆，精准抵消摇晃。"),
    ("Act4", "V14_BurjKhalifa", 0.25, "2010 年，迪拜哈利法塔把这场进化推到了八百二十八米——超过半英里直插云端。"),
    ("Act4", "D06_wind_damper", 0.45, "它靠阶梯退台的 Y 形扶壁核心筒把高空旋涡风直接打散，配合每秒飙升十米的双层超高速电梯，真正把天空变成了日常。"),

    # --- ACT 5: ELEVATOR CABLE LIMIT & VERTICAL CITIES ---
    ("Act5", "S22_HighSpeedElev", 0.25, "不过当大楼逼近一公里高时，新的极限又来了：传统钢丝绳超过五百米就会重到把自己拉断，工程师正改用超轻碳纤维缆绳甚至无绳磁悬浮电梯。"),
    ("Act5", "S15_VerticalCity", 0.25, "摩天大楼改变的从来不只是城市天际线，更是人类共享地球的方式。"),
    ("Act5", "S16_Panorama", 0.45, "把数百万人的住宅、办公室和花园垂直折叠进小小一块土地，才让超级大都市繁荣生长的同时，不至于把周围的森林和农田全部铺满水泥。"),

    # --- ACT 6: LOOKING UP + EP06 GLASSES TEASER ---
    ("Act6", "V17_Penthouse", 0.25, "所以下一次当你走进电梯、按下四十楼，感受那股几乎没有察觉的安静上升时，不妨想一想："),
    ("Act6", "S17_Penthouse", 0.25, "为了让你住进云端，人类走过了五千年的厚重砖墙、辽代应县木塔的柔性斗拱、滚烫的贝塞麦炼钢炉，还有那个亲手砍断自己缆绳的勇敢发明家。"),
    ("Act6", "S18_EP06Teaser", 0.25, "如果你喜欢看一件日常事物跨越千年的进化史，欢迎点个关注——"),
    ("Act6", "S18_EP06Teaser", 1.80, "下一期，我们把目光拉回眼前：在眼镜发明之前的漫长岁月里，几十亿近视眼和老花眼到底怎么活下去的？从中世纪水晶阅读石，到富兰克林把两副眼镜拦腰锯成一半，我们下期见！"),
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
    print(f"Synthesizing EP05-Ultimate ({len(SCRIPT)} lines, {total_chars} chars, est RMB {total_chars / 10000 * 1.5:.2f})...")

    PRE_ROLL = 0.55
    cursor = PRE_ROLL
    timeline_lines = []
    concat_parts = []

    with tempfile.TemporaryDirectory() as td:
        # Pre-roll silence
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
                # Trim trailing/leading dead air and convert to clean 48kHz mono PCM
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

    # Also write exact-timing Chinese SRT
    srt_path = os.path.join(OUT_DIR, "EP05_Skyscrapers_ZH.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, row in enumerate(timeline_lines, 1):
            f.write(f"{i}\n{fmt_srt_time(row['start'])} --> {fmt_srt_time(row['end'])}\n{row['text']}\n\n")

    # Compute act start timestamps for Bilibili chapters
    act_starts = {}
    for row in timeline_lines:
        if row["act"] not in act_starts:
            act_starts[row["act"]] = row["start"]
    print(f"DONE! Voice-ZH.wav ({total_sec:.2f}s), timeline.json, SRT ({len(timeline_lines)} lines).")
    print("ACT_STARTS_JSON:", json.dumps(act_starts))


if __name__ == "__main__":
    main()
