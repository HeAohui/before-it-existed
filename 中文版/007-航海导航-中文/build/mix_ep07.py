#!/usr/bin/env python3
"""
EP07 (EP10-Benchmark) Broadcast Audio Mixer (48 kHz Stereo)
- Synthesizes event-synced 48 kHz Foley SFX (midnight ocean wave swell, compass water shimmer,
  1707 Scilly shipwreck impact/thunder, precision mechanical chronometer tick-tock, GPS atomic clock pulses)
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

BASE = "/Users/hectorhe/万物进化/中文版/007-航海导航-中文"
VOICE_WAV = os.path.join(BASE, "素材-中文配音", "Voice-ZH.wav")
TIMELINE_JSON = os.path.join(BASE, "build", "timeline.json")
FOLEY_WAV = os.path.join(BASE, "素材-中文配音", "Foley.wav")
BGM_MP3 = "/Users/hectorhe/万物进化/assets/bgm/long_doc_bed.mp3"
MIX_RAW = os.path.join(BASE, "build", "mix_raw.wav")
MIX_NORM = os.path.join(BASE, "build", "mix_norm.wav")

R = 48000
rng = random.Random(202607)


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

    def synth_ocean_swell(dur_s=2.4):
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        lp1 = 0.0
        lp2 = 0.0
        for i in range(n):
            lp1 += 0.055 * (rng.uniform(-1.0, 1.0) - lp1)
            lp2 += 0.018 * (lp1 - lp2)
            out[i] = lp2 * (math.sin(math.pi * i / n) ** 1.6)
        return out

    def synth_shipwreck_crash(dur_s=1.15):
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        lp = 0.0
        for i in range(n):
            z = i / R
            lp += 0.14 * (rng.uniform(-1.0, 1.0) - lp)
            boom = math.sin(2.0 * math.pi * (68.0 - 24.0 * (i / n)) * z) * math.exp(-3.8 * z)
            crack = lp * math.exp(-5.5 * z) * 0.85
            out[i] = boom * 0.75 + crack * 0.65
        return out

    def synth_clock_ticks(count=8, interval=0.25):
        dur_s = count * interval + 0.12
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        for k in range(count):
            off = int(k * interval * R)
            hz = 2900.0 if k % 2 == 0 else 2350.0
            for i in range(off, min(n, off + int(0.032 * R))):
                z = (i - off) / R
                out[i] += math.exp(-150.0 * z) * math.sin(2.0 * math.pi * hz * z)
        return out

    def synth_chime(hz=1240.0, dur_s=0.45):
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        for i in range(n):
            z = i / R
            out[i] = (
                math.exp(-7.5 * z / dur_s) * math.sin(2.0 * math.pi * hz * z)
                + 0.35 * math.exp(-12.0 * z / dur_s) * math.sin(2.0 * math.pi * hz * 2.02 * z)
            )
        return out

    def synth_gps_ping(dur_s=0.18, hz=1860.0):
        n = max(32, int(round(dur_s * R)))
        out = [0.0] * n
        for i in range(n):
            z = i / R
            out[i] = math.sin(2.0 * math.pi * hz * z) * math.exp(-14.0 * z / dur_s)
        return out

    prev_scene = None
    for row in lines:
        sc = row["scene"]
        st = row["start"]
        if sc == prev_scene:
            continue
        if sc in ("V01_MidnightOcean", "V03_PolynesianSwell"):
            add_mono(st + 0.05, synth_ocean_swell(2.6), -23.0, pan=0.0)
        elif sc == "D01_swell_refraction":
            add_mono(st + 0.10, synth_ocean_swell(1.8), -25.0, pan=-0.05)
            add_mono(st + 0.12, synth_chime(980.0, 0.45), -23.0, pan=0.06)
        elif sc == "V05_SongCompass":
            add_mono(st + 0.15, synth_chime(1380.0, 0.55), -22.0, pan=-0.05)
        elif sc in ("D02_latitude_angle", "V07_Astrolabe"):
            add_mono(st + 0.12, synth_chime(1120.0, 0.48), -23.0, pan=0.05)
        elif sc == "V11_ScillyWreck":
            add_mono(st + 0.18, synth_shipwreck_crash(1.20), -17.5, pan=0.0)
        elif sc in ("D03_time_to_longitude", "D04_pendulum_vs_h1", "V15_HarrisonH1", "V16_H4Watch", "D05_h4_error_budget"):
            add_mono(st + 0.15, synth_clock_ticks(8, 0.25), -20.5, pan=0.05)
        elif sc in ("V19_GPSOrbit", "S20_AtomicClock", "D06_gps_trilateration"):
            for k in range(4):
                add_mono(st + 0.14 + k * 0.24, synth_gps_ping(0.18, 1650.0 + k * 140.0), -21.5, pan=-0.12 + k * 0.08)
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
        "-filter_complex", fc, "-map", "[aout]",
        "-t", f"{total_sec:.3f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", MIX_RAW
    ], check=True)

    # 2-pass EBU R128 loudness normalization: -14.5 LUFS / -1.2 dBTP
    p1 = subprocess.run([
        "ffmpeg", "-i", MIX_RAW,
        "-af", "loudnorm=I=-14.5:TP=-1.2:LRA=9:print_format=json",
        "-f", "null", "-"
    ], capture_output=True, text=True, check=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError("loudnorm JSON parse failed")
    st_json = json.loads(m.group(0))
    print(f"Raw mix loudness: I={st_json['input_i']} LUFS, TP={st_json['input_tp']} dBTP")

    ln_filter = (
        f"loudnorm=I=-14.5:TP=-1.2:LRA=9:linear=true:"
        f"measured_I={st_json['input_i']}:measured_TP={st_json['input_tp']}:"
        f"measured_LRA={st_json['input_lra']}:measured_thresh={st_json['input_thresh']}:"
        f"offset={st_json['target_offset']}"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", MIX_RAW,
        "-af", ln_filter, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", MIX_NORM
    ], check=True)
    print("DONE! EP07 (EP10-Benchmark) normalized mix saved:", MIX_NORM)


if __name__ == "__main__":
    main()
