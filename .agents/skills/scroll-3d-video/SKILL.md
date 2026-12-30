---
name: scroll-3d-video
description: Build a scroll-driven cinematic 3D web scene (Three.js/WebGL + GSAP ScrollTrigger, huge typography, one hero object per chapter) and render it frame-by-frame headlessly into a 9:16 video. Use for drink/product storytelling in the reference-reel style (camera flies through chapters, measurements as giant type) when Blender/Cycles is too slow or the web look is the target.
---

# Scroll 3D Scene → Video

The reference style is a scroll-driven 3D website: scrolling moves one
camera through chapters, each chapter has ONE hero object, giant
typography and a big measurement. For video we keep the scene but replace
scroll with a deterministic timeline and capture every frame headlessly —
the phone only plays the finished MP4, so mobile lag is irrelevant.

## Stack (all free, MIT)
- Three.js (pin one version via import map; read `threejs-fundamentals`
  for the current release/imports, `threejs-materials`, `threejs-lighting`,
  `threejs-animation`, `threejs-postprocessing` as needed — max 2-3 skills
  per job).
- GSAP + ScrollTrigger for the web version; for video, drive the same
  normalized progress `p ∈ [0,1]` from the frame clock instead of scroll.
- Headless capture: Chromium (puppeteer/playwright if present, else
  `chromium --headless --screenshot` per frame is too slow — prefer a
  puppeteer script; install locally with npm if missing, free).
- ffmpeg for frame sequence → MP4 (crf 17-18 master, 1080x1920, 30fps).

## Architecture
- One master timeline: camera, objects, DOM typography and shader
  uniforms all read the same `p`. Chapters map to voiceover sentences
  (voice-sync timestamps); never speed the voice.
- Scene exposes `window.__renderFrame(p, t)` that sets everything from
  `p`/`t` deterministically (no wall-clock, no Math.random without seed)
  and renders one frame. Capture loop: for frame i, p = i/(N-1),
  call __renderFrame, screenshot PNG. Same scene must also work with
  ScrollTrigger scrub for a live web preview.
- Canvas fixed 1080x1920, devicePixelRatio 1 for capture; ACES tone
  mapping, sRGB output, shadows on, antialias on.
- Typography: DOM overlay (huge chapter title + measurement pill) captured
  in the same screenshot, or composited later — pick one, keep text exact,
  never invent logos/words.

## Scene craft (drink chapters)
- Glass: MeshPhysicalMaterial transmission renders OPAQUE WHITE under
  headless SwiftShader (verified 2026-12-30) — for capture use transparent
  MeshPhysicalMaterial (opacity ~0.18, roughness 0.05, envMap, depthWrite
  false) or MeshPhongMaterial shininess; test one frame before full capture, amber liquid mesh inside with animated level/color, fruit
  slices/mint as textured geometry, steam = sprite particles, bubbles =
  points. Real movement every chapter: pour (liquid level + stream mesh),
  drop (gravity ease), muddle (press + squash), stir (spoon orbit +
  liquid swirl rotation), steam burst (particle opacity/velocity).
- Camera: push-in / orbit / macro per chapter, damped lerp between
  chapter rigs; visual change every 1.5-2s, heavy animation, layered SFX
  synced in ffmpeg mix (music duck -12 dB, -14 LUFS).

## Capture QA
- Render 3-4 test frames first (start/mid/final), inspect: glass/liquid
  readability, text exactness, no cropped hero object, no black frames.
- Verify frame count = duration*30, ffprobe the MP4, check audio sync
  against voiceover sentence starts.
- Headless WebGL may fall back to software rendering (SwiftShader): still
  deterministic, just slower — budget capture time, reduce pixel ratio
  never below final 1080x1920 output.
