# Kamolon Choyi — varlıklar

Antigravity remote mod ses/görsel binary yüklemesi kabul etmediği için
varlıklar base64 metin olarak repoda. Kullanmadan önce çöz:

```bash
cd projects/kamolon-choyi
base64 -d seslendirme.mp3.b64 > seslendirme.mp3
base64 -d referans-caydanlik.jpg.b64 > referans-caydanlik.jpg
base64 -d logo.jpg.b64 > logo.jpg
```

- `seslendirme.mp3` — Aura'nın kendi seslendirme kaydı, 37.8 sn, 192k MP3.
  Yapay seslendirme üretme; voice-sync ile sahnelerle senkronla.
  SHA256: 73311bca623612ec75d8e375d4adeb1bb1c3f6f198c547ae4bc49096d3742b6e
- `referans-caydanlik.jpg` — çayın görünümü / çaydanlık model referansı.
  SHA256: 36749747f030faf359271a38c51ebbdc5464f3e595a70c37593f6e05f5da622f
- `logo.jpg` — KAMOLON OSH logosu, final sahnesinde aynen kullan.
  SHA256: cd8773f62415bf0b3b8c3b53a9bb5895ad07557452cd6373a14477666c53028c
