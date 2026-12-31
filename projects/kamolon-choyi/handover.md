# Handover — Kamolon Choyi (mevsim çayları 3B serisi, ilk bölüm)

Son güncelleme: 2026-12-31 · Durum: Fotogerçekçi mod v4 — **Teapot v2 mikro düzeltmeleri tamamlandı**, `hero_pour_v4.py` yerel sanity doğrulaması (`360×640`, 24 sample CPU) temiz geçti, **Colab CLI GPU tahsisinde geçici engel (`T4` -> `HTTP 503`, `L4` -> kota/yetki reddi)** oluştu. Aktif Colab oturumu: **`0`**. Yedek notebook `projects/kamolon-choyi/colab_hero_v4.ipynb` hazır. **Hero kare henüz render edilmedi / kör inceleme yapılmadı / onay beklenmiyor** (önce Colab GPU'dan `hero_v1.png` alınmalı).

## Durum
- **Fotogerçekçi v4 — Teapot v2 Mikro Düzeltmeleri (2026-12-31, tamamlandı):**
  - Aura'nın clay silüet onayı sonrası 3 mikro düzeltme `blender/refine_teapot_v2.py` ile `models/hunyuan3d/teapot_raw_s7777_ref.glb` üzerinden uygulandı (eski `models/kamolon_teapot_clean.blend` ve `clay-v4/clay_vs_ref.png` korundu).
  - Çıktılar: `models/kamolon_teapot_v2.blend`, `clay-v4/clay_v2_microfix_check.png`.
  - Uygulananlar:
    1. **Fasetli kesimli kristal topuz:** `Teapot_Lid_Crystal` (`384`v, `0` non-manifold, kademeli elmas kesim + mikro bevel `0.00024 m`, `Teapot_Lid_Gold` altın kaide üzerinde).
    2. **Yumuşatılmış omuz kıvrımı:** `CORRECTIVE_SMOOTH` (`weight=0.90`, `iter=18`) + radyal düzeltme (`8,862`v ayarlandı).
    3. **İnceltilmiş, açılı kesilmiş içi boş cam emzik:** `Teapot_Spout_Glass` (`832`v, `0` non-manifold, `bevel_tilt=-0.14`, kapalı/sızdırmaz yaka).
  - Mesh ölçümü: `[0.1909, 0.1245, 0.1437] m`; `Teapot_Body` `59,060`v (`0` non-manifold), `Teapot_Handle` `4,620`v (`0` non-manifold).
- **Fotogerçekçi v4 — Adım 3 Sahne Kodu + Yerel Sanity Doğrulaması (`blender/hero_pour_v4.py`, tamamlandı):**
  - Hedef seviye: `04-jigger-kirmizi` (ilham; kompozisyon özgün). Dev tipografi/ölçü yazısı/düz fon/sert ufuk yok.
  - Yapılan düzeltmeler ve doğrulamalar (`360×640`, 24 sample CPU, `24.87 sn`):
    - Çaydanlık merkezleme (`[TEAPOT_CENTER] shift=(0.0063, 0.0, 0.0)`), gerçek `p05`/`p95` duvar profili ve `Tea_Base_Liquid` dışarı taşma assertion'ı (`z_level=0.034`, `worst_outer_margin_mm=2.71`).
    - 2 katmanlı meyve/nane (`7` dilim portakal/limon + `6` nane filizi) RB yerleşme (`[RB_VERIFY] items=13 violations=0 worst_wall_margin_mm=3.86`).
    - `220` raycast yoğuşma damlası + ince kıvrımlı backlit buhar (`Anisotropy=0.72`, `steam_density=1.35`).
    - Eksik 48 yardımcı Poly Haven dokusu temizlendi (şarap etiketi materyalleri markasız mat kâğıt bandına çevrildi, eksik `emissive`/`alpha`/`glass_nor_gl` düğümleri çözüldü, ölü HDRI yetimleri silindi) → `[TEX_AUDIT] missing=0`, `relinked=36`.
    - Koyu sıcak `kitchen_wood` tezgah (dünya ölçekli yatay UV + tint), fırçalanmış koyu çelik jigger, derin yakut çilek püresi (`Coat=1.0`, düşük SSS), uzun sol şerit key + `Top_Soft_Key` glossy kapalı (camdaki kare/elips yansıma kaldırıldı).
    - Framing: son ayar `--cam-y -0.755 --lens 64.0 --tgt-x 0.020 --tgt-z 0.128` (önceki `cam_y=-0.715` sanity: `height_pct=82.3`, sağ/sol marj için hafif geri çekildi).
  - **Yerel sanity sadece teşhis amaçlıdır (`hero-v4/local_sanity.png`, git dışı); hero onayı veya kör inceleme yerine geçmez.**
- **Blocker — Colab CLI GPU Tahsisi (2026-12-31):**
  - `colab new -s hero-v4 --gpu T4` art arda **`HTTP 503`** döndürdü (geçici kapasite yok / ilk hesap ToS uyarısı).
  - `colab new -s hero-v4 --gpu L4` **`Backend rejected accelerator 'L4'`** döndürdü (hesapta L4 kotası/yetkisi yok).
  - `colab sessions` → **`No active sessions found on server.`**
  - Kaggle yasak; yerelde CPU ile `1080×1920 / 192 sample` Cycles render yapılmadı.
  - **Yedek notebook hazır:** `projects/kamolon-choyi/colab_hero_v4.ipynb` (Drive mount yok, sadece gereken 8 CC0 asset + Zstd açma + doku üretimi + Blender 4.2.22 + `hero_pour_v4.py` FLIP `res=96`/`frame=20` + `1080×1920 / 192 sample OPTIX` + `files.download`).
- **Önceki Varyantlar (silinmedi, korunuyor):**
  - Clay v4 (`8991c72`): `models/kamolon_teapot_clean.blend`, `clay-v4/clay_vs_ref.png`, `clay-v4/clay_multiview.png` (Aura tarafından 3 mikro düzeltme ile onaylandı).
  - Gate 2 v3 (`59d14e5`, `gate2-v3-review/`): arşivlendi.
  - Gate 1 v3 (`cb8e32f`, `gate1-pour-v3/`), Gate 2 v2 (`671a753`, `gate2-v2-review/`), eski videolar `output/kamolon-choyi-claude*.mp4`.

## Kullanılan Assetler ve Lisanslar
- **Çaydanlık baz mesh:** `tencent/Hunyuan3D-2` (`hunyuan3d-dit-v2-0`, shape-only, `s7777_ref`) — **Tencent Hunyuan 3D 2.0 Community License** (`referans-caydanlik.jpg` 3. parti siteye yüklenmedi, sadece Colab VM'de çalıştırıldı).
- **Poly Haven CC0 (`https://polyhaven.com/license`, ticari kullanım serbest, `assets/cc0/` git dışı):**
  - `comfy_cafe_2k.hdr` — `https://polyhaven.com/a/comfy_cafe`
  - `kitchen_wood` — `https://polyhaven.com/a/kitchen_wood`
  - `clay_plaster` — `https://polyhaven.com/a/clay_plaster`
  - `wine_bottles_01` — `https://polyhaven.com/a/wine_bottles_01` (etiketler markasız mat kâğıt bandına çevrildi)
  - `tea_set_01` — `https://polyhaven.com/a/tea_set_01`
  - `brass_vase_01` — `https://polyhaven.com/a/brass_vase_01`
  - `ceramic_vase_01` — `https://polyhaven.com/a/ceramic_vase_01`
  - `hanging_industrial_lamp` — `https://polyhaven.com/a/hanging_industrial_lamp`
- **Prosedürel meyve/nane dokuları:** `blender/kamolon_textures.py` (`orange_flesh_*`, `orange_peel_*`, `mint_leaf_*`).

## Kararlar
- Fotogerçekçi mod (`AGENTS.md` + `blender-photoreal-product`): dev tipografi/ölçü yazısı/düz fon/sert ufuk yok, ücretli servis yok, Kaggle yok.
- Hero onay kapısı: `hero_v1.png` → `realistic` bağımsız kör inceleme (`>=16/20`, 1/3/5/7'de `0` yok, automatic fail yok) → en az 1 düzeltme turu (`hero_v2.png`, 224 sample, aynı kamera) → Aura onayı olmadan Gate/tam render başlamaz.

## Sıradaki adım
İki seçenekten biriyle `hero_v1.png` üretilecek:
1. **CLI yeniden deneme:** Bir süre sonra `colab new -s hero-v4 --gpu T4` tekrar denenip `hero_v1.png` + `realistic` kör inceleme + en az 1 onarım turu (`hero_v2.png`) yürütülür.
2. **Yedek notebook (elle):** Aura `colab_hero_v4.ipynb` dosyasını tarayıcıda açıp T4 seçer, Colab ToS uyarısı varsa onaylar, `Run all` çalıştırıp `hero_v1.png` + `hero_v1_metrics.json` indirir.

## Açık sorunlar / bekleyenler
- Colab T4 `HTTP 503` (kapasite veya ilk hesap ToS onayı) nedeniyle `hero_v1.png` henüz alınamadı; `colab_hero_v4.ipynb` ile geçici engel aşılmaya hazır.
- Final miksinde ses seviyesi `-14 LUFS` yapılacak.

## Varlıklar
- Güncel model/mikro-düzeltme: `models/kamolon_teapot_v2.blend`, `clay-v4/clay_v2_microfix_check.png`, `blender/refine_teapot_v2.py`.
- Hero sahne & notebook: `blender/hero_pour_v4.py`, `colab_hero_v4.ipynb`.
- Korunan clay v4: `models/kamolon_teapot_clean.blend`, `clay-v4/clay_vs_ref.png`, `clay-v4/clay_multiview.png`.
- Kütüphane: `assets/cc0/` (`manifest.json`, git dışı).
- Ses/logo/referanslar repoda `.b64` + `ASSETS.md` ile çözülür.
