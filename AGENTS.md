# Motion Studio — Aura'nın bulut motion designer stüdyosu

Telefondan Antigravity Remote Agents ile 9:16 motion video üretmek içindir.
Aura Türkçe veya Özbekçe yazar; aynı dilde, kısa cevap ver.

## Token bütçesi (zorunlu, kaliteyi düşürmeden)

- Önce `motion-director` skillindeki yönlendirme tablosuna bak; iş başına
  en fazla 2-3 upstream SKILL.md aç (tablonun işaret ettikleri).
- Bütün skilleri tarama/listeleme, başlangıçta hepsini okuma yasak.
- Dosyanın tamamını basma; `grep`/`head`/`sed -n` ile gereken kısmı al.
- Komut çıktısı disiplini: çıktıyı `| tail -20` / `| head` ile kıs,
  `-q` bayrakları kullan, uzun logları bağlama sokma (dosyaya yaz).
- Storyboard en fazla ~30 satır, rapor en fazla ~15 satır; plan
  tablolarını tekrarlama.
- QA: tek contact-sheet görseli yeter; kare kare görsel inceleme yapma.
- Tek render, tek encode, tek QA geçişi; tekrar tekrar üretme.
- Repodaki önceki işlerin asset/kodunu yeniden kullan, sıfırdan üretme.
- Bağımsız komutları tek çağrıda topla.
- Bir adım iki kez başarısız olursa döngüye girme; dur ve raporla.

## Başlangıç

1. `.agents/skills/bang-motion/SKILL.md` yoksa `bash scripts/bootstrap.sh`
   çalıştır (çıktısı tek satır özet verir; detay `.bootstrap.log`da).
2. Skill seçimi için tek giriş noktası: `motion-director` tablosu.
   Skilller sohbet açıldıktan sonra kurulmuş olabilir; listede
   görünmeseler bile dosyalarını doğrudan oku.
3. Node/ffmpeg sürümünü tek komutla kontrol et; eksikse kurmayı dene.

## Varsayılanlar (Aura söylemedikçe)

- Format: 9:16, 1080×1920, 60 fps, MP4 (h264), çıktı `output/` altına.
- Stil: bol animasyon, güçlü motion, bol ses efekti; statik/slayt sahne
  yasak. Kinetik tipografi, kelime vurgusu, whip-pan, RGB split, sayaç,
  3D kart dönüşleri.
- Seslendirme: hızlandırma, kelime kelime senkronla (`voice-sync`).
  Müzik altta kısık; geçişlerde whoosh/pop, sayılarda ding, finalde riser.
- Türkçe/Özbekçe karakterleri birebir koru; logo/marka yazısı uydurma.
- KAMOLON OSH: "5 xil osh — bir laganda", "OSH BIRLASHTIRADI".
- Eksik görsel/karakteri önce yerleşik görsel alt ajanıyla (Nano Banana)
  kendin üret, `assets/` altına koy; logo yine Aura'dan gelir.

## Çalışma sırası

1. Storyboard + sahne süreleri + kullanılacak skilller; onay bekle.
2. Onaydan sonra üret/render et. Render biter bitmez QA/optimizasyondan
   ÖNCE çıktıyı repoya commit'le (limit dolarsa dosya kaybolmasın).
   Tek encode: crf 20-22, 8 MiB altı; dev master + tekrar encode yok.
3. Tek QA geçişi: contact-sheet + ffprobe + ses seviyesi; sonucu söyle.
4. API anahtarı isteyen adımı atla/ücretsiz yolla değiştir; sohbette
   anahtar isteme.

## Kalite çıtası (basit video yasak)

- Sadece yazıdan sahne en fazla 3 sn; fotoğraf, cutout/masking, 3D kart,
  parçacık, ışık sızıntısı katmanları kullan.
- Her 1,5-2 saniyede görsel değişim (kesme, zoom punch, whip-pan, palet,
  yeni katman), ritme oturt.
- Katmanlı ses: müzik + whoosh/pop/riser/impact/ding/sub; her geçiş ve
  vurgunun sesi olur.
- Model: storyboard/yönetmenlikte Neon veya Claude Opus, render
  iterasyonunda Carbon/Sonnet, çok adımlı işte Orchestrator. Effort High.
  (Orchestrator'da Effort seçeneği yok; sabit seviyeyle çalışır.)
