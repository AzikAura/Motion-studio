# Handover — Kamolon Choyi (mevsim çayları 3B serisi, ilk bölüm)

Son güncelleme: 2026-12-30 · Durum: v2 üretildi, Aura kararı bekliyor

## Durum
- v1 (Blender ana kare + kamera hareketi): Aura beğenmedi, kestirme
  sayıldı. Dosya duruyor: `output/kamolon-choyi-claude.mp4` (43 sn).
- v2 (Three.js 3B web sahnesi, 1290 kare tek tek): üretildi,
  `output/kamolon-choyi-claude-v2.mp4` (43 sn, 1080×1920, 30 fps).
  Sahne kodu: `projects/kamolon-choyi/v2/scene.html`.
- Neon sürümü de üretildi; Aura modelleme/hareketi beğenmedi
  (kamera sabit, sıvı opak blok, dilimler 2B, yazı çakışması).
- Web görünümü analizi yapıldı (üst menü, dev serif arkada, bölüm
  rengi akışı, dama zemin, dev ölçü); Neon için yeni prompt Aura'da.
- Antigravity Claude Opus haftalık kotası doldu, sıfırlanma
  2027-01-06 02:04 (+05). Neon kotası belirsiz.

## Kararlar
- Yol: 3B web sahnesi (Three.js) → kare kare video; Blender
  ana-kare kestirmesi yasak. Her eylem hareketli.
- Cam: transmission headless'ta opak; şeffaf materyal + tek kare test.
- Seslendirme Aura'nın kaydı (37.8 sn), hızlandırma yok, bölüm=cümle.
- Ücretsiz araç şartı; logo aynen, uydurma yazı/logo yok.

## Sıradaki adım
1. Aura v2 / Neon yeni sürüm karşılaştırması ve düzeltme isteği.
2. Onaylanırsa seri şablonu olarak kilitle, sıradaki çay bölümü.

## Açık sorunlar / bekleyenler
- v2 yakalama 720×1280 → 1080'e yükseltildi; gerekirse 1080 yakalama
  (~40 dk) ile yeniden render.
- Ses -15.6 LUFS (hedef -14); final miksinde düzelt.

## Varlıklar
- Reçete + stil: `README.md`; storyboard: `STORYBOARD.md`.
- Ses/logo/çaydanlık referansı repoda `.b64` + `ASSETS.md` çözme.
