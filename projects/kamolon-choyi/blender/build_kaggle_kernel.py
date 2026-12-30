#!/usr/bin/env python3
"""Bundle Kamolon Choyi Cycles scripts into a self-contained Kaggle GPU kernel script.

Supports:
- single_s8: 1 frame (f=778) -> s8_test.png + metrics.json
- gate2:     14 chapter stills + 50 consecutive 2s motion frames (63 unique PNGs) -> gate2_frames.tar + metrics.json
             Auto-shards evenly across 2x Tesla T4 GPUs when nvidia-smi reports >=2 GPUs!
- batch:     arbitrary frame range -> chunked 125-frame .tar archives + metrics.json
"""
from __future__ import annotations

import argparse
import base64
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def pack_file(path: Path) -> str:
    return base64.b64encode(zlib.compress(path.read_bytes(), level=9)).decode("ascii")


KERNEL_TEMPLATE = r'''#!/usr/bin/env python3
"""Self-contained Kaggle 2x T4 GPU Cycles OPTIX render kernel for Kamolon Choyi."""
import base64
import json
import os
import subprocess
import sys
import tarfile
import time
import urllib.request
import zlib
from pathlib import Path

WORK = Path("/kaggle/working")
SRC_DIR = Path("/tmp/kamolon_src")
TEX_DIR = Path("/tmp/kamolon_textures")
FRAMES_DIR = Path("/tmp/kamolon_frames")
BLENDER_DIR = Path("/tmp/blender")
BLENDER_URL = "https://mirror.fcix.net/blender/release/Blender4.2/blender-4.2.22-linux-x64.tar.xz"

PAYLOADS = __PAYLOADS__
MODE = __MODE__
SAMPLES = __SAMPLES__
ADAPTIVE = __ADAPTIVE__
SINGLE_FRAME = __FRAME__
FRAME_LIST = __FRAME_LIST__


def run_cmd(cmd, env=None):
    return subprocess.run(cmd, capture_output=True, text=True, env=env)


def detect_gpus():
    r = run_cmd(["nvidia-smi", "--query-gpu=index,name,memory.total,driver_version", "--format=csv,noheader"])
    lines = [ln.strip() for ln in (r.stdout or "").splitlines() if ln.strip()]
    print("=== NVIDIA-SMI ===", flush=True)
    for ln in lines:
        print(ln, flush=True)
    return len(lines), lines


def ensure_blender():
    exe = BLENDER_DIR / "blender"
    if exe.exists():
        return exe
    t0 = time.time()
    archive = Path("/tmp/blender.tar.xz")
    print(f"Downloading Blender 4.2.22 -> {archive}", flush=True)
    urllib.request.urlretrieve(BLENDER_URL, str(archive))
    with tarfile.open(str(archive)) as tar:
        tar.extractall("/tmp")
    for p in Path("/tmp").iterdir():
        if p.name.startswith("blender-") and p.is_dir():
            p.rename(BLENDER_DIR)
            break
    try:
        archive.unlink()
    except OSError:
        pass
    print(f"Blender ready in {time.time() - t0:.1f}s", flush=True)
    return exe


def unpack_sources():
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    for fname, b64 in PAYLOADS.items():
        (SRC_DIR / fname).write_bytes(zlib.decompress(base64.b64decode(b64.encode("ascii"))))
    print(f"Unpacked {list(PAYLOADS.keys())}", flush=True)


def ensure_python_deps():
    for mod, pkg in (("PIL", "pillow"), ("scipy", "scipy"), ("numpy", "numpy")):
        try:
            __import__(mod)
        except ImportError:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", pkg], check=True)


def run_workers(blender: Path, frames: list[int], n_gpus: int):
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    if n_gpus >= 2 and len(frames) >= 2:
        shards = [frames[0::2], frames[1::2]]
        procs = []
        t0 = time.time()
        for gi, sh in enumerate(shards):
            env = os.environ.copy()
            env["CUDA_VISIBLE_DEVICES"] = str(gi)
            mf = Path(f"/tmp/metrics_gpu{gi}.json")
            lf = Path(f"/tmp/log_gpu{gi}.txt")
            cmd = [
                str(blender), "-b", "--python", str(SRC_DIR / "kamolon_cycles_scene.py"),
                "--", "--mode", "frames", "--tex-dir", str(TEX_DIR),
                "--frames-list", ",".join(str(x) for x in sh),
                "--samples", str(SAMPLES), "--adaptive", str(ADAPTIVE),
                "--out", str(FRAMES_DIR), "--metrics-out", str(mf),
            ]
            print(f"[SHARD gpu={gi}] {len(sh)} frames", flush=True)
            fobj = open(lf, "w")
            procs.append((gi, subprocess.Popen(cmd, stdout=fobj, stderr=subprocess.STDOUT, env=env), fobj, mf, lf))
        worker_metas = []
        for gi, p, fobj, mf, lf in procs:
            rc = p.wait()
            fobj.close()
            txt = lf.read_text(errors="ignore")
            for ln in txt.splitlines():
                if any(k in ln for k in ("[GPU]", "[FRAME]", "[RESULT]", "Error", "Traceback")):
                    print(f"[G{gi}] {ln}", flush=True)
            if rc != 0:
                print(f"=== G{gi} FAIL TAIL ===", file=sys.stderr, flush=True)
                print(txt[-3000:], file=sys.stderr, flush=True)
                sys.exit(rc)
            if mf.exists():
                worker_metas.append(json.loads(mf.read_text()))
        wall_sec = round(time.time() - t0, 2)
        return wall_sec, worker_metas
    else:
        mf = Path("/tmp/metrics_gpu0.json")
        cmd = [
            str(blender), "-b", "--python", str(SRC_DIR / "kamolon_cycles_scene.py"),
            "--", "--mode", "frames", "--tex-dir", str(TEX_DIR),
            "--frames-list", ",".join(str(x) for x in frames),
            "--samples", str(SAMPLES), "--adaptive", str(ADAPTIVE),
            "--out", str(FRAMES_DIR), "--metrics-out", str(mf),
        ]
        t0 = time.time()
        r = run_cmd(cmd)
        wall_sec = round(time.time() - t0, 2)
        for ln in (r.stdout or "").splitlines():
            if any(k in ln for k in ("[GPU]", "[FRAME]", "[RESULT]", "Error", "Traceback")):
                print(ln, flush=True)
        if r.returncode != 0:
            print((r.stderr or "")[-3000:], file=sys.stderr, flush=True)
            print((r.stdout or "")[-3000:], file=sys.stderr, flush=True)
            sys.exit(r.returncode)
        return wall_sec, ([json.loads(mf.read_text())] if mf.exists() else [])


def main():
    t_all = time.time()
    WORK.mkdir(parents=True, exist_ok=True)
    n_gpus, gpu_lines = detect_gpus()
    unpack_sources()

    t_setup = time.time()
    ensure_python_deps()
    blender = ensure_blender()
    setup_sec = round(time.time() - t_setup, 2)

    t_tex = time.time()
    cmd_tex = [sys.executable, str(SRC_DIR / "kamolon_textures.py"), "--out", str(TEX_DIR)]
    if MODE == "single_s8":
        cmd_tex += ["--chapters", "ch8"]
    r_tex = run_cmd(cmd_tex)
    print(r_tex.stdout.strip(), flush=True)
    if r_tex.returncode != 0:
        print(r_tex.stderr[-2500:], file=sys.stderr, flush=True)
        sys.exit(r_tex.returncode)
    tex_sec = round(time.time() - t_tex, 2)

    if MODE == "single_s8":
        mf = WORK / "_bm.json"
        r = run_cmd([
            str(blender), "-b", "--python", str(SRC_DIR / "kamolon_cycles_scene.py"),
            "--", "--mode", "single_s8", "--tex-dir", str(TEX_DIR),
            "--frame", str(SINGLE_FRAME), "--samples", str(SAMPLES),
            "--adaptive", str(ADAPTIVE), "--out", str(WORK), "--metrics-out", str(mf),
        ])
        if r.returncode != 0:
            print((r.stderr or "")[-3000:], file=sys.stderr, flush=True)
            sys.exit(r.returncode)
        meta = json.loads(mf.read_text()) if mf.exists() else {}
        if mf.exists():
            mf.unlink()
        meta.update({"setup_sec": setup_sec, "tex_sec": tex_sec, "total_kernel_sec": round(time.time() - t_all, 2), "gpu_info": gpu_lines})
        (WORK / "metrics.json").write_text(json.dumps(meta, indent=2))
        print(json.dumps(meta, indent=2), flush=True)
        return

    wall_render_sec, metas = run_workers(blender, FRAME_LIST, n_gpus)
    pngs = sorted(FRAMES_DIR.glob("frame_*.png"))
    all_pf = sorted([item for m in metas for item in m.get("per_frame", [])], key=lambda x: x["frame"])
    secs = [x["sec"] for x in all_pf]
    sizes = [x["bytes"] for x in all_pf]

    # Pack into 125-frame tar chunks (single tar for gate2)
    tars = []
    chunk_size = 125
    if MODE == "gate2":
        tar_path = WORK / "gate2_frames.tar"
        with tarfile.open(tar_path, "w") as tf:
            for p in pngs:
                tf.add(p, arcname=p.name)
        tars.append({"name": tar_path.name, "bytes": tar_path.stat().st_size, "count": len(pngs)})
    else:
        for i in range(0, len(pngs), chunk_size):
            batch = pngs[i : i + chunk_size]
            tar_path = WORK / f"frames_{batch[0].stem[-4:]}_{batch[-1].stem[-4:]}.tar"
            with tarfile.open(tar_path, "w") as tf:
                for p in batch:
                    tf.add(p, arcname=p.name)
            tars.append({"name": tar_path.name, "bytes": tar_path.stat().st_size, "count": len(batch)})

    avg_single_sec = round(sum(secs) / max(1, len(secs)), 2)
    eff_sec_per_frame = round(wall_render_sec / max(1, len(pngs)), 2)
    proj_1000_hr = round((eff_sec_per_frame * 1000) / 3600.0, 2)
    summary = {
        "mode": MODE,
        "gpu_count": n_gpus,
        "gpu_info": gpu_lines,
        "gpu_backend": metas[0]["gpu_backend"] if metas else "unknown",
        "samples": SAMPLES,
        "adaptive_threshold": ADAPTIVE,
        "frames_rendered": len(pngs),
        "setup_sec": setup_sec,
        "tex_sec": tex_sec,
        "wall_render_sec": wall_render_sec,
        "total_kernel_sec": round(time.time() - t_all, 2),
        "single_gpu_sec_min": min(secs) if secs else 0,
        "single_gpu_sec_avg": avg_single_sec,
        "single_gpu_sec_max": max(secs) if secs else 0,
        "effective_sec_per_frame": eff_sec_per_frame,
        "png_bytes_min": min(sizes) if sizes else 0,
        "png_bytes_avg": int(sum(sizes) / max(1, len(sizes))),
        "png_bytes_max": max(sizes) if sizes else 0,
        "projected_1000_hours": proj_1000_hr,
        "projected_1000_quota_pct": round(100.0 * proj_1000_hr / 30.0, 1),
        "tars": tars,
        "per_frame": all_pf,
    }
    (WORK / "metrics.json").write_text(json.dumps(summary, indent=2))
    print("=== GATE2 METRICS ===", flush=True)
    print(json.dumps({k: v for k, v in summary.items() if k != "per_frame"}, indent=2), flush=True)
    print("Output files:", sorted(p.name for p in WORK.iterdir()), flush=True)


if __name__ == "__main__":
    main()
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["single_s8", "gate2", "batch"], default="gate2")
    ap.add_argument("--frame", type=int, default=778)
    ap.add_argument("--frames-list", default="")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--adaptive", type=float, default=0.03)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    if args.mode == "gate2":
        ch_frames = [56, 150, 222, 302, 372, 428, 482, 536, 598, 666, 720, 778, 848, 955]
        motion_frames = list(range(750, 800))  # 50 consecutive frames = 2.00s @ 25 fps
        frame_list = sorted(set(ch_frames + motion_frames))
    elif args.mode == "batch":
        frame_list = sorted({int(x) for x in args.frames_list.split(",") if x.strip()})
    else:
        frame_list = [args.frame]

    payloads = {
        "kamolon_textures.py": pack_file(HERE / "kamolon_textures.py"),
        "kamolon_cycles_scene.py": pack_file(HERE / "kamolon_cycles_scene.py"),
    }
    code = (
        KERNEL_TEMPLATE
        .replace("__PAYLOADS__", repr(payloads))
        .replace("__MODE__", repr(args.mode))
        .replace("__SAMPLES__", repr(args.samples))
        .replace("__ADAPTIVE__", repr(args.adaptive))
        .replace("__FRAME__", repr(args.frame))
        .replace("__FRAME_LIST__", repr(frame_list))
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(code)
    print(f"Packed Kaggle kernel ({args.mode}, {len(frame_list)} frames) -> {out} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
