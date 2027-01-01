# Skill Envanteri (kurgucu seçim tablosu)

Maliyet sınıfı = açma + çalıştırma yükü: **D** küçük (serbest aç),
**O** orta (aşamada aç), **Y** büyük/render/görsel üreten (kartta
gerekçelendir). Plan aşamasında sadece bu tablo okunur; aday
skill'lerin dosyası açılmaz. Envanter 2026-12-31: Motion Studio
80 skill + Muse custom/vendor.

## Planlama / yönlendirme

| Skill | İş | Maliyet | Çakışır / not |
|---|---|---|---|
| kurgucu | Öneri kartı, harmoni, onay | D | Bu skill; üretmez |
| motion-director | Yönlendirme tablosu, akış | D | Kurgucu üstünde, bu uygular |
| planning-with-files | Uzun iş planı dosyada | O | Kısa işte açma |
| caveman (LITE) | Rapor/storyboard kısaltma | D | Ultra yasak |
| haqiqat-content-system | Marka: konu/hook/CTA/kapak | O | SADECE marka açıkça yazılırsa |
| studio-script | 30-60sn reel senaryosu | O | Marka varsa haqiqat önce |
| make-the-film | Senaryo→film akışı | D | studio-script ile birini seç |

## Üretim hatları (birini seç)

| Skill | İş | Maliyet | Çakışır / not |
|---|---|---|---|
| reels-factory | Ham girdi→reels tek hat | D (hat) | İç aşamalar ayrıca yakar |
| bang-motion | Kinetik tipografi (özel durum) | Y | Sadece kinetik/ses senkronu; 9:16/30fps AGENTS üstün |
| hyperframes (+cli/registry) | HTML/CSS→MP4 BİRİNCİL MOTOR | O-Y | Varsayılan üretim motoru |
| remotion-* (7 skill) | React video | O | Sadece gereken alt skill açılır |
| scroll-3d-video + threejs-* | WebGL 3B sahne→video | O | Blender alternatifi, stilize iş |
| blender-photoreal-product | Her konu 3B gerçekçi render/film | O (hat) | 7 adım protokol; render Colab'da Y maliyet |
| figma-blender-style | Figma layout+Blender hero dili | D | Stil; photoreal yasağını ezmez |

## Stil / sanat yönü

| Skill | İş | Maliyet | Çakışır / not |
|---|---|---|---|
| motion-art-direction | Sahne/stil yönü | D | motion-design-craft ile birini seç |
| motion-design-craft | Kurgu zevki, pacing | D | yukarı |
| animation-principles | Timing/easing | D | motion-design ile birini seç |
| motion-design | Lottie hareket ilkeleri | O | yukarı |
| motionmaxxing | AI slop kırma kalite geçişi | Y | on-demand (install-heavy) | Sadece final kalite geçişinde |
| huashu-art-motion | 35 sanat stili | Y | on-demand (install-heavy) | Tek stil seç, dosyayı tarama |
| cinetic / cinetic-studio | Sinematik lansman filmi | Y/O | video-shotcraft ile birini seç |
| video-shotcraft | Ürün çekim tarifleri | Y | on-demand (install-heavy) | yukarı |
| style-sampling | Referanstan palet/stil | D | rea-video ile birini seç |
| rea-video / reverse-any-video | Referans sökme/yeniden kurma | O/D | Kopya sınırı: ilham |
| explainer-video | Açıklayıcı yapı | D | talking-head ile duruma göre |
| agent-wrapped / slideshow | Wrapped/slayt formatı | O/D | Format işi ise |
| teardown | 3D patlatılmış görünüm | Y | on-demand (install-heavy) | Özel iş |

## Sahne / kurgu / görsel

| Skill | İş | Maliyet | Çakışır / not |
|---|---|---|---|
| talking-head-b-roll | Konuşan kafa + B-roll | O | factory içinde de var |
| lower-thirds | İsim/başlık bantları | D | |
| vertical-shorts | Dikey format kuralları | D | |
| captions-subtitles | Altyazı | D | remotion-captions ile birini seç |
| rembg-background-cutouts | Cutout/masking | D | |
| media-use | Malzeme işleme | O | ffmpeg-essentials ile birini seç |
| figma | Figma tasarımını videoya taşı | D | figma-blender-style ile birlikte |
| img2threejs | Foto→3D model | Y | on-demand (install-heavy) | Hunyuan3D/Colab alternatifi |
| unrender | Foto→Blender sahne | Y | photoreal hat içinde |
| pro-3d-animator | 3B storyboard/kamera | Y | blender-camera ile birini seç |
| gsap-* (5 skill) | GSAP animasyon kodu | D-O | Sadece gereken alt skill |

## Blender / 3B (aşamalı, hepsi birden açılmaz)

| Skill | İş | Maliyet | Çakışır / not |
|---|---|---|---|
| blender-core | Headless sahne (bpy) | O | Her Blender işinde |
| blender-hardsurface-modeling | Sert yüzey model | D | Model aşaması |
| blender-pbr-materials | PBR materyal | O | Materyal aşaması |
| blender-lighting-lookdev | Işık/HDRI | D | Işık aşaması |
| blender-simulation | Sıvı/buhar simülasyonu | D | Sim aşaması; render Y |
| blender-camera-framing | Kamera kadrajı | D | |
| blender-rendering | Cycles/EEVEE ayar | D | Render Colab'da |
| blender-compositing | Kompozit/grade | D | |
| realistic | Kör görsel QA döngüsü | O | Fotogerçekçi işte zorunlu |
| colab-operator | Colab GPU render hattı | D | Ağır renderda; Kaggle YASAK |
| kaggle-gpu-render | DEVRE DIŞI | — | Seçme, açma, önerme |

## Ses

| Skill | İş | Maliyet | Çakışır / not |
|---|---|---|---|
| voice-sync | Aura kaydı kelime senkron | D | Kayıt varsa bu |
| gemini-tts | Kayıt yoksa seslendirme üret | D | Kayıt varsa açma |
| audio-mixing | Miks, ducking, -14 LUFS | D | Her işte |
| tonejs-programmatic-audio | Kodla müzik/SFX | D | Hazır müzik varsa gerekmez |
| ffmpeg-essentials / ffmpeg-skill | Encode/kurgu komutları | D | Birini seç |

## QA / teslim

| Skill | İş | Maliyet | Çakışır / not |
|---|---|---|---|
| video-qa | Render sonrası kontrol | D | realistic ile duruma göre |
| remotion-render / hyperframes-cli | Render/export | D | Hattın kendi renderı |

## Muse tarafı (Motion'da yok)

| Skill | İş | Maliyet | Not |
|---|---|---|---|
| haqiqat_content_system + content_vendor (28) | Konu/hook/CTA/analiz | D-O | Görev başına 2-3; marka kuralı |
| branded_media_generation | Markalı görsel/video üretimi | O | Referans doğrulama dahil |
| motion_studio | Muse'da motion üretimi | O | Neon alternatifi |
| figma_blender_style | Stil dili (Muse kopyası) | D | Motion kopyasıyla senkron |

## Seçim ilkeleri

- Hat seçimi önce: factory / bang-motion / hyperframes / remotion /
  scroll-3d / photoreal — biri baskın, diğerleri elenir.
- Y sınıfı skill kartta tek tek gerekçelendirilir; ikiden fazla Y
  aynı varyantta ise cesur varyanta taşınır.
- Stil skill'i en fazla 2 (ana %70 + destek %30).
- Ses üçlüsü (voice-sync/gemini-tts + audio-mixing + SFX) her planda.
