# Plan (PRD-lite) — Kamolon Choyi (Blender Cycles + Kaggle GPU)

> Aura'nın 7 şartıyla güncellendi ve onaylandı (2026-12-30). Kapılı üretim: tek kare → 14 kare + 2 sn hareket testi → tam render.

## Hedef
- **Çıktı (ayrı dosya):** `output/kamolon-choyi-cycles.mp4` (`output/kamolon-choyi.mp4` üzerine yazılmaz) — 9:16, 1080×1920, 25 fps, 40.00 sn (1000 kare), H.264 master `crf 17-18`, `preset slow`, önizleme yok.
- **Stil & Başarı ölçütü:** Scroll akan sinematik 3B web dili + fotogerçekçi Blender Cycles OPTIX PBR (şeffaf borosilikat cam, altın kapak/kulp, kristal topuz, yükselen kehribar sıvı, 3B dilimler/nane/buhar/alev). Boş çaydanlıktan dolu çaya tek akış; arka plan sahneyle değişir, arkada dev tipografi ve ölçüler (`50g`, `3g`, `30ml`, `45ml`, `5g`), sürekli kamera orbit+push-in.

## Girdiler (repodan `.b64` çözülür)
- `projects/kamolon-choyi/seslendirme.mp3.b64` — 37.8 sn, 1.00× hız, kesme/hızlandırma yok.
- `projects/kamolon-choyi/referans-caydanlik.jpg.b64` — model/malzeme referansı.
- `projects/kamolon-choyi/logo.jpg.b64` — 512px net logo; finalde büyütüp bulanıklaştırmadan küçük ve keskin kullanılır, yeniden çizilmez.

## Sahneler / görevler (40.00 sn · 25 fps · 1000 kare · silencedetect cümle senkronu)
| # | Sahne / görev | Arka plan · Dev tipografi | Süre (kare) | Konuşma başlangıcı |
|---|---|---|---|---|
| 0 | Açılış (BOŞ çaydanlık) | Krem `#F4EDE1` · `KAMOLON CHOYI` | 0.00–4.24s (1–106) | 0.65s |
| 1 | Steam ısıtma | Bordo `#4B1622` · `ISITMA` | 4.24–7.40s (107–185) | 4.50s |
| 2 | 50g Portakal (4 dilim düşer) | Kum `#E6D7C3` · `50g` | 7.40–10.28s (186–257) | 7.79s |
| 3 | 3g Nane + tokmak 2× ezer | Zümrüt `#173529` · `3g` | 10.28–13.50s (258–338) | 10.64s |
| 4a | Jigger: 30ml limon | Kehribar `#B87A2B` · `30ml` | 13.50–15.97s (339–399) | 13.86s |
| 4b | Jigger: 30ml şeker şurubu | Karamel `#9E6324` · `30ml` | 15.97–18.12s (400–453) | 16.24s |
| 4c | Jigger: 45ml portakal şurubu | Yanık turuncu `#A84E1D` · `45ml` | 18.12–20.34s (454–508) | 18.47s |
| 4d | Jigger: 30ml çilek püresi | Yakut `#6E1D2A` · `30ml` | 20.34–22.48s (509–562) | 20.67s |
| 5 | Kaşık girdap | Fildişi `#EBDDC9` · `TA'M` | 22.48–25.33s (563–633) | 22.80s |
| 6 | 5g Earl Grey serpilir | Koyu çam `#1B362A` · `5g` | 25.33–27.84s (634–696) | 25.74s |
| 7 | Kaynar su dolar, buhar artar | Vişne `#521822` · `QAYNOQ` | 27.84–29.66s (697–742) | 28.22s |
| 8 | Steam + kehribar renk | Konyak `#B66D24` · `BUG'` | 29.66–32.50s (743–813) | 30.04s |
| 9 | Mumlu altlık + Final logo | Gece `#180F0A` · `KAMOLON` → 512px logo + `OSH BIRLASHTIRADI` | 32.50–40.00s (814–1000) | 32.86s / 35.22s |

> Not: Aura'nın mesajındaki 20.4 / 22.5 / 25.4 / 27.9 sn kaymalarına karşı `silencedetect` gerçek `seslendirme.mp3` cümle başlangıçlarını gösterdi (`qulupnay` 20.67s, `qoshiq` 22.80s, `Earl Grey` 25.74s, `qaynoq suv` 28.22s, `bug'` 30.04s, `final` 32.86s). 1:1 ses-görüntü senkronu için sahneler gerçek cümlelere kilitlendi; ilk test karesi raporunda Aura'ya not düşülür.

## Kapılı Üretim Akışı
1. **Kapı 1 (Bu tur):** Sahne 8 ortası (`f=778`) tek kare `1080×1920`, 8-bit PNG, final Cycles OPTIX ayarlarıyla Kaggle GPU render → görsel + kare süresi + PNG boyutu raporlanır → **DUR, onay bekle.**
2. **Kapı 2 (Onay sonrası):** 14 test karesi (dev tipografi + kamera açısı + Neon sürümüne göre PBR farkı görünür) + contact-sheet + final ayarlarla 2 sn hareket testi (denoiser titremesi kontrolü) → **DUR, onay bekle.**
3. **Kapı 3 (Onay sonrası):** 1000 kare seri render (8-bit PNG; boyut büyükse 125'lik `.tar` paketleri), ses miksi (-14.0 LUFS, SFX önde, müzik duck'lı), montaj + net küçük 512px logo, `output/kamolon-choyi-cycles.mp4` commit + GitHub linki, tek QA + `handover.md`.

## Kabul kriteri
- [ ] Çaydanlık boş başlar, malzemeler sırayla eklenir, sıvı seviyesi her adımda yükselir
- [ ] Her eylem hareketli, gerçek Cycles cam/sıvı PBR (Neon sürümünden net kalite farkı)
- [ ] Dev tipografi + kamera orbit/push-in test karelerinde görünür; uydurma yazı/logo yok
- [ ] 512px logo küçük ve net, büyütülmez/yeniden çizilmez
- [ ] Seslendirme 37.8 sn 1.00× senkron; SFX önde, müzik duck'lı, miks -14.0 LUFS
- [ ] 8-bit PNG kareler; tek master `crf 17-18` (`output/kamolon-choyi-cycles.mp4`), önce commit, sonra tek QA

## Risk / kota notu
- **Kaggle 2× T4 (30 saat/hafta kota):** Cycles `OPTIX` + OIDN GPU denoiser (`64` sample, adaptive `0.02`, hedef ~7–10 sn/kare). `.tar` paketleri boyuta göre 125 veya 250 karelik tutulur.
