# Handover — Kamolon Choyi (mevsim çayları 3B serisi, ilk bölüm)

Son güncelleme: 2026-12-31 · Durum: Gate 2 v2 tamam (63/63), Aura onayı bekliyor (tam render başlatılmadı)

## Durum
- Gate 2 v2 **resmi `colab` CLI (`colab-operator`)** ile Tesla T4 GPU'da
  tamamlandı ve VM kapatıldı (`colab stop`, aktif oturum yok):
  - **63/63 geçerli kare**, `issues: []`, `OPTIX`, `48` sample, adaptive `0.03`, sonsuz netlik.
  - Süre: ort. **13.33 sn/kare** (`8.96–20.48 sn`), PNG ort. `2.18 MB` (`125`’lik tar ~`260 MB`),
    1000 kare tek T4 tahmini **~3.7 saat**.
  - `motion2s_s8_test.mp4` (`2.3 MB`) ve `gate2_flicker_strip.png` (`1.1 MB`) üretildi.
  - Review dosyaları: `projects/kamolon-choyi/gate2-v2-review/`.
- Contact sheet incelendi: 360° kubbe, 14 farklı kamera/lens (`38–82 mm`: alçak geniş,
  sağ/sol taşma, 71° üstten, 82/76mm makro, 52° üst-açı, 6° eğik, 60° orbit),
  farklı giriş animasyonları, arka/ön/split tipografi, mat portakal ve 5 gür nane
  başarılı. Küçük isteğe bağlı rötuş notları:
  - `ch3` (`f302`): `3g` üst kenardan hafif kesiliyor (`off_y` küçültülebilir).
  - `ch4c` (`f482`): jigger `45ml`'nin `4` harfi üstüne geliyor.
  - `ch4d` (`f536`): küçük etiket nanenin üstüne biniyor.
  - `ch5` (`f598`): sol-alt split rozetin krem yazısı açık zeminde soluk.
  - `flicker` diff (`4.49`): 60° orbit + paralaks hareketinden kaynaklı (sabit arka plan değil).
- Kaggle kuyruğu terk edildi (2026-12-31): render yolu sadece Colab.
- Eski sürümler arşiv: v1 `output/kamolon-choyi-claude.mp4`,
  v2 Three.js `output/kamolon-choyi-claude-v2.mp4`.

## Kararlar
- GPU render: `colab` CLI (`colab-operator`) ile otomatik; ilk OAuth tamamlandı
  (token sadece VM keyring'inde, `600` izin). Her iş bitiminde MUTLAKA `colab stop`.
  Drive mount yok; yerel disk checkpoint + `[SKIP]` resume.
- Gate 2 v2 onayı olmadan tam 1000 karelik render başlatılmaz.
- Tam render onaylanırsa: 1000 kare, 25 fps, master crf 17-18 (`output/kamolon-choyi-cycles.mp4`),
  önizleme kopyası yok; seslendirme Aura'nın kaydı (37.8 sn, 1.00×), SFX + ducked müzik, -14 LUFS,
  512px logo aynen + `OSH BIRLASHTIRADI`.
- Ücretsiz araç şartı; uydurma yazı/logo yok.

## Sıradaki adım
1. Aura Gate 2 v2 onayı (olduğu gibi onay veya yukarıdaki 4 küçük tipografi rötuşu).
2. Onaylanırsa 1000 karelik tam render notebook'u hazırlanıp `colab` CLI ile çalıştırılır.
3. Kareler inince montaj: seslendirme + SFX + müzik (-14 LUFS), master commit, handover güncelle.

## Açık sorunlar / bekleyenler
- Final miksinde ses seviyesi -14 LUFS'a getirilecek.
- 1000 kare (~3.7 saat) için kopma olursa checkpoint + `[SKIP]` resume ile devam.

## Varlıklar
- Reçete + stil: `README.md`; storyboard: `STORYBOARD.md`; plan: `plan.md`.
- Gate 2 v2 notebook: `colab_gate2_render.ipynb`.
- Sahne/doku/inceleme: `blender/kamolon_cycles_scene.py`, `blender/kamolon_textures.py`,
  `blender/make_gate2_review.py`.
- Ses/logo/çaydanlık referansı repoda `.b64` + `ASSETS.md` çözme.

## Colab plugini (2026-12-31)
- Resmi google-colab-cli plugini sisteme eklendi: bootstrap her yeni
  sohbette colab-operator skilli + colab CLI kurar (agy varsa plugin).
  Ajan render notebook'unu kendisi başlatır/izler/indirir, bitince
  colab stop. İlk OAuth onayını Aura bir kez verir; token repo/sohbete
  yazılmaz. Onay yoksa yedek: Aura elle T4 + Run all.
