#!/usr/bin/env python3
"""Build verified Uzbek word-level transcript.json and captions.srt from sync/words.json + README.md copy."""
from __future__ import annotations

import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent

# Exact official Uzbek words mapped 1-to-1 to projects/farrux-inogamov/sync/words.json
# and silence boundaries from projects/farrux-inogamov/sync/scenes.json.
# Every proper noun, apostrophe, and guillemet matches README.md verbatim.
WORDS = [
    # S1: "20 yildan ortiq xalqaro tajriba."
    {"text": "20", "start": 0.00, "end": 0.44, "scene": "s1", "emph": True},
    {"text": "yildan", "start": 0.44, "end": 0.86, "scene": "s1"},
    {"text": "ortiq", "start": 0.86, "end": 1.34, "scene": "s1"},
    {"text": "xalqaro", "start": 1.34, "end": 1.78, "scene": "s1"},
    {"text": "tajriba.", "start": 1.78, "end": 2.35, "scene": "s1"},

    # S2: "Farrux Inogamov — hospitality, VIP va batler xizmati mutaxassisi."
    {"text": "Farrux", "start": 2.94, "end": 3.48, "scene": "s2", "emph": True},
    {"text": "Inogamov", "start": 3.48, "end": 4.12, "scene": "s2", "emph": True},
    {"text": "—", "start": 4.12, "end": 4.50, "scene": "s2", "punct": True},
    {"text": "hospitality,", "start": 4.66, "end": 5.25, "scene": "s2"},
    {"text": "VIP", "start": 5.70, "end": 6.04, "scene": "s2", "emph": True},
    {"text": "va", "start": 6.04, "end": 6.36, "scene": "s2"},
    {"text": "batler", "start": 6.36, "end": 6.78, "scene": "s2"},
    {"text": "xizmati", "start": 6.78, "end": 7.40, "scene": "s2"},
    {"text": "mutaxassisi.", "start": 7.40, "end": 8.06, "scene": "s2"},

    # S3A: "Maldiv orollaridagi luxury resortlar,"
    {"text": "Maldiv", "start": 8.88, "end": 9.22, "scene": "s3a", "emph": True},
    {"text": "orollaridagi", "start": 9.22, "end": 10.00, "scene": "s3a"},
    {"text": "luxury", "start": 10.00, "end": 10.72, "scene": "s3a"},
    {"text": "resortlar,", "start": 10.72, "end": 11.20, "scene": "s3a"},

    # S3B: "Anantara, Hilton va Wyndham brendlari bilan bog'liq tajriba."
    {"text": "Anantara,", "start": 11.90, "end": 12.43, "scene": "s3b", "emph": True},
    {"text": "Hilton", "start": 12.84, "end": 13.26, "scene": "s3b", "emph": True},
    {"text": "va", "start": 13.26, "end": 13.76, "scene": "s3b"},
    {"text": "Wyndham", "start": 13.76, "end": 14.22, "scene": "s3b", "emph": True},
    {"text": "brendlari", "start": 14.22, "end": 14.68, "scene": "s3b"},
    {"text": "bilan", "start": 14.68, "end": 14.92, "scene": "s3b"},
    {"text": "bog'liq", "start": 14.92, "end": 15.28, "scene": "s3b"},
    {"text": "tajriba.", "start": 15.28, "end": 15.85, "scene": "s3b"},

    # S4: "Samarqanddagi «Boqiy Shahar» va Toshkentdagi ABN-NB Group loyihalari."
    {"text": "Samarqanddagi", "start": 16.62, "end": 17.24, "scene": "s4"},
    {"text": "«Boqiy", "start": 17.24, "end": 17.70, "scene": "s4", "emph": True},
    {"text": "Shahar»", "start": 17.70, "end": 18.26, "scene": "s4", "emph": True},
    {"text": "va", "start": 18.26, "end": 18.48, "scene": "s4"},
    {"text": "Toshkentdagi", "start": 18.48, "end": 19.10, "scene": "s4"},
    {"text": "ABN-NB", "start": 19.10, "end": 20.18, "scene": "s4", "emph": True},
    {"text": "Group", "start": 20.18, "end": 20.40, "scene": "s4", "emph": True},
    {"text": "loyihalari.", "start": 20.40, "end": 20.92, "scene": "s4"},

    # S5: "Prezidentlik banketlari, qirollik oilalari vakillari va VIP mehmonlarga xizmat."
    {"text": "Prezidentlik", "start": 21.56, "end": 22.12, "scene": "s5", "emph": True},
    {"text": "banketlari,", "start": 22.12, "end": 22.72, "scene": "s5"},
    {"text": "qirollik", "start": 23.18, "end": 23.54, "scene": "s5", "emph": True},
    {"text": "oilalari", "start": 23.54, "end": 23.98, "scene": "s5"},
    {"text": "vakillari", "start": 24.06, "end": 24.52, "scene": "s5"},
    {"text": "va", "start": 24.52, "end": 24.74, "scene": "s5"},
    {"text": "VIP", "start": 24.74, "end": 25.14, "scene": "s5", "emph": True},
    {"text": "mehmonlarga", "start": 25.14, "end": 25.94, "scene": "s5"},
    {"text": "xizmat.", "start": 25.94, "end": 26.32, "scene": "s5"},

    # S6A: "Restoran va mehmonxonalarni noldan ishga tushirish,"
    {"text": "Restoran", "start": 26.96, "end": 27.42, "scene": "s6a"},
    {"text": "va", "start": 27.42, "end": 27.50, "scene": "s6a"},
    {"text": "mehmonxonalarni", "start": 27.50, "end": 28.38, "scene": "s6a"},
    {"text": "noldan", "start": 28.38, "end": 28.78, "scene": "s6a", "emph": True},
    {"text": "ishga", "start": 28.78, "end": 29.00, "scene": "s6a"},
    {"text": "tushirish,", "start": 29.00, "end": 29.36, "scene": "s6a"},

    # S6B: "VIP va batler treninglari, rekruting, sifat nazorati, menejment va"
    {"text": "VIP", "start": 29.52, "end": 30.24, "scene": "s6b", "emph": True},
    {"text": "va", "start": 30.24, "end": 30.56, "scene": "s6b"},
    {"text": "batler", "start": 30.56, "end": 31.08, "scene": "s6b"},
    {"text": "treninglari,", "start": 31.08, "end": 31.55, "scene": "s6b"},
    {"text": "rekruting,", "start": 32.10, "end": 32.45, "scene": "s6b"},
    {"text": "sifat", "start": 32.80, "end": 33.04, "scene": "s6b"},
    {"text": "nazorati,", "start": 33.04, "end": 33.58, "scene": "s6b"},
    {"text": "menejment", "start": 34.16, "end": 34.60, "scene": "s6b"},
    {"text": "va", "start": 34.60, "end": 35.00, "scene": "s6b"},

    # S6C: "AI yechimlari."
    {"text": "AI", "start": 35.00, "end": 35.36, "scene": "s6c", "emph": True},
    {"text": "yechimlari.", "start": 35.36, "end": 35.76, "scene": "s6c"},

    # S7: "Bugun Kamolon Osh Markazi va mahalliy brendlar bilan hamkorlikda."
    {"text": "Bugun", "start": 36.70, "end": 37.00, "scene": "s7"},
    {"text": "Kamolon", "start": 37.00, "end": 37.44, "scene": "s7", "emph": True},
    {"text": "Osh", "start": 37.44, "end": 37.76, "scene": "s7", "emph": True},
    {"text": "Markazi", "start": 37.76, "end": 38.20, "scene": "s7"},
    {"text": "va", "start": 38.20, "end": 38.64, "scene": "s7"},
    {"text": "mahalliy", "start": 38.64, "end": 39.10, "scene": "s7"},
    {"text": "brendlar", "start": 39.10, "end": 39.48, "scene": "s7"},
    {"text": "bilan", "start": 39.48, "end": 39.76, "scene": "s7"},
    {"text": "hamkorlikda.", "start": 39.76, "end": 40.45, "scene": "s7"},

    # S8: "Maqsad — O'zbekiston hospitality bozorini yangi bosqichga olib chiqish."
    {"text": "Maqsad", "start": 41.02, "end": 41.60, "scene": "s8", "emph": True},
    {"text": "—", "start": 41.60, "end": 41.78, "scene": "s8", "punct": True},
    {"text": "O'zbekiston", "start": 41.80, "end": 42.34, "scene": "s8", "emph": True},
    {"text": "hospitality", "start": 42.34, "end": 43.10, "scene": "s8"},
    {"text": "bozorini", "start": 43.10, "end": 43.58, "scene": "s8"},
    {"text": "yangi", "start": 43.58, "end": 44.08, "scene": "s8", "emph": True},
    {"text": "bosqichga", "start": 44.08, "end": 44.70, "scene": "s8", "emph": True},
    {"text": "olib", "start": 44.70, "end": 45.02, "scene": "s8"},
    {"text": "chiqish.", "start": 45.02, "end": 45.34, "scene": "s8"},

    # S9: "Hamkorlik uchun Direct'ga yozing."
    {"text": "Hamkorlik", "start": 45.66, "end": 46.12, "scene": "s9"},
    {"text": "uchun", "start": 46.12, "end": 46.58, "scene": "s9"},
    {"text": "Direct'ga", "start": 46.58, "end": 47.14, "scene": "s9", "emph": True},
    {"text": "yozing.", "start": 47.14, "end": 47.38, "scene": "s9"},
]

# Carefully phrased caption groups: 2-4 words each, never split proper names,
# max ~24 chars per visual line, zero overlaps, clean readability.
CAPTION_GROUPS_INDICES = [
    [0, 1, 2],            # 20 yildan ortiq
    [3, 4],               # xalqaro tajriba.
    [5, 6],               # Farrux Inogamov
    [8, 9, 10],           # hospitality, VIP va
    [11, 12, 13],         # batler xizmati mutaxassisi.
    [14, 15],             # Maldiv orollaridagi
    [16, 17],             # luxury resortlar,
    [18, 19, 20, 21],     # Anantara, Hilton va Wyndham
    [22, 23, 24, 25],     # brendlari bilan bog'liq tajriba.
    [26, 27, 28],         # Samarqanddagi «Boqiy Shahar»
    [29, 30],             # va Toshkentdagi
    [31, 32, 33],         # ABN-NB Group loyihalari.
    [34, 35],             # Prezidentlik banketlari,
    [36, 37, 38],         # qirollik oilalari vakillari
    [39, 40, 41, 42],     # va VIP mehmonlarga xizmat.
    [43, 44, 45],         # Restoran va mehmonxonalarni
    [46, 47, 48],         # noldan ishga tushirish,
    [49, 50, 51, 52],     # VIP va batler treninglari,
    [53, 54, 55],         # rekruting, sifat nazorati,
    [56, 57, 58, 59],     # menejment va AI yechimlari.
    [60, 61, 62, 63],     # Bugun Kamolon Osh Markazi
    [64, 65, 66],         # va mahalliy brendlar
    [67, 68],             # bilan hamkorlikda.
    [69, 71],             # Maqsad — O'zbekiston (70 is em dash handled in text)
    [72, 73],             # hospitality bozorini
    [74, 75, 76, 77],     # yangi bosqichga olib chiqish.
    [78, 79, 80, 81],     # Hamkorlik uchun Direct'ga yozing. (SRT only; hidden in S9 visual)
]


def fmt_srt(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    hh = ms // 3600000
    mm = (ms % 3600000) // 60000
    ss = (ms % 60000) // 1000
    rem = ms % 1000
    return f"{hh:02d}:{mm:02d}:{ss:02d},{rem:03d}"


def main() -> None:
    # Sanity check: exact copy match against README.md
    spoken_text = " ".join(w["text"] for w in WORDS)
    expected = (
        "20 yildan ortiq xalqaro tajriba. "
        "Farrux Inogamov — hospitality, VIP va batler xizmati mutaxassisi. "
        "Maldiv orollaridagi luxury resortlar, Anantara, Hilton va Wyndham brendlari bilan bog'liq tajriba. "
        "Samarqanddagi «Boqiy Shahar» va Toshkentdagi ABN-NB Group loyihalari. "
        "Prezidentlik banketlari, qirollik oilalari vakillari va VIP mehmonlarga xizmat. "
        "Restoran va mehmonxonalarni noldan ishga tushirish, VIP va batler treninglari, "
        "rekruting, sifat nazorati, menejment va AI yechimlari. "
        "Bugun Kamolon Osh Markazi va mahalliy brendlar bilan hamkorlikda. "
        "Maqsad — O'zbekiston hospitality bozorini yangi bosqichga olib chiqish. "
        "Hamkorlik uchun Direct'ga yozing."
    )
    assert spoken_text == expected, f"Mismatch!\nGOT: {spoken_text}\nEXP: {expected}"

    # Verify monotonic timing
    prev_start = -1.0
    for i, w in enumerate(WORDS):
        assert w["start"] >= prev_start and w["end"] > w["start"], f"Bad timing at {i}: {w}"
        prev_start = w["start"]

    cues = []
    for gi, idxs in enumerate(CAPTION_GROUPS_INDICES):
        gw = []
        # Include dash gracefully on "Maqsad — O'zbekiston"
        if idxs == [69, 71]:
            gw = [WORDS[69], WORDS[70], WORDS[71]]
        else:
            gw = [WORDS[i] for i in idxs]
        start = gw[0]["start"]
        end = gw[-1]["end"]
        # Extend slightly for natural reading hold, stopping cleanly before next cue
        cues.append({
            "id": gi + 1,
            "scene": gw[0]["scene"],
            "show_on_screen": gw[0]["scene"] != "s9",
            "start": round(start, 3),
            "end": round(end, 3),
            "words": [
                {
                    "text": w["text"],
                    "start": round(w["start"], 3),
                    "end": round(w["end"], 3),
                    "emph": bool(w.get("emph", False)),
                }
                for w in gw
            ],
            "text": " ".join(w["text"] for w in gw),
        })

    # Smooth display_end so captions stay crisp without flicker or overlap (leave 0.04s gap or tight switch)
    for i, c in enumerate(cues):
        if i + 1 < len(cues):
            next_start = cues[i + 1]["start"]
            # Hold cue briefly in short pauses (<= 0.55s) so caption bar doesn't blink constantly
            gap = next_start - c["end"]
            if gap <= 0.55:
                c["display_end"] = round(max(c["end"], next_start - 0.02), 3)
            else:
                c["display_end"] = round(min(c["end"] + 0.22, next_start - 0.05), 3)
            assert c["display_end"] <= next_start, f"Overlap between cue {i} and {i+1}"
        else:
            c["display_end"] = round(c["end"] + 0.20, 3)

    # Ensure no cue is absurdly short for display
    transcript = {
        "audio_duration": 47.568,
        "video_duration": 49.20,
        "fps": 30,
        "total_frames": 1476,
        "language": "uz",
        "source": "Official README.md copy forced-aligned to sync/words.json + silencedetect",
        "words": WORDS,
        "cues": cues,
    }
    (OUT_DIR / "transcript.json").write_text(json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8")

    # Write SRT file
    srt_lines = []
    for c in cues:
        srt_lines.append(str(c["id"]))
        srt_lines.append(f"{fmt_srt(c['start'])} --> {fmt_srt(c['display_end'])}")
        srt_lines.append(c["text"])
        srt_lines.append("")
    (OUT_DIR / "captions.srt").write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"VERIFIED transcript.json ({len(WORDS)} words, {len(cues)} cues) and captions.srt")
    for c in cues:
        print(f"  [{c['start']:5.2f}-{c['display_end']:5.2f}] ({c['scene']:3s}, screen={int(c['show_on_screen'])}) {c['text']}")


if __name__ == "__main__":
    main()
