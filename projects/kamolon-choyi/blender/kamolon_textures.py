#!/usr/bin/env python3
"""High-craft procedural PBR texture & Playfair Display editorial typography generator.

Upgrades:
- Guaranteed real Playfair Display + DM Sans variable TTFs from Google Fonts GitHub repo
  (raises RuntimeError if Playfair cannot be downloaded/loaded when require_playfair=True)
- Exact Uzbek spelling: KAHRABO AROMA (no glow/blur halos, razor-sharp editorial layout)
- 2048x2048 organic cellular teardrop orange pulp albedo/bump/roughness (zero plastic glare)
- Steeped botanical forest-emerald mint leaf albedo/bump with realistic herringbone veins
- --typo-only mode runs with pure Pillow (no numpy/scipy needed for local typography QA)
"""
from __future__ import annotations

import argparse
import math
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PLAYFAIR_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf"
DMSANS_URL = "https://raw.githubusercontent.com/google/fonts/main/ofl/dmsans/DMSans%5Bopsz%2Cwght%5D.ttf"

TYPO_SPECS = {
    "ch0": {
        "kicker": "QISH MAVSUMI",
        "kicker_color": "#8A561B",
        "sub": "MAXSUS RETSEPT",
        "sub_color": "#382416",
        "accent": "#C88E35",
        "lines": [("KAMOLON", "#1D1510", 290), ("CHOYI", "#AF701C", 320)],
        "y_center": 760,
        "orbit_color": "#C88E35",
        "orbit_alpha": 68,
    },
    "ch1": {
        "kicker": "01 · SHISHA CHOYNAK",
        "kicker_color": "#F2DFC2",
        "sub": "BUG' BILAN ISITISH",
        "sub_color": "#E6CFAF",
        "accent": "#E6B458",
        "lines": [("ISITMA", "#FAF0DF", 410)],
        "y_center": 740,
        "orbit_color": "#E6B458",
        "orbit_alpha": 68,
    },
    "ch2": {
        "kicker": "02 · APELSIN · 4 BO'LAK",
        "kicker_color": "#3B2210",
        "sub": "TOZA SITRUS",
        "sub_color": "#3B2210",
        "accent": "#C95D12",
        "lines": [("50g", "#BE4E0C", 560)],
        "y_center": 740,
        "orbit_color": "#BE4E0C",
        "orbit_alpha": 60,
    },
    "ch3": {
        "kicker": "03 · YANGI YALPIZ",
        "kicker_color": "#E8C374",
        "sub": "YENGIL EZISH",
        "sub_color": "#E6EEE8",
        "accent": "#66C88B",
        "lines": [("3g", "#EFF8F2", 580)],
        "y_center": 740,
        "orbit_color": "#66C88B",
        "orbit_alpha": 64,
    },
    "ch4a": {
        "kicker": "04 · LIMON FRESH",
        "kicker_color": "#FFF0CE",
        "sub": "YANGI SHARBAT",
        "sub_color": "#FFE8B8",
        "accent": "#F2C962",
        "lines": [("30ml", "#FFF6E2", 495)],
        "y_center": 740,
        "orbit_color": "#F2C962",
        "orbit_alpha": 64,
    },
    "ch4b": {
        "kicker": "04 · SHAKAR SIROPI",
        "kicker_color": "#FFF0D6",
        "sub": "YUMSHOQ SHIRINLIK",
        "sub_color": "#F4DAB4",
        "accent": "#EEB964",
        "lines": [("30ml", "#FFF5E4", 495)],
        "y_center": 740,
        "orbit_color": "#EEB964",
        "orbit_alpha": 64,
    },
    "ch4c": {
        "kicker": "04 · APELSIN SIROPI",
        "kicker_color": "#FFEAD0",
        "sub": "SITRUS MUATTARI",
        "sub_color": "#FFD8AE",
        "accent": "#F59E4A",
        "lines": [("45ml", "#FFF3E0", 495)],
        "y_center": 740,
        "orbit_color": "#F59E4A",
        "orbit_alpha": 64,
    },
    "ch4d": {
        "kicker": "04 · QULUPNAY PYURESI",
        "kicker_color": "#FFE2E6",
        "sub": "YOQUT RANG",
        "sub_color": "#F8CED5",
        "accent": "#EC7A8A",
        "lines": [("30ml", "#FFF1F4", 495)],
        "y_center": 740,
        "orbit_color": "#EC7A8A",
        "orbit_alpha": 64,
    },
    "ch5": {
        "kicker": "05 · ARALASHTIRISH",
        "kicker_color": "#4A311C",
        "sub": "BAR QOSHIG'I BILAN",
        "sub_color": "#382414",
        "accent": "#B67728",
        "lines": [("TA'M", "#2A190E", 500)],
        "y_center": 740,
        "orbit_color": "#B67728",
        "orbit_alpha": 60,
    },
    "ch6": {
        "kicker": "06 · EARL GREY",
        "kicker_color": "#E6BE6E",
        "sub": "BERGAMOT CHOYI",
        "sub_color": "#E6EFE8",
        "accent": "#D4A858",
        "lines": [("5g", "#F4EFE4", 580)],
        "y_center": 740,
        "orbit_color": "#D4A858",
        "orbit_alpha": 64,
    },
    "ch7": {
        "kicker": "07 · QAYNOQ SUV",
        "kicker_color": "#FFE6C8",
        "sub": "TO'LIQ DAMLASH",
        "sub_color": "#F4D6B4",
        "accent": "#EEB056",
        "lines": [("QAYNOQ", "#FFF4E2", 370)],
        "y_center": 740,
        "orbit_color": "#EEB056",
        "orbit_alpha": 64,
    },
    "ch8": {
        "kicker": "08 · BUG' BILAN ARALASHTIRISH",
        "kicker_color": "#F6E2C4",
        "sub": "KAHRABO AROMA",
        "sub_color": "#EBC89A",
        "accent": "#E8B45E",
        "lines": [("BUG'", "#FFF6E6", 620)],
        "y_center": 720,
        "orbit_color": "#EBC274",
        "orbit_alpha": 64,
    },
    "ch9a": {
        "kicker": "09 · SHAMLI TAGLIKDA",
        "kicker_color": "#F4D498",
        "sub": "ISSIQ SERVIS",
        "sub_color": "#EEDCB8",
        "accent": "#E6B050",
        "lines": [("KAMOLON", "#FFF3DE", 320)],
        "y_center": 740,
        "orbit_color": "#E6B050",
        "orbit_alpha": 68,
    },
}


def hex_rgba(hex_str: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def _download_file(url: str, dst: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "MotionStudio/1.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = resp.read()
    if len(data) < 30000:
        raise RuntimeError(f"Font download too small ({len(data)} bytes) from {url}")
    dst.write_bytes(data)


def fetch_fonts(fonts_dir: Path, require_playfair: bool = True) -> dict[str, Path]:
    fonts_dir.mkdir(parents=True, exist_ok=True)
    pf_path = fonts_dir / "PlayfairDisplay-VF.ttf"
    dm_path = fonts_dir / "DMSans-VF.ttf"

    for name, url, path in (
        ("PlayfairDisplay", PLAYFAIR_URL, pf_path),
        ("DMSans", DMSANS_URL, dm_path),
    ):
        if not (path.exists() and path.stat().st_size > 30000):
            try:
                _download_file(url, path)
                print(f"[FONT] downloaded {path.name} ({path.stat().st_size // 1024} KB)", flush=True)
            except Exception as e:
                if name == "PlayfairDisplay" and require_playfair:
                    raise RuntimeError(f"Required Playfair Display font download failed: {e}") from e
                print(f"[FONT] warning {name}: {e}", flush=True)
        else:
            print(f"[FONT] cached {path.name} ({path.stat().st_size // 1024} KB)", flush=True)

    if require_playfair and not pf_path.exists():
        raise RuntimeError("PlayfairDisplay-VF.ttf missing")
    return {"playfair": pf_path, "dmsans": dm_path}


def load_var_font(path: Path, size: int, weight: int, opsz: int | None = None) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(path), size)
    if hasattr(font, "get_variation_axes") and hasattr(font, "set_variation_by_axes"):
        try:
            axes = font.get_variation_axes()
            if axes:
                vals = []
                for ax in axes:
                    ax_name = ax.get("name", b"")
                    if isinstance(ax_name, str):
                        ax_name = ax_name.encode("utf-8", errors="ignore")
                    lo, hi, default = ax["minimum"], ax["maximum"], ax["default"]
                    if b"Weight" in ax_name or b"wght" in ax_name:
                        vals.append(max(lo, min(hi, float(weight))))
                    elif (b"Optical" in ax_name or b"opsz" in ax_name) and opsz is not None:
                        vals.append(max(lo, min(hi, float(opsz))))
                    else:
                        vals.append(float(default))
                font.set_variation_by_axes(vals)
        except Exception as e:
            print(f"[FONT] variation warning on {path.name}: {e}", flush=True)
    return font


def draw_tracked(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, fill, tracking: float = 0.0):
    if not text:
        return
    advs = [draw.textlength(ch, font=font) for ch in text]
    total_w = sum(advs) + tracking * max(0, len(text) - 1)
    bbox = draw.textbbox((0, 0), text, font=font)
    h = bbox[3] - bbox[1]
    x = cx - total_w * 0.5
    y = cy - h * 0.5 - bbox[1]
    for ch, adv in zip(text, advs):
        draw.text((x, y), ch, font=font, fill=fill)
        x += adv + tracking


def draw_centered_text(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((cx - tw * 0.5 - bbox[0], cy - th * 0.5 - bbox[1]), text, font=font, fill=fill)


def draw_orbital_ring(
    img: Image.Image,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    angle_deg: float,
    color_hex: str,
    alpha: int = 64,
    width: int = 3,
) -> Image.Image:
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    pts = []
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    for i in range(241):
        t = (i / 240.0) * 2.0 * math.pi
        px = rx * math.cos(t)
        py = ry * math.sin(t)
        pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
    od.line(pts, fill=hex_rgba(color_hex, alpha), width=width, joint="curve")
    return Image.alpha_composite(img, overlay)


def gen_typo_plate(out_dir: Path, chapter_id: str, fonts: dict[str, Path]) -> Path:
    spec = TYPO_SPECS[chapter_id]
    W = H = 2048
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    # Ultra-fine golden editorial orbital lines behind giant serif headline
    img = draw_orbital_ring(
        img, W * 0.5, spec["y_center"] + 15, 860, 275, -11.5,
        spec["orbit_color"], alpha=spec["orbit_alpha"], width=3,
    )
    img = draw_orbital_ring(
        img, W * 0.5, spec["y_center"] + 30, 745, 205, 8.0,
        spec["orbit_color"], alpha=int(spec["orbit_alpha"] * 0.55), width=2,
    )

    draw = ImageDraw.Draw(img)
    cx = W * 0.5

    # Razor-sharp editorial eyebrow + hairline + KAHRABO AROMA (zero blur halo!)
    fk = load_var_font(fonts["dmsans"], 46, weight=700, opsz=36)
    draw_tracked(draw, cx, 260, spec["kicker"], fk, hex_rgba(spec["kicker_color"], 255), tracking=12)
    draw.rectangle([cx - 88, 318, cx + 88, 322], fill=hex_rgba(spec["accent"], 235))
    fs = load_var_font(fonts["dmsans"], 40, weight=500, opsz=32)
    draw_tracked(draw, cx, 378, spec["sub"], fs, hex_rgba(spec["sub_color"], 240), tracking=16)

    # Giant high-contrast luxury Playfair Display Black headline behind teapot & lid
    big_lines = spec["lines"]
    total_h = sum(sz * 0.88 for _, _, sz in big_lines)
    cur_y = spec["y_center"] - total_h * 0.5
    pf_path = fonts["playfair"]

    for txt, col_hex, sz in big_lines:
        f = load_var_font(pf_path, sz, weight=850)
        bbox = draw.textbbox((0, 0), txt, font=f)
        tw = bbox[2] - bbox[0]
        if tw > W * 0.84:
            sz = int(sz * (W * 0.84 / tw))
            f = load_var_font(pf_path, sz, weight=850)
        line_cy = cur_y + sz * 0.44
        # Crisp clean solid editorial fill — zero fuzzy drop shadow
        draw_centered_text(draw, cx, line_cy, txt, f, hex_rgba(col_hex, 255))
        cur_y += sz * 0.88

    axes = load_var_font(pf_path, 48, weight=850).get_variation_axes() if hasattr(ImageFont.FreeTypeFont, "get_variation_axes") else []
    print(f"[TYPO] {chapter_id} -> PlayfairDisplay loaded={pf_path.name} axes={[a['name'] for a in axes]} sub='{spec['sub']}'", flush=True)

    out_path = out_dir / f"typo_{chapter_id}.png"
    img.save(out_path)
    return out_path


# ---------------------------------------------------------------------------
# High-craft procedural PBR maps (numpy + scipy imported lazily)
# ---------------------------------------------------------------------------

def gen_orange_flesh(out_dir: Path, size: int = 2048) -> None:
    """Realistic 2048x2048 organic orange cross-section with irregular teardrop juice vesicles."""
    import numpy as np
    from scipy.ndimage import gaussian_filter

    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    nx = (xx / (size - 1)) * 2.0 - 1.0
    ny = (yy / (size - 1)) * 2.0 - 1.0
    r = np.sqrt(nx * nx + ny * ny)
    theta = np.arctan2(ny, nx)

    rng = np.random.default_rng(42)
    # Domain warp fields so nothing looks like sterile math sine waves
    warp_a = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 26.0)
    warp_r = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 22.0)
    fine_n = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 2.0)
    med_n = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 7.5)
    pulp_grain = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 3.6)

    # 10 slightly irregular organic citrus wedges with per-wedge tint variation
    n_seg = 10
    tw = theta + 0.045 * warp_a
    rw = r + 0.018 * warp_r
    seg_f = ((tw + math.pi) / (2.0 * math.pi)) * n_seg
    seg_idx = np.mod(np.floor(seg_f + 0.5).astype(np.int32), n_seg)
    seg_dist = np.abs(seg_f - np.round(seg_f))

    # Slight organic thickness variation in translucent radial septa (membranes)
    mem_w = 0.026 + 0.012 * np.clip(med_n * 0.5 + 0.5, 0.0, 1.0)
    membrane = np.clip(1.0 - seg_dist / mem_w, 0.0, 1.0) ** 1.35
    # Membrane softens and blends into pulp edges naturally
    membrane *= np.clip((rw - 0.05) / 0.04, 0.0, 1.0) * np.clip((0.86 - rw) / 0.04, 0.0, 1.0)

    # Organic teardrop juice vesicles: anisotropic stretched noise along radius inside each wedge
    polar_x = np.cos(tw * 1.0) * rw * 42.0 + warp_a * 2.2
    polar_y = np.sin(tw * 1.0) * rw * 42.0 + warp_r * 2.2
    # Radial elongated cellular sacs via high-frequency angular modulation + warped r
    sac_ang = np.sin(tw * 155.0 + pulp_grain * 4.8 + rw * 24.0) * 0.5 + 0.5
    sac_rad = np.sin(rw * 78.0 + fine_n * 3.8 + np.cos(tw * 48.0) * 1.1) * 0.5 + 0.5
    sac_cells = np.clip((sac_ang ** 0.7) * (0.42 + 0.58 * sac_rad), 0.0, 1.0)
    # Soft glossy juice sac highlights between pale translucent sac walls
    sac_wall = np.clip(1.0 - np.abs(sac_ang - 0.5) * 3.2, 0.0, 1.0) * 0.25
    vesicles = np.clip(0.28 + 0.62 * sac_cells + 0.14 * fine_n, 0.0, 1.0)

    # Per-wedge natural hue variation (steeped warm tangerine to deep burnt orange)
    wedge_lut = np.array([-0.04, 0.03, -0.02, 0.05, 0.01, -0.05, 0.02, 0.04, -0.01, -0.03], dtype=np.float32)
    w_var = wedge_lut[seg_idx]

    # Fibrous pith ring + soft spongy center core + deep dimpled peel rind border
    pith_noise = np.clip(0.65 + 0.45 * med_n + 0.25 * fine_n, 0.0, 1.2)
    center_pith = np.clip(1.0 - rw / 0.125, 0.0, 1.0) ** 1.45 * pith_noise
    outer_pith = np.exp(-((rw - 0.855) / 0.058) ** 2) * np.clip(0.75 + 0.35 * med_n, 0.0, 1.0)
    # Thin spongy white pith tendrils extending inward along wedge walls
    inner_pith_fade = np.clip((rw - 0.74) / 0.12, 0.0, 1.0) * membrane * 0.85
    pith_amt = np.clip(center_pith * 0.90 + outer_pith * 0.92 + inner_pith_fade, 0.0, 1.0)

    rind_mask = np.clip((rw - 0.902) / 0.030, 0.0, 1.0)
    # Darker crevice right inside pith-to-pulp transition for authentic realism
    pulp_edge_ao = 1.0 - 0.14 * np.exp(-((rw - 0.815) / 0.028) ** 2) - 0.18 * (membrane ** 1.8) * (1.0 - inner_pith_fade)

    # Rich natural steeped burnt-tangerine pulp (zero neon yellow!)
    pulp_r = np.clip((0.86 + 0.09 * vesicles + w_var * 0.6) * pulp_edge_ao, 0.0, 1.0)
    pulp_g = np.clip((0.28 + 0.16 * vesicles + w_var * 0.8 - 0.04 * rw) * pulp_edge_ao, 0.0, 1.0)
    pulp_b = np.clip(0.025 + 0.040 * (vesicles ** 2) + 0.02 * sac_wall, 0.0, 1.0)

    # Blend translucent cream-orange radial membrane lines
    mem_amt = np.clip(membrane * 0.68, 0.0, 1.0)
    mr_c, mg_c, mb_c = 0.93, 0.78, 0.56
    col_r = pulp_r * (1.0 - mem_amt) + mr_c * mem_amt
    col_g = pulp_g * (1.0 - mem_amt) + mg_c * mem_amt
    col_b = pulp_b * (1.0 - mem_amt) + mb_c * mem_amt

    # Warm fibrous ivory pith (NOT bleached sterile white)
    pr, pg, pb = 0.92, 0.84, 0.69
    col_r = col_r * (1.0 - pith_amt) + pr * pith_amt
    col_g = col_g * (1.0 - pith_amt) + pg * pith_amt
    col_b = col_b * (1.0 - pith_amt) + pb * pith_amt

    # Natural deep orange outer peel rind
    rr = np.clip(0.75 + 0.06 * fine_n, 0.0, 1.0)
    rg = np.clip(0.28 + 0.04 * med_n, 0.0, 1.0)
    rb = np.clip(0.025 + 0.015 * fine_n, 0.0, 1.0)
    col_r = col_r * (1.0 - rind_mask) + rr * rind_mask
    col_g = col_g * (1.0 - rind_mask) + rg * rind_mask
    col_b = col_b * (1.0 - rind_mask) + rb * rind_mask

    albedo = np.clip(np.stack([col_r, col_g, col_b], axis=-1) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(albedo, "RGB").save(out_dir / "orange_flesh_albedo.png")

    bump = np.clip(
        0.42 + 0.34 * sac_cells + 0.14 * membrane + 0.12 * outer_pith + 0.08 * fine_n - 0.08 * rind_mask,
        0.0, 1.0,
    )
    Image.fromarray((bump * 255).astype(np.uint8), "L").save(out_dir / "orange_flesh_bump.png")

    # Calibrated non-plastic roughness: moist pulp 0.38-0.46, spongy pith 0.68-0.76, rind 0.48
    rough = np.clip(0.38 + 0.08 * (1.0 - vesicles) + 0.32 * pith_amt + 0.14 * mem_amt + 0.10 * rind_mask, 0.36, 0.80)
    Image.fromarray((rough * 255).astype(np.uint8), "L").save(out_dir / "orange_flesh_rough.png")


def gen_orange_peel(out_dir: Path, size: int = 1024) -> None:
    """Deep natural orange peel with dense oil-gland pores (zero shiny plastic look)."""
    import numpy as np
    from scipy.ndimage import gaussian_filter

    rng = np.random.default_rng(7)
    raw = rng.standard_normal((size, size)).astype(np.float32)
    dimples_lo = gaussian_filter(raw, 4.2, mode="wrap")
    dimples_hi = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 1.5, mode="wrap")
    macro = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 20.0, mode="wrap")
    pores = np.clip(1.0 - np.abs(dimples_lo) * 1.55, 0.0, 1.0)
    bump = np.clip(0.54 + 0.24 * dimples_lo + 0.22 * dimples_hi - 0.26 * pores, 0.0, 1.0)

    r = np.clip(0.76 + 0.06 * macro + 0.04 * dimples_lo - 0.07 * pores, 0.0, 1.0)
    g = np.clip(0.29 + 0.04 * macro + 0.05 * dimples_lo - 0.04 * pores, 0.0, 1.0)
    b = np.clip(0.025 + 0.015 * dimples_hi, 0.0, 1.0)
    Image.fromarray((np.stack([r, g, b], axis=-1) * 255).astype(np.uint8), "RGB").save(out_dir / "orange_peel_albedo.png")
    Image.fromarray((bump * 255).astype(np.uint8), "L").save(out_dir / "orange_peel_bump.png")


def gen_mint_leaf(out_dir: Path, size: int = 1024) -> None:
    """Steeped botanical forest-emerald mint leaf with quilted herringbone veins."""
    import numpy as np
    from scipy.ndimage import gaussian_filter

    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)
    du = u - 0.5

    rng = np.random.default_rng(19)
    micro = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 2.2)
    macro = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 18.0)

    midrib = np.exp(-(du / (0.018 * (1.15 - 0.65 * v))) ** 2)
    vein_coord = v * 12.0 - np.abs(du) * 10.0 + 0.30 * np.sin(np.abs(du) * 6.5)
    vein_dist = np.abs(vein_coord - np.round(vein_coord))
    side_veins = np.exp(-(vein_dist / 0.082) ** 2) * np.clip(1.0 - np.abs(du) * 1.65, 0.0, 1.0)
    pillow = (np.sin(vein_coord * math.pi) ** 2) * np.clip(1.0 - np.abs(du) * 1.75, 0.0, 1.0)

    vein_amt = np.clip(midrib * 0.92 + side_veins * 0.55, 0.0, 1.0)
    edge_darken = np.clip(np.abs(du) * 1.65, 0.0, 1.0) * 0.08

    # Rich realistic dark botanical steeped green (zero neon!)
    r = 0.055 + 0.095 * vein_amt + 0.025 * macro + 0.015 * micro - edge_darken * 0.4
    g = 0.245 + 0.145 * vein_amt + 0.055 * pillow + 0.040 * macro + 0.015 * micro - edge_darken
    b = 0.070 + 0.055 * vein_amt + 0.015 * macro

    albedo = np.clip(np.stack([r, g, b], axis=-1) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(albedo, "RGB").save(out_dir / "mint_leaf_albedo.png")

    bump = np.clip(0.32 + 0.44 * pillow + 0.34 * vein_amt + 0.08 * micro, 0.0, 1.0)
    Image.fromarray((bump * 255).astype(np.uint8), "L").save(out_dir / "mint_leaf_bump.png")


def gen_walnut_wood(out_dir: Path, size: int = 1024) -> None:
    import numpy as np
    from scipy.ndimage import gaussian_filter

    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / size
    v = yy / size
    rng = np.random.default_rng(103)
    n1 = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), (24.0, 4.0), mode="wrap")
    n2 = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), (10.0, 1.5), mode="wrap")
    rings = np.sin((u * 18.0 + n1 * 3.8 + 0.4 * np.sin(v * 6.28)) * math.pi) * 0.5 + 0.5
    grain = np.clip(0.25 + 0.55 * rings + 0.25 * n2, 0.0, 1.0)
    r = 0.13 + 0.22 * grain
    g = 0.065 + 0.11 * grain
    b = 0.032 + 0.055 * grain
    Image.fromarray((np.clip(np.stack([r, g, b], axis=-1), 0, 1) * 255).astype(np.uint8), "RGB").save(out_dir / "walnut_wood.png")
    Image.fromarray((grain * 255).astype(np.uint8), "L").save(out_dir / "walnut_wood_bump.png")


def generate_all(out_dir: Path, chapters: list[str] | None = None, typo_only: bool = False) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    if not typo_only:
        gen_orange_flesh(out_dir, size=2048)
        gen_orange_peel(out_dir, size=1024)
        gen_mint_leaf(out_dir, size=1024)
        gen_walnut_wood(out_dir, size=1024)
    fonts = fetch_fonts(out_dir / "fonts", require_playfair=True)
    targets = chapters or list(TYPO_SPECS.keys())
    for ch in targets:
        if ch in TYPO_SPECS:
            gen_typo_plate(out_dir, ch, fonts)
    print(f"[TEX] done typo_only={typo_only} chapters={targets} in {out_dir}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--chapters", nargs="*", default=None)
    ap.add_argument("--typo-only", action="store_true")
    args = ap.parse_args()
    generate_all(Path(args.out), args.chapters, typo_only=args.typo_only)


if __name__ == "__main__":
    main()
