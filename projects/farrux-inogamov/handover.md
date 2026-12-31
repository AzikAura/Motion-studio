# Handover — Farrux Inogamov tanıtım videosu

Son güncelleme: 2026-12-31 · Durum: `output/farrux-factory.mp4` teslim edildi (Reels Factory testi tamamlandı)

## Durum
- **Yeni master (Reels Factory):** `output/farrux-factory.mp4` (1080×1920, 30 fps, 49.20 sn, 1476 kare, H.264 `yuv420p` crf 17 `preset slow`, AAC 48 kHz 256k, 19.27 MB, `-14.10 LUFS`, `-1.11 dBTP`).
- **Eski versiyon (korundu):** `output/farrux-inogamov-reels.mp4` (silinmedi, değiştirilmedi, 17 MB, 49.41 sn).
- **Kapak:** `projects/farrux-inogamov/factory/cover.png` (3:4 Instagram güvenli alan içi).
- **Altyazı & transkript:** `projects/farrux-inogamov/factory/transcript.json` + `captions.srt` (resmi `README.md` metni, 82 kelime, 27 grup, `sync/words.json` ile zorunlu hizalama).
- **Factory QA Rubric:** **18/20** (geçme >=16/20, sıfır otomatik fail; `blackdetect`/`silencedetect`/`freezedetect` temiz). Tek render yapıldı.

## Kararlar & Eski/Yeni Farkı
- **Kamolon Osh logosu (kritik düzeltme):** Eskideki beyaz kare kutu (`#s7-plaque`) kaldırıldı; `logo.jpg` → 1024×1024 gerçek parlaklık-alfa şeffaf `factory/assets/logo-transparent.png` olarak sıcak şampanya-fildişi üst panele doğrudan yerleştirildi. Renk/şekil korunarak yeniden çizim yapılmadı.
- **Portre kuralı:** Sadece `portre.jpg.b64`'ten çözülen `portre.jpg` (1350×1800) kullanıldı; yüz/kıyafet aynen korundu (sadece kenar siyah şeritleri ve alt-sağ küçük parmak ucu kırpıldı → `factory/assets/portre-clean.jpg`). `farrux-original.jpg` / `farrux-cutout.png` kullanılmadı.
- **Görsel dil:** Split-screen kurgu, `20+` hızlı sayaç, Samarqand/Toshkent diptych, parlatılmış `s5`/`s6a`/`s6b`/`s6c`/`s8` B-roll (eskideki karanlık `s6a` ve `s6c` kareleri giderildi), kelime kelime altın vurgulu kinetik altyazı çubuğu (yüzü kapatmaz, S9'da gizli).
- **Markalar:** `Anantara`, `Hilton`, `Wyndham`, `ABN-NB GROUP` tamamen tipografik; uydurma logo yok.
- **Ses:** `seslendirme.mp3` hız/perde değişmeden korundu; saf Python stdlib editorial müzik (Dm9–Bbmaj7–Fmaj7–Csus4) + FFmpeg sidechain ducking + 20 senkron SFX + iki geçişli `loudnorm` (`-14.10 LUFS`, `-1.11 dBTP`).

## Bilinen küçük kusurlar (QA notu)
1. Altyazı aktif kelime geçişinde `±40 ms` aralıkta iki bitişik kelime kısa süre birlikte altın vurgulanabiliyor (yazım %100 doğru).
2. `portre.jpg` orijinal açık fonu koyu obsidian üzerinde hafif yüksek kontrastlı (portreyi değiştirmeme kuralı gereği korundu).
3. Headless VM ortamında ses kulakla dinlenemedi (objektif `loudnorm`/`volumedetect` doğrulandı).

## Sıradaki adım
- Aura `output/farrux-factory.mp4` dosyasını indirip kulakla ses dengesini ve tempoyu kontrol eder; onay sonrası yayınlanır.

## Varlıklar
- Plan: `projects/farrux-inogamov/plan-factory.md`
- Factory kaynakları: `projects/farrux-inogamov/factory/` (`prep_assets.py`, `build_transcript.py`, `build_audio.py`, `build_html.py`, `render.py`, `index.html`, `transcript.json`, `captions.srt`, `cover.png`, `assets/`)
- Ham kaynaklar: `README.md`, `ASSETS.md`, `seslendirme.mp3.b64`, `portre.jpg.b64`, `logo.jpg.b64`
