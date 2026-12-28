#!/usr/bin/env python3
"""
EP05-Ultimate Audio Mixer (48 kHz Stereo · Zero External Python Deps!)
Matches EP09-Ultimate broadcast mastering standard:
- Pure-Python 48 kHz stereo event-synced Foley synthesis (axe slice, heavy iron ratchet CLANK,
  Bessemer furnace roar, steel rivet clangs, high-altitude wind whoosh, glass transition chimes)
- Broadcast-grade FFmpeg sidechain-ducked documentary BGM (long_doc_bed.mp3, seamless loop, -42% ducking under VO)
- Clean stems saved: 素材-中文配音/Foley.wav, build/mix_raw.wav
- 2-pass EBU R128 loudness normalization: -14.5 LUFS / -1.2 dBTP -> build/mix_norm.wav
"""

import array
import json
import math
import os
import random
import re
import subprocess
import wave

BASE = "/Users/hectorhe/万物进化/中文版/005-摩天大楼-中文"
VOICE_WAV = os.path.join(BASE, "素材-中文配音", "Voice-ZH.wav")
TIMELINE_JSON = os.path.join(BASE, "build", "timeline.json")
FOLEY_WAV = os.path.join(BASE, "素材-中文配音", "Foley.wav")
BGM_MP3 = "/Users/hectorhe/万物进化/assets/bgm/long_doc_bed.mp3"
MIX_RAW = os.path.join(BASE, "build", "mix_raw.wav")
MIX_NORM = os.path.join(BASE, "build", "mix_norm.wav")

R = 48000
rng = random.Random(202605)


def main():
    meta = json.load(open(TIMELINE_JSON, encoding="utf-8"))
    lines = meta["lines"]
    total_sec = meta["total_sec"]
    T = int(round(total_sec * R))

    left = array.array("f", [0.0]) * T
    right = array.array("f", [0.0]) * T

    def add_mono(at_sec, samples, db, pan=0.0):
        n0 = int(round(at_sec * R))
        if n0 < 0 or n0 >= T or not samples:
            return
        pk = max(abs(x) for x in samples) or 1e-6
        gain = (10.0 ** (db / 20.0)) / pk
        gl = gain * math.sqrt(max(0.0, 1.0 - pan))
        gr = gain * math.sqrt(max(0.0, 1.0 + pan))
        ln = min(len(samples), T - n0)
        fi = min(80, ln // 3)
        fo = min(160, ln // 3)
        for i in range(ln):
            env = 1.0
            if fi > 0 and i < fi:
                env *= i / fi
            if fo > 0 and i >= ln - fo:
                env *= (ln - i) / fo
            v = samples[i] * env
            left[n0 + i] += v * gl
            right[n0 + i] += v * gr

    def synth_whoosh(dur_s, cutoff=0.18, shape=2.0):
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        lp = 0.0
        for i in range(n):
            lp += cutoff * (rng.uniform(-1.0, 1.0) - lp)
            env = math.sin(math.pi * i / n) ** shape
            out[i] = lp * env
        return out

    def synth_clang(hz, dur_s, metallic=True):
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        modes = [(1.0, 1.0), (1.53, 0.45), (2.66, 0.25), (4.3, 0.16)] if metallic else [(1.0, 1.0), (1.42, 0.4)]
        for i in range(n):
            z = i / R
            s = 0.0
            for k, (ratio, g) in enumerate(modes):
                s += math.exp(-(6 + k * 2.5) * z / dur_s) * math.cos(2.0 * math.pi * hz * ratio * z) * g
            noise = rng.uniform(-1.0, 1.0) * math.exp(-z * 140.0) * (0.45 if metallic else 0.7)
            out[i] = s + noise
        return out

    def synth_chime(hz=1240.0, dur_s=0.50):
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        for i in range(n):
            z = i / R
            out[i] = (
                math.exp(-7.0 * z / dur_s) * math.sin(2.0 * math.pi * hz * z)
                + 0.35 * math.exp(-11.0 * z / dur_s) * math.sin(2.0 * math.pi * hz * 2.01 * z)
            )
        return out

    # Event-synced Foley on every key engineering transition!
    prev_scene = None
    for row in lines:
        sc = row["scene"]
        st = row["start"]
        if sc == prev_scene:
            continue
        if sc == "V07_OtisAxe":
            # Sharp axe slice + rope snap
            add_mono(st + 0.30, synth_whoosh(0.18, 0.55, 1.2), -18.0, pan=-0.10)
            add_mono(st + 0.42, synth_clang(420.0, 0.14, False), -16.0, pan=0.05)
        elif sc == "D03_otis_brake":
            # Dramatic iron ratchet brake CLANK locking dead in midair!
            add_mono(st + 0.25, synth_whoosh(0.15, 0.45, 1.0), -19.0, pan=0.0)
            add_mono(st + 0.36, synth_clang(560.0, 0.24, True), -13.0, pan=0.08)
            add_mono(st + 0.46, synth_clang(880.0, 0.18, True), -17.0, pan=-0.08)
        elif sc in ("D01_brick_trap", "V05_Monadnock"):
            # Deep heavy stone thud
            add_mono(st + 0.12, synth_clang(135.0, 0.32, False), -18.0, pan=0.0)
            add_mono(st + 0.08, synth_whoosh(0.35, 0.10, 2.0), -24.0, pan=-0.05)
        elif sc in ("CN01_Yingxian", "D02_yingxian_dougong"):
            # Warm resonant timber chime
            add_mono(st + 0.10, synth_clang(320.0, 0.22, False), -22.0, pan=-0.08)
            add_mono(st + 0.18, synth_chime(980.0, 0.55), -24.0, pan=0.10)
        elif sc == "D04_floor_inversion":
            # Crisp mechanical flip chime
            add_mono(st + 0.08, synth_chime(1320.0, 0.48), -22.0, pan=0.06)
        elif sc in ("V09_Bessemer", "S09_Bessemer"):
            # Fiery blast furnace air whoosh
            add_mono(st + 0.10, synth_whoosh(1.40, 0.28, 1.6), -20.0, pan=0.0)
        elif sc in ("V10_Skeleton", "D05_curtain_wall"):
            # Rhythmic steel riveting clangs
            for k in range(3):
                add_mono(st + 0.15 + k * 0.32, synth_clang(920.0 + k * 45, 0.16, True), -21.0, pan=-0.12 + k * 0.12)
        elif sc in ("D06_wind_damper", "V13_WindDamper", "V14_BurjKhalifa"):
            # High-altitude wind sweep + golden pendulum chime
            add_mono(st + 0.05, synth_whoosh(1.60, 0.14, 1.8), -22.0, pan=0.12)
            add_mono(st + 0.55, synth_chime(1120.0, 0.60), -25.0, pan=-0.08)
        elif sc.startswith("D"):
            add_mono(st + 0.08, synth_chime(1080.0, 0.42), -24.0, pan=0.0)
        prev_scene = sc

    # Write 48kHz stereo 16-bit Foley.wav
    pcm = array.array("h", [0]) * (T * 2)
    for i in range(T):
        lv = max(-1.0, min(1.0, left[i]))
        rv = max(-1.0, min(1.0, right[i]))
        pcm[2 * i] = int(lv * 32767)
        pcm[2 * i + 1] = int(rv * 32767)
    with wave.open(FOLEY_WAV, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(R)
        wf.writeframes(pcm.tobytes())
    print("Saved Foley stem:", FOLEY_WAV)

    # Mix Voice-ZH.wav + Foley.wav + smooth sidechain-ducked BGM (long_doc_bed.mp3)
    fo_st = max(0.0, total_sec - 3.2)
    fc = (
        "[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[vo_mix][vo_sc];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo[fx];"
        f"[2:a]aresample=48000,aformat=channel_layouts=stereo,lowpass=f=3500,volume=-24.5dB,"
        f"afade=t=in:st=2.6:d=2.2,afade=t=out:st={fo_st:.2f}:d=3.2[bgm_pre];"
        "[bgm_pre][vo_sc]sidechaincompress=threshold=0.02:ratio=3.5:attack=60:release=420:makeup=1[bgm_duck];"
        "[vo_mix][fx][bgm_duck]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", VOICE_WAV,
        "-i", FOLEY_WAV,
        "-stream_loop", "-1", "-i", BGM_MP3,
        "-filter_complex", fc,
        "-map", "[aout]", "-t", f"{total_sec:.3f}",
        "-ar", str(R), "-ac", "2", "-c:a", "pcm_s16le", MIX_RAW
    ], check=True)

    # Two-pass EBU R128 loudness normalization (-14.5 LUFS / -1.2 dBTP)
    p1 = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", MIX_RAW,
        "-af", "loudnorm=I=-14.5:TP=-1.2:LRA=7:print_format=json",
        "-f", "null", "-"
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    st = json.loads(m.group(0))
    print(f"Raw mix loudness: I={st['input_i']} LUFS, TP={st['input_tp']} dBTP")
    ln = (
        f"loudnorm=I=-14.5:TP=-1.2:LRA=7:linear=true:"
        f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
        f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
        f"offset={st['target_offset']}"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", MIX_RAW,
        "-af", ln, "-ar", str(R), "-ac", "2", "-c:a", "pcm_s16le", MIX_NORM
    ], check=True)
    print("DONE! EP05-Ultimate normalized mix saved:", MIX_NORM)


if __name__ == "__main__":
    main()
