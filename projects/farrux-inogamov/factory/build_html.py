#!/usr/bin/env python3
"""Generate self-contained deterministic HTML/GSAP composition at factory/index.html."""
from __future__ import annotations

import json
from pathlib import Path

DIR = Path(__file__).resolve().parent
TRANSCRIPT_PATH = DIR / "transcript.json"
OUT_HTML = DIR / "index.html"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=1080, height=1920, initial-scale=1" />
<title>Farrux Inogamov — Reels Factory</title>
<style>
@font-face {
  font-family: 'Cormorant Garamond';
  src: url('assets/fonts/CormorantGaramond-Variable.ttf') format('truetype');
  font-weight: 300 700;
  font-style: normal;
  font-display: block;
}
@font-face {
  font-family: 'Cormorant Garamond';
  src: url('assets/fonts/CormorantGaramond-Italic-Variable.ttf') format('truetype');
  font-weight: 300 700;
  font-style: italic;
  font-display: block;
}
@font-face {
  font-family: 'Manrope';
  src: url('assets/fonts/Manrope-Variable.ttf') format('truetype');
  font-weight: 200 800;
  font-style: normal;
  font-display: block;
}

* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1080px;
  height: 1920px;
  overflow: hidden;
  background: #0B0B0D;
  color: #F4EFE6;
  font-family: 'Manrope', sans-serif;
  -webkit-font-smoothing: antialiased;
}
#stage {
  position: relative;
  width: 1080px;
  height: 1920px;
  overflow: hidden;
  background: #0B0B0D;
}
.scene {
  position: absolute;
  inset: 0;
  overflow: hidden;
  opacity: 0;
  visibility: hidden;
}
.obsidian-bg {
  position: absolute;
  inset: 0;
  background: radial-gradient(ellipse 88% 66% at 50% 34%, #1E1A20 0%, #110F14 54%, #0B0B0D 100%);
}
.serif { font-family: 'Cormorant Garamond', serif; }
.sans { font-family: 'Manrope', sans-serif; }
.gold { color: #E2C788; }
.gold-bright { color: #F4D892; }
.ivory { color: #F4EFE6; }
.bronze { color: #8E6A2A; }

/* Safe zone centered slightly left of IG right action rail: x 68..954 (w=886, center=511) */
.safe-box {
  position: absolute;
  left: 68px;
  width: 886px;
}

.full-img {
  position: absolute;
  inset: -4%;
  width: 108%;
  height: 108%;
  object-fit: cover;
  display: block;
}

.film-grain {
  position: absolute;
  inset: 0;
  pointer-events: none;
  z-index: 90;
  opacity: 0.032;
  background-image:
    radial-gradient(rgba(244,239,230,0.7) 0.6px, transparent 0.8px),
    radial-gradient(rgba(216,190,138,0.5) 0.5px, transparent 0.7px);
  background-size: 7px 7px, 11px 11px;
  background-position: 0 0, 3px 4px;
}

.dust-layer {
  position: absolute;
  inset: 0;
  pointer-events: none;
  overflow: hidden;
  z-index: 40;
}
.dust-dot {
  position: absolute;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(244,216,146,0.92) 0%, rgba(184,149,90,0) 70%);
}

/* Micro RGB split layer helper */
.rgb-wrap {
  position: relative;
  display: inline-block;
}
.rgb-wrap .rgb-r,
.rgb-wrap .rgb-c {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  opacity: 0;
  pointer-events: none;
  mix-blend-mode: screen;
}
.rgb-wrap .rgb-r { color: #FF5E6C; }
.rgb-wrap .rgb-c { color: #56E0FF; }

/* Frame wipe transitions */
#wipe-bar {
  position: absolute;
  top: 0;
  left: -120px;
  width: 140px;
  height: 1920px;
  background: linear-gradient(90deg, transparent 0%, rgba(244,216,146,0.42) 50%, transparent 100%);
  transform: skewX(-12deg);
  z-index: 88;
  opacity: 0;
  pointer-events: none;
}

/* Gold corner bracket framing */
.corner-frame {
  position: absolute;
  pointer-events: none;
}
.corner-frame .cf {
  position: absolute;
  width: 44px;
  height: 44px;
  border-color: rgba(226,199,136,0.72);
  border-style: solid;
}
.cf.tl { top: 0; left: 0; border-width: 2px 0 0 2px; }
.cf.tr { top: 0; right: 0; border-width: 2px 2px 0 0; }
.cf.bl { bottom: 0; left: 0; border-width: 0 0 2px 2px; }
.cf.br { bottom: 0; right: 0; border-width: 0 2px 2px 0; }

.portrait-card {
  position: relative;
  overflow: hidden;
  border: 1.5px solid rgba(226,199,136,0.68);
  box-shadow: 0 26px 80px rgba(0,0,0,0.62);
  background: #141216;
}
.portrait-card img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: 50% 0%;
  transform-origin: 50% 12%;
  display: block;
}
.portrait-card::after {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: linear-gradient(180deg, rgba(11,11,13,0.06) 0%, transparent 25%, transparent 74%, rgba(11,11,13,0.38) 100%);
}
.portrait-outer {
  padding: 10px;
  border: 1px solid rgba(226,199,136,0.28);
}

/* ===== SCENE 1: HOOK SPLIT-SCREEN (0.00 - 2.65s) ===== */
#s1 { background: #0B0B0D; }
#s1-glow {
  position: absolute;
  left: 90px;
  top: 120px;
  width: 840px;
  height: 700px;
  background: radial-gradient(circle, rgba(226,199,136,0.20) 0%, rgba(184,149,90,0.06) 45%, transparent 72%);
  pointer-events: none;
}
#s1-top-panel {
  position: absolute;
  left: 68px;
  top: 230px;
  width: 886px;
  height: 430px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  z-index: 10;
}
#s1-num-block {
  font-family: 'Cormorant Garamond', serif;
  font-weight: 600;
  font-size: 236px;
  line-height: 0.78;
  letter-spacing: -0.04em;
  color: #F4D892;
  text-shadow: 0 12px 60px rgba(226,199,136,0.32);
}
#s1-line1 {
  margin-top: 24px;
  font-family: 'Cormorant Garamond', serif;
  font-size: 74px;
  font-weight: 600;
  letter-spacing: 0.06em;
  line-height: 1.0;
  color: #F4EFE6;
}
#s1-line2 {
  margin-top: 14px;
  font-family: 'Manrope', sans-serif;
  font-size: 32px;
  font-weight: 600;
  letter-spacing: 0.30em;
  color: #E2C788;
}
#s1-divider {
  position: absolute;
  left: 68px;
  top: 680px;
  width: 886px;
  height: 2px;
  background: linear-gradient(90deg, transparent 0%, #E2C788 18%, #F4D892 50%, #E2C788 82%, transparent 100%);
  transform-origin: center center;
  z-index: 14;
}
#s1-wing-l, #s1-wing-r {
  position: absolute;
  top: 745px;
  width: 120px;
  height: 600px;
  border-top: 1px solid rgba(226,199,136,0.22);
  border-bottom: 1px solid rgba(226,199,136,0.22);
  z-index: 5;
  opacity: 0.55;
}
#s1-wing-l {
  left: 68px;
  border-left: 1px solid rgba(226,199,136,0.22);
  background: repeating-linear-gradient(180deg, rgba(226,199,136,0.06) 0px, rgba(226,199,136,0.06) 1px, transparent 1px, transparent 28px);
}
#s1-wing-r {
  left: 834px;
  border-right: 1px solid rgba(226,199,136,0.22);
  background: repeating-linear-gradient(180deg, rgba(226,199,136,0.06) 0px, rgba(226,199,136,0.06) 1px, transparent 1px, transparent 28px);
}
#s1-portrait-outer {
  position: absolute;
  left: 236px;
  top: 702px;
  width: 550px;
  height: 716px;
  z-index: 12;
}
#s1-portrait-outer .portrait-card { width: 100%; height: 100%; }

/* ===== SCENE 2: IDENTITY SPLIT (2.65 - 8.45s) ===== */
#s2-glow {
  position: absolute;
  left: 420px;
  top: 220px;
  width: 620px;
  height: 760px;
  background: radial-gradient(circle, rgba(226,199,136,0.20) 0%, transparent 70%);
}
#s2-left-rail {
  position: absolute;
  left: 68px;
  top: 320px;
  width: 3px;
  height: 430px;
  background: linear-gradient(180deg, transparent 0%, #E2C788 20%, #E2C788 80%, transparent 100%);
  transform-origin: top center;
  z-index: 12;
}
#s2-name-box {
  position: absolute;
  left: 94px;
  top: 350px;
  width: 360px;
  z-index: 14;
}
#s2-kicker {
  font-size: 24px;
  font-weight: 600;
  letter-spacing: 0.30em;
  color: #E2C788;
  margin-bottom: 18px;
}
#s2-fname {
  font-family: 'Cormorant Garamond', serif;
  font-size: 98px;
  font-weight: 600;
  line-height: 0.90;
  color: #F4EFE6;
}
#s2-lname {
  font-family: 'Cormorant Garamond', serif;
  font-size: 82px;
  font-weight: 600;
  line-height: 0.98;
  color: #E2C788;
  margin-top: 6px;
}
#s2-rule {
  width: 140px;
  height: 2px;
  margin-top: 28px;
  background: linear-gradient(90deg, #E2C788, transparent);
  transform-origin: left center;
}
#s2-portrait-outer {
  position: absolute;
  left: 482px;
  top: 245px;
  width: 472px;
  height: 616px;
  z-index: 11;
}
#s2-portrait-outer .portrait-card { width: 100%; height: 100%; }
#s2-creds {
  position: absolute;
  left: 68px;
  top: 895px;
  width: 886px;
  z-index: 16;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.s2-row {
  display: flex;
  align-items: center;
  gap: 18px;
}
.s2-card {
  background: rgba(24, 21, 26, 0.88);
  border: 1px solid rgba(226,199,136,0.34);
  border-left: 5px solid #E2C788;
  border-radius: 12px;
  padding: 22px 30px;
  box-shadow: 0 14px 40px rgba(0,0,0,0.45);
}
#s2-c-hosp {
  flex: 1.55;
  font-size: 46px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: #F4EFE6;
  text-align: center;
}
#s2-c-vip {
  flex: 0.85;
  background: linear-gradient(135deg, rgba(226,199,136,0.24) 0%, rgba(184,149,90,0.12) 100%);
  border: 1.5px solid #F4D892;
  border-radius: 12px;
  padding: 14px 20px;
  text-align: center;
  box-shadow: 0 0 42px rgba(226,199,136,0.22);
}
#s2-vip-txt {
  font-family: 'Cormorant Garamond', serif;
  font-size: 86px;
  font-weight: 700;
  line-height: 0.92;
  letter-spacing: 0.08em;
  color: #F4D892;
}
#s2-c-bat {
  font-family: 'Cormorant Garamond', serif;
  font-size: 62px;
  font-weight: 600;
  letter-spacing: 0.06em;
  color: #F4EFE6;
  width: 100%;
  text-align: center;
}
#s2-c-mut {
  font-size: 40px;
  font-weight: 600;
  letter-spacing: 0.24em;
  color: #E2C788;
  width: 100%;
  text-align: center;
  background: rgba(18,16,20,0.92);
}

/* ===== SCENE 3A: MALDIVES (8.45 - 11.65s) ===== */
#s3a-img { filter: brightness(1.14) contrast(1.07) saturate(1.08); }
#s3a-scrim {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(180deg, rgba(11,11,13,0.44) 0%, rgba(11,11,13,0.10) 32%, rgba(11,11,13,0.46) 62%, rgba(11,11,13,0.68) 100%);
}
#s3a-copy {
  position: absolute;
  left: 68px;
  width: 886px;
  top: 760px;
  text-align: center;
  z-index: 15;
}
#s3a-kicker {
  font-size: 28px;
  font-weight: 600;
  letter-spacing: 0.34em;
  color: #F4D892;
  margin-bottom: 12px;
  text-shadow: 0 4px 18px rgba(0,0,0,0.72);
}
#s3a-title {
  font-family: 'Cormorant Garamond', serif;
  font-size: 168px;
  font-weight: 600;
  line-height: 0.90;
  letter-spacing: 0.06em;
  color: #F4EFE6;
  text-shadow: 0 12px 48px rgba(0,0,0,0.76);
}
#s3a-bar {
  display: inline-block;
  margin-top: 26px;
  padding: 16px 40px;
  background: linear-gradient(90deg, #D5B36E 0%, #F0D594 100%);
  color: #161310;
  font-size: 32px;
  font-weight: 800;
  letter-spacing: 0.24em;
  border-radius: 6px;
  box-shadow: 0 12px 34px rgba(0,0,0,0.48);
}

/* ===== SCENE 3B: GLOBAL BRANDS SPLIT (11.65 - 16.20s) ===== */
#s3b-top {
  position: absolute;
  left: 0;
  top: 0;
  width: 1080px;
  height: 710px;
  overflow: hidden;
  z-index: 5;
}
#s3b-img {
  position: absolute;
  inset: -4%;
  width: 108%;
  height: 108%;
  object-fit: cover;
  object-position: 50% 42%;
  filter: brightness(1.16) contrast(1.06) saturate(1.10);
}
#s3b-top-scrim {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(11,11,13,0.40) 0%, transparent 45%, rgba(11,11,13,0.55) 100%);
}
#s3b-top-tag {
  position: absolute;
  left: 68px;
  top: 250px;
  padding: 10px 24px;
  background: rgba(11,11,13,0.68);
  border: 1px solid rgba(226,199,136,0.58);
  border-radius: 6px;
  font-size: 26px;
  font-weight: 600;
  letter-spacing: 0.26em;
  color: #F4D892;
  z-index: 9;
}
#s3b-divider {
  position: absolute;
  left: 0;
  top: 709px;
  width: 1080px;
  height: 3px;
  background: linear-gradient(90deg, rgba(184,149,90,0.2) 0%, #F4D892 50%, rgba(184,149,90,0.2) 100%);
  transform-origin: left center;
  z-index: 16;
}
#s3b-bottom {
  position: absolute;
  left: 0;
  top: 710px;
  width: 1080px;
  height: 1210px;
  background: radial-gradient(ellipse 85% 60% at 50% 25%, #1E191E 0%, #0D0C10 65%, #0B0B0D 100%);
  z-index: 8;
}
#s3b-list {
  position: absolute;
  left: 68px;
  top: 765px;
  width: 886px;
  z-index: 15;
  display: flex;
  flex-direction: column;
  gap: 24px;
}
.brand-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 28px 36px;
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(226,199,136,0.26);
  border-left: 4px solid #E2C788;
  border-radius: 10px;
}
.brand-idx {
  font-family: 'Manrope', sans-serif;
  font-size: 32px;
  font-weight: 700;
  letter-spacing: 0.14em;
  color: #E2C788;
}
.brand-name {
  font-family: 'Cormorant Garamond', serif;
  font-size: 86px;
  font-weight: 600;
  line-height: 0.9;
  letter-spacing: 0.10em;
  color: #F4EFE6;
}
#s3b-footer {
  position: absolute;
  left: 68px;
  top: 1345px;
  width: 886px;
  text-align: center;
  font-size: 28px;
  font-weight: 600;
  letter-spacing: 0.28em;
  color: #E2C788;
  z-index: 15;
}

/* ===== SCENE 4: SAMARKAND & TASHKENT DIPTYCH (16.20 - 21.25s) ===== */
#s4-top-panel {
  position: absolute;
  left: 0;
  top: 0;
  width: 1080px;
  height: 1920px;
  overflow: hidden;
  z-index: 6;
}
#s4-top-img {
  position: absolute;
  inset: -4%;
  width: 108%;
  height: 108%;
  object-fit: cover;
  object-position: 50% 38%;
  filter: brightness(1.22) contrast(1.07) saturate(1.08);
}
#s4-top-scrim {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(11,11,13,0.46) 0%, rgba(11,11,13,0.12) 45%, rgba(11,11,13,0.68) 100%);
}
#s4-top-copy {
  position: absolute;
  left: 68px;
  width: 886px;
  top: 470px;
  text-align: center;
  z-index: 12;
}
#s4-sam-kicker {
  font-size: 32px;
  font-weight: 600;
  letter-spacing: 0.32em;
  color: #F4D892;
  margin-bottom: 14px;
  text-shadow: 0 4px 20px rgba(0,0,0,0.85);
}
#s4-sam-title {
  font-family: 'Cormorant Garamond', serif;
  font-size: 112px;
  font-weight: 600;
  line-height: 0.96;
  color: #F4EFE6;
  text-shadow: 0 10px 40px rgba(0,0,0,0.88);
}
#s4-sam-corner {
  position: absolute;
  left: 88px;
  top: 260px;
  width: 846px;
  height: 980px;
  z-index: 10;
}
#s4-divider {
  position: absolute;
  left: 0;
  top: 828px;
  width: 1080px;
  height: 4px;
  background: linear-gradient(90deg, transparent 0%, #F4D892 50%, transparent 100%);
  z-index: 20;
  opacity: 0;
  transform-origin: center center;
}
#s4-bot-panel {
  position: absolute;
  left: 0;
  top: 830px;
  width: 1080px;
  height: 1090px;
  overflow: hidden;
  z-index: 14;
  clip-path: inset(0 0 100% 0);
}
#s4-bot-img {
  position: absolute;
  left: -4%;
  top: -8%;
  width: 108%;
  height: 90%;
  object-fit: cover;
  object-position: 50% 62%;
  filter: brightness(1.16) contrast(1.07) saturate(1.10);
}
#s4-bot-scrim {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(11,11,13,0.42) 0%, rgba(11,11,13,0.58) 54%, rgba(11,11,13,0.92) 86%, #0B0B0D 100%);
}
#s4-bot-copy {
  position: absolute;
  left: 68px;
  top: 165px;
  width: 886px;
  text-align: center;
  z-index: 16;
}
#s4-tash-kicker {
  font-size: 32px;
  font-weight: 600;
  letter-spacing: 0.34em;
  color: #F4D892;
  margin-bottom: 18px;
  text-shadow: 0 4px 18px rgba(0,0,0,0.86);
}
#s4-abn-title {
  font-family: 'Cormorant Garamond', serif;
  font-size: 98px;
  font-weight: 700;
  letter-spacing: 0.05em;
  line-height: 0.96;
  color: #F4EFE6;
  text-shadow: 0 10px 42px rgba(0,0,0,0.92);
}
#s4-loy-sub {
  margin-top: 18px;
  display: inline-block;
  padding: 10px 30px;
  border: 1px solid rgba(244,216,146,0.60);
  background: rgba(11,11,13,0.62);
  font-size: 28px;
  font-weight: 600;
  letter-spacing: 0.28em;
  color: #E2C788;
}

/* ===== SCENE 5: PRESIDENTIAL & ROYAL VIP (21.25 - 26.60s) ===== */
#s5-img { filter: brightness(1.34) contrast(1.09) saturate(1.10); }
#s5-scrim {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(ellipse 80% 42% at 50% 48%, rgba(11,11,13,0.58) 0%, rgba(11,11,13,0.22) 70%, rgba(11,11,13,0.54) 100%),
    linear-gradient(180deg, rgba(11,11,13,0.34) 0%, transparent 28%, rgba(11,11,13,0.62) 100%);
}
#s5-leak {
  position: absolute;
  top: -10%;
  left: -40%;
  width: 55%;
  height: 120%;
  background: linear-gradient(105deg, transparent 0%, rgba(244,216,146,0.18) 50%, transparent 100%);
  z-index: 8;
  pointer-events: none;
}
.s5-statement {
  position: absolute;
  left: 68px;
  top: 760px;
  width: 886px;
  text-align: center;
  z-index: 16;
  opacity: 0;
}
.s5-kicker {
  font-size: 32px;
  font-weight: 600;
  letter-spacing: 0.30em;
  color: #F4D892;
  margin-bottom: 12px;
  text-shadow: 0 4px 18px rgba(0,0,0,0.92);
}
.s5-big {
  font-family: 'Cormorant Garamond', serif;
  font-size: 112px;
  font-weight: 600;
  line-height: 0.96;
  color: #F4EFE6;
  text-shadow: 0 12px 46px rgba(0,0,0,0.95);
}
#s5-vip-num {
  font-family: 'Cormorant Garamond', serif;
  font-size: 210px;
  font-weight: 700;
  line-height: 0.82;
  letter-spacing: 0.08em;
  color: #F4D892;
  text-shadow: 0 12px 64px rgba(0,0,0,0.94), 0 0 44px rgba(226,199,136,0.28);
}

/* ===== SCENE 6A: TURNKEY LAUNCH (26.60 - 29.45s) ===== */
#s6a-img { filter: brightness(1.36) contrast(1.08) saturate(1.06); }
#s6a-scrim {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(11,11,13,0.28) 0%, rgba(11,11,13,0.08) 40%, rgba(11,11,13,0.68) 100%);
}
#s6a-card {
  position: absolute;
  left: 68px;
  top: 790px;
  width: 886px;
  padding: 50px 44px 52px 44px;
  background: rgba(14, 12, 16, 0.84);
  border: 1px solid rgba(226,199,136,0.38);
  border-top: 5px solid #F4D892;
  border-radius: 16px;
  text-align: center;
  box-shadow: 0 28px 80px rgba(0,0,0,0.66);
  z-index: 16;
}
#s6a-kicker {
  font-size: 32px;
  font-weight: 600;
  letter-spacing: 0.16em;
  line-height: 1.3;
  color: #F4EFE6;
}
#s6a-noldan {
  margin: 20px 0 14px 0;
  font-family: 'Cormorant Garamond', serif;
  font-size: 168px;
  font-weight: 700;
  line-height: 0.84;
  letter-spacing: 0.04em;
  color: #F4D892;
  text-shadow: 0 0 42px rgba(244,216,146,0.26);
}
#s6a-sub {
  font-size: 40px;
  font-weight: 700;
  letter-spacing: 0.22em;
  color: #F4EFE6;
}

/* ===== SCENE 6B: CAPABILITIES SPLIT (29.45 - 34.70s) ===== */
#s6b-photo-outer {
  position: absolute;
  left: 68px;
  top: 235px;
  width: 886px;
  height: 525px;
  padding: 8px;
  border: 1px solid rgba(226,199,136,0.38);
  z-index: 12;
}
#s6b-photo-wrap {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  border: 1.5px solid rgba(226,199,136,0.72);
  box-shadow: 0 20px 60px rgba(0,0,0,0.58);
}
#s6b-img {
  position: absolute;
  inset: -4%;
  width: 108%;
  height: 108%;
  object-fit: cover;
  object-position: 50% 44%;
  filter: brightness(1.30) contrast(1.10) saturate(1.08);
}
#s6b-stack {
  position: absolute;
  left: 68px;
  top: 792px;
  width: 886px;
  display: flex;
  flex-direction: column;
  gap: 20px;
  z-index: 16;
}
.cap-bar {
  display: flex;
  align-items: center;
  gap: 26px;
  height: 124px;
  padding: 0 34px;
  background: rgba(24, 21, 27, 0.88);
  border: 1px solid rgba(226,199,136,0.22);
  border-left: 6px solid rgba(226,199,136,0.35);
  border-radius: 12px;
  box-shadow: 0 12px 32px rgba(0,0,0,0.45);
}
.cap-num {
  font-size: 30px;
  font-weight: 800;
  letter-spacing: 0.12em;
  color: #E2C788;
  min-width: 58px;
}
.cap-label {
  font-size: 38px;
  font-weight: 700;
  letter-spacing: 0.10em;
  color: #F4EFE6;
}

/* ===== SCENE 6C: AI SOLUTIONS (34.70 - 36.40s) ===== */
#s6c-img { filter: brightness(1.62) contrast(1.18) saturate(1.18); }
#s6c-scrim {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(ellipse 68% 42% at 50% 46%, rgba(11,11,13,0.48) 0%, rgba(11,11,13,0.16) 72%, rgba(11,11,13,0.62) 100%);
}
#s6c-reticle {
  position: absolute;
  left: 118px;
  top: 430px;
  width: 786px;
  height: 660px;
  z-index: 12;
  border: 1px solid rgba(244,216,146,0.24);
}
#s6c-scan {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  height: 3px;
  background: linear-gradient(90deg, transparent 0%, #F4D892 50%, transparent 100%);
  box-shadow: 0 0 24px rgba(244,216,146,0.7);
}
#s6c-copy {
  position: absolute;
  left: 68px;
  top: 545px;
  width: 886px;
  text-align: center;
  z-index: 16;
}
#s6c-ai {
  font-family: 'Cormorant Garamond', serif;
  font-size: 270px;
  font-weight: 700;
  line-height: 0.80;
  letter-spacing: 0.08em;
  color: #F4D892;
  text-shadow: 0 0 70px rgba(244,216,146,0.44), 0 12px 46px rgba(0,0,0,0.88);
}
#s6c-sub {
  margin-top: 22px;
  font-size: 64px;
  font-weight: 700;
  letter-spacing: 0.28em;
  color: #F4EFE6;
  text-shadow: 0 8px 34px rgba(0,0,0,0.92);
}

/* ===== SCENE 7: KAMOLON OSH — TRANSPARENT LOGO ON CHAMPAGNE SPLIT (36.40 - 40.75s) ===== */
#s7-top {
  position: absolute;
  left: 0;
  top: 0;
  width: 1080px;
  height: 1015px;
  background: radial-gradient(ellipse 84% 72% at 50% 52%, #FCF9F2 0%, #F1E8D7 64%, #E3D4BA 100%);
  overflow: hidden;
  z-index: 8;
}
#s7-sheen {
  position: absolute;
  top: -15%;
  left: -45%;
  width: 34%;
  height: 130%;
  transform: skewX(-22deg);
  background: linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.34) 50%, transparent 100%);
  pointer-events: none;
  z-index: 16;
}
#s7-corners {
  position: absolute;
  left: 92px;
  top: 244px;
  width: 838px;
  height: 708px;
  z-index: 10;
}
#s7-corners .cf { border-color: rgba(142,106,42,0.52); width: 48px; height: 48px; }
#s7-kicker {
  position: absolute;
  left: 68px;
  top: 266px;
  width: 886px;
  text-align: center;
  font-size: 32px;
  font-weight: 700;
  letter-spacing: 0.42em;
  color: #8E6A2A;
  z-index: 14;
}
#s7-logo {
  position: absolute;
  left: 266px;
  top: 348px;
  width: 490px;
  height: 490px;
  object-fit: contain;
  display: block;
  background: transparent;
  border: none;
  box-shadow: none;
  z-index: 15;
}
#s7-logo-cap {
  position: absolute;
  left: 68px;
  top: 868px;
  width: 886px;
  text-align: center;
  font-size: 24px;
  font-weight: 700;
  letter-spacing: 0.34em;
  color: rgba(142,106,42,0.86);
  z-index: 14;
}
#s7-divider {
  position: absolute;
  left: 0;
  top: 1013px;
  width: 1080px;
  height: 4px;
  background: linear-gradient(90deg, #B8955A 0%, #F4D892 50%, #B8955A 100%);
  transform-origin: center center;
  z-index: 20;
}
#s7-bottom {
  position: absolute;
  left: 0;
  top: 1015px;
  width: 1080px;
  height: 905px;
  background: radial-gradient(ellipse 80% 50% at 50% 0%, #241D15 0%, #100E12 48%, #0B0B0D 100%);
  z-index: 9;
}
#s7-bot-copy {
  position: absolute;
  left: 68px;
  top: 1074px;
  width: 886px;
  text-align: center;
  z-index: 16;
}
#s7-title {
  font-family: 'Cormorant Garamond', serif;
  font-size: 72px;
  font-weight: 600;
  line-height: 1.06;
  color: #F4EFE6;
}
#s7-rule {
  width: 160px;
  height: 2px;
  margin: 28px auto;
  background: linear-gradient(90deg, transparent 0%, #E2C788 50%, transparent 100%);
}
#s7-sub {
  font-size: 42px;
  font-weight: 500;
  line-height: 1.32;
  color: #E2C788;
}

/* ===== SCENE 8: UZBEKISTAN VISION (40.75 - 45.45s) ===== */
#s8-img { filter: brightness(1.18) contrast(1.08) saturate(1.12); }
#s8-scrim {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(180deg, rgba(11,11,13,0.44) 0%, rgba(11,11,13,0.52) 48%, rgba(11,11,13,0.20) 76%, rgba(11,11,13,0.68) 100%);
}
#s8-copy {
  position: absolute;
  left: 68px;
  top: 380px;
  width: 886px;
  text-align: center;
  z-index: 16;
}
#s8-pill {
  display: inline-block;
  padding: 10px 30px;
  background: linear-gradient(90deg, #D5B36E 0%, #F4D892 100%);
  color: #161310;
  font-size: 28px;
  font-weight: 800;
  letter-spacing: 0.34em;
  border-radius: 999px;
  margin-bottom: 24px;
}
#s8-uzb {
  font-family: 'Cormorant Garamond', serif;
  font-size: 118px;
  font-weight: 700;
  line-height: 0.94;
  letter-spacing: 0.04em;
  color: #F4EFE6;
  text-shadow: 0 12px 44px rgba(0,0,0,0.84);
}
#s8-hosp {
  margin-top: 14px;
  font-size: 40px;
  font-weight: 600;
  letter-spacing: 0.16em;
  color: #F4EFE6;
  text-shadow: 0 6px 26px rgba(0,0,0,0.88);
}
#s8-yangi {
  margin-top: 38px;
  font-family: 'Cormorant Garamond', serif;
  font-size: 100px;
  font-weight: 700;
  line-height: 0.95;
  color: #F4D892;
  text-shadow: 0 12px 48px rgba(0,0,0,0.92), 0 0 36px rgba(244,216,146,0.28);
}
#s8-olib {
  margin-top: 14px;
  font-size: 46px;
  font-weight: 700;
  letter-spacing: 0.24em;
  color: #F4EFE6;
  text-shadow: 0 6px 26px rgba(0,0,0,0.92);
}

/* ===== SCENE 9: FINALE CTA (45.45 - 49.20s) ===== */
#s9-glow {
  position: absolute;
  left: 140px;
  top: 200px;
  width: 740px;
  height: 740px;
  background: radial-gradient(circle, rgba(226,199,136,0.24) 0%, rgba(184,149,90,0.06) 46%, transparent 72%);
  pointer-events: none;
}
#s9-portrait-outer {
  position: absolute;
  left: 251px;
  top: 235px;
  width: 520px;
  height: 688px;
  z-index: 12;
}
#s9-portrait-outer .portrait-card { width: 100%; height: 100%; }
#s9-lockup {
  position: absolute;
  left: 68px;
  top: 966px;
  width: 886px;
  text-align: center;
  z-index: 16;
}
#s9-kicker {
  font-size: 30px;
  font-weight: 600;
  letter-spacing: 0.30em;
  color: #E2C788;
}
#s9-name {
  margin-top: 12px;
  font-family: 'Cormorant Garamond', serif;
  font-size: 92px;
  font-weight: 600;
  line-height: 0.96;
  color: #F4EFE6;
  text-shadow: 0 8px 34px rgba(0,0,0,0.8);
}
#s9-role {
  margin-top: 20px;
  font-size: 29px;
  font-weight: 500;
  letter-spacing: 0.05em;
  color: rgba(244,239,230,0.88);
}
#s9-btn-wrap {
  position: relative;
  margin: 44px auto 0 auto;
  width: 600px;
  height: 112px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(90deg, rgba(226,199,136,0.18) 0%, rgba(244,216,146,0.26) 50%, rgba(226,199,136,0.18) 100%);
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 18px 54px rgba(0,0,0,0.58), 0 0 36px rgba(226,199,136,0.16);
}
#s9-btn-svg {
  position: absolute;
  inset: 0;
  width: 600px;
  height: 112px;
  pointer-events: none;
}
#s9-btn-rect {
  fill: none;
  stroke: #F4D892;
  stroke-width: 3;
  stroke-dasharray: 100 100;
  stroke-dashoffset: 100;
}
#s9-btn-label {
  position: relative;
  z-index: 3;
  display: inline-flex;
  align-items: center;
  gap: 18px;
  font-size: 36px;
  font-weight: 800;
  letter-spacing: 0.14em;
  color: #FCF7EA;
}
#s9-btn-arrow {
  display: inline-block;
  color: #F4D892;
  font-size: 40px;
}
#s9-btn-sheen {
  position: absolute;
  top: 0;
  left: -140px;
  width: 130px;
  height: 100%;
  background: linear-gradient(105deg, transparent 0%, rgba(255,244,210,0.48) 50%, transparent 100%);
  z-index: 2;
}

/* ===== PERSISTENT WORD-BY-WORD KINETIC CAPTION BAR ===== */
#caption-bar {
  position: absolute;
  left: 68px;
  top: 1448px;
  width: 886px;
  min-height: 92px;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 75;
  pointer-events: none;
  opacity: 0;
}
#caption-pill {
  max-width: 860px;
  padding: 16px 32px;
  border-radius: 18px;
  background: rgba(11, 11, 13, 0.80);
  border: 1px solid rgba(226, 199, 136, 0.34);
  box-shadow: 0 14px 36px rgba(0, 0, 0, 0.56);
  text-align: center;
  font-family: 'Manrope', sans-serif;
  font-size: 36px;
  font-weight: 600;
  line-height: 1.28;
  letter-spacing: 0.01em;
}
.cap-word {
  display: inline-block;
  margin: 0 6px;
  color: rgba(244, 239, 230, 0.86);
  transform-origin: center bottom;
}
.cap-word.spoken {
  color: #F4EFE6;
}
.cap-word.active {
  color: #F4D892;
  font-weight: 800;
  transform: scale(1.07);
  text-shadow: 0 0 22px rgba(244, 216, 146, 0.45);
}

/* ===== COVER MODE (?cover=1) ===== */
#cover-scene {
  position: absolute;
  inset: 0;
  display: none;
  background: radial-gradient(ellipse 90% 62% at 50% 34%, #241D17 0%, #110F14 55%, #0B0B0D 100%);
  z-index: 95;
}
#cover-beam {
  position: absolute;
  left: 60px;
  top: 220px;
  width: 900px;
  height: 1120px;
  background: radial-gradient(ellipse 65% 58% at 50% 44%, rgba(226,199,136,0.20) 0%, rgba(184,149,90,0.06) 46%, transparent 72%);
  pointer-events: none;
}
#cover-kicker {
  position: absolute;
  left: 68px;
  top: 288px;
  width: 886px;
  text-align: center;
}
#cover-kicker span {
  display: inline-block;
  padding: 12px 34px;
  border: 1.5px solid rgba(244,216,146,0.68);
  background: rgba(244,216,146,0.10);
  border-radius: 999px;
  font-size: 30px;
  font-weight: 700;
  letter-spacing: 0.28em;
  color: #F4D892;
}
#cover-portrait-outer {
  position: absolute;
  left: 231px;
  top: 386px;
  width: 560px;
  height: 742px;
}
#cover-portrait-outer .portrait-card { width: 100%; height: 100%; }
#cover-title-box {
  position: absolute;
  left: 68px;
  top: 1172px;
  width: 886px;
  text-align: center;
}
#cover-fname {
  font-family: 'Cormorant Garamond', serif;
  font-size: 118px;
  font-weight: 700;
  line-height: 0.88;
  color: #F4EFE6;
  text-shadow: 0 12px 44px rgba(0,0,0,0.85);
}
#cover-lname {
  font-family: 'Cormorant Garamond', serif;
  font-size: 112px;
  font-weight: 700;
  line-height: 0.96;
  color: #F4D892;
}
#cover-rule {
  width: 190px;
  height: 2px;
  margin: 24px auto;
  background: linear-gradient(90deg, transparent 0%, #F4D892 50%, transparent 100%);
}
#cover-sub {
  font-size: 36px;
  font-weight: 600;
  letter-spacing: 0.14em;
  color: #E2C788;
}
#cover-corners {
  position: absolute;
  left: 72px;
  top: 262px;
  width: 878px;
  height: 1366px;
}
</style>
<script src="assets/vendor/gsap.min.js"></script>
</head>
<body>
<div id="stage">

  <!-- S1: HOOK SPLIT-SCREEN (0.00 - 2.65s) -->
  <div id="s1" class="scene">
    <div class="obsidian-bg"></div>
    <div id="s1-glow"></div>
    <div id="s1-wing-l"></div>
    <div id="s1-wing-r"></div>
    <div id="s1-top-panel">
      <div id="s1-num-block" class="rgb-wrap">
        <span class="rgb-r" id="s1-num-r">20+</span>
        <span class="rgb-c" id="s1-num-c">20+</span>
        <span id="s1-num-main">0+</span>
      </div>
      <div id="s1-line1">YILDAN ORTIQ</div>
      <div id="s1-line2">XALQARO TAJRIBA</div>
    </div>
    <div id="s1-divider"></div>
    <div id="s1-portrait-outer" class="portrait-outer">
      <div class="portrait-card">
        <img id="s1-img" src="assets/portre-clean.jpg" alt="Farrux Inogamov" />
      </div>
    </div>
  </div>

  <!-- S2: IDENTITY SPLIT (2.65 - 8.45s) -->
  <div id="s2" class="scene">
    <div class="obsidian-bg"></div>
    <div id="s2-glow"></div>
    <div id="s2-left-rail"></div>
    <div id="s2-name-box">
      <div id="s2-kicker">XALQARO EKSPERT</div>
      <div id="s2-fname">Farrux</div>
      <div id="s2-lname">Inogamov</div>
      <div id="s2-rule"></div>
    </div>
    <div id="s2-portrait-outer" class="portrait-outer">
      <div class="portrait-card">
        <img id="s2-img" src="assets/portre-clean.jpg" alt="Farrux Inogamov" />
      </div>
    </div>
    <div id="s2-creds">
      <div class="s2-row">
        <div id="s2-c-hosp" class="s2-card">HOSPITALITY</div>
        <div id="s2-c-vip">
          <div id="s2-vip-txt" class="rgb-wrap">
            <span class="rgb-r" id="s2-vip-r">VIP</span>
            <span class="rgb-c" id="s2-vip-c">VIP</span>
            <span>VIP</span>
          </div>
        </div>
      </div>
      <div id="s2-c-bat" class="s2-card">BATLER XIZMATI</div>
      <div id="s2-c-mut" class="s2-card">MUTAXASSISI</div>
    </div>
  </div>

  <!-- S3A: MALDIVES (8.45 - 11.65s) -->
  <div id="s3a" class="scene">
    <img id="s3a-img" class="full-img" src="assets/gen/s3.png" alt="Maldives luxury resort" />
    <div id="s3a-scrim"></div>
    <div id="s3a-copy">
      <div id="s3a-kicker">OROLLARIDAGI</div>
      <div id="s3a-title">MALDIV</div>
      <div id="s3a-bar">LUXURY RESORTLAR</div>
    </div>
  </div>

  <!-- S3B: GLOBAL BRANDS SPLIT (11.65 - 16.20s) -->
  <div id="s3b" class="scene">
    <div id="s3b-top">
      <img id="s3b-img" src="assets/gen/s3.png" alt="Maldives aerial" />
      <div id="s3b-top-scrim"></div>
      <div id="s3b-top-tag">XALQARO STANDARTLAR</div>
    </div>
    <div id="s3b-divider"></div>
    <div id="s3b-bottom"></div>
    <div id="s3b-list">
      <div id="br-1" class="brand-row"><span class="brand-idx">01</span><span class="brand-name">ANANTARA</span></div>
      <div id="br-2" class="brand-row"><span class="brand-idx">02</span><span class="brand-name">HILTON</span></div>
      <div id="br-3" class="brand-row"><span class="brand-idx">03</span><span class="brand-name">WYNDHAM</span></div>
    </div>
    <div id="s3b-footer">BRENDLARI BILAN TAJRIBA</div>
  </div>

  <!-- S4: SAMARKAND & TASHKENT DIPTYCH (16.20 - 21.25s) -->
  <div id="s4" class="scene">
    <div class="obsidian-bg"></div>
    <div id="s4-top-panel">
      <img id="s4-top-img" src="assets/gen/s4.png" alt="Samarqand Boqiy Shahar" />
      <div id="s4-top-scrim"></div>
      <div id="s4-sam-corner" class="corner-frame">
        <div class="cf tl"></div><div class="cf tr"></div><div class="cf bl"></div><div class="cf br"></div>
      </div>
      <div id="s4-top-copy">
        <div id="s4-sam-kicker">SAMARQAND</div>
        <div id="s4-sam-title">«Boqiy Shahar»</div>
      </div>
    </div>
    <div id="s4-divider"></div>
    <div id="s4-bot-panel">
      <img id="s4-bot-img" src="assets/gen/s8.png" alt="Toshkent skyline" />
      <div id="s4-bot-scrim"></div>
      <div id="s4-bot-copy">
        <div id="s4-tash-kicker">TOSHKENT</div>
        <div id="s4-abn-title">ABN-NB GROUP</div>
        <div id="s4-loy-sub">LOYIHALARI</div>
      </div>
    </div>
  </div>

  <!-- S5: PRESIDENTIAL & ROYAL VIP (21.25 - 26.60s) -->
  <div id="s5" class="scene">
    <img id="s5-img" class="full-img" src="assets/gen/s5.png" alt="Crystal banquet hall" />
    <div id="s5-scrim"></div>
    <div id="s5-leak"></div>
    <div id="s5-st1" class="s5-statement">
      <div class="s5-kicker">YUQORI DARAJALI</div>
      <div class="s5-big">Prezidentlik<br/><span class="gold-bright">banketlari</span></div>
    </div>
    <div id="s5-st2" class="s5-statement">
      <div class="s5-kicker">DAVLAT VA</div>
      <div class="s5-big">Qirollik oilalari<br/><span class="gold-bright">vakillari</span></div>
    </div>
    <div id="s5-st3" class="s5-statement">
      <div id="s5-vip-num" class="rgb-wrap">
        <span class="rgb-r" id="s5-vip-r">VIP</span>
        <span class="rgb-c" id="s5-vip-c">VIP</span>
        <span>VIP</span>
      </div>
      <div class="s5-kicker" style="margin-top:20px;font-size:38px;color:#F4EFE6;">MEHMONLARGA XIZMAT</div>
    </div>
  </div>

  <!-- S6A: TURNKEY LAUNCH (26.60 - 29.45s) -->
  <div id="s6a" class="scene">
    <img id="s6a-img" class="full-img" src="assets/gen/s6a.png" alt="Luxury hotel lobby" />
    <div id="s6a-scrim"></div>
    <div id="s6a-card">
      <div id="s6a-kicker">RESTORAN VA<br/>MEHMONXONALARNI</div>
      <div id="s6a-noldan" class="rgb-wrap">
        <span class="rgb-r" id="s6a-r">NOLDAN</span>
        <span class="rgb-c" id="s6a-c">NOLDAN</span>
        <span>NOLDAN</span>
      </div>
      <div id="s6a-sub">ISHGA TUSHIRISH</div>
    </div>
  </div>

  <!-- S6B: CAPABILITIES SPLIT (29.45 - 34.70s) -->
  <div id="s6b" class="scene">
    <div class="obsidian-bg"></div>
    <div id="s6b-photo-outer">
      <div id="s6b-photo-wrap">
        <img id="s6b-img" src="assets/gen/s6b.png" alt="White-gloved butler service" />
      </div>
    </div>
    <div id="s6b-stack">
      <div id="cap-1" class="cap-bar"><span class="cap-num">01</span><span class="cap-label">VIP VA BATLER TRENINGLARI</span></div>
      <div id="cap-2" class="cap-bar"><span class="cap-num">02</span><span class="cap-label">REKRUTING</span></div>
      <div id="cap-3" class="cap-bar"><span class="cap-num">03</span><span class="cap-label">SIFAT NAZORATI</span></div>
      <div id="cap-4" class="cap-bar"><span class="cap-num">04</span><span class="cap-label">MENEJMENT</span></div>
    </div>
  </div>

  <!-- S6C: AI SOLUTIONS (34.70 - 36.40s) -->
  <div id="s6c" class="scene">
    <img id="s6c-img" class="full-img" src="assets/gen/s6c.png" alt="AI luxury marble interface" />
    <div id="s6c-scrim"></div>
    <div id="s6c-reticle" class="corner-frame">
      <div class="cf tl"></div><div class="cf tr"></div><div class="cf bl"></div><div class="cf br"></div>
      <div id="s6c-scan"></div>
    </div>
    <div id="s6c-copy">
      <div id="s6c-ai" class="rgb-wrap">
        <span class="rgb-r" id="s6c-r">AI</span>
        <span class="rgb-c" id="s6c-c">AI</span>
        <span>AI</span>
      </div>
      <div id="s6c-sub">YECHIMLARI</div>
    </div>
  </div>

  <!-- S7: KAMOLON OSH — TRANSPARENT LOGO ON CHAMPAGNE ALABASTER (36.40 - 40.75s) -->
  <div id="s7" class="scene">
    <div id="s7-top">
      <div id="s7-corners" class="corner-frame">
        <div class="cf tl"></div><div class="cf tr"></div><div class="cf bl"></div><div class="cf br"></div>
      </div>
      <div id="s7-kicker">BUGUN</div>
      <img id="s7-logo" src="assets/logo-transparent.png" alt="Kamolon Osh" />
      <div id="s7-logo-cap">HAMKOR BREND</div>
      <div id="s7-sheen"></div>
    </div>
    <div id="s7-divider"></div>
    <div id="s7-bottom"></div>
    <div id="s7-bot-copy">
      <div id="s7-title">Kamolon Osh Markazi</div>
      <div id="s7-rule"></div>
      <div id="s7-sub">va mahalliy brendlar<br/>bilan hamkorlikda</div>
    </div>
  </div>

  <!-- S8: UZBEKISTAN VISION (40.75 - 45.45s) -->
  <div id="s8" class="scene">
    <img id="s8-img" class="full-img" src="assets/gen/s8.png" alt="Uzbekistan golden hour skyline" />
    <div id="s8-scrim"></div>
    <div id="s8-copy">
      <div id="s8-pill">MAQSAD</div>
      <div id="s8-uzb">O'zbekiston</div>
      <div id="s8-hosp">HOSPITALITY BOZORINI</div>
      <div id="s8-yangi" class="rgb-wrap">
        <span class="rgb-r" id="s8-r">Yangi bosqichga</span>
        <span class="rgb-c" id="s8-c">Yangi bosqichga</span>
        <span>Yangi bosqichga</span>
      </div>
      <div id="s8-olib">OLIB CHIQISH</div>
    </div>
  </div>

  <!-- S9: FINALE CTA (45.45 - 49.20s) -->
  <div id="s9" class="scene">
    <div class="obsidian-bg"></div>
    <div id="s9-glow"></div>
    <div id="s9-portrait-outer" class="portrait-outer">
      <div class="portrait-card">
        <img id="s9-img" src="assets/portre-clean.jpg" alt="Farrux Inogamov" />
      </div>
    </div>
    <div id="s9-lockup">
      <div id="s9-kicker">HAMKORLIK UCHUN</div>
      <div id="s9-name">Farrux Inogamov</div>
      <div id="s9-role">Hospitality · VIP · Batler xizmati mutaxassisi</div>
      <div id="s9-btn-wrap">
        <svg id="s9-btn-svg" viewBox="0 0 600 112" preserveAspectRatio="none">
          <rect id="s9-btn-rect" pathLength="100" x="1.5" y="1.5" width="597" height="109" rx="7" ry="7" />
        </svg>
        <div id="s9-btn-label"><span>DIRECT'GA YOZING</span><span id="s9-btn-arrow">&rarr;</span></div>
        <div id="s9-btn-sheen"></div>
      </div>
    </div>
  </div>

  <!-- GLOBAL EFFECTS -->
  <div id="dust" class="dust-layer"></div>
  <div id="wipe-bar"></div>
  <div class="film-grain"></div>

  <!-- WORD-BY-WORD KINETIC CAPTION BAR -->
  <div id="caption-bar">
    <div id="caption-pill"></div>
  </div>

  <!-- COVER MODE (?cover=1) -->
  <div id="cover-scene">
    <div id="cover-beam"></div>
    <div id="cover-corners" class="corner-frame">
      <div class="cf tl"></div><div class="cf tr"></div><div class="cf bl"></div><div class="cf br"></div>
    </div>
    <div id="cover-kicker"><span>20+ YILLIK TAJRIBA</span></div>
    <div id="cover-portrait-outer" class="portrait-outer">
      <div class="portrait-card">
        <img src="assets/portre-clean.jpg" alt="Farrux Inogamov" />
      </div>
    </div>
    <div id="cover-title-box">
      <div id="cover-fname">Farrux</div>
      <div id="cover-lname">Inogamov</div>
      <div id="cover-rule"></div>
      <div id="cover-sub">Hospitality · VIP · Batler Xizmati</div>
    </div>
  </div>

</div>

<script>
(function() {
  const DURATION = 49.20;
  const CUES = __CUES_JSON__;

  const params = new URLSearchParams(window.location.search);
  const IS_COVER = params.get('cover') === '1';

  // Deterministic gold dust particles
  const dustEl = document.getElementById('dust');
  const DUST_DATA = [];
  let seed = 914721;
  function rand() {
    seed = (seed + 0x6D2B79F5) >>> 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t ^ (t + Math.imul(t ^ (t >>> 7), 61 | t))) >>> 0;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  for (let i = 0; i < 28; i++) {
    const dot = document.createElement('span');
    dot.className = 'dust-dot';
    const sz = 2.5 + rand() * 5.0;
    const x0 = rand() * 100;
    const y0 = rand() * 100;
    const vx = (rand() - 0.5) * 18;
    const vy = -(10 + rand() * 24);
    const op = 0.14 + rand() * 0.38;
    const phase = rand() * Math.PI * 2;
    dot.style.width = sz.toFixed(1) + 'px';
    dot.style.height = sz.toFixed(1) + 'px';
    dot.style.left = x0.toFixed(2) + '%';
    dot.style.top = y0.toFixed(2) + '%';
    dustEl.appendChild(dot);
    DUST_DATA.push({ el: dot, vx, vy, op, phase });
  }

  function updateDust(t) {
    // Slightly soften dust over light S7 champagne zone
    const overS7 = (t >= 36.40 && t < 40.75) ? 0.35 : 1.0;
    for (let i = 0; i < DUST_DATA.length; i++) {
      const d = DUST_DATA[i];
      const dx = (d.vx * t) % 90;
      const dy = (d.vy * t) % 180;
      const pulse = 0.65 + 0.35 * Math.sin(t * 1.4 + d.phase);
      d.el.style.transform = `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0)`;
      d.el.style.opacity = (d.op * pulse * overS7).toFixed(3);
    }
  }

  // Deterministic micro RGB split helper
  function setRGB(rId, cId, intensity, offsetPx) {
    const r = document.getElementById(rId);
    const c = document.getElementById(cId);
    if (!r || !c) return;
    if (intensity <= 0.01) {
      r.style.opacity = '0';
      c.style.opacity = '0';
      return;
    }
    r.style.opacity = (intensity * 0.72).toFixed(3);
    c.style.opacity = (intensity * 0.72).toFixed(3);
    r.style.transform = `translate3d(${(-offsetPx).toFixed(1)}px, 0, 0)`;
    c.style.transform = `translate3d(${offsetPx.toFixed(1)}px, 0, 0)`;
  }

  function pulseRGB(t, hitT, dur, maxPx) {
    const dt = t - hitT;
    if (dt < 0 || dt > dur) return [0, 0];
    const p = 1 - dt / dur;
    const ease = p * p;
    return [ease, ease * maxPx];
  }

  // Word-by-word kinetic caption renderer (purely deterministic on t)
  const capBar = document.getElementById('caption-bar');
  const capPill = document.getElementById('caption-pill');
  let lastCueId = -1;
  let lastWordState = '';

  function updateCaption(t) {
    if (IS_COVER) {
      capBar.style.opacity = '0';
      return;
    }
    let activeCue = null;
    for (let i = 0; i < CUES.length; i++) {
      const c = CUES[i];
      if (!c.show_on_screen) continue;
      if (t >= c.start - 0.02 && t <= c.display_end) {
        activeCue = c;
        break;
      }
    }
    if (!activeCue) {
      capBar.style.opacity = '0';
      lastCueId = -1;
      return;
    }
    // Crisp entrance alpha over first 0.09s
    const fin = Math.min(1, Math.max(0, (t - (activeCue.start - 0.02)) / 0.09));
    capBar.style.opacity = fin.toFixed(3);
    capBar.style.transform = `translate3d(0, ${((1 - fin) * 10).toFixed(1)}px, 0)`;

    const stateArr = [];
    for (let i = 0; i < activeCue.words.length; i++) {
      const w = activeCue.words[i];
      if (t >= w.start && t <= w.end + 0.04) stateArr.push('A');
      else if (t > w.end + 0.04) stateArr.push('S');
      else stateArr.push('N');
    }
    const stateKey = stateArr.join('');
    if (activeCue.id !== lastCueId || stateKey !== lastWordState) {
      lastCueId = activeCue.id;
      lastWordState = stateKey;
      let html = '';
      for (let i = 0; i < activeCue.words.length; i++) {
        const w = activeCue.words[i];
        let cls = 'cap-word';
        if (stateArr[i] === 'A') cls += ' active';
        else if (stateArr[i] === 'S') cls += ' spoken';
        html += `<span class="${cls}">${w.text}</span>`;
      }
      capPill.innerHTML = html;
    }
  }

  // Helper to ensure exact scene visibility
  const sceneBounds = [
    ['s1', 0.00, 2.66],
    ['s2', 2.65, 8.46],
    ['s3a', 8.45, 11.66],
    ['s3b', 11.65, 16.21],
    ['s4', 16.20, 21.26],
    ['s5', 21.25, 26.61],
    ['s6a', 26.60, 29.46],
    ['s6b', 29.45, 34.71],
    ['s6c', 34.70, 36.41],
    ['s7', 36.40, 40.76],
    ['s8', 40.75, 45.46],
    ['s9', 45.45, 49.50],
  ];

  // Build master paused GSAP timeline
  const tl = gsap.timeline({ paused: true, defaults: { ease: 'power3.out' } });

  // ----- S1: 0.00 - 2.65s (FRAME 0 VISIBLE & STRONG!) -----
  tl.set('#s1', { autoAlpha: 1 }, 0);
  tl.fromTo('#s1-num-block', { scale: 0.90 }, { scale: 1.04, duration: 0.38, ease: 'back.out(1.8)' }, 0.00);
  tl.to('#s1-num-block', { scale: 1.00, duration: 0.28, ease: 'power2.out' }, 0.38);
  tl.fromTo('#s1-line1', { y: 24, opacity: 0.85 }, { y: 0, opacity: 1, duration: 0.36 }, 0.00);
  tl.fromTo('#s1-line1', { scale: 0.98 }, { scale: 1.04, duration: 0.16, yoyo: true, repeat: 1 }, 0.44);
  tl.fromTo('#s1-line2', { y: 18, opacity: 0.45 }, { y: 0, opacity: 1, duration: 0.36 }, 1.15);
  tl.to('#s1-line2', { letterSpacing: '0.34em', duration: 0.55 }, 1.34);
  tl.fromTo('#s1-divider', { scaleX: 0.35 }, { scaleX: 1, duration: 0.48 }, 0.00);
  tl.fromTo('#s1-portrait-outer', { y: 18 }, { y: 0, duration: 0.46 }, 0.00);
  tl.fromTo('#s1-img', { scale: 1.00 }, { scale: 1.07, duration: 2.65, ease: 'none' }, 0.00);
  tl.set('#s1', { autoAlpha: 0 }, 2.66);

  // Wipe flash helper on major cuts
  const wipeHits = [2.62, 8.42, 11.62, 16.18, 21.22, 26.58, 29.42, 34.68, 36.38, 40.72, 45.42];
  wipeHits.forEach((wt) => {
    tl.fromTo('#wipe-bar', { x: -80, opacity: 0 }, { x: 1280, opacity: 0.85, duration: 0.24, ease: 'power2.inOut' }, wt - 0.10);
    tl.to('#wipe-bar', { opacity: 0, duration: 0.08 }, wt + 0.14);
  });

  // ----- S2: 2.65 - 8.45s (IDENTITY SPLIT) -----
  tl.set('#s2', { autoAlpha: 1 }, 2.65);
  tl.fromTo('#s2-portrait-outer', { x: 70, opacity: 0 }, { x: 0, opacity: 1, duration: 0.48, ease: 'power3.out' }, 2.65);
  tl.fromTo('#s2-img', { scale: 1.02 }, { scale: 1.08, duration: 5.80, ease: 'none' }, 2.65);
  tl.fromTo('#s2-left-rail', { scaleY: 0 }, { scaleY: 1, duration: 0.50 }, 2.75);
  tl.fromTo('#s2-kicker', { x: -24, opacity: 0 }, { x: 0, opacity: 1, duration: 0.34 }, 2.78);
  tl.fromTo('#s2-fname', { x: -42, opacity: 0 }, { x: 0, opacity: 1, duration: 0.38 }, 2.94);
  tl.fromTo('#s2-lname', { x: -42, opacity: 0 }, { x: 0, opacity: 1, duration: 0.38 }, 3.48);
  tl.fromTo('#s2-rule', { scaleX: 0 }, { scaleX: 1, duration: 0.42 }, 3.65);
  // Credential cards snap in on word hits
  tl.fromTo('#s2-c-hosp', { y: 34, opacity: 0 }, { y: 0, opacity: 1, duration: 0.34 }, 4.66);
  tl.fromTo('#s2-c-vip', { scale: 0.72, opacity: 0 }, { scale: 1.04, opacity: 1, duration: 0.24, ease: 'back.out(2.0)' }, 5.70);
  tl.to('#s2-c-vip', { scale: 1.00, duration: 0.20 }, 5.94);
  tl.fromTo('#s2-c-bat', { x: -46, opacity: 0 }, { x: 0, opacity: 1, duration: 0.36 }, 6.36);
  tl.fromTo('#s2-c-mut', { y: 30, opacity: 0 }, { y: 0, opacity: 1, duration: 0.36 }, 7.40);
  tl.set('#s2', { autoAlpha: 0 }, 8.46);

  // ----- S3A: 8.45 - 11.65s (MALDIVES) -----
  tl.set('#s3a', { autoAlpha: 1 }, 8.45);
  tl.fromTo('#s3a-img', { scale: 1.02 }, { scale: 1.11, duration: 3.20, ease: 'none' }, 8.45);
  tl.fromTo('#s3a-kicker', { y: 20, opacity: 0 }, { y: 0, opacity: 1, duration: 0.32 }, 8.70);
  tl.fromTo('#s3a-title', { y: 38, scale: 0.92, opacity: 0 }, { y: 0, scale: 1, opacity: 1, duration: 0.44 }, 8.88);
  tl.fromTo('#s3a-bar', { scaleX: 0.7, y: 22, opacity: 0 }, { scaleX: 1, y: 0, opacity: 1, duration: 0.36, ease: 'back.out(1.6)' }, 10.00);
  tl.set('#s3a', { autoAlpha: 0 }, 11.66);

  // ----- S3B: 11.65 - 16.20s (GLOBAL BRANDS SPLIT) -----
  tl.set('#s3b', { autoAlpha: 1 }, 11.65);
  tl.fromTo('#s3b-img', { x: -16, scale: 1.06 }, { x: 18, scale: 1.10, duration: 4.55, ease: 'none' }, 11.65);
  tl.fromTo('#s3b-divider', { scaleX: 0 }, { scaleX: 1, duration: 0.36 }, 11.65);
  tl.fromTo('#s3b-top-tag', { y: -14, opacity: 0 }, { y: 0, opacity: 1, duration: 0.32 }, 11.72);
  tl.fromTo('#br-1', { x: -56, opacity: 0 }, { x: 0, opacity: 1, duration: 0.34 }, 11.90);
  tl.fromTo('#br-2', { x: 56, opacity: 0 }, { x: 0, opacity: 1, duration: 0.34 }, 12.84);
  tl.fromTo('#br-3', { x: -56, opacity: 0 }, { x: 0, opacity: 1, duration: 0.34 }, 13.76);
  tl.fromTo('#s3b-footer', { y: 18, opacity: 0 }, { y: 0, opacity: 1, duration: 0.36 }, 14.68);
  tl.set('#s3b', { autoAlpha: 0 }, 16.21);

  // ----- S4: 16.20 - 21.25s (SAMARKAND & TASHKENT DIPTYCH) -----
  tl.set('#s4', { autoAlpha: 1 }, 16.20);
  tl.fromTo('#s4-top-img', { scale: 1.03 }, { scale: 1.10, duration: 5.05, ease: 'none' }, 16.20);
  tl.fromTo('#s4-sam-corner', { scale: 1.06, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.42 }, 16.26);
  tl.fromTo('#s4-sam-kicker', { y: 18, opacity: 0 }, { y: 0, opacity: 1, duration: 0.32 }, 16.62);
  tl.fromTo('#s4-sam-title', { y: 34, opacity: 0 }, { y: 0, opacity: 1, duration: 0.40 }, 17.24);
  // Diptych split at 18.45s
  tl.to('#s4-top-panel', { height: 830, duration: 0.42, ease: 'power3.inOut' }, 18.45);
  tl.to('#s4-top-copy', { top: 410, scale: 0.86, duration: 0.42, ease: 'power3.inOut' }, 18.45);
  tl.to('#s4-sam-corner', { opacity: 0, duration: 0.25 }, 18.45);
  tl.fromTo('#s4-divider', { scaleX: 0, opacity: 0 }, { scaleX: 1, opacity: 1, duration: 0.38 }, 18.45);
  tl.fromTo('#s4-bot-panel', { clipPath: 'inset(0 0 100% 0)' }, { clipPath: 'inset(0 0 0% 0)', duration: 0.44, ease: 'power3.inOut' }, 18.45);
  tl.fromTo('#s4-bot-img', { scale: 1.02 }, { scale: 1.10, duration: 2.80, ease: 'none' }, 18.45);
  tl.fromTo('#s4-tash-kicker', { y: 18, opacity: 0 }, { y: 0, opacity: 1, duration: 0.30 }, 18.60);
  tl.fromTo('#s4-abn-title', { scale: 0.90, y: 24, opacity: 0 }, { scale: 1, y: 0, opacity: 1, duration: 0.38 }, 19.10);
  tl.fromTo('#s4-loy-sub', { y: 16, opacity: 0 }, { y: 0, opacity: 1, duration: 0.32 }, 20.40);
  tl.set('#s4', { autoAlpha: 0 }, 21.26);

  // ----- S5: 21.25 - 26.60s (PRESIDENTIAL & ROYAL VIP) -----
  tl.set('#s5', { autoAlpha: 1 }, 21.25);
  tl.fromTo('#s5-img', { scale: 1.02, y: 0 }, { scale: 1.11, y: -18, duration: 5.35, ease: 'none' }, 21.25);
  tl.fromTo('#s5-leak', { x: -120 }, { x: 1480, duration: 3.4, ease: 'power1.inOut' }, 21.50);
  // 3 sequential statements
  tl.fromTo('#s5-st1', { y: 34, opacity: 0 }, { y: 0, opacity: 1, duration: 0.34 }, 21.56);
  tl.to('#s5-st1', { y: -26, opacity: 0, duration: 0.24 }, 22.92);
  tl.fromTo('#s5-st2', { y: 34, opacity: 0 }, { y: 0, opacity: 1, duration: 0.34 }, 23.18);
  tl.to('#s5-st2', { y: -26, opacity: 0, duration: 0.24 }, 24.48);
  tl.fromTo('#s5-st3', { scale: 0.78, opacity: 0 }, { scale: 1.04, opacity: 1, duration: 0.28, ease: 'back.out(1.8)' }, 24.74);
  tl.to('#s5-st3', { scale: 1.00, duration: 0.24 }, 25.02);
  tl.set('#s5', { autoAlpha: 0 }, 26.61);

  // ----- S6A: 26.60 - 29.45s (TURNKEY LAUNCH) -----
  tl.set('#s6a', { autoAlpha: 1 }, 26.60);
  tl.fromTo('#s6a-img', { scale: 1.01, x: -10 }, { scale: 1.09, x: 10, duration: 2.85, ease: 'none' }, 26.60);
  tl.fromTo('#s6a-card', { y: 58, opacity: 0 }, { y: 0, opacity: 1, duration: 0.38 }, 26.74);
  tl.fromTo('#s6a-noldan', { scale: 0.76, opacity: 0 }, { scale: 1.05, opacity: 1, duration: 0.26, ease: 'back.out(1.9)' }, 28.38);
  tl.to('#s6a-noldan', { scale: 1.00, duration: 0.22 }, 28.64);
  tl.fromTo('#s6a-sub', { y: 14, opacity: 0 }, { y: 0, opacity: 1, duration: 0.30 }, 28.78);
  tl.set('#s6a', { autoAlpha: 0 }, 29.46);

  // ----- S6B: 29.45 - 34.70s (CAPABILITIES SPLIT) -----
  tl.set('#s6b', { autoAlpha: 1 }, 29.45);
  tl.fromTo('#s6b-photo-outer', { y: -28, opacity: 0 }, { y: 0, opacity: 1, duration: 0.40 }, 29.45);
  tl.fromTo('#s6b-img', { scale: 1.02 }, { scale: 1.10, duration: 5.25, ease: 'none' }, 29.45);
  const capSpecs = [
    ['#cap-1', 29.52],
    ['#cap-2', 32.10],
    ['#cap-3', 32.80],
    ['#cap-4', 34.16],
  ];
  capSpecs.forEach(([sel, ct], idx) => {
    tl.fromTo(sel, { x: -48, opacity: 0 }, { x: 0, opacity: 1, duration: 0.30 }, ct);
    // Glow active border when spoken
    tl.to(sel, {
      borderLeftColor: '#F4D892',
      borderColor: 'rgba(244,216,146,0.72)',
      backgroundColor: 'rgba(38,31,24,0.92)',
      duration: 0.18,
    }, ct);
    if (idx < capSpecs.length - 1) {
      tl.to(sel, {
        borderColor: 'rgba(226,199,136,0.24)',
        borderLeftColor: 'rgba(226,199,136,0.45)',
        backgroundColor: 'rgba(22,20,25,0.86)',
        duration: 0.24,
      }, capSpecs[idx + 1][1]);
    }
  });
  tl.set('#s6b', { autoAlpha: 0 }, 34.71);

  // ----- S6C: 34.70 - 36.40s (AI SOLUTIONS) -----
  tl.set('#s6c', { autoAlpha: 1 }, 34.70);
  tl.fromTo('#s6c-img', { scale: 1.03 }, { scale: 1.12, duration: 1.70, ease: 'none' }, 34.70);
  tl.fromTo('#s6c-reticle', { scale: 1.08, opacity: 0 }, { scale: 1.0, opacity: 1, duration: 0.28 }, 34.72);
  tl.fromTo('#s6c-scan', { top: '0%' }, { top: '99%', duration: 1.45, ease: 'power1.inOut' }, 34.75);
  tl.fromTo('#s6c-ai', { scale: 0.72, opacity: 0 }, { scale: 1.06, opacity: 1, duration: 0.24, ease: 'back.out(2.0)' }, 35.00);
  tl.to('#s6c-ai', { scale: 1.00, duration: 0.20 }, 35.24);
  tl.fromTo('#s6c-sub', { y: 20, opacity: 0 }, { y: 0, opacity: 1, duration: 0.28 }, 35.36);
  tl.set('#s6c', { autoAlpha: 0 }, 36.41);

  // ----- S7: 36.40 - 40.75s (KAMOLON OSH — TRANSPARENT LOGO ON CHAMPAGNE!) -----
  tl.set('#s7', { autoAlpha: 1 }, 36.40);
  tl.fromTo('#s7-top', { y: -40, opacity: 0 }, { y: 0, opacity: 1, duration: 0.38 }, 36.40);
  tl.fromTo('#s7-bottom', { y: 40, opacity: 0 }, { y: 0, opacity: 1, duration: 0.38 }, 36.40);
  tl.fromTo('#s7-divider', { scaleX: 0 }, { scaleX: 1, duration: 0.42 }, 36.48);
  tl.fromTo('#s7-corners', { scale: 1.05, opacity: 0 }, { scale: 1.0, opacity: 1, duration: 0.42 }, 36.55);
  tl.fromTo('#s7-kicker', { y: 14, opacity: 0 }, { y: 0, opacity: 1, duration: 0.30 }, 36.70);
  tl.fromTo('#s7-logo', { scale: 0.84, opacity: 0 }, { scale: 1.02, opacity: 1, duration: 0.44, ease: 'back.out(1.6)' }, 37.00);
  tl.to('#s7-logo', { scale: 1.00, duration: 0.24 }, 37.44);
  tl.fromTo('#s7-logo-cap', { y: 10, opacity: 0 }, { y: 0, opacity: 1, duration: 0.32 }, 37.44);
  tl.fromTo('#s7-sheen', { x: -80 }, { x: 1480, duration: 1.15, ease: 'power2.inOut' }, 37.55);
  tl.fromTo('#s7-title', { y: 26, opacity: 0 }, { y: 0, opacity: 1, duration: 0.38 }, 37.00);
  tl.fromTo('#s7-rule', { scaleX: 0 }, { scaleX: 1, duration: 0.38 }, 37.38);
  tl.fromTo('#s7-sub', { y: 20, opacity: 0 }, { y: 0, opacity: 1, duration: 0.38 }, 38.64);
  tl.set('#s7', { autoAlpha: 0 }, 40.76);

  // ----- S8: 40.75 - 45.45s (UZBEKISTAN VISION) -----
  tl.set('#s8', { autoAlpha: 1 }, 40.75);
  tl.fromTo('#s8-img', { scale: 1.08, y: 28 }, { scale: 1.02, y: -16, duration: 4.70, ease: 'none' }, 40.75);
  tl.fromTo('#s8-pill', { scale: 0.82, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.30 }, 41.02);
  tl.fromTo('#s8-uzb', { y: 30, opacity: 0 }, { y: 0, opacity: 1, duration: 0.38 }, 41.80);
  tl.fromTo('#s8-hosp', { y: 20, opacity: 0 }, { y: 0, opacity: 1, duration: 0.34 }, 42.34);
  tl.fromTo('#s8-yangi', { scale: 0.82, opacity: 0 }, { scale: 1.04, opacity: 1, duration: 0.32, ease: 'back.out(1.8)' }, 43.58);
  tl.to('#s8-yangi', { scale: 1.00, duration: 0.24 }, 43.90);
  tl.fromTo('#s8-olib', { y: 22, opacity: 0 }, { y: 0, opacity: 1, duration: 0.34 }, 44.70);
  tl.set('#s8', { autoAlpha: 0 }, 45.46);

  // ----- S9: 45.45 - 49.20s (FINALE CTA) -----
  tl.set('#s9', { autoAlpha: 1 }, 45.45);
  tl.fromTo('#s9-portrait-outer', { scale: 0.94, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.46 }, 45.45);
  tl.fromTo('#s9-img', { scale: 1.00 }, { scale: 1.05, duration: 3.75, ease: 'none' }, 45.45);
  tl.fromTo('#s9-kicker', { y: 14, opacity: 0 }, { y: 0, opacity: 1, duration: 0.32 }, 45.66);
  tl.fromTo('#s9-name', { y: 26, opacity: 0 }, { y: 0, opacity: 1, duration: 0.38 }, 45.76);
  tl.fromTo('#s9-role', { y: 18, opacity: 0 }, { y: 0, opacity: 1, duration: 0.34 }, 46.02);
  tl.fromTo('#s9-btn-wrap', { scale: 0.90, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.38, ease: 'back.out(1.6)' }, 46.28);
  tl.to('#s9-btn-rect', { strokeDashoffset: 0, duration: 0.65, ease: 'power2.inOut' }, 46.32);
  tl.fromTo('#s9-btn-sheen', { x: -160 }, { x: 840, duration: 0.85, ease: 'power2.inOut' }, 46.68);
  tl.fromTo('#s9-btn-arrow', { x: 0 }, { x: 10, duration: 0.32, yoyo: true, repeat: 3, ease: 'sine.inOut' }, 47.00);

  // Deterministic seekTo(t) called by Playwright renderer
  const s1NumMain = document.getElementById('s1-num-main');
  window.seekTo = function(t) {
    const tt = Math.max(0, Math.min(DURATION, Number(t) || 0));
    if (IS_COVER) return;

    tl.seek(tt, true);

    // Explicit visibility safety guard
    for (let i = 0; i < sceneBounds.length; i++) {
      const [id, st, en] = sceneBounds[i];
      const el = document.getElementById(id);
      if (tt >= st && tt < en) {
        el.style.visibility = 'visible';
        el.style.opacity = '1';
      } else {
        el.style.visibility = 'hidden';
        el.style.opacity = '0';
      }
    }

    // S1 fast counter 0 -> 20+ by 0.40s
    const countP = Math.min(1, tt / 0.40);
    const easedC = 1 - Math.pow(1 - countP, 3);
    const val = Math.max(1, Math.round(easedC * 20));
    s1NumMain.textContent = (tt < 0.02 ? '20+' : val + '+');

    // Micro RGB split hits synced to hero emphasis words
    let [ri, rx] = pulseRGB(tt, 0.36, 0.24, 9);
    setRGB('s1-num-r', 's1-num-c', ri, rx);

    [ri, rx] = pulseRGB(tt, 5.70, 0.24, 7);
    setRGB('s2-vip-r', 's2-vip-c', ri, rx);

    [ri, rx] = pulseRGB(tt, 24.74, 0.24, 8);
    setRGB('s5-vip-r', 's5-vip-c', ri, rx);

    [ri, rx] = pulseRGB(tt, 28.38, 0.22, 8);
    setRGB('s6a-r', 's6a-c', ri, rx);

    [ri, rx] = pulseRGB(tt, 35.00, 0.26, 10);
    setRGB('s6c-r', 's6c-c', ri, rx);

    [ri, rx] = pulseRGB(tt, 43.58, 0.24, 7);
    setRGB('s8-r', 's8-c', ri, rx);

    updateDust(tt);
    updateCaption(tt);
  };

  window.__DURATION = DURATION;
  window.__READY = true;

  if (IS_COVER) {
    document.querySelectorAll('.scene').forEach(s => s.style.display = 'none');
    capBar.style.display = 'none';
    dustEl.style.opacity = '0.65';
    updateDust(2.0);
    document.getElementById('cover-scene').style.display = 'block';
  } else {
    window.seekTo(0);
  }
})();
</script>
</body>
</html>
"""


def main() -> None:
    transcript = json.loads(TRANSCRIPT_PATH.read_text(encoding="utf-8"))
    cues_json = json.dumps(transcript["cues"], ensure_ascii=False)
    html = HTML_TEMPLATE.replace("__CUES_JSON__", cues_json)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({len(html)} bytes, {len(transcript['cues'])} embedded cues)")


if __name__ == "__main__":
    main()
