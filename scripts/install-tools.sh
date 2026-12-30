#!/usr/bin/env bash
# Motion Studio on-demand tools — skill olmayan araclar.
# Her sohbette indirilmez (kota/zaman); ajan ihtiyac aninda calistirir:
#   bash scripts/install-tools.sh realesrgan|rhubarb|mg-styles|three-quarks|webgl-fluid
set -u
cd "$(dirname "$0")/.." || exit 1
mkdir -p tools .tmp
export TMPDIR="$PWD/.tmp"
tool="${1:-}"

case "$tool" in
  realesrgan)
    # Gorsel/video upscale. ncnn-vulkan binary hafif; pip/torch yolu agir.
    if [ ! -x tools/realesrgan/realesrgan-ncnn-vulkan ]; then
      echo "Real-ESRGAN ncnn indiriliyor..."
      curl -L -o .tmp/realesrgan.zip \
        https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-ubuntu.zip \
        && mkdir -p tools/realesrgan && unzip -o -q .tmp/realesrgan.zip -d tools/realesrgan \
        && chmod +x tools/realesrgan/realesrgan-ncnn-vulkan \
        || { echo "ncnn basarisiz, pip yolu deneniyor (agir)..."; pip install --break-system-packages realesrgan basicsr || pip install realesrgan basicsr; }
    fi
    echo "Kullanim: tools/realesrgan/realesrgan-ncnn-vulkan -i girdi.png -o cikti.png -n realesrgan-x4plus"
    ;;
  rhubarb)
    # 2D dudak senkronu: ses kaydindan agiz sekli zamanlamasi (JSON/TSV).
    if [ ! -x tools/rhubarb/rhubarb ]; then
      echo "Rhubarb Lip Sync indiriliyor..."
      curl -L -o .tmp/rhubarb.zip \
        https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.14.0/Rhubarb-Lip-Sync-1.14.0-Linux.zip \
        && unzip -o -q .tmp/rhubarb.zip -d tools/ \
        && mv tools/Rhubarb-Lip-Sync-1.14.0-Linux tools/rhubarb \
        && chmod +x tools/rhubarb/rhubarb \
        || echo "UYARI: Rhubarb indirilemedi; surum/link kontrol et."
    fi
    echo "Kullanim: tools/rhubarb/rhubarb -f json ses.wav -o agiz.json"
    ;;
  mg-styles)
    # 15 hazir motion stili referans kutuphanesi (SKILL.md yok; ornek/kod okunur).
    [ -d tools/mg-styles-15 ] || git clone --depth 1 https://github.com/Vincentwei1021/mg-styles-15 tools/mg-styles-15
    echo "Stiller: tools/mg-styles-15 (README + demos + prompts)"
    ;;
  three-quarks)
    # Three.js parcacik/VFX motoru (buhar, kivircim, konfeti).
    npm install --prefix tools/three-quarks three three.quarks
    echo "Kullanim: import { ParticleSystem } from 'three.quarks' (tools/three-quarks/node_modules)"
    ;;
  webgl-fluid)
    # Akiskan simulasyonu (krema/kahve akisi, murekkep).
    [ -d tools/WebGL-Fluid-Simulation ] || git clone --depth 1 https://github.com/PavelDoGreat/WebGL-Fluid-Simulation tools/WebGL-Fluid-Simulation
    echo "Kaynak: tools/WebGL-Fluid-Simulation (script.js sahneye gomulur, kare kare yakalanir)"
    ;;
  *)
    echo "Kullanim: bash scripts/install-tools.sh realesrgan|rhubarb|mg-styles|three-quarks|webgl-fluid"
    exit 1
    ;;
esac
