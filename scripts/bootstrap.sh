#!/usr/bin/env bash
# Motion Studio bootstrap — Antigravity Remote Agents (bulut) icin.
# Her yeni bulut sohbetinde .agents/environment.json bunu calistirir.
# 45 motion skillini proje icine (.agents/skills) upstream repolardan kurar.
# (bang-motion, 6 iArt, 6 Remotion, 5 GSAP, motion-design, video-shotcraft,
#  10 HyperFrames, 8 kurgu/ses, motionmaxxing, 2 cinetic, rea-video,
#  teardown, huashu-art-motion, img2threejs. video-talkcraft lisans nedeniyle yok.
#  Real-ESRGAN, Rhubarb, mg-styles-15, three.quarks, WebGL Fluid skill degil;
#  scripts/install-tools.sh ile ihtiyac aninda kurulur.)
set -u
cd "$(dirname "$0")/.." || exit 1

# Buyuk repolar (ozellikle hyperframes) klonlanirken kucuk /tmp'i doldurur;
# gecici klasoru proje diskine al.
mkdir -p .tmp
export TMPDIR="$PWD/.tmp"

# Token butcesi: kurulum ciktisi baglama akmasin; detay .bootstrap.log'da,
# konsola tek satir ozet. (Script ciktisi model baglami degil ama
# yuzeye cikarsa sisme yapar.)
LOG="$PWD/.bootstrap.log"
: > "$LOG"
echo "node $(node --version 2>/dev/null || echo YOK) / npm $(npm --version 2>/dev/null || echo YOK)" >> "$LOG"

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg yok, kurmayi deniyorum..." >> "$LOG"
  if command -v apt-get >/dev/null 2>&1; then
    (sudo -n apt-get update -qq && sudo -n apt-get install -y -qq ffmpeg) 2>/dev/null \
      || (apt-get update -qq && apt-get install -y -qq ffmpeg) 2>/dev/null \
      || echo "UYARI: ffmpeg kurulamadi; ajan render oncesi tekrar denesin." >> "$LOG"
  else
    echo "UYARI: apt-get yok; ffmpeg render oncesi elle kurulmali." >> "$LOG"
  fi
fi
echo "ffmpeg: $(ffmpeg -version 2>/dev/null | head -1 || echo YOK)" >> "$LOG"

if [ -f .agents/skills/bang-motion/SKILL.md ] && [ -f .agents/skills/hyperframes/SKILL.md ] && [ -f .agents/skills/video-shotcraft/SKILL.md ] && [ -f .agents/skills/motionmaxxing/SKILL.md ] && [ -f .agents/skills/img2threejs/SKILL.md ]; then
  echo "Motion Studio: skilller zaten kurulu ($(ls .agents/skills 2>/dev/null | wc -l) klasor)."
  exit 0
fi

fail=0
run() { echo ">> $*" >> "$LOG"; "$@" >> "$LOG" 2>&1 || fail=1; }

run npx -y skills add bangtutorial/bang-motion \
  --skill bang-motion -a antigravity -y

run npx -y skills add iart-ai/motion-skills \
  --skill motion-art-direction \
  --skill animation-principles \
  --skill explainer-video \
  --skill talking-head-b-roll \
  --skill lower-thirds \
  --skill remotion-video \
  -a antigravity -y

run npx -y skills add remotion-dev/skills \
  --skill remotion-best-practices \
  --skill remotion-create \
  --skill remotion-markup \
  --skill remotion-captions \
  --skill remotion-render \
  --skill remotion-studio \
  -a antigravity -y

run npx -y skills add greensock/gsap-skills \
  --skill gsap-core \
  --skill gsap-timeline \
  --skill gsap-plugins \
  --skill gsap-utils \
  --skill gsap-performance \
  -a antigravity -y

run npx -y skills add LottieFiles/motion-design-skill \
  --skill motion-design -a antigravity -y

run npx -y skills add Vincentwei1021/video-shotcraft \
  --skill video-shotcraft -a antigravity -y

run npx -y skills add heygen-com/hyperframes \
  --skill hyperframes \
  --skill hyperframes-cli \
  --skill hyperframes-registry \
  --skill media-use \
  --skill style-sampling \
  --skill slideshow \
  --skill reverse-any-video \
  --skill remotion-to-hyperframes \
  --skill figma \
  --skill agent-wrapped \
  -a antigravity -y

run npx -y skills add iamaanahmad/agents-video-editing-skills \
  --skill audio-mixing \
  --skill captions-subtitles \
  --skill rembg-background-cutouts \
  --skill vertical-shorts \
  --skill video-qa \
  --skill motion-design-craft \
  --skill tonejs-programmatic-audio \
  --skill ffmpeg-essentials \
  -a antigravity -y

run npx -y skills add Tejashmakwana/motionmaxxing \
  --skill motionmaxxing -a antigravity -y

run npx -y skills add Leonxlnx/cinetic \
  --skill cinetic \
  --skill cinetic-studio \
  -a antigravity -y

run npx -y skills add JuneYaooo/rea-video \
  --skill rea-video -a antigravity -y

run npx -y skills add elvarofficial/teardown \
  --skill teardown -a antigravity -y

run npx -y skills add alchaincyf/huashu-art-motion \
  --skill huashu-art-motion -a antigravity -y

run npx -y skills add img2threejs/img2threejs \
  --skill img2threejs -a antigravity -y

rm -rf .tmp
count=$(ls .agents/skills 2>/dev/null | wc -l)
if [ "$fail" -ne 0 ]; then
  echo "Motion Studio bootstrap: $count skill klasoru (bazi kurulumlar basarisiz, detay .bootstrap.log; ajan eksikleri tek tek denesin)."
else
  echo "Motion Studio bootstrap tamam: $count skill klasoru."
fi
# Ortam kurulumunu basarisiz sayma; ajan eksigi sohbet icinde tamamlar.
exit 0
