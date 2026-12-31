# Trend ve Rakip Analizi — Ücretsiz Protokol

Kural: scraping servisi, ücretli API, ToS'a aykırı otomasyon yok.
Sadece herkese açık profil verisi + arama + kendi insights'ımız.

## Araçlar (ücretsiz)

- Instagram connector CLI (`/opt/hatch/bin/instagram-cli`): public profil
  ve gönderi okuma, kendi hesabımızın insights'ı.
- `social.search`: platformlarda konu/format taraması.
- Vendor skill'ler: `competitor-analysis`, `viral-reverse-engineering`
  (metodoloji için; ücretli araca yönlendiren adım atlanır).

## Rakip/outlier protokolü

1. **Küme seç:** 5-10 hesap — Özbekçe bilim, barista/içecek, AI içerik.
   Takipçi büyüklüğü benzer veya bir kademe üstü.
2. **Baseline çıkar:** her hesabın son ~20 reel'inde medyan Views.
3. **Outlier işaretle:** medyanın 3 katı üstü Views alan reel outlier'dır.
   Konu, hook ilk cümlesi, format, süre, kapak metni not edilir.
4. **Formülü ayır, içeriği kopyalama:** outlier'ın hook arketipi ve
   yapısı alınır; konu Aura'nın sütunlarına uyarlanır. Başkasının
   videosu/görseli kullanılmaz, watermark kaldırılmaz.
5. **Kendi veriyle karşılaştır:** aynı formül bizde çalıştı mı?
   (swipe.md + experiment-log). Çalışmadıysa neden: hook mu, görsel mi,
   saat mi?

## Trend kontrolü (konu seçiminde)

- Konu son 2-4 haftada yükseliyor mu, yoksa doymuş mu?
- Ses/format trendi kullanılacaksa içerik trendin üstüne değil,
  trend içeriğin taşıyıcısı olur; hook yine soru/utility.
- Mevsimsel takvim: hava, bayram, gökyüzü olayı, meyve mevsimi —
  aylık içecek takvimiyle eşleştir.
- Trend Aura'nın sütunlarına uymuyorsa atlanır; sayfa kimliği trendden
  önemli.

## Çıktı formatı (kısa)

Her analizde: 3 outlier örneği (hesap, konu, hook, medyana oran),
1 uygulanabilir formül, 1 konu önerisi sütunuyla birlikte.
Uzun rapor değil, karar üreten özet.
