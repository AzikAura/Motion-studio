---
name: kaggle-gpu-render
description: DEVRE DIŞI (Aura, 2026-12-31) — KULLANMA. Kaggle render yolu terk edildi, GPU render artık Google Colab notebook ile yapılır (AGENTS.md). Bu skill sadece arşiv için durur; seçme, çalıştırma, Kaggle'ı önerme.
---

# Kaggle GPU Render — DEVRE DIŞI (2026-12-31)

> **KULLANMA.** Aura Kaggle'ı tamamen terk etti (kuyruk saatlerce
> bekletiyordu). GPU render tek yolu Google Colab notebook'udur;
> akış için repo kökündeki `AGENTS.md` "GPU render yolu" bölümüne bak.
> Bu dosya sadece arşivdir. Aura açıkça geri almadıkça Kaggle'a
> kernel gönderme, kuyruk izleme, Kaggle'ı alternatif önerme.


Kural (Aura, 2026-12-30): ağır/fotogerçekçi render Kaggle ücretsiz
GPU'sunda koşar. Ücretli GPU yok; kota dolarsa dur, raporla.

## Ne zaman kullanılır

- Blender Cycles fotogerçekçi sahne/video (yerelde CPU kare başına
  dakikalar sürüyorsa).
- Uzun kare dizisi renderı, simülasyon bake, upscale gibi GPU işi.
- Kullanma: HyperFrames/Remotion/Three.js işleri yerelde hızlıdır;
  Kaggle'a göndermek zaman/kota israfı.

## Kota ve sınırlar (2026-12-30 doğrulandı)

- Haftada ~30 GPU saati (2x NVIDIA T4 16 GB veya P100), oturum en
  fazla 12 saat, çıktı alanı ~20 GB. Kart gerekmez, telefon
  doğrulaması gerekir (Aura'nın hesabı).
- Renderlarımız dakika seviyesinde; kota bol yeter. Yine de her
  işte önce tek kare/sahne testi gönder, hızı ölç, sonra tam iş.
- Kernel her zaman PRIVATE (`is_private: true`).

## Anahtar (Aura'nın tek adımı)

Kimlik ortam değişkenlerinden okunur, asla koda/repoya/loga yazılmaz:
- Yeni yol: `KAGGLE_API_TOKEN` (kaggle.com → Settings → API →
  Create New Token; `KGAT_...` ile başlar).
- Eski yol: `KAGGLE_USERNAME` + `KAGGLE_KEY` (kaggle.json içeriği).
Anahtar yoksa çalışıyormuş gibi yapma; dur ve Aura'ya söyle:
anahtarı Antigravity ortam/secret ayarına eklesin, sohbete yazmasın.

## İş akışı

Yardımcı script: `scripts/kaggle_render.py` (stdlib; `kaggle` CLI
yoksa `pip install -q kaggle` ile kurar).

```bash
# 1) Anahtar kontrolü (değer basmaz)
python3 .agents/skills/kaggle-gpu-render/scripts/kaggle_render.py check

# 2) Kernel klasörü hazırla: sahne scripti + kernel-metadata.json
python3 .agents/skills/kaggle-gpu-render/scripts/kaggle_render.py prepare \
  --slug kamolon-choyi-render --script sahne_render.py --out .kaggle-run

# 3) Gönder (GPU T4 ister; bayrak reddedilirse bayraksız tekrarla)
python3 .agents/skills/kaggle-gpu-render/scripts/kaggle_render.py push --dir .kaggle-run

# 4) Durumu bekle (60-120 sn aralıkla yokla, bağlamı şişirme)
python3 .agents/skills/kaggle-gpu-render/scripts/kaggle_render.py status --slug kamolon-choyi-render

# 5) Çıktıyı indir, montaja devam et
python3 .agents/skills/kaggle-gpu-render/scripts/kaggle_render.py output \
  --slug kamolon-choyi-render --out output/kaggle/
```

- Slug: küçük harf, tire, en fazla 50 karakter; `title` slug ile
  birebir aynı olmalı (Kaggle başlıktan slug türetir, uyumsuzsa reddeder).
- Kernel tek dosya Python scriptidir. Sahne kodu (bpy) scriptin içinde
  olur; küçük assetler base64 gömülür, büyükler `enable_internet: true`
  ile indirilir. Çıktı MUTLAKA `/kaggle/working/` altına yazılır;
  başka yerdeki dosya indirilemez.
- Uzun işte ara çıktıları da `/kaggle/working/`e yaz (oturum
  kesilirse son hâl kurtulur).

## Blender Kaggle'da

Şablon: `templates/blender_kernel.py` — resmi Blender tarball'ını
indirir, sahne fonksiyonunu çağırır, Cycles GPU (OPTIX/CUDA, T4)
ile render alır, kareleri `/kaggle/working/frames/` altına yazar.
EEVEE headless ortamda EGL ister; Kaggle'da Cycles GPU tercih et.
Önce 1 kare test kernel'i gönder (hız + cam/sıvı görünümü), sonra
tam diziyi tek kernel'de koş; kareleri indirip ffmpeg ile birleştir.

## Hata yolları

- 401/403: anahtar yok/yanlış veya telefon doğrulaması eksik.
  Döngüye girme; Aura'ya tek adım olarak söyle.
- `enable_gpu` true ama GPU gelmedi: haftalık kota dolmuş olabilir;
  dur, raporla, ücretliye geçme.
- Kernel ERROR: `kaggle kernels output` ile logu indir, son 30
  satıra bak, tek düzeltme yap, bir kez daha gönder. İkinci
  başarısızlıkta dur ve raporla (AGENTS.md kuralı).
- `--accelerator` bayrağı CLI sürümünde yoksa bayraksız gönder;
  `enable_gpu: true` yine GPU verir, tip Kaggle seçer.
