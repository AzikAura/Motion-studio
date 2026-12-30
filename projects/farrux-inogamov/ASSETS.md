# Assets — çözme talimatı

Binary dosyalar base64 metin olarak repoda (Antigravity remote ses/
görsel yükleme sınırı). Kullanmadan önce çöz:

```bash
cd projects/farrux-inogamov
base64 -d seslendirme.mp3.b64 > seslendirme.mp3
base64 -d logo.jpg.b64 > logo.jpg
```

| Dosya | Boyut | SHA256 |
|---|---|---|
| seslendirme.mp3 | 951885 bayt, 47.5 sn | 879002b539ad31d65e56386cc268b94b28ce0774d98890f9487b185012b34c41 |
| logo.jpg | 69165 bayt | cd8773f62415bf0b3b8c3b53a9bb5895ad07557452cd6373a14477666c53028c |

Seslendirme: Aura'nın verdiği kayıt (WAV'dan 192k MP3'e çevrildi).
Hızlandırma, yapay ses üretme. Logo: KAMOLON OSH gerçek logosu,
aynen kullan.
