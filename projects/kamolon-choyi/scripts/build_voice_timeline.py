#!/usr/bin/env python3
"""Align Aura's original 37.8s Uzbek voiceover (1.00x speed, no pitch/time stretch)
onto the 51.00s Kamolon Choyi storyboard with word-level energy-based timestamps.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt

ROOT = Path(__file__).resolve().parents[1]
SRC_MP3 = ROOT / "seslendirme.mp3"
OUT_DIR = Path("/tmp/kamolon_render")
OUT_WAV = OUT_DIR / "voice_aligned.wav"
OUT_JSON = OUT_DIR / "voice_timeline.json"

SR = 48000
TOTAL_DUR = 51.00

# Exact slice-to-scene mapping verified against silencedetect (-32 dB, d=0.20s)
# (id, scene, src_start, src_end, dst_start, text, highlight_words)
SEGMENTS = [
    (
        "s0", "s0", 0.40, 4.20, 0.60,
        "Kamolon choyi — qish mavsumining eng mazali choyi.",
        ["Kamolon", "choyi", "qish"],
    ),
    (
        "s1", "s1", 4.25, 7.30, 5.35,
        "Avval shisha choynakni bug' bilan isitamiz.",
        ["bug'", "isitamiz"],
    ),
    (
        "s2", "s2", 7.45, 10.25, 9.45,
        "50 gramm apelsin — to'rt bo'lak.",
        ["50", "apelsin", "to'rt"],
    ),
    (
        "s3", "s3", 10.35, 13.45, 13.85,
        "3 gramm yalpiz, yengil ezamiz.",
        ["3", "yalpiz", "ezamiz"],
    ),
    (
        "s4a", "s4", 13.75, 15.80, 17.95,
        "30 millilitr limon,",
        ["30", "limon"],
    ),
    (
        "s4b", "s4", 16.05, 17.95, 20.25,
        "30 shakar siropi,",
        ["30", "shakar"],
    ),
    (
        "s4c", "s4", 18.25, 20.20, 22.55,
        "45 apelsin siropi,",
        ["45", "apelsin"],
    ),
    (
        "s4d", "s4", 20.45, 22.35, 24.85,
        "30 qulupnay pyuresi.",
        ["30", "qulupnay"],
    ),
    (
        "s5", "s5", 22.55, 25.20, 27.30,
        "Qoshiq bilan yaxshilab aralashtiramiz.",
        ["Qoshiq", "aralashtiramiz"],
    ),
    (
        "s6", "s6", 25.45, 27.75, 31.35,
        "5 gramm Earl Grey choyi.",
        ["5", "Earl", "Grey"],
    ),
    (
        "s7", "s7", 27.95, 29.60, 35.15,
        "Qaynoq suv quyamiz.",
        ["Qaynoq", "suv"],
    ),
    (
        "s8", "s8", 29.80, 32.45, 39.35,
        "Bug' bilan aralashtirib, ta'mini ochamiz.",
        ["Bug'", "ta'mini", "ochamiz"],
    ),
    (
        "s9a", "s9", 32.60, 34.65, 43.95,
        "Shamli taglikda tortiladi.",
        ["Shamli", "taglikda"],
    ),
    (
        "s9b", "s9", 34.95, 37.80, 47.45,
        "Kamolon osh — osh birlashtiradi.",
        ["Kamolon", "osh", "birlashtiradi"],
    ),
]

SCENES = [
    {"id": "s0", "start": 0.00, "end": 5.00, "frames": 150, "step_label": ""},
    {"id": "s1", "start": 5.00, "end": 9.00, "frames": 120, "step_label": "01 / 09"},
    {"id": "s2", "start": 9.00, "end": 13.50, "frames": 135, "step_label": "02 / 09"},
    {"id": "s3", "start": 13.50, "end": 17.80, "frames": 129, "step_label": "03 / 09"},
    {"id": "s4", "start": 17.80, "end": 27.00, "frames": 276, "step_label": "04 / 09"},
    {"id": "s5", "start": 27.00, "end": 31.00, "frames": 120, "step_label": "05 / 09"},
    {"id": "s6", "start": 31.00, "end": 34.80, "frames": 114, "step_label": "06 / 09"},
    {"id": "s7", "start": 34.80, "end": 39.00, "frames": 126, "step_label": "07 / 09"},
    {"id": "s8", "start": 39.00, "end": 43.50, "frames": 135, "step_label": "08 / 09"},
    {"id": "s9", "start": 43.50, "end": 51.00, "frames": 225, "step_label": "09 / 09"},
]


def decode_mp3_to_float(mp3_path: Path) -> np.ndarray:
    tmp_wav = OUT_DIR / "_vo_src_48k.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(mp3_path),
            "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le",
            str(tmp_wav),
        ],
        check=True,
    )
    sr, data = wavfile.read(tmp_wav)
    assert sr == SR
    if data.ndim == 1:
        data = np.stack([data, data], axis=1)
    tmp_wav.unlink(missing_ok=True)
    return data.astype(np.float32)


def polish_voice(audio: np.ndarray) -> np.ndarray:
    # Gentle 75 Hz high-pass to clean rumble + subtle presence tilt at 3.5 kHz
    b_hp, a_hp = butter(2, 75.0 / (SR * 0.5), btype="highpass")
    out = filtfilt(b_hp, a_hp, audio, axis=0).astype(np.float32)
    b_bp, a_bp = butter(2, [2200.0 / (SR * 0.5), 5500.0 / (SR * 0.5)], btype="bandpass")
    presence = filtfilt(b_bp, a_bp, out, axis=0).astype(np.float32)
    out = out + 0.14 * presence
    return out


def compute_word_timings(mono_seg: np.ndarray, abs_start: float, text: str) -> list[dict]:
    """Allocate words proportional to syllable/character weight across active speech envelope."""
    tokens = [t for t in text.split() if t not in ("—", "-", "–")]
    if not tokens:
        return []

    win = int(0.015 * SR)
    n_frames = max(1, len(mono_seg) // win)
    rms = np.sqrt(
        np.mean(mono_seg[: n_frames * win].reshape(n_frames, win) ** 2, axis=1) + 1e-12
    )
    thresh = max(float(np.max(rms)) * 0.08, 0.008)
    active = np.where(rms > thresh)[0]
    if len(active) == 0:
        t0, t1 = 0.0, len(mono_seg) / SR
        active_indices = np.arange(n_frames)
    else:
        t0 = active[0] * win / SR
        t1 = min(len(mono_seg) / SR, (active[-1] + 1) * win / SR)
        active_indices = np.arange(active[0], active[-1] + 1)

    # Energy-weighted cumulative distribution inside active speech range
    energy = np.maximum(rms[active_indices], thresh * 0.45)
    # Slightly boost pauses between words by keeping real RMS pauses shorter
    cdf = np.cumsum(energy)
    cdf = cdf / cdf[-1]

    def weight(tok: str) -> float:
        clean = tok.strip(",.!?;:'\"")
        if clean.isdigit():
            # Uzbek numbers spoken out ("50" -> ellik, "30" -> o'ttiz, "45" -> qirq besh)
            return {"50": 5.5, "30": 5.0, "45": 8.0, "3": 3.0, "5": 4.0}.get(clean, 4.0)
        vowels = sum(1 for ch in clean.lower() if ch in "aeiou")
        return max(1.8, len(clean) * 0.72 + vowels * 0.55)

    w_arr = np.array([weight(t) for t in tokens], dtype=np.float64)
    w_cum = np.concatenate([[0.0], np.cumsum(w_arr) / np.sum(w_arr)])

    # Map normalized energy quantiles to timestamps inside [t0, t1]
    t_axis = active_indices * win / SR
    words_out = []
    for i, tok in enumerate(tokens):
        ws = float(np.interp(w_cum[i], cdf, t_axis))
        we = float(np.interp(w_cum[i + 1], cdf, t_axis))
        if we <= ws:
            we = ws + 0.08
        words_out.append({
            "word": tok,
            "start": round(abs_start + max(0.0, ws), 3),
            "end": round(abs_start + min(len(mono_seg) / SR, we), 3),
        })
    return words_out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    src = decode_mp3_to_float(SRC_MP3)
    src_dur = len(src) / SR
    print(f"Source voice duration: {src_dur:.3f}s")

    src = polish_voice(src)
    out = np.zeros((int(round(TOTAL_DUR * SR)), 2), dtype=np.float32)

    fade_n = int(0.025 * SR)
    fade_in = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, fade_n))).astype(np.float32)[:, None]
    fade_out = fade_in[::-1]

    segments_meta = []
    words_all = []
    prev_end = -1.0

    for seg_id, scene_id, s0, s1, d0, text, highlights in SEGMENTS:
        i0 = max(0, int(round(s0 * SR)))
        i1 = min(len(src), int(round(s1 * SR)))
        clip = src[i0:i1].copy()
        if len(clip) > 2 * fade_n:
            clip[:fade_n] *= fade_in
            clip[-fade_n:] *= fade_out

        # Trim trailing/leading excessive dead air only for active speech metadata
        o0 = int(round(d0 * SR))
        o1 = min(len(out), o0 + len(clip))
        assert d0 >= prev_end - 0.001, f"Overlap detected at {seg_id}: {d0} < {prev_end}"
        clip_len = o1 - o0
        out[o0:o1] += clip[:clip_len]
        dst_end = o1 / SR
        prev_end = dst_end

        mono = np.mean(clip[:clip_len], axis=1)
        seg_words = compute_word_timings(mono, d0, text)
        for w in seg_words:
            w["seg"] = seg_id
            w["scene"] = scene_id
            w["highlight"] = any(h.lower() in w["word"].lower() for h in highlights)
        words_all.extend(seg_words)

        segments_meta.append({
            "id": seg_id,
            "scene": scene_id,
            "src_start": s0,
            "src_end": min(src_dur, s1),
            "start": round(d0, 3),
            "end": round(dst_end, 3),
            "text": text,
            "speech_start": seg_words[0]["start"] if seg_words else d0,
            "speech_end": seg_words[-1]["end"] if seg_words else dst_end,
            "words": seg_words,
        })
        print(f"  {seg_id:4s} -> [{d0:5.2f}s - {dst_end:5.2f}s] (src {s0:.2f}-{min(src_dur,s1):.2f}s) | {text}")

    peak = float(np.max(np.abs(out)))
    print(f"Aligned VO peak before save: {peak:.4f} ({20*np.log10(max(peak,1e-9)):.2f} dBFS)")
    if peak > 0.96:
        out *= 0.96 / peak

    # Write 24-bit/16-bit PCM WAV via scipy (int16 safe for ffmpeg)
    wavfile.write(OUT_WAV, SR, np.clip(out * 32767.0, -32768, 32767).astype(np.int16))

    payload = {
        "total_duration": TOTAL_DUR,
        "fps": 30,
        "total_frames": sum(s["frames"] for s in SCENES),
        "sample_rate": SR,
        "speed_factor": 1.0,
        "scenes": SCENES,
        "segments": segments_meta,
        "words": words_all,
    }
    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {OUT_WAV} ({len(out)/SR:.2f}s) & {OUT_JSON} ({len(words_all)} words, {payload['total_frames']} frames)")


if __name__ == "__main__":
    main()
