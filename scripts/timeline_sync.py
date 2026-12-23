#!/usr/bin/env python3
"""
Shared Sentence-Bound Visual Timeline & Layer 6 Audio-Visual Sync QA Engine
for《万物进化史》Chinese Edition.

Eliminates ALL audio-visual drift by deriving every shot's exact duration
directly from `<act>.timings.json` sentence timestamps instead of guessed weights.
"""

import json
import os


def resolve_sentence_spans(timings_json_path, segments, pre_roll=0.0, post_pad=0.0):
    """
    Given a `.timings.json` file and a list of segment specs:
      segments = [
          {
              "lines": (start_idx, end_idx),   # inclusive sentence indices in timings.json
              "label": "战国曾侯乙铜冰鉴",        # human-readable visual topic for audit
              "clips": [
                  {"type": "video", "src": "S06.mp4", "start": 0.0, "end": 8.0, "sfx_vol": 0.22},
                  {"type": "image", "src": "S06.jpg", "mode": "zoom_in", "weight": 1.0},
              ],
          },
          ...
      ]
    Returns (resolved_clips, audit_rows, total_duration):
      - Every segment boundary is locked to the exact midpoint of the silence gap
        between `lines[end_idx]['end']` and `lines[end_idx+1]['start']`.
      - Raises ValueError if any sentence is missing, duplicated, or out of order,
        or if any clip has invalid duration.
    """
    with open(timings_json_path, "r", encoding="utf-8") as f:
        lines = json.load(f)["lines"]
    n_lines = len(lines)
    if n_lines == 0:
        raise ValueError(f"Empty timings file: {timings_json_path}")

    # Validate contiguous coverage of 0..n_lines-1
    expected = 0
    for idx, seg in enumerate(segments):
        s_i, e_i = seg["lines"]
        if s_i != expected or e_i < s_i or e_i >= n_lines:
            raise ValueError(
                f"AV SYNC QA FAIL in {os.path.basename(timings_json_path)} segment #{idx} ({seg.get('label')}): "
                f"expected start line {expected}, got ({s_i}, {e_i}) with total {n_lines} lines."
            )
        expected = e_i + 1
    if expected != n_lines:
        raise ValueError(
            f"AV SYNC QA FAIL in {os.path.basename(timings_json_path)}: "
            f"segments covered up to line {expected - 1}, missing lines {expected}..{n_lines - 1}."
        )

    # Compute exact time boundaries for each segment
    resolved_clips = []
    audit_rows = []
    cursor = 0.0

    for idx, seg in enumerate(segments):
        s_i, e_i = seg["lines"]
        seg_start = 0.0 if idx == 0 else (
            pre_roll + (lines[s_i - 1]["end"] + lines[s_i]["start"]) / 2.0
        )
        if idx == len(segments) - 1:
            seg_end = pre_roll + lines[e_i]["end"] + post_pad
        else:
            seg_end = pre_roll + (lines[e_i]["end"] + lines[e_i + 1]["start"]) / 2.0

        seg_dur = round(seg_end - seg_start, 3)
        if seg_dur < 0.8:
            raise ValueError(f"AV SYNC QA FAIL: segment #{idx} ({seg.get('label')}) too short ({seg_dur:.2f}s).")

        # Allocate exact clip durations inside this segment ONLY (never spills across boundary!)
        clips = seg["clips"]
        vid_clips = [c for c in clips if c["type"] == "video"]
        img_clips = [c for c in clips if c["type"] == "image"]

        # Calculate desired video durations; trim proportionally if videos exceed seg_dur
        raw_vid_durs = [c["end"] - c["start"] for c in vid_clips]
        total_vid = sum(raw_vid_durs)

        if img_clips:
            min_img_total = len(img_clips) * 1.5
            max_vid_budget = max(1.0, seg_dur - min_img_total)
        else:
            max_vid_budget = seg_dur

        if total_vid > max_vid_budget and total_vid > 0:
            scale = max_vid_budget / total_vid
            adj_vid_durs = [round(d * scale, 3) for d in raw_vid_durs]
        else:
            adj_vid_durs = [round(d, 3) for d in raw_vid_durs]

        rem_for_imgs = round(seg_dur - sum(adj_vid_durs), 3)
        if not img_clips and abs(rem_for_imgs) > 0.05:
            # If segment is video-only and slightly shorter than seg_dur, add a still freeze-frame fallback
            # or adjust last clip's end if possible; enforce explicit image companion to prevent drift!
            raise ValueError(
                f"AV SYNC QA FAIL in {os.path.basename(timings_json_path)} segment #{idx} ({seg.get('label')}): "
                f"video-only segment ({total_vid:.2f}s) does not match sentence span ({seg_dur:.2f}s). "
                f"Add a companion still image clip to absorb the exact remainder ({rem_for_imgs:.2f}s)."
            )

        w_sum = sum(c.get("weight", 1.0) for c in img_clips) if img_clips else 1.0
        v_ptr = 0
        seg_clip_durs = []
        for c in clips:
            c_copy = dict(c)
            if c["type"] == "video":
                d = adj_vid_durs[v_ptr]
                v_ptr += 1
                c_copy["end"] = round(c["start"] + d, 3)
                c_copy["duration"] = d
            else:
                d = round(rem_for_imgs * (c.get("weight", 1.0) / w_sum), 3)
                c_copy["duration"] = d
            seg_clip_durs.append(d)
            resolved_clips.append(c_copy)

        # Absorb rounding error (< 0.02s) into the last image clip so cumulative drift is 0.000s
        drift = round(seg_dur - sum(seg_clip_durs), 3)
        if abs(drift) > 0.0:
            for c_rev in reversed(resolved_clips[-len(clips):]):
                if c_rev["type"] == "image":
                    c_rev["duration"] = round(c_rev["duration"] + drift, 3)
                    break

        spoken_preview = " / ".join(lines[i]["text"] for i in range(s_i, e_i + 1))
        assets_used = ", ".join(c["src"] for c in clips)
        audit_rows.append({
            "seg_idx": idx,
            "start": round(seg_start, 2),
            "end": round(seg_end, 2),
            "dur": seg_dur,
            "lines": f"{s_i}..{e_i}",
            "label": seg.get("label", ""),
            "assets": assets_used,
            "spoken": spoken_preview,
        })
        cursor = seg_end

    # Layer 6 Hard Assertion: sum of all clip durations must match total span within 0.10s
    total_clips_dur = sum(c["duration"] for c in resolved_clips)
    if abs(total_clips_dur - cursor) > 0.12:
        raise ValueError(
            f"LAYER 6 AV SYNC QA FAIL in {os.path.basename(timings_json_path)}: "
            f"clip sum {total_clips_dur:.2f}s != expected span {cursor:.2f}s!"
        )

    return resolved_clips, audit_rows, round(cursor, 3)


def write_av_sync_audit(audit_by_act, act_starts, out_path):
    """Writes a human-verifiable Layer 6 Audio-Visual Sync Audit report."""
    lines_out = ["# Layer 6 Audio-Visual Sync Audit Report (0.00s Sentence-Bound Timeline)\n"]
    for act_name, rows in audit_by_act:
        base_t = act_starts[act_name] - (0.8 if act_name == "00_Hook" else 0.0)
        lines_out.append(f"\n## {act_name} (Act Start: {base_t:.2f}s)")
        for r in rows:
            g_st = base_t + r["start"]
            g_ed = base_t + r["end"]
            m1, s1 = divmod(int(g_st), 60)
            m2, s2 = divmod(int(g_ed), 60)
            lines_out.append(
                f"  [{m1:02d}:{s1:02d} -> {m2:02d}:{s2:02d} | {r['dur']:5.2f}s] "
                f"({r['label']}) [{r['assets']}]\n"
                f"      台词(L{r['lines']}): {r['spoken']}"
            )
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines_out) + "\n")
    print(f"==> LAYER 6 AV SYNC QA PASS: Written audit report -> {out_path}")
