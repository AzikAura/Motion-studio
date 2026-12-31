#!/usr/bin/env bash
# Motion Studio guncelleme — MEVCUT sohbet icin.
# Aura mevcut Neon/Claude sohbetinde "bash scripts/update.sh calistir,
# sonra devam et" der; bu script sonradan eklenen skill/kurallari tam
# kurulum yapmadan getirir:
#   1. git fetch + fast-forward pull (olmazsa sadece kural/script
#      dosyalarini origin/main surumuyle degistirir; is dosyalarina dokunmaz)
#   2. incremental bootstrap (sadece eksik skilller kurulur)
# Not: kaggle-gpu-render devre disi (2026-12-31); checkout listesinde
# kalmasi eski sohbetlere devre disi notunun ulasmasi icindir, GPU
# render yolu Colab'dir (AGENTS.md).
# Cikti tek satir ozet; detay .bootstrap.log'da.
set -u
cd "$(dirname "$0")/.." || exit 1

# scripts/ altini guncellerken bu dosyanin kendisi de degisebilir; bash
# scripti satir satir okudugu icin once gecici kopyadan calis.
if [ -z "${MOTION_UPDATE_REEXEC:-}" ]; then
  tmp="$(mktemp "${TMPDIR:-/tmp}/motion-update.XXXXXX.sh")" || exit 1
  cp "$0" "$tmp" && MOTION_UPDATE_REEXEC=1 MOTION_UPDATE_ROOT="$PWD" exec bash "$tmp"
fi
cd "${MOTION_UPDATE_ROOT:-$PWD}" || exit 1

note=""
if git rev-parse --git-dir >/dev/null 2>&1; then
  if git fetch -q origin main 2>/dev/null; then
    if git merge -q --ff-only origin/main 2>/dev/null; then
      note="repo guncellendi (fast-forward)"
    elif git checkout -q origin/main -- AGENTS.md templates projects/kamolon-choyi/handover.md projects/farrux-inogamov/handover.md .agents/skills/motion-director .agents/skills/voice-sync .agents/skills/gemini-tts .agents/skills/scroll-3d-video .agents/skills/kaggle-gpu-render .agents/skills/colab-operator .agents/skills/haqiqat-content-system .agents/skills/blender-photoreal-product .agents/skills/reels-factory .agents/skills/figma-blender-style .agents/skills/kurgucu scripts 2>/dev/null; then
      note="kurallar/scriptler origin/main surumuyle guncellendi"
    else
      note="UYARI: git guncellemesi yapilamadi, mevcut dosyalarla devam"
    fi
  else
    note="UYARI: git fetch basarisiz (ag/erisim), mevcut dosyalarla devam"
  fi
else
  note="git yok, sadece eksik skill kontrolu"
fi

out="$(bash scripts/bootstrap.sh 2>/dev/null | tail -1)"
echo "Guncelleme tamam: $note; $out"
exit 0
