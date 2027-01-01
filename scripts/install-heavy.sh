#!/usr/bin/env bash
# Motion Studio agir skill'ler — on-demand kurulum (Aura karari 2026-12-31).
# Bu 5 skill referans medya agirlikli (~190 MB); bootstrap kurmaz.
# Ilk kullanimda ajan calistirir:
#   bash scripts/install-heavy.sh huashu-art-motion|video-shotcraft|motionmaxxing|teardown|img2threejs|cinematic-scroll-websites|cinematic-3d-video|webgl-animation|all
# cinematic-scroll-websites (MIT, kucuk): scroll-film sahne dili; video
# isinde tek cekim/katman ayrilma/kamera dalisi referansi olarak kullanilir.
# cinematic-3d-video (MIT): Three.js sahnesini kare kare deterministik
# render (sanal saat, kare atlama yok). webgl-animation (iArt, MIT):
# particle-system + shader-glsl (threejs-animation adi cakistigi icin
# alinmaz, CloudAI-X surumu gecerli).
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
  cinematic-3d-video) install_one cumalibilgic/cinematic-3d-video cinematic-3d-video ;;
  webgl-animation)
    install_one iart-ai/webgl-animation-skills particle-system
    install_one iart-ai/webgl-animation-skills shader-glsl
    ;;
  all)
    install_one alchaincyf/huashu-art-motion huashu-art-motion
    install_one Vincentwei1021/video-shotcraft video-shotcraft
    install_one Tejashmakwana/motionmaxxing motionmaxxing
    install_one elvarofficial/teardown teardown
    install_one img2threejs/img2threejs img2threejs
    install_one Motionsites-AI/cinematic-scroll cinematic-scroll-websites
    install_one cumalibilgic/cinematic-3d-video cinematic-3d-video
    install_one iart-ai/webgl-animation-skills particle-system
    install_one iart-ai/webgl-animation-skills shader-glsl
    ;;
  *) echo "Kullanim: bash scripts/install-heavy.sh huashu-art-motion|video-shotcraft|motionmaxxing|teardown|img2threejs|cinematic-scroll-websites|cinematic-3d-video|webgl-animation|all"; exit 1 ;;
esac
