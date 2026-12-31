# Stil Kılavuzu — Figma + Blender Dili

Kaynak: @bachynskyi_ui vitrin reel'leri (2026-12) + tasarım
carousel'leri. İlham amaçlı sentez; birebir kopya yok.

## Tasarım dili (Figma tarafı)

- **Tek hero, tek mesaj:** her sahne bir landing hero'su. Bir büyük
  başlık (3-6 kelime), bir alt satır, bir CTA rozeti. Fazlası yok.
- **Boşluk lükstür:** kadrajın %50+'si boş/negatif alan. 3D form
  boşluğun içinde yüzer, metne değmez.
- **Izgara disiplini:** 12 sütun mantığı; metin solda veya merkezde,
  hero sağda/merkezde; hizalar milimetrik, rastgele öğe yok.
- **Tipografi:** grotesk sans, sıkı harf aralığı (-2%), başlık
  gövdenin 6-10 katı; küçük caps etiketler (letter-spacing +%10);
  sayı/istatistik vurgusu (150+, 2.7s gibi tek somut sayı).
- **Renk:** nötr zemin (kırık beyaz veya koyu antrasit) + tek doygun
  aksan (asit yeşili, parlak kırmızı, elektrik mavisi). Aksan rengi
  3D formun malzemesinden gelir, metin nötr kalır.
- **Hiyerarşi:** göz önce 3D forma, sonra başlığa, sonra etikete
  gider. Görsel gürültü = kayıp dikkat (onun carousel dersi).

## Blender hero dili

- **Form:** soyut tek obje — sıvı kütle, parçacık bulutu/kapsülü,
  cam halka, metalik düğüm, çatlak küre, tüylü/yumuşak küre,
  kristal üçgen. Ürün değil, duygu objesi.
- **Malzeme:** parlak/cam/sıvı metal; yüksek yansıma, doygun tek
  renk, yumuşak degrade. Mat plastik görünüm yasak.
- **Işık:** stüdyo softbox + rim light; form zeminden ayrılır,
  gölge yumuşak ve kısa. HDRI ile gerçek yansıma.
- **Kamera:** yavaş orbit veya sabit + formun kendi dönüşü/akışı;
  hafif dolly-in. Ani kamera hareketi yok, premium sakinlik.
- **Loop:** form 4-6 sn'de dikişsiz döner/akış tekrarlar.

## Motion dili

- **Ritim:** sahne başına 1.5-2.5 sn, kesmeler müzik vuruşunda;
  5-7 hero sahnesi = 10-15 sn vitrin.
- **Geçiş:** sert kesme veya formun büyümesiyle match-cut;
  süslü wipe yok. Metin kelime kelime, aşağıdan yumuşak giriş.
- **Hook:** ilk karede kontrast (önce/sonra, kalabalık/sade,
  soru) + yüz/insan ölçeği mümkünse. İlk 3 sn'de vaat net.
- **CTA:** kalıcı tek satır rozet (üstte), tek kelime anahtar;
  sahneler akarken CTA değişmez.

## Konu işleme

- **Before/after:** kalabalık/eski → sade/yeni kontrastı ana motor.
- **Vitrin:** her sahne ayrı proje/ürün/fikir; açıklama yok,
  gösterim var. "Anlatma, göster."
- **Süreç videosu:** 3 adım numaralı (01/02/03), her adım tek
  ekran, sonunda before/after + tek CTA.
- **Lead-magnet:** yorum anahtarı + dosya/şablon vaadi; bizde
  karşılığı: tarif kartı, takvim, şablon gibi gerçek değer.

## Üretim reçetesi

1. **Figma:** 1080x1920 frame (9:16) veya 1920x1080 hero;
   başlık/etiket/CTA katmanları; renk tokenları tek aksan + nötr.
   Figma bağlıysa frame orada, değilse aynı ölçüler kodda.
2. **Blender:** tek hero obje, Cycles, şeffaf fon (film transparent),
   1080x1080+ kare render veya 4-6 sn loop; softbox + rim rig,
   HDRI yansıma, AgX. Ağır iş Colab, kural aynı.
3. **Kompozit/motion:** hero PNG/sequence Figma layout'un üstüne;
   metin animasyonu kelime bazlı; kesmeler vuruşta; -14 LUFS.
4. **QA:** boşluk oranı, tek aksan, metin okunurluğu (telefon
   boyutunda), form kenar kalitesi, loop dikişi, marka kuralı.

## Sınırlar

- Onun marka/metin/kompozisyonu kopyalanmaz; dil ve ilkeler alınır.
- Photoreal ürün işinde poster dili kullanılmaz (photoreal mode).
- Marka sadece Aura açıkça yazarsa; yoksa nötr vitrin.
