# Handover — Kamolon Choyi (mevsim çayları 3B serisi, ilk bölüm)

Son güncelleme: 2026-12-31 · Durum: Gate 2 v3 tamamlandı (`63/63`, `gate2-v3-review/`), Colab VM kapatıldı (`0` aktif oturum), **Aura Gate 2 v3 onayı bekliyor** (1000 karelik tam render başlatılmadı)

## Durum
- **Gate 2 v3 — 14 Bölüm + 2 sn `ch8` Hareket/Flicker Testi (2026-12-31, Colab T4 `gate2-v3`):**
  - Onaylı Gate 1 v3 (`cb8e32f`) fizik/FLIP/AgX/caustics standardıyla `63/63` kare (`1080×1920`, 8-bit RGB PNG, `25 fps`) render edildi, `make_gate2_review.py` (`issues=[]`, `motion_mp4_ok=True`) doğrulandı ve **`colab stop -s gate2-v3` ile kapatıldı (`No active sessions found on server.`)**.
  - Çıktılar (`projects/kamolon-choyi/gate2-v3-review/`): `gate2_contact_sheet.png` (`2.7M`), `ch9b_with_logo.png` (`1.5M`), `motion2s_s8_test.mp4` (`2.0M`, h264 `1080×1920`, `25 fps`, `50` kare, `2.00s`), `gate2_flicker_strip.png` (`1003K`), `gate2_summary.json`.
  - Sahne/doku: `blender/kamolon_cycles_scene_v3.py`, `blender/kamolon_textures.py`, `blender/make_gate2_review.py` (`5a5ce06`).
  - **Fizik & Bake Özeti:**
    - Rigid Body (mesh collision): 4 mat portakal dilimi + 5 nane dalı, `violations=0`, `worst_wall_margin_mm=3.48`.
    - 5 izole Mantaflow FLIP domain (`leaks=0`, `empty_bands=0`): `ch4a` (`res=72`, `18,208`v, `59.1s`), `ch4b` (`res=64`, `13,844`v, `332.4s`), `ch4c` (`res=64`, `14,736`v, `337.5s`), `ch4d` (`res=64`, `15,524`v, `342.1s`), `ch7` (`res=72`, `21,894`v, `72.7s`).
  - **Render & Performans (`OPTIX` / `Tesla T4`, `64` sample, adaptive `0.025`, AgX Medium High Contrast `-0.10`, caustics refl+refr):**
    - Genel ortalama (63 kare, `f=56` ilk `192.33s` OptiX compile dahil): **`25.55 sn/kare`** → 1000 kare **`7.10 saat`**.
    - Kararlı ortalama (62 kare, `f=56` hariç; aralık `19.15–34.65s`): **`22.86 sn/kare`** → 1000 kare **`6.35 saat`** (13 bölüm ort. `24.08s` → `6.69s`; `ch8` 50 kare ort. `22.53s`).
    - PNG boyutu: ort. `2.12 MB` (`1.91–2.18 MB`), 125 karelik tahmini tar paketi `252.7 MB`.
  - **Flicker Testi (`f750..799`, 49 çift):**
    - `matte_bg_mean_luma_diff = 1.152/255`, `matte_bg_p95_luma_diff = 1.654/255` (üstteki `BUG'` önünde yükselen buhar bulutu + kamera orbit etkisi; `f776..779` şeridinde sert OIDN kaynaması yok).
    - `hero_steam_mean_luma_diff = 5.297/255`, `hero_steam_p95_luma_diff = 26.245/255` (bilinçli orbit + buhar hareketi).
  - **Tek-geçiş Görsel QA Notları (Aura'ya dürüstçe bildirildi):**
    - Güçlü yanlar: 14 bölümde farklı açılar (`46–78mm`), zengin koyu stüdyo + ceviz masa, kesintisiz FLIP dökümler, temiz cam kırılması, net 512px `KAMOLON OSH` logosu (`ch9b`).
    - Küçük tipografi/kompozisyon notları (tam render öncesi istenirse rötuşlanabilir): `ch1` (`ISITMA`) alt kenarı çaydanlık/buhar çubuğu arkasında; `ch3` (`3g`) tokmak sapıyla ortadan örtülü; `ch4a/b/d` (`30ml`) jigger kenarıyla kısmen temas/kesilme (`ch4d` sağ kenarı kesik); `ch7` (`QAYNOQ`) sağ ucu ibrik ucuna dokunuyor; `ch8` altın kapak havada eğik süzülüyor; `make_gate2_review.py` alt etiketlerinde birkaç hücre sınırı dar (`f150/222/482/848`).
- **Gate 1 v3 (ONAYLANDI, `cb8e32f`):** `projects/kamolon-choyi/gate1-pour-v3/syrup_pour_test.png` (`96` sample, `OPTIX`, `res=80`, `20,778`v, `leaks=0`, `violations=0`, `69.1%` doluluk). Aura `"Onaylıyorum"` verdi.
- **Arşiv:** Gate 2 v2 (`671a753`, `gate2-v2-review/`) reddedildi. Eski sürümler: v1 `output/kamolon-choyi-claude.mp4`, v2 Three.js `output/kamolon-choyi-claude-v2.mp4`.
- Kaggle kuyruğu terk edildi (2026-12-31): render yolu sadece Colab.

## Kararlar
- GPU render: `colab` CLI (`colab-operator`) ile otomatik; token sadece VM keyring'inde (`600`). Her iş bitiminde MUTLAKA `colab stop`. Drive mount yok; yerel disk checkpoint + `[SKIP]` resume.
- **Onay kapısı:** Gate 2 v3 (`gate2-v3-review/gate2_contact_sheet.png` + `motion2s_s8_test.mp4`) Aura tarafından açıkça onaylanmadan 1000 karelik tam render başlatılmaz.
- Tam render onaylanırsa: 1000 kare, 25 fps, master crf 17-18 (`output/kamolon-choyi-cycles.mp4`), önizleme kopyası yok; seslendirme Aura'nın kaydı (37.8 sn, 1.00×), SFX + ducked müzik, -14 LUFS, 512px logo aynen + `OSH BIRLASHTIRADI`.
- Ücretsiz araç şartı; uydurma yazı/logo yok.

## Sıradaki adım
1. Aura Gate 2 v3 onayı (`gate2-v3-review/`) — isterse yukarıdaki küçük tipografi / `ch8` kapak / `softbox` rötuşlarını önce uygula.
2. Onaylanırsa Colab T4'te 1000 kare tam render (tek `scene_baked.blend` + checkpoint/resume, tahmini ~`6.35 saat` kararlı render + ~19 dk bake) → ses/müzik montaj (-14 LUFS) → `output/kamolon-choyi-cycles.mp4` commit + GitHub indirme linki + `handover.md` güncelle.

## Açık sorunlar / bekleyenler
- Tipografi yerleşim rötuş kararı (`ch1`, `ch3`, `ch4a/b/d`, `ch7`) ve `ch8` süzülen kapak tercihi Aura onayına bağlı.
- Final miksinde ses seviyesi -14 LUFS'a getirilecek.
- `1000` karelik tam render tek `T4` ile ~`6.35 saat` sürer; oturum bölünürse `scene_baked.blend` ve batch checkpoint/resume (`[SKIP]`) kullanılmalı.

## Varlıklar
- Reçete + stil: `README.md`; storyboard: `STORYBOARD.md`; plan: `plan.md`.
- Gate 2 v3 inceleme: `gate2-v3-review/`; Gate 1 v3: `gate1-pour-v3/`.
- Sahne/doku/inceleme: `blender/kamolon_cycles_scene_v3.py`, `blender/kamolon_textures.py`, `blender/make_gate2_review.py` (eski: `kamolon_cycles_scene.py`, `kamolon_pour_test.py`).
- Ses/logo/çaydanlık referansı repoda `.b64` + `ASSETS.md` çözme.

## Colab plugini (2026-12-31)
- Resmi google-colab-cli plugini sisteme eklendi: bootstrap her yeni
  sohbette colab-operator skilli + colab CLI kurar (agy varsa plugin).
  Ajan render notebook'unu kendisi başlatır/izler/indirir, bitince
  colab stop. İlk OAuth onayını Aura bir kez verir; token repo/sohbete
  yazılmaz. Onay yoksa yedek: Aura elle T4 + Run all.
