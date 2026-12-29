#!/usr/bin/env python3
"""Build the unified 9:16 1080x1920 60fps KAMOLON OSH HTML composition (zero external blockers)."""
from __future__ import annotations

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TL_PATH = ROOT / "assets" / "vo" / "timeline.json"
CUT_DIR = ROOT / "assets" / "cutouts"
GSAP_PATH = ROOT / "assets" / "js" / "gsap.min.js"
OUT_HTML = ROOT / "output" / "kamolon-osh-besh-olam.html"


def img_uri(filename: str) -> str:
    p = CUT_DIR / filename
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def main() -> None:
    tl = json.loads(TL_PATH.read_text(encoding="utf-8"))
    gsap_js = GSAP_PATH.read_text(encoding="utf-8")

    # Inline cutouts as base64 data URIs so the HTML is 100% standalone AND fast in parallel Chrome workers
    assets = {
        "logo": img_uri("kamolon-logo-badge.png"),
        "toy": img_uri("lagan_toy.png"),
        "choyxona": img_uri("lagan_choyxona.png"),
        "samarqand": img_uri("lagan_samarqand.png"),
        "fargona": img_uri("lagan_fargona.png"),
        "kamolon": img_uri("lagan_kamolon.png"),
        "oshpaz": img_uri("oshpaz_hero.png"),
    }

    tl_json = json.dumps(tl, ensure_ascii=False)

    html = r"""<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=1080, initial-scale=1.0">
<title>KAMOLON OSH — Bir Lagan, Besh Olam</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Golos+Text:wght@500;600;700;800;900&family=Oswald:wght@600;700&family=Unbounded:wght@700;800;900&display=swap" rel="stylesheet">
<style>
:root {
  --crimson-deep: #140204;
  --crimson-mid: #4E0912;
  --crimson-bright: #7A0E1B;
  --neon-orange: #FF5A1F;
  --amber-hot: #FF8C24;
  --gold: #FFB830;
  --gold-bright: #FFD970;
  --cream: #FFF4E0;
  --cyan-split: #00E5FF;
  --red-split: #FF1E42;
}

* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  -webkit-font-smoothing: antialiased;
}

html, body {
  width: 1080px;
  height: 1920px;
  overflow: hidden;
  background: #0A0102;
  font-family: 'Golos Text', sans-serif;
  color: var(--cream);
  user-select: none;
}

/* Unified Master Stage (1080x1920) */
#stage {
  position: relative;
  width: 1080px;
  height: 1920px;
  overflow: hidden;
  background: #0A0102;
}

/* Unified Camera Rig — single world wrapping every act */
#camera-rig {
  position: absolute;
  inset: 0;
  width: 1080px;
  height: 1920px;
  transform-origin: 50% 48%;
  will-change: transform;
}

/* Persistent Multi-layer Atmospheric Crimson World (NO flat color, NO heavy per-pixel noise) */
#bg-world {
  position: absolute;
  inset: -60px;
  background:
    radial-gradient(ellipse 85% 60% at 50% 42%, #620D18 0%, #34050B 48%, #130204 88%, #090102 100%);
  z-index: 0;
}

.ambient-orb {
  position: absolute;
  border-radius: 50%;
  pointer-events: none;
  opacity: 0.38;
}
#orb-a { width: 720px; height: 720px; left: -120px; top: 180px; background: radial-gradient(circle, #FF5A1F 0%, rgba(255,90,31,0) 70%); }
#orb-b { width: 680px; height: 680px; right: -140px; bottom: 260px; background: radial-gradient(circle, #FFB830 0%, rgba(255,184,48,0) 72%); opacity: 0.30; }
#orb-c { width: 820px; height: 820px; left: 130px; top: 520px; background: radial-gradient(circle, #A51224 0%, rgba(165,18,36,0) 72%); opacity: 0.48; }

/* Subtle rotating Uzbek geometric rosette behind everything */
#uzbek-mandala {
  position: absolute;
  left: 50%;
  top: 46%;
  width: 1320px;
  height: 1320px;
  margin-left: -660px;
  margin-top: -660px;
  opacity: 0.12;
  pointer-events: none;
  z-index: 1;
}

/* Global Canvas 2D FX layer (steam, sparks, shockwaves, confetti, whip streaks) */
#fx-back, #fx-front {
  position: absolute;
  inset: 0;
  width: 1080px;
  height: 1920px;
  pointer-events: none;
}
#fx-back { z-index: 2; }
#fx-front { z-index: 60; }

/* Vignette framing */
#vignette {
  position: absolute;
  inset: 0;
  background: radial-gradient(ellipse 75% 68% at 50% 47%, rgba(0,0,0,0) 45%, rgba(6,0,1,0.72) 100%);
  pointer-events: none;
  z-index: 50;
}

/* Subtle top brand progress hairline (no chrome clutter) */
#top-progress {
  position: absolute;
  left: 0;
  top: 0;
  height: 6px;
  width: 100%;
  background: rgba(255, 244, 224, 0.12);
  z-index: 80;
}
#top-progress-fill {
  height: 100%;
  width: 0%;
  background: linear-gradient(90deg, #FF5A1F 0%, #FFB830 55%, #FFF4E0 100%);
  box-shadow: 0 0 18px rgba(255, 90, 31, 0.85);
}

/* Act Containers inside the single camera rig */
.act-layer {
  position: absolute;
  inset: 0;
  width: 1080px;
  height: 1920px;
  pointer-events: none;
  opacity: 0;
  visibility: hidden;
  z-index: 10;
}

/* =========================================
   ACT 1: HOOK ("TO'XTANG!") — 0-5s
   ========================================= */
#act1 {
  background: radial-gradient(circle at 50% 46%, #290307 0%, #050001 70%);
  z-index: 15;
}
#act1-flash {
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at 50% 46%, rgba(255,90,31,0.65) 0%, rgba(255,90,31,0) 62%);
  opacity: 0;
}
#hook-wrap {
  position: absolute;
  left: 0;
  right: 0;
  top: 660px;
  text-align: center;
}
.rgb-word {
  position: relative;
  display: inline-block;
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 132px;
  line-height: 1.05;
  letter-spacing: -0.02em;
  text-transform: uppercase;
}
.rgb-word .layer {
  display: block;
}
.rgb-word .layer-base {
  position: relative;
  color: var(--cream);
  text-shadow: 0 10px 40px rgba(0,0,0,0.85);
  z-index: 3;
}
.rgb-word .layer-r, .rgb-word .layer-c {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  mix-blend-mode: screen;
  opacity: 0;
  z-index: 2;
}
.rgb-word .layer-r { color: var(--red-split); }
.rgb-word .layer-c { color: var(--cyan-split); }

#hook-ring {
  position: absolute;
  left: 50%;
  top: 745px;
  width: 180px;
  height: 180px;
  margin-left: -90px;
  margin-top: -90px;
  border-radius: 50%;
  border: 6px solid var(--neon-orange);
  box-shadow: 0 0 40px rgba(255,90,31,0.9), inset 0 0 30px rgba(255,90,31,0.5);
  opacity: 0;
}

#hook-sub {
  position: absolute;
  left: 70px;
  right: 70px;
  top: 900px;
  text-align: center;
  font-family: 'Oswald', sans-serif;
  font-weight: 700;
  font-size: 86px;
  line-height: 1.12;
  letter-spacing: 0.02em;
  text-transform: uppercase;
}
#hook-sub .hw {
  display: inline-block;
  margin: 0 12px;
  opacity: 0;
}
#hook-sub .hw-accent {
  color: var(--neon-orange);
  text-shadow: 0 0 32px rgba(255,90,31,0.75);
}

#iris-wipe {
  position: absolute;
  left: 50%;
  top: 50%;
  width: 2400px;
  height: 2400px;
  margin-left: -1200px;
  margin-top: -1200px;
  border-radius: 50%;
  background: radial-gradient(circle, #FF5A1F 0%, #9E111E 50%, #3E060C 100%);
  transform: scale(0);
  opacity: 0;
  z-index: 38;
}

/* =========================================
   ACT 2: 3D LAGAN SPIN-IN — 5-12s
   ========================================= */
#act2 {
  perspective: 1700px;
  z-index: 16;
}
#act2-giant-5 {
  position: absolute;
  left: 0;
  right: 0;
  top: 230px;
  text-align: center;
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 760px;
  line-height: 0.9;
  color: transparent;
  -webkit-text-stroke: 4px rgba(255, 184, 48, 0.24);
  letter-spacing: -0.05em;
  z-index: 1;
}
#act2-halo {
  position: absolute;
  left: 50%;
  top: 760px;
  width: 880px;
  height: 620px;
  margin-left: -440px;
  margin-top: -310px;
  border-radius: 50%;
  border: 3px solid rgba(255, 90, 31, 0.65);
  box-shadow: 0 0 60px rgba(255, 90, 31, 0.55), inset 0 0 50px rgba(255, 184, 48, 0.25);
  z-index: 2;
}
#act2-lagan-wrap {
  position: absolute;
  left: 50%;
  top: 745px;
  width: 900px;
  height: 620px;
  margin-left: -450px;
  margin-top: -310px;
  transform-style: preserve-3d;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 4;
}
#act2-lagan {
  width: 880px;
  height: auto;
  filter: drop-shadow(0 0 18px rgba(255, 90, 31, 0.88));
}
#act2-title {
  position: absolute;
  left: 60px;
  right: 60px;
  top: 1125px;
  text-align: center;
  z-index: 8;
}
#act2-kicker {
  display: inline-block;
  padding: 10px 30px;
  border-radius: 999px;
  background: var(--neon-orange);
  color: #160204;
  font-family: 'Oswald', sans-serif;
  font-weight: 700;
  font-size: 38px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  box-shadow: 0 8px 30px rgba(255,90,31,0.65);
  margin-bottom: 18px;
}
#act2-line1 {
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 86px;
  line-height: 1.06;
  color: var(--cream);
  text-shadow: 0 10px 36px rgba(0,0,0,0.85);
}
#act2-line2 {
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 72px;
  line-height: 1.1;
  color: var(--gold);
  margin-top: 8px;
  text-shadow: 0 8px 30px rgba(0,0,0,0.8);
}

/* =========================================
   ACT 3: 5 WORLDS (3D Card Flip + Counter + Lower-Third)
   ========================================= */
#act3 {
  perspective: 1800px;
  z-index: 18;
}

/* Odometer Counter (video-shotcraft style) */
#counter-hud {
  position: absolute;
  top: 135px;
  left: 72px;
  right: 72px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  z-index: 30;
}
#counter-pill {
  display: flex;
  align-items: center;
  gap: 16px;
  background: rgba(20, 2, 4, 0.86);
  border: 2px solid var(--neon-orange);
  border-radius: 22px;
  padding: 12px 26px;
  box-shadow: 0 0 28px rgba(255,90,31,0.45);
}
#odometer-window {
  height: 74px;
  overflow: hidden;
  width: 96px;
  position: relative;
}
#odometer-strip {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
}
.odo-digit {
  height: 74px;
  line-height: 74px;
  text-align: center;
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 56px;
  color: var(--neon-orange);
  font-variant-numeric: tabular-nums;
}
#counter-sep {
  font-family: 'Oswald', sans-serif;
  font-size: 40px;
  color: rgba(255,244,224,0.55);
  font-variant-numeric: tabular-nums;
}
#counter-tag {
  font-family: 'Oswald', sans-serif;
  font-weight: 700;
  font-size: 36px;
  letter-spacing: 0.14em;
  color: var(--cream);
  text-transform: uppercase;
  padding: 10px 24px;
  border-radius: 999px;
  background: rgba(255, 90, 31, 0.18);
  border: 2px solid rgba(255, 184, 48, 0.45);
}
#counter-dots {
  position: absolute;
  top: 252px;
  left: 72px;
  display: flex;
  gap: 14px;
  z-index: 30;
}
.c-dot {
  width: 58px;
  height: 8px;
  border-radius: 4px;
  background: rgba(255,244,224,0.20);
  overflow: hidden;
}
.c-dot-fill {
  height: 100%;
  width: 0%;
  background: linear-gradient(90deg, var(--neon-orange), var(--gold));
}

/* 3D World Card Stage */
#card-stage {
  position: absolute;
  left: 50%;
  top: 292px;
  width: 936px;
  height: 980px;
  margin-left: -468px;
  perspective: 1800px;
  transform-style: preserve-3d;
  z-index: 10;
}

.world-card {
  position: absolute;
  inset: 0;
  border-radius: 46px;
  overflow: hidden;
  backface-visibility: hidden;
  background:
    radial-gradient(ellipse 80% 65% at 50% 42%, #7D1220 0%, #3E070E 56%, #1B0205 100%);
  border: 4px solid var(--neon-orange);
  box-shadow:
    0 0 0 2px rgba(255, 184, 48, 0.35),
    0 0 55px rgba(255, 90, 31, 0.42),
    0 34px 70px rgba(0, 0, 0, 0.72);
  opacity: 0;
  visibility: hidden;
  transform-style: preserve-3d;
}

.card-ornament {
  position: absolute;
  inset: 18px;
  border-radius: 32px;
  border: 2px solid rgba(255, 244, 224, 0.16);
  pointer-events: none;
  z-index: 1;
}

/* Giant decorative ghost word inside cards */
.card-ghost {
  position: absolute;
  left: -40px;
  right: -40px;
  top: 56px;
  text-align: center;
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 162px;
  line-height: 0.92;
  color: transparent;
  -webkit-text-stroke: 3px rgba(255, 184, 48, 0.20);
  text-transform: uppercase;
  pointer-events: none;
  z-index: 1;
  white-space: nowrap;
}

/* Lagan hero cutout inside card with NEON contour */
.card-lagan {
  position: absolute;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -48%);
  width: 730px;
  height: auto;
  filter: drop-shadow(0 0 14px rgba(255, 90, 31, 0.92));
  z-index: 4;
}

/* World 2 & World 4: Chef Cutout + Text BEHIND (W2) and IN FRONT (W4)! */
.card-oshpaz {
  position: absolute;
  bottom: -14px;
  right: 12px;
  height: 850px;
  width: auto;
  filter: drop-shadow(0 0 12px rgba(255, 90, 31, 0.88));
  z-index: 4;
}
#w2-oshpaz { right: auto; left: 50%; transform: translateX(-50%); height: 890px; z-index: 4; }
#w2-sweep-text {
  position: absolute;
  left: -30px;
  right: -30px;
  top: 165px;
  text-align: center;
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 112px;
  letter-spacing: -0.02em;
  color: var(--neon-orange);
  text-shadow: 0 0 36px rgba(255,90,31,0.85), 0 8px 20px rgba(0,0,0,0.6);
  white-space: nowrap;
  z-index: 2; /* STRICTLY BEHIND oshpaz z-index:4 */
}
#w2-mini-lagan {
  position: absolute;
  left: 36px;
  bottom: 50px;
  width: 390px;
  height: auto;
  filter: drop-shadow(0 0 12px rgba(255, 184, 48, 0.9));
  z-index: 6;
}

/* World 3: Samarqand Layered Strata Ribbons */
.strata-bar {
  position: absolute;
  left: 44px;
  right: 44px;
  height: 58px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 28px;
  font-family: 'Oswald', sans-serif;
  font-weight: 700;
  font-size: 32px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  box-shadow: 0 12px 26px rgba(0,0,0,0.45);
  z-index: 7;
}
#strata-1 { top: 68px; background: linear-gradient(90deg, #FFF4E0, #E8D5B5); color: #3D070D; }
#strata-2 { top: 140px; background: linear-gradient(90deg, #FFB830, #FF8C24); color: #240406; }
#strata-3 { top: 868px; background: linear-gradient(90deg, #FF5A1F, #96141F); color: #FFF4E0; }
#w3-lagan { top: 50%; width: 720px; z-index: 5; }

/* World 4: Farg'ona Text IN FRONT OF oshpaz! */
#w4-oshpaz { left: 50%; right: auto; transform: translateX(-50%); height: 890px; z-index: 4; }
#w4-mini-lagan {
  position: absolute;
  right: 30px;
  top: 72px;
  width: 390px;
  height: auto;
  filter: drop-shadow(0 0 14px rgba(255, 90, 31, 0.92)) drop-shadow(0 18px 28px rgba(0,0,0,0.75));
  z-index: 3;
}
#w4-front-text {
  position: absolute;
  left: 0;
  right: 0;
  top: 470px;
  text-align: center;
  z-index: 7; /* STRICTLY IN FRONT OF oshpaz z-index:4 */
  pointer-events: none;
}
#w4-front-text .f-main {
  display: block;
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 118px;
  color: var(--cream);
  -webkit-text-stroke: 4px #240407;
  paint-order: stroke fill;
  text-shadow: 0 12px 30px rgba(0,0,0,0.9), 0 0 40px rgba(255,90,31,0.85);
  white-space: nowrap;
}
#w4-front-text .f-sub {
  display: inline-block;
  margin-top: 10px;
  padding: 8px 34px;
  background: var(--neon-orange);
  color: #160204;
  font-family: 'Oswald', sans-serif;
  font-weight: 700;
  font-size: 56px;
  letter-spacing: 0.16em;
  border-radius: 14px;
  box-shadow: 0 12px 30px rgba(0,0,0,0.7);
}

/* World 5: Kamolon Signature + Official Untouched Logo Badge */
#w5-aura-1, #w5-aura-2 {
  position: absolute;
  left: 50%;
  top: 52%;
  border-radius: 50%;
  border: 4px solid var(--gold);
  box-shadow: 0 0 45px rgba(255, 184, 48, 0.7), inset 0 0 40px rgba(255, 184, 48, 0.25);
  transform: translate(-50%, -50%);
  z-index: 2;
}
#w5-aura-1 { width: 690px; height: 690px; }
#w5-aura-2 { width: 830px; height: 830px; border-style: dashed; border-color: rgba(255, 90, 31, 0.75); }
#w5-logo-badge {
  position: absolute;
  right: 40px;
  top: 36px;
  width: 220px;
  height: 220px;
  border-radius: 50%;
  box-shadow: 0 0 38px rgba(255, 184, 48, 0.85), 0 16px 36px rgba(0, 0, 0, 0.75);
  z-index: 8;
}
#w5-lagan { top: 58%; width: 820px; z-index: 5; }

/* Broadcast Lower-Third Strap (lower-thirds skill) */
#lower-third {
  position: absolute;
  left: 72px;
  right: 72px;
  top: 1306px;
  height: 196px;
  display: flex;
  align-items: stretch;
  background: rgba(18, 2, 4, 0.94);
  border-radius: 26px;
  border: 2px solid rgba(255, 184, 48, 0.42);
  box-shadow: 0 20px 44px rgba(0,0,0,0.72), 0 0 30px rgba(255,90,31,0.28);
  overflow: hidden;
  z-index: 28;
}
#lt-accent {
  width: 22px;
  background: linear-gradient(180deg, var(--gold) 0%, var(--neon-orange) 100%);
  flex-shrink: 0;
}
#lt-body {
  flex: 1;
  padding: 24px 36px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  position: relative;
}
#lt-num {
  position: absolute;
  right: 32px;
  top: 50%;
  transform: translateY(-50%);
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 92px;
  color: rgba(255, 184, 48, 0.16);
  font-variant-numeric: tabular-nums;
}
#lt-title {
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 52px;
  line-height: 1.08;
  color: var(--cream);
  text-transform: uppercase;
  padding-right: 130px;
}
#lt-sub {
  margin-top: 10px;
  font-family: 'Golos Text', sans-serif;
  font-weight: 700;
  font-size: 36px;
  color: var(--gold);
  padding-right: 120px;
}

/* =========================================
   ACT 4: DUOTONE PALETTE SHIFTS + HALFTONE + WHIP-PAN (32-42s)
   ========================================= */
#act4 {
  z-index: 20;
  overflow: hidden;
}
.duo-panel {
  position: absolute;
  inset: 0;
  width: 1080px;
  height: 1920px;
  overflow: hidden;
}
/* SVG halftone dot pattern overlay */
.halftone {
  position: absolute;
  inset: 0;
  opacity: 0.28;
  pointer-events: none;
  z-index: 2;
}
#duo-red {
  background: radial-gradient(circle at 50% 42%, #B81629 0%, #5B0610 62%, #2B0206 100%);
  z-index: 1;
}
#duo-gold {
  background: radial-gradient(circle at 50% 44%, #FFCA4B 0%, #D97A00 54%, #522300 100%);
  z-index: 2;
}
#duo-cream {
  background: radial-gradient(circle at 50% 40%, #FFF7E8 0%, #F5E1BE 65%, #DFC08E 100%);
  z-index: 3;
}
.duo-poster-img {
  position: absolute;
  left: 50%;
  top: 740px;
  transform: translate(-50%, -50%);
  z-index: 4;
}
#duo-red-img {
  width: 860px;
  filter: contrast(1.22) saturate(1.28) drop-shadow(0 0 20px rgba(255,90,31,0.88));
}
#duo-gold-img {
  height: 820px;
  top: 725px;
  filter: contrast(1.20) saturate(1.15) drop-shadow(0 0 20px rgba(255,217,112,0.85));
}
.duo-cream-collage {
  position: absolute;
  filter: contrast(1.18) saturate(1.22) drop-shadow(0 24px 36px rgba(60,8,14,0.45));
  z-index: 4;
}
#dc-1 { width: 470px; left: 50%; top: 510px; margin-left: -235px; z-index: 6; }
#dc-2 { width: 420px; left: 95px; top: 800px; z-index: 5; }
#dc-3 { width: 420px; right: 95px; top: 800px; z-index: 5; }

.duo-title-wrap {
  position: absolute;
  left: 60px;
  right: 60px;
  top: 1215px;
  text-align: center;
  z-index: 12;
}
.duo-badge {
  display: inline-block;
  padding: 10px 28px;
  border-radius: 999px;
  font-family: 'Oswald', sans-serif;
  font-weight: 700;
  font-size: 36px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  margin-bottom: 18px;
}
.duo-head {
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 88px;
  line-height: 1.06;
  text-transform: uppercase;
}
#duo-red .duo-badge { background: var(--neon-orange); color: #1A0204; }
#duo-red .duo-head { color: var(--cream); text-shadow: 0 10px 30px rgba(0,0,0,0.7); }
#duo-gold .duo-badge { background: #1E0B00; color: var(--gold-bright); }
#duo-gold .duo-head { color: #1E0B00; text-shadow: 0 4px 0 rgba(255,244,224,0.45); }
#duo-cream .duo-badge { background: #6E0914; color: var(--cream); }
#duo-cream .duo-head { color: #5B0610; text-shadow: 0 6px 0 rgba(255,90,31,0.22); }

/* SVG animated line frame on Act 4 */
.duo-svg-ring {
  position: absolute;
  left: 50%;
  top: 760px;
  width: 920px;
  height: 920px;
  margin-left: -460px;
  margin-top: -460px;
  z-index: 3;
  pointer-events: none;
}

/* =========================================
   ACT 5: EMOTIONAL (42-51.25s)
   ========================================= */
#act5 {
  z-index: 22;
}
#em-lagan-wrap {
  position: absolute;
  left: 50%;
  top: 590px;
  width: 780px;
  height: 540px;
  margin-left: -390px;
  margin-top: -270px;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 4;
}
#em-lagan {
  width: 760px;
  height: auto;
  filter: drop-shadow(0 0 26px rgba(255, 184, 48, 0.58));
}
#em-arc-svg {
  position: absolute;
  left: 50%;
  top: 590px;
  width: 860px;
  height: 860px;
  margin-left: -430px;
  margin-top: -430px;
  z-index: 3;
}
#em-bloom {
  position: absolute;
  left: 50%;
  top: 1120px;
  width: 900px;
  height: 460px;
  margin-left: -450px;
  margin-top: -230px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255, 184, 48, 0.55) 0%, rgba(255, 90, 31, 0.22) 45%, rgba(0,0,0,0) 74%);
  opacity: 0;
  z-index: 2;
}
#em-lines {
  position: absolute;
  left: 72px;
  right: 72px;
  top: 980px;
  text-align: center;
  z-index: 8;
}
.em-line {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  opacity: 0;
}
#em-l1 {
  font-family: 'Golos Text', sans-serif;
  font-weight: 800;
  font-size: 62px;
  line-height: 1.24;
  color: var(--cream);
  text-shadow: 0 8px 30px rgba(0,0,0,0.85);
}
#em-l2, #em-l3 {
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 92px;
  line-height: 1.15;
  color: var(--cream);
  text-shadow: 0 10px 38px rgba(0,0,0,0.85);
}
.em-gold {
  color: var(--gold-bright);
  text-shadow: 0 0 42px rgba(255, 184, 48, 0.9), 0 8px 24px rgba(0,0,0,0.8);
}
.em-orange {
  color: var(--neon-orange);
  text-shadow: 0 0 42px rgba(255, 90, 31, 0.9), 0 8px 24px rgba(0,0,0,0.8);
}
#riser-meter {
  position: absolute;
  left: 240px;
  right: 240px;
  top: 1360px;
  height: 10px;
  border-radius: 5px;
  background: rgba(255, 244, 224, 0.14);
  overflow: hidden;
  z-index: 8;
}
#riser-meter-fill {
  height: 100%;
  width: 0%;
  background: linear-gradient(90deg, var(--neon-orange), var(--gold-bright));
  box-shadow: 0 0 20px var(--gold);
}

/* =========================================
   ACT 6: FINALE (51.25-60.0s)
   ========================================= */
#act6 {
  z-index: 25;
}
#fin-flash {
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at 50% 45%, #FFF4E0 0%, #FFB830 28%, #FF5A1F 60%, rgba(20,2,4,0) 100%);
  opacity: 0;
  z-index: 30;
}

/* B-roll flash cuts (talking-head-b-roll rapid cuts) */
#fin-broll {
  position: absolute;
  inset: 0;
  z-index: 4;
}
.broll-card {
  position: absolute;
  left: 50%;
  top: 50%;
  width: 780px;
  height: auto;
  transform: translate(-50%, -50%);
  opacity: 0;
  filter: drop-shadow(0 0 36px rgba(255, 90, 31, 0.85)) drop-shadow(0 28px 46px rgba(0,0,0,0.8));
}

/* Hero Slam "OSH BIRLASHTIRADI!" */
#fin-slam-wrap {
  position: absolute;
  left: 44px;
  right: 44px;
  top: 660px;
  padding: 36px 28px;
  border-radius: 36px;
  background: radial-gradient(ellipse 90% 85% at 50% 50%, rgba(20,2,4,0.82) 0%, rgba(20,2,4,0.35) 68%, rgba(20,2,4,0) 100%);
  text-align: center;
  z-index: 12;
}
#fin-slam {
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 92px;
  line-height: 1.06;
  color: var(--cream);
  text-transform: uppercase;
  text-shadow: 0 12px 44px rgba(0,0,0,0.95), 0 0 42px rgba(255,90,31,0.82);
}
#fin-slam span {
  display: block;
  color: var(--gold-bright);
  font-size: 76px;
}

/* Orbital Rotating Lagan Rings + Official Untouched Logo */
#fin-lockup {
  position: absolute;
  inset: 0;
  opacity: 0;
  z-index: 14;
}
#orbit-ring-svg {
  position: absolute;
  left: 50%;
  top: 560px;
  width: 960px;
  height: 960px;
  margin-left: -480px;
  margin-top: -480px;
  z-index: 2;
}
#orbit-lagans {
  position: absolute;
  left: 540px;
  top: 560px;
  width: 0;
  height: 0;
  z-index: 4;
}
.orbit-item {
  position: absolute;
  width: 196px;
  height: 196px;
  margin-left: -98px;
  margin-top: -98px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.orbit-item img {
  width: 100%;
  height: auto;
  filter: drop-shadow(0 0 14px rgba(255,184,48,0.85)) drop-shadow(0 14px 24px rgba(0,0,0,0.75));
}

/* Exact unaltered KAMOLON OSH circular white medallion */
#fin-logo-wrap {
  position: absolute;
  left: 50%;
  top: 560px;
  width: 326px;
  height: 326px;
  margin-left: -163px;
  margin-top: -163px;
  border-radius: 50%;
  box-shadow:
    0 0 0 8px rgba(255, 184, 48, 0.90),
    0 0 58px rgba(255, 90, 31, 0.78),
    0 24px 55px rgba(0, 0, 0, 0.85);
  overflow: hidden;
  z-index: 8;
}
#fin-logo-wrap img {
  width: 100%;
  height: 100%;
  display: block;
}

#fin-brand-text {
  position: absolute;
  left: 60px;
  right: 60px;
  top: 1020px;
  text-align: center;
  z-index: 10;
}
#fin-brand-title {
  font-family: 'Unbounded', sans-serif;
  font-weight: 900;
  font-size: 86px;
  line-height: 1.05;
  color: var(--cream);
  text-shadow: 0 10px 36px rgba(0,0,0,0.9);
  letter-spacing: 0.01em;
}
#fin-slogan {
  margin-top: 18px;
  font-family: 'Oswald', sans-serif;
  font-weight: 700;
  font-size: 52px;
  letter-spacing: 0.06em;
  color: var(--gold-bright);
  text-transform: uppercase;
}
#fin-cta {
  display: inline-block;
  margin-top: 40px;
  padding: 26px 46px;
  border-radius: 30px;
  background: linear-gradient(135deg, #FF5A1F 0%, #E03616 100%);
  border: 3px solid var(--gold-bright);
  box-shadow: 0 0 42px rgba(255, 90, 31, 0.8), 0 18px 36px rgba(0,0,0,0.75);
  font-family: 'Golos Text', sans-serif;
  font-weight: 800;
  font-size: 40px;
  line-height: 1.25;
  color: #FFFFFF;
  max-width: 900px;
}

/* =========================================
   GLOBAL KARAOKE WORD-BY-WORD CAPTIONS (remotion-captions style)
   ========================================= */
#caption-bar {
  position: absolute;
  left: 68px;
  right: 68px;
  bottom: 180px;
  min-height: 120px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  align-content: center;
  gap: 8px 14px;
  padding: 18px 28px;
  border-radius: 26px;
  background: rgba(16, 2, 4, 0.78);
  border: 1.5px solid rgba(255, 184, 48, 0.28);
  box-shadow: 0 14px 36px rgba(0, 0, 0, 0.65);
  z-index: 75;
  opacity: 0;
  pointer-events: none;
}
.cap-word {
  display: inline-block;
  font-family: 'Golos Text', sans-serif;
  font-weight: 800;
  font-size: 44px;
  line-height: 1.18;
  padding: 4px 12px;
  border-radius: 12px;
  color: rgba(255, 244, 224, 0.50);
  transform-origin: center center;
}
.cap-word.past {
  color: var(--cream);
}
.cap-word.active {
  color: #FFFFFF;
  background: var(--neon-orange);
  box-shadow: 0 0 22px rgba(255, 90, 31, 0.75);
  transform: scale(1.07);
}
.cap-word.emph:not(.active).past {
  color: var(--gold-bright);
}
</style>
</head>
<body>
<div id="stage">
  <div id="top-progress"><div id="top-progress-fill"></div></div>

  <!-- Unified World & Camera Rig -->
  <div id="camera-rig">
    <div id="bg-world">
      <div class="ambient-orb" id="orb-a"></div>
      <div class="ambient-orb" id="orb-b"></div>
      <div class="ambient-orb" id="orb-c"></div>
    </div>

    <!-- Subtle rotating Uzbek geometric rosette -->
    <svg id="uzbek-mandala" viewBox="0 0 1000 1000" fill="none" xmlns="http://www.w3.org/2000/svg">
      <g stroke="#FFB830" stroke-width="2">
        <circle cx="500" cy="500" r="460" stroke-dasharray="14 14"/>
        <circle cx="500" cy="500" r="395"/>
        <circle cx="500" cy="500" r="320" stroke-dasharray="8 16"/>
        <circle cx="500" cy="500" r="240"/>
        <rect x="240" y="240" width="520" height="520"/>
        <rect x="240" y="240" width="520" height="520" transform="rotate(45 500 500)"/>
        <rect x="295" y="295" width="410" height="410" transform="rotate(22.5 500 500)"/>
        <rect x="295" y="295" width="410" height="410" transform="rotate(67.5 500 500)"/>
      </g>
    </svg>

    <canvas id="fx-back" width="1080" height="1920"></canvas>

    <!-- ACT 1: HOOK (0-5s) -->
    <div class="act-layer" id="act1">
      <div id="act1-flash"></div>
      <div id="hook-ring"></div>
      <div id="hook-wrap">
        <div class="rgb-word" id="hook-word">
          <span class="layer layer-r" aria-hidden="true">TO'XTANG!</span>
          <span class="layer layer-c" aria-hidden="true">TO'XTANG!</span>
          <span class="layer layer-base">TO'XTANG!</span>
        </div>
      </div>
      <div id="hook-sub">
        <span class="hw" id="hw-0">Bu</span>
        <span class="hw hw-accent" id="hw-1">oddiy</span>
        <span class="hw" id="hw-2">osh</span>
        <span class="hw hw-accent" id="hw-3">emas.</span>
      </div>
    </div>

    <div id="iris-wipe"></div>

    <!-- ACT 2: 3D LAGAN SPIN-IN (5-12s) -->
    <div class="act-layer" id="act2">
      <div id="act2-giant-5">5</div>
      <div id="act2-halo"></div>
      <div id="act2-lagan-wrap">
        <img id="act2-lagan" data-img="kamolon" alt="Kamolon lagan">
      </div>
      <div id="act2-title">
        <div id="act2-kicker">BIR LAGAN — BESH OLAM</div>
        <div id="act2-line1">5 XIL OSH</div>
        <div id="act2-line2">— BIR LAGANDA</div>
      </div>
    </div>

    <!-- ACT 3: BESH OLAM (12-32s) -->
    <div class="act-layer" id="act3">
      <div id="counter-hud">
        <div id="counter-pill">
          <div id="odometer-window">
            <div id="odometer-strip">
              <div class="odo-digit">01</div>
              <div class="odo-digit">02</div>
              <div class="odo-digit">03</div>
              <div class="odo-digit">04</div>
              <div class="odo-digit">05</div>
            </div>
          </div>
          <div id="counter-sep">/ 05</div>
        </div>
        <div id="counter-tag">BESH OLAM</div>
      </div>
      <div id="counter-dots">
        <div class="c-dot"><div class="c-dot-fill" id="dot-1"></div></div>
        <div class="c-dot"><div class="c-dot-fill" id="dot-2"></div></div>
        <div class="c-dot"><div class="c-dot-fill" id="dot-3"></div></div>
        <div class="c-dot"><div class="c-dot-fill" id="dot-4"></div></div>
        <div class="c-dot"><div class="c-dot-fill" id="dot-5"></div></div>
      </div>

      <div id="card-stage">
        <!-- World 1: To'y oshi -->
        <div class="world-card" id="card-w1">
          <div class="card-ornament"></div>
          <div class="card-ghost">TO'Y OSHI</div>
          <img class="card-lagan" id="w1-lagan" data-img="toy" alt="To'y oshi">
        </div>

        <!-- World 2: Choyxona oshi (Text BEHIND chef!) -->
        <div class="world-card" id="card-w2">
          <div class="card-ornament"></div>
          <div id="w2-sweep-text">CHOYXONA</div>
          <img class="card-oshpaz" id="w2-oshpaz" data-img="oshpaz" alt="Oshpaz">
          <img id="w2-mini-lagan" data-img="choyxona" alt="Choyxona oshi">
        </div>

        <!-- World 3: Samarqand oshi (Layered strata!) -->
        <div class="world-card" id="card-w3">
          <div class="card-ornament"></div>
          <div class="strata-bar" id="strata-1"><span>01 · OQ GURUCH</span><span>SAMARQAND</span></div>
          <div class="strata-bar" id="strata-2"><span>02 · OLOVLI SABZI</span><span>QATLAM</span></div>
          <img class="card-lagan" id="w3-lagan" data-img="samarqand" alt="Samarqand oshi">
          <div class="strata-bar" id="strata-3"><span>03 · YUMSHOQ GO'SHT</span><span>GO'ZALLIK</span></div>
        </div>

        <!-- World 4: Farg'ona oshi (Text IN FRONT OF chef!) -->
        <div class="world-card" id="card-w4">
          <div class="card-ornament"></div>
          <img id="w4-mini-lagan" data-img="fargona" alt="Farg'ona oshi">
          <img class="card-oshpaz" id="w4-oshpaz" data-img="oshpaz" alt="Oshpaz">
          <div id="w4-front-text">
            <span class="f-main">FARG'ONA</span>
            <span class="f-sub">DEVZIRA</span>
          </div>
        </div>

        <!-- World 5: Kamolonning o'z imzosi + Official unaltered logo -->
        <div class="world-card" id="card-w5">
          <div class="card-ornament"></div>
          <div id="w5-aura-1"></div>
          <div id="w5-aura-2"></div>
          <div class="card-ghost">IMZO</div>
          <img id="w5-logo-badge" data-img="logo" alt="KAMOLON OSH">
          <img class="card-lagan" id="w5-lagan" data-img="kamolon" alt="Kamolon oshi">
        </div>
      </div>

      <!-- Broadcast Lower-Third Strap -->
      <div id="lower-third">
        <div id="lt-accent"></div>
        <div id="lt-body">
          <div id="lt-title">TO'Y OSHI</div>
          <div id="lt-sub">bayram ta'mi</div>
          <div id="lt-num">01</div>
        </div>
      </div>
    </div>

    <!-- ACT 4: DUOTONE PALETTE SHIFTS + HALFTONE + WHIP-PAN (32-42s) -->
    <div class="act-layer" id="act4">
      <div class="duo-panel" id="duo-red">
        <svg class="halftone" width="1080" height="1920">
          <defs><pattern id="ht-red" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="11" cy="11" r="4.5" fill="#FF5A1F"/></pattern></defs>
          <rect width="1080" height="1920" fill="url(#ht-red)"/>
        </svg>
        <svg class="duo-svg-ring" viewBox="0 0 920 920" fill="none">
          <circle id="duo-ring-r" cx="460" cy="460" r="420" stroke="#FFF4E0" stroke-width="6" stroke-dasharray="2640" stroke-dashoffset="2640"/>
        </svg>
        <img class="duo-poster-img" id="duo-red-img" data-img="kamolon" alt="Lagan">
        <div class="duo-title-wrap">
          <div class="duo-badge">TO'Q QIZIL · DUOTONE</div>
          <div class="duo-head">HAR BIR<br>LAGAN</div>
        </div>
      </div>

      <div class="duo-panel" id="duo-gold">
        <svg class="halftone" width="1080" height="1920">
          <defs><pattern id="ht-gold" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="5" fill="#3D1700"/></pattern></defs>
          <rect width="1080" height="1920" fill="url(#ht-gold)"/>
        </svg>
        <svg class="duo-svg-ring" viewBox="0 0 920 920" fill="none">
          <circle id="duo-ring-g" cx="460" cy="460" r="415" stroke="#1E0B00" stroke-width="7" stroke-dasharray="26 18"/>
        </svg>
        <img class="duo-poster-img" id="duo-gold-img" data-img="oshpaz" alt="Oshpaz">
        <div class="duo-title-wrap">
          <div class="duo-badge">OLTIN · POSTERIZE</div>
          <div class="duo-head">OLOVDA<br>PISHGAN</div>
        </div>
      </div>

      <div class="duo-panel" id="duo-cream">
        <svg class="halftone" width="1080" height="1920">
          <defs><pattern id="ht-cream" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="13" cy="13" r="4.2" fill="#FF5A1F"/></pattern></defs>
          <rect width="1080" height="1920" fill="url(#ht-cream)"/>
        </svg>
        <img class="duo-cream-collage" id="dc-1" data-img="toy" alt="To'y">
        <img class="duo-cream-collage" id="dc-2" data-img="samarqand" alt="Samarqand">
        <img class="duo-cream-collage" id="dc-3" data-img="fargona" alt="Farg'ona">
        <div class="duo-title-wrap">
          <div class="duo-badge">KREM · EDITORIAL</div>
          <div class="duo-head">YURAKDAN<br>TORTILGAN</div>
        </div>
      </div>
    </div>

    <!-- ACT 5: EMOTIONAL (42-51.25s) -->
    <div class="act-layer" id="act5">
      <svg id="em-arc-svg" viewBox="0 0 860 860" fill="none">
        <circle cx="430" cy="430" r="390" stroke="rgba(255,184,48,0.16)" stroke-width="3"/>
        <circle id="em-arc-path" cx="430" cy="430" r="390" stroke="#FFB830" stroke-width="6" stroke-linecap="round"
                stroke-dasharray="2451" stroke-dashoffset="2451" transform="rotate(-90 430 430)"/>
      </svg>
      <div id="em-lagan-wrap">
        <img id="em-lagan" data-img="kamolon" alt="Kamolon signature">
      </div>
      <div id="em-bloom"></div>
      <div id="em-lines">
        <div class="em-line" id="em-l1">Chunki osh — bu<br>shunchaki taom emas.</div>
        <div class="em-line" id="em-l2">Osh — bu<br><span class="em-gold">mehr.</span></div>
        <div class="em-line" id="em-l3">Osh — bu<br><span class="em-orange">tarix.</span></div>
      </div>
      <div id="riser-meter"><div id="riser-meter-fill"></div></div>
    </div>

    <!-- ACT 6: FINALE (51.25-60.0s) -->
    <div class="act-layer" id="act6">
      <div id="fin-flash"></div>
      <div id="fin-broll">
        <img class="broll-card" id="br-0" data-img="toy" alt="">
        <img class="broll-card" id="br-1" data-img="choyxona" alt="">
        <img class="broll-card" id="br-2" data-img="samarqand" alt="">
        <img class="broll-card" id="br-3" data-img="fargona" alt="">
        <img class="broll-card" id="br-4" data-img="oshpaz" alt="" style="width:650px;">
      </div>
      <div id="fin-slam-wrap">
        <div id="fin-slam">OSH<span>BIRLASHTIRADI!</span></div>
      </div>

      <div id="fin-lockup">
        <svg id="orbit-ring-svg" viewBox="0 0 920 920" fill="none">
          <circle id="orb-r1" cx="460" cy="460" r="355" stroke="rgba(255,184,48,0.52)" stroke-width="4" stroke-dasharray="18 14"/>
          <circle id="orb-r2" cx="460" cy="460" r="420" stroke="rgba(255,90,31,0.34)" stroke-width="3"/>
        </svg>
        <div id="orbit-lagans">
          <div class="orbit-item" id="oi-0"><img data-img="toy" alt=""></div>
          <div class="orbit-item" id="oi-1"><img data-img="choyxona" alt=""></div>
          <div class="orbit-item" id="oi-2"><img data-img="samarqand" alt=""></div>
          <div class="orbit-item" id="oi-3"><img data-img="fargona" alt=""></div>
          <div class="orbit-item" id="oi-4"><img data-img="kamolon" alt=""></div>
        </div>
        <div id="fin-logo-wrap">
          <img data-img="logo" alt="KAMOLON OSH">
        </div>
        <div id="fin-brand-text">
          <div id="fin-brand-title">KAMOLON OSH</div>
          <div id="fin-slogan">Besh xil osh — bir laganda</div>
          <div id="fin-cta">Siz qaysi olam tarafdasiz?<br>Izohda yozing!</div>
        </div>
      </div>
    </div>

    <div id="vignette"></div>
    <canvas id="fx-front" width="1080" height="1920"></canvas>
  </div>

  <!-- Global Remotion-style Word-by-Word Karaoke Captions -->
  <div id="caption-bar"></div>
</div>

<script>
__GSAP__
</script>
<script>
// Deduplicated embedded image registry (cuts HTML size ~4x while remaining 100% standalone!)
const IMG = {
  logo: "__LOGO__",
  toy: "__TOY__",
  choyxona: "__CHOYXONA__",
  samarqand: "__SAMARQAND__",
  fargona: "__FARGONA__",
  kamolon: "__KAMOLON__",
  oshpaz: "__OSHPAZ__",
};
document.querySelectorAll("img[data-img]").forEach(el => {
  const k = el.getAttribute("data-img");
  if (IMG[k]) el.src = IMG[k];
});

const TL_DATA = __TIMELINE__;
const SC = TL_DATA.scenes;
const WORDS = TL_DATA.words;
const SEGS = Object.fromEntries(TL_DATA.segments.map(s => [s.id, s]));
const WORLDS = SC.act3.worlds;

const WORLD_COPY = [
  { num: "01", title: "TO'Y OSHI", sub: "bayram ta'mi" },
  { num: "02", title: "CHOYXONA OSHI", sub: "do'stlar davrasi" },
  { num: "03", title: "SAMARQAND OSHI", sub: "qatlam-qatlam go'zallik" },
  { num: "04", title: "FARG'ONA OSHI", sub: "devzira guruchining xushbo'yligi" },
  { num: "05", title: "KAMOLON IMZOSI", sub: "Kamolonning o'z imzosi!" },
];

// Deterministic PRNG (mulberry32) — ZERO Math.random() or Date.now()
function mulberry32(seed) {
  let a = seed >>> 0;
  return function() {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Precompute deterministic particle populations
const rng = mulberry32(20260505);
const EMBERS = Array.from({ length: 58 }, () => ({
  x: rng() * 1080,
  y0: rng() * 1920,
  speed: 55 + rng() * 145,
  r: 2.2 + rng() * 5.2,
  phase: rng() * Math.PI * 2,
  drift: 18 + rng() * 44,
  hue: rng() > 0.35 ? "#FF8C24" : (rng() > 0.4 ? "#FFD970" : "#FF5A1F"),
  alpha: 0.25 + rng() * 0.55,
}));

const STEAM = Array.from({ length: 18 }, () => ({
  ox: (rng() - 0.5) * 460,
  phase: rng(),
  speed: 0.16 + rng() * 0.14,
  rad: 52 + rng() * 88,
  sway: 26 + rng() * 44,
}));

const CONFETTI_COLORS = ["#FF5A1F", "#FFB830", "#FFF4E0", "#B81629", "#FFD970"];
const CONFETTI = Array.from({ length: 110 }, (_, i) => {
  const angle = -Math.PI * 0.85 + rng() * Math.PI * 0.70;
  const spd = 420 + rng() * 760;
  return {
    vx: Math.cos(angle) * spd,
    vy: Math.sin(angle) * spd - 240,
    x0: 540 + (rng() - 0.5) * 260,
    y0: 1080 + (rng() - 0.5) * 180,
    w: 12 + rng() * 18,
    h: 7 + rng() * 10,
    rot0: rng() * 360,
    rotV: (rng() - 0.5) * 720,
    color: CONFETTI_COLORS[i % CONFETTI_COLORS.length],
    delay: rng() * 0.55,
  };
});

// Precompute caption pages from segments
const CAP_PAGES = TL_DATA.segments.map(seg => ({
  segId: seg.id,
  scene: seg.scene,
  start: seg.start,
  end: seg.end,
  words: WORDS.filter(w => w.segId === seg.id),
}));

function clamp(v, a = 0, b = 1) { return Math.max(a, Math.min(b, v)); }

// =========================================
// BUILD MASTER PAUSED GSAP TIMELINE
// =========================================
const master = gsap.timeline({ paused: true });

master.fromTo("#top-progress-fill", { width: "0%" }, { width: "100%", duration: 60.0, ease: "none" }, 0);
master.fromTo("#uzbek-mandala", { rotation: 0 }, { rotation: 165, duration: 60.0, ease: "none" }, 0);
master.fromTo("#orb-a", { x: 0, y: 0 }, { x: 160, y: 260, duration: 30, ease: "sine.inOut", yoyo: true, repeat: 1 }, 0);
master.fromTo("#orb-b", { x: 0, y: 0 }, { x: -180, y: -220, duration: 30, ease: "sine.inOut", yoyo: true, repeat: 1 }, 0);

// ---- ACT 1: HOOK (0 - 5s) ----
const s01 = SEGS.seg01, s02 = SEGS.seg02;
master.set("#act1", { autoAlpha: 1 }, 0);
master.fromTo("#hook-word",
  { scale: 2.35, opacity: 0 },
  { scale: 1.0, opacity: 1, duration: 0.28, ease: "expo.out" },
  s01.start - 0.04
);
master.fromTo("#act1-flash", { opacity: 0 }, { opacity: 0.85, duration: 0.08, ease: "power2.out" }, s01.start);
master.to("#act1-flash", { opacity: 0, duration: 0.48, ease: "power3.out" }, s01.start + 0.08);
master.fromTo("#hook-ring",
  { scale: 0.4, opacity: 1 },
  { scale: 7.2, opacity: 0, duration: 0.65, ease: "power3.out" },
  s01.start
);
master.fromTo(".rgb-word .layer-r", { x: -34, y: 8, opacity: 0.95 }, { x: -6, y: 0, opacity: 0.35, duration: 0.55, ease: "elastic.out(1,0.35)" }, s01.start);
master.fromTo(".rgb-word .layer-c", { x: 34, y: -8, opacity: 0.95 }, { x: 6, y: 0, opacity: 0.35, duration: 0.55, ease: "elastic.out(1,0.35)" }, s01.start);
master.to(".rgb-word .layer-r", { x: 0, opacity: 0, duration: 0.25 }, s02.start - 0.1);
master.to(".rgb-word .layer-c", { x: 0, opacity: 0, duration: 0.25 }, s02.start - 0.1);
master.to("#hook-wrap", { y: -120, scale: 0.78, duration: 0.42, ease: "power3.inOut" }, s02.start - 0.22);

const s02Words = WORDS.filter(w => w.segId === "seg02");
s02Words.forEach((w, idx) => {
  master.fromTo(`#hw-${idx}`,
    { opacity: 0, y: 60, scale: 0.7 },
    { opacity: 1, y: 0, scale: 1, duration: 0.28, ease: "back.out(1.7)" },
    w.start
  );
});

master.fromTo("#iris-wipe",
  { scale: 0, opacity: 1 },
  { scale: 1.4, opacity: 1, duration: 0.42, ease: "power3.in" },
  SC.act2.start - 0.42
);
master.set("#act1", { autoAlpha: 0 }, SC.act2.start);
master.to("#iris-wipe", { opacity: 0, scale: 1.75, duration: 0.45, ease: "power2.out" }, SC.act2.start);

// ---- ACT 2: 3D LAGAN SPIN-IN (5 - 12s) ----
const a2 = SC.act2, s03 = SEGS.seg03;
master.set("#act2", { autoAlpha: 1 }, a2.start);
master.fromTo("#act2-giant-5",
  { scale: 1.65, opacity: 0, y: 80 },
  { scale: 1.0, opacity: 1, y: 0, duration: 1.1, ease: "power4.out" },
  a2.start
);
master.to("#act2-giant-5", { scale: 1.08, y: -25, duration: 5.5, ease: "sine.inOut" }, a2.start + 1.1);
master.fromTo("#act2-halo",
  { scale: 0.2, opacity: 0, rotation: -35 },
  { scale: 1, opacity: 1, rotation: 0, duration: 0.95, ease: "back.out(1.4)" },
  a2.start + 0.08
);
master.to("#act2-halo", { rotation: 22, scale: 1.05, duration: 5.6, ease: "sine.inOut" }, a2.start + 1.0);
master.fromTo("#act2-lagan-wrap",
  { scale: 0.18, rotationY: -220, rotationX: 52, rotationZ: -28, y: 180, opacity: 0 },
  { scale: 1.0, rotationY: 0, rotationX: 6, rotationZ: 0, y: 0, opacity: 1, duration: 1.15, ease: "back.out(1.35)" },
  a2.start + 0.06
);
master.to("#act2-lagan-wrap",
  { rotationY: 16, rotationZ: 4, scale: 1.05, y: -18, duration: 2.8, ease: "sine.inOut" },
  a2.start + 1.3
);
master.to("#act2-lagan-wrap",
  { rotationY: -12, rotationZ: -3, scale: 1.08, y: -6, duration: 2.5, ease: "sine.inOut" },
  a2.start + 4.1
);

master.fromTo("#act2-kicker",
  { opacity: 0, y: 40, scale: 0.8 },
  { opacity: 1, y: 0, scale: 1, duration: 0.42, ease: "back.out(1.6)" },
  s03.start - 0.12
);
master.fromTo("#act2-line1",
  { opacity: 0, y: 60, scale: 0.88 },
  { opacity: 1, y: 0, scale: 1, duration: 0.48, ease: "power4.out" },
  s03.start + 0.25
);
master.fromTo("#act2-line2",
  { opacity: 0, x: -70 },
  { opacity: 1, x: 0, duration: 0.48, ease: "power4.out" },
  s03.start + 0.85
);
master.to("#act2-lagan-wrap", { scale: 1.35, opacity: 0, rotationY: 85, duration: 0.36, ease: "power2.in" }, a2.end - 0.36);
master.to("#act2-title, #act2-giant-5, #act2-halo", { opacity: 0, duration: 0.32, ease: "power2.in" }, a2.end - 0.32);
master.set("#act2", { autoAlpha: 0 }, a2.end);

// ---- ACT 3: 5 WORLDS (12 - 32s) ----
master.set("#act3", { autoAlpha: 1 }, SC.act3.start);
master.fromTo("#counter-hud, #counter-dots, #lower-third",
  { opacity: 0, y: 40 },
  { opacity: 1, y: 0, duration: 0.45, ease: "power3.out" },
  SC.act3.start
);

WORLDS.forEach((w, idx) => {
  const cardId = `#card-w${idx + 1}`;
  const isFirst = idx === 0;
  const isLast = idx === WORLDS.length - 1;
  const dur = w.end - w.start;

  master.to("#odometer-strip", {
    y: -idx * 74,
    duration: isFirst ? 0.01 : 0.42,
    ease: "back.out(1.4)",
  }, w.start);
  master.fromTo("#counter-pill",
    { scale: 1.16, borderColor: "#FFD970" },
    { scale: 1.0, borderColor: "#FF5A1F", duration: 0.45, ease: "power3.out" },
    w.start
  );
  master.fromTo(`#dot-${idx + 1}`, { width: "0%" }, { width: "100%", duration: dur, ease: "none" }, w.start);

  if (!isFirst) {
    master.to("#lt-body", { y: 14, opacity: 0, duration: 0.13, ease: "power2.in" }, w.start - 0.14);
  }
  master.fromTo("#lt-body",
    { y: -16, opacity: 0 },
    { y: 0, opacity: 1, duration: 0.32, ease: "power3.out", immediateRender: false },
    w.start + 0.01
  );

  // 3D Card Flip Entrance (explicitly animates opacity/rotationY; visibility gated deterministically inside seekTo!)
  master.fromTo(cardId,
    { rotationY: -90, scale: 0.84, opacity: 0.15 },
    { rotationY: 0, scale: 1.0, opacity: 1, duration: 0.56, ease: "back.out(1.3)", immediateRender: false },
    w.start
  );

  if (idx === 0) {
    master.fromTo("#w1-lagan", { scale: 0.86, rotation: -12 }, { scale: 1.06, rotation: 10, duration: dur, ease: "sine.inOut" }, w.start);
  } else if (idx === 1) {
    master.fromTo("#w2-oshpaz", { y: 65, scale: 0.94 }, { y: 0, scale: 1.03, duration: 0.7, ease: "back.out(1.3)" }, w.start + 0.1);
    master.fromTo("#w2-sweep-text", { x: 240, opacity: 0 }, { x: -120, opacity: 1, duration: dur - 0.15, ease: "power1.inOut" }, w.start + 0.08);
    master.fromTo("#w2-mini-lagan", { scale: 0.3, rotation: -30, opacity: 0 }, { scale: 1.0, rotation: 6, opacity: 1, duration: 0.65, ease: "back.out(1.6)" }, w.start + 0.45);
    master.to("#w2-mini-lagan", { rotation: -4, y: -12, duration: 2.4, ease: "sine.inOut" }, w.start + 1.1);
  } else if (idx === 2) {
    master.fromTo("#strata-1", { x: -240, opacity: 0 }, { x: 0, opacity: 1, duration: 0.5, ease: "power4.out" }, w.start + 0.2);
    master.fromTo("#strata-2", { x: 240, opacity: 0 }, { x: 0, opacity: 1, duration: 0.5, ease: "power4.out" }, w.start + 0.42);
    master.fromTo("#strata-3", { x: -240, opacity: 0 }, { x: 0, opacity: 1, duration: 0.5, ease: "power4.out" }, w.start + 0.65);
    master.fromTo("#w3-lagan", { scale: 0.85, y: 24 }, { scale: 1.04, y: -12, duration: dur, ease: "sine.inOut" }, w.start);
  } else if (idx === 3) {
    master.fromTo("#w4-oshpaz", { y: 65, scale: 0.94 }, { y: 0, scale: 1.03, duration: 0.7, ease: "back.out(1.3)" }, w.start + 0.1);
    master.fromTo("#w4-mini-lagan", { scale: 0.3, rotation: 35, opacity: 0 }, { scale: 1.0, rotation: -8, opacity: 1, duration: 0.65, ease: "back.out(1.6)" }, w.start + 0.28);
    master.fromTo("#w4-front-text", { x: -260, opacity: 0, scale: 0.9 }, { x: 32, opacity: 1, scale: 1.02, duration: dur - 0.3, ease: "power2.out" }, w.start + 0.25);
  } else if (idx === 4) {
    master.fromTo("#w5-aura-1", { scale: 0.65, rotation: 0 }, { scale: 1.06, rotation: 110, duration: dur, ease: "sine.inOut" }, w.start);
    master.fromTo("#w5-aura-2", { scale: 1.15, rotation: 0 }, { scale: 0.98, rotation: -120, duration: dur, ease: "none" }, w.start);
    master.fromTo("#w5-lagan", { scale: 0.82, y: 40 }, { scale: 1.06, y: -16, duration: dur, ease: "power2.out" }, w.start);
    master.fromTo("#w5-logo-badge", { scale: 2.2, rotation: -24, opacity: 0 }, { scale: 1, rotation: 0, opacity: 1, duration: 0.58, ease: "back.out(1.5)" }, w.start + 0.52);
  }

  if (!isLast) {
    master.to(cardId, { rotationY: 92, scale: 0.84, opacity: 0, duration: 0.28, ease: "power2.in" }, w.end - 0.28);
  }
});

master.to("#act3", { x: -1080, duration: 0.34, ease: "power3.in" }, SC.act3.end - 0.30);
master.set("#act3", { autoAlpha: 0, x: 0 }, SC.act3.end + 0.05);

// ---- ACT 4: DUOTONE PALETTE SHIFTS + WHIP-PAN (32 - 42s) ----
const a4 = SC.act4, a4D = a4.end - a4.start;
const tRed = a4.start;
const tGold = a4.start + a4D * 0.34;
const tCream = a4.start + a4D * 0.67;

master.set("#act4", { autoAlpha: 1 }, tRed);
master.fromTo("#duo-red", { x: 1080 }, { x: 0, duration: 0.36, ease: "power4.out" }, tRed);
master.fromTo("#duo-ring-r", { strokeDashoffset: 2640 }, { strokeDashoffset: 0, duration: 2.6, ease: "power2.inOut" }, tRed + 0.15);
master.fromTo("#duo-red-img", { scale: 0.78, rotation: -12 }, { scale: 1.06, rotation: 8, duration: tGold - tRed + 0.3, ease: "sine.inOut" }, tRed);

master.fromTo("#duo-gold", { x: 1080 }, { x: 0, duration: 0.36, ease: "power4.out" }, tGold - 0.18);
master.to("#duo-red", { x: -1080, duration: 0.36, ease: "power4.in" }, tGold - 0.18);
master.fromTo("#duo-ring-g", { rotation: 0 }, { rotation: 90, duration: tCream - tGold + 0.4, ease: "none" }, tGold - 0.15);
master.fromTo("#duo-gold-img", { scale: 1.12, y: 40 }, { scale: 1.0, y: 0, duration: 2.8, ease: "power2.out" }, tGold);

master.fromTo("#duo-cream", { x: -1080 }, { x: 0, duration: 0.36, ease: "power4.out" }, tCream - 0.18);
master.to("#duo-gold", { x: 1080, duration: 0.36, ease: "power4.in" }, tCream - 0.18);
master.fromTo("#dc-1", { scale: 0.45, rotation: -22, y: -90 }, { scale: 1.02, rotation: 6, y: 0, duration: 0.72, ease: "back.out(1.4)" }, tCream + 0.05);
master.fromTo("#dc-2", { x: -240, rotation: -28, opacity: 0 }, { x: 0, rotation: -8, opacity: 1, duration: 0.65, ease: "back.out(1.3)" }, tCream + 0.25);
master.fromTo("#dc-3", { x: 240, rotation: 28, opacity: 0 }, { x: 0, rotation: 8, opacity: 1, duration: 0.65, ease: "back.out(1.3)" }, tCream + 0.35);
master.to("#dc-1", { y: -18, rotation: -2, duration: 2.2, ease: "sine.inOut" }, tCream + 0.85);

master.to("#act4", { opacity: 0, scale: 1.12, duration: 0.48, ease: "power2.in" }, a4.end - 0.48);
master.set("#act4", { autoAlpha: 0 }, a4.end);

// ---- ACT 5: EMOTIONAL (42 - 51.25s) — ZERO LINE OVERLAP ----
const a5 = SC.act5;
const s11 = SEGS.seg11, s12 = SEGS.seg12, s13 = SEGS.seg13;
master.set("#act5", { autoAlpha: 1 }, a5.start);
master.fromTo("#em-lagan-wrap",
  { scale: 0.86, opacity: 0, y: 36 },
  { scale: 1.04, opacity: 1, y: -10, duration: a5.end - a5.start, ease: "sine.inOut" },
  a5.start
);
master.fromTo("#em-arc-path",
  { strokeDashoffset: 2451 },
  { strokeDashoffset: 0, duration: a5.end - a5.start - 0.4, ease: "power1.inOut" },
  a5.start
);
// Line 1: enters at s11.start, fully gone by s12.start - 0.16
master.fromTo("#em-l1", { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.55, ease: "power3.out" }, s11.start - 0.10);
master.to("#em-l1", { opacity: 0, y: -28, duration: 0.28, ease: "power2.in" }, s12.start - 0.44);
// Line 2 ("Osh — bu mehr."): enters at s12.start - 0.08, fully gone by s13.start - 0.16
master.fromTo("#em-l2", { opacity: 0, scale: 0.88, y: 32 }, { opacity: 1, scale: 1.0, y: 0, duration: 0.46, ease: "back.out(1.4)" }, s12.start - 0.08);
master.fromTo("#em-bloom", { opacity: 0, scale: 0.6 }, { opacity: 0.88, scale: 1.25, duration: 0.72, ease: "power2.out" }, s12.start + 0.30);
master.to("#em-bloom", { opacity: 0.22, duration: 0.45 }, s13.start - 0.45);
master.to("#em-l2", { opacity: 0, y: -28, duration: 0.26, ease: "power2.in" }, s13.start - 0.42);
// Line 3 ("Osh — bu tarix."): enters at s13.start - 0.08 (ZERO overlap with line 2!)
master.fromTo("#em-l3", { opacity: 0, scale: 0.88, y: 32 }, { opacity: 1, scale: 1.04, y: 0, duration: 0.46, ease: "back.out(1.4)" }, s13.start - 0.08);
master.fromTo("#em-bloom", { opacity: 0.22, scale: 0.8 }, { opacity: 1.0, scale: 1.55, duration: a5.end - s13.start, ease: "power2.in", immediateRender: false }, s13.start + 0.25);
master.fromTo("#riser-meter-fill", { width: "0%" }, { width: "100%", duration: 3.6, ease: "power2.in" }, a5.end - 3.6);
master.to("#act5", { opacity: 0, scale: 1.18, duration: 0.25, ease: "power3.in" }, a5.end - 0.25);
master.set("#act5", { autoAlpha: 0 }, a5.end);

// ---- ACT 6: FINALE (51.25 - 60.0s) ----
const a6 = SC.act6, s14 = SEGS.seg14, s15 = SEGS.seg15, s16 = SEGS.seg16;
master.set("#act6", { autoAlpha: 1 }, a6.start);
master.fromTo("#fin-flash", { opacity: 0.96 }, { opacity: 0, duration: 0.62, ease: "power3.out" }, a6.start);

for (let i = 0; i < 5; i++) {
  const bt = a6.start + i * 0.24;
  master.set(`#br-${i}`, { autoAlpha: 1, opacity: 0.88 }, bt);
  master.fromTo(`#br-${i}`, { scale: 1.24, rotation: (i % 2 === 0 ? -5 : 5) }, { scale: 1.0, rotation: 0, duration: 0.22, ease: "power2.out" }, bt);
  master.set(`#br-${i}`, { opacity: 0, autoAlpha: 0 }, bt + 0.23);
}

master.fromTo("#fin-slam-wrap",
  { scale: 2.0, opacity: 0 },
  { scale: 1.0, opacity: 1, duration: 0.36, ease: "expo.out" },
  s14.start - 0.14
);
master.to("#fin-slam-wrap", { opacity: 0, scale: 0.72, y: -120, duration: 0.28, ease: "power2.in" }, s15.start - 0.18);

master.fromTo("#fin-lockup", { opacity: 0, scale: 0.92 }, { opacity: 1, scale: 1, duration: 0.55, ease: "power3.out" }, s15.start - 0.10);
master.fromTo("#orb-r1", { rotation: 0, transformOrigin: "50% 50%" }, { rotation: 180, duration: a6.end - s15.start + 0.2, ease: "none" }, s15.start - 0.10);
master.fromTo("#fin-logo-wrap",
  { scale: 0.25, rotation: -18 },
  { scale: 1.0, rotation: 0, duration: 0.65, ease: "back.out(1.45)" },
  s15.start - 0.04
);
master.fromTo("#fin-brand-title", { y: 45, opacity: 0 }, { y: 0, opacity: 1, duration: 0.45, ease: "power4.out" }, s15.start + 0.18);
master.fromTo("#fin-slogan", { y: 36, opacity: 0 }, { y: 0, opacity: 1, duration: 0.45, ease: "power3.out" }, s15.start + 0.95);
master.fromTo("#fin-cta",
  { scale: 0.68, y: 48, opacity: 0 },
  { scale: 1.0, y: 0, opacity: 1, duration: 0.52, ease: "back.out(1.6)" },
  s16.start - 0.12
);
master.to("#fin-cta", { scale: 1.05, duration: 0.72, ease: "sine.inOut", yoyo: true, repeat: 3 }, s16.start + 0.6);

// =========================================
// DETERMINISTIC STATE HELPERS (100% scrub-safe in any direction!)
// =========================================
const fxBack = document.getElementById("fx-back").getContext("2d");
const fxFront = document.getElementById("fx-front").getContext("2d");
const camRig = document.getElementById("camera-rig");
const capBar = document.getElementById("caption-bar");
const orbitItems = [0,1,2,3,4].map(i => document.getElementById(`oi-${i}`));
const worldCards = [0,1,2,3,4].map(i => document.getElementById(`card-w${i+1}`));
const ltTitleEl = document.getElementById("lt-title");
const ltSubEl = document.getElementById("lt-sub");
const ltNumEl = document.getElementById("lt-num");

let activePageId = null;

function updateWorldAndLowerThird(t) {
  let activeIdx = 0;
  for (let i = 0; i < WORLDS.length; i++) {
    if (t >= WORLDS[i].start) activeIdx = i;
  }
  const c = WORLD_COPY[activeIdx];
  if (ltTitleEl.textContent !== c.title) ltTitleEl.textContent = c.title;
  if (ltSubEl.textContent !== c.sub) ltSubEl.textContent = c.sub;
  if (ltNumEl.textContent !== c.num) ltNumEl.textContent = c.num;

  const inAct3 = (t >= SC.act3.start - 0.05 && t <= SC.act3.end + 0.06);
  for (let i = 0; i < worldCards.length; i++) {
    const w = WORLDS[i];
    const vis = inAct3 && (t >= w.start - 0.02 && t < w.end + 0.02);
    worldCards[i].style.visibility = vis ? "visible" : "hidden";
    if (vis) worldCards[i].style.zIndex = String(10 + i);
  }
}

function updateCaptions(t) {
  const page = CAP_PAGES.find(p => t >= p.start - 0.10 && t <= p.end + 0.18);
  if (!page || page.segId === "seg15" || page.segId === "seg16") {
    capBar.style.opacity = "0";
    return;
  }
  capBar.style.opacity = "1";
  if (activePageId !== page.segId) {
    activePageId = page.segId;
    capBar.innerHTML = page.words.map((w, i) => `<span class="cap-word${w.emphasis ? ' emph' : ''}" id="cw-${i}">${w.word}</span>`).join("");
  }
  page.words.forEach((w, i) => {
    const el = document.getElementById(`cw-${i}`);
    if (!el) return;
    if (t >= w.start && t < w.end + 0.04) {
      el.className = "cap-word active" + (w.emphasis ? " emph" : "");
    } else if (t >= w.end + 0.04) {
      el.className = "cap-word past" + (w.emphasis ? " emph" : "");
    } else {
      el.className = "cap-word" + (w.emphasis ? " emph" : "");
    }
  });
}

function updateCamera(t) {
  let tx = Math.sin(t * 0.72) * 8;
  let ty = Math.cos(t * 0.56) * 10;
  let sc = 1.0 + Math.sin(t * 0.45) * 0.015;
  let rot = Math.sin(t * 0.35) * 0.35;

  const dt1 = t - s01.start;
  if (dt1 >= 0 && dt1 < 0.65) {
    const decay = Math.pow(1 - dt1 / 0.65, 2);
    tx += Math.sin(dt1 * 92) * 28 * decay;
    ty += Math.cos(dt1 * 78) * 22 * decay;
    rot += Math.sin(dt1 * 64) * 2.2 * decay;
    sc += 0.06 * decay;
  }

  for (const w of WORLDS) {
    const dw = t - w.start;
    if (dw >= 0 && dw < 0.28) {
      const dec = 1 - dw / 0.28;
      sc += 0.025 * dec;
      ty += Math.sin(dw * 60) * 6 * dec;
    }
  }

  if (t >= a5.start && t < a5.end) {
    const p = (t - a5.start) / (a5.end - a5.start);
    sc = 1.0 + p * 0.085;
    tx = Math.sin(t * 0.35) * 5;
    ty = Math.cos(t * 0.28) * 6;
    rot = 0;
  }

  const dt6 = t - a6.start;
  if (dt6 >= 0 && dt6 < 0.55) {
    const dec = Math.pow(1 - dt6 / 0.55, 2);
    tx += Math.sin(dt6 * 88) * 22 * dec;
    ty += Math.cos(dt6 * 72) * 18 * dec;
    sc += 0.055 * dec;
  }

  camRig.style.transform = `translate3d(${tx.toFixed(2)}px, ${ty.toFixed(2)}px, 0) scale(${sc.toFixed(4)}) rotate(${rot.toFixed(3)}deg)`;
}

function updateOrbit(t) {
  if (t < s15.start - 0.15) return;
  const elapsed = Math.max(0, t - s15.start);
  const rx = 385, ry = 212;
  orbitItems.forEach((el, i) => {
    const ang = elapsed * 0.85 + 0.55 + (i / 5) * Math.PI * 2;
    const x = Math.cos(ang) * rx;
    const y = Math.sin(ang) * ry;
    const depth = (Math.sin(ang) + 1) * 0.5;
    const scale = 0.56 + depth * 0.36;
    el.style.transform = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0) scale(${scale.toFixed(3)})`;
    el.style.opacity = (0.55 + depth * 0.45).toFixed(3);
    el.style.zIndex = depth > 0.5 ? "10" : "3";
  });
}

function drawParticles(t) {
  fxBack.clearRect(0, 0, 1080, 1920);
  fxFront.clearRect(0, 0, 1080, 1920);

  const isCream = (t >= tCream - 0.05 && t < a4.end - 0.1);
  const isEmotional = (t >= a5.start && t < a5.end);
  const emberBoost = isEmotional ? 0.55 + Math.pow(clamp((t - s13.start) / 3.0), 2) * 1.4 : 1.0;

  if (!isCream) {
    fxBack.save();
    for (const e of EMBERS) {
      const y = ((e.y0 - t * e.speed * (isEmotional ? 0.55 : 1.0)) % 2020 + 2020) % 2020 - 50;
      const x = e.x + Math.sin(t * 1.4 + e.phase) * e.drift;
      const a = clamp(e.alpha * emberBoost * (0.6 + 0.4 * Math.sin(t * 3.1 + e.phase)), 0, 0.85);
      fxBack.globalAlpha = a;
      fxBack.fillStyle = e.hue;
      fxBack.beginPath();
      fxBack.arc(x, y, e.r, 0, Math.PI * 2);
      fxBack.fill();
    }
    fxBack.restore();
  }

  const showSteam2 = (t >= a2.start + 0.4 && t <= a2.end);
  const showSteam5 = (t >= a5.start && t <= a5.end);
  if (showSteam2 || showSteam5) {
    const baseY = showSteam2 ? 690 : 540;
    const baseOp = showSteam2 ? 0.19 : 0.14;
    fxFront.save();
    for (const s of STEAM) {
      const p = (t * s.speed + s.phase) % 1.0;
      const x = 540 + s.ox + Math.sin(p * Math.PI * 2 + s.phase * 9) * s.sway;
      const y = baseY - p * 440;
      const r = s.rad * (0.65 + p * 0.9);
      const a = Math.sin(p * Math.PI) * baseOp;
      const g = fxFront.createRadialGradient(x, y, 0, x, y, r);
      g.addColorStop(0, `rgba(255,244,224,${a.toFixed(3)})`);
      g.addColorStop(1, "rgba(255,244,224,0)");
      fxFront.fillStyle = g;
      fxFront.beginPath();
      fxFront.arc(x, y, r, 0, Math.PI * 2);
      fxFront.fill();
    }
    fxFront.restore();
  }

  const whipTs = [tRed, tGold - 0.18, tCream - 0.18];
  for (const wt of whipTs) {
    const dw = t - wt;
    if (dw >= 0 && dw < 0.34) {
      const env = Math.sin((dw / 0.34) * Math.PI);
      fxFront.save();
      fxFront.strokeStyle = `rgba(255, 244, 224, ${(env * 0.52).toFixed(3)})`;
      fxFront.lineWidth = 4;
      for (let i = 0; i < 14; i++) {
        const ly = 140 + i * 124;
        const lx = ((i * 213 + dw * 3600) % 1400) - 200;
        fxFront.beginPath();
        fxFront.moveTo(lx, ly);
        fxFront.lineTo(lx + 240, ly);
        fxFront.stroke();
      }
      fxFront.restore();
    }
  }

  const bursts = [a6.start, s16.end - 0.15];
  for (const bt of bursts) {
    const dt = t - bt;
    if (dt >= 0 && dt < 4.5) {
      fxFront.save();
      for (const c of CONFETTI) {
        const ct = dt - c.delay;
        if (ct <= 0 || ct > 3.6) continue;
        const x = c.x0 + c.vx * ct;
        const y = c.y0 + c.vy * ct + 0.5 * 580 * ct * ct;
        if (y > 2000 || x < -80 || x > 1160) continue;
        const alpha = ct > 2.6 ? clamp(1 - (ct - 2.6) / 1.0) : 1.0;
        fxFront.save();
        fxFront.globalAlpha = alpha * 0.92;
        fxFront.translate(x, y);
        fxFront.rotate(((c.rot0 + c.rotV * ct) * Math.PI) / 180);
        fxFront.fillStyle = c.color;
        fxFront.fillRect(-c.w / 2, -c.h / 2, c.w, c.h);
        fxFront.restore();
      }
      fxFront.restore();
    }
  }
}

window.seekTo = function(sec) {
  const t = clamp(Number(sec) || 0, 0, 60.0);
  master.time(t, true);
  updateWorldAndLowerThird(t);
  updateCamera(t);
  updateOrbit(t);
  updateCaptions(t);
  drawParticles(t);
};

window.seekTo(0);

if (!location.search.includes("capture=1")) {
  let t0 = performance.now();
  function tick(now) {
    const t = ((now - t0) / 1000) % 60.0;
    window.seekTo(t);
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}
</script>
</body>
</html>
"""

    replacements = {
        "__GSAP__": gsap_js,
        "__TIMELINE__": tl_json,
        "__LOGO__": assets["logo"],
        "__TOY__": assets["toy"],
        "__CHOYXONA__": assets["choyxona"],
        "__SAMARQAND__": assets["samarqand"],
        "__FARGONA__": assets["fargona"],
        "__KAMOLON__": assets["kamolon"],
        "__OSHPAZ__": assets["oshpaz"],
    }
    for k, v in replacements.items():
        html = html.replace(k, v)

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"HTML built: {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
