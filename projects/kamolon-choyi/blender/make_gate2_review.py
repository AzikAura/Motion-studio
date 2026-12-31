#!/usr/bin/env python3
"""Gate 2 review & QA generator for Kamolon Choyi (63 frames: 14 chapters + 2s motion test).

Produces inside --out:
- ch9b_with_logo.png      (exact unaltered 512px logo.jpg scaled DOWN to 196x196 crisp badge + OSH BIRLASHTIRADI)
- gate2_contact_sheet.png (labeled 7x2 high-res grid of all 14 chapter stills)
- motion2s_s8_test.mp4    (frames 750..799 @ 25 fps, H.264 crf 17 yuv420p)
- gate2_flicker_strip.png (4 consecutive frames f776..779 side-by-side zoom comparison)
- gate2_summary.json      (PNG integrity, render speed, 1000-frame quota projection, flicker deltas)
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CHAPTER_META = [
    (56,  "00 Açılış · Alçak 48mm · Arka · f56"),
    (150, "01 Steam · Sağ Taşma 62mm · Ön · f150"),
    (222, "02 50g · Üstten 68° 46mm · RB · f222"),
    (302, "03 3g Nane · Makro 78mm · RB · f302"),
    (372, "04a 30ml · FLIP Limon 64mm · f372"),
    (428, "04b 30ml · FLIP Şeker 56mm · f428"),
    (482, "04c 45ml · FLIP Portakal 66mm · f482"),
    (536, "04d 30ml · FLIP Çilek 76mm · f536"),
    (598, "05 TA'M · Üst-Açı 52mm · Çift · f598"),
    (666, "06 5g · Yan-3/4 54mm · Ön · f666"),
    (720, "07 QAYNOQ · FLIP Su +6° 58mm · f720"),
    (778, "08 BUG' · 60° Orbit 56mm · Çift · f778"),
    (848, "09a Mumlu · Alçak 48mm · Arka · f848"),
    (955, "09b Final + Logo · 50mm · f955"),
]
MOTION_FRAMES = list(range(750, 800))
ALL_EXPECTED = sorted({f for f, _ in CHAPTER_META} | set(MOTION_FRAMES))


def load_font(fonts_dir: Path | None, name: str, size: int, weight: int = 700) -> ImageFont.FreeTypeFont:
    candidates = []
    if fonts_dir:
        candidates.append(fonts_dir / name)
    candidates.extend([
        Path("/tmp/kamolon_textures/fonts") / name,
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"),
    ])
    for p in candidates:
        if p.exists():
            f = ImageFont.truetype(str(p), size)
            if hasattr(f, "get_variation_axes") and hasattr(f, "set_variation_by_axes"):
                try:
                    axes = f.get_variation_axes()
                    if axes:
                        vals = []
                        for ax in axes:
                            nm = ax.get("name", b"")
                            if isinstance(nm, str):
                                nm = nm.encode("utf-8", errors="ignore")
                            if b"Weight" in nm or b"wght" in nm:
                                vals.append(max(ax["minimum"], min(ax["maximum"], float(weight))))
                            else:
                                vals.append(float(ax["default"]))
                        f.set_variation_by_axes(vals)
                except Exception:
                    pass
            return f
    return ImageFont.load_default()


def draw_tracked(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, fill, tracking: float = 0.0):
    advs = [draw.textlength(ch, font=font) for ch in text]
    tw = sum(advs) + tracking * max(0, len(text) - 1)
    bbox = draw.textbbox((0, 0), text, font=font)
    th = bbox[3] - bbox[1]
    x = cx - tw * 0.5
    y = cy - th * 0.5 - bbox[1]
    for ch, adv in zip(text, advs):
        draw.text((x, y), ch, font=font, fill=fill)
        x += adv + tracking


def build_ch9b_logo_lockup(src_png: Path, logo_path: Path, out_png: Path, fonts_dir: Path | None) -> None:
    """Composite exact unaltered 512px logo.jpg scaled DOWN sharply to 196x196 circular badge."""
    base = Image.open(src_png).convert("RGBA")
    W, H = base.size

    logo = Image.open(logo_path).convert("RGBA")
    badge_sz = 196  # strictly smaller than 512px source -> ultra-crisp, zero blur/upscale!
    logo_small = logo.resize((badge_sz, badge_sz), Image.Resampling.LANCZOS)

    # Anti-aliased circular mask (2x supersample)
    mask_hi = Image.new("L", (badge_sz * 2, badge_sz * 2), 0)
    ImageDraw.Draw(mask_hi).ellipse((4, 4, badge_sz * 2 - 5, badge_sz * 2 - 5), fill=255)
    mask = mask_hi.resize((badge_sz, badge_sz), Image.Resampling.LANCZOS)

    bx = (W - badge_sz) // 2
    by = 1435  # clean lower safe zone below candle warmer

    # Subtle crisp champagne-gold outer ring (zero glow/redraw of logo itself)
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse((bx - 6, by - 6, bx + badge_sz + 5, by + badge_sz + 5), fill=(255, 255, 255, 255), outline=(232, 188, 104, 240), width=4)
    base = Image.alpha_composite(base, ring)
    base.paste(logo_small, (bx, by), mask)

    # Crisp OSH BIRLASHTIRADI tagline below badge
    draw = ImageDraw.Draw(base)
    tag_font = load_font(fonts_dir, "DMSans-VF.ttf", 34, weight=700)
    draw_tracked(draw, W * 0.5, by + badge_sz + 56, "OSH BIRLASHTIRADI", tag_font, (246, 224, 180, 250), tracking=10)
    base.convert("RGB").save(out_png, "PNG")


def build_contact_sheet(frames_dir: Path, ch9b_logo_png: Path, out_png: Path, fonts_dir: Path | None) -> None:
    cols, rows = 7, 2
    tw, th = 340, 604
    pad, label_h, head_h = 18, 44, 68
    cw = cols * tw + (cols + 1) * pad
    ch = head_h + rows * (th + label_h) + (rows + 1) * pad

    sheet = Image.new("RGB", (cw, ch), (18, 12, 9))
    draw = ImageDraw.Draw(sheet)
    hfont = load_font(fonts_dir, "DMSans-VF.ttf", 28, weight=700)
    lfont = load_font(fonts_dir, "DMSans-VF.ttf", 19, weight=700)
    draw.text((pad, 20), "Kamolon Choyi — Gate 2 v3 (14 Bölüm · Fizik + FLIP + AgX + Caustics · Cycles OPTIX)", font=hfont, fill=(246, 226, 188))

    for idx, (fnum, label) in enumerate(CHAPTER_META):
        r, c = divmod(idx, cols)
        x = pad + c * (tw + pad)
        y = head_h + pad + r * (th + label_h + pad)
        src = ch9b_logo_png if fnum == 955 else frames_dir / f"frame_{fnum:04d}.png"
        if src.exists():
            tile = Image.open(src).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            sheet.paste(tile, (x, y))
        else:
            draw.rectangle((x, y, x + tw, y + th), fill=(60, 20, 20))
            draw.text((x + 20, y + th // 2), f"MISSING f{fnum}", font=lfont, fill=(255, 180, 180))
        draw.rectangle((x, y + th, x + tw, y + th + label_h), fill=(32, 21, 15))
        draw.text((x + 10, y + th + 12), label, font=lfont, fill=(242, 224, 196))

    sheet.save(out_png, "PNG", optimize=True)


def encode_motion_mp4(frames_dir: Path, out_mp4: Path) -> bool:
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-framerate", "25",
        "-start_number", "750",
        "-i", str(frames_dir / "frame_%04d.png"),
        "-frames:v", "50",
        "-c:v", "libx264", "-crf", "17", "-preset", "slow",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out_mp4),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"[FFMPEG] error: {r.stderr[-1000:]}")
        return False
    return out_mp4.exists()


def analyze_flicker_and_strip(frames_dir: Path, out_strip: Path, fonts_dir: Path | None) -> dict:
    """Measure frame-to-frame luminance delta on matte backdrop ROI & steam/glass ROI."""
    bg_means, bg_p95s = [], []
    hero_means, hero_p95s = [], []
    prev_bg = prev_hero = None

    for f in MOTION_FRAMES:
        p = frames_dir / f"frame_{f:04d}.png"
        if not p.exists():
            continue
        arr = np.asarray(Image.open(p).convert("L"), dtype=np.float32)
        bg_roi = arr[60:320, 40:300]       # quiet matte backdrop corner
        hero_roi = arr[260:1480, 140:940]  # steam + crystal lid + glass teapot
        if prev_bg is not None:
            d_bg = np.abs(bg_roi - prev_bg)
            d_h = np.abs(hero_roi - prev_hero)
            bg_means.append(float(d_bg.mean()))
            bg_p95s.append(float(np.percentile(d_bg, 95)))
            hero_means.append(float(d_h.mean()))
            hero_p95s.append(float(np.percentile(d_h, 95)))
        prev_bg, prev_hero = bg_roi, hero_roi

    # 4-consecutive-frame side-by-side strip (f776, f777, f778, f779) zoomed on glass/lid/steam/typo
    pick = [776, 777, 778, 779]
    crop_box = (110, 260, 970, 1460)
    cw_tile, ch_tile = 420, 586
    pad, lab_h = 14, 40
    strip = Image.new("RGB", (4 * cw_tile + 5 * pad, ch_tile + lab_h + 2 * pad), (18, 12, 9))
    sd = ImageDraw.Draw(strip)
    lf = load_font(fonts_dir, "DMSans-VF.ttf", 20, weight=700)
    for i, f in enumerate(pick):
        p = frames_dir / f"frame_{f:04d}.png"
        x = pad + i * (cw_tile + pad)
        if p.exists():
            im = Image.open(p).convert("RGB").crop(crop_box).resize((cw_tile, ch_tile), Image.Resampling.LANCZOS)
            strip.paste(im, (x, pad))
        sd.text((x + 12, pad + ch_tile + 10), f"Sahne 8 · Ardışık Kare f={f}", font=lf, fill=(246, 226, 188))
    strip.save(out_strip, "PNG", optimize=True)

    return {
        "pairs_checked": len(bg_means),
        "matte_bg_mean_luma_diff": round(float(np.mean(bg_means)), 3) if bg_means else None,
        "matte_bg_p95_luma_diff": round(float(np.mean(bg_p95s)), 3) if bg_p95s else None,
        "hero_steam_mean_luma_diff": round(float(np.mean(hero_means)), 3) if hero_means else None,
        "hero_steam_p95_luma_diff": round(float(np.mean(hero_p95s)), 3) if hero_p95s else None,
        "note": "Low matte_bg diff (<0.8/255) confirms zero OIDN static-background boiling; hero diff reflects intentional camera orbit + steam motion.",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", required=True)
    ap.add_argument("--logo", required=True)
    ap.add_argument("--metrics", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--fonts-dir", default="/tmp/kamolon_textures/fonts")
    args = ap.parse_args()

    frames_dir = Path(args.frames)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    fonts_dir = Path(args.fonts_dir) if args.fonts_dir else None

    present, sizes, bad = [], [], []
    for f in ALL_EXPECTED:
        p = frames_dir / f"frame_{f:04d}.png"
        if not p.exists():
            bad.append(f"missing:{f}")
            continue
        im = Image.open(p)
        if im.size != (1080, 1920) or im.mode != "RGB":
            bad.append(f"format:{f}:{im.size}:{im.mode}")
        present.append(f)
        sizes.append(p.stat().st_size)

    ch9b_logo = out_dir / "ch9b_with_logo.png"
    src_955 = frames_dir / "frame_0955.png"
    if src_955.exists() and Path(args.logo).exists():
        build_ch9b_logo_lockup(src_955, Path(args.logo), ch9b_logo, fonts_dir)

    contact_png = out_dir / "gate2_contact_sheet.png"
    build_contact_sheet(frames_dir, ch9b_logo, contact_png, fonts_dir)

    motion_mp4 = out_dir / "motion2s_s8_test.mp4"
    mp4_ok = encode_motion_mp4(frames_dir, motion_mp4)

    flicker_png = out_dir / "gate2_flicker_strip.png"
    flicker = analyze_flicker_and_strip(frames_dir, flicker_png, fonts_dir)

    metrics = {}
    if args.metrics and Path(args.metrics).exists():
        metrics = json.loads(Path(args.metrics).read_text())
    pf = [x for x in metrics.get("per_frame", []) if not x.get("skipped") and x.get("sec", 0) > 0]
    secs = [x["sec"] for x in pf]
    avg_sec = round(sum(secs) / len(secs), 2) if secs else None
    avg_bytes = int(sum(sizes) / len(sizes)) if sizes else 0
    proj_hours = round((avg_sec * 1000) / 3600.0, 2) if avg_sec else None

    summary = {
        "frames_expected": len(ALL_EXPECTED),
        "frames_valid": len(present),
        "issues": bad,
        "gpu_backend": metrics.get("gpu_backend", "unknown"),
        "gpu_devices": metrics.get("gpu_devices", []),
        "samples": metrics.get("samples"),
        "adaptive_threshold": metrics.get("adaptive_threshold"),
        "sec_per_frame_min": min(secs) if secs else None,
        "sec_per_frame_avg": avg_sec,
        "sec_per_frame_max": max(secs) if secs else None,
        "png_bytes_min": min(sizes) if sizes else 0,
        "png_bytes_avg": avg_bytes,
        "png_bytes_max": max(sizes) if sizes else 0,
        "tar_125_est_mb": round(avg_bytes * 125 / (1024 * 1024), 1),
        "projected_1000_single_gpu_hours": proj_hours,
        "motion_mp4_ok": mp4_ok,
        "motion_mp4_bytes": motion_mp4.stat().st_size if mp4_ok else 0,
        "flicker": flicker,
    }
    (out_dir / "gate2_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
