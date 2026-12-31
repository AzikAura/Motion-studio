# Handover — Kamolon Choyi (mevsim çayları 3B serisi, ilk bölüm)

Son güncelleme: 2026-12-31 · Durum: Gate 2 tamam, Aura onayı bekliyor

## Durum
- Sahne Neon tarafından kuruldu: 14 bölüm, 1000 kare, 25 fps, ~40 sn,
  1080×1920. Çaydanlık boş başlar, malzemeler sırayla eklenir, sıvı
  seviyesi adım adım yükselir; her eylem hareketli.
- Gate 2 (14 bölüm karesi + 50 ardışık hareket karesi = 63 kare)
  Google Colab T4 GPU ile tamamlandı: 63/63 kare geçerli, issues yok,
  Cycles OPTIX, 48 sample, kare başına ort. 11.7 sn.
  Notebook: `projects/kamolon-choyi/colab_gate2_render.ipynb`
  (Drive mount kaldırıldı; çıktı yerel disk + indirme hücresi).
- Contact sheet + 2 sn hareket testi Aura'ya sunuldu: modelleme,
  buhar, yazı (Playfair, KAHRABO doğru), kademeli dolum iyi;
  küçük kusurlar: portakal dilimleri biraz yapay parlak, nane az
  görünür. Aura onayı bekleniyor; onay olmadan tam render yok.
- Kaggle kuyruğu terk edildi (Aura kararı, 2026-12-31): render yolu
  artık sadece Colab. Kaggle'a kernel gönderme/kuyruk bekleme yok;
  `kaggle-gpu-render` skilli devre dışı (AGENTS.md "GPU render yolu").
- Eski sürümler arşiv: v1 `output/kamolon-choyi-claude.mp4`
  (Aura beğenmedi), v2 Three.js `output/kamolon-choyi-claude-v2.mp4`
  (karar verilmedi). Güncel yol Blender Cycles + Colab.

## Kararlar
- GPU render: Google Colab notebook; ajan notebook'u repoya hazırlar,
  Aura T4 seçip Run all yapar, sekme açık kalır. Drive mount yok;
  çıktı Colab yerel diskine kare kare checkpoint, resume var, sonda
  tar + contact sheet + özet indirme hücresi.
- Tam render: 1000 kare, 25 fps; tek T4 tahmini ~3.25 saat
  (11.7 sn/kare). Master crf 17-18, `output/` altına commit,
  GitHub indirme bağlantısı; önizleme kopyası yok.
- Seslendirme Aura'nın kaydı (37.8 sn), hızlandırma yok, bölüm=cümle
  senkronu; SFX senkron, müzik ducked, hedef -14 LUFS.
- Ücretsiz araç şartı; logo aynen, uydurma yazı/logo yok.
- Test karesi/Gate onayı olmadan uzun render başlatılmaz.

## Sıradaki adım
1. Aura Gate 2 onayı (veya düzeltme isteği: portakal/nane).
2. Onaylanırsa Neon 1000 karelik Colab notebook sürümünü hazırlar
   (checkpoint + resume + indirme hücresi), Aura koşar.
3. Kareler inince montaj: seslendirme + SFX + müzik, master commit,
   handover güncelle.

## Açık sorunlar / bekleyenler
- Final miksinde ses seviyesi -14 LUFS'a getirilecek.
- Colab oturumu koparsa resume ile devam; sekme kapatılmamalı.

## Varlıklar
- Reçete + stil: `README.md`; storyboard: `STORYBOARD.md`;
  plan: `plan.md`; Gate 2 notebook: `colab_gate2_render.ipynb`.
- Ses/logo/çaydanlık referansı repoda `.b64` + `ASSETS.md` çözme.

## Colab plugini (2026-12-31)
- Resmi google-colab-cli plugini sisteme eklendi: bootstrap her yeni
  sohbette colab-operator skilli + colab CLI kurar (agy varsa plugin).
  Ajan render notebook'unu kendisi başlatır/izler/indirir, bitince
  colab stop. İlk OAuth onayını Aura bir kez verir; token repo/sohbete
  yazılmaz. Onay yoksa yedek: Aura elle T4 + Run all.
