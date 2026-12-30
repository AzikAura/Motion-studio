#!/usr/bin/env python3
"""Gemini TTS (Google AI Studio / Gemini API) ile seslendirme üretir.

Stdlib only. Anahtar GEMINI_API_KEY (veya GOOGLE_API_KEY) ortam
degiskeninden okunur; koda/repoya asla yazilmaz, sohbette istenmez.

Varsayilan model gemini-3.8-flash-tts (ucretsiz kota var ama dar:
kullanici raporlarina gore ~3 RPM / 10 RPD; bu yuzden varsayilan
tek istekte tum metin). --per-sentence senkron icin cumle cumle uretir
ama kota yer; sadece gerekirse kullan.

Cikti: WAV (24 kHz mono 16-bit) + yanina .json zamanlama notu
(cumle basina sure tahmini; gercek sure ffprobe ile olculur).
"""
import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import wave

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
VOICES = ("Zephyr Puck Charon Kore Fenrir Leda Orus Aoede Callirrhoe Autonoe "
          "Enceladus Iapetus Umbriel Algieba Despina Erinome Gacrux "
          "Pulcherrima Achird Zubenelgenubi Vindemiatrix Sadachbia Sadaltager "
          "Sulafat Laomedeia Achernar Schedar Rasalgethi Nashira Enif").split()


def split_sentences(text):
    parts = re.split(r"(?<=[.!?…])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def build_payload(text, voice, style, model):
    """3.8 semasi: metin birebir transkript, yon speechMetadata'da.
    Eski modeller (2.5/3.1 preview) prebuiltVoiceConfig ister."""
    if model.startswith("gemini-3.8"):
        part = {"text": text}
        if style:
            part["speechMetadata"] = {"style": style}
        voice_cfg = {"voice": voice}
    else:
        spoken = f"{style} {text}" if style else text
        part = {"text": spoken}
        voice_cfg = {"prebuiltVoiceConfig": {"voiceName": voice}}
    return {
        "contents": [{"role": "user", "parts": [part]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": voice_cfg},
        },
    }


def synth(text, voice, style, model, key):
    req = urllib.request.Request(
        API.format(model=model),
        data=json.dumps(build_payload(text, voice, style, model)).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:500]
        if e.code == 429:
            sys.exit("HATA 429: ucretsiz kota doldu (gunluk ~10 istek). "
                     "Yarin tekrar dene veya metni tek istekte gonder.\n" + body)
        sys.exit(f"HATA {e.code}: {body}")
    try:
        b64 = data["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
    except (KeyError, IndexError, TypeError):
        sys.exit("HATA: yanitta ses yok: " + json.dumps(data)[:500])
    return base64.b64decode(b64)


def wav_seconds(path):
    try:
        with wave.open(path, "rb") as w:
            return round(w.getnframes() / w.getframerate(), 2)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description="Gemini TTS seslendirme uret")
    ap.add_argument("text", nargs="?", help="okunacak metin (veya --file)")
    ap.add_argument("--file", help="metin dosyasi (UTF-8)")
    ap.add_argument("--voice", default="Kore", help="hazir ses adi (varsayilan Kore)")
    ap.add_argument("--style", default="",
                    help="persona/yon promptu, orn. 'warm Uzbek narrator, calm pace'")
    ap.add_argument("--model", default=os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts"))
    ap.add_argument("-o", "--out", default="seslendirme-tts.wav")
    ap.add_argument("--per-sentence", action="store_true",
                    help="cumle cumle uret (senkron kolay, kota yer: cumle basina 1 istek)")
    ap.add_argument("--gap", type=float, default=21.0,
                    help="istekler arasi bekleme sn (ucretsiz kota 3 RPM; varsayilan 21)")
    ap.add_argument("--dry-run", action="store_true",
                    help="API cagrisi yapma; plani ve payload semasini goster")
    args = ap.parse_args()

    text = open(args.file, encoding="utf-8").read() if args.file else (args.text or "")
    if not text.strip():
        ap.error("metin yok: arguman veya --file ver")
    chunks = split_sentences(text) if args.per_sentence else [text.strip()]

    if args.dry_run:
        print(f"model={args.model} voice={args.voice} istek={len(chunks)} cikti={args.out}")
        for i, c in enumerate(chunks, 1):
            print(f"  {i}. ({len(c)} karakter) {c[:80]}")
        print("payload semasi:", json.dumps(
            build_payload("<metin>", args.voice, args.style, args.model),
            ensure_ascii=False)[:300])
        print("dry-run: API cagrisi yapilmadi.")
        return

    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        sys.exit(
            "GEMINI_API_KEY yok. Ucretsiz anahtar: aistudio.google.com/apikey "
            "-> Create API key. Anahtari sohbete/repoya YAZMA; ortama ekle: "
            "export GEMINI_API_KEY=... (Antigravity'de ortam/secret ayarindan).")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    timing = []
    if len(chunks) == 1:
        audio = synth(chunks[0], args.voice, args.style, args.model, key)
        open(args.out, "wb").write(audio)
        timing.append({"text": chunks[0], "file": args.out,
                       "seconds": wav_seconds(args.out)})
    else:
        base, ext = os.path.splitext(args.out)
        for i, c in enumerate(chunks, 1):
            if i > 1 and args.gap > 0:
                time.sleep(args.gap)
            path = f"{base}-{i:02d}{ext or '.wav'}"
            open(path, "wb").write(synth(c, args.voice, args.style, args.model, key))
            timing.append({"text": c, "file": path, "seconds": wav_seconds(path)})
            print(f"{i}/{len(chunks)} {path} ({timing[-1]['seconds']} sn)")
    note = {"model": args.model, "voice": args.voice, "style": args.style,
            "chunks": timing,
            "note": "Senkron: cumle dosyalari sirayla sahnelere yerlestirilir; "
                    "tek dosya uretildiyse voice-sync ile kelime zamanlamasi cikar."}
    json.dump(note, open(args.out + ".json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(f"tamam: {args.out} (+ {args.out}.json)")


if __name__ == "__main__":
    main()
