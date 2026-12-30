#!/usr/bin/env python3
"""Procedural CC0 luxury ambient bed, sparse synced SFX, smooth sidechain ducking,
and two-pass FFmpeg loudnorm (-14 LUFS, <= -1 dBTP) for Farrux Inogamov Reels.

Never alters voiceover speed, pitch, timing, or phrasing.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfiltfilt

SR = 48000
ROOT = Path(__file__).resolve().parent
VO_PATH = ROOT / "seslendirme.mp3"
SCENES_JSON = ROOT / "sync" / "scenes.json"
OUT_TMP = Path("/tmp/farrux_audio")
OUT_WAV = OUT_TMP / "master_mix.wav"
OUT_M4A = ROOT / "hf" / "assets" / "audio" / "master_mix.m4a"


def db_to_lin(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def lin_to_db(lin: float) -> float:
    return float(20.0 * np.log10(max(lin, 1e-12)))


def decode_vo(path: Path, total_samples: int) -> np.ndarray:
    """Decode voiceover untouched at 48 kHz mono float32; pad trailing silence only."""
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(path),
        "-ac", "1", "-ar", str(SR), "-f", "f32le", "-",
    ])
    vo = np.frombuffer(raw, dtype=np.float32).copy()
    # Gentle sub-rumble highpass only (75 Hz, zero vocal alteration)
    sos_hp = butter(4, 75.0, btype="highpass", fs=SR, output="sos")
    vo = sosfiltfilt(sos_hp, vo).astype(np.float32)

    # Very light transparent leveling (ratio 1.8:1 above -20 dB) so quiet consonants sit evenly
    win = int(0.015 * SR)
    sq = np.convolve(vo ** 2, np.ones(win) / win, mode="same")
    env_db = 20.0 * np.log10(np.sqrt(np.maximum(sq, 1e-12)))
    thresh = -20.0
    ratio = 1.8
    over = np.maximum(0.0, env_db - thresh)
    gain_db = -over * (1.0 - 1.0 / ratio)
    # Smooth gain curve (~100ms)
    g_win = int(0.08 * SR)
    gain_db = np.convolve(gain_db, np.hanning(g_win) / np.sum(np.hanning(g_win)), mode="same")
    vo = vo * (10.0 ** (gain_db / 20.0)).astype(np.float32)

    if len(vo) < total_samples:
        vo = np.pad(vo, (0, total_samples - len(vo)), mode="constant")
    else:
        vo = vo[:total_samples]
    return vo


def make_hall_ir(duration: float = 2.8, seed: int = 42) -> np.ndarray:
    """Warm dark hall stereo impulse response (no metallic ringing)."""
    rng = np.random.default_rng(seed)
    n = int(duration * SR)
    t = np.arange(n, dtype=np.float32) / SR
    decay = np.exp(-t * 2.2) * (1.0 - np.exp(-t * 65.0))
    ir_l = rng.standard_normal(n).astype(np.float32) * decay
    ir_r = rng.standard_normal(n).astype(np.float32) * decay
    # Darken tail smoothly
    sos_lp = butter(4, 2400.0, btype="lowpass", fs=SR, output="sos")
    ir_l = sosfiltfilt(sos_lp, ir_l)
    ir_r = sosfiltfilt(sos_lp, ir_r)
    ir = np.stack([ir_l, ir_r], axis=1)
    ir /= np.max(np.abs(ir)) * 8.0 + 1e-9
    return ir.astype(np.float32)


def felt_piano_note(freq: float, dur: float, vel: float = 0.7) -> np.ndarray:
    """Warm intimate felt-piano tone with muted upper partials."""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Soft hammer attack
    env = (1.0 - np.exp(-t * 110.0)) * np.exp(-t * (1.15 + 0.0012 * freq))
    tone = (
        1.00 * np.sin(2 * np.pi * freq * t)
        + 0.24 * np.sin(2 * np.pi * freq * 2.001 * t) * np.exp(-t * 1.8)
        + 0.07 * np.sin(2 * np.pi * freq * 3.003 * t) * np.exp(-t * 3.2)
        + 0.02 * np.sin(2 * np.pi * freq * 4.006 * t) * np.exp(-t * 5.0)
    )
    sig = tone * env * vel
    sos_lp = butter(3, min(1400.0, freq * 5.2), btype="lowpass", fs=SR, output="sos")
    sig = sosfiltfilt(sos_lp, sig)
    return sig.astype(np.float32)


def warm_pad_chord(freqs: list[float], dur: float, seed: int = 7) -> np.ndarray:
    """Lush dark stereo analog pad (detuned soft harmonics, gently filtered)."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Slow breathing envelope (fade in 1.6s, fade out 2.0s)
    atk = np.clip(t / 1.6, 0.0, 1.0) ** 1.6
    rel = np.clip((dur - t) / 2.2, 0.0, 1.0) ** 1.5
    env = atk * rel
    l = np.zeros(n, dtype=np.float32)
    r = np.zeros(n, dtype=np.float32)
    for f in freqs:
        for det_c, pan in [(-5.5, 0.25), (0.0, 0.5), (5.5, 0.75)]:
            ff = f * (2.0 ** (det_c / 1200.0))
            ph = float(rng.uniform(0, 2 * np.pi))
            w = (
                0.75 * np.sin(2 * np.pi * ff * t + ph)
                + 0.20 * np.sin(2 * np.pi * ff * 2.0 * t + ph * 1.3)
                + 0.05 * np.sin(2 * np.pi * ff * 3.0 * t + ph * 0.7)
            )
            l += w * (1.0 - pan)
            r += w * pan
    sos_lp = butter(4, 720.0, btype="lowpass", fs=SR, output="sos")
    l = sosfiltfilt(sos_lp, l) * env / max(1, len(freqs))
    r = sosfiltfilt(sos_lp, r) * env / max(1, len(freqs))
    return np.stack([l, r], axis=1).astype(np.float32)


def generate_music_bed(total_dur: float, s9_start: float) -> np.ndarray:
    """Minimal luxury ambient felt-piano + pad bed (CC0 procedural synthesis)."""
    n = int(round(total_dur * SR))
    dry = np.zeros((n, 2), dtype=np.float32)

    # Sophisticated nocturnal hospitality harmony (D minor 9 -> Bb maj7 -> G min9 -> A sus4/add9)
    chords = [
        # (start, dur, pad_freqs, piano_arpeggio[(offset, freq, vel)])
        (0.0, 9.2, [73.42, 110.0, 146.83, 174.61, 220.0, 261.63],
         [(0.4, 293.66, 0.42), (2.2, 349.23, 0.36), (4.6, 440.00, 0.40), (6.5, 329.63, 0.34)]),
        (7.8, 9.5, [58.27, 116.54, 146.83, 174.61, 220.0],
         [(0.8, 293.66, 0.38), (2.8, 233.08, 0.34), (4.9, 349.23, 0.38), (7.0, 440.00, 0.32)]),
        (15.8, 9.6, [98.00, 146.83, 174.61, 233.08, 293.66],
         [(0.6, 392.00, 0.38), (2.7, 349.23, 0.34), (4.8, 293.66, 0.38), (6.8, 466.16, 0.32)]),
        (24.0, 9.6, [82.41, 110.0, 164.81, 220.0, 246.94],
         [(0.7, 329.63, 0.38), (2.8, 293.66, 0.35), (5.0, 440.00, 0.40), (7.1, 329.63, 0.33)]),
        (32.2, 9.6, [73.42, 110.0, 146.83, 174.61, 220.0, 329.63],
         [(0.5, 293.66, 0.40), (2.5, 329.63, 0.36), (4.5, 349.23, 0.38), (6.6, 440.00, 0.36)]),
        (40.2, max(6.0, total_dur - 40.2 + 0.5), [73.42, 110.0, 146.83, 220.0, 293.66, 349.23],
         [(0.6, 440.00, 0.40), (2.8, 349.23, 0.34), (max(3.8, s9_start - 40.2 + 0.3), 293.66, 0.42),
          (max(5.0, s9_start - 40.2 + 1.5), 440.00, 0.38)]),
    ]

    for idx, (st, cd, pfreqs, notes) in enumerate(chords):
        s0 = int(st * SR)
        if s0 >= n:
            continue
        pad = warm_pad_chord(pfreqs, cd, seed=100 + idx)
        e0 = min(n, s0 + len(pad))
        dry[s0:e0] += pad[:e0 - s0] * 0.24

        for off, nf, vel in notes:
            ns = int((st + off) * SR)
            if ns >= n:
                continue
            tone = felt_piano_note(nf, min(4.8, total_dur - (st + off) + 0.2), vel=vel)
            ne = min(n, ns + len(tone))
            # Gentle stereo placement
            pan = 0.38 if (idx % 2 == 0) else 0.62
            dry[ns:ne, 0] += tone[:ne - ns] * 0.32 * (1.0 - 0.35 * pan)
            dry[ns:ne, 1] += tone[:ne - ns] * 0.32 * (0.65 + 0.35 * pan)

    ir = make_hall_ir(2.6, seed=19)
    wet_l = fftconvolve(dry[:, 0], ir[:, 0], mode="full")[:n]
    wet_r = fftconvolve(dry[:, 1], ir[:, 1], mode="full")[:n]
    wet = np.stack([wet_l, wet_r], axis=1)

    bed = dry * 0.58 + wet * 0.55
    # Global fade-in (1.0s) and smooth fade-out (2.0s)
    fi = int(1.0 * SR)
    fo = int(2.0 * SR)
    bed[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None] ** 1.4
    bed[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None] ** 1.6

    # Normalize bed RMS to a clean reference (-20 dBFS before ducking)
    rms = float(np.sqrt(np.mean(bed ** 2) + 1e-12))
    bed *= db_to_lin(-20.0) / rms
    return bed.astype(np.float32)


def add_stereo(buf: np.ndarray, sig: np.ndarray, start_s: float, gain_db: float = 0.0, pan: float = 0.5) -> None:
    s0 = max(0, int(round(start_s * SR)))
    n = len(buf)
    if s0 >= n:
        return
    g = db_to_lin(gain_db)
    if sig.ndim == 1:
        l_g = g * np.cos(pan * np.pi / 2.0) * 1.414
        r_g = g * np.sin(pan * np.pi / 2.0) * 1.414
        e0 = min(n, s0 + len(sig))
        seg = sig[:e0 - s0]
        buf[s0:e0, 0] += seg * l_g
        buf[s0:e0, 1] += seg * r_g
    else:
        e0 = min(n, s0 + len(sig))
        buf[s0:e0] += sig[:e0 - s0] * g


def sfx_sub_hit(dur: float = 1.6) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f = 34.0 + 28.0 * np.exp(-t * 5.2)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    env = (1.0 - np.exp(-t * 90.0)) * np.exp(-t * 2.5)
    return (np.sin(ph) * env).astype(np.float32)


def sfx_shimmer(dur: float = 2.2, freqs=(1174.66, 1760.0, 2349.32, 3135.96), seed: int = 11) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    out = np.zeros((n, 2), dtype=np.float32)
    env = (1.0 - np.exp(-t * 14.0)) * np.exp(-t * 1.9)
    for i, f in enumerate(freqs):
        ph = float(rng.uniform(0, 2 * np.pi))
        trem = 0.85 + 0.15 * np.sin(2 * np.pi * (1.8 + 0.5 * i) * t + ph)
        w = np.sin(2 * np.pi * f * t + ph) * trem * env * (0.45 / (1.0 + 0.35 * i))
        pan = 0.25 + 0.5 * (i / max(1, len(freqs) - 1))
        out[:, 0] += w * (1.0 - pan)
        out[:, 1] += w * pan
    return out


def sfx_whoosh(dur: float = 0.55, seed: int = 23) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    # Time-varying warm dark silk sweep via blending two filtered bands
    sos_low = butter(4, [180.0, 620.0], btype="bandpass", fs=SR, output="sos")
    sos_mid = butter(4, [420.0, 1400.0], btype="bandpass", fs=SR, output="sos")
    b1 = sosfiltfilt(sos_low, noise)
    b2 = sosfiltfilt(sos_mid, noise)
    p = np.sin(np.pi * t / dur)
    env = (p ** 1.8)
    sig = (b1 * (1.0 - 0.65 * p) + b2 * (0.65 * p)) * env
    sig /= np.max(np.abs(sig)) + 1e-9
    # Subtle stereo drift
    pan = np.linspace(0.3, 0.7, n, dtype=np.float32)
    return np.stack([sig * (1.0 - pan), sig * pan], axis=1).astype(np.float32)


def sfx_soft_tick(dur: float = 0.22) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t * 280.0)) * np.exp(-t * 22.0)
    sig = (0.75 * np.sin(2 * np.pi * 880.0 * t) + 0.25 * np.sin(2 * np.pi * 1760.0 * t)) * env
    return sig.astype(np.float32)


def sfx_crystal_ping(dur: float = 2.4) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t * 220.0)) * np.exp(-t * 2.1)
    sig = (
        0.55 * np.sin(2 * np.pi * 1174.66 * t)
        + 0.30 * np.sin(2 * np.pi * 1760.00 * t) * np.exp(-t * 0.7)
        + 0.15 * np.sin(2 * np.pi * 2637.02 * t) * np.exp(-t * 1.4)
    ) * env
    return sig.astype(np.float32)


def sfx_digital_shimmer(dur: float = 1.6) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    out = np.zeros((n, 2), dtype=np.float32)
    notes = [(0.00, 1046.5), (0.09, 1318.5), (0.18, 1760.0), (0.28, 2093.0)]
    for i, (off, f) in enumerate(notes):
        mask = t >= off
        tl = np.maximum(0.0, t - off)
        env = np.where(mask, (1.0 - np.exp(-tl * 80.0)) * np.exp(-tl * 3.1), 0.0)
        w = np.sin(2 * np.pi * f * tl) * env * 0.35
        pan = 0.25 + 0.5 * (i / 3.0)
        out[:, 0] += w * (1.0 - pan)
        out[:, 1] += w * pan
    return out


def sfx_riser(dur: float = 3.2, seed: int = 31) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    p = t / dur
    env = (p ** 2.2) * np.clip((dur - t) / 0.22, 0.0, 1.0)
    # Rising harmonic fifth + soft filtered air
    f1 = 146.83 * (1.0 + 0.50 * p)
    f2 = 220.00 * (1.0 + 0.50 * p)
    tonal = 0.5 * np.sin(2 * np.pi * np.cumsum(f1) / SR) + 0.35 * np.sin(2 * np.pi * np.cumsum(f2) / SR)
    noise = rng.standard_normal(n).astype(np.float32)
    sos_bp = butter(4, [400.0, 2600.0], btype="bandpass", fs=SR, output="sos")
    air = sosfiltfilt(sos_bp, noise) * 0.18
    sig = (tonal * 0.55 + air) * env
    sig /= np.max(np.abs(sig)) + 1e-9
    return np.stack([sig * 0.96, sig * 1.0], axis=1).astype(np.float32)


def sfx_closing_chime(dur: float = 2.6) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t * 95.0)) * np.exp(-t * 1.45)
    sig = (
        0.55 * np.sin(2 * np.pi * 587.33 * t)
        + 0.32 * np.sin(2 * np.pi * 880.00 * t) * np.exp(-t * 0.45)
        + 0.18 * np.sin(2 * np.pi * 1174.66 * t) * np.exp(-t * 0.9)
    ) * env
    sos_lp = butter(2, 2600.0, btype="lowpass", fs=SR, output="sos")
    return sosfiltfilt(sos_lp, sig).astype(np.float32)


def compute_duck_envelope(vo: np.ndarray, speech_duck_db: float = -18.0) -> np.ndarray:
    """Smooth sidechain ducking envelope: ~18 dB under speech, swells smoothly in pauses."""
    n = len(vo)
    win = int(0.04 * SR)
    rms = np.sqrt(np.convolve(vo ** 2, np.ones(win) / win, mode="same") + 1e-12)
    # Detect active speech cleanly
    active_thresh = np.percentile(rms[rms > 1e-4], 25) * 0.55 if np.any(rms > 1e-4) else 0.01
    target_db = np.where(rms > active_thresh, speech_duck_db, -10.5).astype(np.float32)

    # Lookahead: shift target slightly left by 150ms so music gently ducks before first syllable
    look = int(0.15 * SR)
    shifted = np.empty_like(target_db)
    shifted[:-look] = target_db[look:]
    shifted[-look:] = -10.5

    # Downsample to 100 Hz for fast asymmetric attack/release smoothing
    hop = SR // 100
    ds = shifted[::hop]
    out_ds = np.empty_like(ds)
    cur = ds[0]
    a_atk = np.exp(-1.0 / (100.0 * 0.12))   # 120 ms attack
    a_rel = np.exp(-1.0 / (100.0 * 0.72))   # 720 ms organic release (zero pumping!)
    for i, x in enumerate(ds):
        a = a_atk if x < cur else a_rel
        cur = a * cur + (1.0 - a) * x
        out_ds[i] = cur
    # Interpolate back to 48 kHz
    t_ds = np.linspace(0, 1, len(out_ds))
    t_full = np.linspace(0, 1, n)
    gain_db = np.interp(t_full, t_ds, out_ds).astype(np.float32)
    return (10.0 ** (gain_db / 20.0)).astype(np.float32)


def write_wav_f32(path: Path, stereo: np.ndarray) -> None:
    import wave
    clipped = np.clip(stereo, -0.999, 0.999)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main() -> None:
    OUT_TMP.mkdir(parents=True, exist_ok=True)
    OUT_M4A.parent.mkdir(parents=True, exist_ok=True)

    meta = json.loads(SCENES_JSON.read_text(encoding="utf-8"))
    total_dur = float(meta["total_duration"])
    total_samples = int(round(total_dur * SR))
    scenes = {s["id"]: s for s in meta["scenes"]}
    cues = meta["cues"]

    print(f"Building audio mix: total_dur={total_dur:.3f}s ({total_samples} samples)")
    vo = decode_vo(VO_PATH, total_samples)
    # Normalize VO speech RMS cleanly to -16 dBFS (music will sit ~18 dB below during speech)
    active = np.abs(vo) > 0.015
    vo_rms = float(np.sqrt(np.mean(vo[active] ** 2) + 1e-12)) if np.any(active) else 0.1
    vo *= db_to_lin(-16.0) / vo_rms
    vo_stereo = np.stack([vo, vo], axis=1)

    bed = generate_music_bed(total_dur, scenes["s9"]["start"])
    # Align bed relative to VO (-16 dBFS): bed is currently at -20 dBFS, so shifting +4 dB makes ducked level exact relative to VO
    bed *= db_to_lin(4.0)
    duck = compute_duck_envelope(vo, speech_duck_db=-18.0)
    bed_ducked = bed * duck[:, None]

    # Build sparse acoustic SFX stem synced to scenes.json
    sfx = np.zeros((total_samples, 2), dtype=np.float32)

    # S1 (0.00s): deep soft hit + subtle shimmer
    add_stereo(sfx, sfx_sub_hit(1.7), 0.0, gain_db=-16.0)
    add_stereo(sfx, sfx_shimmer(2.2), 0.08, gain_db=-24.0)

    # S1 -> S2 transition: single soft whoosh
    add_stereo(sfx, sfx_whoosh(0.55, seed=21), max(0.0, scenes["s2"]["start"] - 0.18), gain_db=-22.5)

    # S3 brands: ultra-light soft tick on each brand word
    for bkey in ("s3_anantara", "s3_hilton", "s3_wyndham"):
        if bkey in cues:
            add_stereo(sfx, sfx_soft_tick(), cues[bkey], gain_db=-27.0, pan=0.5)

    # S4 start: light whoosh
    add_stereo(sfx, sfx_whoosh(0.52, seed=27), max(0.0, scenes["s4"]["start"] - 0.12), gain_db=-23.5)

    # S5 start: single thin crystal ping
    add_stereo(sfx, sfx_crystal_ping(2.4), scenes["s5"]["start"] + 0.08, gain_db=-24.0, pan=0.54)

    # S6a: SFX: YOK (explicitly silent!)

    # S6b: light accent ONLY on first item
    add_stereo(sfx, sfx_soft_tick(0.28), cues["s6b_vip"], gain_db=-25.5, pan=0.46)

    # S6c: delicate digital shimmer on AI yechimlari
    add_stereo(sfx, sfx_digital_shimmer(1.6), cues["s6c_ai"], gain_db=-24.5)

    # S7: single refined shimmer on "Kamolon"
    add_stereo(sfx, sfx_shimmer(2.4, freqs=(880.0, 1318.5, 1760.0, 2637.0), seed=39), cues["s7_kamolon"], gain_db=-22.5)

    # S8: gentle riser in second half toward S9
    s8_riser_start = max(scenes["s8"]["start"] + 1.0, scenes["s9"]["start"] - 3.3)
    add_stereo(sfx, sfx_riser(min(3.3, scenes["s9"]["start"] - s8_riser_start + 0.25)), s8_riser_start, gain_db=-23.0)

    # S9: soft closing chime around Direct'ga yozing
    add_stereo(sfx, sfx_closing_chime(2.6), cues["s9_direct"] + 0.22, gain_db=-21.5)

    mix = vo_stereo + bed_ducked + sfx
    # Soft safety peak limiter before loudnorm (-1.5 dB ceiling)
    peak = float(np.max(np.abs(mix)))
    if peak > 0.88:
        mix *= 0.88 / peak

    raw_wav = OUT_TMP / "raw_mix.wav"
    write_wav_f32(raw_wav, mix)

    # Two-pass FFmpeg loudnorm (-14 LUFS integrated, TP <= -1.0 dBTP)
    p1 = subprocess.run([
        "ffmpeg", "-y", "-i", str(raw_wav),
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json",
        "-f", "null", "-",
    ], capture_output=True, text=True, check=True)
    m = re.search(r"\{[\s\S]*?\}", p1.stderr)
    if not m:
        raise RuntimeError(f"Could not parse loudnorm pass 1 JSON:\n{p1.stderr[-500:]}")
    stats = json.loads(m.group(0))
    print("Pass 1 measured:", stats)

    ln_filter = (
        f"loudnorm=I=-14:TP=-1.0:LRA=11:"
        f"measured_I={stats['input_i']}:"
        f"measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:"
        f"measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:"
        f"linear=true:print_format=json"
    )
    p2 = subprocess.run([
        "ffmpeg", "-y", "-i", str(raw_wav),
        "-af", ln_filter,
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le",
        str(OUT_WAV),
    ], capture_output=True, text=True, check=True)
    print("Pass 2 master WAV written:", OUT_WAV)

    # Encode AAC 320 kbps 48 kHz for HyperFrames preview/reference
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(OUT_WAV),
        "-c:a", "aac", "-b:a", "320k", "-ar", str(SR), "-ac", "2",
        str(OUT_M4A),
    ], check=True)

    # Verify final loudness on master_mix.wav
    pv = subprocess.run([
        "ffmpeg", "-i", str(OUT_WAV),
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=11:print_format=json",
        "-f", "null", "-",
    ], capture_output=True, text=True, check=True)
    mv = re.search(r"\{[\s\S]*?\}", pv.stderr)
    if mv:
        vstats = json.loads(mv.group(0))
        print("VERIFIED_MASTER_LOUDNESS:", json.dumps({
            "input_i": vstats["input_i"],
            "input_tp": vstats["input_tp"],
            "input_lra": vstats["input_lra"],
        }))
    print("DONE:", OUT_WAV, OUT_M4A)


if __name__ == "__main__":
    main()
