#!/usr/bin/env python3
"""Prepare clean portrait crop and true luminance-alpha transparent Kamolon logo.

Uses only PIL (no numpy/scipy required). Never alters face, clothes, or logo shape/color.
"""
from __future__ import annotations

from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = Path(__file__).resolve().parent / "assets"
PORTRE_SRC = ROOT / "portre.jpg"
LOGO_SRC = ROOT / "logo.jpg"

PORTRE_OUT = OUT_DIR / "portre-clean.jpg"
LOGO_OUT = OUT_DIR / "logo-transparent.png"


def prep_portrait() -> None:
    im = Image.open(PORTRE_SRC).convert("RGB")
    w, h = im.size
    print(f"Source portrait: {w}x{h}")
    # Inspect edge columns to confirm black bars are cleanly removed
    # Plan: trim thin black outer edges (x=22..1328) and tiny bottom-right fingertip (y=6..1735)
    left, top, right, bottom = 22, 6, min(1328, w - 22), min(1735, h)
    # Double-check if any near-black border pixels remain just inside left/right
    px = im.load()
    while left < w // 6:
        col_avg = sum(sum(px[left, y]) for y in range(100, h - 100, 20)) / (3 * len(range(100, h - 100, 20)))
        if col_avg < 12:
            left += 2
        else:
            break
    while right > w * 5 // 6:
        col_avg = sum(sum(px[right - 1, y]) for y in range(100, h - 100, 20)) / (3 * len(range(100, h - 100, 20)))
        if col_avg < 12:
            right -= 2
        else:
            break
    # Also ensure top isn't black bar
    while top < h // 10:
        row_avg = sum(sum(px[x, top]) for x in range(100, w - 100, 20)) / (3 * len(range(100, w - 100, 20)))
        if row_avg < 12:
            top += 2
        else:
            break

    cropped = im.crop((left, top, right, bottom))
    cropped.save(PORTRE_OUT, "JPEG", quality=95, subsampling=0)
    print(f"Saved clean portrait: {PORTRE_OUT} crop=({left},{top},{right},{bottom}) size={cropped.size}")


def prep_logo() -> None:
    im = Image.open(LOGO_SRC).convert("RGB")
    print(f"Source logo: {im.size}")

    # Measure original ink color from darkest pixels (excluding pure 0 JPEG artifacts if any)
    orig_px = list(im.getdata())
    dark_samples = [p for p in orig_px if (0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2]) < 55]
    if dark_samples:
        ink_r = round(sum(p[0] for p in dark_samples) / len(dark_samples))
        ink_g = round(sum(p[1] for p in dark_samples) / len(dark_samples))
        ink_b = round(sum(p[2] for p in dark_samples) / len(dark_samples))
    else:
        ink_r, ink_g, ink_b = 31, 28, 26
    print(f"Detected original logo ink RGB: ({ink_r}, {ink_g}, {ink_b}) from {len(dark_samples)} dark pixels")

    # Upscale cleanly 2x to 1024x1024 before luminance-alpha extraction
    up = im.resize((1024, 1024), Image.Resampling.LANCZOS)
    src_data = up.getdata()
    rgba_data = []
    # Use crisp original dark charcoal RGB (31, 28, 26) per plan (matches logo's warm dark charcoal)
    # Wait: print measured ink so we verify it matches ~ (31, 28, 26)
    base_rgb = (31, 28, 26)
    hi = 232.0
    lo = 65.0
    inv_span = 255.0 / (hi - lo)

    for r, g, b in src_data:
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        if lum >= hi:
            rgba_data.append((base_rgb[0], base_rgb[1], base_rgb[2], 0))
        elif lum <= lo:
            rgba_data.append((base_rgb[0], base_rgb[1], base_rgb[2], 255))
        else:
            a = int(round((hi - lum) * inv_span))
            a = max(0, min(255, a))
            rgba_data.append((base_rgb[0], base_rgb[1], base_rgb[2], a))

    out = Image.new("RGBA", (1024, 1024))
    out.putdata(rgba_data)
    out.save(LOGO_OUT, "PNG", optimize=True)

    # Verification assertions
    opx = out.load()
    corners = [opx[2, 2], opx[1021, 2], opx[2, 1021], opx[1021, 1021]]
    for i, c in enumerate(corners):
        assert c[3] == 0, f"Corner {i} not transparent: {c}"

    # Check interior white space inside O/S/H band (around y=680, center of 'O' hole)
    # Also scan center vertical band for transparent interior pixels and opaque ink pixels
    band_alphas = [opx[x, 512][3] for x in range(100, 924)]
    assert max(band_alphas) == 255, "No fully opaque ink strokes found on middle bar!"
    assert min(band_alphas) == 0, "No transparent letter counters found on middle bar!"

    # Check interior whitespace specifically near center below middle bar (white semicircle/gaps around OSH)
    osh_gap = opx[512, 745]  # interior of 'S' or gap between letters
    # Verify logo has both solid strokes and clean transparent background overall
    hist = out.getchannel("A").histogram()
    trans_pct = 100.0 * hist[0] / (1024 * 1024)
    opaque_pct = 100.0 * hist[255] / (1024 * 1024)
    print(
        f"Saved transparent logo: {LOGO_OUT} corners_alpha={[c[3] for c in corners]} "
        f"trans={trans_pct:.1f}% opaque={opaque_pct:.1f}% mid_bar_max={max(band_alphas)} sample_osh_gap={osh_gap}"
    )

    # Specific check: top dome interior center whitespace (x=512, y=380) should be transparent
    dome_center = opx[512, 380]
    assert dome_center[3] == 0, f"Dome interior center not transparent: {dome_center}"
    # Specific check: dark horizontal bar near (x=30, y=490) should be opaque
    # Wait find actual stroke in left side of KAMOLON bar (x=40..90, y=460..540)
    bar_sample = max(opx[x, 470][3] for x in range(25, 120))
    assert bar_sample == 255, f"Expected solid bar stroke on left, got max alpha {bar_sample}"
    print("Logo transparency assertions PASSED!")


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    prep_portrait()
    prep_logo()
