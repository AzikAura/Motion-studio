---
name: reels-factory
description: Tek komutla reels uretim hatti. Aura ham konusma videosu, seslendirme+metin veya urun briefi verip "reels yap / factory" dediginde kullan: transkript, hook/senaryo, gorsel, kurgu, kinetik altyazi, ses miks, kapak ve QA asamalarini sirayla (mumkunse alt ajanlarla) calistirir, tek master teslim eder.
---

# Reels Factory — Aura'nin uretim hatti

Amac: ham girdiden yayina hazir 9:16 reels, tek akista.
Ucretli servis/asset yok. Marka sadece Aura acikca yazarsa
(@haqiqat.loyihasi / @azik_aura -> haqiqat-content-system de acilir).

## Girdi tipleri (otomatik sec)

1. **Konusma videosu** (Aura cekmis): references/talking-head.md
2. **Seslendirme + metin**: voice-sync ile kelime senkron kurgu
3. **Urun/brief** (gorsel+metin): references/motion-ad.md

## Asamalar (her asamada sadece o skill acilir)

| # | Asama | Skill/arac | Cikti |
|---|-------|-----------|-------|
| 1 | Intake: sure, format, marka, hedef | motion-director | plan ozeti (tek satir skill listesi) |
| 2 | Transkript + kelime zamanlari | voice-sync / whisper | transcript.json |
| 3 | Hook + senaryo duzeni | haqiqat-content-system (marka varsa) | storyboard <=30 satir |
| 4 | Gorsel: kesim, b-roll, mockup, split-screen | hyperframes / gsap | sahne dosyalari |
| 5 | Kurgu: ritim, gecis, SFX noktalari | ffmpeg-essentials | kaba kurgu |
| 6 | Kinetik altyazi (kelime senkron) | captions-subtitles / remotion-captions | altyazili kurgu |
| 7 | Ses: muzik ducking, SFX, -14 LUFS | audio-mixing | miks |
| 8 | Kapak (3:4 guvenli alan) | cover kurallari (marka varsa) | cover.png |
| 9 | QA rubric (references/qa.md) | realistic (kor) | puan + en buyuk 3 kusur |
| 10 | Teslim: master crf17-18, commit, link | AGENTS cikti kurali | output/*.mp4 |

Alt ajan varsa asamalar 2-8 paralel/ardisik alt ajanlara bolunur;
yoksa ayni sira tek ajanda calisir. Asama atlanmaz, cikti
dogrulanmadan sonrakine gecilmez.

## Kurallar

- 9:16 1080x1920, 30 fps (Aura baska demedikce), tek master,
  onizleme kopyasi yok, render bitince hemen commit + indirme linki.
- Aura'nin sesi varsa o kullanilir; yoksa gemini-tts (anahtar hazirsa).
- Altyazi dili videonun dili; Ozbekce icerikte Ozbekce altyazi.
- Ilk 2 saniye hook: dev kelime / soru / sonuc karesi.
- Eski varyantlar silinmez.
- QA < esik ise en buyuk 3 kusur duzeltilip tek tekrar; dongu yok.
