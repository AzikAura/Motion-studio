"""Kaggle kernel sablonu: Blender headless + Cycles GPU render.

Kullanim: build_scene() icini sahne kodunla doldur (bpy), kare
araligini ayarla, kaggle_render.py prepare/push ile gonder.
Cikti /kaggle/working/frames/ altina yazilir (indirilebilir tek yer).
Once tek kare test et: FRAME_END = FRAME_START.
"""
import os
import subprocess
import sys
import tarfile
import urllib.request

BLENDER_URL = ("https://mirror.fcix.net/blender/release/Blender4.2/"
               "blender-4.2.22-linux-x64.tar.xz")
WORK = "/kaggle/working"
FRAME_START, FRAME_END = 1, 1  # test: tek kare; tam is: or. 1, 1290
RES_X, RES_Y, SAMPLES = 1080, 1920, 128


def ensure_blender():
    exe = os.path.join(WORK, "blender", "blender")
    if os.path.exists(exe):
        return exe
    archive = os.path.join(WORK, "blender.tar.xz")
    print("Blender indiriliyor...", flush=True)
    urllib.request.urlretrieve(BLENDER_URL, archive)
    with tarfile.open(archive) as tar:
        tar.extractall(WORK)
    for name in os.listdir(WORK):
        if name.startswith("blender-") and os.path.isdir(os.path.join(WORK, name)):
            os.rename(os.path.join(WORK, name), os.path.join(WORK, "blender"))
    return exe


SCENE_CODE = r'''
import bpy, os
# --- Cycles GPU (T4: OPTIX yoksa CUDA) ---
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = backend
        prefs.get_devices()
        for dev in prefs.devices:
            dev.use = dev.type != "CPU"
        if any(d.use for d in prefs.devices):
            print("GPU backend:", backend,
                  [d.name for d in prefs.devices if d.use], flush=True)
            break
    except Exception as e:
        print("backend yok:", backend, e, flush=True)
scene.cycles.device = "GPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = RES_X, RES_Y
scene.render.resolution_percentage = 100
scene.frame_start, scene.frame_end = FRAME_START, FRAME_END
scene.render.filepath = os.path.join(WORK, "frames", "frame_")
scene.render.image_settings.file_format = "PNG"

def build_scene():
    """SAHNE KODU BURAYA: nesneler, materyaller, isik, kamera,
    animasyon (bpy). Varsayilan kuup silinir."""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    # TODO: sahneyi kur

build_scene()
bpy.ops.render.render(animation=True)
print("RENDER BITTI:", FRAME_START, "-", FRAME_END, flush=True)
'''


def main():
    os.makedirs(os.path.join(WORK, "frames"), exist_ok=True)
    blender = ensure_blender()
    scene_py = os.path.join(WORK, "scene_render.py")
    header = (f"WORK={WORK!r}\nFRAME_START={FRAME_START}\n"
              f"FRAME_END={FRAME_END}\nRES_X={RES_X}\nRES_Y={RES_Y}\n"
              f"SAMPLES={SAMPLES}\n")
    with open(scene_py, "w") as f:
        f.write(header + SCENE_CODE)
    r = subprocess.run([blender, "-b", "--python", scene_py],
                       capture_output=True, text=True)
    print(r.stdout[-3000:])
    if r.returncode != 0:
        print(r.stderr[-3000:], file=sys.stderr)
        sys.exit(r.returncode)
    frames = sorted(os.listdir(os.path.join(WORK, "frames")))
    print(f"Kare sayisi: {len(frames)}")


if __name__ == "__main__":
    main()
