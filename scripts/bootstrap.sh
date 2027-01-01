#!/usr/bin/env bash
# Motion Studio bootstrap — Antigravity Remote Agents (bulut) icin.
# Her yeni bulut sohbetinde .agents/environment.json bunu calistirir.
# Upstream skillleri proje icine (.agents/skills) upstream repolardan kurar
# (2026-12-31: bootstrap 75 skill kurar; agir 5'li on-demand
# scripts/install-heavy.sh ile ilk kullanimda kurulur, toplam 80;
# custom olanlar repoda commitli).
# Custom skilller (motion-director, kurgucu, reels-factory,
# figma-blender-style, voice-sync, gemini-tts, scroll-3d-video,
# haqiqat-content-system, blender-photoreal-product)
# repoda commitli gelir, bootstrap kurmaz; update.sh onlari da
# origin/main'den tazeler. kaggle-gpu-render DEVRE DISI (2026-12-31,
# Aura karari): bootstrap kurmaz/guncellemez, GPU render yolu Colab'dir
# (AGENTS.md). Klasor repoda arsiv olarak durur, kullanilmaz.
# (hyperframes birincil motor; bang-motion ozel durum, 6 iArt, 6 Remotion, 5 GSAP, motion-design,
#  10 HyperFrames, 8 kurgu/ses, 2 cinetic, rea-video, caveman (lite, token),
#  planning-with-files, 8 Blender (EL4CTEO: core/hardsurface/PBR/lighting/
#  rendering/simulation/camera/compositing),
#  unrender (foto->Blender Cycles), pro-3d-animator (3B yonetmenlik/ses),
#  make-the-film + studio-script (senaryo/kurgu), ffmpeg-skill (kurgu/renk).
#  Hepsi MIT/Apache, ucretsiz; Redshift/ucretli arac yok.
#  video-talkcraft lisans nedeniyle yok.
#  Ayrica RTK binary (.tools/rtk): uzun komut ciktisini kisaltir.
#  Agir 5'li (huashu-art-motion, video-shotcraft, motionmaxxing, teardown,
#  img2threejs, ~190 MB referans medya) bootstrap'ta YOK: ilk kullanimda
#  bash scripts/install-heavy.sh <skill> ile kurulur (Aura karari 2026-12-31).
#  Real-ESRGAN, Rhubarb, mg-styles-15, three.quarks, WebGL Fluid skill degil;
#  scripts/install-tools.sh ile ihtiyac aninda kurulur.)
# INCREMENTAL: klasoru zaten var olan skill atlanir; mevcut sohbette tekrar
# calistirilirsa sadece eksik/yeni eklenen skilller kurulur (saniyeler surer).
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

fail=0
new_count=0
# install_group <owner/repo> <skill> [skill...]
# Sadece klasoru (SKILL.md'si) olmayan skillleri kurar; hepsi varsa repo
# hic klonlanmaz.
install_group() {
  repo="$1"; shift
  missing=""
  for s in "$@"; do
    [ -f ".agents/skills/$s/SKILL.md" ] || missing="$missing $s"
  done
  if [ -z "$missing" ]; then
    echo "atlandi (zaten kurulu): $repo" >> "$LOG"
    return 0
  fi
  args=""
  for s in $missing; do args="$args --skill $s"; new_count=$((new_count + 1)); done
  echo ">> npx -y skills add $repo$args -a antigravity -y" >> "$LOG"
  # shellcheck disable=SC2086
  npx -y skills add "$repo" $args -a antigravity -y >> "$LOG" 2>&1 || fail=1
}

install_group bangtutorial/bang-motion bang-motion

install_group iart-ai/motion-skills \
  motion-art-direction animation-principles explainer-video \
  talking-head-b-roll lower-thirds remotion-video

install_group remotion-dev/skills \
  remotion-best-practices remotion-create remotion-markup \
  remotion-captions remotion-render remotion-studio

install_group greensock/gsap-skills \
  gsap-core gsap-timeline gsap-plugins gsap-utils gsap-performance

install_group LottieFiles/motion-design-skill motion-design

install_group heygen-com/hyperframes \
  hyperframes hyperframes-cli hyperframes-registry media-use \
  style-sampling slideshow reverse-any-video remotion-to-hyperframes \
  figma agent-wrapped

install_group iamaanahmad/agents-video-editing-skills \
  audio-mixing captions-subtitles rembg-background-cutouts \
  vertical-shorts video-qa motion-design-craft \
  tonejs-programmatic-audio ffmpeg-essentials

install_group Leonxlnx/cinetic cinetic cinetic-studio

install_group JuneYaooo/rea-video rea-video

install_group JuliusBrussee/caveman caveman

install_group OthmanAdi/planning-with-files planning-with-files

# Kapali dongu gorsel QA / kor inceleme (MIT, pinli denetim 2026-12-31:
# ag cagrisi yok, sadece yerel ffmpeg; skills/realistic alt klasoru kurulur)
install_group Haoming9527/realistic realistic

# Gercekci 3B: Blender headless (bpy, PBR doku, Cycles/EEVEE, sivi/cam sim)
install_group EL4CTEO/blender-skills \
  blender-core blender-hardsurface-modeling blender-pbr-materials \
  blender-lighting-lookdev blender-rendering blender-simulation \
  blender-camera-framing blender-compositing

# Referans foto -> Blender Cycles (3dviz-pro-max repo agir/demo dolu,
# klon cok yavas oldugu icin alinmadi; Three.js tarafi pro-3d-animator'da)
install_group chingswy/unrender unrender

# 3B yonetmenlik/storyboard/kamera/ses (Three.js + Blender)
install_group matinsizen/ai-3d-animator-skill pro-3d-animator

# Senaryo + kurgu
install_group JamesDimachkie/make-the-film make-the-film
install_group Melvynx/video-agent-skills studio-script
install_group kajisho5/ffmpeg-skill ffmpeg-skill

# 3B web sahnesi (Three.js/WebGL): scroll-driven sinematik sahne kurup
# kare kare render ile videoya cevirme yolu. CloudAI-X seti MIT, guncel
# three r188; sadece lazim olan alt kume (webxr/fizik/r3f sisirme yok).
install_group CloudAI-X/threejs-skills \
  threejs-fundamentals threejs-geometry threejs-materials \
  threejs-lighting threejs-textures threejs-animation \
  threejs-postprocessing threejs-shaders

# Resmi Google Colab plugini: ajan render notebookunu kendisi
# baslatir/izler/indirir (AGENTS.md GPU render yolu). Skill upstream'den,
# CLI uv ile; agy varsa plugin de kurulur. Basarisiz olursa bootstrap
# yine tamamlanir, ajan elle Run all yoluna doner.
install_group googlecolab/google-colab-cli colab-operator
if command -v colab >/dev/null 2>&1; then
  echo "atlandi (zaten kurulu): colab CLI" >> "$LOG"
else
  if ! command -v uv >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | sh >> "$LOG" 2>&1 || true
    export PATH="$HOME/.local/bin:$PATH"
  fi
  if command -v uv >/dev/null 2>&1; then
    uv tool install -q google-colab-cli >> "$LOG" 2>&1 \
      && echo "colab CLI kuruldu" >> "$LOG" \
      || echo "UYARI: colab CLI kurulamadi; elle Run all yolu gecerli." >> "$LOG"
  else
    echo "UYARI: uv yok; colab CLI atlandi." >> "$LOG"
  fi
fi
if command -v agy >/dev/null 2>&1; then
  agy plugin install https://github.com/googlecolab/google-colab-cli >> "$LOG" 2>&1 \
    && echo "agy colab plugini kuruldu" >> "$LOG" \
    || echo "UYARI: agy plugin kurulumu basarisiz (CLI yolu yeterli)." >> "$LOG"
fi

# RTK (rtk-ai/rtk, Apache-2.0 cekirdek = rtk-oss): uzun komut ciktisini
# (ffmpeg/npm/git/test loglari) model gormeden kisaltir; hata satirlari
# korunur. Indirme basarisiz olursa bootstrap yine de tamamlanir.
if [ -x .tools/rtk ]; then
  echo "atlandi (zaten kurulu): rtk" >> "$LOG"
else
  case "$(uname -m)" in
    x86_64|amd64) RTK_ARCH=x86_64 ;;
    aarch64|arm64) RTK_ARCH=aarch64 ;;
    *) RTK_ARCH="" ;;
  esac
  if [ -n "$RTK_ARCH" ]; then
    mkdir -p .tools
    RTK_URL="https://github.com/rtk-ai/rtk/releases/latest/download/rtk-oss-${RTK_ARCH}-unknown-linux-musl.tar.gz"
    echo ">> rtk indiriliyor: $RTK_URL" >> "$LOG"
    if curl -fsSL "$RTK_URL" -o .tmp/rtk.tar.gz >> "$LOG" 2>&1 \
       && tar -xzf .tmp/rtk.tar.gz -C .tmp >> "$LOG" 2>&1; then
      RTK_BIN=$(find .tmp -maxdepth 2 -type f -name 'rtk*' ! -name '*.tar.gz' | head -1)
      if [ -n "$RTK_BIN" ] && cp "$RTK_BIN" .tools/rtk && chmod +x .tools/rtk; then
        echo "rtk kuruldu: $(.tools/rtk --version 2>/dev/null || echo surum-okunamadi)" >> "$LOG"
      else
        echo "UYARI: rtk binary bulunamadi/kopyalanamadi; rtk olmadan devam." >> "$LOG"
      fi
    else
      echo "UYARI: rtk indirilemedi; rtk olmadan devam (bootstrap basarisiz sayilmaz)." >> "$LOG"
    fi
  else
    echo "UYARI: bilinmeyen mimari $(uname -m); rtk atlandi." >> "$LOG"
  fi
fi

rm -rf .tmp
count=$(ls .agents/skills 2>/dev/null | wc -l)
if [ "$fail" -ne 0 ]; then
  echo "Motion Studio bootstrap: $count skill klasoru (bazi kurulumlar basarisiz, detay .bootstrap.log; ajan eksikleri tek tek denesin)."
elif [ "$new_count" -eq 0 ]; then
  echo "Motion Studio: skilller zaten kurulu ($count klasor), yeni kurulum yok."
else
  echo "Motion Studio bootstrap tamam: $count skill klasoru ($new_count yeni kuruldu)."
fi
# Ortam kurulumunu basarisiz sayma; ajan eksigi sohbet icinde tamamlar.
exit 0
