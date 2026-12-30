# Telefonda kurulum (bilgisayarsız)

Bu paket bir GitHub reposu olarak çalışır. Antigravity Remote Agents
bulutta bu repoyu açar, `.agents/environment.json` sayesinde her yeni
sohbette `scripts/bootstrap.sh` otomatik çalışır ve 47 upstream skill (+ motion-director, voice-sync)
(bang-motion, 6 iArt, 6 resmi Remotion, 5 resmi GSAP, motion-design,
video-shotcraft, 10 HyperFrames skilli)
bulut ortamına kurulur. Repoyla gelen `motion-director` skilli de
ajanı yönetir.

## Adımlar

1. GitHub'da `motion-studio` adında **private** bir repo oluştur
   (hesabın: AzikAura) ve bu klasörün içeriğini repoya yükle.
   Not: `.agents` gizli klasördür; telefondan elle yüklerken görünmeyebilir.
   En kolayı Muse'a "repoyu oluştur ve yükle" demek; bağlı GitHub
   hesabın üzerinden onay kartıyla yapar.
2. Telefonuna Antigravity uygulamasını kur (iOS 26+ / Android 14+),
   Google hesabınla gir.
3. Uygulamada Remote proje/sohbet başlat, `motion-studio` reposunu bağla
   (GitHub OAuth isterse izin ver).
4. İlk mesaj: `prompts/ilk-test.txt` içeriğini yapıştır.
5. Storyboard'u onayla; render bitince çıktıyı indir.

## Bilmen gerekenler

- Her yeni bulut sohbeti taze ortamla başlar; bootstrap skillleri
  yeniden kurar (testte toplam ~3,5 dakika sürdü; video-shotcraft
  ve hyperframes repoları büyük).
- Mobilde mesaja en fazla 10 dosya, dosya başına 8 MiB eklenir;
  ses/video/arşiv ekleri desteklenmeyebilir. Büyük ses dosyasını
  Google Drive kaynağı olarak ekle veya `assets/` klasörüne koy.
- Çıktılar `output/` altına yazılır; ajandan indirme yolunu iste.
- video-talkcraft, PolyForm Noncommercial lisansı ticari işte riskli
  olduğu için pakette yok; istersen sonra eklenir.
