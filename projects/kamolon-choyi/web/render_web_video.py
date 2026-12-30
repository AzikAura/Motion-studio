#!/usr/bin/env python3
"""Deterministic 3D Web Scene -> 1080x1920 30fps MP4 Master Renderer for Kamolon Choyi.

Usage:
  python3 projects/kamolon-choyi/web/render_web_video.py --test-frames
  python3 projects/kamolon-choyi/web/render_web_video.py
"""
from __future__ import annotations

import argparse
import base64
import functools
import http.server
import shutil
import socketserver
import subprocess
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright

WEB_DIR = Path(__file__).resolve().parent
REPO = WEB_DIR.parents[2]
AUDIO_WAV = Path("/tmp/kamolon_web/audio_master.wav")
TEST_DIR = Path("/tmp/kamolon_web/test_frames")
TMP_DIR = Path("/tmp/kamolon_web/chunks")
OUT_MP4 = REPO / "output" / "kamolon-choyi-web.mp4"

FPS = 30
DURATION = 40.00
TOTAL_FRAMES = int(round(FPS * DURATION))  # 1200 frames
WORKERS = 4
HTML_REL = "/projects/kamolon-choyi/web/index.html?capture=1"

CHROME_ARGS = [
    "--no-sandbox",
    "--disable-setuid-sandbox",
    "--disable-dev-shm-usage",
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
    "--enable-webgl",
    "--ignore-gpu-blocklist",
]

TEST_SHOTS = [
    ("test_01_hero.png", 1.60),
    ("test_02_orange.png", 8.60),
    ("test_03_jigger.png", 19.20),
    ("test_04_vortex.png", 23.80),
    ("test_05_finale.png", 37.20),
]


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002
        pass


def start_server(directory: Path):
    handler = functools.partial(QuietHandler, directory=str(directory))
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    httpd.daemon_threads = True
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def capture_test_frames(url: str) -> None:
    TEST_DIR.mkdir(parents=True, exist_ok=True)
    errors: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=CHROME_ARGS,
        )
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.on("pageerror", lambda exc: errors.append(f"PAGEERROR: {exc}"))
        page.on("console", lambda msg: errors.append(f"CONSOLE {msg.type}: {msg.text}") if msg.type == "error" else None)

        page.goto(url, wait_until="networkidle", timeout=60000)
        page.wait_for_function("window.__sceneReady === true", timeout=60000)
        page.evaluate("async () => { await document.fonts.ready; }")
        page.wait_for_timeout(150)
        cdp = page.context.new_cdp_session(page)

        for fname, t_sec in TEST_SHOTS:
            t0 = time.time()
            p_val = max(0.0, min(1.0, t_sec / DURATION))
            page.evaluate(f"window.__renderFrame({p_val:.6f}, {t_sec:.6f})")
            shot = cdp.send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            out_path = TEST_DIR / fname
            out_path.write_bytes(base64.b64decode(shot["data"]))
            print(f"Saved {out_path} (t={t_sec:.2f}s) in {time.time() - t0:.2f}s")

        browser.close()

    if errors:
        print("ERRORS DETECTED:")
        for e in errors:
            print(" ", e)
    else:
        print("Zero console/page errors.")


def render_chunk(args: tuple[int, int, int, str]) -> str:
    worker_id, f_start, f_end, url = args
    chunk_mp4 = TMP_DIR / f"chunk_{worker_id}.mp4"
    t0 = time.time()

    ff_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "image2pipe", "-vcodec", "png", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10",
        "-pix_fmt", "yuv420p", str(chunk_mp4),
    ]
    ff = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
    assert ff.stdin is not None

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            headless=True,
            args=CHROME_ARGS,
        )
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(url, wait_until="networkidle", timeout=60000)
        page.wait_for_function("window.__sceneReady === true", timeout=60000)
        page.evaluate("async () => { await document.fonts.ready; }")
        page.wait_for_timeout(120)
        cdp = page.context.new_cdp_session(page)

        for idx, frame in enumerate(range(f_start, f_end)):
            t_sec = frame / FPS
            p_val = frame / (TOTAL_FRAMES - 1)
            page.evaluate(f"window.__renderFrame({p_val:.6f}, {t_sec:.6f})")
            shot = cdp.send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            ff.stdin.write(base64.b64decode(shot["data"]))
            if (idx + 1) % 60 == 0 or frame == f_end - 1:
                elapsed = time.time() - t0
                fps_eff = (idx + 1) / max(0.01, elapsed)
                print(f"  [W{worker_id}] frame {frame}/{f_end-1} ({idx+1}/{f_end-f_start}) {fps_eff:.2f} f/s", flush=True)

        browser.close()

    ff.stdin.close()
    rc = ff.wait()
    if rc != 0:
        raise RuntimeError(f"Worker {worker_id} ffmpeg exited with {rc}")
    return str(chunk_mp4)


def encode_master(chunks_txt: Path, crf: int) -> int:
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(chunks_txt),
        "-i", str(AUDIO_WAV),
        "-map", "0:v", "-map", "1:a",
        "-r", str(FPS), "-fps_mode", "cfr",
        "-c:v", "libx264", "-preset", "slow", "-profile:v", "high",
        "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest",
        str(OUT_MP4),
    ]
    subprocess.run(cmd, check=True)
    return OUT_MP4.stat().st_size


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-frames", action="store_true")
    ap.add_argument("--parts", nargs="+", help="List of start:end frame ranges, e.g. 0:150 150:300")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--encode-only", action="store_true", help="Concat all part_*.mp4 in chunks dir and encode master")
    args = ap.parse_args()

    if args.encode_only:
        if not AUDIO_WAV.exists():
            raise FileNotFoundError(f"Missing {AUDIO_WAV}")
        parts = sorted(TMP_DIR.glob("part_*.mp4"), key=lambda p: int(p.stem.split("_")[1]))
        print("Encoding from parts:", [p.name for p in parts])
        chunks_txt = TMP_DIR / "chunks.txt"
        chunks_txt.write_text("\n".join(f"file '{p}'" for p in parts) + "\n", encoding="utf-8")
        print("Encoding single MASTER MP4 (crf=17, preset=slow)...")
        sz = encode_master(chunks_txt, crf=17)
        print(f"Master (crf 17): {sz / (1024 * 1024):.2f} MiB")
        if sz > 95 * 1024 * 1024:
            print("Exceeds 95 MiB GitHub limit — re-encoding once at crf=19...")
            sz = encode_master(chunks_txt, crf=19)
            print(f"Master (crf 19): {sz / (1024 * 1024):.2f} MiB")
        shutil.rmtree(TMP_DIR, ignore_errors=True)
        print(f"DONE -> {OUT_MP4} ({sz / (1024 * 1024):.2f} MiB)")
        return

    httpd, port = start_server(REPO)
    url = f"http://127.0.0.1:{port}{HTML_REL}"
    try:
        if args.test_frames:
            capture_test_frames(url)
            return

        if not AUDIO_WAV.exists():
            raise FileNotFoundError(f"Missing {AUDIO_WAV}; run build_web_audio.py first")

        TMP_DIR.mkdir(parents=True, exist_ok=True)
        OUT_MP4.parent.mkdir(parents=True, exist_ok=True)

        if args.parts:
            t0 = time.time()
            jobs = []
            for spec in args.parts:
                s_str, e_str = spec.split(":")
                s, e = int(s_str), int(e_str)
                jobs.append((f"{s}_{e}", s, e, url))
            print(f"Rendering wave {args.parts} with {min(args.workers, len(jobs))} workers...")
            with ProcessPoolExecutor(max_workers=min(args.workers, len(jobs))) as ex:
                chunk_paths = list(ex.map(render_chunk, jobs))
            for (tag, _, _, _), cp in zip(jobs, chunk_paths):
                dest = TMP_DIR / f"part_{tag}.mp4"
                shutil.move(cp, dest)
                print(f"  saved {dest}")
            print(f"Wave finished in {time.time() - t0:.1f}s")
            return

        t0 = time.time()
        per_worker = TOTAL_FRAMES // WORKERS
        jobs = [
            (w, w * per_worker, TOTAL_FRAMES if w == WORKERS - 1 else (w + 1) * per_worker, url)
            for w in range(WORKERS)
        ]
        print(f"Rendering {TOTAL_FRAMES} frames @ {FPS}fps (1080x1920) with {WORKERS} workers...")
        with ProcessPoolExecutor(max_workers=WORKERS) as ex:
            chunk_paths = list(ex.map(render_chunk, jobs))

        chunks_txt = TMP_DIR / "chunks.txt"
        chunks_txt.write_text("\n".join(f"file '{p}'" for p in chunk_paths) + "\n", encoding="utf-8")

        print("Encoding single MASTER MP4 (crf=17, preset=slow)...")
        sz = encode_master(chunks_txt, crf=17)
        print(f"Master (crf 17): {sz / (1024 * 1024):.2f} MiB")

        if sz > 95 * 1024 * 1024:
            print("Exceeds 95 MiB GitHub limit — re-encoding once at crf=19...")
            sz = encode_master(chunks_txt, crf=19)
            print(f"Master (crf 19): {sz / (1024 * 1024):.2f} MiB")

        shutil.rmtree(TMP_DIR, ignore_errors=True)
        print(f"DONE in {time.time() - t0:.1f}s -> {OUT_MP4} ({sz / (1024 * 1024):.2f} MiB)")
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    main()
