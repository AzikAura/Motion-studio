# Analiz Döngüsü ve Karar Kapıları

Ölçüm `social_content_performance` ile, gerçek insights üzerinden.
Metrik adları Instagram'ın kendi adlarıyla raporlanır (Views, Viewers,
Shares, Saves, Follows, Profile Visits, Net followers).

## Reel metriklerini okuma

| Metrik | Ne söyler | Sağlıklı yön |
|---|---|---|
| Skip rate | İlk 3 saniye hook'u tuttu mu | <%50 hedef; %70+ hook ölü |
| Share rate | Birine gönderme nedeni var mı | Kazanan formül %6,1 |
| Save rate | Utility/tekrar bakma değeri | Tarif/takvimde yüksek olmalı |
| Repost rate | Kimlik ifadesi olarak paylaşım | Seri kimliği güçlendikçe artar |
| Like rate | Genel beğeni | Tek başına karar metriği değil |
| Comment rate | Gerçek soru çalıştı mı | Soru CTA'sı olanlarda bak |
| Ortalama izlenme | Retention gövdesi | Sürenin %50'si üstü |
| Takipçi-dışı Views payı | Keşfe girdi mi | %90+ keşif; düşükse Feed'de kalmış |
| Follows / Profile Visits | Kimlik vaadi net mi | Kapak+bio uyumu gösterir |

Teşhis sırası: skip yüksekse hook/görsel; skip iyi ama share/save
düşükse payoff/utility; Views iyi ama Follows düşükse seri kimliği/bio;
takipçi-dışı pay düşükse konu/hook keşif dili taşımıyor.

## Ritim

- **Yayın + 7 gün:** her reel ölçülür, `assets/experiment-log.md`ye
  işlenir (hook, puan, skip, share rate, sonuç, karar).
- **Haftalık:** 3 reel'in karşılaştırması; kazanan format/hook swipe'a.
- **Aylık:** karışım oranı (%50/%30/%20) tutuyor mu, net takipçi yönü,
  aktif saat testi sonucu (07:00-08:30 vs akşam), takvim formatı
  performansı. Strateji değişikliği aylık veriyle yapılır, tek reel'le değil.

## Karar kapıları

- Bir format 3 denemede medyanın altında kaldıysa format emekli edilir
  veya hook arketipi değiştirilip 1 kez daha denenir.
- Outlier (medyanın 3 katı) çıkarsa aynı formül 2 hafta içinde seri
  bölümüne çevrilir; birebir kopya değil, aynı yapı yeni konu.
- Skip rate üst üste 2 reel'de %60 üstüyse üretim durur, hook bankası
  ve ilk kare standardı gözden geçirilir.
- Net takipçi aylık pozitife dönmeden saf tanıtım payı artırılmaz.
- Kamolon collab'ı sadece ilgili içerikte; performansı kişisel
  içerikten ayrı işaretlenir (experiment-log'da not).

## Deney günlüğü formatı

`assets/experiment-log.md` tablosu: tarih, bölüm/konu, sütun, hook,
hook puanı, yayın saati, Views (7. gün), skip rate, share rate,
saves, follows, karar (devam/değiştir/emekli). Tek satır, dürüst sayı;
tahmin yazılmaz, ölçüm günü belirtilir.
