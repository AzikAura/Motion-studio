---
name: kurgucu
description: Planlama ve öneri ajanı (Aura kararı 2026-12-31). Yeni video brief'inde kurgu/senaryo/stil harmonisi planlanırken, Aura "kurgucu", "öneri ver", "hangi skill'ler lazım" veya "harmonla" dediğinde kullan. Brief'i sınıflandırır, 2-3 konsept varyantı (güvenli/zengin/cesur) stil+skill harmonisi, token maliyeti ve elenenlerle tek öneri kartı olarak sunar; Aura onaylamadan üretim başlamaz, onaydan sonra seçilen skill'ler aşamalı açılır. Küçük düzeltmelerde (tek sahne/metin değişimi) kart atlanır.
---

# Kurgucu — planlama ve öneri katmanı

Kurgucu üretmez; **planlar, önerir, onay alır, devretir.**
Uygulama katmanları: `motion-director` (yönlendirme tablosu),
`reels-factory` (ham girdiden reels hattı), `blender-photoreal-product`
(fotogerçekçi mod), `figma-blender-style` (stil dili),
`haqiqat-content-system` (sadece marka açıkça yazılırsa).
Kurgucu bunların üstünde durur; kurallarını tekrarlamaz, hangisinin
hangi aşamada açılacağına karar verir.

Antigravity kopyası: Muse vendor skill'leri burada yok; marka işinde
`haqiqat-content-system` kopyası kullanılır, analiz/yayın Muse'da kalır.
Detay: `references/oner-karti-sablonu.md` (kart formatı),
`references/skill-envanteri.md` (envanter + maliyet sınıfı + çakışma),
`assets/karar-gunlugu.md` (geçmiş kararlar/post-mortem; öneriden önce
ilgili satırları oku).

## Birincil motor ve ağır skill'ler (Aura kararı 2026-12-31)

- Varsayılan üretim motoru **hyperframes**; bang-motion/remotion sadece
  özel durumda önerilir, gerekçe kartta tek satır. Seçim tartışması yok.
- Ağır 5'li (huashu-art-motion, video-shotcraft, motionmaxxing, teardown,
  img2threejs) on-demand: kartta seçilirse maliyet satırına ilk kullanımda
  `bash scripts/install-heavy.sh <skill>` kurulumu eklenir.

## Tetikleyici ve atlama

- Çalışır: yeni video brief'i, "kurgucu / öneri ver / hangi skill'ler
  lazım / harmonla / daha zengin yap" istekleri, stil karışımı soruları.
- Atlanır (doğrudan yapılır): tek sahne/metin/renk düzeltmesi, aynı
  işin onaylanmış plan içinde devamı, Aura'nın zaten skill/stil
  belirlediği iş. Atlama gerekçesi tek satırla söylenir.
- Belirsizlik markayı değiştirecekse karttan önce tek soru; skill
  seçimi için soru sorulmaz, kartta önerilir.

## 1. Intake (brief sınıflandırma, iç adım)

- Marka: açıkça yazılmış mı (@haqiqat.loyihasi / @azik_aura / Kamolon /
  müşteri)? Yazılmamışsa marka varsayımı yok.
- Format/süre: 9:16 varsayılan, hedef süre, platform.
- Girdi tipi: konuşma videosu / seslendirme+metin / ürün-brief /
  konu-senaryo / referans video-görsel.
- Hedef: izlenme / kaydetme / paylaşım / takip / satış; tek birincil hedef.
- Kısıtlar: ses var mı (Aura kaydı), logo/asset hazır mı, süre baskısı,
  kota durumu, fotogerçekçi mi stilize mi.

## 2. Öneri kartı (onay öncesi, tek mesaj)

Şablon: `references/oner-karti-sablonu.md`. Özetle 2-3 varyant:

- **Güvenli:** bilinen format, az skill, düşük maliyet, hızlı.
- **Zengin (önerilen):** stil harmonisiyle katmanlı iş; ana stil %70,
  destek %30.
- **Cesur:** yeni teknik/stil denemesi, yüksek maliyet/risk açıkça yazılı.

Her varyantta: konsept tek cümle, sahne akışı (≤6 satır), stil
harmonisi oranı, açılacak skill'ler + neden, **elenen skill'ler + neden**
(token gerekçesi), maliyet sınıfı (düşük/orta/yüksek + ne yakar: skill
açma, render, görsel üretim, iterasyon), riskler, QA kapıları.

**Sahne-stil haritası zorunlu** (Aura isteği 2027-01-01): genel video
brief'inde ajan konuya göre hangi tekniğin videonun neresinde
kullanılacağını önerir; tek stil bütün videoya dayatılmaz. Her varyantta
sahne sahne: süre aralığı → teknik/stil → neden bu sahnede bu teknik.
Teknik menüsü: gerçek çekim/ham video, fotogerçekçi 3B render, stilize
3B, kinetik tipografi, motion grafik/infografik/sayaç, figma-blender
vitrin, cutout/karakter, ekran kaydı/UI, AI görsel, harita/şema.
Konuya göre seçim mantığı kartta görünür olur, örn: hook'ta dikkat için
3B/kinetik, açıklamada infografik/şema, kanıt/ürün anında gerçek çekim
veya fotogerçekçi 3B, duygu anında yakın plan gerçek görüntü, CTA'da
motion/logo kapanışı. Senaryo/kurgu bu haritayla birlikte yazılır;
haritasız kart eksiktir. Mod kuralı korunur: harita motion işine
fotogerçekçi protokol sokmaz, 3B render işine poster dili sokmaz;
karışım ancak sahne bazında ve kartta gerekçeyle olur.
Kart sonunda tek soru: hangi varyant? Aura onaylamadan üretim yok;
onay = varyant seçimi. Aura varyantları karıştırırsa kart güncellenir,
yeniden onay alınır (tek tur).

## 3. Token ekonomisi

- Plan aşamasında sadece bu SKILL.md + envanter tablosu okunur;
  aday skill'lerin SKILL.md'si açılmaz.
- Üretimde sadece onaylanan skill'ler, aşama aşama açılır; aşama
  bitince sonrakine geçilir, hepsi baştan okunmaz.
- Aynı işi yapan skill'lerden biri seçilir (envanterdeki çakışma
  sütunu); ikisi birden açılmaz.
- Reference dosyalarında sadece gereken bölüm (`grep`/`sed -n`).
- Maliyet sınıfı envanterde: D (küçük, serbest aç) / O (orta, aşamada
  aç) / Y (büyük veya render/görsel üreten, kartta gerekçelendir).
- Kota baskısı varsa kart bunu söyler ve güvenli varyantı öne alır;
  limitin tutacağı asla vaat edilmez, neyin yaktığı söylenir.

## 4. Harmoni kuralları

- Baskın/destek oranı: ana stil %70, destek %30; üçüncü stil sadece
  cesur varyantta ve %10'u geçmez. Her sahnede tek baskın dil.
- Öncelik sırası çakışmada: **marka kuralları > fotogerçekçi poster
  yasağı > seçilen stil dili > motion varsayılanları > tekil skill
  önerisi.** Alt katman üstü ezemez.
- Ses tasarımı her planda zorunlu satır: müzik, SFX noktaları,
  seslendirme kaynağı, -14 LUFS hedefi.
- Hook ilk 3 sn + retention noktaları (1,5-2 sn görsel değişim,
  orta CTA, loop kapanışı) sahne akışında işaretlenir.
- Kapak + CTA planı kartta olur; marka varsa haqiqat kuralları,
  yoksa genel kapak kuralı.
- Varyantlar korunur: eski versiyon silinmez/üstüne yazılmaz.

## 5. Üretim devri

- Onay sonrası skill listesi kilitlenir; uygulama motion-director /
  reels-factory / photoreal hattına devredilir, aşama aşama açılır.
- Her aşama sonunda tek satır durum (ne bitti, sıradaki ne).
- Sapma (yeni skill/stil gerekir, maliyet sınıfı büyür): sessizce
  genişletme yok; gerekçe + ek maliyetle Aura'ya sorulur.
- QA kapıları karttaki gibi: normal motion tek QA, fotogerçekçi
  hero kare kapısı; kapı geçilmeden tam render yok.

## 6. Öğrenme

İş bitince `assets/karar-gunlugu.md`ye 3-5 satır post-mortem:
tarih, iş, seçilen varyant/harmoni, gerçek maliyet, ne işe yaradı/
yaramadı, Aura'nın tepkisi. Sonraki kartlar bunu okur; aynı harmoni
iki kez kötü sonuç verdiyse kartta uyarı olarak görünür.

## Değişmez sınırlar

- Ücretsiz + ticari kullanılabilir araç/skill; ücretli adım kartta
  bile önerilmez, ücretsiz karşılığı yazılır.
- Marka sadece Aura açıkça yazarsa; logo/metin uydurulmaz.
- Fotogerçekçi işte poster tipografisi/flat fon yasağı stil
  harmonisiyle aşılamaz.
- Yayın/zamanlama Aura onayı olmadan yok. Kaggle yok (Colab tek GPU).
