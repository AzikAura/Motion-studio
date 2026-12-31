#!/usr/bin/env python3
"""Deterministic 30fps Playwright renderer for Farrux Inogamov Reels Factory.

Modes:
  --preview-frames : captures cover.png + 8 key timestamps + precheck_sheet.jpg (~3s)
  --full           : renders 1476 frames using 4 parallel Chrome workers -> lossless MKV segments
                     -> single master H.264 CRF 17 preset slow encode muxed with master_mix.wav
"""
from __future__ import annotations

import argparse
import functools
import http.server
import multiprocessing as mp
import os
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

FACTORY_DIR = Path(__file__).resolve().parent
REPO_ROOT = FACTORY_DIR.parent.parent.parent
TMP_DIR = Path("/tmp/farrux_factory")
MASTER_WAV = TMP_DIR / "master_mix.wav"
OUT_MP4 = REPO_ROOT / "output" / "farrux-factory.mp4"
COVER_PNG = FACTORY_DIR / "cover.png"

CHROME_PATH = "/usr/bin/google-chrome"
CHROME_ARGS = [
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu-sandbox",
    "--font-render-hinting=none",
    "--force-color-profile=srgb",
    "--autoplay-policy=no-user-gesture-required",
]

FPS = 30
DURATION = 49.20
TOTAL_FRAMES = int(round(DURATION * FPS))  # 1476


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        pass


def start_server(directory: Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(directory))
    server = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server, port


def wait_ready(page) -> None:
    page.wait_for_function("() => window.__READY === true", timeout=20000)
    page.evaluate(
        """async () => {
            await document.fonts.ready;
            const imgs = Array.from(document.images);
            await Promise.all(imgs.map(im => im.complete ? Promise.resolve() : new Promise((res, rej) => {
                im.addEventListener('load', res, { once: true });
                im.addEventListener('error', () => rej(new Error('Image failed: ' + im.src)), { once: true });
            })));
        }"""
    )


def render_preview(port: int) -> None:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    timestamps = [0.6, 3.8, 6.8, 13.8, 19.6, 28.6, 38.2, 47.6]
    # Also include 35.2s AI frame right inside check? Let's keep 8 planned timestamps + print fonts loaded
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_PATH, args=CHROME_ARGS, headless=True)
        context = browser.new_context(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page = context.new_page()

        # 1. Cover
        page.goto(f"http://127.0.0.1:{port}/index.html?cover=1", wait_until="load")
        wait_ready(page)
        loaded_fonts = page.evaluate("() => Array.from(document.fonts).filter(f => f.status === 'loaded').map(f => f.family + ':' + f.weight)")
        print("Loaded fonts:", sorted(set(loaded_fonts)))
        page.screenshot(path=str(COVER_PNG), type="png")
        print(f"Saved cover: {COVER_PNG}")

        # 2. Key timestamps
        page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
        wait_ready(page)
        imgs = []
        for ts in timestamps:
            page.evaluate(f"() => window.seekTo({ts})")
            fp = TMP_DIR / f"pre_{ts:.1f}.png"
            page.screenshot(path=str(fp), type="png")
            imgs.append((ts, Image.open(fp).convert("RGB")))
        browser.close()

    # Build 4x2 mosaic contact sheet
    tw, th = 270, 480
    sheet = Image.new("RGB", (4 * tw, 2 * th), (12, 12, 14))
    draw = ImageDraw.Draw(sheet)
    for idx, (ts, im) in enumerate(imgs):
        x, y = (idx % 4) * tw, (idx // 4) * th
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x, y))
        draw.rectangle([x, y, x + 84, y + 26], fill=(0, 0, 0))
        draw.text((x + 8, y + 6), f"{ts:.1f}s", fill=(244, 216, 146))
    out_sheet = TMP_DIR / "precheck_sheet.jpg"
    sheet.save(out_sheet, "JPEG", quality=88)
    print(f"Saved preview sheet: {out_sheet}")


def worker_render(args: tuple[int, int, int, int]) -> str:
    wid, start_f, end_f, port = args
    seg_path = TMP_DIR / f"seg_{wid}.mkv"
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "image2pipe", "-vcodec", "png", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-crf", "0", "-preset", "ultrafast",
        "-pix_fmt", "yuv420p", str(seg_path),
    ]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert ff.stdin is not None
    t0 = time.time()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=CHROME_PATH, args=CHROME_ARGS, headless=True)
            context = browser.new_context(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page = context.new_page()
            page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
            wait_ready(page)
            for f in range(start_f, end_f):
                t = f / FPS
                page.evaluate(f"() => window.seekTo({t:.6f})")
                png_bytes = page.screenshot(type="png")
                ff.stdin.write(png_bytes)
            browser.close()
    finally:
        ff.stdin.close()
        rc = ff.wait()
        if rc != 0:
            raise RuntimeError(f"Worker {wid} ffmpeg failed with rc={rc}")
    dt = time.time() - t0
    print(f"Worker {wid}: rendered frames [{start_f}..{end_f - 1}] ({end_f - start_f} frames) in {dt:.1f}s -> {seg_path}", flush=True)
    return str(seg_path)


def render_full(port: int, workers: int = 4, crf: int = 17) -> None:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    assert MASTER_WAV.exists(), f"Missing master audio: {MASTER_WAV}"
    t0 = time.time()

    # Ensure fresh cover
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME_PATH, args=CHROME_ARGS, headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(f"http://127.0.0.1:{port}/index.html?cover=1", wait_until="load")
        wait_ready(page)
        page.screenshot(path=str(COVER_PNG), type="png")
        browser.close()

    chunk = (TOTAL_FRAMES + workers - 1) // workers
    tasks = []
    for wid in range(workers):
        sf = wid * chunk
        ef = min(TOTAL_FRAMES, sf + chunk)
        if sf < ef:
            tasks.append((wid, sf, ef, port))

    with mp.Pool(processes=len(tasks)) as pool:
        segs = pool.map(worker_render, tasks)

    concat_txt = TMP_DIR / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{s}'" for s in segs) + "\n", encoding="utf-8")

    # Single master encode pass
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    def encode(use_crf: int) -> None:
        print(f"Muxing master output: {OUT_MP4} (crf={use_crf}, preset=slow)...", flush=True)
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(MASTER_WAV),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-crf", str(use_crf), "-preset", "slow",
            "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
            "-shortest", str(OUT_MP4),
        ], check=True)

    encode(crf)
    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    if size_mb > 95.0:
        print(f"WARNING: {size_mb:.2f} MB > 95 MB limit, re-encoding at crf=19...", flush=True)
        encode(19)
        size_mb = OUT_MP4.stat().st_size / (1024 * 1024)

    print(f"MASTER RENDER COMPLETE: {OUT_MP4} ({size_mb:.2f} MB) in {time.time() - t0:.1f}s", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-frames", action="store_true")
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--crf", type=int, default=17)
    args = ap.parse_args()

    server, port = start_server(FACTORY_DIR)
    try:
        if args.preview_frames:
            render_preview(port)
        elif args.full:
            render_full(port, workers=args.workers, crf=args.crf)
        else:
            ap.error("Specify --preview-frames or --full")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
