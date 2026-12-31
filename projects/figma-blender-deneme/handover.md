# Handover — figma-blender-deneme

Son güncelleme: 2026-12-31 · Durum: bekliyor (Gate 1 tamam — Aura onayı bekleniyor)

## Durum
- `bash scripts/update.sh` tamam (fast-forward, 75 skill kurulu).
- **Figma (canlı):** `https://www.figma.com/design/5s9wMZxTFq72ZjbtxhnoVI` (`5s9wMZxTFq72ZjbtxhnoVI`) — `SceneTokens` (16 renk değişkeni) + 4 dikey `1080×1920` frame (`1:19`, `1:30`, `1:41`, `1:52`) oluşturuldu ve 1. frame ekran görüntüsü doğrulandı. (Starter MCP limiti 4 frame oluştuktan ve screenshot alındıktan sonra doldu; sonraki okuma çağrısı limite takıldı.)
- **Gate 1 Layout & Hero Testleri (tamam):**
  - `figma/tokens.json` (tek kaynak) + `figma/layout_01..04.png` (`1080×1920`, `Inter` yüklü, `EXPLORE ↗` sabit `843,120,153×48`).
  - `blender/build_heroes.py` → Cycles CPU + AgX + Poly Haven CC0 `studio_small_09_2k.hdr`, şeffaf fon, `1840×1840`, 48 sample, OIDN.
  - Benchmark: `01: 65.66s`, `02: 147.41s`, `03: 68.41s`, `04: 72.38s` (toplam ~5.9 dk tek kare).
  - Alpha bbox: `01: 76.6×65.8%`, `02: 75.3×70.1%`, `03: 78.5×71.8%`, `04: 73.2×53.9%` (4 köşe alpha `0.00`, ≥%10.3 kenar boşluğu).
  - Görsel QA + 1 düzeltme turu yapıldı: `01` asit yeşili parlaklığı + `collection.objects.link` damlacık hatası giderildi; `03` kurdele büküm/dikiş izi holonomi-kapalı `2u` ile giderildi; `04` AgX mavi kaymasına karşı malzeme `#7B2FFF` → `#922CF1` dengelendi; `02` cam halka ilk turda temiz geçti.
  - Kompozit panolar: `review/gate1_layouts.png`, `review/gate1_heroes_on_layout.png`, `review/comp_test_01..04.png`.
- Colab T4 kullanılmadı (`0` oturum).

## Kararlar (değiştirme; değişirse tarihle not düş)
- 2026-12-31: Stil `figma-blender-style`, birincil motor `hyperframes`, 4 sahne × 2.5 sn, 96 BPM, marka/logo yok.
- 2026-12-31: Tek kaynak `figma/tokens.json` (`heroBox: 920×920`, %40.82, `renderRes: 1840×1840`).
- 2026-12-31: AgX mor ton telafisi: Figma token `#7B2FFF` sabit kalır; Blender malzemesi `#922CF1` ile telafi edilerek render pikseli tokena eşlenir.
- 2026-12-31: Gate 2 Colab yolu A (OAuth). **Öncelik:** önce Kamolon Çayı `hero_v1/v2` T4'te biter; bu deneme sonra başlar; paralel T4 yok. `HTTP 503` olursa 10 dk aralıkla en fazla 6 deneme, sonra raporla.

## Sıradaki adım
1. Aura Gate 1 onayını verir (`gate1_layouts.png` + `gate1_heroes_on_layout.png`).
2. Kamolon Çayı T4 önceliği tamamlanır + `colab` CLI OAuth onayı alınır.
3. Gate 2: Colab T4 (`OPTIX`) ile `4×75` kare şeffaf loop → HyperFrames kompozit (kelime kelime giriş) + 96 BPM beat/whoosh/pop `-14 LUFS` → `output/figma-blender-deneme.mp4` (`crf 17-18`, `preset slow`) → commit + QA.

## Açık sorunlar / bekleyenler
- Aura Gate 1 görsel onayı bekleniyor.
- Colab CLI OAuth henüz tamamlanmadı (Gate 2'de).
- Kamolon Çayı `hero_v1/v2` T4 kuyruk önceliği bekliyor.

## Varlıklar
- Font: `figma/fonts/Inter-400.woff2`, `Inter-700.woff2` (HyperFrames bundle).
- HDRI (git dışı): `/tmp/blender-assets/studio_small_09_2k.hdr` — Poly Haven `studio_small_09` (`https://polyhaven.com/a/studio_small_09`), **CC0 1.0** (`https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/studio_small_09_2k.hdr`).
- Blender: `/tmp/blender-4.2.22/blender` (4.2.22 LTS, git dışı).
- Figma: `https://www.figma.com/design/5s9wMZxTFq72ZjbtxhnoVI`.
