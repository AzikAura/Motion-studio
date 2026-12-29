#!/usr/bin/env python3
"""Parallel 4-worker deterministic 60fps 1080x1920 renderer + single balanced H.264 encode."""
from __future__ import annotations

import functools
import http.server
import os
import shutil
import socketserver
import subprocess
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "output"
TMP_DIR = ROOT / ".tmp_render"
HTML_REL = "/output/kamolon-osh-besh-olam.html"
AUDIO_MIX = ROOT / "assets" / "audio" / "master_mix.m4a"
FINAL_MP4 = OUT_DIR / "kamolon-osh-besh-olam.mp4"

FPS = 60
TOTAL_FRAMES = 3600  # 60.0s exact
WORKERS = 4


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


def render_chunk(args: tuple[int, int, int, str]) -> str:
    worker_id, f_start, f_end, url = args
    chunk_mp4 = TMP_DIR / f"chunk_{worker_id}.mp4"
    t0 = time.time()

    ff_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12",
        "-pix_fmt", "yuv420p", str(chunk_mp4),
    ]
    ff = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
    assert ff.stdin is not None

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu-sandbox",
            ],
        )
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(url, wait_until="networkidle", timeout=45000)
        page.evaluate("async () => { await document.fonts.ready; }")
        page.wait_for_timeout(200)
        cdp = page.context.new_cdp_session(page)

        import base64
        for idx, frame in enumerate(range(f_start, f_end)):
            sec = frame / FPS
            page.evaluate(f"window.seekTo({sec:.6f})")
            shot = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 92, "fromSurface": True})
            ff.stdin.write(base64.b64decode(shot["data"]))
            if (idx + 1) % 150 == 0 or frame == f_end - 1:
                elapsed = time.time() - t0
                fps_eff = (idx + 1) / max(0.01, elapsed)
                print(f"  [W{worker_id}] frame {frame}/{f_end-1} ({idx+1}/{f_end-f_start}) {fps_eff:.2f} f/s", flush=True)

        browser.close()

    ff.stdin.close()
    rc = ff.wait()
    if rc != 0:
        raise RuntimeError(f"Chunk {worker_id} ffmpeg exited with {rc}")
    return str(chunk_mp4)


def encode_final(chunks_txt: Path, crf: int, maxrate: str, bufsize: str) -> int:
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(chunks_txt),
        "-i", str(AUDIO_MIX),
        "-map", "0:v", "-map", "1:a",
        "-r", str(FPS), "-fps_mode", "cfr",
        "-c:v", "libx264", "-preset", "slow", "-profile:v", "high",
        "-crf", str(crf), "-maxrate", maxrate, "-bufsize", bufsize,
        "-g", "120", "-bf", "3",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(FINAL_MP4),
    ]
    subprocess.run(cmd, check=True)
    return FINAL_MP4.stat().st_size


def main() -> None:
    if not AUDIO_MIX.exists():
        raise FileNotFoundError(f"Missing audio mix: {AUDIO_MIX}")
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    httpd, port = start_server(ROOT)
    url = f"http://127.0.0.1:{port}{HTML_REL}?capture=1"
    t0 = time.time()

    per_worker = TOTAL_FRAMES // WORKERS
    jobs = []
    for w in range(WORKERS):
        s = w * per_worker
        e = TOTAL_FRAMES if w == WORKERS - 1 else (w + 1) * per_worker
        jobs.append((w, s, e, url))

    print(f"Rendering {TOTAL_FRAMES} frames @ {FPS}fps using {WORKERS} workers...")
    try:
        with ProcessPoolExecutor(max_workers=WORKERS) as ex:
            chunk_paths = list(ex.map(render_chunk, jobs))
    finally:
        httpd.shutdown()

    chunks_txt = TMP_DIR / "chunks.txt"
    chunks_txt.write_text("\n".join(f"file '{p}'" for p in chunk_paths) + "\n", encoding="utf-8")

    print("Concatenating and encoding final H.264 MP4 (target < 8 MiB)...")
    limit = 8 * 1024 * 1024
    sz = encode_final(chunks_txt, crf=21, maxrate="930k", bufsize="1860k")
    print(f"Pass 1 size: {sz:,} bytes ({sz / (1024*1024):.2f} MiB)")

    if sz >= limit:
        print("Exceeds 8 MiB — single fallback re-encode from lossless chunks with crf=22, maxrate=850k...")
        sz = encode_final(chunks_txt, crf=22, maxrate="850k", bufsize="1700k")
        print(f"Pass 2 size: {sz:,} bytes ({sz / (1024*1024):.2f} MiB)")

    shutil.rmtree(TMP_DIR, ignore_errors=True)
    dt = time.time() - t0
    print(f"DONE in {dt:.1f}s -> {FINAL_MP4} ({sz / (1024*1024):.2f} MiB)")
    if sz >= limit:
        raise RuntimeError(f"Output STILL exceeds 8 MiB: {sz} bytes")


if __name__ == "__main__":
    main()
