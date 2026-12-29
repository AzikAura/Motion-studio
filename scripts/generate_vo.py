#!/usr/bin/env python3
"""Generate natural-speed Uzbek Sardor voiceover (rate=+0%) and synced word timeline."""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent.parent
VO_DIR = ROOT / "assets" / "vo"
SEG_DIR = VO_DIR / "segments"

VOICE = "uz-UZ-SardorNeural"
TOTAL_DURATION = 60.0

# Exact verbatim Uzbek script from user request — zero edits, natural speed (+0%)
SEGMENTS_DEF = [
    ("seg01", "act1", 0.35, "To'xtang!", ["To'xtang!"]),
    ("seg02", "act1", 1.90, "Bu oddiy osh emas.", ["oddiy", "emas."]),
    ("seg03", "act2", 5.45, "Bu — besh xil osh, bitta laganda!", ["besh", "xil", "osh,", "bitta", "laganda!"]),
    ("seg04", "w1", 12.15, "Birinchi olam: to'y oshi — bayram ta'mi.", ["Birinchi", "to'y", "oshi", "bayram", "ta'mi."]),
    ("seg05", "w2", 16.15, "Ikkinchi: choyxona oshi — do'stlar davrasi.", ["Ikkinchi:", "choyxona", "oshi", "do'stlar"]),
    ("seg06", "w3", 20.15, "Uchinchi: Samarqand oshi — qatlam-qatlam go'zallik.", ["Uchinchi:", "Samarqand", "qatlam-qatlam"]),
    ("seg07", "w4", 24.15, "To'rtinchi: Farg'ona oshi — devzira guruchining xushbo'yligi.", ["To'rtinchi:", "Farg'ona", "devzira"]),
    ("seg08", "w5", 28.15, "Beshinchi: Kamolonning o'z imzosi!", ["Beshinchi:", "Kamolonning", "imzosi!"]),
    ("seg09", "act4", 32.50, "Har bir lagan — olovda pishgan,", ["lagan", "olovda", "pishgan,"]),
    ("seg10", "act4", 36.85, "yurakdan tortilgan.", ["yurakdan", "tortilgan."]),
    ("seg11", "act5", 42.20, "Chunki osh — bu shunchaki taom emas.", ["osh", "shunchaki", "taom", "emas."]),
    ("seg12", "act5", 46.20, "Osh — bu mehr.", ["Osh", "mehr."]),
    ("seg13", "act5", 48.60, "Osh — bu tarix.", ["Osh", "tarix."]),
    ("seg14", "act6", 51.80, "Osh birlashtiradi!", ["Osh", "birlashtiradi!"]),
    ("seg15", "act6", 53.80, "KAMOLON OSH. Besh xil osh — bir laganda.", ["KAMOLON", "OSH.", "Besh", "laganda."]),
    ("seg16", "act6", 56.80, "Siz qaysi olam tarafdasiz? Izohda yozing!", ["qaysi", "olam", "Izohda", "yozing!"]),
]


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def trim_silence(src: Path, dst: Path) -> float:
    """Trim leading and trailing silence ONLY — zero tempo/speed modification."""
    af = (
        "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03:detection=peak,"
        "areverse,"
        "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05:detection=peak,"
        "areverse"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(src),
            "-af", af, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(dst),
        ],
        check=True,
    )
    return probe_duration(dst)


def word_weight(token: str) -> float:
    # Ignore standalone em-dash for duration weight while keeping it displayable
    stripped = re.sub(r"[^A-Za-z0-9'`‘’ʻʼoOgG]", "", token)
    if not stripped:
        return 0.45  # natural pause beat for em-dash
    vowels = len(re.findall(r"[aeiouyAEIOUY]", stripped))
    w = max(1.0, len(stripped) * 0.55 + vowels * 0.85)
    if token.endswith((",", ":")):
        w += 1.6
    elif token.endswith((".", "!", "?")):
        w += 1.2
    return w


def build_proportional_words(text: str, start: float, dur: float, seg_id: str, scene: str, emph_set: set[str]) -> list[dict]:
    tokens = text.split()
    # Attach standalone em-dash visually to preceding word or render inline cleanly
    weights = [word_weight(tok) for tok in tokens]
    total_w = sum(weights)
    cursor = start
    words = []
    for tok, wt in zip(tokens, weights):
        wd = dur * (wt / total_w)
        # Keep displayable punctuation; ignore standalone '—' for emphasis pill
        clean_cmp = tok.lower()
        is_emph = tok in emph_set or clean_cmp.strip(",.?!:") in {e.lower().strip(",.?!:") for e in emph_set}
        if tok == "—":
            is_emph = False
        words.append({
            "word": tok,
            "start": round(cursor, 3),
            "end": round(cursor + wd, 3),
            "segId": seg_id,
            "scene": scene,
            "emphasis": bool(is_emph),
            "isDash": tok == "—",
        })
        cursor += wd
    return words


async def synth_segment(seg_id: str, text: str) -> tuple[Path, list[dict]]:
    raw_mp3 = SEG_DIR / f"{seg_id}_raw.mp3"
    trim_wav = SEG_DIR / f"{seg_id}.wav"
    comm = edge_tts.Communicate(text, VOICE, rate="+0%", boundary="WordBoundary")
    boundaries = []
    audio_bytes = bytearray()
    async for chunk in comm.stream():
        if chunk["type"] == "audio":
            audio_bytes.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            boundaries.append({
                "text": chunk["text"],
                "offset": chunk["offset"] / 10_000_000.0,
                "duration": chunk["duration"] / 10_000_000.0,
            })
    if not audio_bytes:
        raise RuntimeError(f"edge-tts returned empty audio for {seg_id}: {text}")
    raw_mp3.write_bytes(audio_bytes)
    dur = trim_silence(raw_mp3, trim_wav)
    return trim_wav, boundaries, dur


async def main() -> None:
    SEG_DIR.mkdir(parents=True, exist_ok=True)
    raw_results = []
    print(f"Synthesizing {len(SEGMENTS_DEF)} segments with {VOICE} at rate=+0%...")

    for seg_id, scene, target, text, emph in SEGMENTS_DEF:
        wav_path, boundaries, dur = await synth_segment(seg_id, text)
        print(f"  {seg_id} [{scene}] target={target:5.2f}s dur={dur:4.2f}s wb={len(boundaries)} | {text}")
        raw_results.append({
            "id": seg_id,
            "scene": scene,
            "target": target,
            "text": text,
            "emph": emph,
            "wav": str(wav_path),
            "dur": dur,
            "boundaries": boundaries,
        })

    # Compute exact non-overlapping natural-speed schedule honoring the 6-act structure
    by_id = {r["id"]: r for r in raw_results}
    gap = 0.20

    def place(seg_id: str, t_start: float) -> tuple[float, float]:
        r = by_id[seg_id]
        r["start"] = round(t_start, 3)
        r["end"] = round(t_start + r["dur"], 3)
        return r["start"], r["end"]

    # Act 1: 0-5s
    _, s01_e = place("seg01", 0.35)
    _, s02_e = place("seg02", max(1.85, s01_e + 0.38))
    act1_end = max(5.0, min(5.4, s02_e + 0.35))

    # Act 2: 5-12s
    s03_s, s03_e = place("seg03", max(act1_end + 0.35, 5.55))
    act2_end = max(12.0, s03_e + 0.55)

    # Act 3: 5 worlds (nominal 12-32s; widen individual world slots naturally if clip > 3.7s!)
    w_ids = ["seg04", "seg05", "seg06", "seg07", "seg08"]
    lead_in = 0.28
    tail_pad = 0.28
    min_slots = [max(3.6, by_id[wid]["dur"] + lead_in + tail_pad) for wid in w_ids]
    # Keep total Act 3 close to 20s if possible
    total_min = sum(min_slots)
    if total_min < 20.0:
        extra = (20.0 - total_min) / 5.0
        slots = [s + extra for s in min_slots]
    else:
        slots = min_slots

    world_windows = []
    cur = act2_end
    for idx, (wid, sl) in enumerate(zip(w_ids, slots), start=1):
        w_start = round(cur, 3)
        w_end = round(cur + sl, 3)
        # Center the VO comfortably with quick lead-in after flip/ding
        place(wid, w_start + lead_in)
        world_windows.append({
            "num": idx,
            "id": f"w{idx}",
            "segId": wid,
            "start": w_start,
            "end": w_end,
            "voStart": by_id[wid]["start"],
            "voEnd": by_id[wid]["end"],
        })
        cur = w_end
    act3_end = round(cur, 3)

    # Act 4: ~32-42s (at least 9.0s or act3_end..42.0 if room)
    act4_start = act3_end
    act4_end = max(42.0, act4_start + by_id["seg09"]["dur"] + by_id["seg10"]["dur"] + 2.2)
    act4_span = act4_end - act4_start
    s09_s = act4_start + 0.55
    _, s09_e = place("seg09", s09_s)
    s10_s = max(s09_e + 0.85, act4_start + act4_span * 0.52)
    _, s10_e = place("seg10", s10_s)
    act4_end = max(act4_end, s10_e + 0.65)

    # Act 6 budget first so seg14-seg16 NEVER run past 59.55s!
    act6_min_needed = round(by_id["seg14"]["dur"] + by_id["seg15"]["dur"] + by_id["seg16"]["dur"] + 0.16 + 0.24 + 0.24 + 0.45, 3)
    act6_target_start = round(min(52.0, TOTAL_DURATION - act6_min_needed), 3)

    # Act 5: Emotional (~42-51.4s)
    act5_start = round(act4_end, 3)
    act5_end = round(min(act6_target_start, max(act5_start + 8.0, act6_target_start)), 3)

    # Place seg11, seg12, seg13 inside Act 5 with emotional breathing pauses
    em_voice_sum = by_id["seg11"]["dur"] + by_id["seg12"]["dur"] + by_id["seg13"]["dur"]
    em_avail = act5_end - act5_start
    em_gap = max(0.30, min(1.15, (em_avail - em_voice_sum - 0.55) / 2.6))
    cur = act5_start + 0.25
    _, s11_e = place("seg11", cur)
    _, s12_e = place("seg12", s11_e + em_gap)
    _, s13_e = place("seg13", s12_e + em_gap)
    act5_end = round(max(act5_end, s13_e + 0.30), 3)

    if act5_end + act6_min_needed > TOTAL_DURATION + 0.05:
        overflow = (act5_end + act6_min_needed) - TOTAL_DURATION
        raise RuntimeError(
            f"Natural-speed Sardor VO exceeds 60s by {overflow:.2f}s! "
            f"Total speech={sum(r['dur'] for r in raw_results):.2f}s"
        )

    act6_start = act5_end
    cur = act6_start + 0.16
    _, s14_e = place("seg14", cur)
    _, s15_e = place("seg15", s14_e + 0.24)
    _, s16_e = place("seg16", s15_e + 0.24)
    print(f"FINAL CHECK: s16 ends at {s16_e:.2f}s / {TOTAL_DURATION:.2f}s")

    # Assemble word-level timings
    all_words = []
    wb_used = 0
    prop_used = 0
    for r in raw_results:
        b = r["boundaries"]
        tokens = r["text"].split()
        # Use exact edge-tts word boundaries if count matches word tokens meaningfully
        non_dash = [t for t in tokens if t != "—"]
        if len(b) >= max(1, len(non_dash) - 1) and len(b) > 0:
            # Map raw boundary timings shifted by trimming offset (approximate via proportional scale to trimmed dur)
            b_start = b[0]["offset"]
            b_end = b[-1]["offset"] + b[-1]["duration"]
            span = max(0.05, b_end - b_start)
            # Build proportional fallback if token count mismatch, else direct normalized boundary mapping
            if len(b) == len(non_dash):
                bi = 0
                emph_l = {e.lower().strip(",.?!:") for e in r["emph"]}
                for tok in tokens:
                    if tok == "—":
                        continue
                    ws = r["start"] + ((b[bi]["offset"] - b_start) / span) * r["dur"]
                    wd = (b[bi]["duration"] / span) * r["dur"]
                    all_words.append({
                        "word": tok,
                        "start": round(ws, 3),
                        "end": round(max(ws + 0.08, ws + wd), 3),
                        "segId": r["id"],
                        "scene": r["scene"],
                        "emphasis": tok.lower().strip(",.?!:") in emph_l,
                        "isDash": False,
                    })
                    bi += 1
                wb_used += 1
                continue
        all_words.extend(
            build_proportional_words(r["text"], r["start"], r["dur"], r["id"], r["scene"], set(r["emph"]))
        )
        prop_used += 1

    print(f"Word timing source: WordBoundary={wb_used} segs, Proportional={prop_used} segs")

    # Verify zero overlap between consecutive segments
    for a, b in zip(raw_results, raw_results[1:]):
        if a["end"] > b["start"]:
            raise RuntimeError(f"Overlap between {a['id']} ({a['end']}) and {b['id']} ({b['start']})")

    # Build exact 60.000s voice_master.wav using ffmpeg adelay + amix (normalize=0)
    inputs = []
    filters = []
    mix_labels = []
    # Base silent bed of exact 60s
    inputs.extend(["-f", "lavfi", "-t", str(TOTAL_DURATION), "-i", "anullsrc=r=48000:cl=stereo"])
    mix_labels.append("[0:a]")
    for i, r in enumerate(raw_results, start=1):
        inputs.extend(["-i", r["wav"]])
        ms = int(round(r["start"] * 1000))
        filters.append(f"[{i}:a]adelay={ms}|{ms}[v{i}]")
        mix_labels.append(f"[v{i}]")
    filters.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
        f"atrim=0:{TOTAL_DURATION},asetpts=PTS-STARTPTS[out]"
    )
    voice_master = VO_DIR / "voice_master.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", *inputs,
            "-filter_complex", ";".join(filters),
            "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(voice_master),
        ],
        check=True,
    )
    vm_dur = probe_duration(voice_master)
    print(f"Voice master saved: {voice_master} ({vm_dur:.3f}s)")

    # Clean JSON timeline manifest
    scenes = {
        "act1": {"start": 0.0, "end": round(act1_end, 3)},
        "act2": {"start": round(act1_end, 3), "end": round(act2_end, 3)},
        "act3": {"start": round(act2_end, 3), "end": round(act3_end, 3), "worlds": world_windows},
        "act4": {"start": round(act4_start, 3), "end": round(act4_end, 3)},
        "act5": {"start": round(act5_start, 3), "end": round(act5_end, 3)},
        "act6": {"start": round(act6_start, 3), "end": TOTAL_DURATION},
    }
    timeline = {
        "duration": TOTAL_DURATION,
        "voice": VOICE,
        "rate": "+0%",
        "totalSpeechSeconds": round(sum(r["dur"] for r in raw_results), 3),
        "timingMethod": f"wb={wb_used},prop={prop_used}",
        "scenes": scenes,
        "segments": [
            {
                "id": r["id"],
                "scene": r["scene"],
                "text": r["text"],
                "start": r["start"],
                "end": r["end"],
                "duration": round(r["dur"], 3),
            }
            for r in raw_results
        ],
        "words": [w for w in all_words if not w.get("isDash")],
    }
    tl_path = VO_DIR / "timeline.json"
    tl_path.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Timeline saved: {tl_path}")
    print("\n--- ACT WINDOWS ---")
    for k, v in scenes.items():
        print(f"  {k}: {v['start']:.2f}s -> {v['end']:.2f}s ({v['end']-v['start']:.2f}s)")
    print("--- WORLDS ---")
    for w in world_windows:
        print(f"  {w['id']}: {w['start']:.2f}s -> {w['end']:.2f}s (VO {w['voStart']:.2f}-{w['voEnd']:.2f}s)")


if __name__ == "__main__":
    asyncio.run(main())
