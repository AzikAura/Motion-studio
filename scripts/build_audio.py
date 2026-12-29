#!/usr/bin/env python3
"""Build layered 60s stereo master audio mix (Sardor VO + ducked BGM + SFX) normalized to -14 LUFS."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TL_PATH = ROOT / "assets" / "vo" / "timeline.json"
VO_WAV = ROOT / "assets" / "vo" / "voice_master.wav"
AUDIO_DIR = ROOT / "assets" / "audio"

BGM_DIR = ROOT / ".agents" / "skills" / "video-shotcraft" / "assets" / "audio" / "bgm"
SFX_MEDIA = ROOT / ".agents" / "skills" / "media-use" / "audio" / "assets" / "sfx"
SFX_SHOT = ROOT / ".agents" / "skills" / "video-shotcraft" / "template" / "public" / "audio"

TOTAL_DUR = 60.0


def find_word_time(words: list[dict], substr: str, scene: str | None = None, default: float = 0.0) -> float:
    low = substr.lower()
    for w in words:
        if scene and w["scene"] != scene:
            continue
        if low in w["word"].lower():
            return float(w["start"])
    return default


def build_sfx_track(tl: dict, out_wav: Path) -> None:
    sc = tl["scenes"]
    ws = sc["act3"]["worlds"]
    words = tl["words"]
    segs = {s["id"]: s for s in tl["segments"]}

    a1, a2, a4, a5, a6 = sc["act1"], sc["act2"], sc["act4"], sc["act5"], sc["act6"]

    # List of (file_path, timestamp_sec, gain, optional_extra_af)
    cues: list[tuple[Path, float, float, str]] = [
        # Act 1: Hook
        (SFX_MEDIA / "impact-bass-1.mp3", 0.00, 0.78, ""),
        (SFX_SHOT / "impact-cine.mp3", segs["seg01"]["start"], 0.65, ""),
        (SFX_MEDIA / "glitch-1.mp3", segs["seg01"]["start"], 0.36, "atrim=0:0.65,afade=t=out:st=0.45:d=0.2"),
        (SFX_SHOT / "pop.mp3", segs["seg02"]["start"], 0.50, ""),
        (SFX_SHOT / "transition-snap.mp3", segs["seg02"]["end"] - 0.10, 0.40, ""),

        # Act 2: 3D Lagan Spin-In
        (SFX_SHOT / "whoosh-fast.mp3", max(0.0, a2["start"] - 0.18), 0.58, ""),
        (SFX_MEDIA / "whoosh-cinematic.mp3", a2["start"], 0.45, "atrim=0:1.6,afade=t=out:st=1.2:d=0.4"),
        (SFX_MEDIA / "sparkle.mp3", a2["start"] + 0.35, 0.32, ""),
        (SFX_MEDIA / "impact-bass-2.mp3", segs["seg03"]["start"] + 0.45, 0.48, ""),
        (SFX_SHOT / "pop.mp3", find_word_time(words, "besh", "act2", segs["seg03"]["start"] + 0.3), 0.42, ""),
    ]

    # Act 3: 5 Worlds — 3D card flip whoosh + crisp ding on counter 01->05 + accent pop
    for idx, w in enumerate(ws, start=1):
        whoosh_file = SFX_SHOT / "swoosh-quick.mp3" if idx % 2 == 1 else SFX_MEDIA / "whoosh-short.mp3"
        cues.append((whoosh_file, max(0.0, w["start"] - 0.16), 0.55, ""))
        # Crisp layered ding (ping + chime) on every number counter
        cues.append((SFX_MEDIA / "ping.mp3", w["start"] + 0.02, 0.46, ""))
        cues.append((SFX_MEDIA / "chime.mp3", w["start"] + 0.04, 0.34, "atrim=0:0.9,afade=t=out:st=0.55:d=0.35"))
        # Mid-world visual emphasis pop
        cues.append((SFX_MEDIA / "pop.mp3", w["start"] + 1.55, 0.28, ""))
        if idx == 5:
            cues.append((SFX_MEDIA / "sparkle.mp3", w["start"] + 0.55, 0.38, ""))

    # Act 4: Duotone Palette shifts & Whip-Pans (Crimson -> Gold -> Cream)
    a4_d = a4["end"] - a4["start"]
    swaps = [a4["start"], a4["start"] + a4_d * 0.34, a4["start"] + a4_d * 0.67]
    for i, ts in enumerate(swaps):
        wf = SFX_SHOT / "whoosh-big.mp3" if i == 0 else SFX_SHOT / "whoosh-fast.mp3"
        cues.append((wf, max(0.0, ts - 0.14), 0.58, ""))
        cues.append((SFX_MEDIA / "impact-bass-2.mp3", ts, 0.52, ""))
        extra = SFX_SHOT / "click-camera.mp3" if i % 2 == 1 else SFX_MEDIA / "glitch-2.mp3"
        extra_af = "" if i % 2 == 1 else "atrim=0:0.45,afade=t=out:st=0.25:d=0.2"
        cues.append((extra, ts + 0.04, 0.35, extra_af))

    # Act 5: Emotional + Riser crescendo into Finale
    cues.append((SFX_SHOT / "transition-soft.mp3", a5["start"], 0.46, ""))
    t_mehr = find_word_time(words, "mehr", "act5", segs["seg12"]["start"] + 0.5)
    t_tarix = find_word_time(words, "tarix", "act5", segs["seg13"]["start"] + 0.5)
    cues.append((SFX_MEDIA / "sparkle.mp3", t_mehr, 0.28, ""))
    cues.append((SFX_MEDIA / "sparkle.mp3", t_tarix, 0.30, ""))
    # Layered risers peaking right at Act 6 explosion
    cues.append((SFX_SHOT / "riser-cine.mp3", max(0.0, a6["start"] - 3.6), 0.52, ""))
    cues.append((SFX_MEDIA / "riser.mp3", max(0.0, a6["start"] - 3.8), 0.36, "atrim=0:3.85,afade=t=in:st=0:d=0.8"))

    # Act 6: Finale Explosion + B-roll flashes + Logo reveal + Confetti & final Ding
    cues.append((SFX_SHOT / "impact-cine.mp3", a6["start"], 0.72, ""))
    cues.append((SFX_MEDIA / "impact-bass-1.mp3", a6["start"], 0.68, ""))
    cues.append((SFX_MEDIA / "whoosh-cinematic.mp3", segs["seg15"]["start"] - 0.12, 0.45, "atrim=0:1.6,afade=t=out:st=1.2:d=0.4"))
    cues.append((SFX_MEDIA / "sparkle.mp3", segs["seg15"]["start"] + 0.15, 0.38, ""))
    cues.append((SFX_MEDIA / "pop.mp3", segs["seg16"]["start"], 0.38, ""))
    # Final celebratory confetti burst & crisp ding right after last word
    t_fin = min(59.15, segs["seg16"]["end"] + 0.04)
    cues.append((SFX_MEDIA / "sparkle.mp3", t_fin - 0.25, 0.42, ""))
    cues.append((SFX_MEDIA / "chime.mp3", t_fin, 0.50, ""))

    # Build FFmpeg graph
    inputs = ["-f", "lavfi", "-t", str(TOTAL_DUR), "-i", "anullsrc=r=48000:cl=stereo"]
    filters = []
    labels = ["[0:a]"]
    valid = 0
    for idx, (fp, ts, gain, extra_af) in enumerate(cues, start=1):
        if not fp.exists():
            print(f"WARNING missing SFX: {fp}")
            continue
        valid += 1
        inputs.extend(["-i", str(fp)])
        ms = max(0, int(round(ts * 1000)))
        chain = f"[{valid}:a]aformat=sample_rates=48000:channel_layouts=stereo"
        if extra_af:
            chain += f",{extra_af}"
        chain += f",volume={gain:.3f},adelay={ms}|{ms}[s{valid}]"
        filters.append(chain)
        labels.append(f"[s{valid}]")

    filters.append(
        f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,"
        f"alimiter=limit=0.92,atrim=0:{TOTAL_DUR},asetpts=PTS-STARTPTS[sfxout]"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", *inputs,
            "-filter_complex", ";".join(filters),
            "-map", "[sfxout]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav),
        ],
        check=True,
    )
    print(f"SFX bus built: {out_wav} ({valid} layered cues)")


def build_master_mix(tl: dict, sfx_wav: Path, out_m4a: Path) -> None:
    sc = tl["scenes"]
    a5_s, a5_e = sc["act5"]["start"], sc["act5"]["end"]
    a6_s = sc["act6"]["start"]

    # Choose Cat Walk (House, ~129 BPM, energetic rhythmic instrumental, Mixkit Free License)
    bgm_src = BGM_DIR / "cat-walk.mp3"
    if not bgm_src.exists():
        bgm_src = BGM_DIR / "house-vibez.mp3"
    print(f"Using BGM: {bgm_src.name}")

    # Pre-mix raw stereo 60s WAV with voice clarity chain + BGM emotional dip & sidechain ducking + SFX
    raw_mix_wav = AUDIO_DIR / "raw_mix.wav"
    # Volume automation curve on BGM: punchy in intro/acts 1-4, mellow low in Act 5, swells on Finale, smooth fade-out
    bgm_vol_expr = (
        f"if(lt(t,0.6),0.26*t/0.6,"
        f"if(lt(t,{a5_s:.2f}),0.26,"
        f"if(lt(t,{a5_s+0.8:.2f}),0.26-0.13*(t-{a5_s:.2f})/0.8,"
        f"if(lt(t,{a6_s-0.6:.2f}),0.13,"
        f"if(lt(t,{a6_s:.2f}),0.13+0.17*(t-{a6_s-0.6:.2f})/0.6,"
        f"if(lt(t,58.6),0.30,0.30*(60.0-t)/1.4))))))"
    )
    fc = (
        # Voice bus: clarity EQ + gentle broadcast compression
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,"
        "highpass=f=85,equalizer=f=3200:t=q:w=1.2:g=2.2,"
        "acompressor=threshold=-16dB:ratio=3:attack=10:release=120:makeup=2dB,"
        "asplit=2[vo][vo_sc];"
        # BGM bus: loop/trim to 60s, dynamic act curve, sidechain duck under voice
        f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{TOTAL_DUR},asetpts=PTS-STARTPTS,"
        f"volume='{bgm_vol_expr}':eval=frame[bgm_dyn];"
        "[bgm_dyn][vo_sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=340[bgm_duck];"
        # Subtle warm softening on SFX bed during consonants using lighter ratio
        "[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.80[sfx];"
        # Sum all 3 buses cleanly
        f"[vo][bgm_duck][sfx]amix=inputs=3:duration=first:normalize=0,atrim=0:{TOTAL_DUR},asetpts=PTS-STARTPTS[mix]"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(VO_WAV),
            "-stream_loop", "-1", "-i", str(bgm_src),
            "-i", str(sfx_wav),
            "-filter_complex", fc,
            "-map", "[mix]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(raw_mix_wav),
        ],
        check=True,
    )

    # Two-pass loudnorm to -14 LUFS integrated, true peak -1.5 dBTP
    p1 = subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_mix_wav),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[\s\S]*?\}", p1.stderr)
    if not m:
        raise RuntimeError(f"Could not parse loudnorm JSON from:\n{p1.stderr[-600:]}")
    stats = json.loads(m.group(0))
    print(f"Loudnorm pass 1: I={stats['input_i']} LUFS, TP={stats['input_tp']} dBTP, LRA={stats['input_lra']}")

    ln2 = (
        f"loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(raw_mix_wav),
            "-af", f"{ln2},aresample=48000",
            "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", str(out_m4a),
        ],
        check=True,
    )
    # Measure final output levels
    vd = subprocess.run(
        ["ffmpeg", "-i", str(out_m4a), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    for line in vd.stderr.splitlines():
        if "mean_volume" in line or "max_volume" in line:
            print("  FINAL", line.strip())
    eb = subprocess.run(
        ["ffmpeg", "-i", str(out_m4a), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    for line in eb.stderr.splitlines()[-10:]:
        if line.strip():
            print("  EBU", line.strip())
    print(f"Master audio saved: {out_m4a} ({out_m4a.stat().st_size:,} bytes)")


def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    tl = json.loads(TL_PATH.read_text(encoding="utf-8"))
    sfx_wav = AUDIO_DIR / "sfx_bus.wav"
    out_m4a = AUDIO_DIR / "master_mix.m4a"
    build_sfx_track(tl, sfx_wav)
    build_master_mix(tl, sfx_wav, out_m4a)


if __name__ == "__main__":
    main()
