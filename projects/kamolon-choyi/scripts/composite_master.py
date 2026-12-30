#!/usr/bin/env python3
"""Studio 30 fps Multi-Layer 3D Compositor for Kamolon Choyi (9:16, 1080x1920, 51.00s).

Combines:
- 14 full-res 1080x1920 Blender 4.3 Cycles RGBA hero teapot/warmer states
- 15 crisp 640x640 Blender 4.3 Cycles RGBA 3D prop/ingredient sprites
- True depth sandwich: giant editorial typography plates refracting BEHIND transparent glass
- Live 30 fps animation: swirling backlit steam plumes, parabolic glossy liquid pours,
  rising waterline bloom, tumbling orange/mint/Earl Grey cascades, bar spoon vortex,
  flickering candle flame halo, golden bokeh motes, 10-frame vertical scroll-whip transitions
- Word-synced kinetic Uzbek subtitles & 100% unaltered KAMOLON OSH logo medallion
- Direct rawvideo pipe -> single H.264 crf 17 preset slow master (output/kamolon-choyi.mp4)

Usage:
  python3 projects/kamolon-choyi/scripts/composite_master.py --preview
  python3 projects/kamolon-choyi/scripts/composite_master.py
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from scipy.ndimage import gaussian_filter

REPO = Path(__file__).resolve().parents[3]
PROJECT = REPO / "projects" / "kamolon-choyi"
LOGO_PATH = PROJECT / "logo.jpg"
WORK = Path("/tmp/kamolon_render")
ASSETS = WORK / "assets"
TEX = WORK / "textures"
TL_PATH = WORK / "voice_timeline.json"
AUDIO_PATH = WORK / "audio_master.wav"
OUT_MP4 = REPO / "output" / "kamolon-choyi.mp4"

W, H, FPS = 1080, 1920, 30
TRANS_HALF = 5  # 10-frame vertical scroll-whip transition

FONT_BOLD = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
FONT_MED = "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"
FONT_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_back(t: float, s: float = 1.45) -> float:
    t = max(0.0, min(1.0, t))
    t -= 1.0
    return 1.0 + t * t * ((s + 1.0) * t + s)


def make_backdrop(mood: str) -> Image.Image:
    """Luxury editorial studio backdrop with warm radial spotlight and horizon floor reflection."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx / W - 0.5) * 2.0
    ny = (yy / H - 0.44) * 2.0
    r2 = nx * nx * 0.95 + ny * ny * 0.55

    if mood == "cream":
        # Velvet ivory-porcelain sweep
        top = np.array([239, 228, 209], dtype=np.float32)
        mid = np.array([248, 241, 228], dtype=np.float32)
        edge = np.array([211, 193, 166], dtype=np.float32)
        fl_col = np.array([225, 210, 185], dtype=np.float32)
        glow = np.exp(-r2 * 1.45)[..., None]
        bg = edge * (1.0 - glow) + mid * glow
        # Slight vertical studio falloff
        bg = bg * 0.88 + top * 0.12
        # Clean satin tabletop horizon below teapot base (y ~ 1255)
        horiz = np.clip((yy - 1215.0) / 150.0, 0.0, 1.0)[..., None]
        bg = bg * (1.0 - 0.34 * horiz) + fl_col * (0.34 * horiz)
    elif mood == "candle":
        core = np.array([62, 34, 16], dtype=np.float32)
        edge = np.array([12, 7, 5], dtype=np.float32)
        glow = np.exp(-r2 * 1.35)[..., None]
        bg = edge * (1.0 - glow) + core * glow
        # Warm golden hearth glow behind warmer
        hr2 = ((xx - 540.0) / 380.0) ** 2 + ((yy - 1170.0) / 300.0) ** 2
        hglow = np.exp(-hr2)[..., None]
        bg += np.array([98, 48, 12], dtype=np.float32) * hglow * 0.65
        # Glossy dark espresso tabletop plane
        horiz = np.clip((yy - 1265.0) / 95.0, 0.0, 1.0)[..., None]
        bg = bg * (1.0 - 0.38 * horiz) + np.array([24, 14, 9], dtype=np.float32) * (0.38 * horiz)
    else:  # dark espresso studio
        core = np.array([56, 35, 22], dtype=np.float32)
        edge = np.array([15, 9, 7], dtype=np.float32)
        glow = np.exp(-r2 * 1.4)[..., None]
        bg = edge * (1.0 - glow) + core * glow
        horiz = np.clip((yy - 1225.0) / 100.0, 0.0, 1.0)[..., None]
        bg = bg * (1.0 - 0.40 * horiz) + np.array([20, 13, 10], dtype=np.float32) * (0.40 * horiz)

    # Subtle micro-grain prevents H.264 banding on dark studio gradients
    rng = np.random.default_rng(12 if mood != "cream" else 24)
    grain = rng.normal(0.0, 1.4, (H, W, 1)).astype(np.float32)
    bg = np.clip(bg + grain, 0, 255).astype(np.uint8)
    return Image.fromarray(bg, "RGB").convert("RGBA")


_SHADOW_CACHE: dict = {}

def make_shadow_layer(cx: int, cy: int, rx: int, ry: int, amber_glow: bool = False, alpha_scale: float = 1.0) -> Image.Image:
    """Grounded soft studio contact shadow + optional warm amber caustic pool (cached)."""
    key = (cx, cy, rx, ry, amber_glow, round(alpha_scale, 2))
    if key in _SHADOW_CACHE:
        return _SHADOW_CACHE[key]
    alpha_scale = key[-1]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # Soft wide ambient shadow
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(10, 6, 4, int(115 * alpha_scale)))
    layer = layer.filter(ImageFilter.GaussianBlur(28))
    d = ImageDraw.Draw(layer)
    # Crisp inner contact shadow directly under glass base
    d.ellipse([cx - int(rx * 0.62), cy - int(ry * 0.46), cx + int(rx * 0.62), cy + int(ry * 0.46)],
              fill=(8, 4, 2, int(145 * alpha_scale)))
    layer = layer.filter(ImageFilter.GaussianBlur(10))
    if amber_glow:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        gd.ellipse([cx - int(rx * 1.15), cy - int(ry * 0.85), cx + int(rx * 1.15), cy + int(ry * 1.35)],
                   fill=(248, 138, 32, int(88 * alpha_scale)))
        g = g.filter(ImageFilter.GaussianBlur(38))
        layer = Image.alpha_composite(g, layer)
    if len(_SHADOW_CACHE) < 64:
        _SHADOW_CACHE[key] = layer
    return layer


def make_steam_puffs(n: int = 5, sz: int = 260) -> list[Image.Image]:
    """Silky multi-octave billowing translucent vapor puffs (zero banding/hard edges)."""
    puffs = []
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    nx = (xx / sz - 0.5) * 2.0
    ny = (yy / sz - 0.5) * 2.0
    radial = np.clip(1.0 - (nx * nx * 1.25 + ny * ny * 0.95), 0.0, 1.0) ** 1.9
    for k in range(n):
        rng = np.random.default_rng(100 + k * 17)
        n1 = gaussian_filter(rng.standard_normal((sz, sz)).astype(np.float32), 24.0)
        n2 = gaussian_filter(rng.standard_normal((sz, sz)).astype(np.float32), 11.0)
        n3 = gaussian_filter(rng.standard_normal((sz, sz)).astype(np.float32), 5.0)
        tex = n1 * 0.55 + n2 * 0.30 + n3 * 0.15
        tex = (tex - tex.min()) / max(tex.max() - tex.min(), 1e-6)
        tex = np.clip((tex - 0.25) / 0.72, 0.0, 1.0)
        alpha = np.clip(radial * tex * 255.0, 0, 255).astype(np.uint8)
        rgb = np.full((sz, sz, 3), (255, 244, 226), dtype=np.uint8)
        rgba = np.dstack([rgb, alpha])
        puffs.append(Image.fromarray(rgba, "RGBA"))
    return puffs


def draw_steam_column(
    canvas: Image.Image,
    puffs: list[Image.Image],
    t_sec: float,
    origin_x: float,
    origin_y: float,
    count: int = 10,
    rise_h: float = 340.0,
    spread_w: float = 110.0,
    opacity: float = 0.34,
    speed: float = 0.42,
    tint: tuple[int, int, int] = (255, 244, 226),
    seed: int = 0,
) -> None:
    for i in range(count):
        phase = ((t_sec * speed) + i / count + seed * 0.17) % 1.0
        puff = puffs[(i + seed) % len(puffs)]
        # Organic upward billow + slight S-swirl
        swirl = math.sin(phase * 5.2 + i * 1.9 + t_sec * 0.8) * spread_w * (0.28 + 0.72 * phase)
        px = origin_x + swirl
        py = origin_y - phase * rise_h
        scale = 0.52 + 1.18 * phase
        pw = int(puff.width * scale)
        ph = int(puff.height * scale * 1.12)
        env = math.sin(phase * math.pi) ** 1.15
        a_fac = opacity * env
        if a_fac <= 0.01:
            continue
        sp = puff.resize((pw, ph), Image.Resampling.BILINEAR)
        if tint != (255, 244, 226):
            arr = np.asarray(sp, dtype=np.uint8).copy()
            arr[..., 0] = tint[0]
            arr[..., 1] = tint[1]
            arr[..., 2] = tint[2]
            arr[..., 3] = (arr[..., 3].astype(np.float32) * a_fac).astype(np.uint8)
            sp = Image.fromarray(arr, "RGBA")
        else:
            r, g, b, a = sp.split()
            a = a.point(lambda v: int(v * a_fac))
            sp.putalpha(a)
        canvas.alpha_composite(sp, (int(px - pw * 0.5), int(py - ph * 0.5)))


def draw_bokeh_motes(canvas: Image.Image, t_sec: float, count: int = 18, alpha_mul: float = 1.0) -> None:
    rng_coords = [
        ((i * 197 + 130) % W, (i * 353 + 220) % H, 5 + (i % 5) * 4, 0.25 + (i % 4) * 0.14)
        for i in range(count)
    ]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for idx, (bx, by, rad, spd) in enumerate(rng_coords):
        y = (by - t_sec * (16.0 + spd * 24.0)) % (H + 80) - 40
        x = bx + math.sin(t_sec * 0.7 + idx * 1.4) * 18.0
        twinkle = 0.55 + 0.45 * math.sin(t_sec * 2.1 + idx * 2.3)
        al = int(38 * twinkle * alpha_mul)
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(248, 200, 110, al))
    layer = layer.filter(ImageFilter.GaussianBlur(4))
    canvas.alpha_composite(layer)


def paste_transformed(canvas: Image.Image, sprite: Image.Image, cx: float, cy: float, scale: float = 1.0, angle_deg: float = 0.0, alpha: float = 1.0, flip_x: bool = False) -> None:
    if alpha <= 0.01 or scale <= 0.02:
        return
    sp = sprite.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip_x else sprite
    nw = max(2, int(sp.width * scale))
    nh = max(2, int(sp.height * scale))
    sp = sp.resize((nw, nh), Image.Resampling.LANCZOS)
    if abs(angle_deg) > 0.2:
        sp = sp.rotate(angle_deg, resample=Image.Resampling.BICUBIC, expand=True)
    if alpha < 0.995:
        a = sp.split()[3].point(lambda v: int(v * alpha))
        sp.putalpha(a)
    canvas.alpha_composite(sp, (int(cx - sp.width * 0.5), int(cy - sp.height * 0.5)))


def draw_pour_stream(
    canvas: Image.Image,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    w_top: float,
    w_bot: float,
    color_rgb: tuple[int, int, int],
    highlight_rgb: tuple[int, int, int],
    t_sec: float,
    progress: float = 1.0,
    viscous: bool = False,
    seeds: bool = False,
) -> None:
    """Glossy animated parabolic liquid pour ribbon with specular core & splash ring."""
    if progress <= 0.02:
        return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    steps = 36
    max_s = int(steps * min(1.0, progress))
    left_pts, right_pts, hi_pts = [], [], []
    for i in range(max_s + 1):
        u = i / steps
        px = x0 + (x1 - x0) * (1.0 - (1.0 - u) ** 1.85)
        py = y0 + (y1 - y0) * (u ** 1.25)
        w = (w_top * (1.0 - u) + w_bot * u)
        ripple = 1.0 + (0.09 if viscous else 0.14) * math.sin(u * 18.0 - t_sec * (16.0 if viscous else 24.0))
        hw = max(2.0, w * 0.5 * ripple)
        left_pts.append((px - hw, py))
        right_pts.append((px + hw, py))
        hi_pts.append((px - hw * 0.25, py))

    if len(left_pts) >= 2:
        poly = left_pts + list(reversed(right_pts))
        d.polygon(poly, fill=(*color_rgb, 232))
        d.line(hi_pts, fill=(*highlight_rgb, 225), width=max(2, int(w_bot * 0.28)))
        if seeds:
            for k in range(8):
                su = ((t_sec * 1.4) + k * 0.125) % min(1.0, progress)
                sx = x0 + (x1 - x0) * (1.0 - (1.0 - su) ** 1.85) + math.sin(k * 3.1) * 3.0
                sy = y0 + (y1 - y0) * (su ** 1.25)
                d.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(255, 228, 175, 220))
        if progress > 0.85:
            # Soft glowing splash ellipse right at surface contact
            sp_r = int(20 + 6 * math.sin(t_sec * 18.0))
            d.ellipse([x1 - sp_r, y1 - 7, x1 + sp_r, y1 + 8], outline=(*highlight_rgb, 180), width=3)
    layer = layer.filter(ImageFilter.GaussianBlur(0.8))
    canvas.alpha_composite(layer)


def draw_rising_bubbles(canvas: Image.Image, cx: float, y_bot: float, y_top: float, w_span: float, t_sec: float, count: int = 28) -> None:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i in range(count):
        ph = ((t_sec * (0.48 + (i % 4) * 0.16)) + i * 0.13) % 1.0
        bx = cx + math.sin(i * 2.4 + ph * 6.5) * w_span * 0.45
        by = y_bot - ph * (y_bot - y_top)
        r = 2.5 + (i % 4) * 1.8
        al = int(145 * math.sin(ph * math.pi))
        d.ellipse([bx - r, by - r, bx + r, by + r], outline=(255, 236, 198, al), width=2)
    canvas.alpha_composite(layer)


def prepare_logo_medallion(diameter: int = 430) -> Image.Image:
    """UNALTERED pixel-identical KAMOLON OSH logo.jpg seated inside a luxury porcelain & gold medallion."""
    raw = Image.open(LOGO_PATH).convert("RGB")
    pad = 44
    csz = diameter + pad * 2
    card = Image.new("RGBA", (csz, csz), (0, 0, 0, 0))
    sh = Image.new("RGBA", (csz, csz), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([pad + 4, pad + 14, pad + diameter + 4, pad + diameter + 14], fill=(0, 0, 0, 175))
    card = Image.alpha_composite(card, sh.filter(ImageFilter.GaussianBlur(20)))
    cd = ImageDraw.Draw(card)
    cd.ellipse([pad - 10, pad - 10, pad + diameter + 10, pad + diameter + 10], fill=(228, 180, 82, 255))
    cd.ellipse([pad - 2, pad - 2, pad + diameter + 2, pad + diameter + 2], fill=(255, 255, 255, 255))
    inner = int(diameter * 0.89)
    logo_fit = raw.resize((inner, inner), Image.Resampling.LANCZOS)
    mask = Image.new("L", (inner, inner), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, inner - 1, inner - 1], fill=255)
    card.paste(logo_fit, (pad + (diameter - inner) // 2, pad + (diameter - inner) // 2), mask)
    return card


def apply_camera_zoom(img: Image.Image, zoom: float, dx: float = 0.0, dy: float = 0.0) -> Image.Image:
    if abs(zoom - 1.0) < 0.002 and abs(dx) < 0.5 and abs(dy) < 0.5:
        return img
    cw = W / zoom
    ch = H / zoom
    x0 = (W - cw) * 0.5 - dx
    y0 = (H - ch) * 0.5 - dy
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.Resampling.BILINEAR)


def vertical_scroll_blur(arr: np.ndarray, blur_px: int) -> np.ndarray:
    if blur_px <= 1:
        return arr
    im = Image.fromarray(arr)
    tiny_h = max(140, H // max(2, min(blur_px, 24) // 2))
    return np.asarray(im.resize((W, tiny_h), Image.Resampling.BILINEAR).resize((W, H), Image.Resampling.BILINEAR), dtype=np.uint8)


_TYPO_CACHE: dict = {}

def place_typo(canvas: Image.Image, plate: Image.Image, enter_p: float, y_center: int = 580, scale: float = 1.0, alpha: float = 1.0) -> None:
    """Place crisp giant editorial plate cleanly BEHIND the transparent glass teapot (cached)."""
    ep = ease_out_cubic(enter_p)
    tw = int(round(1020 * scale * (0.94 + 0.06 * ep) / 2.0)) * 2
    th = tw
    tk = (id(plate), tw)
    base_pl = _TYPO_CACHE.get(tk)
    if base_pl is None:
        base_pl = plate.resize((tw, th), Image.Resampling.LANCZOS)
        if len(_TYPO_CACHE) < 120:
            _TYPO_CACHE[tk] = base_pl
    pl = base_pl.copy()
    al = alpha * ep
    if al < 0.995:
        a = pl.split()[3].point(lambda v: int(v * al))
        pl.putalpha(a)
    # In gen_textures.py text sits roughly around y_img=680 inside 2048 -> 33% down from top
    py = int(y_center - th * 0.33 + 52 * (1.0 - ep))
    px = (W - tw) // 2
    canvas.alpha_composite(pl, (px, py))


def blend_rgba(a: Image.Image, b: Image.Image, fac: float) -> Image.Image:
    fac = max(0.0, min(1.0, fac))
    if fac <= 0.005:
        return a
    if fac >= 0.995:
        return b
    return Image.blend(a, b, fac)


def draw_chrome_and_subtitles(
    frame: Image.Image,
    t_sec: float,
    total_dur: float,
    step_label: str,
    active_seg: dict | None,
    fonts: dict,
    medallion: Image.Image,
    is_light_bg: bool,
) -> Image.Image:
    img = frame.convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Right-edge luxury vertical scroll-progress track
    tx, ty0, ty1 = 1042, 360, 1440
    track_bg = (30, 18, 12, 65) if is_light_bg else (246, 239, 228, 60)
    d.rounded_rectangle([tx - 2, ty0, tx + 2, ty1], radius=2, fill=track_bg)
    prog = max(0.0, min(1.0, t_sec / total_dur))
    fy = int(ty0 + (ty1 - ty0) * prog)
    d.rounded_rectangle([tx - 3, ty0, tx + 3, max(ty0 + 6, fy)], radius=3, fill=(229, 180, 84, 240))
    d.ellipse([tx - 7, fy - 7, tx + 7, fy + 7], fill=(242, 193, 90, 255))

    # Top step pill + subtle brand tag
    if step_label and t_sec < 47.2:
        px, py = 64, 102
        pbg = (32, 18, 12, 178) if is_light_bg else (20, 12, 8, 182)
        d.rounded_rectangle([px, py, px + 170, py + 52], radius=26, fill=pbg, outline=(229, 180, 84, 165), width=2)
        d.text((px + 33, py + 11), step_label, font=fonts["step"], fill=(246, 239, 228, 255))
    if t_sec < 47.2:
        tag = "KAMOLON CHOYI"
        tw = d.textbbox((0, 0), tag, font=fonts["tag"])[2]
        tc = (40, 22, 14, 190) if is_light_bg else (246, 239, 228, 185)
        d.text((W - 72 - tw, 114), tag, font=fonts["tag"], fill=tc)

    # Word-synced Uzbek subtitle pill in safe lower zone
    if active_seg and t_sec < 47.35:
        words = active_seg.get("words", [])
        if words:
            def word_style(w):
                is_act = w["start"] - 0.04 <= t_sec <= w["end"] + 0.14
                is_past = t_sec > w["end"] + 0.14
                if is_act:
                    return (245, 196, 86, 255), fonts["sub_active"], True
                if is_past or w.get("highlight"):
                    return (248, 240, 225, 255), fonts["sub"], False
                return (210, 196, 176, 208), fonts["sub"], False

            sp_w, max_lw = 16, 880
            lines = [[]]
            cw = 0
            for w in words:
                _, fn, _ = word_style(w)
                ww = d.textlength(w["word"], font=fn)
                if lines[-1] and cw + sp_w + ww > max_lw:
                    lines.append([w])
                    cw = ww
                else:
                    lines[-1].append(w)
                    cw += ww + (sp_w if len(lines[-1]) > 1 else 0)
            lh = 56
            th = len(lines) * lh
            cy_b = 1645
            line_widths = [
                sum(d.textlength(w["word"], font=word_style(w)[1]) for w in ln) + sp_w * max(0, len(ln) - 1)
                for ln in lines
            ]
            bw = max(line_widths)
            bx0, by0 = W * 0.5 - bw * 0.5 - 40, cy_b - th * 0.5 - 22
            bx1, by1 = W * 0.5 + bw * 0.5 + 40, cy_b + th * 0.5 + 22
            d.rounded_rectangle([bx0, by0, bx1, by1], radius=28, fill=(18, 10, 6, 212), outline=(229, 180, 84, 138), width=2)
            sy = cy_b - th * 0.5 + 4
            for li, ln in enumerate(lines):
                x = W * 0.5 - line_widths[li] * 0.5
                y = sy + li * lh
                for w in ln:
                    col, fn, is_act = word_style(w)
                    d.text((x, y - (2 if is_act else 0)), w["word"], font=fn, fill=col)
                    x += d.textlength(w["word"], font=fn) + sp_w

    # Final UNALTERED KAMOLON OSH logo medallion lockup (47.25 - 51.00s)
    if t_sec >= 47.25:
        p = ease_out_cubic((t_sec - 47.25) / 0.65)
        scrim = Image.new("RGBA", (W, H), (14, 8, 5, int(226 * p)))
        img = Image.alpha_composite(img, scrim)
        sc = 0.86 + 0.14 * p
        mw, mh = int(medallion.width * sc), int(medallion.height * sc)
        ms = medallion.resize((mw, mh), Image.Resampling.LANCZOS)
        if p < 0.99:
            ms.putalpha(ms.split()[3].point(lambda v: int(v * p)))
        ov.alpha_composite(ms, ((W - mw) // 2, int(495 - 24 * (1.0 - p))))

        slogan = "OSH BIRLASHTIRADI"
        fsl = fonts["slogan"]
        widths = [d.textlength(ch, font=fsl) for ch in slogan]
        tot_w = sum(widths) + 9 * (len(slogan) - 1)
        sx = (W - tot_w) * 0.5
        for ch, w_c in zip(slogan, widths):
            d.text((sx, 1082), ch, font=fsl, fill=(242, 193, 90, int(255 * p)))
            sx += w_c + 9
        d.rectangle([W * 0.5 - 108 * p, 1158, W * 0.5 + 108 * p, 1162], fill=(229, 180, 84, int(225 * p)))
        sub_br = "KAMOLON CHOYI · QISH MAVSUMI"
        sw = d.textlength(sub_br, font=fonts["sub_brand"])
        d.text(((W - sw) * 0.5, 1190), sub_br, font=fonts["sub_brand"], fill=(246, 239, 228, int(238 * p)))

    return Image.alpha_composite(img, ov).convert("RGB")


class StudioAssets:
    def __init__(self):
        self.bg = {m: make_backdrop(m) for m in ("dark", "cream", "candle")}
        self.puffs = make_steam_puffs(5, 260)
        self.tp = {p.stem: Image.open(p).convert("RGBA") for p in sorted(ASSETS.glob("tp_*.png"))}
        self.pr = {p.stem: Image.open(p).convert("RGBA") for p in sorted(ASSETS.glob("prop_*.png"))}
        self.ty = {p.stem: Image.open(p).convert("RGBA") for p in sorted(TEX.glob("typo_*.png"))}
        self.medallion = prepare_logo_medallion(430)

        # Measure real rendered teapot pixel anchors dynamically from alpha channel
        ebb = self.tp["tp_empty"].split()[3].getbbox()
        self.open_base_y = ebb[3] if ebb else 1275
        self.open_neck_y = (ebb[1] + 4) if ebb else 890
        self.open_cx = 540
        hbb = self.tp["tp_hero_warmer_0"].split()[3].getbbox()
        self.hero_base_y = hbb[3] if hbb else 1328
        self.hero_top_y = hbb[1] if hbb else 665
        hobb = self.tp["tp_hero_warmer_open"].split()[3].getbbox()
        self.hero_open_neck_y = hobb[1] if hobb else 848
        # Measure width of isolated lid crystal sprite for exact seamless seating
        lbb = self.pr["prop_lid_crystal"].split()[3].getbbox()
        self.lid_crop = self.pr["prop_lid_crystal"].crop(lbb) if lbb else self.pr["prop_lid_crystal"]
        print(f"Loaded {len(self.tp)} teapots, {len(self.pr)} props, {len(self.ty)} typos "
              f"(open base={self.open_base_y} neck={self.open_neck_y}; hero base={self.hero_base_y} neck={self.hero_open_neck_y})")


def render_scene_frame(a: StudioAssets, sid: str, local_f: int, nf: int, t_sec: float) -> tuple[Image.Image, bool]:
    """Render one crisp 1080x1920 composited scene frame + whether backdrop is light."""
    u = local_f / max(1, nf - 1)
    is_light = False

    if sid == "s0":
        canvas = a.bg["dark"].copy()
        draw_bokeh_motes(canvas, t_sec, 18, 0.85)
        place_typo(canvas, a.ty["typo_s0"], local_f / 26.0, y_center=490, scale=0.98)
        draw_steam_column(canvas, a.puffs, t_sec, 540, 790, count=9, rise_h=340, spread_w=135, opacity=0.22, speed=0.28, seed=1)
        canvas.alpha_composite(make_shadow_layer(540, a.hero_base_y - 12, 235, 42, amber_glow=True, alpha_scale=0.95))
        # Smooth multi-angle 3D parallax cross across hero angles
        if u < 0.5:
            tp = blend_rgba(a.tp["tp_hero_warmer_0"], a.tp["tp_hero_warmer_1"], ease_in_out_cubic(u * 2.0))
        else:
            tp = blend_rgba(a.tp["tp_hero_warmer_1"], a.tp["tp_hero_warmer_2"], ease_in_out_cubic((u - 0.5) * 2.0))
        canvas.alpha_composite(tp)
        draw_steam_column(canvas, a.puffs, t_sec, 280, 990, count=5, rise_h=240, spread_w=60, opacity=0.20, speed=0.35, seed=3)
        canvas = apply_camera_zoom(canvas, 0.96 + 0.08 * ease_out_cubic(u), dy=-10 * u)

    elif sid == "s1":
        canvas = a.bg["dark"].copy()
        draw_bokeh_motes(canvas, t_sec, 12, 0.45)
        place_typo(canvas, a.ty["typo_s1"], local_f / 20.0, y_center=510, scale=1.00)
        canvas.alpha_composite(make_shadow_layer(540, a.open_base_y - 10, 240, 42, amber_glow=False))
        # Crossfade empty borosilicate -> steamed condensation as wand blasts steam
        cond_p = ease_in_out_cubic((local_f - 18) / 72.0)
        tp = blend_rgba(a.tp["tp_empty"], a.tp["tp_steamed"], cond_p)
        # Swirling steam inside/above neck behind glass front
        if local_f >= 14:
            steam_in = min(1.0, (local_f - 14) / 22.0) * (1.0 - max(0.0, (local_f - 96) / 24.0))
            draw_steam_column(canvas, a.puffs, t_sec, 540, a.open_base_y - 120, count=9, rise_h=300, spread_w=105, opacity=0.34 * steam_in, speed=0.65, seed=2)
        # Espresso steam wand sweeps smoothly INTO open neck (lower half behind glass, upper above rim!)
        wand_in = ease_out_cubic(min(1.0, local_f / 20.0))
        wand_out = ease_in_out_cubic(max(0.0, (local_f - 94) / 26.0))
        wy = 400 + (a.open_neck_y - 220) * wand_in - 320 * wand_out + math.sin(t_sec * 6.0) * 6.0
        wx = 620 - 45 * wand_in + 45 * wand_out
        paste_transformed(canvas, a.pr["prop_steam_wand"], wx, wy, scale=1.06, angle_deg=-4.0 + 4.0 * wand_in)
        canvas.alpha_composite(tp)
        w_tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        paste_transformed(w_tmp, a.pr["prop_steam_wand"], wx, wy, scale=1.06, angle_deg=-4.0 + 4.0 * wand_in)
        wm = Image.new("L", (W, H), 0)
        ImageDraw.Draw(wm).rectangle([0, 0, W, a.open_neck_y + 10], fill=255)
        w_tmp.putalpha(Image.fromarray(np.minimum(np.asarray(w_tmp.split()[3]), np.asarray(wm)), "L"))
        canvas.alpha_composite(w_tmp)
        if local_f >= 14:
            steam_in = min(1.0, (local_f - 14) / 18.0) * (1.0 - max(0.0, (local_f - 96) / 24.0))
            draw_steam_column(canvas, a.puffs, t_sec, 540, a.open_neck_y + 10, count=8, rise_h=310, spread_w=120, opacity=0.30 * steam_in, speed=0.78, seed=7)
        canvas = apply_camera_zoom(canvas, 1.00 + 0.06 * u, dx=16 * (0.5 - u))

    elif sid == "s2":
        is_light = True
        canvas = a.bg["cream"].copy()
        place_typo(canvas, a.ty["typo_s2"], local_f / 18.0, y_center=510, scale=1.04)
        canvas.alpha_composite(make_shadow_layer(540, a.open_base_y - 8, 248, 42, amber_glow=False, alpha_scale=0.65))
        # Progressive reveal: empty steamed glass -> 4 vibrant oranges inside!
        fill_p = ease_out_cubic((local_f - 36) / 56.0)
        tp = ImageEnhance.Color(blend_rgba(a.tp["tp_steamed"], a.tp["tp_orange_cream"], fill_p)).enhance(1.22)
        canvas.alpha_composite(tp)
        # 4 real Cycles 3D spinning orange half-slices arcing down into neck
        drops = [
            (8, 38, 390, 515, "prop_orange_0", -28, 34),
            (24, 54, 690, 560, "prop_orange_1", 32, -26),
            (40, 70, 420, 520, "prop_orange_2", -18, 45),
            (56, 86, 650, 555, "prop_orange_3", 22, -38),
        ]
        for f0, f1, sx, ex, pk, a0, a1 in drops:
            if f0 <= local_f <= f1 + 4:
                p = (local_f - f0) / max(1, f1 - f0)
                pe = min(1.0, p)
                ox = sx + (ex - sx) * ease_out_cubic(pe)
                oy = 210 + (a.open_neck_y + 110 - 210) * (pe ** 1.65)
                sc = 0.56 - 0.16 * pe
                ang = a0 + (a1 - a0) * pe
                al = 1.0 if p < 0.80 else max(0.0, (1.05 - p) / 0.25)
                # Cycle sprite frame slightly for authentic 3D tumble feel!
                sp_idx = (int(pk[-1]) + (1 if 0.35 < p < 0.7 else 0)) % 4
                paste_transformed(canvas, a.pr[f"prop_orange_{sp_idx}"], ox, oy, scale=sc, angle_deg=ang, alpha=al)
        canvas = apply_camera_zoom(canvas, 1.00 + 0.055 * u)

    elif sid == "s3":
        canvas = a.bg["dark"].copy()
        draw_bokeh_motes(canvas, t_sec, 14, 0.55)
        place_typo(canvas, a.ty["typo_s3"], local_f / 18.0, y_center=510, scale=1.04)
        canvas.alpha_composite(make_shadow_layer(540, a.open_base_y - 8, 245, 42, amber_glow=False))
        mint_in = ease_out_cubic((local_f - 18) / 28.0)
        tp = blend_rgba(a.tp["tp_orange_cream"], a.tp["tp_mint_dark"], mint_in)
        canvas.alpha_composite(tp)
        # Fluttering Cycles 3D mint sprigs entering
        for idx, (f0, f1, sx) in enumerate(((4, 30, 445), (12, 38, 625), (20, 44, 535))):
            if f0 <= local_f <= f1:
                p = (local_f - f0) / (f1 - f0)
                mx = sx + (540 - sx) * ease_out_cubic(p) + math.sin(p * 7.0) * 18.0
                my = 230 + (a.open_neck_y + 100 - 230) * (p ** 1.45)
                paste_transformed(canvas, a.pr[f"prop_mint_{idx % 2}"], mx, my, scale=0.45 - 0.12 * p,
                                  angle_deg=-30 + 60 * p + idx * 14, alpha=1.0 if p < 0.78 else (1.0 - p) / 0.22)
        # Walnut & gold bar muddler glides in and presses gently TWICE (f56, f88)
        m_enter = ease_out_cubic(min(1.0, max(0.0, (local_f - 30) / 18.0)))
        m_exit = ease_in_out_cubic(min(1.0, max(0.0, (local_f - 98) / 28.0)))
        press = 0.0
        for fp in (56, 86):
            if abs(local_f - fp) < 13:
                press = max(press, math.cos((local_f - fp) / 13.0 * math.pi * 0.5) ** 2)
        if local_f >= 30:
            my = 310 + 365 * m_enter + 72 * press - 380 * m_exit
            mx = 548 + math.sin(local_f * 0.12) * 8.0
            paste_transformed(canvas, a.pr["prop_muddler"], mx, my, scale=1.02, angle_deg=-4.0 + 3.0 * press)
            # Soft emerald aroma puff on muddle presses!
            if local_f >= 52:
                ap = max(0.0, 1.0 - abs(local_f - 72) / 36.0)
                draw_steam_column(canvas, a.puffs, t_sec, 540, a.open_neck_y + 20, count=5, rise_h=170, spread_w=90,
                                  opacity=0.22 * ap, speed=0.45, tint=(155, 232, 185), seed=9)
        canvas = apply_camera_zoom(canvas, 1.00 + 0.06 * u, dx=-10 * u)

    elif sid == "s4":
        # 4 sharp alternating cream/dark sub-beats (4x69f = 276f)
        sub = min(3, local_f // 69)
        sf = local_f - sub * 69
        su = sf / 68.0
        specs = [
            # (mood, is_light, typo, prev_tp, curr_tp, jigger, pour_rgb, hi_rgb, visc, seeds)
            ("cream", True,  "typo_s4a", "tp_mint_dark",   "tp_base_lemon",  "prop_jigger_30", (245, 212, 54),  (255, 248, 175), False, False),
            ("dark",  False, "typo_s4b", "tp_base_lemon",  "tp_base_sugar",  "prop_jigger_30", (244, 226, 178), (255, 252, 236), True,  False),
            ("cream", True,  "typo_s4c", "tp_base_sugar",  "tp_base_orange", "prop_jigger_45", (242, 118, 24),  (255, 206, 125), True,  False),
            ("dark",  False, "typo_s4d", "tp_base_orange", "tp_base_ruby",   "prop_jigger_30", (206, 30, 52),   (255, 138, 148), True,  True),
        ]
        mood, is_light, tkey, pkey, ckey, jkey, pcol, hcol, visc, seeds = specs[sub]
        canvas = a.bg[mood].copy()
        if not is_light:
            draw_bokeh_motes(canvas, t_sec, 12, 0.5)
        place_typo(canvas, a.ty[tkey], sf / 14.0, y_center=405, scale=0.96)
        canvas.alpha_composite(make_shadow_layer(540, a.open_base_y - 8, 245, 42, amber_glow=(sub >= 2), alpha_scale=0.65 if is_light else 0.95))
        fill_p = ease_in_out_cubic((sf - 18) / 36.0)
        tp = blend_rgba(a.tp[pkey], a.tp[ckey], fill_p)
        canvas.alpha_composite(tp)

        # Jigger slides in, tilts cleanly to pour, retracts
        j_in = ease_out_cubic(min(1.0, sf / 18.0))
        j_out = ease_in_out_cubic(max(0.0, (sf - 52) / 16.0))
        tilt = ease_in_out_cubic(min(1.0, max(0.0, (sf - 10) / 14.0))) * (1.0 - j_out)
        side = 1 if sub % 2 == 0 else -1
        jx = 540 + side * (290 - 155 * j_in + 160 * j_out)
        jy = a.open_neck_y - 160 + 16 * math.sin(tilt * math.pi * 0.5)
        paste_transformed(canvas, a.pr[jkey], jx, jy, scale=0.80, angle_deg=side * (-14 + 26 * tilt), flip_x=(side < 0))

        # Glistening parabolic liquid stream from jigger lip down into teapot
        if 15 <= sf <= 54:
            sp_prog = min(1.0, (sf - 15) / 8.0) if sf < 45 else max(0.0, (54 - sf) / 9.0)
            sx0 = 540 + side * 66
            draw_pour_stream(canvas, sx0, jy + 32, 540, a.open_base_y - 115, w_top=18 if sub == 3 else 14,
                             w_bot=11 if sub == 3 else 8, color_rgb=pcol, highlight_rgb=hcol,
                             t_sec=t_sec, progress=sp_prog, viscous=visc, seeds=seeds)
        # Subtle punch zoom per sub-beat
        canvas = apply_camera_zoom(canvas, 1.00 + 0.055 * ease_out_cubic(su), dx=side * (16 - 16 * su))

    elif sid == "s5":
        canvas = a.bg["dark"].copy()
        draw_bokeh_motes(canvas, t_sec, 14, 0.55)
        place_typo(canvas, a.ty["typo_s5"], local_f / 20.0, y_center=495, scale=0.98)
        canvas.alpha_composite(make_shadow_layer(540, a.open_base_y - 8, 245, 42, amber_glow=True, alpha_scale=0.85))
        # Animated golden helical bar spoon stirring inside neck!
        swirl_x = 540 + math.sin(t_sec * 5.6) * 62.0
        swirl_ang = math.cos(t_sec * 5.6) * 9.0
        sp_in = ease_out_cubic(min(1.0, local_f / 18.0))
        sp_out = ease_in_out_cubic(max(0.0, (local_f - 98) / 22.0))
        sp_y = 330 + 365 * sp_in - 320 * sp_out
        # Draw spoon BEHIND transparent front glass so lower half refracts inside tea!
        paste_transformed(canvas, a.pr["prop_bar_spoon"], swirl_x, sp_y, scale=1.18, angle_deg=swirl_ang)
        tp = blend_rgba(a.tp["tp_base_ruby"], a.tp["tp_stirred_earl"], 0.35 * u)
        canvas.alpha_composite(tp)
        # Draw upper protruding handle cleanly ABOVE rim (y < open_neck_y)
        if local_f < nf - 2:
            sp_top = a.pr["prop_bar_spoon"].copy()
            tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            paste_transformed(tmp, sp_top, swirl_x, sp_y, scale=1.18, angle_deg=swirl_ang)
            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).rectangle([0, 0, W, a.open_neck_y + 12], fill=255)
            tmp.putalpha(Image.fromarray(np.minimum(np.asarray(tmp.split()[3]), np.asarray(mask)), "L"))
            canvas.alpha_composite(tmp)
        draw_rising_bubbles(canvas, 540, a.open_base_y - 35, a.open_base_y - 190, 260, t_sec, count=24)
        canvas = apply_camera_zoom(canvas, 1.02 + 0.05 * math.sin(u * math.pi), dx=18 * math.sin(u * math.pi))

    elif sid == "s6":
        is_light = True
        canvas = a.bg["cream"].copy()
        place_typo(canvas, a.ty["typo_s6"], local_f / 18.0, y_center=510, scale=1.05)
        canvas.alpha_composite(make_shadow_layer(540, a.open_base_y - 8, 245, 42, amber_glow=False, alpha_scale=0.65))
        ep = ease_in_out_cubic((local_f - 28) / 68.0)
        tp = blend_rgba(a.tp["tp_base_ruby"], a.tp["tp_stirred_earl"], ep)
        canvas.alpha_composite(tp)
        # Cascading slow-mo rain of 52 real Cycles Earl Grey leaves & blue bergamot flecks!
        rng_l = np.random.default_rng(66)
        for i in range(52):
            f0 = int(rng_l.uniform(0, 68))
            dur = int(rng_l.uniform(28, 46))
            if f0 <= local_f <= f0 + dur:
                lp = (local_f - f0) / dur
                lx = 540 + float(rng_l.uniform(-110, 110)) + math.sin(lp * 7.0 + i) * 18.0
                ly = 230 + (a.open_neck_y + 130 - 230) * (lp ** 1.25)
                key = "prop_earl_bergamot" if i % 8 == 0 else f"prop_earl_leaf_{i % 2}"
                sc = float(rng_l.uniform(0.11, 0.20))
                ang = float(rng_l.uniform(-180, 180)) + lp * 210.0
                al = 1.0 if lp < 0.78 else max(0.0, (1.0 - lp) / 0.22)
                paste_transformed(canvas, a.pr[key], lx, ly, scale=sc, angle_deg=ang, alpha=al)
        canvas = apply_camera_zoom(canvas, 1.00 + 0.055 * u)

    elif sid == "s7":
        canvas = a.bg["dark"].copy()
        draw_bokeh_motes(canvas, t_sec, 16, 0.65)
        place_typo(canvas, a.ty["typo_s7"], local_f / 18.0, y_center=495, scale=0.98)
        canvas.alpha_composite(make_shadow_layer(540, a.open_base_y - 8, 250, 44, amber_glow=True, alpha_scale=0.6 + 0.5 * u))
        # Physical rising-waterline transition from stirred base -> full glowing amber tea!
        fill_p = ease_in_out_cubic(max(0.0, min(1.0, (local_f - 10) / 88.0)))
        base_tp = a.tp["tp_stirred_earl"].copy()
        full_tp = a.tp["tp_full_open"].copy()
        split_y = int((a.open_base_y - 175) - 135 * fill_p)
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).rectangle([0, split_y, W, H], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(18))
        comp_tp = Image.composite(full_tp, base_tp, mask)
        canvas.alpha_composite(comp_tp)
        if 8 <= local_f <= 104:
            sp_prog = min(1.0, (local_f - 8) / 10.0) if local_f < 92 else max(0.0, (104 - local_f) / 12.0)
            draw_pour_stream(canvas, 608, 250, 540, split_y + 18, w_top=22, w_bot=15,
                             color_rgb=(245, 240, 232), highlight_rgb=(255, 255, 255),
                             t_sec=t_sec, progress=sp_prog, viscous=False)
        draw_steam_column(canvas, a.puffs, t_sec, 540, a.open_neck_y + 5, count=10, rise_h=340, spread_w=130, opacity=0.30, speed=0.58, seed=11)
        canvas = apply_camera_zoom(canvas, 0.99 + 0.065 * u)

    elif sid == "s8":
        canvas = a.bg["dark"].copy()
        draw_bokeh_motes(canvas, t_sec, 18, 0.72)
        place_typo(canvas, a.ty["typo_s8"], local_f / 18.0, y_center=495, scale=0.98)
        canvas.alpha_composite(make_shadow_layer(540, a.open_base_y - 8, 250, 44, amber_glow=True, alpha_scale=1.05))
        # Steam wand plunged INTO glowing amber tea creating vigorous bubbling & vapor!
        w_in = ease_out_cubic(min(1.0, local_f / 20.0))
        w_out = ease_in_out_cubic(max(0.0, (local_f - 106) / 26.0))
        wy = 390 + (a.open_neck_y - 180) * w_in - 340 * w_out + math.sin(t_sec * 12.0) * 4.0
        wx = 595 - 32 * w_in + 32 * w_out
        # Draw wand behind front glass first
        paste_transformed(canvas, a.pr["prop_steam_wand"], wx, wy, scale=1.06, angle_deg=-5.0)
        canvas.alpha_composite(a.tp["tp_full_open"])
        # Re-composite upper wand above neck rim
        w_tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        paste_transformed(w_tmp, a.pr["prop_steam_wand"], wx, wy, scale=1.06, angle_deg=-5.0)
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).rectangle([0, 0, W, a.open_neck_y + 10], fill=255)
        w_tmp.putalpha(Image.fromarray(np.minimum(np.asarray(w_tmp.split()[3]), np.asarray(m)), "L"))
        canvas.alpha_composite(w_tmp)
        draw_rising_bubbles(canvas, 540, a.open_base_y - 30, a.open_neck_y + 42, 310, t_sec, count=42)
        draw_steam_column(canvas, a.puffs, t_sec, 540, a.open_neck_y + 15, count=11, rise_h=340, spread_w=145, opacity=0.34, speed=0.82, seed=15)
        canvas = apply_camera_zoom(canvas, 1.00 + 0.075 * u, dx=14 * math.sin(u * math.pi))

    else:  # s9: lid descends + glowing hero teapot on candle warmer + logo lockup!
        canvas = a.bg["candle"].copy()
        draw_bokeh_motes(canvas, t_sec, 22, 0.92)
        if local_f < 118:
            t_alpha = 1.0 - max(0.0, (local_f - 95) / 23.0)
            place_typo(canvas, a.ty["typo_s9"], local_f / 20.0, y_center=385, scale=0.92, alpha=t_alpha)

        # Warm flickering candle halo radiating upward through the teapot & warmer!
        flick = 0.88 + 0.12 * math.sin(t_sec * 11.0) + 0.06 * math.cos(t_sec * 17.5)
        if not hasattr(a, "_candle_glow_base"):
            _gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            _gd = ImageDraw.Draw(_gl)
            _gd.ellipse([340, 1070, 740, 1340], fill=(255, 148, 38, 112))
            _gd.ellipse([475, 1185, 605, 1295], fill=(255, 220, 110, 135))
            a._candle_glow_base = _gl.filter(ImageFilter.GaussianBlur(42))
        _g = a._candle_glow_base.copy()
        _g.putalpha(_g.split()[3].point(lambda v: int(v * flick)))
        canvas.alpha_composite(_g)
        canvas.alpha_composite(make_shadow_layer(540, a.hero_base_y - 10, 238, 44, amber_glow=True, alpha_scale=1.15 * flick))

        # f0..44: Descending Cycles lid + crystal knob -> pixel-seamless lock onto hero_warmer_0..2!
        if local_f < 46:
            canvas.alpha_composite(a.tp["tp_hero_warmer_open"])
            p = ease_out_cubic(min(1.0, local_f / 40.0))
            bounce = -10.0 * math.sin((local_f - 40.0) / 6.0 * math.pi) if local_f > 40 else 0.0
            # Fit lid sprite width to exact teapot lid diameter (~312px at HERO_CAM)
            l_scale = 312.0 / max(1, a.lid_crop.width)
            ly = 430 + (a.hero_open_neck_y - 12 - (a.lid_crop.height * l_scale * 0.42) - 430) * p + bounce
            paste_transformed(canvas, a.lid_crop, 535, ly, scale=l_scale)
        else:
            # Smooth slow heroic 3D parallax orbit matching referans-caydanlik.jpg beauty!
            ou = max(0.0, min(1.0, (local_f - 46) / 140.0))
            if ou < 0.5:
                tp = blend_rgba(a.tp["tp_hero_warmer_0"], a.tp["tp_hero_warmer_1"], ease_in_out_cubic(ou * 2.0))
            else:
                tp = blend_rgba(a.tp["tp_hero_warmer_1"], a.tp["tp_hero_warmer_2"], ease_in_out_cubic((ou - 0.5) * 2.0))
            canvas.alpha_composite(tp)

        # Warm glowing tealight flame pinpoint flickering right inside glass shield
        fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fgd = ImageDraw.Draw(fg)
        fh = int(18 * flick)
        fgd.ellipse([540 - 10, 1272 - fh, 540 + 10, 1278], fill=(255, 168, 42, int(195 * flick)))
        fgd.ellipse([540 - 5, 1274 - int(fh * 0.7), 540 + 5, 1277], fill=(255, 245, 200, int(230 * flick)))
        canvas.alpha_composite(fg.filter(ImageFilter.GaussianBlur(3)))
        # Delicate warm spout steam wisp
        draw_steam_column(canvas, a.puffs, t_sec, 280, 995, count=5, rise_h=240, spread_w=55, opacity=0.21, speed=0.32, seed=21)
        canvas = apply_camera_zoom(canvas, 0.99 + 0.055 * ease_out_cubic(min(1.0, u * 1.25)), dy=-18 * u)

    return canvas, is_light


def main() -> None:
    tl = json.loads(TL_PATH.read_text(encoding="utf-8"))
    scenes = tl["scenes"]
    segments = tl["segments"]
    total_frames = tl["total_frames"]
    total_dur = tl["total_duration"]

    fonts = {
        "step": ImageFont.truetype(FONT_BOLD, 28),
        "tag": ImageFont.truetype(FONT_MED, 24),
        "sub": ImageFont.truetype(FONT_BOLD, 37),
        "sub_active": ImageFont.truetype(FONT_BLACK, 39),
        "slogan": ImageFont.truetype(FONT_BLACK, 44),
        "sub_brand": ImageFont.truetype(FONT_MED, 25),
    }

    a = StudioAssets()

    scene_starts = []
    cur = 0
    for sc in scenes:
        scene_starts.append((sc["id"], cur, cur + sc["frames"], sc["frames"], sc["step_label"]))
        cur += sc["frames"]

    def compose_at(gf: int) -> Image.Image:
        t_sec = gf / FPS
        si = 0
        for idx, (sid, g0, g1, nf, lbl) in enumerate(scene_starts):
            if g0 <= gf < g1:
                si = idx
                break
        sid, g0, g1, nf, lbl = scene_starts[si]
        local_f = gf - g0

        cur_rgba, is_light = render_scene_frame(a, sid, local_f, nf, t_sec)
        # Smooth 10-frame vertical scroll-whip transition across cuts
        if si > 0 and local_f < TRANS_HALF:
            p_sid, _, _, p_nf, _ = scene_starts[si - 1]
            alpha = ease_in_out_cubic((local_f + TRANS_HALF) / (2 * TRANS_HALF))
            prev_rgba, _ = render_scene_frame(a, p_sid, p_nf - 1, p_nf, t_sec)
            im_p = np.asarray(prev_rgba.convert("RGB"), dtype=np.uint8)
            im_c = np.asarray(cur_rgba.convert("RGB"), dtype=np.uint8)
            sh = int(alpha * H)
            cv = np.empty((H, W, 3), dtype=np.uint8)
            if sh < H:
                cv[: H - sh] = im_p[sh:]
            if sh > 0:
                cv[H - sh :] = im_c[:sh]
            cur_rgba = Image.fromarray(vertical_scroll_blur(cv, int(math.sin(alpha * math.pi) * 20)), "RGB").convert("RGBA")
        elif si < len(scene_starts) - 1 and (g1 - 1 - gf) < TRANS_HALF:
            n_sid, _, _, n_nf, _ = scene_starts[si + 1]
            dist = g1 - 1 - gf
            alpha = ease_in_out_cubic((TRANS_HALF - 1 - dist) / (2 * TRANS_HALF))
            next_rgba, _ = render_scene_frame(a, n_sid, 0, n_nf, t_sec)
            im_c = np.asarray(cur_rgba.convert("RGB"), dtype=np.uint8)
            im_n = np.asarray(next_rgba.convert("RGB"), dtype=np.uint8)
            sh = int(alpha * H)
            cv = np.empty((H, W, 3), dtype=np.uint8)
            if sh < H:
                cv[: H - sh] = im_c[sh:]
            if sh > 0:
                cv[H - sh :] = im_n[:sh]
            cur_rgba = Image.fromarray(vertical_scroll_blur(cv, int(math.sin(alpha * math.pi) * 20)), "RGB").convert("RGBA")

        active_seg = None
        for seg in segments:
            if seg["start"] - 0.08 <= t_sec <= seg["end"] + 0.35:
                active_seg = seg
                break

        return draw_chrome_and_subtitles(cur_rgba, t_sec, total_dur, lbl, active_seg, fonts, a.medallion, is_light)

    if "--preview" in sys.argv:
        previews = [
            (215, "preview_1_s1_steam.png"),
            (315, "preview_2_s2_orange.png"),
            (775, "preview_3_s4d_jigger.png"),
            (1385, "preview_4_s9_hero.png"),
            (1485, "preview_5_s9_logo.png"),
        ]
        for gf, nm in previews:
            out_p = WORK / nm
            compose_at(gf).save(out_p)
            print(f"[PREVIEW] frame={gf} -> {out_p}")
        return

    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    crf = 17
    for arg in sys.argv[1:]:
        if arg.isdigit():
            crf = int(arg)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "warning",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", str(AUDIO_PATH),
        "-map", "0:v", "-map", "1:a",
        "-c:v", "libx264", "-crf", str(crf), "-preset", "slow",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest",
        str(OUT_MP4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None
    for gf in range(total_frames):
        frame = compose_at(gf)
        proc.stdin.write(frame.tobytes())
        if gf % 150 == 0 or gf == total_frames - 1:
            print(f"  composited {gf + 1}/{total_frames} ({(gf+1)/total_frames*100:.1f}%)", flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed rc={rc}")
    sz_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    print(f"[MASTER] {OUT_MP4} crf={crf} size={sz_mb:.2f} MB")
    if sz_mb > 95.0 and crf < 19:
        print(f"Master > 95 MB ({sz_mb:.2f} MB) -> re-encoding once at crf=19")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "warning", "-i", str(OUT_MP4), "-c:v", "libx264", "-crf", "19", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-c:a", "copy", str(WORK / "_crf19.mp4")],
            check=True,
        )
        (WORK / "_crf19.mp4").replace(OUT_MP4)
        print(f"[MASTER crf=19] {OUT_MP4} size={OUT_MP4.stat().st_size / (1024*1024):.2f} MB")


if __name__ == "__main__":
    main()
