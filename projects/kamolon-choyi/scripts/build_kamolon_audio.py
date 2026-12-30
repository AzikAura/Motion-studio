#!/usr/bin/env python3
"""Build layered 51.00s stereo audio master for Kamolon Choyi:
- Aura's original 1.00x voiceover (voice_aligned.wav)
- Custom synthesized realistic foley (steam, citrus drops, muddler, 4 pours, spoon clink,
  Earl Grey rustle, boiling water resonance fill, underwater steam froth, lid clink, candle)
- Repo studio SFX hits (scroll whooshes, measurement pops/pings, risers, finale impact/chime)
- Warm winter acoustic felt-piano + cello pad score, smoothly ducked -14 dB under speech
- Two-pass FFmpeg EBU R128 loudnorm (-14 LUFS, TP -1.0 dBTP)
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt, sosfilt

REPO = Path(__file__).resolve().parents[3]
SFX_MEDIA = REPO / ".agents" / "skills" / "media-use" / "audio" / "assets" / "sfx"
SFX_SHOT = REPO / ".agents" / "skills" / "video-shotcraft" / "template" / "public" / "audio"

WORK = Path("/tmp/kamolon_render")
VO_WAV = WORK / "voice_aligned.wav"
TL_JSON = WORK / "voice_timeline.json"
OUT_RAW = WORK / "audio_mix_raw.wav"
OUT_MASTER = WORK / "audio_master.wav"

SR = 48000
DUR = 51.00
N = int(round(SR * DUR))


def add_stereo(buf: np.ndarray, sig: np.ndarray, t_sec: float, gain: float = 1.0, pan: float = 0.0) -> None:
    """Mix mono or stereo float32 signal into buf at t_sec with equal-power pan [-1..+1]."""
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


def math_cos_pan(pan: float, left: bool) -> float:
    ang = (np.clip(pan, -1.0, 1.0) + 1.0) * 0.25 * np.pi
    return float(np.cos(ang) if left else np.sin(ang))


def load_sfx(path: Path) -> np.ndarray:
    tmp = WORK / "_tmp_sfx.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_f32le", str(tmp)],
        check=True,
    )
    sr, d = wavfile.read(tmp)
    tmp.unlink(missing_ok=True)
    if d.ndim == 1:
        d = np.stack([d, d], axis=1)
    return d.astype(np.float32)


def env_ad(n: int, attack_s: float = 0.02, decay_s: float = 0.15) -> np.ndarray:
    env = np.ones(n, dtype=np.float32)
    na = min(n, max(1, int(attack_s * SR)))
    nd = min(n, max(1, int(decay_s * SR)))
    env[:na] = np.linspace(0.0, 1.0, na, dtype=np.float32) ** 1.4
    env[-nd:] *= np.linspace(1.0, 0.0, nd, dtype=np.float32) ** 1.8
    return env


def bp_noise(rng, dur: float, f_lo: float, f_hi: float, order: int = 3) -> np.ndarray:
    n = int(dur * SR)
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
    return (sig * env_ad(n, 0.16, 0.35) * amp).astype(np.float32)


def synth_citrus_drop(rng, freq_base=170.0) -> np.ndarray:
    dur = 0.28
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    thud = np.sin(2.0 * np.pi * (freq_base * np.exp(-t * 9.0) + 52.0) * t) * np.exp(-t * 16.0)
    glass = (
        0.18 * np.sin(2.0 * np.pi * 2480.0 * t) * np.exp(-t * 24.0)
        + 0.11 * np.sin(2.0 * np.pi * 3920.0 * t) * np.exp(-t * 32.0)
    )
    splash = bp_noise(rng, dur, 900, 3800, 2) * np.exp(-t * 18.0) * 0.22
    sig = thud * 0.65 + glass + splash
    sig /= max(float(np.max(np.abs(sig))), 1e-6)
    return sig.astype(np.float32)


def synth_muddle_press(rng) -> np.ndarray:
    dur = 0.32
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    crunch = bp_noise(rng, dur, 650, 3400, 2) * np.exp(-t * 11.0) * (0.6 + 0.4 * np.sin(2 * np.pi * 28.0 * t))
    thump = np.sin(2.0 * np.pi * 92.0 * t) * np.exp(-t * 15.0) * 0.48
    sig = crunch * 0.55 + thump
    sig /= max(float(np.max(np.abs(sig))), 1e-6)
    return sig.astype(np.float32)


def synth_liquid_pour(rng, dur: float, f_start=520.0, f_end=920.0, viscous=False) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Modulated noise stream simulating glug + cavity resonance
    w1 = bp_noise(rng, dur, f_start * 0.85, f_end * 1.4, 2)
    w2 = bp_noise(rng, dur, 1400.0, 5200.0, 2) * (0.18 if viscous else 0.42)
    glug_rate = 6.5 if viscous else 11.5
    mod = 0.68 + 0.32 * np.sin(2.0 * np.pi * glug_rate * t + 1.5 * np.sin(2.0 * np.pi * 1.7 * t))
    # Subtle rising pitch bubble chime inside pour
    f_inst = f_start + (f_end - f_start) * (t / max(dur, 1e-3))
    phase = 2.0 * np.pi * np.cumsum(f_inst) / SR
    bub = np.sin(phase + 2.2 * np.sin(2.0 * np.pi * (glug_rate * 1.2) * t)) * 0.14
    sig = (w1 * 0.72 + w2 + bub) * mod
    sig /= max(float(np.max(np.abs(sig))), 1e-6)
    return (sig * env_ad(n, 0.08, 0.14)).astype(np.float32)


def synth_spoon_clink(freq=2850.0, dur=0.35) -> np.ndarray:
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
    # Dozens of tiny crisp dry tea-leaf taps/rustles
    for _ in range(95):
        pos = int(rng.uniform(0.0, max(0.05, dur - 0.08)) * SR)
        ln = int(rng.uniform(0.015, 0.048) * SR)
        if pos + ln >= n:
            continue
        grain = bp_noise(rng, ln / SR, rng.uniform(2200, 4200), rng.uniform(6200, 9800), 2)
        gl = len(grain)
        if pos + gl >= n:
            continue
        grain *= np.hanning(gl).astype(np.float32) * rng.uniform(0.15, 0.75)
        sig[pos : pos + gl] += grain
    sig /= max(float(np.max(np.abs(sig))), 1e-6)
    return (sig * env_ad(n, 0.15, 0.25)).astype(np.float32)


def synth_underwater_steam(rng, dur: float) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rumble = bp_noise(rng, dur, 140, 720, 2) * (0.65 + 0.35 * np.sin(2.0 * np.pi * 13.5 * t))
    hiss = bp_noise(rng, dur, 1400, 6200, 2) * 0.42
    bubs = np.zeros(n, dtype=np.float32)
    for _ in range(52):
        p = int(rng.uniform(0.05, dur - 0.09) * SR)
        ln = int(0.045 * SR)
        tb = np.arange(ln, dtype=np.float32) / SR
        f0 = rng.uniform(260, 740)
        b = np.sin(2.0 * np.pi * (f0 + 480.0 * tb * 8.0) * tb) * np.exp(-tb * 52.0) * rng.uniform(0.18, 0.55)
        if p + ln < n:
            bubs[p : p + ln] += b
    sig = rumble * 0.78 + hiss + bubs * 0.45
    sig /= max(float(np.max(np.abs(sig))), 1e-6)
    return (sig * env_ad(n, 0.20, 0.42)).astype(np.float32)


def synth_lid_clink() -> np.ndarray:
    dur = 0.75
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Refined gold-on-borosilicate-glass chime click
    click = (
        0.50 * np.sin(2.0 * np.pi * 1960.0 * t) * np.exp(-t * 11.0)
        + 0.35 * np.sin(2.0 * np.pi * 3140.0 * t) * np.exp(-t * 14.0)
        + 0.22 * np.sin(2.0 * np.pi * 4820.0 * t) * np.exp(-t * 20.0)
        + 0.14 * np.sin(2.0 * np.pi * 6450.0 * t) * np.exp(-t * 32.0)
    )
    return (click * env_ad(n, 0.002, 0.25)).astype(np.float32)


def synth_winter_score() -> np.ndarray:
    """Warm luxury winter felt-piano + cello pad ambient score (Dmaj9 -> Bm7 -> Gmaj9 -> Asus4)."""
    chords = [
        [146.83, 220.00, 277.18, 329.63, 369.99],  # Dmaj9
        [123.47, 185.00, 220.00, 293.66, 369.99],  # Bm7
        [98.00,  146.83, 220.00, 246.94, 369.99],  # Gmaj9
        [110.00, 164.81, 220.00, 293.66, 329.63],  # Asus4/A
    ]
    bar_dur = 4.25  # 12 bars = 51.0s
    score = np.zeros((N, 2), dtype=np.float32)
    t_full = np.arange(N, dtype=np.float32) / SR

    for bar in range(13):
        t0 = bar * bar_dur
        if t0 >= DUR:
            break
        notes = chords[bar % len(chords)]
        seg_len = min(bar_dur + 0.85, DUR - t0)
        ns = int(seg_len * SR)
        t = np.arange(ns, dtype=np.float32) / SR

        # Warm sustained cello/string pad
        pad_l = np.zeros(ns, dtype=np.float32)
        pad_r = np.zeros(ns, dtype=np.float32)
        env_p = np.sin(np.pi * np.clip(t / seg_len, 0.0, 1.0)) ** 0.72
        for k, freq in enumerate(notes[:3]):
            det = 1.0 + (0.0018 if k % 2 == 0 else -0.0018)
            w_l = np.sin(2.0 * np.pi * freq * t) + 0.25 * np.sin(2.0 * np.pi * freq * 2.0 * t)
            w_r = np.sin(2.0 * np.pi * freq * det * t) + 0.25 * np.sin(2.0 * np.pi * freq * 2.0 * det * t)
            pad_l += w_l * (0.30 if k == 0 else 0.16)
            pad_r += w_r * (0.30 if k == 0 else 0.16)

        # Gentle felt-piano arpeggio plucks on beats
        plk_l = np.zeros(ns, dtype=np.float32)
        plk_r = np.zeros(ns, dtype=np.float32)
        beat_step = 0.85
        for bi, note_idx in enumerate((0, 2, 3, 4, 2)):
            bt = bi * beat_step
            if bt >= seg_len - 0.1:
                continue
            p0 = int(bt * SR)
            pn = ns - p0
            tb = np.arange(pn, dtype=np.float32) / SR
            f = notes[note_idx] * (2.0 if bi >= 2 else 1.0)
            vel = 0.14 if bi in (0, 3) else 0.09
            # Soft hammer felt piano: fundamental + gentle 2nd/3rd harmonics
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

    # Soft low-pass warmth at 2.8 kHz so score leaves crisp room for voice + foley
    sos = butter(2, 2800.0 / (SR * 0.5), btype="lowpass", output="sos")
    score = sosfilt(sos, score, axis=0).astype(np.float32)
    # Gentle overall intro fade-in and ending fade-out
    score *= np.minimum(1.0, t_full / 0.85)[:, None]
    score *= np.clip((DUR - t_full) / 1.4, 0.0, 1.0)[:, None]
    peak = float(np.max(np.abs(score)))
    if peak > 0:
        score *= 0.65 / peak
    return score


def compute_speech_duck_env(vo: np.ndarray) -> np.ndarray:
    """Smooth envelope returning 1.0 during silence and ~0.20 (-14 dB) under speech."""
    from scipy.ndimage import uniform_filter1d
    mono = np.mean(np.abs(vo), axis=1)
    rms = uniform_filter1d(mono, size=int(0.08 * SR))
    speaking = (rms > 0.012).astype(np.float32)
    smooth = uniform_filter1d(
        uniform_filter1d(speaking, size=int(0.24 * SR)),
        size=int(0.18 * SR),
    )
    smooth = np.clip(smooth * 1.45, 0.0, 1.0)
    return (1.0 - 0.80 * smooth).astype(np.float32)


def main() -> None:
    rng = np.random.default_rng(2026)
    sr, vo_i16 = wavfile.read(VO_WAV)
    assert sr == SR
    vo = vo_i16.astype(np.float32) / 32767.0
    if len(vo) < N:
        vo = np.pad(vo, ((0, N - len(vo)), (0, 0)))
    vo = vo[:N]

    sfx_buf = np.zeros((N, 2), dtype=np.float32)

    # Load repo studio SFX
    sfx_whoosh = load_sfx(SFX_MEDIA / "whoosh-cinematic.mp3")
    sfx_swoosh = load_sfx(SFX_SHOT / "swoosh-quick.mp3")
    sfx_trans = load_sfx(SFX_SHOT / "transition-soft.mp3")
    sfx_pop = load_sfx(SFX_SHOT / "pop.mp3")
    sfx_ping = load_sfx(SFX_MEDIA / "ping.mp3")
    sfx_chime = load_sfx(SFX_MEDIA / "chime.mp3")
    sfx_sparkle = load_sfx(SFX_MEDIA / "sparkle.mp3")
    sfx_riser = load_sfx(SFX_SHOT / "riser-cine.mp3")
    sfx_impact = load_sfx(SFX_SHOT / "impact-cine.mp3")

    # Scroll-whip transition whooshes at exact scene cuts
    cuts = [5.00, 9.00, 13.50, 17.80, 20.10, 22.40, 24.70, 27.00, 31.00, 34.80, 39.00, 43.50]
    for i, tc in enumerate(cuts):
        if i in (3, 4, 5, 6):
            add_stereo(sfx_buf, sfx_swoosh, tc - 0.14, gain=0.34, pan=-0.15 if i % 2 == 0 else 0.15)
        else:
            add_stereo(sfx_buf, sfx_whoosh, tc - 0.25, gain=0.28, pan=0.0)
            add_stereo(sfx_buf, sfx_trans, tc - 0.10, gain=0.22, pan=0.0)

    # S0: Opening riser + warm soft steam whisper
    add_stereo(sfx_buf, sfx_riser, 0.0, gain=0.26)
    add_stereo(sfx_buf, synth_steam_hiss(rng, 4.0, 1800, 6800, mod_hz=0.6, amp=0.14), 0.35, gain=0.72)

    # S1: Pressurized espresso steam wand preheating glass teapot
    add_stereo(sfx_buf, synth_steam_hiss(rng, 3.25, 1450, 8200, mod_hz=1.4, amp=0.34), 5.35, gain=0.88, pan=0.10)
    add_stereo(sfx_buf, synth_spoon_clink(3380.0, 0.42), 5.18, gain=0.18, pan=-0.2)

    # S2: 50g orange (4 rhythmic half-slice plops + measurement pop/ping)
    add_stereo(sfx_buf, sfx_pop, 9.15, gain=0.32)
    add_stereo(sfx_buf, sfx_ping, 9.22, gain=0.22)
    for k, dt in enumerate((1.33, 1.87, 2.40, 2.93)):
        add_stereo(sfx_buf, synth_citrus_drop(rng, 165.0 + k * 14.0), 9.0 + dt, gain=0.40, pan=-0.18 + k * 0.12)

    # S3: 3g mint + 2 gentle botanical muddle presses
    add_stereo(sfx_buf, sfx_pop, 13.65, gain=0.30)
    add_stereo(sfx_buf, sfx_ping, 13.72, gain=0.22)
    add_stereo(sfx_buf, synth_leaf_cascade(rng, 1.15), 13.90, gain=0.20)
    add_stereo(sfx_buf, synth_muddle_press(rng), 13.5 + 58 / 30.0, gain=0.42, pan=-0.05)
    add_stereo(sfx_buf, synth_muddle_press(rng), 13.5 + 88 / 30.0, gain=0.40, pan=0.05)

    # S4: 4 pitch-stepped jigger liquid pours + crisp measurement hits
    pour_specs = [
        (17.80, 540.0, 740.0, False),  # 30ml limon fresh
        (20.10, 440.0, 620.0, True),   # 30ml shakar siropi
        (22.40, 500.0, 760.0, True),   # 45ml apelsin siropi
        (24.70, 380.0, 560.0, True),   # 30ml qulupnay pyuresi
    ]
    for idx, (t0, f0, f1, visc) in enumerate(pour_specs):
        add_stereo(sfx_buf, sfx_pop, t0 + 0.12, gain=0.28)
        add_stereo(sfx_buf, sfx_ping, t0 + 0.18, gain=0.18)
        add_stereo(sfx_buf, synth_spoon_clink(2600 + idx * 180, 0.25), t0 + 0.32, gain=0.14, pan=0.25)
        add_stereo(sfx_buf, synth_liquid_pour(rng, 1.35, f0, f1, viscous=visc), t0 + 0.58, gain=0.38, pan=-0.08 + 0.05 * idx)

    # S5: Spiral gold bar spoon stirring + glass clinks
    add_stereo(sfx_buf, synth_liquid_pour(rng, 3.1, 300.0, 460.0, viscous=True), 27.30, gain=0.18)
    for k in range(6):
        add_stereo(sfx_buf, synth_spoon_clink(2720.0 + (k % 3) * 310.0, 0.28), 27.55 + k * 0.48, gain=0.22, pan=-0.28 + 0.12 * k)

    # S6: 5g Earl Grey dry leaf cascade
    add_stereo(sfx_buf, sfx_pop, 31.15, gain=0.30)
    add_stereo(sfx_buf, sfx_ping, 31.22, gain=0.22)
    add_stereo(sfx_buf, synth_leaf_cascade(rng, 2.75), 31.45, gain=0.36)

    # S7: Boiling hot water pour rising inside glass cavity + soft steam
    add_stereo(sfx_buf, synth_liquid_pour(rng, 3.05, 290.0, 880.0, viscous=False), 35.10, gain=0.42)
    add_stereo(sfx_buf, synth_steam_hiss(rng, 3.4, 2100, 7400, amp=0.16), 35.25, gain=0.65)

    # S8: Underwater steam wand mixing + bubbling froth + pre-finale riser
    add_stereo(sfx_buf, synth_underwater_steam(rng, 3.10), 39.60, gain=0.48)
    add_stereo(sfx_buf, sfx_riser, 41.35, gain=0.32)

    # S9: Gold lid clink + warm cozy candle glow + finale KAMOLON OSH reveal
    add_stereo(sfx_buf, synth_lid_clink(), 44.90, gain=0.42)
    add_stereo(sfx_buf, synth_steam_hiss(rng, 3.2, 2400, 6200, amp=0.06), 44.60, gain=0.45, pan=-0.25)
    add_stereo(sfx_buf, sfx_impact, 47.42, gain=0.52)
    add_stereo(sfx_buf, sfx_chime, 47.48, gain=0.34)
    add_stereo(sfx_buf, sfx_sparkle, 47.62, gain=0.26)

    # Gentle warm winter ambient score ducked under Aura's voice
    score = synth_winter_score()
    duck = compute_speech_duck_env(vo)
    score_ducked = score * duck[:, None] * 0.42

    # Keep voice prominent and clear, SFX tactile & crisp without masking consonants
    mix = vo * 1.05 + sfx_buf * (0.48 + 0.36 * duck)[:, None] + score_ducked
    peak = float(np.max(np.abs(mix)))
    if peak > 0.94:
        mix *= 0.94 / peak
    print(f"Raw mix peak: {peak:.3f} ({20*np.log10(max(peak, 1e-9)):.2f} dBFS)")

    wavfile.write(OUT_RAW, SR, np.clip(mix * 32767.0, -32768, 32767).astype(np.int16))

    # Two-pass FFmpeg loudnorm (-14 LUFS integrated, -1.0 dBTP true peak)
    p1 = subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(OUT_RAW),
            "-af", "loudnorm=I=-14:TP=-1.0:LRA=7:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    txt = p1.stderr
    j_start = txt.rfind("{")
    j_end = txt.rfind("}") + 1
    stats = json.loads(txt[j_start:j_end])
    af_pass2 = (
        f"loudnorm=I=-14:TP=-1.0:LRA=7:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(OUT_RAW),
            "-af", af_pass2, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
            str(OUT_MASTER),
        ],
        check=True,
    )
    print(f"Saved {OUT_MASTER} (input_i={stats['input_i']} LUFS -> normalized -14.0 LUFS)")


if __name__ == "__main__":
    main()
