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
| reels-factory | Ham konuşma/seslendirme+metin/ürün briefi -> reels hattı (transkript/hook/kurgu/kinetik altyazı/ses/kapak/QA/master). 3B renderde factory değil fotogerçekçi mod |
| kurgucu | Planlama/öneri katmanı: yeni brief'te önce öneri kartı (varyant+harmoni+maliyet), onay sonrası bu tabloyla üretim. Kucuk duzeltmede atlanir |
| bang-motion | Özel durum (gerekçe tek satır): kinetik tipografi, seslendirme senkronu, tek HTML. AGENTS formati ustun: 9:16/30fps (skill varsayilani 16:9/60fps gecersiz) |
| motion-art-direction | Sahne/stil yönü, görsel dil kararı |
| animation-principles | Timing/easing/choreography ilkeleri |
| motion-design | LottieFiles hareket ilkeleri |
| motion-design-craft | Kurgu zevki, pacing kararları |
| motionmaxxing | Kalite geçişi: AI slop görünümünü kır (on-demand: önce `bash scripts/install-heavy.sh motionmaxxing`) |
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
| video-shotcraft | Ürün tanıtımı çekim tarifleri (16:9→9:16 uyarla) (on-demand: önce `bash scripts/install-heavy.sh video-shotcraft`) |
| cinetic | Sinematik ürün lansman filmi |
| cinetic-studio | Cinetic stüdyo iş akışı |
| hyperframes | BİRİNCİL MOTOR (varsayılan): HTML/CSS/JS → MP4, şablon registry, Figma import |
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
| huashu-art-motion | 35 sanat stili, tablo canlandırma (on-demand: önce `bash scripts/install-heavy.sh huashu-art-motion`) |
| teardown | 3D ürün/makine simülatörü, patlatılmış görünüm (on-demand: önce `bash scripts/install-heavy.sh teardown`) |
| img2threejs | Fotoğraftan 3D model (lagan/fincan döndürme) (on-demand: önce `bash scripts/install-heavy.sh img2threejs`) |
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
| blender-photoreal-product | HER 3B RENDER (konu ne olursa olsun: urun, icecek, araba, oda, sehir, doga, karakter, kisa film): gercekci varsayilan, "fotogercekci" demesi sart degil; ONCE bunu oku, 7 adim protokol + film/sahne kurallari, tipografi/duz fon yasak, hero kare kapisi, kapali dongu QA. Sadece acikca stilize/cizgi/poster isterse bu mod disi. Asamali skill yukleme, sayi siniri yok |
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
| pro-3d-animator | SADECE stilize 3B (clay/low-poly/puffy) istenirse; fotogercekci/normal motion isinde ACMA (AGENTS cakisma kurali) |
| make-the-film | Senaryo->film akisi, goruntu-ses senkron kurgu |
| studio-script | 30-60sn reel senaryosu |
| figma-blender-style | Aura "figma blender stili" derse veya premium vitrin/soyut 3D hero isi: Figma layout + Blender hero + motion dili (ilham, kopya yok) |
| haqiqat-content-system | SADECE promptta @haqiqat.loyihasi / @azik_aura / AI Barista acikca gecerse: konu/hook/senaryo/CTA kurallari. Diger hicbir video isinde acma |
| ffmpeg-skill | Kurgu/renk tek komut (kes, birlestir, LUT, LUFS) |
| colab-operator | Agir/fotogercekci render (Blender Cycles) Google Colab GPU'da; resmi plugin ile ajan notebooku kendisi baslatir/izler/indirir, bitince colab stop. Drive mount yok (AGENTS.md) |
| cinematic-scroll-websites | Sinematik scroll sahne dili (on-demand: once `bash scripts/install-heavy.sh cinematic-scroll-websites`): tek cekim kamera, katman ayrilma, icine dalis; webde scroll motoru, videoda zaman cizgisiyle ayni dil |
| cinematic-3d-video | Kodla 3B video: Three.js sahne kare kare deterministik render, kare atlama yok (on-demand: once `bash scripts/install-heavy.sh cinematic-3d-video`); sadece kurgucu kartinda kod-render yolu secilirse, fotogercekci kurallari ezmez |
| particle-system, shader-glsl | Parcacik/shader arka plan ve efekt katmani (on-demand: once `bash scripts/install-heavy.sh webgl-animation`) |
| scroll-3d-video | 3B web sahnesi -> deterministik timeline -> kare yakalama -> 9:16 video |
| threejs-fundamentals, threejs-geometry, threejs-materials, threejs-lighting, threejs-textures, threejs-animation, threejs-postprocessing, threejs-shaders | Three.js sahne/geometri/materyal/isik/doku/animasyon/post/shader; sadece gereken alt skill acilir (scroll-3d-video ile) |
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

## Mod notlari (tek kaynak AGENTS.md)

- Fotogercekci mod ve Colab GPU yolu: AGENTS.md ilgili bolumler;
  burada tekrarlanmaz. Kaggle devre disi, secme/onerme.
- STILIZE 3B icecek dili (sadece Aura acikca isterse): sinematik 3B
  sahne gecisleri, dev tipografi + tek odak nesne, adim adim olcu
  yazisi, zengin renkler; ilham, baska markanin sahnesi kopyalanmaz.
  Ucretsiz arac: Blender/Cycles + Three.js; ucretli render yok.
- 3B web sahnesi istenirse: scroll-3d-video + gereken threejs-*
  alt skilleri; deterministik timeline, headless kare yakalama,
  once tek kare test (cam transmission headless'ta opak cikar).
