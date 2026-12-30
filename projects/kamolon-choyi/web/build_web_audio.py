#!/usr/bin/env python3
"""Build 40.00s continuous voice-synced audio master + timeline.json for Kamolon Choyi 3D Web.

- Aura's original seslendirme.mp3 (37.851s) runs continuously at 1.00x speed (0.00s -> 37.851s),
  ZERO cutting, ZERO time/pitch stretch, zero-padded to 40.000s for the candle-orbit logo hold.
- Reuses foley synthesis, repo SFX hits, winter felt-piano + cello score, and ducking logic.
- Mixes music ducked -13 dB under speech, crisp tactile SFX in front without masking speech.
- Two-pass FFmpeg EBU R128 loudnorm (-14.0 LUFS, TP -1.0 dBTP, LRA 7).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, filtfilt, sosfilt

WEB_DIR = Path(__file__).resolve().parent
PROJECT = WEB_DIR.parent
REPO = PROJECT.parents[1]

SRC_MP3 = PROJECT / "seslendirme.mp3"
SFX_MEDIA = REPO / ".agents" / "skills" / "media-use" / "audio" / "assets" / "sfx"
SFX_SHOT = REPO / ".agents" / "skills" / "video-shotcraft" / "template" / "public" / "audio"

WORK = Path("/tmp/kamolon_web")
OUT_RAW = WORK / "audio_mix_raw.wav"
OUT_MASTER = WORK / "audio_master.wav"
OUT_TIMELINE = WEB_DIR / "timeline.json"

SR = 48000
DUR = 40.00
FPS = 30
TOTAL_FRAMES = int(round(DUR * FPS))  # 1200 frames
N = int(round(SR * DUR))

# Chapter boundaries verified against silencedetect (-32 dB) on continuous seslendirme.mp3
CHAPTERS = [
    {
        "id": "ch0", "index": 0, "nav": "CHOY", "pill": "01 / 10",
        "start": 0.00, "end": 4.24, "speech_start": 0.65, "speech_end": 3.98,
        "text": "Kamolon choyi — qish mavsumining eng mazali choyi.",
        "highlights": ["Kamolon", "choyi", "qish", "mazali"],
        "bg": "#F4EDE1", "bg2": "#E7DBC8", "ink": "#1D1510",
        "giant": ["KAMOLON", "CHOYI"], "unit": "",
        "eyebrow": "QISH MAVSUMI", "title": "Kamolon Choyi", "badge": "01 / 10",
    },
    {
        "id": "ch1", "index": 1, "nav": "RETSEPT", "pill": "02 / 10",
        "start": 4.24, "end": 7.40, "speech_start": 4.50, "speech_end": 7.00,
        "text": "Avval shisha choynakni bug' bilan isitamiz.",
        "highlights": ["bug'", "isitamiz"],
        "bg": "#4B1622", "bg2": "#310D16", "ink": "#F6EFE4",
        "giant": ["ISITMA"], "unit": "",
        "eyebrow": "ISITMA", "title": "Bug' bilan isitish", "badge": "02 / 10 · BUG'",
    },
    {
        "id": "ch2", "index": 2, "nav": "RETSEPT", "pill": "03 / 10",
        "start": 7.40, "end": 10.28, "speech_start": 7.79, "speech_end": 9.92,
        "text": "50 gramm apelsin — to'rt bo'lak.",
        "highlights": ["50", "apelsin", "to'rt"],
        "bg": "#E6D7C3", "bg2": "#D7C2A8", "ink": "#231810",
        "giant": ["50"], "unit": "g",
        "eyebrow": "APELSIN · 4 BO'LAK", "title": "Toza apelsin", "badge": "03 / 10 · 50G",
    },
    {
        "id": "ch3", "index": 3, "nav": "RETSEPT", "pill": "04 / 10",
        "start": 10.28, "end": 13.50, "speech_start": 10.64, "speech_end": 13.15,
        "text": "3 gramm yalpiz, yengil ezamiz.",
        "highlights": ["3", "yalpiz", "ezamiz"],
        "bg": "#173529", "bg2": "#0E221A", "ink": "#F4EDE1",
        "giant": ["3"], "unit": "g",
        "eyebrow": "YALPIZ · EZISH", "title": "Yangi yalpiz", "badge": "04 / 10 · 3G",
    },
    {
        "id": "ch4a", "index": 4, "nav": "RETSEPT", "pill": "05 / 10",
        "start": 13.50, "end": 15.97, "speech_start": 13.86, "speech_end": 15.70,
        "text": "30 millilitr limon,",
        "highlights": ["30", "limon"],
        "bg": "#B87A2B", "bg2": "#8E5B1C", "ink": "#FDF6E9",
        "giant": ["30"], "unit": "ml",
        "eyebrow": "LIMON FRESH", "title": "Limon sharbati", "badge": "05 / 10 · 30ML",
    },
    {
        "id": "ch4b", "index": 5, "nav": "RETSEPT", "pill": "05 / 10",
        "start": 15.97, "end": 18.12, "speech_start": 16.24, "speech_end": 17.76,
        "text": "30 shakar siropi,",
        "highlights": ["30", "shakar"],
        "bg": "#9E6324", "bg2": "#754616", "ink": "#FDF6E9",
        "giant": ["30"], "unit": "ml",
        "eyebrow": "SHAKAR SIROPI", "title": "Shakar siropi", "badge": "05 / 10 · 30ML",
    },
    {
        "id": "ch4c", "index": 6, "nav": "RETSEPT", "pill": "05 / 10",
        "start": 18.12, "end": 20.34, "speech_start": 18.47, "speech_end": 20.01,
        "text": "45 apelsin siropi,",
        "highlights": ["45", "apelsin"],
        "bg": "#A84E1D", "bg2": "#7A3611", "ink": "#FDF6E9",
        "giant": ["45"], "unit": "ml",
        "eyebrow": "APELSIN SIROPI", "title": "Apelsin siropi", "badge": "05 / 10 · 45ML",
    },
    {
        "id": "ch4d", "index": 7, "nav": "RETSEPT", "pill": "05 / 10",
        "start": 20.34, "end": 22.48, "speech_start": 20.67, "speech_end": 22.17,
        "text": "30 qulupnay pyuresi.",
        "highlights": ["30", "qulupnay"],
        "bg": "#6E1D2A", "bg2": "#48101A", "ink": "#FDF6E9",
        "giant": ["30"], "unit": "ml",
        "eyebrow": "QULUPNAY PYURESI", "title": "Qulupnay pyuresi", "badge": "05 / 10 · 30ML",
    },
    {
        "id": "ch5", "index": 8, "nav": "RETSEPT", "pill": "06 / 10",
        "start": 22.48, "end": 25.33, "speech_start": 22.80, "speech_end": 24.92,
        "text": "Qoshiq bilan yaxshilab aralashtiramiz.",
        "highlights": ["Qoshiq", "aralashtiramiz"],
        "bg": "#EBDDC9", "bg2": "#DAC7AC", "ink": "#1F1610",
        "giant": ["TA'M"], "unit": "",
        "eyebrow": "ARALASHTIRISH", "title": "Bar qoshig'i", "badge": "06 / 10",
    },
    {
        "id": "ch6", "index": 9, "nav": "RETSEPT", "pill": "07 / 10",
        "start": 25.33, "end": 27.84, "speech_start": 25.74, "speech_end": 27.45,
        "text": "5 gramm Earl Grey choyi.",
        "highlights": ["5", "Earl", "Grey"],
        "bg": "#1B362A", "bg2": "#10231B", "ink": "#F5EFE4",
        "giant": ["5"], "unit": "g",
        "eyebrow": "EARL GREY CHOYI", "title": "Bergamot barglari", "badge": "07 / 10 · 5G",
    },
    {
        "id": "ch7", "index": 10, "nav": "RETSEPT", "pill": "08 / 10",
        "start": 27.84, "end": 29.66, "speech_start": 28.22, "speech_end": 29.27,
        "text": "Qaynoq suv quyamiz.",
        "highlights": ["Qaynoq", "suv"],
        "bg": "#521822", "bg2": "#350E15", "ink": "#F6EFE4",
        "giant": ["QAYNOQ"], "unit": "",
        "eyebrow": "QAYNOQ SUV", "title": "Issiq quyish", "badge": "08 / 10",
    },
    {
        "id": "ch8", "index": 11, "nav": "RETSEPT", "pill": "09 / 10",
        "start": 29.66, "end": 32.50, "speech_start": 30.04, "speech_end": 32.13,
        "text": "Bug' bilan aralashtirib, ta'mini ochamiz.",
        "highlights": ["Bug'", "ta'mini", "ochamiz"],
        "bg": "#B66D24", "bg2": "#864D15", "ink": "#FDF6E9",
        "giant": ["BUG'"], "unit": "",
        "eyebrow": "TA'M OCHISH", "title": "Bug' bilan aralashtirish", "badge": "09 / 10",
    },
    {
        "id": "ch9a", "index": 12, "nav": "TORTISH", "pill": "10 / 10",
        "start": 32.50, "end": 35.00, "speech_start": 32.86, "speech_end": 34.35,
        "text": "Shamli taglikda tortiladi.",
        "highlights": ["Shamli", "taglikda"],
        "bg": "#F5EFE4", "bg2": "#E7DAC6", "ink": "#1D1510",
        "giant": ["KAMOLON"], "unit": "",
        "eyebrow": "SHAMLI TAGLIK", "title": "Issiq tortish", "badge": "10 / 10",
    },
    {
        "id": "ch9b", "index": 13, "nav": "TORTISH", "pill": "10 / 10",
        "start": 35.00, "end": 40.00, "speech_start": 35.22, "speech_end": 37.85,
        "text": "Kamolon osh — osh birlashtiradi.",
        "highlights": ["Kamolon", "osh", "birlashtiradi"],
        "bg": "#F5EFE4", "bg2": "#E7DAC6", "ink": "#1D1510",
        "giant": [], "unit": "",
        "eyebrow": "KAMOLON OSH", "title": "Osh birlashtiradi", "badge": "10 / 10",
    },
]


def math_cos_pan(pan: float, left: bool) -> float:
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * 0.25 * np.pi
    return float(np.cos(ang) if left else np.sin(ang))


def add_stereo(buf: np.ndarray, sig: np.ndarray, t_sec: float, gain: float = 1.0, pan: float = 0.0) -> None:
    i0 = int(round(t_sec * SR))
    if i0 >= len(buf):
        return
    if sig.ndim == 1:
        gl = math_cos_pan(pan, left=True) * gain
        gr = math_cos_pan(pan, left=False) * gain
        st = np.stack([sig * gl, sig * gr], axis=1)
    else:
        st = sig * gain
    if i0 < 0:
        st = st[-i0:]
        i0 = 0
    m = min(len(st), len(buf) - i0)
    if m > 0:
        buf[i0 : i0 + m] += st[:m]


def decode_audio(path: Path) -> np.ndarray:
    tmp = WORK / "_tmp_dec.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(tmp)],
        check=True,
    )
    sr, d = wavfile.read(tmp)
    assert sr == SR
    tmp.unlink(missing_ok=True)
    if d.ndim == 1:
        d = np.stack([d, d], axis=1)
    return d.astype(np.float32)


def polish_voice(audio: np.ndarray) -> np.ndarray:
    b_hp, a_hp = butter(2, 75.0 / (SR * 0.5), btype="highpass")
    out = filtfilt(b_hp, a_hp, audio, axis=0).astype(np.float32)
    b_bp, a_bp = butter(2, [2200.0 / (SR * 0.5), 5500.0 / (SR * 0.5)], btype="bandpass")
    presence = filtfilt(b_bp, a_bp, out, axis=0).astype(np.float32)
    return (out + 0.14 * presence).astype(np.float32)


def env_ad(n: int, attack_s: float = 0.02, decay_s: float = 0.15) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    na = min(n, max(1, int(attack_s * SR)))
    nd = min(n, max(1, int(decay_s * SR)))
    env[:na] = np.linspace(0.0, 1.0, na, dtype=np.float32) ** 1.4
    env[-nd:] *= np.linspace(1.0, 0.0, nd, dtype=np.float32) ** 1.8
    return env


def bp_noise(rng, dur: float, f_lo: float, f_hi: float, order: int = 3) -> np.ndarray:
    n = max(1, int(dur * SR))
    x = rng.standard_normal(n).astype(np.float32)
    sos = butter(order, [f_lo / (SR * 0.5), min(f_hi / (SR * 0.5), 0.98)], btype="bandpass", output="sos")
    return sosfilt(sos, x).astype(np.float32)


def synth_steam_hiss(rng, dur: float, f_lo=1600, f_hi=7800, mod_hz=0.0, amp=1.0) -> np.ndarray:
    n = int(dur * SR)
    base = bp_noise(rng, dur, f_lo, f_hi, 2)
    low_body = bp_noise(rng, dur, 480, 1500, 2) * 0.42
    sig = base + low_body
    if mod_hz > 0:
        t = np.arange(n, dtype=np.float32) / SR
        sig *= 0.72 + 0.28 * np.sin(2.0 * np.pi * mod_hz * t)
    sig /= max(float(np.max(np.abs(sig))), 1e-6)
    return (sig * env_ad(n, 0.14, 0.30) * amp).astype(np.float32)


def synth_citrus_drop(rng, freq_base=170.0) -> np.ndarray:
    dur = 0.28
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    thud = np.sin(2.0 * np.pi * (freq_base * np.exp(-t * 9.0) + 52.0) * t) * np.exp(-t * 16.0)
    glass = (
        0.20 * np.sin(2.0 * np.pi * 2480.0 * t) * np.exp(-t * 24.0)
        + 0.12 * np.sin(2.0 * np.pi * 3920.0 * t) * np.exp(-t * 32.0)
    )
    splash = bp_noise(rng, dur, 900, 3800, 2) * np.exp(-t * 18.0) * 0.26
    sig = thud * 0.65 + glass + splash
    sig /= max(float(np.max(np.abs(sig))), 1e-6)
    return sig.astype(np.float32)


def synth_muddle_press(rng) -> np.ndarray:
    dur = 0.32
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    crunch = bp_noise(rng, dur, 650, 3400, 2) * np.exp(-t * 11.0) * (0.6 + 0.4 * np.sin(2 * np.pi * 28.0 * t))
    thump = np.sin(2.0 * np.pi * 92.0 * t) * np.exp(-t * 15.0) * 0.50
    sig = crunch * 0.58 + thump
    sig /= max(float(np.max(np.abs(sig))), 1e-6)
    return sig.astype(np.float32)


def synth_liquid_pour(rng, dur: float, f_start=520.0, f_end=920.0, viscous=False) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    w1 = bp_noise(rng, dur, f_start * 0.85, f_end * 1.4, 2)
    w2 = bp_noise(rng, dur, 1400.0, 5200.0, 2) * (0.20 if viscous else 0.44)
    glug_rate = 6.5 if viscous else 11.5
    mod = 0.68 + 0.32 * np.sin(2.0 * np.pi * glug_rate * t + 1.5 * np.sin(2.0 * np.pi * 1.7 * t))
    f_inst = f_start + (f_end - f_start) * (t / max(dur, 1e-3))
    phase = 2.0 * np.pi * np.cumsum(f_inst) / SR
    bub = np.sin(phase + 2.2 * np.sin(2.0 * np.pi * (glug_rate * 1.2) * t)) * 0.16
    sig = (w1 * 0.72 + w2 + bub) * mod
    sig /= max(float(np.max(np.abs(sig))), 1e-6)
    return (sig * env_ad(n, 0.08, 0.14)).astype(np.float32)


def synth_spoon_clink(freq=2850.0, dur=0.34) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig = (
        0.55 * np.sin(2.0 * np.pi * freq * t) * np.exp(-t * 16.0)
        + 0.30 * np.sin(2.0 * np.pi * (freq * 1.58) * t) * np.exp(-t * 22.0)
        + 0.15 * np.sin(2.0 * np.pi * (freq * 2.41) * t) * np.exp(-t * 28.0)
    )
    return sig.astype(np.float32)


def synth_leaf_cascade(rng, dur: float) -> np.ndarray:
    n = int(dur * SR)
    sig = np.zeros(n, dtype=np.float32)
    for _ in range(90):
        pos = int(rng.uniform(0.0, max(0.05, dur - 0.08)) * SR)
        ln = int(rng.uniform(0.015, 0.048) * SR)
        if pos + ln >= n:
            continue
        grain = bp_noise(rng, ln / SR, rng.uniform(2200, 4200), rng.uniform(6200, 9800), 2)
        gl = len(grain)
        if pos + gl >= n:
            continue
        grain *= np.hanning(gl).astype(np.float32) * rng.uniform(0.18, 0.78)
        sig[pos : pos + gl] += grain
    sig /= max(float(np.max(np.abs(sig))), 1e-6)
    return (sig * env_ad(n, 0.12, 0.22)).astype(np.float32)


def synth_underwater_steam(rng, dur: float) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rumble = bp_noise(rng, dur, 140, 720, 2) * (0.65 + 0.35 * np.sin(2.0 * np.pi * 13.5 * t))
    hiss = bp_noise(rng, dur, 1400, 6200, 2) * 0.44
    bubs = np.zeros(n, dtype=np.float32)
    for _ in range(48):
        p = int(rng.uniform(0.05, dur - 0.09) * SR)
        ln = int(0.045 * SR)
        tb = np.arange(ln, dtype=np.float32) / SR
        f0 = rng.uniform(260, 740)
        b = np.sin(2.0 * np.pi * (f0 + 480.0 * tb * 8.0) * tb) * np.exp(-tb * 52.0) * rng.uniform(0.20, 0.58)
        if p + ln < n:
            bubs[p : p + ln] += b
    sig = rumble * 0.78 + hiss + bubs * 0.48
    sig /= max(float(np.max(np.abs(sig))), 1e-6)
    return (sig * env_ad(n, 0.16, 0.36)).astype(np.float32)


def synth_lid_clink() -> np.ndarray:
    dur = 0.75
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    click = (
        0.50 * np.sin(2.0 * np.pi * 1960.0 * t) * np.exp(-t * 11.0)
        + 0.35 * np.sin(2.0 * np.pi * 3140.0 * t) * np.exp(-t * 14.0)
        + 0.22 * np.sin(2.0 * np.pi * 4820.0 * t) * np.exp(-t * 20.0)
        + 0.14 * np.sin(2.0 * np.pi * 6450.0 * t) * np.exp(-t * 32.0)
    )
    return (click * env_ad(n, 0.002, 0.25)).astype(np.float32)


def synth_winter_score() -> np.ndarray:
    chords = [
        [146.83, 220.00, 277.18, 329.63, 369.99],  # Dmaj9
        [123.47, 185.00, 220.00, 293.66, 369.99],  # Bm7
        [98.00,  146.83, 220.00, 246.94, 369.99],  # Gmaj9
        [110.00, 164.81, 220.00, 293.66, 329.63],  # Asus4/A
    ]
    bar_dur = 4.00  # 10 bars = 40.00s
    score = np.zeros((N, 2), dtype=np.float32)
    t_full = np.arange(N, dtype=np.float32) / SR
    for bar in range(10):
        t0 = bar * bar_dur
        notes = chords[bar % len(chords)]
        seg_len = min(bar_dur + 0.85, DUR - t0)
        ns = int(seg_len * SR)
        t = np.arange(ns, dtype=np.float32) / SR
        pad_l = np.zeros(ns, dtype=np.float32)
        pad_r = np.zeros(ns, dtype=np.float32)
        env_p = np.sin(np.pi * np.clip(t / seg_len, 0.0, 1.0)) ** 0.72
        for k, freq in enumerate(notes[:3]):
            det = 1.0 + (0.0018 if k % 2 == 0 else -0.0018)
            w_l = np.sin(2.0 * np.pi * freq * t) + 0.25 * np.sin(2.0 * np.pi * freq * 2.0 * t)
            w_r = np.sin(2.0 * np.pi * freq * det * t) + 0.25 * np.sin(2.0 * np.pi * freq * 2.0 * det * t)
            pad_l += w_l * (0.30 if k == 0 else 0.16)
            pad_r += w_r * (0.30 if k == 0 else 0.16)
        plk_l = np.zeros(ns, dtype=np.float32)
        plk_r = np.zeros(ns, dtype=np.float32)
        for bi, note_idx in enumerate((0, 2, 3, 4, 2)):
            bt = bi * 0.80
            if bt >= seg_len - 0.1:
                continue
            p0 = int(bt * SR)
            pn = ns - p0
            tb = np.arange(pn, dtype=np.float32) / SR
            f = notes[note_idx] * (2.0 if bi >= 2 else 1.0)
            vel = 0.14 if bi in (0, 3) else 0.09
            tone = (
                np.sin(2.0 * np.pi * f * tb) * np.exp(-tb * 1.45)
                + 0.22 * np.sin(2.0 * np.pi * f * 2.0 * tb) * np.exp(-tb * 2.8)
                + 0.06 * np.sin(2.0 * np.pi * f * 3.0 * tb) * np.exp(-tb * 4.5)
            ) * np.minimum(1.0, tb / 0.018) * vel
            pan = -0.35 + 0.18 * bi
            plk_l[p0:] += tone * math_cos_pan(pan, True)
            plk_r[p0:] += tone * math_cos_pan(pan, False)
        blk = np.stack([pad_l * env_p * 0.24 + plk_l, pad_r * env_p * 0.24 + plk_r], axis=1)
        i0 = int(t0 * SR)
        m = min(ns, N - i0)
        score[i0 : i0 + m] += blk[:m]
    sos = butter(2, 2800.0 / (SR * 0.5), btype="lowpass", output="sos")
    score = sosfilt(sos, score, axis=0).astype(np.float32)
    score *= np.minimum(1.0, t_full / 0.65)[:, None]
    score *= np.clip((DUR - t_full) / 1.4, 0.0, 1.0)[:, None]
    peak = float(np.max(np.abs(score)))
    if peak > 0:
        score *= 0.65 / peak
    return score


def compute_speech_duck_env(vo: np.ndarray) -> np.ndarray:
    """1.0 during silence, ~0.224 (-13 dB) smoothly under speech."""
    mono = np.mean(np.abs(vo), axis=1)
    rms = uniform_filter1d(mono, size=int(0.08 * SR))
    speaking = (rms > 0.012).astype(np.float32)
    smooth = uniform_filter1d(
        uniform_filter1d(speaking, size=int(0.22 * SR)),
        size=int(0.16 * SR),
    )
    smooth = np.clip(smooth * 1.45, 0.0, 1.0)
    return (1.0 - 0.776 * smooth).astype(np.float32)


def compute_word_timings(mono_seg: np.ndarray, abs_start: float, text: str) -> list[dict]:
    tokens = [t for t in text.split() if t not in ("—", "-", "–")]
    if not tokens:
        return []
    win = int(0.015 * SR)
    n_frames = max(1, len(mono_seg) // win)
    rms = np.sqrt(np.mean(mono_seg[: n_frames * win].reshape(n_frames, win) ** 2, axis=1) + 1e-12)
    thresh = max(float(np.max(rms)) * 0.08, 0.008)
    active = np.where(rms > thresh)[0]
    if len(active) == 0:
        active_indices = np.arange(n_frames)
    else:
        active_indices = active
    energy = rms[active_indices] ** 1.15 + 1e-6
    cdf = np.cumsum(energy)
    cdf /= cdf[-1]

    def weight(tok: str) -> float:
        clean = tok.strip(",.!?;:'\"")
        if clean.isdigit():
            return {"50": 5.5, "30": 5.0, "45": 8.0, "3": 3.0, "5": 4.0}.get(clean, 4.0)
        vowels = sum(1 for ch in clean.lower() if ch in "aeiou")
        return max(1.8, len(clean) * 0.72 + vowels * 0.55)

    w_arr = np.array([weight(t) for t in tokens], dtype=np.float64)
    w_cum = np.concatenate([[0.0], np.cumsum(w_arr) / np.sum(w_arr)])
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
    WORK.mkdir(parents=True, exist_ok=True)
    WEB_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load continuous 1.00x Aura voiceover (NO cutting, NO speed/pitch change)
    src = decode_audio(SRC_MP3)
    src_dur = len(src) / SR
    print(f"Continuous VO loaded: {src_dur:.3f}s (speed 1.00x)")
    vo_polished = polish_voice(src)
    vo = np.zeros((N, 2), dtype=np.float32)
    copy_n = min(N, len(vo_polished))
    vo[:copy_n] = vo_polished[:copy_n]
    peak_vo = float(np.max(np.abs(vo)))
    if peak_vo > 0.92:
        vo *= 0.92 / peak_vo

    # 2. Compute energy-based word timings inside each chapter's real speech window
    chapters_out = []
    words_all = []
    for ch in CHAPTERS:
        i0 = int(round(ch["speech_start"] * SR))
        i1 = min(N, int(round(ch["speech_end"] * SR)))
        mono_seg = np.mean(vo[i0:i1], axis=1)
        words = compute_word_timings(mono_seg, ch["speech_start"], ch["text"])
        for w in words:
            w["ch"] = ch["id"]
            w["highlight"] = any(h.lower() in w["word"].lower() for h in ch["highlights"])
        words_all.extend(words)
        entry = dict(ch)
        entry["words"] = words
        chapters_out.append(entry)

    timeline = {
        "duration": DUR,
        "fps": FPS,
        "total_frames": TOTAL_FRAMES,
        "voice_duration": round(src_dur, 3),
        "speed_factor": 1.0,
        "chapters": chapters_out,
        "words": words_all,
    }
    OUT_TIMELINE.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_TIMELINE} ({len(chapters_out)} chapters, {len(words_all)} words)")

    # 3. Load repo SFX
    sfx_whoosh = decode_audio(SFX_MEDIA / "whoosh-short.mp3")
    sfx_whoosh_big = decode_audio(SFX_MEDIA / "whoosh.mp3")
    sfx_pop = decode_audio(SFX_SHOT / "pop.mp3")
    sfx_ping = decode_audio(SFX_MEDIA / "ping.mp3")
    sfx_riser = decode_audio(SFX_MEDIA / "riser.mp3")
    sfx_impact = decode_audio(SFX_SHOT / "impact-cine.mp3")
    sfx_chime = decode_audio(SFX_MEDIA / "chime.mp3")
    sfx_sparkle = decode_audio(SFX_MEDIA / "sparkle.mp3")
    sfx_click = decode_audio(SFX_MEDIA / "click.mp3")

    rng = np.random.default_rng(2026)
    sfx_buf = np.zeros((N, 2), dtype=np.float32)

    # Silky scroll-transition whooshes on every chapter glide
    for t_tr in (4.18, 7.34, 10.22, 13.44, 22.42, 25.27, 27.78, 29.60, 32.44):
        w = sfx_whoosh_big if t_tr in (4.18, 13.44, 32.44) else sfx_whoosh
        add_stereo(sfx_buf, w, t_tr - 0.10, gain=0.40)

    # Ch 0: soft steam bed + warm chime
    add_stereo(sfx_buf, sfx_chime, 0.35, gain=0.28)
    add_stereo(sfx_buf, synth_steam_hiss(rng, 3.8, 1800, 6800, mod_hz=0.6, amp=0.16), 0.30, gain=0.72)

    # Ch 1 (4.24-7.40): metallic steam valve click + strong pressurized steam wand hiss
    add_stereo(sfx_buf, sfx_click, 4.32, gain=0.42, pan=-0.15)
    add_stereo(sfx_buf, synth_spoon_clink(3380.0, 0.38), 4.30, gain=0.20, pan=-0.2)
    add_stereo(sfx_buf, synth_steam_hiss(rng, 2.85, 1450, 8200, mod_hz=1.4, amp=0.40), 4.40, gain=0.92, pan=0.08)

    # Ch 2 (7.40-10.28): 50g orange + 4 juicy citrus plops
    add_stereo(sfx_buf, sfx_pop, 7.65, gain=0.38)
    add_stereo(sfx_buf, sfx_ping, 7.70, gain=0.26)
    for k, dt in enumerate((7.95, 8.45, 8.95, 9.45)):
        add_stereo(sfx_buf, synth_citrus_drop(rng, 165.0 + k * 14.0), dt, gain=0.50, pan=-0.18 + k * 0.12)

    # Ch 3 (10.28-13.50): 3g mint flutter + 2 muddler presses
    add_stereo(sfx_buf, sfx_pop, 10.50, gain=0.36)
    add_stereo(sfx_buf, sfx_ping, 10.56, gain=0.26)
    add_stereo(sfx_buf, synth_leaf_cascade(rng, 1.05), 10.60, gain=0.28)
    add_stereo(sfx_buf, synth_muddle_press(rng), 12.10, gain=0.54, pan=-0.06)
    add_stereo(sfx_buf, synth_muddle_press(rng), 12.70, gain=0.52, pan=0.06)

    # Ch 4a-4d: 4 pitch-stepped jigger pours
    pour_specs = [
        (13.75, 14.10, 1.45, 540.0, 740.0, False),  # 30ml limon
        (16.15, 16.45, 1.35, 440.0, 620.0, True),   # 30ml shakar
        (18.35, 18.65, 1.40, 500.0, 760.0, True),   # 45ml apelsin
        (20.55, 20.85, 1.35, 380.0, 560.0, True),   # 30ml qulupnay
    ]
    for idx, (t_hit, t_pour, p_dur, f0, f1, visc) in enumerate(pour_specs):
        add_stereo(sfx_buf, sfx_pop, t_hit, gain=0.34)
        add_stereo(sfx_buf, sfx_ping, t_hit + 0.05, gain=0.22)
        add_stereo(sfx_buf, synth_spoon_clink(2600 + idx * 180, 0.25), t_hit + 0.16, gain=0.20, pan=0.24)
        add_stereo(sfx_buf, synth_liquid_pour(rng, p_dur, f0, f1, viscous=visc), t_pour, gain=0.46, pan=-0.06 + 0.04 * idx)

    # Ch 5 (22.48-25.33): bar spoon vortex + 5 crystalline clinks
    add_stereo(sfx_buf, synth_liquid_pour(rng, 2.45, 300.0, 460.0, viscous=True), 22.65, gain=0.24)
    for k in range(5):
        add_stereo(sfx_buf, synth_spoon_clink(2720.0 + (k % 3) * 310.0, 0.28), 22.85 + k * 0.45, gain=0.28, pan=-0.25 + 0.13 * k)

    # Ch 6 (25.33-27.84): 5g Earl Grey dry leaf cascade
    add_stereo(sfx_buf, sfx_pop, 25.60, gain=0.36)
    add_stereo(sfx_buf, sfx_ping, 25.66, gain=0.26)
    add_stereo(sfx_buf, synth_leaf_cascade(rng, 1.80), 25.75, gain=0.44)

    # Ch 7 (27.84-29.66): boiling water pour rising pitch + steam
    add_stereo(sfx_buf, synth_liquid_pour(rng, 1.55, 290.0, 880.0, viscous=False), 28.00, gain=0.50)
    add_stereo(sfx_buf, synth_steam_hiss(rng, 1.65, 2100, 7400, amp=0.22), 28.00, gain=0.72)

    # Ch 8 (29.66-32.50): underwater steam bubbles + pre-finale riser
    add_stereo(sfx_buf, synth_underwater_steam(rng, 2.40), 29.85, gain=0.56)
    add_stereo(sfx_buf, sfx_riser, 31.15, gain=0.38)

    # Ch 9 (32.50-40.00): gold lid clink + warm steam + finale impact/chime/sparkle
    add_stereo(sfx_buf, synth_lid_clink(), 32.75, gain=0.50)
    add_stereo(sfx_buf, synth_steam_hiss(rng, 4.2, 2400, 6200, amp=0.07), 32.80, gain=0.48, pan=-0.22)
    add_stereo(sfx_buf, sfx_impact, 35.10, gain=0.62)
    add_stereo(sfx_buf, sfx_chime, 35.16, gain=0.42)
    add_stereo(sfx_buf, sfx_sparkle, 35.28, gain=0.34)

    # Warm acoustic winter score smoothly ducked -13 dB under speech
    score = synth_winter_score()
    duck = compute_speech_duck_env(vo)
    score_ducked = score * duck[:, None] * 0.44

    # Prominent crisp SFX in front, voice always crystal clear
    mix = vo * 1.05 + sfx_buf * (0.60 + 0.36 * duck)[:, None] + score_ducked
    peak = float(np.max(np.abs(mix)))
    if peak > 0.94:
        mix *= 0.94 / peak
    print(f"Raw mix peak: {peak:.3f} ({20*np.log10(max(peak, 1e-9)):.2f} dBFS)")

    wavfile.write(OUT_RAW, SR, np.clip(mix * 32767.0, -32768, 32767).astype(np.int16))

    # Two-pass EBU R128 loudnorm (-14.0 LUFS, -1.0 dBTP, LRA 7)
    p1 = subprocess.run(
        ["ffmpeg", "-y", "-i", str(OUT_RAW), "-af", "loudnorm=I=-14:TP=-1.0:LRA=7:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    txt = p1.stderr
    stats = json.loads(txt[txt.rfind("{") : txt.rfind("}") + 1])
    af_pass2 = (
        f"loudnorm=I=-14:TP=-1.0:LRA=7:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT_RAW), "-af", af_pass2, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(OUT_MASTER)],
        check=True,
    )
    # Verify final duration & loudness
    p_chk = subprocess.run(
        ["ffmpeg", "-y", "-i", str(OUT_MASTER), "-af", "loudnorm=I=-14:TP=-1.0:LRA=7:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    t2 = p_chk.stderr
    s2 = json.loads(t2[t2.rfind("{") : t2.rfind("}") + 1])
    dur_str = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(OUT_MASTER)],
        text=True,
    ).strip()
    print(f"Saved {OUT_MASTER}: dur={dur_str}s, I={s2['input_i']} LUFS, TP={s2['input_tp']} dBTP, LRA={s2['input_lra']}")


if __name__ == "__main__":
    main()
