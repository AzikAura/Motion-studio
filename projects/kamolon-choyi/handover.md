# Handover — Kamolon Choyi (mevsim çayları 3B serisi, ilk bölüm)

Son güncelleme: 2026-12-31 · Durum: Gate 2 v2 reddedildi; v3 fizik/FLIP şurup dökme tek test karesi hazır (`gate1-pour-v3/`), Aura onayı bekliyor (tam render başlatılmadı)

## Durum
- **Gate 1 v3 — Şurup Dökme Tek Test Karesi (2026-12-31, Colab T4):**
  - Önceki oturum ortam sıfırlaması sırasında kapandığından yeni T4 oturumu (`pour-test-v3`) açıldı, render tamamlandı ve **hemen kapatıldı (`colab stop`, aktif oturum yok)**.
  - Çıktı: `projects/kamolon-choyi/gate1-pour-v3/syrup_pour_test.png` (`1080×1920`, 8-bit RGB PNG, `2.14 MB`) + `pour_metrics.json`.
  - Sahne betiği: `projects/kamolon-choyi/blender/kamolon_pour_test.py` (`724da41`, `db85ab0` üzerinde koştu).
  - **Fizik & Render Doğrulaması:**
    - `OPTIX` / `Tesla T4`, `96` sample (adaptive `0.02`), `AgX` (`AgX - Medium High Contrast`, exposure `-0.1`), `caustics_reflective=true`, `caustics_refractive=true`.
    - Rigid Body (mesh collision, 9 nesne): `violations=0`, `worst_wall_margin_mm=2.95`, `z=[0.0085, 0.0493]`, settle `13.69 sn`.
    - Mantaflow FLIP (`res=80`, `mesh_scale=2` -> 160 eşdeğer): kare `16`, `20,778` vertex, `empty_bands=0`, `leaks_outside_glass=0`, bake `766.6 sn` (`12.8 dk`), Cycles render `223.5 sn` (`3.7 dk`).
    - Kadraj: `68 mm`, `f/9.0`, `u=[0.02, 1.01]`, `v=[0.16, 0.85]`, dikey doluluk **`69.1%`**.
  - Görsel QA notları (büyük hata yok; Aura onayına sunuldu):
    - Kesintisiz yakut şurup akışı jigger ağzından doğrudan çaydanlık içine akıyor; siyah kenar artefaktı yok.
    - Tüm portakal dilimleri (4) ve nane dalları (5) cam içinde; dışarı taşma yok.
    - Kalın cam, iç yoğuşma damlacıkları, altın kulp/kapak, kristal topuz, yumuşak arka ışıklı buhar ve ceviz masa dokusu okunuyor.
    - İsteğe bağlı rötuş fikirleri (Aura isterse): masa sağ tarafındaki parlaklık biraz daha koyulaştırılabilir; ön camdaki dikdörtgen softbox yansımaları biraz yumuşatılabilir.
- **Arşiv:** Gate 2 v2 (`671a753`, `projects/kamolon-choyi/gate2-v2-review/`) Aura tarafından reddedildi (fizik yok, taşan malzemeler, zayıf ışık). Eski sürümler: v1 `output/kamolon-choyi-claude.mp4`, v2 Three.js `output/kamolon-choyi-claude-v2.mp4`.
- Kaggle kuyruğu terk edildi (2026-12-31): render yolu sadece Colab.

## Kararlar
- GPU render: `colab` CLI (`colab-operator`) ile otomatik; ilk OAuth tamamlandı (token sadece VM keyring'inde, `600` izin). Her iş bitiminde MUTLAKA `colab stop`. Drive mount yok; yerel disk checkpoint + `[SKIP]` resume.
- **Onay kapısı:** Tek şurup dökme karesi (`gate1-pour-v3/syrup_pour_test.png`) onaylanmadan 14 bölüm / Gate 2 v3 veya tam 1000 karelik render başlatılmaz.
- Tam render onaylanırsa: 1000 kare, 25 fps, master crf 17-18 (`output/kamolon-choyi-cycles.mp4`), önizleme kopyası yok; seslendirme Aura'nın kaydı (37.8 sn, 1.00×), SFX + ducked müzik, -14 LUFS, 512px logo aynen + `OSH BIRLASHTIRADI`.
- Ücretsiz araç şartı; uydurma yazı/logo yok.

## Sıradaki adım
1. Aura `gate1-pour-v3/syrup_pour_test.png` onayı (veya masa/softbox rötuşu talebi).
2. Onaylanırsa aynı fizik/FLIP/AgX/caustics standardıyla 14 bölüm kameraları + Gate 2 v3 contact sheet.
3. Gate 2 v3 onayından sonra tam 1000 kare render -> ses/müzik montaj (-14 LUFS) -> master commit + handover güncelle.

## Açık sorunlar / bekleyenler
- Final miksinde ses seviyesi -14 LUFS'a getirilecek.
- Colab 2-vCPU hostunda `res=80` 18 karelik Mantaflow bake `~12.8 dk` sürdü; çok bölümlü üretimde sıvı önbelleği bölüm başına planlanmalı/tekrar kullanılmalı.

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
