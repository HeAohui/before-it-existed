#!/usr/bin/env python3
"""
Volcengine Doubao TTS 3.0 (seed-tts-2.0) reusable client for Before It Existed (EN & ZH Editions).
Default ZH voice: 云舟 3.0 (zh_male_m191_uranus_bigtts)
Default EN voice: Audiobook Akello Stone (multi_male_audiobookakellostone_v3_uranus_bigtts)
Supports both single-block synthesis and per-sentence exact-timing synthesis (0.000s subtitle drift!).
"""

import base64
import json
import os
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request

ROOT_DIR = "/Users/hectorhe/万物进化"
API_URL = "https://openspeech.bytedance.com/api/v3/tts/unidirectional"
API_URL_V3 = "https://voice.cn-beijing.volces.com/api/v3/text-to-speech/{speaker}/streaming"
DEFAULT_ZH_SPEAKER = "zh_male_m191_uranus_bigtts"
DEFAULT_EN_SPEAKER = "multi_male_audiobookakellostone_v3_uranus_bigtts"


def load_env(env_path=None):
    path = env_path or os.path.join(ROOT_DIR, ".env")
    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def get_audio_duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", path]
    )
    return float(json.loads(out)["format"]["duration"])


def synthesize_to_mp3(
    text: str,
    out_path: str,
    speaker: str = None,
    resource_id: str = None,
    speech_rate: int = 0,
    loudness_rate: int = 0,
    sample_rate: int = 24000,
    api_key: str = None,
    lang: str = "zh",
) -> str:
    """Synthesize EN or ZH text to an MP3 file using Volcengine V3 unidirectional API."""
    load_env()
    key = api_key or os.environ.get("VOLC_TTS_API_KEY")
    if not key:
        raise RuntimeError("Missing VOLC_TTS_API_KEY in environment or .env")

    if speaker:
        spk = speaker
    elif lang == "en":
        spk = os.environ.get("VOLC_TTS_SPEAKER_EN", DEFAULT_EN_SPEAKER)
    else:
        spk = os.environ.get("VOLC_TTS_SPEAKER", DEFAULT_ZH_SPEAKER)

    if "_v3_uranus_bigtts" in spk:
        # Doubao Seed-TTS 3.0 streaming endpoint
        url = API_URL_V3.format(speaker=spk)
        headers = {
            "Content-Type": "application/json",
            "X-Api-Key": key,
        }
        payload = {
            "text": text.strip(),
            "model_id": os.environ.get("VOLC_TTS_MODEL_V3", "doubao-seed-tts-3.0"),
            "enable_subtitle": False,
        }
    else:
        url = API_URL
        rid = resource_id or os.environ.get("VOLC_TTS_RESOURCE_ID", "seed-tts-2.0")
        headers = {
            "Content-Type": "application/json",
            "X-Api-Key": key,
            "X-Api-Resource-Id": rid,
        }
        payload = {
            "user": {"uid": f"before_it_existed_{lang}"},
            "req_params": {
                "text": text.strip(),
                "speaker": spk,
                "audio_params": {
                    "format": "mp3",
                    "sample_rate": sample_rate,
                    "speech_rate": speech_rate,
                    "loudness_rate": loudness_rate,
                },
            },
        }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Volc TTS HTTP {e.code}: {err_body}") from e

    audio_chunks = bytearray()
    text_str = raw.decode("utf-8", errors="ignore")
    for line in text_str.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("data:"):
            line = line[5:].strip()
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get("event") == "audio" and obj.get("audio"):
            audio_chunks.extend(base64.b64decode(obj["audio"]))
        elif obj.get("data"):
            audio_chunks.extend(base64.b64decode(obj["data"]))
        elif obj.get("event") == "error" or obj.get("code") not in (0, 20000000, None):
            raise RuntimeError(f"Volc TTS API Error: {obj}")

    if not audio_chunks:
        raise RuntimeError(f"Empty audio returned. Snippet: {text_str[:300]}")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(audio_chunks)
    return out_path


def synthesize_lines_with_exact_timings(
    lines: list,
    out_mp3: str,
    timings_json: str,
    gap_sec: float = 0.14,
    speaker: str = None,
    speech_rate: int = 0,
    lang: str = "zh",
):
    """
    Synthesize each subtitle sentence individually, trim leading/trailing silence,
    concatenate with a clean natural breath gap, and save exact physical timestamps (0.000s drift).
    """
    tmp = tempfile.mkdtemp(prefix="volc_lines_")
    try:
        wavs = []
        gap_wav = os.path.join(tmp, "gap.wav")
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
            "-t", f"{gap_sec:.3f}", "-c:a", "pcm_s16le", gap_wav
        ], check=True)

        timings = []
        cursor = 0.0
        for i, line in enumerate(lines):
            raw_mp3 = os.path.join(tmp, f"raw_{i:03d}.mp3")
            clean_wav = os.path.join(tmp, f"clean_{i:03d}.wav")
            synthesize_to_mp3(line, raw_mp3, speaker=speaker, speech_rate=speech_rate, lang=lang)
            # Trim excess leading/trailing silence cleanly and normalize to 48kHz PCM for frame-exact concat
            subprocess.run([
                "ffmpeg", "-y", "-v", "error",
                "-i", raw_mp3,
                "-af", "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.04,areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.06,areverse,aresample=48000",
                "-ac", "1", "-c:a", "pcm_s16le", clean_wav
            ], check=True)
            d = get_audio_duration(clean_wav)
            if d < 0.25:
                # Fallback if silence trim over-trimmed
                subprocess.run([
                    "ffmpeg", "-y", "-v", "error", "-i", raw_mp3,
                    "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", clean_wav
                ], check=True)
                d = get_audio_duration(clean_wav)
            timings.append({
                "start": round(cursor, 4),
                "end": round(cursor + d, 4),
                "text": line,
            })
            wavs.append(clean_wav)
            cursor += d
            if i < len(lines) - 1:
                wavs.append(gap_wav)
                cursor += gap_sec

        concat_list = os.path.join(tmp, "list.txt")
        with open(concat_list, "w") as f:
            for w in wavs:
                f.write(f"file '{w}'\n")

        os.makedirs(os.path.dirname(os.path.abspath(out_mp3)), exist_ok=True)
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", concat_list,
            "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "48000",
            out_mp3,
        ], check=True)

        with open(timings_json, "w", encoding="utf-8") as f:
            json.dump({"duration": round(cursor, 4), "lines": timings}, f, ensure_ascii=False, indent=2)
        return timings
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
