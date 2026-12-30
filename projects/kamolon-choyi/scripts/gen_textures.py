#!/usr/bin/env python3
"""Generate crisp procedural PBR textures (orange flesh/peel, mint leaf, walnut wood)
and giant 2048x2048 RGBA editorial typography plates for 3D glass refraction in Blender.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter

OUT_DIR = Path("/tmp/kamolon_render/textures")

FONT_BEBAS_BOLD = "/usr/share/fonts/opentype/bebas-neue/BebasNeue-Bold.otf"
FONT_BEBAS_REG = "/usr/share/fonts/opentype/bebas-neue/BebasNeue-Regular.otf"
FONT_INTER_BOLD = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FONT_INTER_EXTRABOLD = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_INTER_DISP_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FONT_INTER_DISP_BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
FONT_INTER_DISP_MED = "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"


def find_font(preferred: list[str]) -> str:
    for p in preferred:
        if Path(p).exists():
            return p
    raise FileNotFoundError(f"None of fonts found: {preferred}")


def gen_orange_flesh(size: int = 1024) -> None:
    """Realistic juicy orange cross-section: outer orange rind, ivory pith, 10 segmented pulp wedges."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    nx = (xx / (size - 1)) * 2.0 - 1.0
    ny = (yy / (size - 1)) * 2.0 - 1.0
    r = np.sqrt(nx * nx + ny * ny)
    theta = np.arctan2(ny, nx)  # -pi..pi

    rng = np.random.default_rng(42)
    noise_hi = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 2.2)
    noise_ves = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 4.5)

    # Radial juice vesicles (elongated along radius)
    ves_pattern = np.sin(r * 145.0 + noise_ves * 3.5) * 0.5 + 0.5
    ves_ang = np.sin(theta * 140.0 + noise_hi * 4.0) * 0.5 + 0.5
    vesicles = np.clip(0.35 + 0.65 * (ves_pattern * 0.65 + ves_ang * 0.35), 0.0, 1.0)

    # 10 segment membranes
    n_seg = 10
    seg_phase = (theta + math.pi) / (2.0 * math.pi) * n_seg
    seg_dist = np.abs(seg_phase - np.round(seg_phase))  # 0 at divider
    # Slight organic curvature
    seg_dist = seg_dist + 0.015 * np.sin(r * 9.0 + np.round(seg_phase) * 1.7)
    membrane = np.clip(1.0 - np.abs(seg_dist) / 0.036, 0.0, 1.0)
    membrane = membrane * (r > 0.06) * (r < 0.87)

    # Center pith + outer pith ring + outer rind
    center_pith = np.clip(1.0 - r / 0.11, 0.0, 1.0) ** 1.6
    outer_pith = np.exp(-((r - 0.86) / 0.052) ** 2)
    rind_mask = np.clip((r - 0.90) / 0.035, 0.0, 1.0)

    pith_amt = np.clip(center_pith * 0.92 + outer_pith * 0.92 + membrane * 0.78, 0.0, 1.0)

    # Base juicy pulp color (deep rich tangerine to bright amber-orange highlights)
    pulp_r = 0.96 + 0.04 * vesicles + 0.02 * noise_hi
    pulp_g = 0.30 + 0.20 * vesicles - 0.05 * r + 0.02 * noise_ves
    pulp_b = 0.02 + 0.03 * (vesicles ** 2)

    # Cream pith color
    pr, pg, pb = 0.97, 0.91, 0.77
    # Outer orange peel edge
    rr, rg, rb = 0.91, 0.38, 0.03

    col_r = pulp_r * (1.0 - pith_amt) + pr * pith_amt
    col_g = pulp_g * (1.0 - pith_amt) + pg * pith_amt
    col_b = pulp_b * (1.0 - pith_amt) + pb * pith_amt

    col_r = col_r * (1.0 - rind_mask) + rr * rind_mask
    col_g = col_g * (1.0 - rind_mask) + rg * rind_mask
    col_b = col_b * (1.0 - rind_mask) + rb * rind_mask

    albedo = np.stack([col_r, col_g, col_b], axis=-1)
    albedo = np.clip(albedo * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(albedo, "RGB").save(OUT_DIR / "orange_flesh_albedo.png")

    bump = np.clip(0.42 + 0.38 * vesicles - 0.25 * membrane + 0.14 * outer_pith + 0.06 * noise_hi, 0.0, 1.0)
    Image.fromarray((bump * 255).astype(np.uint8), "L").save(OUT_DIR / "orange_flesh_bump.png")

    rough = np.clip(0.11 + 0.26 * pith_amt + 0.14 * rind_mask + 0.06 * (1.0 - vesicles), 0.06, 0.65)
    Image.fromarray((rough * 255).astype(np.uint8), "L").save(OUT_DIR / "orange_flesh_rough.png")


def gen_orange_peel(size: int = 1024) -> None:
    """Authentic dimpled citrus peel skin."""
    rng = np.random.default_rng(7)
    raw = rng.standard_normal((size, size)).astype(np.float32)
    dimples_lo = gaussian_filter(raw, 4.0, mode="wrap")
    dimples_hi = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 1.6, mode="wrap")
    # Invert sharp peaks to make oil-gland pores
    pores = np.clip(1.0 - np.abs(dimples_lo) * 1.45, 0.0, 1.0)
    bump = np.clip(0.55 + 0.28 * dimples_lo + 0.18 * dimples_hi - 0.22 * pores, 0.0, 1.0)

    r = np.clip(0.92 + 0.06 * dimples_lo - 0.05 * pores, 0.0, 1.0)
    g = np.clip(0.39 + 0.08 * dimples_lo - 0.04 * pores, 0.0, 1.0)
    b = np.clip(0.03 + 0.02 * dimples_hi, 0.0, 1.0)
    Image.fromarray((np.stack([r, g, b], axis=-1) * 255).astype(np.uint8), "RGB").save(OUT_DIR / "orange_peel_albedo.png")
    Image.fromarray((bump * 255).astype(np.uint8), "L").save(OUT_DIR / "orange_peel_bump.png")


def gen_mint_leaf(size: int = 1024) -> None:
    """Fresh emerald mint leaf with raised central midrib and curved herringbone veins."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)  # 0..1 across width
    v = yy / (size - 1)  # 0..1 base to tip (inverted later if needed)
    du = u - 0.5

    rng = np.random.default_rng(19)
    micro = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 2.5)
    macro = gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), 18.0)

    # Central midrib vein tapering toward tip
    midrib = np.exp(-(du / (0.018 * (1.15 - 0.65 * v))) ** 2)
    # Angled side veins curving forward
    vein_coord = (v * 11.5 - np.abs(du) * 9.5 + 0.28 * np.sin(np.abs(du) * 6.0))
    vein_dist = np.abs(vein_coord - np.round(vein_coord))
    side_veins = np.exp(-(vein_dist / 0.085) ** 2) * np.clip(1.0 - np.abs(du) * 1.65, 0.0, 1.0)
    # Quilted puckered mesophyll between veins
    pillow = np.sin(vein_coord * math.pi) ** 2 * np.clip(1.0 - np.abs(du) * 1.8, 0.0, 1.0)

    vein_amt = np.clip(midrib * 0.95 + side_veins * 0.55, 0.0, 1.0)
    edge_darken = np.clip(np.abs(du) * 1.6, 0.0, 1.0) * 0.14

    r = 0.08 + 0.14 * vein_amt + 0.05 * macro + 0.02 * micro - edge_darken * 0.4
    g = 0.34 + 0.18 * vein_amt + 0.07 * pillow + 0.05 * macro + 0.02 * micro - edge_darken
    b = 0.11 + 0.08 * vein_amt + 0.02 * macro

    albedo = np.clip(np.stack([r, g, b], axis=-1) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(albedo, "RGB").save(OUT_DIR / "mint_leaf_albedo.png")

    bump = np.clip(0.35 + 0.42 * pillow + 0.32 * vein_amt + 0.08 * micro, 0.0, 1.0)
    Image.fromarray((bump * 255).astype(np.uint8), "L").save(OUT_DIR / "mint_leaf_bump.png")


def gen_walnut_wood(size: int = 1024) -> None:
    """Rich dark oiled walnut wood grain for bar muddler."""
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
    albedo = np.clip(np.stack([r, g, b], axis=-1) * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(albedo, "RGB").save(OUT_DIR / "walnut_wood.png")


def draw_tracked(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, fill, tracking: float = 0.0):
    if not text:
        return
    widths = [draw.textbbox((0, 0), ch, font=font)[2] for ch in text]
    total_w = sum(widths) + tracking * max(0, len(text) - 1)
    bbox = draw.textbbox((0, 0), text, font=font)
    h = bbox[3] - bbox[1]
    x = cx - total_w * 0.5
    y = cy - h * 0.5 - bbox[1]
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + tracking


def draw_centered_text(draw: ImageDraw.ImageDraw, cx: float, cy: float, text: str, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((cx - tw * 0.5 - bbox[0], cy - th * 0.5 - bbox[1]), text, font=font, fill=fill)


def make_plate(
    filename: str,
    big_lines: list[tuple[str, str, int]],
    kicker: str = "",
    kicker_color: str = "#E2B254",
    sub_label: str = "",
    sub_color: str = "#F5ECE0",
    divider_color: str = "#D9A441",
    y_shift: int = 0,
    glow: bool = False,
) -> None:
    """Create 2048x2048 transparent RGBA editorial typography plate."""
    W = H = 2048
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    bebas_bold = find_font([FONT_BEBAS_BOLD, FONT_BEBAS_REG])
    inter_bold = find_font([FONT_INTER_DISP_BOLD, FONT_INTER_BOLD])
    inter_med = find_font([FONT_INTER_DISP_MED, FONT_INTER_BOLD])

    cx = W * 0.5
    cy = 760 + y_shift  # Upper-middle third so text frames & refracts cleanly behind teapot!

    if kicker:
        fk = ImageFont.truetype(inter_bold, 52)
        draw_tracked(draw, cx, cy - 320, kicker, fk, kicker_color, tracking=14)

    # Render giant headline/measurement lines
    total_h = sum(sz * 0.88 for _, _, sz in big_lines)
    cur_y = cy - total_h * 0.5 + 30
    for txt, col, sz in big_lines:
        f = ImageFont.truetype(bebas_bold, sz)
        # Subtle shadow layer for crisp readability behind bright glass highlights
        if glow:
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            sd = ImageDraw.Draw(sh)
            draw_centered_text(sd, cx, cur_y + sz * 0.42, txt, f, (*tuple(int(col.lstrip("#")[i:i+2], 16) for i in (0,2,4)), 95))
            sh = sh.filter(ImageFilter.GaussianBlur(28))
            img = Image.alpha_composite(img, sh)
            draw = ImageDraw.Draw(img)
        draw_centered_text(draw, cx, cur_y + sz * 0.42, txt, f, col)
        cur_y += sz * 0.86

    if divider_color and sub_label:
        line_y = cur_y + 42
        draw.rectangle([cx - 110, line_y, cx + 110, line_y + 5], fill=divider_color)
        fs = ImageFont.truetype(inter_med, 62)
        draw_tracked(draw, cx, line_y + 72, sub_label, fs, sub_color, tracking=12)

    img.save(OUT_DIR / filename)


def gen_typo_plates() -> None:
    # Dark espresso backgrounds get warm gold / cream; cream backgrounds get deep espresso + citrus/gold!
    make_plate(
        "typo_s0.png",
        [("KAMOLON", "#F6EFE4", 440), ("CHOYI", "#E5B454", 470)],
        kicker="QISH MAVSUMI",
        kicker_color="#E5B454",
        sub_label="MAXSUS RETSEPT",
        sub_color="#F0E3CE",
        divider_color="#E5B454",
        y_shift=-40,
        glow=True,
    )
    make_plate(
        "typo_s1.png",
        [("BUG'", "#F2C15A", 760)],
        kicker="01 · ISITISH",
        kicker_color="#F2E4CC",
        sub_label="SHISHA CHOYNAK",
        sub_color="#E8D8BE",
        divider_color="#D9A441",
        y_shift=-80,
        glow=True,
    )
    make_plate(
        "typo_s2.png",
        [("50g", "#D86314", 820)],
        kicker="02 · SITRUS",
        kicker_color="#2A180D",
        sub_label="APELSIN · 4 BO'LAK",
        sub_color="#2A180D",
        divider_color="#D86314",
        y_shift=-90,
        glow=False,
    )
    make_plate(
        "typo_s3.png",
        [("3g", "#52B97A", 820)],
        kicker="03 · AROMA",
        kicker_color="#E5B454",
        sub_label="YALPIZ · YENGIL EZISH",
        sub_color="#F4EBDD",
        divider_color="#52B97A",
        y_shift=-90,
        glow=True,
    )
    make_plate(
        "typo_s4a.png",
        [("30ml", "#C98D14", 690)],
        kicker="04 · JIGGER",
        kicker_color="#23140C",
        sub_label="LIMON FRESH",
        sub_color="#23140C",
        divider_color="#C98D14",
        y_shift=-95,
        glow=False,
    )
    make_plate(
        "typo_s4b.png",
        [("30ml", "#EED69C", 690)],
        kicker="04 · JIGGER",
        kicker_color="#E5B454",
        sub_label="SHAKAR SIROPI",
        sub_color="#F6EFE4",
        divider_color="#E5B454",
        y_shift=-95,
        glow=True,
    )
    make_plate(
        "typo_s4c.png",
        [("45ml", "#DC6212", 690)],
        kicker="04 · JIGGER",
        kicker_color="#23140C",
        sub_label="APELSIN SIROPI",
        sub_color="#23140C",
        divider_color="#DC6212",
        y_shift=-95,
        glow=False,
    )
    make_plate(
        "typo_s4d.png",
        [("30ml", "#EE5A6C", 690)],
        kicker="04 · JIGGER",
        kicker_color="#E5B454",
        sub_label="QULUPNAY PYURESI",
        sub_color="#F6EFE4",
        divider_color="#EE5A6C",
        y_shift=-95,
        glow=True,
    )
    make_plate(
        "typo_s5.png",
        [("ARALASH", "#F6EFE4", 390), ("TIRISH", "#E5B454", 420)],
        kicker="05 · BAR QOSHIG'I",
        kicker_color="#E5B454",
        sub_label="BIR TEKIS TA'M",
        sub_color="#F0E3CE",
        divider_color="#E5B454",
        y_shift=-85,
        glow=True,
    )
    make_plate(
        "typo_s6.png",
        [("5g", "#23140C", 820)],
        kicker="06 · QORA CHOY",
        kicker_color="#8A6118",
        sub_label="EARL GREY",
        sub_color="#23140C",
        divider_color="#B88424",
        y_shift=-90,
        glow=False,
    )
    make_plate(
        "typo_s7.png",
        [("QAYNOQ", "#F6EFE4", 420), ("SUV", "#F2A53A", 500)],
        kicker="07 · DAMLASH",
        kicker_color="#E5B454",
        sub_label="KEHRABO RANG",
        sub_color="#F0E3CE",
        divider_color="#F2A53A",
        y_shift=-85,
        glow=True,
    )
    make_plate(
        "typo_s8.png",
        [("TA'MNI", "#F6EFE4", 430), ("OCHISH", "#E5B454", 430)],
        kicker="08 · BUG' BILAN",
        kicker_color="#F2C15A",
        sub_label="ARALASHTIRISH",
        sub_color="#F0E3CE",
        divider_color="#E5B454",
        y_shift=-85,
        glow=True,
    )
    make_plate(
        "typo_s9.png",
        [("SHAMLI", "#F6EFE4", 390), ("TAGLIK", "#E5B454", 420)],
        kicker="09 · SERVIS",
        kicker_color="#E5B454",
        sub_label="ISSIQ VA XUSHBO'Y",
        sub_color="#F0E3CE",
        divider_color="#E5B454",
        y_shift=-100,
        glow=True,
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    gen_orange_flesh()
    gen_orange_peel()
    gen_mint_leaf()
    gen_walnut_wood()
    gen_typo_plates()
    files = sorted(OUT_DIR.glob("*.png"))
    print(f"Generated {len(files)} textures & editorial plates in {OUT_DIR}")


if __name__ == "__main__":
    main()
