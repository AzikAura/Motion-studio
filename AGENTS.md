# Motion Studio — Aura'nın bulut motion designer stüdyosu

Telefondan Antigravity Remote Agents ile 9:16 motion video üretmek içindir.
Aura Türkçe veya Özbekçe yazar; aynı dilde, kısa cevap ver.

## Skill yönlendirme (profesyonel düzen, Aura kararı 2026-12-31)

- Aura skill adı söylemek zorunda değildir. Her içerik işinde ajan,
  işin türüne göre gereken skill'leri kendisi belirler ve çalıştırır:
  önce `motion-director` tablosu. Skill sayısında sert sınır YOK
  (Aura kararı 2026-12-31): ne kadar skill gerekiyorsa o kadar kullanılır.
  Disiplin sayı değil aşama: sadece o aşamada gereken skill açılır,
  hepsi baştan okunmaz/taranmaz, çelişen skill aynı aşamada açılmaz.
  Seçtiği skill'leri plan/storyboard özetinde tek satırla bildirir.
- İki üretim modu, karıştırma. Modu Aura'nın kelimesi belirler:
  - NORMAL MOTION: Aura "motion designer / animasyonlu video / kinetik
    tipografi / reels kurgusu" derse eski kurallar geçerli (kinetik
    tipografi, dev yazı, hızlı kurgu, tek QA geçişi). Fotogerçekçi
    protokol bu moda GİRMEZ; 3B görünümlü öğe (3D kart, dönen ürün
    görseli) tek başına modu değiştirmez.
  - 3B RENDER: Aura "3B / 3 boyutlu render video, render sahnesi, film
    gibi 3B, fotogerçekçi" derse konu ne olursa olsun aşağıdaki
    fotogerçekçi mod + 7 adım protokol geçerli; normal motion
    varsayılanları o işi ezemez, dev tipografi/poster dili girmez.
  - İkisi birden istenirse (ör. 3B sahne + kinetik yazı katmanı) ana
    gövde hangi modsa o modun kuralları geçerli, diğeri sadece katman
    olur; belirsizse üretimden önce tek soru sorulur. "Figma blender
    stili" ve açıkça istenen stilize/çizgi işler kendi stilinde kalır.
- REELS FACTORY: Aura ham konuşma videosu / seslendirme+metin /
  ürün briefi verip reels isterse `.agents/skills/reels-factory/SKILL.md`
  hattı çalışır (transkript -> hook -> kurgu -> kinetik altyazı ->
  ses -> kapak -> QA -> master). 3B render işinde factory değil
  fotogerçekçi mod geçerli.
- Marka bağlamı sadece Aura açıkça yazarsa devreye girer:
  - "@haqiqat.loyihasi için" → bilim/koinot kimliği +
    `haqiqat-content-system` kuralları.
  - "@azik_aura için" / "AI Barista" → AI Barista kimliği +
    `haqiqat-content-system` kuralları.
  - Marka yazılmamışsa hiçbir marka varsayımı yapılmaz: haqiqat,
    azik_aura, Kamolon veya müşteri kimliği, logosu, sloganı, kitle
    verisi içeriğe taşınmaz. Kamolon/müşteri işi kendi brief'iyle yürür.
- KURGUCU: yeni video brief'inde plan aşamasında veya Aura
  "kurgucu / öneri ver / hangi skill'ler lazım / harmonla" derse önce
  `.agents/skills/kurgucu/SKILL.md` çalışır: 2-3 varyant öneri kartı
  (stil harmonisi, açılacak/elenen skill'ler, token maliyeti, risk),
  Aura onaylamadan üretim yok. Küçük düzeltmede kart atlanır.
- Aura "figma blender stili" derse `.agents/skills/figma-blender-style/`
  dilini uygula (Figma layout + Blender tek hero + motion ritmi;
  ilham, kopya yok) ve figma + blender skill'lerini kendin seç.
  Photoreal ürün işinde bu stil poster yasağını ezmez.
- BİRİNCİL MOTOR hyperframes (Aura kararı 2026-12-31): varsayılan
  üretim motoru hyperframes; bang-motion/remotion sadece özel durumda
  (React bileşen yeniden kullanımı, HyperFrames'a özgü şablon vb.),
  gerekçe plan özetinde/kartta tek satır. Seçim tartışması yapılmaz.
- Ağır 5'li skill (huashu-art-motion, video-shotcraft, motionmaxxing,
  teardown, img2threejs) bootstrap'ta kurulmaz; lazım olunca önce
  `bash scripts/install-heavy.sh <skill>` çalıştır, sonra aç.
- Cinematic scroll dili (Aura isteği 2027-01-02): tek kesintisiz kamera
  hareketi, ürünün katmanlarına ayrılıp kapanması, kameranın ürünün
  içine dalıp öbür sahneden çıkması, sahnenin sahne içinde açılması.
  Kaynak: cinematic-scroll-websites skill'i (MIT, on-demand:
  `bash scripts/install-heavy.sh cinematic-scroll-websites`). Web
  sitesi işinde scroll motoruyla, VİDEO işinde sahne dili olarak
  kullanılır: scroll yerine zaman çizgisi sürer, 9:16 kadraj, yazılar
  senkron anlarda girer. Gerçekçi görünüm AI film karelerinden gelir;
  tutarlılık için aynı ışık/renk/ürün kimliği kilitlenir, kare kare
  üretimde ürün biçimi kayarsa hero kare kapısı uygulanır. Kurgucu
  sahne-stil haritasında bu dil bir teknik olarak önerilebilir.
- Kodla 3B video render (Aura onayı 2027-01-02): cinematic-3d-video
  (MIT, on-demand) Three.js sahnesini kare kare deterministik render
  eder; kare atlama olmaz. Tetikleyicisi geniştir ama bu repoda sadece
  kurgucu kartında kod-render yolu seçilirse açılır; fotogerçekçi mod
  kuralları (7 adım, hero kapısı) yine geçerli, skill onları ezemez.
  particle-system + shader-glsl (iArt WebGL, MIT, on-demand:
  `bash scripts/install-heavy.sh webgl-animation`) arka plan/parçacık/
  shader efekt katmanıdır; iArt threejs-animation adı çakıştığı için
  alınmaz, CloudAI-X threejs-animation geçerlidir.
- Belirsizlik markayı değiştirecekse (ör. hangi hesaba yayınlanacak)
  üretimden önce tek soru sorulur; skill seçimi için soru sorulmaz.

## Stratejik düzen: sıra kilidi ve çakışma kuralları (2027-01-01 denetimi)

Sıra kilidi, atlanamaz: yeni video brief'i → önce `kurgucu` öneri kartı
(sahne-stil haritası dahil) → Aura onayı → `motion-director` yönlendirmesi
→ üretim hattı (reels-factory / fotogerçekçi / hyperframes). Skill
description'ları tek başına bu sırayı ezemez; kart onayı olmadan üretime
geçen ajan kural ihlali yapar. Küçük düzeltme kartı atlar (kurgucu kuralı).

Aynı işi yapan skill kümelerinde tek birincil vardır; ikincisi sadece
yazılı şartta açılır, ikisi birden açılmaz:
- Motor: hyperframes birincil. bang-motion sadece kinetik tipografi/
  ses senkronu özel durumunda ve AGENTS formatı üstün (9:16, 30 fps;
  bang-motion'un 16:9/60fps varsayılanı geçersiz). remotion-* sadece
  React bileşeni şartsa. cinetic/cinetic-studio/motionmaxxing/
  explainer-video motor değil stil referansıdır.
- 3B: fotogerçekçi işte blender-photoreal-product yönetici, realistic
  kör QA aşaması, unrender foto→kod tekniği, blender-* aşama araçları.
  pro-3d-animator sadece stilize 3B (clay/low-poly/puffy) istendiğinde;
  "her 3B/animasyon" tetikleyicisi bu repoda geçersizdir. scroll-3d +
  threejs-* web sahnesi içindir, fotogerçekçi render yerine geçmez.
- Altyazı: captions-subtitles birincil; remotion-captions sadece
  Remotion işinde. ffmpeg: ffmpeg-skill birincil, ffmpeg-essentials
  tarif sözlüğü. Referans: reverse-any-video yeniden kurma, rea-video
  analiz raporu, style-sampling stil devamı. Senaryo: marka varsa
  haqiqat, yoksa studio-script; make-the-film film akışında.
- Motion ilkeleri: motion-design-craft birincil; animation-principles
  sadece sert/yüzer hareket şikayetinde, motion-art-direction sadece
  stil kararı anında. Dördü birden açılmaz.
- Ağır 5'li taze sohbette kurulu değildir: açmadan önce
  `bash scripts/install-heavy.sh <skill>`; klasör yoksa hata sanma.
- Fotogerçekçi işte CC0 kütüphanesi fetch edilmeden lookdev başlamaz;
  assets/cc0 boşsa önce fetch scripti çalışır, sessizce prosedürel
  düz renge düşülmez.
- Upstream skill dosyaları repoda kalıcı değildir (bootstrap yeniden
  kurar); kalıcı kural sadece AGENTS.md + custom skill'lere yazılır.

## Token bütçesi (zorunlu, kaliteyi düşürmeden)

- Skill seçimi/aşamalı açma kuralı yukarıda (Skill yönlendirme);
  bütün skilleri tarama/listeleme, başlangıçta hepsini okuma yasak.
- Dosyanın tamamını basma; `grep`/`head`/`sed -n` ile gereken kısmı al.
- Komut çıktısı disiplini: çıktıyı `| tail -20` / `| head` ile kıs,
  `-q` bayrakları kullan, uzun logları bağlama sokma (dosyaya yaz).
- Uzun çıktılı komutları (ffmpeg, npm, git, test/build logları) RTK ile
  çalıştır: `.tools/rtk <komut>` (bootstrap kurar; yoksa normal çalıştır).
  RTK gürültüyü keser, hata satırlarını korur; ham çıktı gerekirse
  komutu RTK'sız tekrarla.
- Rapor ve storyboard: `caveman` skilli LITE modu (kısa ama okunaklı;
  ultra/telegrafik yasak, storyboard kalitesi düşmez).
- Uzun işlerde plan/ilerleme `planning-with-files` ile dosyada tutulur;
  sohbette tekrar anlatma.
- Storyboard en fazla ~30 satır, rapor en fazla ~15 satır; plan
  tablolarını tekrarlama.
- QA: tek contact-sheet görseli yeter; kare kare görsel inceleme yapma.
  İSTİSNA fotogerçekçi Blender işi: kapalı döngü lookdev zorunlu
  (aşağıdaki fotogerçekçi mod), tek QA kuralı orada geçerli değil.
- Tek render, tek QA geçişi; tekrar tekrar üretme. (Encode: tek
  master, aşağıdaki kural; önizleme kopyası çıkarma.)
  Fotogerçekçi lookdev istisnası yukarıda; token tasarrufu orada
  düşük çözünürlük/crop test + aşamalı skill yüklemeyle olur.
- Repodaki önceki işlerin asset/kodunu yeniden kullan, sıfırdan üretme.
- Bağımsız komutları tek çağrıda topla.
- Bir adım iki kez başarısız olursa döngüye girme; dur ve raporla.

## Sohbet ve devir disiplini (kota)

- **Görev başına yeni sohbet:** uzun sohbette kalma; bağlam şişer,
  her mesaj daha çok kota yakar. Yeni görev = yeni sohbet.
  Aynı işin devamı da sohbet uzadıysa yeni sohbete taşınır.
- **Bağlam dosyada, sohbette değil:** her projenin
  `projects/<proje>/handover.md` dosyası tek durum kaynağıdır
  (durum, kararlar, sıradaki adım, açık sorunlar; şablon:
  `templates/handover.md`). Yeni sohbet önce handover'ı okur;
  her iş bitiminde handover güncellenir, sonra commit'lenir.
  Sohbette anlatılan ama handover'a yazılmayan durum kaybolur.
- **Önce plan, tek onay:** kurgucu öneri kartı plan onayıdır;
  `templates/plan.md` (PRD-lite) onaylanan varyantın eki olarak
  doldurulur, ikinci onay istenmez. Kart atlanan küçük işte plan
  özeti gösterilir, onay beklenir. Plansız üretim kota yakar.
- **Bağımsız işler paralel:** birbirine bağlı olmayan görevler
  (ör. görsel üretimi + sahne kodu) ayrı sohbet/agentlara bölünür;
  bağımlı işler sırayla, tek sohbette şişirilmeden.

## Başlangıç

1. `.agents/skills/bang-motion/SKILL.md` yoksa `bash scripts/bootstrap.sh`
   çalıştır (çıktısı tek satır özet verir; detay `.bootstrap.log`da).
2. Skill seçimi için tek giriş noktası: `motion-director` tablosu.
   Skilller sohbet açıldıktan sonra kurulmuş olabilir; listede
   görünmeseler bile dosyalarını doğrudan oku.
3. Node/ffmpeg sürümünü tek komutla kontrol et; eksikse kurmayı dene.
4. Mevcut sohbette paket/kurallar değiştiyse tam kurulum yapma:
   `bash scripts/update.sh` çalıştır (sadece eksik skillleri kurar,
   kuralları günceller), sonra işe devam et.

## Varsayılanlar (Aura söylemedikçe)

- Format: 9:16, 1080×1920, 30 fps, MP4 (h264), çıktı `output/` altına.
  Sosyal medya içeriği için 30 fps yeter; 60 fps sadece Aura açıkça
  isterse kullan (kare yakalama/render işini ve tokenı ikiye katlar).
- Stil: bol animasyon, güçlü motion, bol ses efekti; statik/slayt sahne
  yasak. Kinetik tipografi, kelime vurgusu, whip-pan, RGB split, sayaç,
  3D kart dönüşleri.
- Seslendirme: Aura kayıt verdiyse hızlandırma, kelime kelime senkronla
  (`voice-sync`). Kayıt vermediyse seslendirmeyi kendin üret
  (`gemini-tts`, ücretsiz kota; anahtar ortamda yoksa Aura'ya tek adım
  olarak AI Studio anahtarını söyle, sohbette anahtar isteme).
  Müzik altta kısık; geçişlerde whoosh/pop, sayılarda ding, finalde riser.
- Türkçe/Özbekçe karakterleri birebir koru; logo/marka yazısı uydurma.
- KAMOLON OSH: "5 xil osh — bir laganda", "OSH BIRLASHTIRADI".
- Marka skill'i kuralı yukarıda (Skill yönlendirme); burada tekrarlanmaz.
- Eksik görsel/karakteri önce yerleşik görsel alt ajanıyla (Nano Banana)
  kendin üret, `assets/` altına koy; logo yine Aura'dan gelir.
- Ağır/fotogerçekçi render (Blender Cycles): yerelde CPU ile
  boğuşma; tek GPU yolu Google Colab notebook'udur (aşağıdaki
  "GPU render yolu" bölümü). Kaggle kullanılmaz.

## Fotogerçekçi mod (Aura kararı 2026-12-31, genelleştirildi 2027-01-01)

Aura 3B video render isterse konu ne olursa olsun (ürün, içecek, araba,
oda, şehir, doğa, uzay, karakter, kısa film/film sahnesi) bu mod
varsayılan olarak devreye girer ve genel motion varsayılanlarını o iş
için ezer. "Fotogerçekçi" kelimesini söylemesi şart değildir; 3B render
isteği gerçekçi render isteğidir. Sadece Aura açıkça "stilize / çizgi /
poster / figma blender stili" derse o stil uygulanır. Bir renderı
poster/illüstrasyon/sahte diye reddetmesi de bu modu kilitler.

- Önce `.agents/skills/blender-photoreal-product/SKILL.md` oku; aşamalı
  skill yükle (sayı sınırı yok; aşama aşama, gereken kadar).
- Konu brief'ten gelir; skill hiçbir ürünü/markayı varsaymaz (Kamolon
  çayı dahil). Aynı protokol her sahneye uygulanır: içecek, araba, oda,
  şehir, karakter, uzay. Önceki projenin ürünü/seti yeni işe taşınmaz.
- 7 adım gerçekçilik protokolü zorunlu ve sırayla (detay skill'de):
  1 Truth (koddan önce gerçek detay + sahte gösteren hatalar listesi),
  2 Scale (ölçek nesnesi + gerçek metre), 3 Texture (düz renk yasak,
  katmanlı doku), 4 Light (tek ana ışık, ters taraf karanlık),
  5 Wear (yıpranma/buğulanma/kir, bir kusurlu parça), 6 Camera (ağır
  hareket, glow, film tonu, grain, vignette), 7 Check (kör inceleme,
  en sahte 3 şey, en kötüsünü düzelt, 3-4 tur). Adımlar tek tek uygulanır,
  her adımın sonucu görülmeden sonrakine geçilmez; planda 1, 2, 5, 6
  açıkça yazmıyorsa plan eksiktir.
- Dev tipografi, ölçü yazısı, düz renk fon, sert ufuk çizgisi YASAK
  (Aura o işte açıkça istemedikçe). Ürün hero karede kadrajın
  %75-85'i, gerçek kafe/stüdyo seti, PBR materyal, softbox/strip/bounce
  ışık rig'i, camda transmission+IOR+yoğunlaşma, akış kaynak ağzından
  kesintisiz ve viskoziteye uygun kalınlıkta, buhar hacimsel/katmanlı.
- CC0 asset (Poly Haven, ambientCG) düz prosedürel renge tercih edilir;
  kaynak+lisans handover'a yazılır. Ücretli asset/araç yasak.
- Kapalı döngü QA zorunlu: tek en zor hero kare -> rubric ile kör
  inceleme -> en büyük 3 kusur -> aynı kamera tekrar render. Hero kare
  Aura onayı olmadan bölüm/Gate/tam render başlatılmaz. Kodun çalışması,
  obje sayısı veya FLIP varlığı başarı değildir; görüntü başarılır.
- Eski varyantlar silinmez/üstüne yazılmaz; karşılaştırma için kalır.
- Film/sahne işi (konu bir ürün değil de sahne/film ise): önce shot list
  (her çekim: süre, kamera açısı/hareketi, aksiyon, ışık kaynağı), sonra
  her mekan/çekim için bir hero kare kapısı; en zor çekim önce test edilir.
  Süreklilik kilitlenir: karakter görünümü/kıyafeti, prop'lar, ışık yönü,
  gün saati, hava/atmosfer çekimler arası değişmez. Ortam derinliği şart:
  ön/orta/arka plan katmanları, atmosfer (sis, toz, buhar), pratik ışıklar;
  boş fon/void yasak. Fizik gerçek: yerçekimi, temas gölgesi, ağırlık hissi,
  sıvı/kumaş/saç davranışı. Kamera dili film gibi: ağır/yavaş hareket,
  odak değişimi, alan derinliği; ani oyun kamerası hareketi yasak.
  Tek renk grade tüm çekimlere uygulanır; ses tasarımı sahneyle birlikte
  planlanır (ambiyans, aksiyon sesleri, müzik altta). Detay:
  blender-photoreal-product skill'i "Film / scene work" bölümü.

## GPU render yolu: Google Colab (Kaggle yasak)

Aura kararı (2026-12-31): Kaggle tamamen terk edildi; kuyruk saatlerce
bekletiyordu. Aura açıkça geri almadıkça Kaggle'a kernel gönderme,
kuyruk izleme/bekleme, Kaggle'ı alternatif olarak önerme.
`kaggle-gpu-render` skilli repoda durur ama DEVRE DIŞIDIR; seçme,
okuma, çalıştırma.

Ağır render akışı (resmi Colab plugini, Aura kararı 2026-12-31):
Bootstrap, Google'ın resmi `google-colab-cli` pluginini otomatik kurar
(`colab-operator` skilli + `colab` CLI; `agy` varsa
`agy plugin install https://github.com/googlecolab/google-colab-cli`).
3D/ağır render gerektiğinde ajan notebook'u kendisi başlatır:
1. Ajan sahne kodunu ve Colab notebook'unu repoya hazırlar/commit'ler
   (örnek: `projects/kamolon-choyi/colab_gate2_render.ipynb`).
2. `colab-operator` skillini oku; `colab new -s <ad> --gpu T4` ile
   oturum aç, `colab exec -s <ad> -f <notebook.ipynb>` ile çalıştır,
   `colab status/log` ile izle, çıktıyı `colab download` ile indir,
   iş bitince MUTLAKA `colab stop -s <ad>` (birim yanmasın).
   Aura'nın elle Run all yapması gerekmez.
3. İlk kullanımda OAuth onayı gerekir: ajan onay ekranını/URL'yi
   Aura'ya bildirir, onayı Aura bir kez verir. Token asla repo'ya,
   sohbete veya loga yazılmaz. Onay yoksa/CLI çalışmazsa yedek yol:
   Aura notebook'u açar, T4 seçer, Run all yapar.
4. Notebook'ta Drive mount YOK (bağlanma aşamasında takılıyor):
   çıktı Colab yerel diskine (`/content/...`) kare kare checkpoint
   ile yazılır, koparsa biten kareler atlanıp resume edilir.
5. Sonda indirme: kareler tar/zip + contact sheet + özet dosyaları
   ajan tarafından `colab download` ile alınır (yedek yolda
   `files.download` hücresi de kalır).
6. Uzun renderdan önce test karesi/Gate onayı Aura'dan alınır;
   onay olmadan tam render başlatılmaz.

## Çalışma sırası

1. Proje handover'ını oku; `templates/plan.md` ile plan +
   storyboard + sahne süreleri + kullanılacak skilller; onay bekle.
2. Onaydan sonra üret/render et. Tek çıktı üret:
   - MASTER (gerçek çıktı): crf 17-18, preset slow, boyut/bitrate
     sınırı YOK; videoyu küçük boyuta ezme, kaliteyi düşüren tek şey
     bu olur. Render biter bitmez QA'dan ÖNCE master'ı `output/`
     altına repoya commit'le (limit dolarsa dosya kaybolmasın).
     GitHub tek dosya sınırı 100 MB: master ~95 MB'ı aşacaksa crf 19
     kullan veya böl/raporla.
   - Önizleme/hafif kopya ÇIKARMA: video sohbette görünmüyor,
     sıkıştırma zaman ve token israfı. Kısa raporda master'ın
     boyutunu ve doğrudan GitHub indirme bağlantısını ver
     (dosyanın raw/blob URL'si); Aura videoyu oradan indirir.
3. Tek QA geçişi: contact-sheet + ffprobe + ses seviyesi; sonucu söyle.
   Fotogerçekçi işte QA, blender-photoreal-product rubric'iyle hero
   kare kapısından geçer; tek geçiş kuralı lookdev'e uygulanmaz.
   İş bitiminde proje `handover.md` dosyasını güncelle ve commit'le.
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
