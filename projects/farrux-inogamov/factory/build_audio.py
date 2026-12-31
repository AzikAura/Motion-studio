#!/usr/bin/env python3
"""Pure Python stdlib + FFmpeg audio engine for Farrux Inogamov Reels Factory.

Zero numpy/scipy dependency.
- Voiceover untouched in speed, pitch, timing, or phrasing (gentle HP + light leveling only).
- Warm luxury editorial music bed (Dm9 -> Bbmaj7 -> Fmaj7 -> Csus4, 100 BPM / 2.4s bars).
- Crisp synced SFX stem aligned to scene cuts and emphasis words.
- FFmpeg sidechaincompress ducking + soft limiter + two-pass loudnorm (-14 LUFS, TP <= -1.0 dBTP).
"""
from __future__ import annotations

import array
import json
import math
import random
import re
import subprocess
import wave
from pathlib import Path

SR = 48000
DUR = 49.20
TOTAL_SAMPLES = int(round(DUR * SR))

ROOT = Path(__file__).resolve().parent.parent
VO_SRC = ROOT / "seslendirme.mp3"
TMP_DIR = Path("/tmp/farrux_factory")
BED_WAV = TMP_DIR / "music_bed.wav"
SFX_WAV = TMP_DIR / "sfx_stem.wav"
VO_WAV = TMP_DIR / "vo_clean.wav"
RAW_MIX_WAV = TMP_DIR / "raw_mix.wav"
MASTER_WAV = TMP_DIR / "master_mix.wav"

TWO_PI = 2.0 * math.pi


def db_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def write_stereo_wav(path: Path, left: list[float] | array.array, right: list[float] | array.array) -> None:
    n = len(left)
    pcm = array.array("h", [0]) * (n * 2)
    scale = 32767.0
    for i in range(n):
        lv = left[i]
        rv = right[i]
        if lv > 0.995:
            lv = 0.995
        elif lv < -0.995:
            lv = -0.995
        if rv > 0.995:
            rv = 0.995
        elif rv < -0.995:
            rv = -0.995
        pcm[2 * i] = int(lv * scale)
        pcm[2 * i + 1] = int(rv * scale)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def add_tone_note(
    left: array.array,
    right: array.array,
    start_s: float,
    dur_s: float,
    freq: float,
    amp: float,
    pan: float = 0.5,
    kind: str = "epiano",
) -> None:
    s0 = int(start_s * SR)
    n = int(dur_s * SR)
    if s0 >= TOTAL_SAMPLES or n <= 0:
        return
    s1 = min(TOTAL_SAMPLES, s0 + n)
    pan_l = math.cos(pan * math.pi * 0.5)
    pan_r = math.sin(pan * math.pi * 0.5)
    inv_sr = 1.0 / SR
    w0 = TWO_PI * freq
    for i in range(s0, s1):
        t = (i - s0) * inv_sr
        if kind == "epiano":
            env = (1.0 - math.exp(-t * 95.0)) * math.exp(-t * (1.25 + 0.0010 * freq))
            # Warm Rhodes/felt-piano harmonics
            sig = (
                0.78 * math.sin(w0 * t)
                + 0.22 * math.sin(w0 * 2.001 * t) * math.exp(-t * 2.6)
                + 0.08 * math.sin(w0 * 3.002 * t) * math.exp(-t * 4.5)
                + 0.03 * math.sin(w0 * 4.0 * t) * math.exp(-t * 7.0)
            ) * env * amp
        elif kind == "pad":
            atk = min(1.0, t / 0.55)
            atk = atk * atk * (3.0 - 2.0 * atk)
            rem = dur_s - t
            rel = min(1.0, rem / 0.65) if rem < 0.65 else 1.0
            rel = rel * rel * (3.0 - 2.0 * rel)
            env = atk * rel
            # Slight stereo detune warmth
            sig = (
                0.60 * math.sin(w0 * t)
                + 0.22 * math.sin(w0 * 1.0025 * t + 0.4)
                + 0.14 * math.sin(w0 * 2.0 * t) * 0.55
            ) * env * amp
        elif kind == "bass":
            atk = min(1.0, t / 0.03)
            env = atk * math.exp(-t * 1.15)
            sig = (0.85 * math.sin(w0 * t) + 0.18 * math.sin(w0 * 2.0 * t) * math.exp(-t * 3.0)) * env * amp
        else:  # pluck
            env = (1.0 - math.exp(-t * 220.0)) * math.exp(-t * 5.2)
            sig = (0.80 * math.sin(w0 * t) + 0.20 * math.sin(w0 * 2.0 * t) * math.exp(-t * 8.0)) * env * amp
        left[i] += sig * pan_l
        right[i] += sig * pan_r


def generate_music_bed() -> None:
    print("Synthesizing luxury editorial music bed (Dm9-Bbmaj7-Fmaj7-Csus4, 100 BPM)...")
    left = array.array("f", [0.0]) * TOTAL_SAMPLES
    right = array.array("f", [0.0]) * TOTAL_SAMPLES
    rng = random.Random(2026)

    # 100 BPM -> beat = 0.6s, 4-beat bar = 2.4s
    bar_s = 2.40
    beat_s = 0.60
    # Warm editorial progression: Dm9 -> Bbmaj7 -> Fmaj7 -> Csus4
    chords = [
        {"bass": 73.42, "notes": [146.83, 220.00, 261.63, 329.63, 349.23]},  # Dm9 (D2; D3 A3 C4 E4 F4)
        {"bass": 58.27, "notes": [116.54, 174.61, 220.00, 261.63, 293.66]},  # Bbmaj7 (Bb1; Bb2 F3 A3 C4 D4)
        {"bass": 87.31, "notes": [174.61, 220.00, 261.63, 329.63, 392.00]},  # Fmaj7(9)
        {"bass": 65.41, "notes": [130.81, 174.61, 196.00, 233.08, 293.66]},  # Csus4(9)
    ]

    num_bars = int(math.ceil(DUR / bar_s))
    for b in range(num_bars):
        t0 = b * bar_s
        ch = chords[b % len(chords)]
        # Slight energy arc: intimate intro, lift at S3-S8, warm resolution on finale (last ~3.7s)
        if t0 >= 45.2:
            # Resolving warm D minor / F major-ish golden chord hold
            energy = 1.05
            notes = [146.83, 220.00, 261.63, 329.63, 440.00, 523.25]
            add_tone_note(left, right, t0, DUR - t0, 73.42, 0.24, 0.5, "bass")
            for idx, nf in enumerate(notes):
                pan = 0.22 + 0.56 * (idx / max(1, len(notes) - 1))
                add_tone_note(left, right, t0 + idx * 0.06, DUR - t0, nf, 0.085, pan, "pad")
                add_tone_note(left, right, t0 + idx * 0.07, DUR - t0, nf, 0.095, pan, "epiano")
            break
        elif t0 < 8.4:
            energy = 0.72
        elif t0 < 36.4:
            energy = 0.96
        else:
            energy = 1.04

        # Pad sustain
        for idx, nf in enumerate(ch["notes"]):
            pan = 0.18 + 0.64 * (idx / max(1, len(ch["notes"]) - 1))
            add_tone_note(left, right, t0, bar_s + 0.35, nf, 0.055 * energy, pan, "pad")

        # Rhodes chord hits on beat 1 (full) and soft beat 3.5 syncopation
        for idx, nf in enumerate(ch["notes"][:4]):
            pan = 0.26 + 0.48 * (idx / 3.0)
            add_tone_note(left, right, t0 + idx * 0.018, 2.35, nf, 0.075 * energy, pan, "epiano")
        if b >= 1:
            nf_hi = ch["notes"][3]
            add_tone_note(left, right, t0 + 2.5 * beat_s, 1.10, nf_hi, 0.048 * energy, 0.66, "epiano")

        # Warm bass pulse on beat 1 and gentle pickup on beat 3
        add_tone_note(left, right, t0, 1.9, ch["bass"], 0.22 * energy, 0.50, "bass")
        if t0 >= 8.4:
            add_tone_note(left, right, t0 + 2.0 * beat_s, 1.0, ch["bass"] * 1.5 if b % 2 == 1 else ch["bass"], 0.11 * energy, 0.50, "bass")

        # Delicate muted arpeggiated pluck motion (creates modern editorial groove)
        arp_order = [0, 2, 1, 3, 2, 4, 3, 1]
        for step in range(8):
            ts = t0 + step * (beat_s * 0.5)
            if ts >= 45.2 or (t0 < 2.4 and step % 2 == 1):
                continue
            nf = ch["notes"][arp_order[step] % len(ch["notes"])] * (2.0 if step in (5, 7) else 1.0)
            if nf > 740.0:
                nf *= 0.5
            pan = 0.28 + 0.44 * ((step % 4) / 3.0)
            add_tone_note(left, right, ts, 0.52, nf, 0.036 * energy, pan, "pluck")

        # Soft brushed shaker pulse on off-beats (from S2 onward)
        if t0 >= 2.4:
            for beat in range(4):
                ts = t0 + beat * beat_s + 0.30
                if ts >= 45.2:
                    continue
                s0 = int(ts * SR)
                sn = int(0.055 * SR)
                prev = 0.0
                for k in range(sn):
                    if s0 + k >= TOTAL_SAMPLES:
                        break
                    t = k / SR
                    env = (1.0 - math.exp(-t * 400.0)) * math.exp(-t * 68.0)
                    raw = rng.uniform(-1.0, 1.0)
                    # Gentle high-pass difference for silky brush shimmer
                    hp = raw - 0.85 * prev
                    prev = raw
                    sh = hp * env * 0.022 * energy
                    left[s0 + k] += sh * (0.85 if beat % 2 == 0 else 0.55)
                    right[s0 + k] += sh * (0.55 if beat % 2 == 0 else 0.85)

    # Gentle master envelope: fade-in 0.8s, subtle swell 47.4->48.6s, soft fade-out 48.6->49.2s
    for i in range(TOTAL_SAMPLES):
        t = i / SR
        g = 1.0
        if t < 0.8:
            g = t / 0.8
            g = g * g * (3.0 - 2.0 * g)
        if t > 47.35 and t < 48.55:
            p = (t - 47.35) / 1.20
            g *= 1.0 + 0.42 * math.sin(p * math.pi * 0.5)
        elif t >= 48.55:
            p = max(0.0, (DUR - t) / (DUR - 48.55))
            g *= 1.42 * (p * p * (3.0 - 2.0 * p))
        left[i] *= g
        right[i] *= g

    write_stereo_wav(BED_WAV, left, right)
    print(f"Wrote music bed: {BED_WAV}")


def add_sub_impact(left: array.array, right: array.array, start_s: float, dur_s: float = 1.15, gain_db: float = -7.0, f_hi: float = 112.0, f_lo: float = 38.0) -> None:
    s0 = int(start_s * SR)
    n = int(dur_s * SR)
    amp = db_lin(gain_db)
    phase = 0.0
    for k in range(n):
        idx = s0 + k
        if idx >= TOTAL_SAMPLES:
            break
        t = k / SR
        freq = f_lo + (f_hi - f_lo) * math.exp(-t * 9.5)
        phase += TWO_PI * freq / SR
        env = (1.0 - math.exp(-t * 220.0)) * math.exp(-t * 3.1)
        sig = math.tanh(1.4 * math.sin(phase)) * env * amp
        left[idx] += sig
        right[idx] += sig


def add_whoosh(left: array.array, right: array.array, start_s: float, dur_s: float = 0.42, gain_db: float = -13.5, reverse: bool = False, seed: int = 11) -> None:
    rng = random.Random(seed)
    s0 = int(start_s * SR)
    n = int(dur_s * SR)
    amp = db_lin(gain_db)
    # 1-pole sweeping bandpass approximation via lowpass(state1) - lowpass(state2)
    lp1 = 0.0
    lp2 = 0.0
    for k in range(n):
        idx = s0 + k
        if idx >= TOTAL_SAMPLES:
            break
        u = k / max(1, n - 1)
        if reverse:
            env = (u ** 2.1) * (1.0 if u < 0.94 else (1.0 - u) / 0.06)
            fc = 260.0 + 2100.0 * (u ** 1.4)
        else:
            env = math.sin(math.pi * u) ** 1.55
            fc = 320.0 + 2200.0 * math.sin(math.pi * u)
        a_hi = min(0.85, TWO_PI * (fc * 1.45) / SR)
        a_lo = min(0.65, TWO_PI * (fc * 0.42) / SR)
        raw = rng.uniform(-1.0, 1.0)
        lp1 += a_hi * (raw - lp1)
        lp2 += a_lo * (lp1 - lp2)
        sig = (lp1 - lp2) * env * amp * 2.2
        pan = (0.8 - 0.6 * u) if reverse else (0.2 + 0.6 * u)
        left[idx] += sig * math.cos(pan * math.pi * 0.5)
        right[idx] += sig * math.sin(pan * math.pi * 0.5)


def add_snap(left: array.array, right: array.array, start_s: float, gain_db: float = -12.0, seed: int = 23) -> None:
    rng = random.Random(seed)
    s0 = int(start_s * SR)
    n = int(0.11 * SR)
    amp = db_lin(gain_db)
    prev = 0.0
    for k in range(n):
        idx = s0 + k
        if idx >= TOTAL_SAMPLES:
            break
        t = k / SR
        env = (1.0 - math.exp(-t * 900.0)) * math.exp(-t * 48.0)
        body = math.sin(TWO_PI * 195.0 * t * math.exp(-t * 14.0)) * 0.55
        raw = rng.uniform(-1.0, 1.0)
        click = (raw - 0.72 * prev) * 0.55 * math.exp(-t * 110.0)
        prev = raw
        sig = (body + click) * env * amp
        left[idx] += sig * 0.96
        right[idx] += sig * 1.0


def add_tick(left: array.array, right: array.array, start_s: float, freq: float = 880.0, gain_db: float = -14.5, pan: float = 0.5) -> None:
    s0 = int(start_s * SR)
    n = int(0.18 * SR)
    amp = db_lin(gain_db)
    pl = math.cos(pan * math.pi * 0.5)
    pr = math.sin(pan * math.pi * 0.5)
    for k in range(n):
        idx = s0 + k
        if idx >= TOTAL_SAMPLES:
            break
        t = k / SR
        env = (1.0 - math.exp(-t * 420.0)) * math.exp(-t * 24.0)
        sig = (0.72 * math.sin(TWO_PI * freq * t) + 0.28 * math.sin(TWO_PI * freq * 2.0 * t) * math.exp(-t * 12.0)) * env * amp
        left[idx] += sig * pl
        right[idx] += sig * pr


def add_pop(left: array.array, right: array.array, start_s: float, gain_db: float = -12.5, f_start: float = 520.0, f_end: float = 190.0) -> None:
    s0 = int(start_s * SR)
    n = int(0.14 * SR)
    amp = db_lin(gain_db)
    phase = 0.0
    for k in range(n):
        idx = s0 + k
        if idx >= TOTAL_SAMPLES:
            break
        t = k / SR
        freq = f_end + (f_start - f_end) * math.exp(-t * 36.0)
        phase += TWO_PI * freq / SR
        env = (1.0 - math.exp(-t * 600.0)) * math.exp(-t * 32.0)
        sig = math.sin(phase) * env * amp
        left[idx] += sig
        right[idx] += sig


def add_chime(left: array.array, right: array.array, start_s: float, freqs: list[float], dur_s: float = 2.2, gain_db: float = -14.0, stagger_s: float = 0.05) -> None:
    amp = db_lin(gain_db)
    for i, f in enumerate(freqs):
        s0 = int((start_s + i * stagger_s) * SR)
        n = int(dur_s * SR)
        pan = 0.25 + 0.50 * (i / max(1, len(freqs) - 1))
        pl = math.cos(pan * math.pi * 0.5)
        pr = math.sin(pan * math.pi * 0.5)
        for k in range(n):
            idx = s0 + k
            if idx >= TOTAL_SAMPLES:
                break
            t = k / SR
            env = (1.0 - math.exp(-t * 160.0)) * math.exp(-t * (1.85 + i * 0.22))
            sig = (0.72 * math.sin(TWO_PI * f * t) + 0.20 * math.sin(TWO_PI * f * 2.0 * t) * math.exp(-t * 2.5)) * env * amp
            left[idx] += sig * pl
            right[idx] += sig * pr


def add_riser(left: array.array, right: array.array, start_s: float, end_s: float, gain_db: float = -13.5, seed: int = 77) -> None:
    rng = random.Random(seed)
    s0 = int(start_s * SR)
    dur_s = end_s - start_s
    n = int(dur_s * SR)
    amp = db_lin(gain_db)
    ph1 = 0.0
    ph2 = 0.0
    lp1 = 0.0
    lp2 = 0.0
    for k in range(n):
        idx = s0 + k
        if idx >= TOTAL_SAMPLES:
            break
        u = k / max(1, n - 1)
        env = (u ** 2.3) * (1.0 if u < 0.96 else (1.0 - u) / 0.04)
        f1 = 146.83 * (1.0 + 0.65 * u)
        f2 = 220.00 * (1.0 + 0.65 * u)
        ph1 += TWO_PI * f1 / SR
        ph2 += TWO_PI * f2 / SR
        tonal = 0.45 * math.sin(ph1) + 0.30 * math.sin(ph2)
        fc = 350.0 + 2400.0 * (u ** 1.5)
        raw = rng.uniform(-1.0, 1.0)
        lp1 += min(0.85, TWO_PI * fc * 1.4 / SR) * (raw - lp1)
        lp2 += min(0.65, TWO_PI * fc * 0.45 / SR) * (lp1 - lp2)
        air = (lp1 - lp2) * 0.65
        sig = (tonal * 0.55 + air * 0.85) * env * amp
        left[idx] += sig * 0.95
        right[idx] += sig * 1.0


def generate_sfx_stem() -> None:
    print("Synthesizing synced SFX stem...")
    left = array.array("f", [0.0]) * TOTAL_SAMPLES
    right = array.array("f", [0.0]) * TOTAL_SAMPLES

    # 0.00s (20): Deep sub-impact + metallic champagne number ding
    add_sub_impact(left, right, 0.00, dur_s=1.2, gain_db=-7.5, f_hi=108.0, f_lo=36.0)
    add_chime(left, right, 0.02, [1174.66, 1760.0], dur_s=1.6, gain_db=-14.5, stagger_s=0.03)

    # 2.62s (S1 -> S2 whip): Stereo whoosh
    add_whoosh(left, right, 2.48, dur_s=0.40, gain_db=-13.5, seed=12)

    # 5.70s (VIP): Crisp tonal pop
    add_pop(left, right, 5.68, gain_db=-12.0, f_start=580.0, f_end=210.0)

    # 8.42s (S2 -> S3A): Stereo whoosh
    add_whoosh(left, right, 8.26, dur_s=0.44, gain_db=-13.0, seed=14)

    # 11.62s (S3A -> S3B split): Crisp snap-whoosh
    add_whoosh(left, right, 11.48, dur_s=0.34, gain_db=-14.5, seed=16)
    add_snap(left, right, 11.62, gain_db=-12.5, seed=17)

    # 11.90s, 12.84s, 13.76s (Anantara, Hilton, Wyndham): Three ascending warm bell ticks
    add_tick(left, right, 11.90, freq=659.25, gain_db=-14.0, pan=0.36)
    add_tick(left, right, 12.84, freq=783.99, gain_db=-14.0, pan=0.50)
    add_tick(left, right, 13.76, freq=987.77, gain_db=-14.0, pan=0.64)

    # 16.18s (S3B -> S4A): Stereo whoosh
    add_whoosh(left, right, 16.02, dur_s=0.42, gain_db=-13.0, seed=19)

    # 18.45s (S4A -> S4B diptych split): Clean architectural shutter snap
    add_snap(left, right, 18.45, gain_db=-11.5, seed=21)

    # 21.22s (S4 -> S5): Whoosh + warm crystal glass shimmer
    add_whoosh(left, right, 21.08, dur_s=0.40, gain_db=-13.5, seed=23)
    add_chime(left, right, 21.26, [1318.51, 1760.0, 2349.32], dur_s=1.9, gain_db=-16.5, stagger_s=0.05)

    # 24.74s (VIP): Crisp pop
    add_pop(left, right, 24.72, gain_db=-12.0, f_start=600.0, f_end=220.0)

    # 26.58s (S5 -> S6A): Stereo whoosh
    add_whoosh(left, right, 26.42, dur_s=0.40, gain_db=-13.5, seed=25)

    # 28.38s (noldan): Punchy low-mid hit
    add_sub_impact(left, right, 28.36, dur_s=0.72, gain_db=-8.5, f_hi=150.0, f_lo=48.0)

    # 29.42s (S6A -> S6B split): Whoosh + 4 soft synced UI ticks
    add_whoosh(left, right, 29.28, dur_s=0.38, gain_db=-14.0, seed=27)
    add_tick(left, right, 29.52, freq=740.0, gain_db=-15.0, pan=0.40)
    add_tick(left, right, 32.10, freq=830.6, gain_db=-15.0, pan=0.48)
    add_tick(left, right, 32.80, freq=932.3, gain_db=-15.0, pan=0.56)
    add_tick(left, right, 34.16, freq=1108.7, gain_db=-15.0, pan=0.62)

    # 34.68s (S6B -> S6C): Digital harmonic shimmer + subtle sub pulse on AI (35.00s)
    add_chime(left, right, 34.68, [1046.5, 1318.5, 1760.0, 2093.0], dur_s=1.4, gain_db=-15.5, stagger_s=0.06)
    add_sub_impact(left, right, 34.98, dur_s=0.58, gain_db=-10.0, f_hi=125.0, f_lo=42.0)

    # 36.38s (S6C -> S7 Kamolon flip): Reverse whoosh + warm luminous chime on Kamolon (37.00s)
    add_whoosh(left, right, 35.98, dur_s=0.42, gain_db=-12.5, reverse=True, seed=31)
    add_chime(left, right, 37.00, [587.33, 880.00, 1174.66, 1760.00], dur_s=2.4, gain_db=-13.5, stagger_s=0.04)

    # 40.72s (S7 -> S8): Wide airy whoosh + rising cinematic tension riser (42.20s -> 45.45s)
    add_whoosh(left, right, 40.55, dur_s=0.48, gain_db=-13.0, seed=33)
    add_riser(left, right, 42.20, 45.45, gain_db=-12.0, seed=35)

    # 45.45s (S8 -> S9 finale): Deep warm impact + resolving golden major-9th chime at 46.58s (Direct'ga)
    add_sub_impact(left, right, 45.43, dur_s=1.35, gain_db=-7.5, f_hi=102.0, f_lo=34.0)
    add_chime(left, right, 46.58, [587.33, 739.99, 880.00, 1108.73, 1318.51], dur_s=2.6, gain_db=-13.0, stagger_s=0.055)

    write_stereo_wav(SFX_WAV, left, right)
    print(f"Wrote SFX stem: {SFX_WAV}")


def main() -> None:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    generate_music_bed()
    generate_sfx_stem()

    # 1. Decode voiceover UNTOUCHED in speed/pitch/phrasing, pad trailing silence to 49.20s
    # Gentle cleanup only: highpass 75 Hz + light transparent leveling
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(VO_SRC),
        "-af", (
            "aresample=48000,"
            "highpass=f=75,"
            "acompressor=threshold=-20dB:ratio=1.8:attack=12:release=110:makeup=1,"
            "aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"apad=whole_dur={DUR:.3f},"
            f"atrim=duration={DUR:.3f}"
        ),
        "-c:a", "pcm_s24le", str(VO_WAV),
    ], check=True)

    # 2. Mix VO + sidechain-ducked music bed + SFX stem + soft safety limiter
    # Music sits ~-14 to -16 dB below VO during speech and breathes warmly in pauses.
    subprocess.run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(VO_WAV),
        "-i", str(BED_WAV),
        "-i", str(SFX_WAV),
        "-filter_complex", (
            "[0:a]volume=1.0,asplit=2[vo][sc];"
            "[1:a]volume=0.52[bed0];"
            "[bed0][sc]sidechaincompress=threshold=0.025:ratio=7:attack=25:release=420:makeup=1[bed_duck];"
            "[2:a]volume=0.92[sfx];"
            "[vo][bed_duck][sfx]amix=inputs=3:duration=first:normalize=0,"
            "alimiter=limit=0.92:attack=5:release=50[out]"
        ),
        "-map", "[out]",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le",
        str(RAW_MIX_WAV),
    ], check=True)

    # 3. Two-pass FFmpeg loudnorm (-14 LUFS integrated, TP <= -1.0 dBTP)
    p1 = subprocess.run([
        "ffmpeg", "-y", "-i", str(RAW_MIX_WAV),
        "-af", "loudnorm=I=-14:TP=-1.2:LRA=11:print_format=json",
        "-f", "null", "-",
    ], capture_output=True, text=True, check=True)
    m = re.search(r"\{[\s\S]*?\}", p1.stderr)
    if not m:
        raise RuntimeError(f"Failed to parse loudnorm pass 1:\n{p1.stderr[-500:]}")
    stats = json.loads(m.group(0))
    print("Loudnorm pass 1:", stats)

    ln_filter = (
        f"loudnorm=I=-14:TP=-1.2:LRA=11:"
        f"measured_I={stats['input_i']}:"
        f"measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:"
        f"measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:"
        f"linear=true:print_format=json"
    )
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", str(RAW_MIX_WAV),
        "-af", ln_filter,
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le",
        str(MASTER_WAV),
    ], check=True)

    # 4. Verify master loudness & true peak + volumedetect
    pv = subprocess.run([
        "ffmpeg", "-i", str(MASTER_WAV),
        "-af", "loudnorm=I=-14:TP=-1.2:LRA=11:print_format=json",
        "-f", "null", "-",
    ], capture_output=True, text=True, check=True)
    mv = re.search(r"\{[\s\S]*?\}", pv.stderr)
    vstats = json.loads(mv.group(0))
    print("VERIFIED_MASTER_LOUDNESS:", json.dumps({
        "input_i": vstats["input_i"],
        "input_tp": vstats["input_tp"],
        "input_lra": vstats["input_lra"],
    }))
    vd = subprocess.run([
        "ffmpeg", "-i", str(MASTER_WAV),
        "-af", "volumedetect", "-f", "null", "-",
    ], capture_output=True, text=True, check=True)
    for line in vd.stderr.splitlines():
        if "max_volume" in line or "mean_volume" in line:
            print("VOL:", line.strip())

    lufs = float(vstats["input_i"])
    tp = float(vstats["input_tp"])
    assert -14.5 <= lufs <= -13.5, f"LUFS out of range: {lufs}"
    assert tp <= -1.0, f"True peak too high: {tp}"
    print(f"AUDIO MASTER PASSED: {MASTER_WAV} ({lufs} LUFS, {tp} dBTP)")


if __name__ == "__main__":
    main()
