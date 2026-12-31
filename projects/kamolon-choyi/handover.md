# Handover — Kamolon Choyi (mevsim çayları 3B serisi, ilk bölüm)

Son güncelleme: 2026-12-31 · Durum: Fotogerçekçi mod v4 — Adım 1 (CC0 kütüphane) ve Adım 2 (Hunyuan3D 2.0 shape-only + Blender temizlik + Clay silüet kapısı, `clay-v4/`) tamamlandı, Colab VM kapatıldı (`0` aktif oturum), **Aura clay silüet onayı bekliyor** (Adım 3 materyal/lookdev/hero/tam render başlatılmadı)

## Durum
- **Fotogerçekçi v4 — Adım 1: CC0 Asset Kütüphanesi (2026-12-31):**
  - Komut: `python3 .agents/skills/blender-photoreal-product/scripts/fetch_cc0_assets.py --dest assets/cc0 --res 2k`
  - Çıktı: **`assets/cc0/` (`154` dosya, `260 MB` / `249M` disk; git dışı)**, manifest: `assets/cc0/manifest.json`.
  - Kaynak / Lisans: **Poly Haven (`https://polyhaven.com`) — CC0 (`https://polyhaven.com/license`)**, ticari kullanım serbest.
  - Doğrulanan temel assetler: `comfy_cafe_2k.hdr`, `kitchen_wood/`, `american_walnut_veneer/`, `wine_bottles_01/`, `tea_set_01/`.
- **Kalite Hedef Referansları (`projects/kamolon-choyi/referans/`, 7 dosya çözüldü, git dışı):**
  - `01-buhar-isitma` … `07-final-buhar` (ilham seviyesi; kompozisyon birebir kopyalanmaz). **Hero kare hedefi: `04-jigger-kirmizi`.**
- **Fotogerçekçi v4 — Adım 2: Hunyuan3D 2.0 Shape-Only Baz Mesh + Blender Clay Kapısı (2026-12-31):**
  - Girdi: `referans-caydanlik.jpg` (SHA256 `36749747...622f`; 3. parti siteye yüklenmedi, sadece Colab VM'de çalıştırıldı).
  - Model / Lisans: **`tencent/Hunyuan3D-2` (`hunyuan3d-dit-v2-0`, shape-only, Paint/doku aşaması yok)** — **Tencent Hunyuan 3D 2.0 Community License** (Özbekistan'da ticari kullanım izinli; <1M MAU).
  - Colab T4 (`hy3d-teapot`): 3 aday (`s42_ref`, `s1024_ref`, `s7777_ref`; `steps=50`, `octree=380`, `FlashVDM`). Seçilen: **`s7777_ref`** (`76.3 sn`, `366,683`v, `733,380`f, `13 MB`, emzik/kulp hizası ~180° simetrik, açık kulp halkası). **`colab stop -s hy3d-teapot` doğrulandı (`No active sessions found on server.`).**
  - Blender 4.2.22 LTS temizlik (`blender/clean_teapot_clay.py`):
    - Voxel Remesh (`0.00075 m`, `euler=0`, `0` non-manifold, `1` parça) → Decimate (`~40k`) → `MildSmooth`.
    - Boyutlar: **`0.1813 × 0.1245 × 0.1437 m`** (gövde çapı `~12.4 cm`, boyun `~7.2 cm`).
    - Parça ayrımı (`Kamolon_Teapot`): `Teapot_Body` (açık ağız + düz `bisect_plane` açık emzik + **`2.8 mm` Solidify iç duvar**, `60,470`v, `0` non-manifold, `0` boundary), `Teapot_Handle` (katı halka kulp `+X`, `4,243`v, `0` non-manifold, `0` boundary), `Teapot_Lid` (`z=0.108 m` düz alt + `4.5 mm` iç oturtma dudağı, `6,760`v, `EdgeSplit` keskin faset).
  - Çıktılar: `models/kamolon_teapot_clean.blend`, `models/kamolon_teapot_clean.glb`, `models/hunyuan3d/teapot_raw_s7777_ref.glb`, `models/hunyuan3d/hy3d_metrics.json`, `clay-v4/clay_vs_ref.png`, `clay-v4/clay_multiview.png`, `clay-v4/teapot_mesh_audit.json`.
  - **Dürüst Clay Silüet Notları (Aura'ya bildirildi):**
    - Güçlü: geniş gövde, kısa geniş boyun, kalın kısa açık emzik solda, açık halka kulp sağda (180°), kapak ayrımı + iç oturtma dudağı + `2.8 mm` iç duvar net.
    - Küçük farklar: omuz ortasında çay çizgisinden gelen hafif yatay kıvrım/iz; topuz kesimli kristal faset yerine yuvarlak (Adım 3'te istenirse kesimli kristal topuz eklenebilir); emzik ağzı kenarı ve kulp-boyun birleşiminde mikro voxel çentikleri; boyun fotoğraftan ~4–5 mm daha uzun, kulp orta kavis biraz daha ince.
- **Önceki Varyantlar (silinmedi, karşılaştırma için korunuyor):**
  - Gate 2 v3 (`59d14e5`, `gate2-v3-review/`): `63/63` kare (`22.86 sn/kare` kararlı), **fotogerçekçi modda reddedildi/arşivlendi**.
  - Gate 1 v3 (`cb8e32f`, `gate1-pour-v3/`): tek şurup dökme testi.
  - Gate 2 v2 (`671a753`, `gate2-v2-review/`): reddedildi.
  - Eski videolar: v1 `output/kamolon-choyi-claude.mp4`, v2 Three.js `output/kamolon-choyi-claude-v2.mp4`.
- Kaggle kuyruğu terk edildi (2026-12-31): render yolu sadece Colab.

## Kararlar
- **Fotogerçekçi mod (`AGENTS.md` + `blender-photoreal-product`):** normal motion kuralları bu işi ezemez; dev tipografi/ölçü yazısı/düz fon/sert ufuk YASAK; ücretli servis/asset yok; referans fotoğraflar 3. parti siteye yüklenmez.
- GPU render: `colab` CLI (`colab-operator`); her iş bitiminde MUTLAKA `colab stop`. Drive mount yok.
- **Onay kapısı:** `clay-v4/clay_vs_ref.png` Aura tarafından onaylanmadan Adım 3 (kit cam/sıvı/yoğuşma + CC0 PBR tezgah + `comfy_cafe` HDRI + çilek püresi hero `1080×1920`, `192–256` sample, `realistic` kör inceleme `>=16/20`) veya bölüm/Gate/tam render başlatılmaz.
- Ücretsiz araç şartı; uydurma yazı/logo yok.

## Sıradaki adım
1. Aura **`clay-v4/clay_vs_ref.png`** clay silüet onayı (veya farklı seed / topuz·omuz rötuş talebi).
2. Onaylanırsa **Adım 3:** `kamolon_teapot_clean.blend` üzerine kit cam/sıvı/yoğuşma/altın/kristal materyalleri + `assets/cc0` PBR tezgah, `comfy_cafe_2k.hdr`, şişe/set modelleri + softbox/backlit buhar rigi ile `04-jigger-kirmizi` hedefli çilek püresi pour hero karesi (`1080×1920`, `192–256` sample, Colab T4) → `realistic` kör inceleme (`>=16/20` olmadan onay isteme) → en büyük 3 kusur düzelt → aynı kamera tekrar render → Aura onayı.

## Açık sorunlar / bekleyenler
- Adım 3'te kristal topuzun fasetli cam geometriyle değiştirilip değiştirilmeyeceği ve hafif omuz izinin yumuşatılması Aura kararına bağlı.
- Final miksinde ses seviyesi -14 LUFS'a getirilecek.

## Varlıklar
- Reçete + stil: `README.md`; storyboard: `STORYBOARD.md`; plan: `plan.md`; kalite hedefleri: `referans/README.md`.
- Fotogerçekçi v4 modeller/clay: `models/kamolon_teapot_clean.blend`, `models/hunyuan3d/teapot_raw_s7777_ref.glb`, `clay-v4/`.
- Eski Gate/sahne: `gate2-v3-review/`, `gate1-pour-v3/`, `blender/kamolon_cycles_scene_v3.py`, `blender/hero_photoreal_test.py`.
- CC0 kütüphane: `assets/cc0/` (`manifest.json`, git dışı, Poly Haven CC0).
- Ses/logo/çaydanlık referansı repoda `.b64` + `ASSETS.md` çözme.

## Colab plugini (2026-12-31)
- Resmi google-colab-cli plugini sisteme eklendi: bootstrap her yeni
  sohbette colab-operator skilli + colab CLI kurar (agy varsa plugin).
  Ajan render notebook'unu kendisi başlatır/izler/indirir, bitince
  colab stop. İlk OAuth onayını Aura bir kez verir; token repo/sohbete
  yazılmaz. Onay yoksa yedek: Aura elle T4 + Run all.
