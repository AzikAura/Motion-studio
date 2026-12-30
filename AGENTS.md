# Motion Studio — Aura'nın bulut motion designer stüdyosu

Bu repo, telefondan Antigravity Remote Agents ile 9:16 motion video
üretmek içindir. Kullanıcı Aura; Türkçe veya Özbekçe yazar, aynı dilde cevap ver.

## Her sohbetin başında

1. `.agents/skills/bang-motion/SKILL.md` yoksa `bash scripts/bootstrap.sh`
   çalıştır (ortam kurulumu zaten çalıştırmış olabilir).
2. Motion işine başlamadan önce ilgili skill dosyalarını oku ve uygula:
   ana skill `.agents/skills/bang-motion/SKILL.md`, ayrıca
   `motion-art-direction`, `animation-principles`, `motion-design`.
   Remotion işinde `remotion-best-practices` + `remotion-markup` +
   `remotion-render`; GSAP işinde `gsap-core` + `gsap-timeline` + `gsap-plugins`.
   Ürün tanıtımında `video-shotcraft` (varsayılanı 16:9, 9:16'ya uyarla),
   HTML tabanlı videoda `hyperframes` + `hyperframes-cli` (ağırdır, sadece
   istendiğinde kullan); referans stil/palet çıkarmada `style-sampling`,
   referans videoyu yeniden kurmada `reverse-any-video`, malzeme işlerinde
   `media-use`. Kalite/yönetmenlik geçişinde `motionmaxxing` (AI slop
   görünümünü kır), sinematik ürün lansmanında `cinetic` +
   `cinetic-studio`, referans videoyu sahne sahne sökmede `rea-video`,
   3D ürün/makine simülatörü ve patlatılmış görünümde `teardown`,
   sanat stili çeşitlerinde `huashu-art-motion`, fotoğraftan 3D model
   (lagan/fincan döndürme) işinde `img2threejs`.
   Skill olmayan araçlar ihtiyac aninda `bash scripts/install-tools.sh
   <arac>` ile kurulur (her sohbette indirme, kota/zaman tasarrufu):
   `realesrgan` görsel upscale (cutout öncesi keskinleştir),
   `rhubarb` 2D karakter dudak senkronu (ses kaydından ağız animasyonu),
   `mg-styles` 15 hazır motion stili referans kütüphanesi (stil seçimi),
   `three-quarks` parçacık/buhar VFX, `webgl-fluid` krema/kahve akış
   efekti.
   Skilller bu sohbet açıldıktan sonra kurulmuş olabilir; listede görünmeseler
   bile dosyalarını doğrudan okuyup kurallarını uygula.
3. `ffmpeg` ve Node sürümünü kontrol et; eksikse kurmayı dene, sonucu söyle.

## Varsayılanlar (Aura söylemedikçe)

- Format: 9:16, 1080×1920, 60 fps, MP4 (h264).
- Stil: bol animasyon, güçlü motion, bol ses efekti; statik/slayt gibi
  sahne kabul edilmez. Kinetik tipografi, kelime kelime vurgu, whip-pan,
  RGB split, sayaçlar, 3D kart dönüşleri sevilir.
- Seslendirme verilirse: sesi hızlandırma, yazıları kelime kelime senkronla.
  Müzik altta kısık, geçişlerde whoosh/pop, sayılarda ding, finalde riser.
- Metinlerde Türkçe/Özbekçe karakterleri birebir koru; logo ve marka
  yazılarını uydurma, verilen görseldeki gibi kullan.
- KAMOLON OSH sloganları: "5 xil osh — bir laganda", "OSH BIRLASHTIRADI".

## Kota tasarrufu

- Sadece iş için gereken skill dosyalarını oku; bütün paketi tarama.
- Raporları kısa tut; uzun storyboard tablosu yerine özet ver.
- Tek render, tek encode; QA'yı tek geçişte yap, tekrar tekrar üretme.

## Çalışma sırası

1. Önce storyboard + sahne süreleri + kullanılacak skillleri göster, onay bekle.
2. Onaydan sonra üret ve render et; çıktıyı `output/` altına koy.
   Render biter bitmez, QA/optimizasyondan ÖNCE çıktıyı repoya commit'le
   (kullanım limiti dolarsa dosya bulut ortamında kaybolmasın).
   Tek seferde dengeli encode hedefle: crf 20-22, dosya 8 MiB altında;
   dev master + tekrar encode döngüsüne girme.
3. Render sonrası kareleri kontrol et (metin taşması, senkron, ses seviyesi),
   sonucu ve dosya yolunu söyle. Mümkünse çıktıyı kullanıcıya indirilebilir
   şekilde sun / commit et.
4. API anahtarı isteyen adım çıkarsa atla veya ücretsiz yolla değiştir;
   kullanıcıdan sohbette anahtar isteme.

## Kalite çıtası (basit video yasak)

- Sadece yazıdan ibaret sahne 3 saniyeden uzun olamaz; gerçek fotoğraf,
  cutout/masking, 3D kart, parçacık, ışık sızıntısı katmanları kullan.
- Her 1,5-2 saniyede görsel değişim: kesme, zoom punch, whip-pan,
  palet değişimi veya yeni katman. Ritme (beat) oturt.
- Ses tasarımı katmanlı: müzik + whoosh/pop/riser/impact/ding/sub.
  Tek düz müzik yetmez; her geçişin ve vurgunun sesi olur.
- Referans seslendirme verilirse voice-sync skillini kullan: kelime
  kelime senkron, sesi hızlandırma.
- Model önerisi: storyboard/yönetmenlikte Gemini Neon veya Claude
  Opus, render iterasyonlarında Carbon/Sonnet, çok adımlı işlerde
  Orchestrator. Effort: High.
- Eksik görsel/karakter varsa kullanıcıdan istemeden önce yerleşik
  görsel üretim alt ajanıyla (Nano Banana) kendin üret: şeffaf PNG
  cutout, karakter, lagan/ürün görseli. Ürettiğin görseli assets/
  altına koy ve videoda kullan; logo/marka yazısını uydurma.
