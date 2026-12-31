# Figma ↔ Blender Harmoni Hattı

Kaynak: @bachynskyi_ui öğretim reel'leri (Returno, Tennis Pro, Porsche,
Gem Scan Pro, Neural eye, Ferrari/Tripo süreç videoları) + YouTube
kanalı @bachinskyi_ui (25K abone, 148 video) başlıkları. Yöntem ve
ilkeler öğrenildi; onun metin/kompozisyon/marka/dosyası alınmaz.

## Ana ilke: önce layout, hero layout'a uyar

Onun sırası her videoda aynı: **Figma'da ilk ekran biter, sonra
Blender hero o ekrana göre üretilir.** Neden: hero'nun yeri, boyutu,
rengi ve ışık yönü layout tarafından dikte edilir; tersi yapılırsa
3D obje metinle savaşır, kompozisyon dağılır. Tek istisna: ürün/cihaz
görseli hazırsa (AI üretim/Tripo) layout onun paletine göre kurulur.

## Adım 1 — Figma: ilk ekran (hero'suz bitir)

1. Frame: web hero 1600x1000 (8:5) veya işin formatı (9:16'da
   1080x1920). Zemin rengi ilk karar: koyu lacivert/maroon/antrasit
   veya kırık beyaz; aksan rengi zeminden sonra seçilir.
2. Sıralama: logo + menü → büyük başlık (3-6 kelime) → CTA butonu →
   alt metin/istatistik. Her öğe ızgarada, hiza milimetrik.
3. **Hero boşluğu:** kadrajın %40-60'ı bilinçli boş bırakılır; hero
   ya sağ yarıda, ya başlığın arkasında/arasında, ya merkezde yüzer.
   Boşluk dikdörtgeni layout'ta işaretlenir — Blender kamerası bu
   orana göre kadrajlanır.
4. Tipografi etkileşimi planlanır: başlık hero'nun önünden/arkasından
   geçecekse katman sırası şimdiden belli olur (difference blend ile
   metinden fon kesme gibi efektler bu aşamada kararlaştırılır).
5. Renk değişkenleri: `bg`, `accent`, `text` tokenları. Aksan hex'i
   Blender malzeme rengine aynen taşınacak tek kaynaktır.
6. Cihaz ekranı varsa: telefon ekran grafiği ayrı frame'de tasarlanır
   ve PNG export edilir; Blender'da cihaz modelinin ekran
   malzemesine bu PNG bağlanır. Böylece UI iki kez çizilmez.

Neden Figma önce: tipografi ve hiyerarşi ucuz ve hızlı değişir;
render pahalıdır. Layout kilitlenmeden render almak israftır.

## Adım 2 — Köprü: Figma'dan Blender'a taşınanlar

- **Aksan rengi:** Figma `accent` hex → Blender malzeme base color.
  Malzeme parlak/cam ise renk biraz koyulaştırılır (yansıma açar).
- **Zemin rengi:** Blender dünya/zemin rengi Figma `bg` ile aynı
  veya şeffaf render (alpha) — kompozitte dikiş görünmez.
- **Hero kutusu oranı:** boşluk dikdörtgeninin en-boy oranı kamera
  kadrajını belirler; hero kutuya sığar, taşma sadece bilinçliyse.
- **Ekran PNG'si:** cihaz mockup'ında texture olarak.
- **Işık yönü:** layout'ta degrade/vurgu hangi yöndense softbox o
  yönden gelir; gölge metnin üstüne düşmez.

## Adım 3 — Blender: hero üretimi

Üç üretim yolu, işe göre seçilir:
1. **Modifier'la soyut form:** basit primitif (küp/silindir/düzlem)
   + loop cut + Simple Deform (twist/bend), Screw, Boolean,
   Displace (Clouds texture) yığını. Hızlı, benzersiz, marka riski yok.
2. **Hazır model + malzeme:** BlenderKit/CC0 model (telefon, top,
   cihaz) + kendi malzemesi. Bizde karşılığı CC0 kütüphanesi;
   lisans kontrolü zorunlu.
3. **AI/image-to-3D:** görselden model (onun Tripo/Midjourney yolu);
   bizde Hunyuan3D. Model Blender'a GLB ile girer, sahne orada kurulur.

Sahne kuralları:
- Geometry Nodes ile çoğaltma (parçacık/kristal halkası, dağılım)
  tek objeyi sahneye çevirir; animasyon Transform node'undan.
- Malzeme: cam/sıvı/metalik, tek doygun renk, yüksek yansıma.
  Mat plastik yasak (ucuz gösterir).
- Işık: softbox + rim; zemin gölgesi yumuşak/kısa veya yok.
- Kamera: layout'taki hero kutusuna kilitli; yavaş orbit/dolly
  veya sabit kamera + objenin kendi hareketi (dönüş, akış, curve
  takibi). Constraint'ler (Child Of, Track To) hareketi bağlar.
- Animasyon: 4-6 sn dikişsiz loop veya tek yönlü giriş; keyframe
  sayısı az, easing yumuşak. Web hero'sunda loop, reel'de giriş+loop.

## Adım 4 — Render ve geri dönüş

- Şeffaf fon (film transparent) + PNG sequence veya alpha'lı video;
  hero layout'un üstüne katman olarak oturur. Zemin Blender'da
  render edildiyse renk Figma `bg` ile birebir eşleşir.
- Çözünürlük: yerleşeceği kutunun 2 katı (retina keskinliği).
- Renk yönetimi: AgX; aksan rengi render sonrası Figma tokenıyla
  yan yana kontrol edilir, sapma varsa malzeme rengi düzeltilir
  (layout rengi değişmez, tek kaynak odur).

## Adım 5 — Kompozit ve motion

- Onun hattı: After Effects'te UI + 3D birleşir, geçişler ve metin
  animasyonu orada. Bizim karşılığı: Motion Studio (bang-motion/
  hyperframes/reels-factory) — katman sırası: zemin → hero →
  başlık (önde veya arkada) → etiket/CTA.
- Metin kelime kelime, yumuşak giriş; hero hareketi metin
  girişine senkron (hero dururken metin, metin dururken hero).
- Vitrin videosunda sahne 1.5-2.5 sn, kesmeler vuruşta; süreç
  videosunda adım adım ekran + numaralı adımlar (01/02/03).

## Revizyon döngüsü

1. Layout onayı (Figma frame görüntüsü) → 2. Hero tek kare testi
   (layout üstünde) → 3. Loop/motion → 4. Final.
- Renk değişimi: önce Figma tokenı, sonra malzeme; ikisi aynı
  turda güncellenir, biri unutulursa harmoni bozulur.
- Hero değişimi layout'u bozmaz: kutu oranı ve aksan sabit kaldığı
  sürece hero tak-çıkar yapılır. Formatın tekrarlanabilirliği
  buradan gelir: aynı layout iskeleti, yeni hero = yeni sahne.
- Dosya düzeni: proje başına `figma/` (frame exportları),
  `blender/` (sahne + render), `comp/` (kompozit çıktı);
  versiyonlar üstüne yazılmaz, yan yana durur.

## Bizim işlere uyarlama

- haqiqat bilim reel'i: Figma'da başlık/etiket iskeleti, Blender'da
  soyut bilim formu (parçacık küre, cam halka), motion'da birleşim.
- AI Barista kapağı/vitrin: aynı iskelet, hero sıvı/kahve tonlu form.
- Müşteri vitrini: ürün hero olabilir ama photoreal ürün işinde
  poster dili yasağı geçerli; bu hat soyut/vitrin işlerindedir.
- Marka sadece Aura açıkça yazarsa; yazılmazsa nötr iskelet.
