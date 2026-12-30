# Motion Studio (bulut / telefon)

Aura'nın telefondan Antigravity Remote Agents ile 9:16 motion video
üretme reposu. Bilgisayar gerekmez; ajan Google'ın bulutunda çalışır.

## Nasıl çalışıyor?

- `.agents/environment.json` her yeni bulut sohbetinde
  `scripts/bootstrap.sh` çalıştırır: 47 upstream skill (+ motion-director, voice-sync) (bang-motion,
  iArt seçilileri, resmi Remotion + GSAP, LottieFiles motion-design,
  video-shotcraft, 10 HyperFrames skilli)
  upstream GitHub repolarından `.agents/skills/` altına kurulur,
  ffmpeg kontrol edilir/kurulur.
- `.agents/skills/motion-director/` bu repoyla gelen yönetmen skilli;
  bulut ajanı onu otomatik görür, o da diğer skillleri okuyup uygular.
- `AGENTS.md` varsayılanları taşır: 9:16, 1080×1920, bol animasyon,
  ses senkronu, storyboard onayı.

## Telefonda kullanım

1. Antigravity uygulamasını aç (iOS 26+ / Android 14+), Google hesabınla gir.
2. Yeni Remote proje/sohbet başlat, bu GitHub reposunu bağla.
3. İlk mesaj olarak `prompts/ilk-test.txt` içeriğini yapıştır.
4. Storyboard'u onayla, render bitsin, çıktıyı indir.

Ses/fotoğraf gönderirken: mobilde mesaja en fazla 10 dosya, dosya başına
8 MiB eklenebilir ve ses/video/arşiv ekleri desteklenmeyebilir. Büyük
ses dosyalarını Google Drive üzerinden projeye kaynak olarak eklemek
veya repodaki `assets/` klasörüne koymak daha güvenilir.

Çıktılar `output/` altına yazılır.
