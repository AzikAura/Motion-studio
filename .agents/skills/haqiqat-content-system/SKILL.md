---
name: haqiqat-content-system
description: Orchestrator for Aura's @haqiqat.loyihasi Instagram content system (Uzbek AI-barista + drink-science Reels). Use for topic/idea generation, hook writing and scoring, reel scripting, CTA/caption/cover, trend and competitor analysis, content calendar, and performance review for this account. In Motion Studio it routes production to motion-director and the pack's script/editing skills; strategy, analytics and publishing stay with Muse. Account context, Uzbek hook bank, script templates and the experiment log live in this skill's references/ and assets/.
---

# Haqiqat Content System — @haqiqat.loyihasi

Aura'nın kişisel AI-barista markası. Sayfa Özbekçe bilim/koinot kitlesinden
içecek bilimine köprüleniyor; Kamolon kimlik değil, sadece ilgili içerikte
bazen etiket/collab. Her görevde önce `references/account-profile.md` oku
(tek seferlik bağlam; her seferinde promptla anlatma).

## Değişmez kurallar

1. **Kişisel marka:** Sayfa Aura'nındır. Kamolon bio'da/kimlikte yok; sadece
   içerik gerçekten bardaysa etiket veya collab. Menüde olmayan deney içeceği
   menüdeymiş gibi sunulmaz.
2. **AI etiketi:** Gerçekçi AI üretimi içerikte Instagram AI-info etiketi
   açılır. AI görsel şov + sonda gerçek içecek/Aura kanıtı formülü esastır;
   AI-only içerik güven ve müşteri getirmez.
3. **Eski reel'ler arşivlenmez.** Bilim reel'leri hâlâ keşif getiriyor
   (üst reel %98,5 takipçi-dışı Views). Seçici arşiv sadece konu-dışı
   reklam/tekrar için ve sponsor yükümlülüğü kontrolünden sonra.
4. **Yayın onayı:** Kesin metin + medya Aura onaylamadan yayın/zamanlama yok.
   Yayın Muse tarafında Aura onayıyla yapılır; bu ortamda yayın/DM/autopost/
   scraping otomasyonu yok.
5. **Ücretsiz + ticari:** Sadece MIT/Apache/BSD skill/araç. Ücretli API,
   kredi, Pro plan, scraping servisi gerektiren adım reddedilir veya
   ücretsiz yolla değiştirilir.
6. **Token disiplini:** Görev başına en fazla 2-3 skill aç. Bu SKILL.md +
   ilgili tek reference + gerekirse tek vendor skill yeter.
7. **Dil:** İzleyiciye dönük her şey Özbekçe (hook, senaryo, caption, kapak).
   Aura ile sohbet Türkçe. Rusça altyazı opsiyonu (%18,1 Rusça kitle)
   sadece Aura isterse.
8. **Format varsayılanı:** Dikey 9:16, 1080×1920. Süre hedefi 20-45 sn;
   ilk 3 saniye hook, 1,5-2 sn'de bir görsel değişim.

## Akış (her reel için)

1. **Konu** — `references/pillars.md` sütunlarından seç; karışım oranı
   account-profile'da. Fikir türetmede bu skill'in pillars + swipe dosyaları yeterlidir.
2. **Trend/rakip kontrolü** — `references/trend-competitor.md` ücretsiz protokolü (Muse tarafında yapılır;
   bu ortamda scraping yok).
   Konu outlier potansiyeli taşımıyorsa ele.
3. **Hook puanlama** — `references/hooks-uz.md` bankası + rubrik. En az 3 aday, puanla, en iyisini seç.
   Üç katman kontrolü: görsel + sözlü + ekran metni aynı vaadi vermeli.
4. **Senaryo** — `references/script-templates.md` şablonu; gerekirse pack'teki `studio-script`. Retention checklist ve loop kapanışı zorunlu.
5. **Üretim** — motion/3D/ses: `motion-director` yönlendirmesiyle pack skill'leri.
   Aura seslendirme verdiyse senkron (`voice-sync`), vermediyse üretilir
   (`gemini-tts`). Test frame onayı ağır render öncesi şart.
6. **Caption + kapak + CTA** — `references/cta-caption-cover.md`. Yayın öncesi son kontrol bu dosyadaki
   checklist ile yapılır.
7. **Aura onayı → yayın** — Muse tarafında, Aura onayıyla. Varsayılan saat testi
   07:00-08:30 (aktif saat 06-09); akşam slotuyla karşılaştır.
8. **7 gün sonra ölçüm** — Muse tarafında gerçek insights ile +
   `references/analytics-loop.md`. Sonuç `assets/experiment-log.md`ye işlenir;
   kazanan hook/format `assets/swipe.md`ye eklenir.

## Ortam notu (Motion Studio kopyası)

Bu kopya Antigravity/Motion Studio içindir: konu/hook/senaryo/CTA/kapak
kuralları üretim anında uygulanır. Vendor strateji/analiz skill'leri ve
yayın/ölçüm Muse tarafında kalır; burada ücretli araç, scraping, DM veya
autopost adımı çalıştırılmaz. Hesap verisi değişirse Muse tarafındaki
asıl skill güncellenir ve bu kopya update.sh ile tazelenir.

## Referans haritası

- `references/account-profile.md` — kitle, baseline, kurallar, karışım
- `references/pillars.md` — 4 sütun + seri formatları
- `references/hooks-uz.md` — Özbekçe hook bankası + puanlama
- `references/script-templates.md` — 20/30/45 sn + retention
- `references/cta-caption-cover.md` — CTA, caption, kapak standardı
- `references/trend-competitor.md` — ücretsiz trend/rakip protokolü
- `references/analytics-loop.md` — metrik okuma, karar kapıları
- `assets/voice.md` — Aura'nın sesi
- `assets/swipe.md` — kanıtlanmış konseptler
- `assets/experiment-log.md` — deney günlüğü
