#!/usr/bin/env python3
"""Capture 16 keyframe stills + 3 full-res detail stills from the HTML composition."""
from __future__ import annotations

import functools
import http.server
import socketserver
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "output"
HTML_REL = "/output/kamolon-osh-besh-olam.html"

KEYFRAMES = [
    ("0.60s", 0.60),
    ("2.40s", 2.40),
    ("6.20s", 6.20),
    ("9.50s", 9.50),
    ("13.20s", 13.20),
    ("17.40s", 17.40),
    ("21.40s", 21.40),
    ("25.40s", 25.40),
    ("29.40s", 29.40),
    ("33.50s", 33.50),
    ("36.80s", 36.80),
    ("40.00s", 40.00),
    ("44.50s", 44.50),
    ("49.00s", 49.00),
    ("53.00s", 53.00),
    ("57.50s", 57.50),
]

FULL_STILLS = [
    ("still_17_4_behind.png", 17.40),
    ("still_25_4_front.png", 25.40),
    ("still_57_5_final.png", 57.50),
]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002
        pass


def start_server(directory: Path):
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def main() -> None:
    import json
    import sys

    tl_path = ROOT / "assets" / "vo" / "timeline.json"
    times = KEYFRAMES
    full_stills = FULL_STILLS
    if tl_path.exists():
        tl = json.loads(tl_path.read_text(encoding="utf-8"))
        sc = tl["scenes"]
        ws = sc["act3"]["worlds"]
        a1, a2, a4, a5, a6 = sc["act1"], sc["act2"], sc["act4"], sc["act5"], sc["act6"]
        mid = lambda a, b, f=0.5: round(a + (b - a) * f, 2)
        times = [
            ("Act1 HOOK", round(a1["start"] + 0.55, 2)),
            ("Act1 oddiy", mid(a1["start"], a1["end"], 0.62)),
            ("Act2 3D-In", round(a2["start"] + 1.2, 2)),
            ("Act2 5-Xil", mid(a2["start"], a2["end"], 0.68)),
            ("W1 Toy", round(ws[0]["start"] + 1.5, 2)),
            ("W2 Choyxona", round(ws[1]["start"] + 1.6, 2)),
            ("W3 Samarq", round(ws[2]["start"] + 1.6, 2)),
            ("W4 Fargona", round(ws[3]["start"] + 1.6, 2)),
            ("W5 Kamolon", round(ws[4]["start"] + 1.6, 2)),
            ("Act4 Red", round(a4["start"] + 1.2, 2)),
            ("Act4 Gold", mid(a4["start"], a4["end"], 0.50)),
            ("Act4 Cream", mid(a4["start"], a4["end"], 0.84)),
            ("Act5 Emot1", round(a5["start"] + 1.4, 2)),
            ("Act5 Mehr", round(a5["start"] + 4.1, 2)),
            ("Act6 Burst", round(a6["start"] + 0.9, 2)),
            ("Act6 Final", round(min(58.4, a6["start"] + 5.2), 2)),
        ]
        full_stills = [
            ("still_w2_behind.png", round(ws[1]["start"] + 1.6, 2)),
            ("still_w4_front.png", round(ws[3]["start"] + 1.6, 2)),
            ("still_final.png", round(min(58.4, a6["start"] + 5.2), 2)),
        ]

    if len(sys.argv) > 1 and sys.argv[1] == "--extra":
        # optional quick extra stamps
        times = [(f"t={float(x):.2f}", float(x)) for x in sys.argv[2:]]

    httpd, port = start_server(ROOT)
    url = f"http://127.0.0.1:{port}{HTML_REL}?capture=1"

    snap_dir = ROOT / ".tmp_snaps"
    snap_dir.mkdir(exist_ok=True)
    captured = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu-sandbox",
                    "--ignore-gpu-blocklist",
                    "--use-gl=angle",
                    "--use-angle=swiftshader-webgl",
                    "--enable-webgl",
                ],
            )
            page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page.goto(url, wait_until="networkidle", timeout=45000)
            # Ensure fonts & images are completely loaded
            fonts_info = page.evaluate("""async () => {
                await document.fonts.ready;
                return [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + ':' + f.weight);
            }""")
            print("Loaded fonts:", sorted(set(fonts_info)))
            page.wait_for_timeout(300)

            for idx, (label, t) in enumerate(times):
                page.evaluate(f"window.seekTo({t})")
                page.wait_for_timeout(35)
                out_p = snap_dir / f"kf_{idx:02d}.png"
                page.screenshot(path=str(out_p), type="png")
                captured.append((f"{label} ({t:.1f}s)", out_p))

            if "--extra" not in sys.argv:
                for fname, t in full_stills:
                    page.evaluate(f"window.seekTo({t})")
                    page.wait_for_timeout(35)
                    out_p = OUT_DIR / fname
                    page.screenshot(path=str(out_p), type="png")
                    print(f"Saved full still: {out_p} @ {t:.2f}s")

            browser.close()
    finally:
        httpd.shutdown()

    # Tile 4x4 contact sheet
    cols = 4
    rows = (len(captured) + cols - 1) // cols
    tw, th = 270, 480
    sheet = Image.new("RGB", (cols * tw, rows * th), (12, 2, 4))
    draw = ImageDraw.Draw(sheet)
    for i, (lbl, pth) in enumerate(captured):
        r, c = divmod(i, cols)
        im = Image.open(pth).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (c * tw, r * th))
        draw.rectangle([c * tw, r * th, c * tw + tw, r * th + 24], fill=(0, 0, 0))
        draw.text((c * tw + 6, r * th + 6), lbl, fill=(255, 220, 140))

    sheet_path = OUT_DIR / "preview_sheet.jpg"
    sheet.save(sheet_path, "JPEG", quality=90)
    print(f"Saved contact sheet: {sheet_path} ({sheet.size})")


if __name__ == "__main__":
    main()
