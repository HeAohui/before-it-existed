#!/usr/bin/env python3
"""
Volcengine Doubao TTS 3.0 (seed-tts-2.0) reusable client for Before It Existed (Chinese Edition).
Default voice: 云舟 3.0 (zh_male_m191_uranus_bigtts)
Reads VOLC_TTS_API_KEY from environment or /Users/hectorhe/万物进化/.env
"""

import base64
import json
import os
import urllib.error
import urllib.request

ROOT_DIR = "/Users/hectorhe/万物进化"
API_URL = "https://openspeech.bytedance.com/api/v3/tts/unidirectional"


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


def synthesize_to_mp3(
    text: str,
    out_path: str,
    speaker: str = None,
    resource_id: str = None,
    speech_rate: int = 0,
    loudness_rate: int = 0,
    sample_rate: int = 24000,
    api_key: str = None,
) -> str:
    """Synthesize Chinese text to an MP3 file using Volcengine V3 unidirectional API."""
    load_env()
    key = api_key or os.environ.get("VOLC_TTS_API_KEY")
    if not key:
        raise RuntimeError("Missing VOLC_TTS_API_KEY in environment or .env")

    rid = resource_id or os.environ.get("VOLC_TTS_RESOURCE_ID", "seed-tts-2.0")
    spk = speaker or os.environ.get("VOLC_TTS_SPEAKER", "zh_male_m191_uranus_bigtts")

    headers = {
        "Content-Type": "application/json",
        "X-Api-Key": key,
        "X-Api-Resource-Id": rid,
    }
    payload = {
        "user": {"uid": "before_it_existed_zh"},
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
        API_URL,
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
        if obj.get("data"):
            audio_chunks.extend(base64.b64decode(obj["data"]))
        elif obj.get("code") not in (0, 20000000, None):
            raise RuntimeError(f"Volc TTS API Error: {obj}")

    if not audio_chunks:
        raise RuntimeError(f"Empty audio returned. Snippet: {text_str[:300]}")

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(audio_chunks)
    return out_path
