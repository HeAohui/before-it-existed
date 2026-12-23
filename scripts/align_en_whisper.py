#!/usr/bin/env python3
"""
100% FREE, Local Offline English Audio -> Exact Sentence Timings (.timings.json)
Uses Homebrew `whisper-cpp` (`whisper-cli`) + `ggml-base.en.bin` on Apple Silicon Metal GPU.
Zero ElevenLabs credits, zero cloud APIs!
"""

import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, "/Users/hectorhe/万物进化/scripts")
from timeline_sync import build_sentence_timings_from_words

MODEL_PATH = "/Users/hectorhe/万物进化/.whisper_models/ggml-base.en.bin"
WHISPER_CLI = "/opt/homebrew/bin/whisper-cli"


def transcribe_mp3_to_words(mp3_path):
    """Runs local whisper-cli on mp3_path and returns word-level [{'text', 'start', 'end'}, ...]."""
    with tempfile.TemporaryDirectory() as td:
        wav_path = os.path.join(td, "audio.wav")
        out_prefix = os.path.join(td, "out")
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", mp3_path,
            "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", wav_path
        ], check=True)
        subprocess.run([
            WHISPER_CLI, "-ng", "-m", MODEL_PATH, "-f", wav_path,
            "-l", "en", "-ojf", "-of", out_prefix, "-np"
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        json_path = out_prefix + ".json"
        data = json.load(open(json_path, "r", encoding="utf-8"))

        # Merge BPE tokens into clean words with exact start/end seconds
        words = []
        cur_text = ""
        cur_start = None
        cur_end = None

        def flush():
            nonlocal cur_text, cur_start, cur_end
            t = cur_text.strip()
            if t and cur_start is not None and cur_end is not None:
                words.append({"text": t, "start": cur_start, "end": cur_end})
            cur_text = ""
            cur_start = None
            cur_end = None

        for seg in data.get("transcription", []):
            for tok in seg.get("tokens", []):
                txt = tok.get("text", "")
                if txt.startswith("[_") and txt.endswith("]"):
                    continue
                offs = tok.get("offsets", {})
                st = offs.get("from", 0) / 1000.0
                ed = offs.get("to", 0) / 1000.0
                if txt.startswith(" ") or txt.startswith("\n"):
                    flush()
                    cur_text = txt.lstrip()
                    cur_start = st
                    cur_end = ed
                else:
                    if cur_start is None:
                        cur_start = st
                    cur_text += txt
                    cur_end = max(cur_end or ed, ed)
            flush()
        return words


def align_act(mp3_path, script_lines, out_timings_json):
    words = transcribe_mp3_to_words(mp3_path)
    lines = build_sentence_timings_from_words(words, script_lines, out_timings_json)
    return lines
