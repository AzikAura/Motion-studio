#!/usr/bin/env bash
# Motion Studio agir skill'ler — on-demand kurulum (Aura karari 2026-12-31).
# Bu 5 skill referans medya agirlikli (~190 MB); bootstrap kurmaz.
# Ilk kullanimda ajan calistirir:
#   bash scripts/install-heavy.sh huashu-art-motion|video-shotcraft|motionmaxxing|teardown|img2threejs|cinematic-scroll-websites|all
# cinematic-scroll-websites (MIT, kucuk): scroll-film sahne dili; video
# isinde tek cekim/katman ayrilma/kamera dalisi referansi olarak kullanilir.
set -u
cd "$(dirname "$0")/.." || exit 1
mkdir -p .tmp
export TMPDIR="$PWD/.tmp"

install_one() {
  repo="$1"; skill="$2"
  if [ -f ".agents/skills/$skill/SKILL.md" ]; then
    echo "zaten kurulu: $skill"; return 0
  fi
  echo ">> $skill kuruluyor ($repo)..."
  npx -y skills add "$repo" --skill "$skill" -a antigravity -y \
    || { echo "UYARI: $skill kurulamadi"; return 1; }
}

case "${1:-}" in
  huashu-art-motion) install_one alchaincyf/huashu-art-motion huashu-art-motion ;;
  video-shotcraft)   install_one Vincentwei1021/video-shotcraft video-shotcraft ;;
  motionmaxxing)     install_one Tejashmakwana/motionmaxxing motionmaxxing ;;
  teardown)          install_one elvarofficial/teardown teardown ;;
  img2threejs)       install_one img2threejs/img2threejs img2threejs ;;
  cinematic-scroll-websites) install_one Motionsites-AI/cinematic-scroll cinematic-scroll-websites ;;
  all)
    install_one alchaincyf/huashu-art-motion huashu-art-motion
    install_one Vincentwei1021/video-shotcraft video-shotcraft
    install_one Tejashmakwana/motionmaxxing motionmaxxing
    install_one elvarofficial/teardown teardown
    install_one img2threejs/img2threejs img2threejs
    install_one Motionsites-AI/cinematic-scroll cinematic-scroll-websites
    ;;
  *) echo "Kullanim: bash scripts/install-heavy.sh huashu-art-motion|video-shotcraft|motionmaxxing|teardown|img2threejs|cinematic-scroll-websites|all"; exit 1 ;;
esac
