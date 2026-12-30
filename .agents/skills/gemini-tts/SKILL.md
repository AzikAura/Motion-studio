---
name: gemini-tts
description: Google Gemini TTS (gemini-3.8-flash-tts) ile metinden seslendirme üretir; Özbekçe dahil 130+ dil, hazır sesler ve persona/style yönlendirmesi. Use whenever Aura did NOT supply a reference voiceover recording — then generate the narration with this skill. If Aura supplied a recording, use voice-sync with her voice instead, never TTS.
---

# Gemini TTS (seslendirme üretimi)

Kural (Aura, 2026-12-30): Aura ses kaydı verdiyse o kullanılır
(`voice-sync` ile senkron). **Kayıt vermediyse seslendirmeyi ajan bu
skille kendisi üretir** — ayrıca sormadan, senaryodaki metinle.

## Model ve kota (2026-12-30 doğrulandı)

- Varsayılan: `gemini-3.8-flash-tts` (GA, 130+ dil, "Northern Uzbek"
  listede; dil otomatik algılanır). Alternatif: `gemini-3.8-flash-lite-tts`
  (daha hızlı/ucuz), eski `gemini-2.5-flash-preview-tts` (yedek).
- Ücretsiz kota VAR ama dar: kullanıcı raporlarına göre ~3 RPM / 10 RPD.
  Google sayısal limiti yayınlamıyor; gerçek limit AI Studio'da görünür.
  Bu yüzden: **tüm metni tek istekte gönder** (varsayılan). Cümle cümle
  üretim kota yer; sadece senkron için şartsa ve Aura onaylarsa.
- Ücretli katman fiyatları (kota aşılırsa): 2026 sonuna kadar
  $0.50/1M girdi + $9/1M ses tokenı; 2027'de iki katı. Aura kuralı:
  ücretli kullanım yok; 429 gelirse dur, raporla, ücretliye geçme.

## Anahtar (Aura'nın tek adımı)

Anahtar yoksa çalışıyormuş gibi yapma. Aura'ya söyle:
1. aistudio.google.com/apikey → Create API key (ücretsiz, kart gerekmez).
2. Anahtarı sohbete/repoya yazma; Antigravity ortam/secret ayarına
   `GEMINI_API_KEY` olarak ekle (yerelde: `export GEMINI_API_KEY=...`).
Anahtar gelmeden üretim adımını atla, geri kalan işi bitir.

## Kullanım

```bash
python3 .agents/skills/gemini-tts/scripts/gemini_tts.py \
  --file senaryo.txt --voice Kore \
  --style "warm Uzbek male narrator, calm confident pace" \
  -o assets/seslendirme-tts.wav
```

- Hazır sesler (30): Kore (firm), Puck (upbeat), Charon (informative),
  Aoede (breezy), Sulafat (warm), Iapetus, Fenrir, Zephyr... Tam liste
  scriptte. Sesler dil bağımsızdır; Özbekçe metni Özbekçe okur.
- `--style`: persona/yön promptu. 3.8'de metin birebir okunur, yön
  ayrı gider; metnin içine "neşeli söyle" yazma, o da okunur.
  Satır içi etiketler: `<short pause>`, `<sigh>`, `<laugh>`.
- `--per-sentence`: cümle başına ayrı WAV + `.json` zamanlama notu;
  sahne senkronu kolaylaşır ama cümle başına 1 istek (kota!). İstek
  arası varsayılan 21 sn bekleme (3 RPM).
- Çıktı WAV 24 kHz mono; MP3 gerekirse ffmpeg ile çevir. Tek dosya
  üretildiyse kelime zamanlaması için `voice-sync` akışına ver.
- `--dry-run`: API çağrısız plan/payload kontrolü.

## Kurallar

- Anahtarı asla koda, repoya, loga, rapora yazma; sadece ortam değişkeni.
- 429/kota: tekrar tekrar deneme; tek sefer raporla, ertesi gün veya
  Aura'nın kendi kaydı öner.
- Üretilen ses SynthID filigranlıdır; Aura'nın sesi gibi sunma.
