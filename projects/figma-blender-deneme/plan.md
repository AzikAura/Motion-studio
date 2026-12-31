# Plan (PRD-lite) — figma-blender-deneme

## Hedef
- 9:16 (1080×1920), 30 fps, 10.0 sn Figma+Blender stili deneme videosu; marka/logo yok.
- Başarı ölçütü: 4 temiz landing-hero layout + parlak/cam/metalik soyut 3D hero (mat plastik yok), tipografi taşması yok, -14 LUFS ritmik ses, crf 17-18 master.

## Girdiler
- Tek kaynak token: `figma/tokens.json` (`bg`/`accent`/`text`, `heroBox: 920×920`, `renderRes: 1840×1840`).
- Font: `figma/fonts/Inter-400.woff2`, `Inter-700.woff2` (HyperFrames paketinden kopya).
- Işık: Poly Haven CC0 studio HDRI (`/tmp/blender-assets/`, git dışı).

## Sahneler / görevler
| # | Sahne/görev | Hareket/görsel | Süre | Skill |
|---|---|---|---|---|
| 1 | `#111214` + `#B6FF00` | Asit yeşili sıvı/krom-cam organik form — "Design in motion." | 0.0–2.5s | `figma-blender-style`, `blender-*`, `hyperframes` |
| 2 | `#F3F2EE` + `#1B5BFF` | Elektrik mavisi cam/kristal halka — "One hero. One message." | 2.5–5.0s | `figma-blender-style`, `blender-*`, `hyperframes` |
| 3 | `#101012` + `#FF2233` | Parlak kırmızı bükülmüş sıvı-metal — "Form follows feeling." | 5.0–7.5s | `figma-blender-style`, `blender-*`, `hyperframes` |
| 4 | `#F3F2EE` + `#7B2FFF` | Parlak mor cam-metalik düğüm — "Made to be remembered." | 7.5–10.0s | `figma-blender-style`, `blender-*`, `hyperframes` |

## Fazlar
- **Gate 1 (bu tur):** `tokens.json` + Figma dosyası + `figma/layout_01..04.png` + 4 tek-kare Cycles hero (`1840×1840`, CPU) + layout üstü kompozit preview + commit → Aura onayı.
- **Gate 2 (onay sonrası):** Colab T4 OAuth (önce Kamolon Çayı `hero_v1/v2`, paralel T4 yok; 503 olursa 10 dk × max 6 deneme) → 4×75 kare loop → HyperFrames kompozit + ses (-14 LUFS) → `output/figma-blender-deneme.mp4` (`crf 17-18`, `preset slow`) → commit + QA.

## Kabul kriteri
- [x] `tokens.json` tek kaynak (Figma + Blender + HyperFrames)
- [ ] Mat plastik görünüm yok; softbox+rim+negatif fill yansımaları belirgin
- [ ] Tipografi taşması/çakışması yok; `EXPLORE` rozeti 4 sahnede sabit
- [ ] Gate 1 onayı alınmadan Gate 2/Colab T4 başlatılmaz
- [ ] Gate 2: -14 LUFS, kesmeler 96 BPM vuruşunda, tek master commit

## Risk / kota notu
- Gate 1: yerelde CPU Cycles tek kare (4×`1840×1840`, 48 sample). Colab T4 kullanılmaz.
- Gate 2: Kamolon Çayı T4 öncelikli; aynı anda iki T4 açılmaz.
