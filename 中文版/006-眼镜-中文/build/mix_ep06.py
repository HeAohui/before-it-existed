#!/usr/bin/env python3
"""
EP06 (EP10-Benchmark) Broadcast Audio Mixer (48 kHz Stereo)
- Synthesizes event-synced 48 kHz Foley SFX (crystal tap, glass shatter on sneeze, lens slice click,
  Prague toy-motor centrifuge hum, LASIK UV laser pulse, optical chimes)
- Holds BGM completely silent during the first 4.5s hook (EP10 Benchmark!), then smoothly fades in
  `long_doc_bed.mp3` with voice-triggered sidechain ducking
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

BASE = "/Users/hectorhe/万物进化/中文版/006-眼镜-中文"
VOICE_WAV = os.path.join(BASE, "素材-中文配音", "Voice-ZH.wav")
TIMELINE_JSON = os.path.join(BASE, "build", "timeline.json")
FOLEY_WAV = os.path.join(BASE, "素材-中文配音", "Foley.wav")
BGM_MP3 = "/Users/hectorhe/万物进化/assets/bgm/long_doc_bed.mp3"
MIX_RAW = os.path.join(BASE, "build", "mix_raw.wav")
MIX_NORM = os.path.join(BASE, "build", "mix_norm.wav")

R = 48000
rng = random.Random(202606)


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
            out[i] = lp * (math.sin(math.pi * i / n) ** shape)
        return out

    def synth_glass_chime(hz=1480.0, dur_s=0.48):
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        for i in range(n):
            z = i / R
            out[i] = (
                math.exp(-7.5 * z / dur_s) * math.sin(2.0 * math.pi * hz * z)
                + 0.42 * math.exp(-12.0 * z / dur_s) * math.sin(2.0 * math.pi * hz * 2.13 * z)
                + 0.18 * math.exp(-16.0 * z / dur_s) * math.sin(2.0 * math.pi * hz * 3.41 * z)
            )
        return out

    def synth_shatter(dur_s=0.42):
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        for k in range(6):
            off = int(k * 0.035 * R)
            hz = 2200.0 + k * 430.0
            for i in range(off, min(n, off + int(0.16 * R))):
                z = (i - off) / R
                out[i] += math.exp(-26.0 * z) * math.sin(2.0 * math.pi * hz * z) * 0.45
                out[i] += rng.uniform(-1.0, 1.0) * math.exp(-50.0 * z) * 0.35
        return out

    def synth_motor_spin(dur_s=1.4):
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        for i in range(n):
            z = i / R
            freq = 110.0 + 170.0 * (i / n)
            env = math.sin(math.pi * i / n) ** 1.5
            out[i] = (math.sin(2.0 * math.pi * freq * z) * 0.55 + math.sin(4.0 * math.pi * freq * z) * 0.25) * env
        return out

    def synth_laser_pulse(dur_s=0.35):
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        for i in range(n):
            z = i / R
            freq = 1800.0 - 950.0 * (i / n)
            out[i] = math.sin(2.0 * math.pi * freq * z) * math.exp(-8.0 * z / dur_s)
        return out

    prev_scene = None
    for row in lines:
        sc = row["scene"]
        st = row["start"]
        if sc == prev_scene:
            continue
        if sc == "D01_alhazen_light":
            add_mono(st + 0.12, synth_glass_chime(1320.0, 0.55), -22.0, pan=0.05)
        elif sc in ("V05_ReadingStone", "D02_reading_stone"):
            add_mono(st + 0.10, synth_glass_chime(980.0, 0.45), -23.0, pan=-0.08)
        elif sc in ("V09_PinchFall", "S09_PinchFall"):
            add_mono(st + 0.25, synth_shatter(0.45), -17.0, pan=0.06)
        elif sc == "D03_concave_convex":
            add_mono(st + 0.10, synth_glass_chime(1520.0, 0.48), -22.0, pan=0.0)
            add_mono(st + 0.35, synth_whoosh(0.32, 0.24, 1.8), -26.0, pan=-0.05)
        elif sc in ("V15_SliceBifocal", "D04_bifocal_split"):
            add_mono(st + 0.20, synth_glass_chime(2150.0, 0.22), -19.0, pan=0.08)
            add_mono(st + 0.32, synth_whoosh(0.18, 0.45, 1.2), -23.0, pan=-0.08)
        elif sc in ("V18_KitchenHydrogel", "D05_glass_vs_hydrogel"):
            add_mono(st + 0.15, synth_motor_spin(1.40), -25.0, pan=0.0)
        elif sc in ("D06_lasik_cornea", "V20_LasikLaser"):
            for k in range(3):
                add_mono(st + 0.18 + k * 0.28, synth_laser_pulse(0.24), -21.0, pan=-0.10 + k * 0.10)
        elif sc.startswith("D"):
            add_mono(st + 0.08, synth_glass_chime(1180.0, 0.42), -24.0, pan=0.0)
        prev_scene = sc

    pcm = array.array("h", [0]) * (T * 2)
    for i in range(T):
        pcm[2 * i] = int(max(-1.0, min(1.0, left[i])) * 32767)
        pcm[2 * i + 1] = int(max(-1.0, min(1.0, right[i])) * 32767)
    with wave.open(FOLEY_WAV, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(R)
        wf.writeframes(pcm.tobytes())
    print("Saved Foley stem:", FOLEY_WAV)

    # EP10 Benchmark: Hold BGM completely silent for first 4.5s hook, then fade in + sidechain duck!
    fo_st = max(0.0, total_sec - 3.2)
    fc = (
        "[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[vo_mix][vo_sc];"
        "[1:a]aresample=48000,aformat=channel_layouts=stereo[fx];"
        f"[2:a]aresample=48000,aformat=channel_layouts=stereo,lowpass=f=3500,volume=-24.5dB,"
        f"afade=t=in:st=4.5:d=2.2,afade=t=out:st={fo_st:.2f}:d=3.2[bgm_pre];"
        "[bgm_pre][vo_sc]sidechaincompress=threshold=0.02:ratio=3.5:attack=60:release=420:makeup=1[bgm_duck];"
        "[vo_mix][fx][bgm_duck]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", VOICE_WAV, "-i", FOLEY_WAV, "-stream_loop", "-1", "-i", BGM_MP3,
        "-filter_complex", fc, "-map", "[aout]", "-t", f"{total_sec:.3f}",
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
    print("DONE! EP06 (EP10-Benchmark) normalized mix saved:", MIX_NORM)


if __name__ == "__main__":
    main()
