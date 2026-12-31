# Handover — Kamolon Choyi (mevsim çayları 3B serisi, ilk bölüm)

Son güncelleme: 2026-12-31 · Durum: Gate 2 v2 hazır, Aura onayı bekliyor (tam render durduruldu)

## Durum
- Gate 2 v1 (63 kare, Colab T4, ort. 11.7 sn/kare) incelendi: modelleme,
  buhar ve tipografi iyiydi fakat çaydanlık hep merkezde, kamera açıları/girişler
  birbirine benzerdi; ayrıca portakal biraz parlak ve nane az görünürdü.
- Tam render (1000 kare) Aura kararıyla **durduruldu**. Sahne ve dokular
  referans stile göre revize edildi (`kamolon_cycles_scene.py`, `kamolon_textures.py`):
  - **360° kesintisiz stüdyo kubbesi:** üstten, alçak açı ve geniş orbitte kenar/ek yok.
  - **14 farklı kamera/lens (`38–82 mm`, sonsuz netlik / DOF kapalı):** alçak geniş,
    sağ taşma (`ch1`), 71° üstten (`ch2`), 82mm/76mm makro taşma (`ch3`, `ch4d`),
    sol taşma (`ch4a`), alçak yukarı (`ch4b`), 52° üst-açı (`ch5`), yan-3/4 (`ch6`),
    6° eğik (`ch7`), 60° orbit (`ch8`), mumlu alçak (`ch9a`), geniş final (`ch9b`).
  - **Farklı giriş animasyonları (`PropsRig` bağlı):** büyüme-pop, sağ/sol kayma,
    düşüp sekme, dönerek gelme, karşı dönüş, yükselme (mumlu altlık).
  - **Çok katmanlı tipografi derinliği:** 5 bölüm arka, 5 bölüm ön (`Is Camera Ray`
    gölgesiz), 3 bölüm çift/split (`ch3`, `ch5`, `ch8` paralaks) + 16 Playfair plakası.
  - **Malzeme düzeltmesi:** portakal roughness `0.50–0.86` / spec `0.07–0.08` (mat);
    5 gür zümrüt nane dalı ön cam duvarında belirgin.
- Doğrulama: `dry_build` tüm geometrik/kadraj testleri geçti (`front_or_split=8`),
  4 açılık hızlı 2×2 görsel kontrolde netlik, krem pozlama ve split yerleşim doğrulandı.
- Gate 2 v2 notebook güncellendi ve push'landı:
  `projects/kamolon-choyi/colab_gate2_render.ipynb` (çıktı `/content/gate2_v2/`,
  Drive mount yok, eski `gate2` kareleri karışmaz).
- Kaggle kuyruğu terk edildi (Aura kararı, 2026-12-31): render yolu sadece Colab.
- Eski sürümler arşiv: v1 `output/kamolon-choyi-claude.mp4`,
  v2 Three.js `output/kamolon-choyi-claude-v2.mp4`.

## Kararlar
- GPU render: sadece Google Colab notebook; Drive mount yok, yerel disk
  kare kare checkpoint + `[SKIP]` resume + sonda tar/contact sheet/mp4 indirme.
- Gate 2 v2 onayı olmadan tam 1000 karelik render başlatılmaz.
- Tam render onaylanırsa: 1000 kare, 25 fps, master crf 17-18 (`output/kamolon-choyi-cycles.mp4`),
  önizleme kopyası yok; seslendirme Aura'nın kaydı (37.8 sn, 1.00×), SFX + ducked müzik, -14 LUFS,
  512px logo aynen + `OSH BIRLASHTIRADI`.
- Ücretsiz araç şartı; uydurma yazı/logo yok.

## Sıradaki adım
1. Aura Gate 2 v2 notebook'unu Colab T4'te çalıştırır (~12 dk), contact sheet + 2 sn mp4 incelenir.
2. Gate 2 v2 onaylanırsa 1000 karelik tam render Colab notebook'u hazırlanıp push'lanır.
3. Kareler inince montaj: seslendirme + SFX + müzik (-14 LUFS), master commit, handover güncelle.

## Açık sorunlar / bekleyenler
- Final miksinde ses seviyesi -14 LUFS'a getirilecek.
- Colab oturumu koparsa sekme kapatmadan resume ile devam.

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
