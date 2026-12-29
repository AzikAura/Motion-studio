#!/usr/bin/env python3
"""Prepare studio PNG cutouts and exact unaltered KAMOLON OSH logo badge."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
ARTIFACT_DIR = Path(
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/c6bbb6a3-8b00-43cf-87a7-fd586b818816"
)
LOGO_SRC = Path("/home/antigravity/upload/b0ca13da-85de-418b-86f3-1571a6dd3a50/photo-1.jpg")

RAW_DIR = ROOT / "assets" / "raw"
CUT_DIR = ROOT / "assets" / "cutouts"

RAW_MAP = {
    "lagan_toy": "lagan_toy_1798578689596.jpg",
    "lagan_choyxona": "lagan_choyxona_1798578689107.jpg",
    "lagan_samarqand": "lagan_samarqand_1798578691905.jpg",
    "lagan_fargona": "lagan_fargona_1798578691087.jpg",
    "lagan_kamolon": "lagan_kamolon_1798578700431.jpg",
    "oshpaz_hero": "oshpaz_hero_1798578693364.jpg",
}


def make_logo_badge() -> Path:
    """Create circular white medallion preserving EXACT original logo colors & shape."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CUT_DIR.mkdir(parents=True, exist_ok=True)

    logo_orig_dst = ROOT / "assets" / "kamolon-logo-orig.jpg"
    shutil.copy2(LOGO_SRC, logo_orig_dst)

    im = Image.open(LOGO_SRC).convert("RGBA")
    arr = np.array(im)
    h, w, _ = arr.shape

    # Locate the outer dark circle bounds (exact pixels untouched inside)
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    dark = gray < 200
    ys, xs = np.where(dark)
    cx = (xs.min() + xs.max()) / 2.0
    cy = (ys.min() + ys.max()) / 2.0
    rx = (xs.max() - xs.min()) / 2.0
    ry = (ys.max() - ys.min()) / 2.0
    r_logo = max(rx, ry)

    # Render clean high-res circular white medallion enclosing the untouched original logo
    size = 800
    pad = 22  # crisp white outer margin around the emblem
    target_d = size - 2 * pad

    # Place original centered onto a square canvas with its exact white background
    scale = target_d / (2.0 * r_logo)
    new_w = int(round(w * scale))
    new_h = int(round(h * scale))
    im_scaled = im.resize((new_w, new_h), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    ox = int(round(size / 2.0 - cx * scale))
    oy = int(round(size / 2.0 - cy * scale))
    # Paste strictly WITHOUT color modification
    canvas.paste(im_scaled, (ox, oy))

    # Supersampled smooth anti-aliased circular mask
    ss = 4
    mask_hi = Image.new("L", (size * ss, size * ss), 0)
    draw = ImageDraw.Draw(mask_hi)
    draw.ellipse((0, 0, size * ss - 1, size * ss - 1), fill=255)
    mask = mask_hi.resize((size, size), Image.Resampling.LANCZOS)

    canvas.putalpha(mask)
    out_path = CUT_DIR / "kamolon-logo-badge.png"
    canvas.save(out_path, "PNG")
    print(f"Logo badge saved: {out_path} ({size}x{size}), r_logo={r_logo:.1f}, orig=({cx:.1f},{cy:.1f})")
    return out_path


def fallback_cutout_lagan(im: Image.Image) -> Image.Image:
    """Clean border-floodfill matte for studio light-gray backdrop."""
    rgb = np.array(im.convert("RGB"), dtype=np.float32)
    h, w, _ = rgb.shape

    # Sample background color from the four corners
    corners = np.concatenate([
        rgb[:24, :24].reshape(-1, 3),
        rgb[:24, -24:].reshape(-1, 3),
        rgb[-24:, :24].reshape(-1, 3),
        rgb[-24:, -24:].reshape(-1, 3),
    ], axis=0)
    bg_color = np.median(corners, axis=0)

    diff = np.linalg.norm(rgb - bg_color[None, None, :], axis=2)
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    # Neutral light-gray backdrop (including soft contact shadow under platter)
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]

    # Candidate background pixels: close to bg color OR neutral gray shadow
    is_bg_cand = (diff < 28) | ((sat < 14) & (lum > 155) & (diff < 95))

    # Flood fill only from image borders so white rice / egg whites inside are safe!
    labeled, _ = ndimage.label(is_bg_cand)
    border_labels = set(np.unique(np.concatenate([
        labeled[0, :], labeled[-1, :], labeled[:, 0], labeled[:, -1]
    ])))
    border_labels.discard(0)
    bg_mask = np.isin(labeled, list(border_labels))

    # Refine soft edge band via distance
    fg_mask = ~bg_mask
    fg_mask = ndimage.binary_fill_holes(fg_mask)
    fg_mask = ndimage.binary_opening(fg_mask, iterations=1)

    alpha = fg_mask.astype(np.float32) * 255.0
    # Slight feather (1px) for anti-aliased edge
    alpha_img = Image.fromarray(alpha.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    alpha_arr = np.clip((np.array(alpha_img, dtype=np.float32) - 40) * 1.35, 0, 255).astype(np.uint8)

    out = np.dstack([rgb.astype(np.uint8), alpha_arr])
    return Image.fromarray(out, "RGBA")


def refine_kapgir_holes(im_rgba: Image.Image) -> Image.Image:
    """Clear trapped uniform light-gray background inside the steel skimmer spoon holes."""
    arr = np.array(im_rgba, dtype=np.uint8)
    rgb = arr[:, :, :3].astype(np.float32)
    alpha = arr[:, :, 3]
    h, w, _ = rgb.shape

    # Sample top-left pure backdrop color
    bg = np.array([235.0, 235.0, 235.0])
    # Restrict search to the right-middle region where the slotted spoon sits (avoid white embroidery on hat/teeth!)
    y0, y1 = int(h * 0.44), int(h * 0.64)
    x0, x1 = int(w * 0.56), int(w * 0.86)
    sub = rgb[y0:y1, x0:x1]
    sub_a = alpha[y0:y1, x0:x1]
    sat = sub.max(axis=2) - sub.min(axis=2)
    lum = 0.299 * sub[:, :, 0] + 0.587 * sub[:, :, 1] + 0.114 * sub[:, :, 2]
    # Holes show uniform neutral bright gray backdrop (not bright specular metal streaks)
    hole = (sub_a > 128) & (sat < 10) & (lum > 215) & (lum < 248)
    # Remove tiny noise, keep compact slot blobs
    lbl, n = ndimage.label(hole)
    sizes = ndimage.sum(hole, lbl, range(1, n + 1))
    clean = np.zeros_like(hole)
    for idx, sz in enumerate(sizes, start=1):
        if 15 <= sz <= 2500:
            clean |= (lbl == idx)
    if clean.any():
        dil = ndimage.binary_dilation(clean, iterations=1)
        alpha_sub = sub_a.copy()
        alpha_sub[clean] = 0
        soft_ring = dil & (~clean)
        alpha_sub[soft_ring] = np.minimum(alpha_sub[soft_ring], 110)
        arr[y0:y1, x0:x1, 3] = alpha_sub
        print(f"  Cleared {int(clean.sum())} px across kapgir slots")
    return Image.fromarray(arr, "RGBA")


def trim_and_resize(im: Image.Image, max_w: int, max_h: int, pad: int = 8) -> Image.Image:
    arr = np.array(im)
    alpha = arr[:, :, 3]
    ys, xs = np.where(alpha > 12)
    if len(xs) == 0:
        return im
    x0 = max(0, xs.min() - pad)
    y0 = max(0, ys.min() - pad)
    x1 = min(arr.shape[1], xs.max() + pad + 1)
    y1 = min(arr.shape[0], ys.max() + pad + 1)
    cropped = im.crop((x0, y0, x1, y1))
    cw, ch = cropped.size
    scale = min(max_w / cw, max_h / ch, 1.0)
    if scale < 1.0:
        cropped = cropped.resize((int(round(cw * scale)), int(round(ch * scale))), Image.Resampling.LANCZOS)
    return cropped


def cut_with_rembg_or_fallback(src_path: Path, name: str, rembg_fn, rembg_session) -> Image.Image:
    im = Image.open(src_path).convert("RGB")
    if rembg_fn is not None and rembg_session is not None:
        buf = rembg_fn(im, session=rembg_session, post_process_mask=True)
        if not isinstance(buf, Image.Image):
            from io import BytesIO
            buf = Image.open(BytesIO(buf)).convert("RGBA")
        else:
            buf = buf.convert("RGBA")
        method = "rembg"
    else:
        buf = fallback_cutout_lagan(im)
        method = "fallback"

    if name == "oshpaz_hero":
        buf = refine_kapgir_holes(buf)
        buf = trim_and_resize(buf, 900, 1200, pad=10)
    else:
        buf = trim_and_resize(buf, 900, 900, pad=10)

    print(f"Cutout [{method}]: {name} -> {buf.size}")
    return buf


def build_preview_sheet(paths: list[tuple[str, Path]]) -> Path:
    bg = (58, 6, 13, 255)  # #3A060D dark crimson
    cols, rows = 4, 2
    cell_w, cell_h = 400, 440
    sheet = Image.new("RGBA", (cols * cell_w, rows * cell_h), bg)
    draw = ImageDraw.Draw(sheet)

    for i, (label, p) in enumerate(paths):
        r, c = divmod(i, cols)
        x0, y0 = c * cell_w, r * cell_h
        im = Image.open(p).convert("RGBA")
        im.thumbnail((cell_w - 40, cell_h - 80), Image.Resampling.LANCZOS)
        # Draw subtle dark-orange checkerboard border for slot reference
        draw.rectangle([x0 + 8, y0 + 8, x0 + cell_w - 8, y0 + cell_h - 8], outline=(255, 90, 31, 90), width=2)
        px = x0 + (cell_w - im.width) // 2
        py = y0 + 20 + (cell_h - 70 - im.height) // 2
        sheet.alpha_composite(im, (px, py))
        draw.text((x0 + 20, y0 + cell_h - 40), label, fill=(255, 244, 224, 255))

    out = CUT_DIR / "preview_cutouts.jpg"
    sheet.convert("RGB").save(out, "JPEG", quality=92)
    print(f"Preview sheet saved: {out}")
    return out


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CUT_DIR.mkdir(parents=True, exist_ok=True)

    rembg_fn = None
    rembg_session = None
    try:
        from rembg import new_session, remove
        rembg_fn = remove
        # u2net is lightweight, fast, and reliable on food/portraits
        rembg_session = new_session("u2net")
        print("Using rembg (u2net)")
    except Exception as exc:
        print(f"rembg unavailable ({exc}); using studio matte fallback")

    items: list[tuple[str, Path]] = []
    logo_badge = make_logo_badge()
    items.append(("kamolon-logo-badge", logo_badge))

    for name, fname in RAW_MAP.items():
        src = ARTIFACT_DIR / fname
        if not src.exists():
            raise FileNotFoundError(f"Missing generated asset: {src}")
        raw_dst = RAW_DIR / f"{name}.jpg"
        shutil.copy2(src, raw_dst)
        cut = cut_with_rembg_or_fallback(raw_dst, name, rembg_fn, rembg_session)
        out_path = CUT_DIR / f"{name}.png"
        cut.save(out_path, "PNG")
        items.append((name, out_path))

    build_preview_sheet(items)


if __name__ == "__main__":
    main()
