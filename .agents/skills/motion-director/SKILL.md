---
name: motion-director
description: Directs 9:16 motion graphics and Reels production for Aura in Antigravity Remote Agents. Use whenever the user asks for a motion video, kinetic typography, promo, explainer, talking-head edit, or animated social video in Turkish or Uzbek. Contains the routing table for the whole skill pack; read this first and open at most 2-3 routed skills per job.
---

# Motion Director — tek giriş noktası

Kurallar, varsayılanlar ve token bütçesi: repo kökündeki `AGENTS.md`
(tek kaynak; burada tekrarlanmaz). Bu dosya sadece yönlendirmedir.

**Yasak:** Başlangıçta bütün skilleri okumak/taramak. Aşağıdaki tablodan
işe uyan en fazla 2-3 skilli seç, sadece onların SKILL.md'sini aç.

## Yönlendirme tablosu (skill → ne zaman)

| Skill | Kullan |
|---|---|
| bang-motion | Ana üretim: kinetik tipografi, seslendirme senkronu, tek HTML |
| motion-art-direction | Sahne/stil yönü, görsel dil kararı |
| animation-principles | Timing/easing/choreography ilkeleri |
| motion-design | LottieFiles hareket ilkeleri |
| motion-design-craft | Kurgu zevki, pacing kararları |
| motionmaxxing | Kalite geçişi: AI slop görünümünü kır |
| explainer-video | Açıklayıcı/anlatım videosu yapısı |
| talking-head-b-roll | Konuşan kafa + B-roll kurgusu |
| lower-thirds | İsim/başlık alt bantları |
| vertical-shorts | Dikey shorts format kuralları |
| captions-subtitles | Altyazı üretimi/stili |
| voice-sync | Referans seslendirmeye kelime kelime senkron |
| audio-mixing | Ses miksajı, ducking, LUFS |
| tonejs-programmatic-audio | Kodla müzik/SFX sentezi |
| ffmpeg-essentials | ffmpeg komutları/encode |
| rembg-background-cutouts | Arka plan silme, cutout/masking |
| video-qa | Render sonrası kalite kontrolü |
| video-shotcraft | Ürün tanıtımı çekim tarifleri (16:9→9:16 uyarla) |
| cinetic | Sinematik ürün lansman filmi |
| cinetic-studio | Cinetic stüdyo iş akışı |
| hyperframes | HTML/CSS/JS → MP4 (ağır; sadece uyarsa) |
| hyperframes-cli | HyperFrames render komutları |
| hyperframes-registry | HyperFrames bileşen kataloğu |
| remotion-to-hyperframes | Remotion işini HyperFrames'e taşıma |
| media-use | Görsel/ses/video malzemesi işleme |
| style-sampling | Referanstan palet/stil çıkarma |
| reverse-any-video | Referans videoyu yeniden kurma |
| rea-video | Referans videoyu sahne sahne sökme |
| slideshow | Slayt/sunum tarzı video |
| figma | Figma tasarımını videoya taşıma |
| agent-wrapped | Yıllık özet/wrapped tarzı video |
| huashu-art-motion | 35 sanat stili, tablo canlandırma |
| teardown | 3D ürün/makine simülatörü, patlatılmış görünüm |
| img2threejs | Fotoğraftan 3D model (lagan/fincan döndürme) |
| gsap-core | GSAP temel animasyon kodu |
| gsap-timeline | GSAP zaman çizelgesi/sıralama |
| gsap-plugins | GSAP eklentileri (ScrollTrigger vb.) |
| gsap-utils | GSAP yardımcı fonksiyonlar |
| gsap-performance | GSAP performans optimizasyonu |
| remotion-best-practices | Remotion genel kuralları |
| remotion-create | Yeni Remotion projesi/kompozisyon |
| remotion-markup | Remotion JSX işaretleme |
| remotion-captions | Remotion kelime senkron altyazı |
| remotion-render | Remotion render/export |
| remotion-studio | Remotion Studio önizleme |
| remotion-video | iArt Remotion video tarifleri |
| caveman | Rapor/storyboard kısaltma (sadece LITE mod) |
| planning-with-files | Uzun işte plan/ilerlemeyi dosyada tutma |

## Araçlar (skill değil; ihtiyaç anında kur)

`bash scripts/install-tools.sh <araç>` — her sohbette indirme:
`realesrgan` upscale (cutout öncesi), `rhubarb` 2D dudak senkronu,
`mg-styles` 15 stil referansı, `three-quarks` parçacık/buhar VFX,
`webgl-fluid` krema/kahve akışı. RTK bootstrap ile gelir (`.tools/rtk`):
uzun çıktılı komutları onunla çalıştır (AGENTS.md token bütçesi).

## Akış

1. `bang-motion/SKILL.md` yoksa `bash scripts/bootstrap.sh` (tek satır özet).
2. Tablodan 2-3 skill seç, sadece onları oku; storyboard göster, onay bekle.
3. Render → önce commit → tek QA geçişi (AGENTS.md'deki sıra).
