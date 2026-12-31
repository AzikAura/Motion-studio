---
name: motion-director
description: Directs 9:16 motion graphics and Reels production for Aura in Antigravity Remote Agents. Use whenever the user asks for a motion video, kinetic typography, promo, explainer, talking-head edit, or animated social video in Turkish or Uzbek. Contains the routing table for the whole skill pack; read this first; open as many routed skills as the job needs, staged by production step, never all at once.
---

# Motion Director — tek giriş noktası

Kurallar, varsayılanlar ve token bütçesi: repo kökündeki `AGENTS.md`
(tek kaynak; burada tekrarlanmaz). Bu dosya sadece yönlendirmedir.

**Yasak:** Başlangıçta bütün skilleri okumak/taramak. Skill sayısında
sert sınır yok (Aura kararı 2026-12-31): ne kadar gerekiyorsa o kadar
kullanılır ama aşamalı açılır; sadece o adımda gerekenin SKILL.md'si
okunur, çelişen skilller aynı aşamada açılmaz.

**İki mod:** Normal motion videosu = eski kurallar (kinetik tipografi,
dev yazı, tek QA). 3B renderli/fotogerçekçi video = AGENTS.md
fotogerçekçi mod + blender-photoreal-product. Modu brief belirler.

**Yönlendirme protokolü (Aura kararı 2026-12-31):**
0. Yeni brief'te önce `kurgucu` öneri kartı; onaylanan varyantın skill listesi kilitlenir.
1. Aura skill adı söylemez; işin türünü oku, tablodan gereken
   kadar skill'i kendin seç ve aşamalı çalıştır. Seçimi plan
   özetinde tek satırla bildir, onay bekleme.
2. Marka bağlamı sadece promptta açıkça yazarsa: @haqiqat.loyihasi
   (bilim/koinot) veya @azik_aura / AI Barista (barista) ise
   `haqiqat-content-system` de açılır. Yazılmamışsa hiçbir marka
   varsayımı yok; o skill açılmaz.
3. Kamolon/müşteri işi kendi brief'iyle yürür, marka skill'i karışmaz.

## Yönlendirme tablosu (skill → ne zaman)

| Skill | Kullan |
|---|---|
| kurgucu | Planlama/öneri katmanı: yeni brief'te önce öneri kartı (varyant+harmoni+maliyet), onay sonrası bu tabloyla üretim. Kucuk duzeltmede atlanir |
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
| voice-sync | Referans seslendirmeye kelime kelime senkron (Aura kayıt verdiyse) |
| gemini-tts | Aura kayıt VERMEDİYSE seslendirmeyi kendisi üretir (Gemini TTS, ücretsiz kota) |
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
| blender-photoreal-product | FOTOGERCEKCI urun/icecek render: Aura fotogercekci derse veya renderi poster diye reddederse ONCE bunu oku; tipografi/duz fon yasak, hero kare kapisi, kapali dongu QA. Asamali skill yukleme, sayi siniri yok |
| realistic | Kapali dongu gorsel QA: ayni acilardan tekrar test, kor inceleme, en gorunur kusurlari duzeltme (fotogercekci islerde blender-photoreal-product ile) |
| blender-core | Blender headless calisma, sahne kurma (bpy) |
| blender-hardsurface-modeling | Sert yuzey modelleme (caydanlik, makine) |
| blender-pbr-materials | Gercekci PBR doku/materyal (cam, sivi, meyve) |
| blender-lighting-lookdev | Isik/HDRI/lookdev, urun aydinlatma |
| blender-rendering | Cycles/EEVEE render ayarlari |
| blender-simulation | Sivi/buhar/kumas simulasyonu (cay, steam) |
| blender-camera-framing | Sinematik kamera kadraj/hareket |
| blender-compositing | Compositing + renk duzenleme (grade) |
| unrender | Referans foto -> Blender Python + Cycles fotogercekci |
| pro-3d-animator | 3B storyboard/kamera/ses yonetmenligi |
| make-the-film | Senaryo->film akisi, goruntu-ses senkron kurgu |
| studio-script | 30-60sn reel senaryosu |
| figma-blender-style | Aura "figma blender stili" derse veya premium vitrin/soyut 3D hero isi: Figma layout + Blender hero + motion dili (ilham, kopya yok) |
| haqiqat-content-system | SADECE promptta @haqiqat.loyihasi / @azik_aura / AI Barista acikca gecerse: konu/hook/senaryo/CTA kurallari. Diger hicbir video isinde acma |
| ffmpeg-skill | Kurgu/renk tek komut (kes, birlestir, LUT, LUFS) |
| colab-operator | Agir/fotogercekci render (Blender Cycles) Google Colab GPU'da; resmi plugin ile ajan notebooku kendisi baslatir/izler/indirir, bitince colab stop. Drive mount yok (AGENTS.md) |
| scroll-3d-video | 3B web sahnesi -> deterministik timeline -> kare yakalama -> 9:16 video |
| threejs-fundamentals/materials/lighting/animation | Three.js sahne/materyal/isik/animasyon (scroll-3d-video ile) |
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
2. Proje varsa önce `projects/<proje>/handover.md` oku (durum/kararlar/
   sıradaki adım orada; sohbet geçmişine güvenme).
3. Üretimden önce `templates/plan.md` (PRD-lite) doldur: hedef,
   sahneler/görevler tablosu, kabul kriteri, sıra; bağımsız görevleri
   paralel işaretle. Plan + storyboard özetini göster, onay bekle.
   Plansız üretime başlama.
4. Tablodan gereken kadar skill seç, aşamalı oku. 3B render işinde
   blender-photoreal-product aşamalı yükleme yönetir.
5. Render → önce commit → tek QA geçişi (AGENTS.md'deki sıra).
   Fotogerçekçi işte önce hero kare kapısı + rubric QA (AGENTS.md).
6. İş bitiminde `handover.md` güncelle (şablon: `templates/handover.md`)
   ve commit'le; yeni görev yeni sohbette başlar.

## 3B icecek videosu notu (mevsim caylari serisi)

IKI MOD VAR, karistirma:
- FOTOGERCEKCI mod (Aura fotogercekci derse / poster renderi reddederse):
  blender-photoreal-product skilli yonetir. Dev tipografi, olcu yazisi,
  duz renk fon YASAK. Gercek kafe seti, urun kadrajin %75-85'i, PBR,
  softbox rig, hero kare onayi olmadan Gate/tam render yok.
- STILIZE mod (sadece Aura acikca bu dili isterse): kaydirma hissi veren
  sinematik 3B sahne gecisleri, dev tipografi + tek odak nesne, adim adim
  olcu yazisi (orn. 50g, 30ml), zengin renkler; stil dili ilham, baska
  markanin adi/sahnesi kopyalanmaz.
Ucretsiz arac sarti: Blender/Cycles + Three.js; Redshift/ucretli yok.
unrender'daki Codex oturumu adimini atla; ayni asamalar bu ajan icinde
sirayla uygulanir. Blender yoksa ucretsiz resmi tarball ile kur.


## 3B web sahnesi -> video (Aura, 2026-12-30)
Referans-reel stili (scroll-driven sinematik 3B, dev tipografi, tek odak
nesne, buyuk olcu yazisi) istenirse Blender/Cycles yerine Three.js/WebGL
sahnesi kur: `scroll-3d-video` + `threejs-*` skilleri (fundamentals/
materials/lighting/animation/postprocessing). Scroll yerine deterministik
timeline (p 0..1, seslendirme cumlelerine bagli), headless Chromium ile
kare kare yakala, ffmpeg ile 1080x1920 30fps master. Cam transmission
headless'ta opak cikar; seffaf materyal kullan, once tek kare test et.

## GPU render: Colab (Kaggle devre disi, Aura 2026-12-31)
Agir Cycles render tek yolu Google Colab'dir; resmi colab-operator
plugini bootstrap ile otomatik kurulur, ajan notebooku kendisi
baslatir/izler/indirir ve bitince colab stop yapar. Ilk OAuth
onayini Aura bir kez verir; token repo/sohbete yazilmaz. Akis
AGENTS.md "GPU render yolu" bolumunde. Kaggle kuyrugu terk edildi:
kaggle-gpu-render skillini secme/okuma/calistirma, Kaggle'i
alternatif olarak onerme. Aura acikca geri almadikca bu kural gecerli.
