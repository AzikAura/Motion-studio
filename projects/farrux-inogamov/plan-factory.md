# Plan (PRD-lite) — Farrux Inogamov (Reels Factory Testi)

> Kullanılan skill'ler: `motion-director, reels-factory, voice-sync, captions-subtitles, audio-mixing, gsap-timeline, ffmpeg-essentials, video-qa, realistic`

## Hedef
- **Ne üretilecek:** Farrux Inogamov 9:16 Instagram Reels tanıtım videosu — Reels Factory (seslendirme+metin) hattıyla yeni versiyon.
- **Format/süre:** 1080×1920, 30 fps, H.264 `yuv420p`, `crf 17`, `preset slow`, `-movflags +faststart`, AAC 48 kHz 256k, ~49.2 sn (seslendirme 47.568 sn + CTA tutuşu).
- **Çıktı:** `output/farrux-factory.mp4` (eski `output/farrux-inogamov-reels.mp4` korunur). Kapak: `projects/farrux-inogamov/factory/cover.png`.
- **Başarı ölçütü:** Factory QA rubric >= 16/20, sıfır otomatik fail, şeffaf Kamolon logosu (beyaz kare kutu YOK), sadece `portre.jpg`, kelime senkronlu Özbekçe altyazı, -14 LUFS ses.

## Girdiler
- Seslendirme: `projects/farrux-inogamov/seslendirme.mp3` (hız/perde değiştirilmez, 47.568 sn)
- Portre: `projects/farrux-inogamov/portre.jpg` (1350×1800, yüz/kıyafet aynen korunur; sadece kenar siyah çizgileri ve alt-sağ parmak ucu kırpılır -> `factory/assets/portre-clean.jpg`)
- Logo: `projects/farrux-inogamov/logo.jpg` (512×512 -> 1024×1024 şeffaf alfa `factory/assets/logo-transparent.png`, orijinal koyu kömür rengi ve daire form korunur)
- B-roll: `projects/farrux-inogamov/gen/` (`s3.png, s4.png, s5.png, s6a.png, s6b.png, s6c.png, s8.png`)
- Metin & senkron: `README.md` (kesin Özbekçe metin) + `sync/words.json` (88 kelime zamanı)

## Sahneler / görevler
| # | Sahne | Hareket / görsel | Süre | Skill |
|---|---|---|---|---|
| 1 | S1 Hook | Split-screen: üstte `20+` sayaç + `YILDAN ORTIQ / XALQARO TAJRIBA`, altta `portre-clean.jpg` | 0.00–2.65 | voice-sync, gsap |
| 2 | S2 Kimlik | Asimetrik split: `FARRUX INOGAMOV` + `HOSPITALITY / VIP / BATLER XIZMATI / MUTAXASSISI` | 2.65–8.45 | voice-sync, gsap |
| 3 | S3A Maldiv | Aydınlık `s3.png` + dev `MALDIV / LUXURY RESORTLAR` | 8.45–11.65 | gsap |
| 4 | S3B Markalar | Split: üstte Maldiv, altta tipografik `01 ANANTARA / 02 HILTON / 03 WYNDHAM` (logo yok) | 11.65–16.20 | gsap |
| 5 | S4 Diptych | `s4.png` `SAMARQAND «BOQIY SHAHAR»` → yatay diptych + `s8.png` `TOSHKENT ABN-NB GROUP` | 16.20–21.25 | gsap |
| 6 | S5 Banket | Parlatılmış `s5.png` + sırayla `PREZIDENTLIK BANKETLARI / QIROLLIK OILALARI / VIP` | 21.25–26.60 | gsap |
| 7 | S6A Noldan | Parlatılmış `s6a.png` + `RESTORAN VA MEHMONXONALARNI / NOLDAN ISHGA TUSHIRISH` | 26.60–29.45 | gsap |
| 8 | S6B Yetkinlik | Split: üstte `s6b.png`, altta 4 kart (`TRENING / REKRUTING / SIFAT NAZORATI / MENEJMENT`) | 29.45–34.70 | gsap |
| 9 | S6C AI | Parlatılmış `s6c.png` + HUD çizgiler + dev `AI YECHIMLARI` | 34.70–36.40 | gsap |
| 10 | S7 Kamolon | Şampanya-fildişi üst panelde şeffaf `logo-transparent.png` (kutu YOK!) + obsidian alt panel | 36.40–40.75 | reels-factory |
| 11 | S8 Vizyon | Altın saat `s8.png` + `MAQSAD / O'ZBEKISTON / YANGI BOSQICHGA OLIB CHIQISH` | 40.75–45.45 | gsap |
| 12 | S9 CTA | Çerçeveli `portre-clean.jpg` + `HAMKORLIK UCHUN / Farrux Inogamov / DIRECT'GA YOZING →` | 45.45–49.20 | voice-sync |

*(Paralel: ses sentezi/miks + görsel hazırlığı bağımsız; HTML/render/QA sıralı.)*

## Kabul kriteri
- [x] Eski `output/farrux-inogamov-reels.mp4` silinmez/değiştirilmez
- [ ] Sadece `portre.jpg` kullanılır, yüz ve kıyafet aynen korunur
- [ ] KAMOLON OSH logosu şeffaf/temiz, beyaz kare kutu yok, şekil/renk korunur
- [ ] Marka isimleri tipografik, uydurma logo yok
- [ ] Kelime senkronlu Özbekçe altyazı (yüzü kapatmaz, güvenli alan içi, yazım hatasız)
- [ ] Seslendirme hızı değişmez, müzik ducking + SFX, -14 LUFS (±0.5), TP <= -1.0 dBTP
- [ ] Siyah kare yok (`blackdetect`), tek master `crf 17-18`, <95 MB
- [ ] Factory QA >= 16/20, gerekirse en büyük 3 kusur düzeltilip tek tekrar

## Risk / kota notu
- VM'de `numpy`/`scipy` yok → ses sentezi saf Python stdlib + FFmpeg sidechain/loudnorm ile yapılır.
- Ağır adım: 1476 kare render → 4 paralel Playwright Chromium worker + lossless ara MKV + tek master encode.
