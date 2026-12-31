#!/usr/bin/env python3
"""Kamolon Choyi v3 — Physics-Driven Syrup Pour Hero Test (Blender 4.2+ Cycles).

Upgrades addressing Aura's Gate 2 v2 critique & reference photos (photo-1..7):
- Rigid Body MESH collision settlement: 4 matte orange slices + 5 lush mint sprigs settle
  physically inside a hidden watertight teapot collider (strict vertex containment assertion).
- Real Mantaflow FLIP viscous liquid simulation: brushed-steel Japanese bell jigger pouring
  continuous glossy ruby syrup over its lower lip into a pre-existing pool, colliding with
  settled orange slices for natural splashes, ripples, meniscus & rising level (leakage assertion).
- Real thick-walled borosilicate glass (2.5mm wall, 5mm cushion, Transmission=1.0, IOR=1.50,
  NO shadow-ray transparency cheat), interior condensation droplets, faceted crystal lid
  resting grounded on the foreground tabletop.
- Three-point softbox lighting + reflection-only procedural studio HDRI + negative fill cards
  + backlit cloudy volumetric steam + dark roasted walnut tabletop.
- Cycles Shadow Caustics (caster: glass/crystal/syrup, receiver: table, lights: key/rim) + AgX.
- Hero camera: 68mm, f/9.0, 70-75% vertical frame coverage (1080x1920, 8-bit PNG).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import sys
import time
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

TEX_DIR = Path("/tmp/kamolon_textures")
RES_X = 1080
RES_Y = 1920


# ---------------------------------------------------------------------------
# Core helpers
# ---------------------------------------------------------------------------

def srgb(hex_str: str) -> tuple[float, float, float]:
    h = hex_str.lstrip("#")
    vals = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in vals)


def set_input(node, names, val):
    if isinstance(names, str):
        names = (names,)
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = val
            return node.inputs[n]
    return None


def load_image(path: Path, colorspace: str = "sRGB"):
    for img in bpy.data.images:
        if img.filepath and Path(bpy.path.abspath(img.filepath)) == path:
            img.colorspace_settings.name = colorspace
            return img
    img = bpy.data.images.load(str(path))
    img.colorspace_settings.name = colorspace
    return img


def get_col(name: str):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def link_obj(obj, col=None):
    col = col or bpy.context.scene.collection
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def shade_smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True


def shade_flat(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = False


def recalc_normals(bm: bmesh.types.BMesh):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def make_empty(name: str, loc=(0, 0, 0), col=None):
    obj = bpy.data.objects.new(name, None)
    obj.location = loc
    return link_obj(obj, col)


def aim_at(obj, target, track_axis="TRACK_NEGATIVE_Z", up_axis="UP_Y"):
    c = obj.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis = track_axis
    c.up_axis = up_axis
    return c


def catmull_rom_2d(pts: list[tuple[float, float]], samples_per_seg: int = 5) -> list[tuple[float, float]]:
    if len(pts) < 3:
        return pts
    out: list[tuple[float, float]] = []
    ext = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            r = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            z = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((max(0.0, r), z))
    out.append(pts[-1])
    return out


def screw_lathe(name: str, profile_rz: list[tuple[float, float]], steps: int = 96, subsurf: int = 1, col=None, apply_mods: bool = False):
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0.0, z)) for r, z in profile_rz]
    for a, b in zip(verts[:-1], verts[1:]):
        bm.edges.new((a, b))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)

    sc = obj.modifiers.new("Screw", "SCREW")
    sc.axis = "Z"
    sc.angle = 2.0 * math.pi
    sc.steps = steps
    sc.render_steps = steps
    sc.use_merge_vertices = True
    sc.merge_threshold = 0.00012
    sc.use_normal_calculate = True
    sc.use_smooth_shade = True

    if subsurf > 0:
        ss = obj.modifiers.new("Subsurf", "SUBSURF")
        ss.levels = subsurf
        ss.render_levels = subsurf

    if apply_mods:
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        ev = obj.evaluated_get(deps)
        new_mesh = bpy.data.meshes.new_from_object(ev)
        obj.modifiers.clear()
        old = obj.data
        obj.data = new_mesh
        obj.data.name = name
        if old.users == 0:
            bpy.data.meshes.remove(old)
        bm2 = bmesh.new()
        bm2.from_mesh(obj.data)
        recalc_normals(bm2)
        bm2.to_mesh(obj.data)
        bm2.free()
        shade_smooth(obj)
    return obj


def set_caustics_flag(obj, caster: bool = False, receiver: bool = False):
    if hasattr(obj, "cycles"):
        if hasattr(obj.cycles, "is_caustics_caster"):
            obj.cycles.is_caustics_caster = caster
        if hasattr(obj.cycles, "is_caustics_receiver"):
            obj.cycles.is_caustics_receiver = receiver


def set_light_caustics(light_obj, enabled: bool = True):
    if hasattr(light_obj.data, "cycles") and hasattr(light_obj.data.cycles, "is_caustics_light"):
        light_obj.data.cycles.is_caustics_light = enabled


# ---------------------------------------------------------------------------
# Cycles + AgX + Shadow Caustics Setup
# ---------------------------------------------------------------------------

def reset_scene(res_x: int = RES_X, res_y: int = RES_Y, fps: int = 25):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = fps
    s.render.resolution_x = res_x
    s.render.resolution_y = res_y
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.color_depth = "8"
    s.render.image_settings.compression = 15
    s.frame_start = 1
    s.frame_end = 55
    return s


def setup_cycles_agx(samples: int = 96, adaptive_threshold: float = 0.02, exposure: float = 0.15):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    backend_used = "CPU"
    active_devs = []

    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = []
            for dev in prefs.devices:
                use_it = dev.type == backend
                dev.use = use_it
                if use_it:
                    gpus.append(dev.name)
            if not gpus:
                for dev in prefs.devices:
                    use_it = dev.type != "CPU"
                    dev.use = use_it
                    if use_it:
                        gpus.append(dev.name)
            if gpus:
                backend_used = backend
                active_devs = gpus
                s.cycles.device = "GPU"
                break
        except Exception as e:
            print(f"[GPU] backend {backend} unavailable: {e}", flush=True)

    if not active_devs:
        s.cycles.device = "CPU"

    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = adaptive_threshold
    s.cycles.adaptive_min_samples = max(8, min(24, samples // 2))
    s.cycles.seed = 0
    if hasattr(s.cycles, "use_animated_seed"):
        s.cycles.use_animated_seed = False

    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(s.cycles, "denoising_prefilter"):
        s.cycles.denoising_prefilter = "ACCURATE"
    if hasattr(s.cycles, "denoising_use_gpu"):
        try:
            s.cycles.denoising_use_gpu = (backend_used in ("OPTIX", "CUDA"))
        except Exception as e:
            print(f"[GPU] denoising_use_gpu fallback CPU: {e}", flush=True)

    s.cycles.max_bounces = 16
    s.cycles.diffuse_bounces = 4
    s.cycles.glossy_bounces = 10
    s.cycles.transmission_bounces = 14
    s.cycles.transparent_max_bounces = 24
    s.cycles.volume_bounces = 2
    if hasattr(s.cycles, "volume_step_rate"):
        s.cycles.volume_step_rate = 1.2
    if hasattr(s.cycles, "volume_max_steps"):
        s.cycles.volume_max_steps = 64

    # Real Cycles Shadow Caustics (MNEE) + reflective/refractive caustics enabled!
    s.cycles.caustics_reflective = True
    s.cycles.caustics_refractive = True
    s.cycles.sample_clamp_direct = 16.0
    s.cycles.sample_clamp_indirect = 8.0
    s.cycles.blur_glossy = 0.08
    s.render.use_persistent_data = True
    s.render.use_motion_blur = False

    # Activate AgX directly (do NOT gate on bl_rna enum_items, which returns ['NONE'] in headless Blender 4.2!)
    vt = s.view_settings
    for cand_vt in ("AgX", "Filmic"):
        try:
            vt.view_transform = cand_vt
            break
        except Exception as e:
            print(f"[COLOR] view_transform '{cand_vt}' failed: {e}", flush=True)
    for cand_lk in ("AgX - Medium High Contrast", "Medium High Contrast", "None"):
        try:
            vt.look = cand_lk
            break
        except Exception:
            continue
    vt.exposure = exposure
    vt.gamma = 1.0
    print(
        f"[CYCLES] backend={backend_used} devices={active_devs} samples={samples} "
        f"caustics=(ref:{s.cycles.caustics_reflective},refr:{s.cycles.caustics_refractive}) "
        f"view_transform='{vt.view_transform}' look='{vt.look}' exposure={vt.exposure}",
        flush=True,
    )
    return backend_used, active_devs


# ---------------------------------------------------------------------------
# Photorealistic PBR Shaders
# ---------------------------------------------------------------------------

def mat_crystal_glass_v3(name="Mat_CrystalGlass_v3"):
    """True thick refractive borosilicate glass (IOR 1.50, zero shadow-ray cheat for real caustics!)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (0.992, 0.996, 0.990, 1.0))
    set_input(bsdf, ("Transmission Weight", "Transmission"), 1.0)
    set_input(bsdf, "IOR", 1.50)
    set_input(bsdf, "Roughness", 0.006)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.55)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.14)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.004)
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = (*srgb("#F4FAF2"), 1.0)
    vol.inputs["Density"].default_value = 1.8
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m


def mat_crystal_knob(name="Mat_CrystalKnob"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (1.0, 0.995, 0.985, 1.0))
    set_input(bsdf, ("Transmission Weight", "Transmission"), 1.0)
    set_input(bsdf, "IOR", 1.66)
    set_input(bsdf, "Roughness", 0.004)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.003)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def mat_condensation(name="Mat_Condensation"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (0.99, 0.995, 1.0, 1.0))
    set_input(bsdf, ("Transmission Weight", "Transmission"), 1.0)
    set_input(bsdf, "IOR", 1.333)
    set_input(bsdf, "Roughness", 0.015)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def mat_gold(name="Mat_ChampagneGold", hex_col="#E8C678", roughness=0.09):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb(hex_col), 1.0))
    set_input(bsdf, "Metallic", 1.0)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, ("Anisotropic",), 0.18)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 320.0
    ns.inputs["Detail"].default_value = 4.0
    rm = nt.nodes.new("ShaderNodeMapRange")
    rm.inputs["To Min"].default_value = max(0.04, roughness - 0.02)
    rm.inputs["To Max"].default_value = roughness + 0.03
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], rm.inputs["Value"])
    nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
    return m


def mat_brushed_steel(name="Mat_BrushedSteel_Jigger", hex_col="#D8DDE2", roughness=0.21):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb(hex_col), 1.0))
    set_input(bsdf, "Metallic", 1.0)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, ("Anisotropic",), 0.55)
    # Fine circumferential brushed lathe lines along Z
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (12.0, 12.0, 420.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 10.0
    ns.inputs["Detail"].default_value = 5.0
    ns.inputs["Roughness"].default_value = 0.6
    rm = nt.nodes.new("ShaderNodeMapRange")
    rm.inputs["To Min"].default_value = 0.14
    rm.inputs["To Max"].default_value = 0.28
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.055
    bp.inputs["Distance"].default_value = 0.00025
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], rm.inputs["Value"])
    nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_ruby_syrup_flip(name="Mat_RubySyrup_FLIP"):
    """Jewel-toned translucent ruby berry syrup visible even in thin 6-8mm streams."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (*srgb("#DF1E30"), 1.0))
    set_input(bsdf, ("Transmission Weight", "Transmission"), 0.96)
    set_input(bsdf, "IOR", 1.36)
    set_input(bsdf, "Roughness", 0.018)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.32)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.008)

    v_abs = nt.nodes.new("ShaderNodeVolumeAbsorption")
    v_abs.inputs["Color"].default_value = (*srgb("#8A0614"), 1.0)
    v_abs.inputs["Density"].default_value = 95.0
    v_sc = nt.nodes.new("ShaderNodeVolumeScatter")
    v_sc.inputs["Color"].default_value = (*srgb("#FF1E32"), 1.0)
    v_sc.inputs["Density"].default_value = 3.5
    v_sc.inputs["Anisotropy"].default_value = 0.65
    v_add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(v_abs.outputs["Volume"], v_add.inputs[0])
    nt.links.new(v_sc.outputs["Volume"], v_add.inputs[1])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(v_add.outputs["Shader"], out.inputs["Volume"])
    return m


def mat_orange_flesh(name="Mat_OrangeFlesh"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "IOR", 1.36)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.08)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.36)
    set_input(bsdf, "Subsurface Scale", 0.006)
    set_input(bsdf, ("Transmission Weight", "Transmission"), 0.14)
    set_input(bsdf, "Roughness", 0.56)
    for key, fn, cs in (("Base Color", "orange_flesh_albedo.png", "sRGB"), ("Roughness", "orange_flesh_rough.png", "Non-Color")):
        p = TEX_DIR / fn
        if p.exists():
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = load_image(p, cs)
            nt.links.new(t.outputs["Color"], bsdf.inputs[key])
    bp_p = TEX_DIR / "orange_flesh_bump.png"
    if bp_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(bp_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.44
        bp.inputs["Distance"].default_value = 0.0022
        nt.links.new(t.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_orange_peel(name="Mat_OrangePeel"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Roughness", 0.62)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.08)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.18)
    set_input(bsdf, "Subsurface Scale", 0.003)
    ap_p = TEX_DIR / "orange_peel_albedo.png"
    if ap_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(ap_p, "sRGB")
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    bp_p = TEX_DIR / "orange_peel_bump.png"
    if bp_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(bp_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.48
        bp.inputs["Distance"].default_value = 0.0018
        nt.links.new(t.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_mint_leaf(name="Mat_MintLeaf"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Roughness", 0.46)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.14)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.36)
    set_input(bsdf, "Subsurface Scale", 0.005)
    ap_p = TEX_DIR / "mint_leaf_albedo.png"
    if ap_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(ap_p, "sRGB")
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    bp_p = TEX_DIR / "mint_leaf_bump.png"
    if bp_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(bp_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.46
        bp.inputs["Distance"].default_value = 0.0016
        nt.links.new(t.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_dark_table(name="Mat_DarkWalnutTable"):
    """Rich roasted-walnut artisan tabletop catching glowing ruby & golden caustics."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Roughness", 0.78)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.09)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.0)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.40)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (3.2, 3.2, 1.0)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    ap_p = TEX_DIR / "walnut_wood.png"
    if ap_p.exists():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = load_image(ap_p, "sRGB")
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 0.92
        hsv.inputs["Value"].default_value = 0.055
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        nt.links.new(t.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        set_input(bsdf, "Base Color", (*srgb("#120A06"), 1.0))

    bp_p = TEX_DIR / "walnut_wood_bump.png"
    if bp_p.exists():
        tb = nt.nodes.new("ShaderNodeTexImage")
        tb.image = load_image(bp_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.34
        bp.inputs["Distance"].default_value = 0.0024
        rm = nt.nodes.new("ShaderNodeMapRange")
        rm.inputs["To Min"].default_value = 0.72
        rm.inputs["To Max"].default_value = 0.88
        nt.links.new(mp.outputs["Vector"], tb.inputs["Vector"])
        nt.links.new(tb.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(tb.outputs["Color"], rm.inputs["Value"])
        nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])
    return m


def mat_moody_backdrop(name="Mat_MoodyBackdrop"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    dist = nt.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = (0.04, 0.58, 0.16)
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value = 0.08
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = 1.0
    mr.inputs["To Max"].default_value = 0.0
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value = (*srgb("#0B0604"), 1.0)
    mx.inputs[7].default_value = (*srgb("#2F190D"), 1.0)
    nt.links.new(tc.outputs["Object"], dist.inputs[0])
    nt.links.new(dist.outputs["Value"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mx.inputs[0])
    nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.92)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.08)
    return m


def mat_volumetric_steam(name="Mat_BacklitSteam", height=0.14):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*srgb("#FFF4E4"), 1.0)
    pv.inputs["Anisotropy"].default_value = 0.72
    pv.inputs["Emission Strength"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    z_norm = nt.nodes.new("ShaderNodeMapRange")
    z_norm.inputs["From Min"].default_value = 0.0
    z_norm.inputs["From Max"].default_value = height
    z_norm.inputs["To Min"].default_value = 0.0
    z_norm.inputs["To Max"].default_value = 1.0

    v_ramp = nt.nodes.new("ShaderNodeValToRGB")
    v_ramp.color_ramp.interpolation = "B_SPLINE"
    v_ramp.color_ramp.elements[0].position = 0.0
    v_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e1 = v_ramp.color_ramp.elements.new(0.18)
    e1.color = (1.0, 1.0, 1.0, 1.0)
    e2 = v_ramp.color_ramp.elements.new(0.50)
    e2.color = (0.48, 0.48, 0.48, 1.0)
    v_ramp.color_ramp.elements[1].position = 0.90
    v_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)

    comb_xy = nt.nodes.new("ShaderNodeCombineXYZ")
    r_len = nt.nodes.new("ShaderNodeVectorMath")
    r_len.operation = "LENGTH"
    r_max = nt.nodes.new("ShaderNodeMapRange")
    r_max.inputs["From Min"].default_value = 0.0
    r_max.inputs["From Max"].default_value = 1.0
    r_max.inputs["To Min"].default_value = 0.036
    r_max.inputs["To Max"].default_value = 0.072
    r_div = nt.nodes.new("ShaderNodeMath")
    r_div.operation = "DIVIDE"
    r_fade = nt.nodes.new("ShaderNodeMapRange")
    r_fade.interpolation_type = "SMOOTHSTEP"
    r_fade.inputs["From Min"].default_value = 0.15
    r_fade.inputs["From Max"].default_value = 0.94
    r_fade.inputs["To Min"].default_value = 1.0
    r_fade.inputs["To Max"].default_value = 0.0

    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.3, 1.3, 0.85)
    mp.inputs["Location"].default_value = (0.2, -0.1, -0.55)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 16.0
    ns.inputs["Detail"].default_value = 6.0
    ns.inputs["Roughness"].default_value = 0.60
    ns.inputs["Distortion"].default_value = 1.50
    n_map = nt.nodes.new("ShaderNodeMapRange")
    n_map.interpolation_type = "SMOOTHSTEP"
    n_map.inputs["From Min"].default_value = 0.50
    n_map.inputs["From Max"].default_value = 0.84
    n_map.inputs["To Min"].default_value = 0.0
    n_map.inputs["To Max"].default_value = 1.0

    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"
    ds = nt.nodes.new("ShaderNodeMath"); ds.operation = "MULTIPLY"; ds.inputs[1].default_value = 0.85

    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], z_norm.inputs["Value"])
    nt.links.new(z_norm.outputs["Result"], v_ramp.inputs["Fac"])
    nt.links.new(z_norm.outputs["Result"], r_max.inputs["Value"])
    nt.links.new(sep.outputs["X"], comb_xy.inputs["X"])
    nt.links.new(sep.outputs["Y"], comb_xy.inputs["Y"])
    nt.links.new(comb_xy.outputs["Vector"], r_len.inputs[0])
    nt.links.new(r_len.outputs["Value"], r_div.inputs[0])
    nt.links.new(r_max.outputs["Result"], r_div.inputs[1])
    nt.links.new(r_div.outputs["Value"], r_fade.inputs["Value"])
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], n_map.inputs["Value"])
    nt.links.new(v_ramp.outputs["Color"], m1.inputs[0])
    nt.links.new(r_fade.outputs["Result"], m1.inputs[1])
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(n_map.outputs["Result"], m2.inputs[1])
    nt.links.new(m2.outputs["Value"], ds.inputs[0])
    nt.links.new(ds.outputs["Value"], pv.inputs["Density"])
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return m


def mat_neg_fill(name="Mat_NegFillCard"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (0.008, 0.008, 0.009, 1.0))
    set_input(bsdf, "Roughness", 0.95)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.02)
    return m


# ---------------------------------------------------------------------------
# Teapot Geometry + Exact Inner Profile
# ---------------------------------------------------------------------------

def _teapot_outer_control_pts() -> list[tuple[float, float]]:
    return [
        (0.000, 0.000), (0.044, 0.000), (0.056, 0.0025), (0.068, 0.009),
        (0.078, 0.022), (0.0835, 0.038), (0.084, 0.054), (0.0805, 0.071),
        (0.073, 0.086), (0.0625, 0.099), (0.0568, 0.109), (0.0564, 0.121),
        (0.0568, 0.1285),
    ]


def _teapot_outer_smooth() -> list[tuple[float, float]]:
    return catmull_rom_2d(_teapot_outer_control_pts(), samples_per_seg=4)


def teapot_inner_radius_at(z: float) -> float:
    pts = _teapot_outer_smooth()
    wall = 0.0025
    if z <= 0.0052:
        return 0.041
    for (r0, z0), (r1, z1) in zip(pts[:-1], pts[1:]):
        if z0 <= z <= z1 and z1 > z0:
            t = (z - z0) / (z1 - z0)
            return max(0.01, (r0 + (r1 - r0) * t) - wall)
    return 0.0543


def build_teapot_v3(col):
    rig = make_empty("TeapotRig", (0, 0, 0), col)
    glass_mat = mat_crystal_glass_v3()
    gold_mat = mat_gold()
    steel_mat = mat_brushed_steel("Mat_SpoutCoilSteel", "#DCE0E6", 0.12)
    crystal_mat = mat_crystal_knob()

    outer = _teapot_outer_smooth()
    wall = 0.0025
    inner = [(max(0.0, r - wall), z) for r, z in reversed(outer[1:]) if z > 0.0050]
    inner += [(0.036, 0.0058), (0.0, 0.0052)]
    lip_mid_r = outer[-1][0] - wall * 0.5
    profile = outer + [
        (outer[-1][0] - 0.0002, outer[-1][1] + 0.0014),
        (lip_mid_r, outer[-1][1] + 0.0021),
        (outer[-1][0] - wall + 0.0002, outer[-1][1] + 0.0014),
    ] + inner
    body = screw_lathe("Teapot_GlassBody", profile, steps=96, subsurf=1, col=col, apply_mods=True)
    body.data.materials.append(glass_mat)
    body.parent = rig
    set_caustics_flag(body, caster=True, receiver=False)

    # Slender beveled glass spout + stainless coil strainer
    bm = bmesh.new()
    segs = 48
    stations = [(0.000, 0.0160, 0.0138), (0.010, 0.0150, 0.0130), (0.026, 0.0139, 0.0120), (0.044, 0.0130, 0.0112), (0.056, 0.0126, 0.0108)]
    out_rings, in_rings = [], []
    for z, ro, ri in stations:
        o_r, i_r = [], []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            shear = ((z - 0.044) / 0.012) * 0.0038 * math.cos(a) if z >= 0.044 else 0.0
            beak = ((z - 0.044) / 0.012) * 0.0022 * (max(0.0, -math.cos(a)) ** 4) if z >= 0.044 else 0.0
            o_r.append(bm.verts.new(((ro + beak) * math.cos(a), ro * math.sin(a), z + shear)))
            i_r.append(bm.verts.new(((ri + beak * 0.7) * math.cos(a), ri * math.sin(a), z + shear)))
        out_rings.append(o_r)
        in_rings.append(i_r)
    z_top, ro_t, ri_t = stations[-1]
    rm = 0.5 * (ro_t + ri_t)
    mid_ring = [bm.verts.new(((rm + 0.00187 * (max(0.0, -math.cos(2 * math.pi * k / segs)) ** 4)) * math.cos(2 * math.pi * k / segs), rm * math.sin(2 * math.pi * k / segs), z_top + 0.0038 * math.cos(2 * math.pi * k / segs) + 0.0010)) for k in range(segs)]
    for r0, r1 in zip(out_rings[:-1], out_rings[1:]):
        for k in range(segs):
            nk = (k + 1) % segs
            bm.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
    for r0, r1 in zip(in_rings[:-1], in_rings[1:]):
        for k in range(segs):
            nk = (k + 1) % segs
            bm.faces.new((r0[nk], r0[k], r1[k], r1[nk]))
    for k in range(segs):
        nk = (k + 1) % segs
        bm.faces.new((out_rings[-1][k], out_rings[-1][nk], mid_ring[nk], mid_ring[k]))
        bm.faces.new((mid_ring[k], mid_ring[nk], in_rings[-1][nk], in_rings[-1][k]))
        bm.faces.new((in_rings[0][k], in_rings[0][nk], out_rings[0][nk], out_rings[0][k]))
    recalc_normals(bm)
    smesh = bpy.data.meshes.new("Teapot_Spout")
    bm.to_mesh(smesh)
    bm.free()
    spout = bpy.data.objects.new("Teapot_Spout", smesh)
    spout.data.materials.append(glass_mat)
    shade_smooth(spout)
    spout.location = (-0.068, 0.0, 0.065)
    spout.rotation_euler = (0.0, -math.pi * 0.5 + math.radians(37.0), 0.0)
    link_obj(spout, col).parent = rig
    set_caustics_flag(spout, caster=True, receiver=False)

    cv = bpy.data.curves.new("SpoutCoilCurve", "CURVE")
    cv.dimensions = "3D"
    cv.bevel_depth = 0.00055
    cv.bevel_resolution = 6
    sp = cv.splines.new("POLY")
    n_pts = 140
    sp.points.add(n_pts - 1)
    for i in range(n_pts):
        t = i / (n_pts - 1)
        ang = t * 8.0 * 2.0 * math.pi
        sp.points[i].co = (0.0098 * math.cos(ang), 0.0098 * math.sin(ang), 0.002 + t * 0.017, 1.0)
    coil = bpy.data.objects.new("Teapot_SpoutStrainer", cv)
    coil.data.materials.append(steel_mat)
    coil.location = spout.location.copy()
    coil.rotation_euler = spout.rotation_euler.copy()
    link_obj(coil, col).parent = rig

    # Champagne-gold curved ribbon handle
    prof_cv = bpy.data.curves.new("HandleProfile", "CURVE")
    prof_cv.dimensions = "2D"
    psp = prof_cv.splines.new("POLY")
    psp.use_cyclic_u = True
    psp.points.add(19)
    for i in range(20):
        a = 2.0 * math.pi * i / 20
        ca, sa = math.cos(a), math.sin(a)
        psp.points[i].co = (math.copysign(abs(ca) ** 0.72, ca) * 0.0014, math.copysign(abs(sa) ** 0.72, sa) * 0.0030, 0.0, 1.0)
    prof_obj = bpy.data.objects.new("HandleProfileObj", prof_cv)
    link_obj(prof_obj, col)
    prof_obj.hide_render = True
    prof_obj.hide_viewport = True

    h_cv = bpy.data.curves.new("HandleCurve", "CURVE")
    h_cv.dimensions = "3D"
    h_cv.resolution_u = 40
    h_cv.bevel_mode = "OBJECT"
    h_cv.bevel_object = prof_obj
    h_cv.use_fill_caps = True
    bsp = h_cv.splines.new("BEZIER")
    pts_h = [
        ((0.0562, 0.0, 0.108), (0.048, 0.0, 0.107), (0.075, 0.0, 0.116)),
        ((0.120, 0.0, 0.102), (0.101, 0.0, 0.116), (0.136, 0.0, 0.086)),
        ((0.131, 0.0, 0.053), (0.139, 0.0, 0.072), (0.119, 0.0, 0.032)),
        ((0.0745, 0.0, 0.024), (0.098, 0.0, 0.022), (0.068, 0.0, 0.025)),
    ]
    bsp.bezier_points.add(len(pts_h) - 1)
    for bp, (co, hl, hr) in zip(bsp.bezier_points, pts_h):
        bp.co = co; bp.handle_left = hl; bp.handle_right = hr
    handle = bpy.data.objects.new("Teapot_GoldHandle", h_cv)
    handle.data.materials.append(gold_mat)
    link_obj(handle, col).parent = rig

    for cname, loc, rot in [
        ("HandleFillet_Top", (0.057, 0.0, 0.108), (0.0, math.radians(80), 0.0)),
        ("HandleFillet_Bot", (0.0755, 0.0, 0.024), (0.0, math.radians(96), 0.0)),
    ]:
        fo = screw_lathe(cname, [(0.0052, -0.0020), (0.0050, 0.0002), (0.0036, 0.0018), (0.0028, 0.0032), (0.0, 0.0032)], steps=40, subsurf=1, col=col, apply_mods=True)
        fo.data.materials.append(gold_mat)
        fo.scale = (0.72, 1.15, 1.0)
        fo.location = loc
        fo.rotation_euler = rot
        fo.parent = rig

    # Interior condensation micro-droplets strictly inside upper shoulder/neck
    rng = random.Random(303)
    bm_d = bmesh.new()
    for _ in range(115):
        z = rng.uniform(0.088, 0.124)
        ang = rng.uniform(-math.pi * 0.92, math.pi * 0.08)  # mostly camera-facing side
        r = teapot_inner_radius_at(z) - 0.0005
        rad = rng.uniform(0.00045, 0.00135)
        sx, sy, sz = rad * 0.72, rad, rad * rng.uniform(1.0, 1.45)
        mat = Matrix.Translation((r * math.cos(ang), r * math.sin(ang), z)) @ Matrix.Rotation(ang, 4, "Z") @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_icosphere(bm_d, subdivisions=1, radius=1.0, matrix=mat)
    recalc_normals(bm_d)
    dmesh = bpy.data.meshes.new("Teapot_Condensation")
    bm_d.to_mesh(dmesh)
    bm_d.free()
    cond = bpy.data.objects.new("Teapot_Condensation", dmesh)
    cond.data.materials.append(mat_condensation())
    shade_smooth(cond)
    link_obj(cond, col).parent = rig

    # Champagne-gold lid + diamond-cut crystal knob resting grounded on foreground right table (z=0.0)
    lid_rig = make_empty("LidRig", (0.088, -0.095, 0.0), col)
    lid_prof = [
        (0.000, 0.000), (0.0445, 0.000), (0.0468, 0.0010), (0.0472, 0.0038), (0.0465, 0.0056),
        (0.0445, 0.0062), (0.0135, 0.0062), (0.0112, 0.0074), (0.0102, 0.0094),
        (0.0074, 0.0110), (0.0092, 0.0128), (0.0092, 0.0144), (0.0062, 0.0160),
        (0.0058, 0.0196), (0.0086, 0.0220), (0.0086, 0.0238), (0.0062, 0.0252),
        (0.0094, 0.0276), (0.0096, 0.0294), (0.000, 0.0294),
    ]
    lid_obj = screw_lathe("Teapot_GoldLid_Rest", lid_prof, steps=96, subsurf=1, col=col, apply_mods=True)
    lid_obj.data.materials.append(gold_mat)
    lid_obj.parent = lid_rig

    bm_k = bmesh.new()
    bmesh.ops.create_icosphere(bm_k, subdivisions=2, radius=0.0155)
    for v in bm_k.verts:
        v.co.z *= 0.94
        v.co.z += 0.0432
    bmesh.ops.bevel(bm_k, geom=list(bm_k.edges), offset=0.00022, segments=1, affect="EDGES", clamp_overlap=True)
    recalc_normals(bm_k)
    km = bpy.data.meshes.new("Teapot_CrystalKnob_Rest")
    bm_k.to_mesh(km)
    bm_k.free()
    ko = bpy.data.objects.new("Teapot_CrystalKnob_Rest", km)
    shade_flat(ko)
    ko.data.materials.append(crystal_mat)
    set_caustics_flag(ko, caster=True, receiver=False)
    link_obj(ko, col).parent = lid_rig

    return {"rig": rig, "body": body, "spout": spout, "lid": lid_rig}


# ---------------------------------------------------------------------------
# Realistic Orange Half-Slices & Single-Mesh Mint Sprigs
# ---------------------------------------------------------------------------

def build_orange_slice_mesh(name: str, radius=0.034, thickness=0.0072, arc_deg=182.0, col=None):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs_a, segs_r = 44, 10
    arc = math.radians(arc_deg)
    a0 = -arc * 0.5
    top_rings, bot_rings = [], []
    for ir in range(segs_r + 1):
        rf = ir / segs_r
        r = max(0.0004, rf * radius)
        edge_bevel = 1.0 - 0.14 * (rf ** 6)
        ht = 0.5 * thickness * edge_bevel
        tr, br = [], []
        for ia in range(segs_a + 1):
            af = ia / segs_a
            a = a0 + af * arc
            x, y = r * math.sin(a), r * math.cos(a)
            tr.append(bm.verts.new((x, y, ht)))
            br.append(bm.verts.new((x, y, -ht)))
        top_rings.append(tr)
        bot_rings.append(br)

    def uv_of(r_frac, ang):
        return (0.5 + 0.48 * r_frac * math.sin(ang), 0.5 + 0.48 * r_frac * math.cos(ang))

    for ir in range(segs_r):
        rf0, rf1 = ir / segs_r, (ir + 1) / segs_r
        for ia in range(segs_a):
            ang0, ang1 = a0 + (ia / segs_a) * arc, a0 + ((ia + 1) / segs_a) * arc
            ft = bm.faces.new((top_rings[ir][ia], top_rings[ir + 1][ia], top_rings[ir + 1][ia + 1], top_rings[ir][ia + 1]))
            ft.material_index = 0
            for lp, uv in zip(ft.loops, [uv_of(rf0, ang0), uv_of(rf1, ang0), uv_of(rf1, ang1), uv_of(rf0, ang1)]):
                lp[uv_layer].uv = uv
            fb = bm.faces.new((bot_rings[ir][ia + 1], bot_rings[ir + 1][ia + 1], bot_rings[ir + 1][ia], bot_rings[ir][ia]))
            fb.material_index = 0
            for lp, uv in zip(fb.loops, [uv_of(rf0, ang1), uv_of(rf1, ang1), uv_of(rf1, ang0), uv_of(rf0, ang0)]):
                lp[uv_layer].uv = uv
    for ia in range(segs_a):
        f_r = bm.faces.new((top_rings[-1][ia], bot_rings[-1][ia], bot_rings[-1][ia + 1], top_rings[-1][ia + 1]))
        f_r.material_index = 1
        u0, u1 = ia / segs_a, (ia + 1) / segs_a
        for lp, uv in zip(f_r.loops, [(u0, 1.0), (u0, 0.0), (u1, 0.0), (u1, 1.0)]):
            lp[uv_layer].uv = uv
    for ir in range(segs_r):
        f1 = bm.faces.new((top_rings[ir + 1][0], bot_rings[ir + 1][0], bot_rings[ir][0], top_rings[ir][0]))
        f1.material_index = 0
        f2 = bm.faces.new((top_rings[ir][-1], bot_rings[ir][-1], bot_rings[ir + 1][-1], top_rings[ir + 1][-1]))
        f2.material_index = 0
        for lp in list(f1.loops) + list(f2.loops):
            lp[uv_layer].uv = (0.5, 0.5)
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_orange_flesh())
    obj.data.materials.append(mat_orange_peel())
    shade_smooth(obj)
    return link_obj(obj, col)


def _add_mint_leaf_to_bm(bm, uv_layer, length, width, curl, xform: Matrix):
    nu, nv = 10, 16
    grid = []
    for iv in range(nv + 1):
        v = iv / nv
        w_env = math.sin(math.pi * (v ** 0.78))
        tooth = 0.0
        if 0.08 < v < 0.94:
            phase = (v * 9.5) % 1.0
            tooth = 0.14 * (phase ** 0.6 if phase < 0.72 else (1.0 - phase) / 0.28)
        half_w = 0.5 * width * w_env * (0.94 + tooth)
        row = []
        for iu in range(nu + 1):
            u = iu / nu
            du = u - 0.5
            vein_coord = v * 12.0 - abs(du) * 10.0
            pucker = 0.0010 * (math.sin(vein_coord * math.pi) ** 2) * (1.0 - abs(du) * 1.4)
            z = (-0.0085 * curl * ((v - 0.30) ** 2)) + (0.0040 * abs(du)) + pucker
            co = xform @ Vector((du * 2.0 * half_w, v * length, z))
            row.append(bm.verts.new(co))
        grid.append(row)
    for iv in range(nv):
        for iu in range(nu):
            f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
            for lp, uv in zip(f.loops, [(iu / nu, iv / nv), ((iu + 1) / nu, iv / nv), ((iu + 1) / nu, (iv + 1) / nv), (iu / nu, (iv + 1) / nv)]):
                lp[uv_layer].uv = uv


def build_mint_sprig_mesh(name: str, scale: float = 0.90, col=None):
    """Single watertight-ready mesh mint sprig so Rigid Body settles the whole sprig cleanly."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loc, rot, sc, curl in [
        ((0.0, 0.0, 0.0), (0.20, 0.05, 0.08), 1.04 * scale, 1.15),
        ((0.0, 0.0, 0.002), (0.28, 0.14, 1.28), 0.92 * scale, 0.95),
        ((0.0, 0.0, 0.002), (0.24, -0.12, -1.32), 0.88 * scale, 1.05),
        ((0.0, 0.004, 0.005), (0.45, 0.08, 2.75), 0.70 * scale, 0.88),
        ((0.0, 0.005, 0.006), (0.50, -0.10, -2.45), 0.64 * scale, 1.10),
    ]:
        xf = Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
        _add_mint_leaf_to_bm(bm, uv_layer, 0.032 * sc, 0.020 * sc, curl, xf)
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_mint_leaf())
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = 0.0006
    shade_smooth(obj)
    return link_obj(obj, col)


# ---------------------------------------------------------------------------
# Rigid Body Mesh Collision Settlement (strict containment inside glass!)
# ---------------------------------------------------------------------------

def _build_solid_shell_profile(inner_shrink: float, outer_thick: float, z_floor: float, funnel_top: float | None = None) -> list[tuple[float, float]]:
    outer_pts = _teapot_outer_smooth()
    in_pts = []
    # Floor center -> inner wall upward
    r_floor = max(0.015, teapot_inner_radius_at(z_floor) - inner_shrink)
    in_pts.append((0.0, z_floor))
    for _, z in outer_pts:
        if z > z_floor + 0.001 and z <= 0.1285:
            in_pts.append((max(0.012, teapot_inner_radius_at(z) - inner_shrink), z))
    if funnel_top is not None:
        r_neck = max(0.012, teapot_inner_radius_at(0.1285) - inner_shrink)
        in_pts.append((r_neck, 0.130))
        in_pts.append((r_neck, funnel_top))
        out_pts = [(r_neck + outer_thick, funnel_top), (r_neck + outer_thick, 0.130)]
    else:
        r_neck = in_pts[-1][0]
        out_pts = [(r_neck + outer_thick, 0.131)]
    for _, z in reversed(outer_pts):
        if z > 0.003 and z <= 0.1285:
            out_pts.append((teapot_inner_radius_at(z) - inner_shrink + outer_thick, z))
    out_pts.append((r_floor + outer_thick, max(-0.012, z_floor - outer_thick)))
    out_pts.append((0.0, max(-0.012, z_floor - outer_thick)))
    return in_pts + out_pts


def simulate_rigid_ingredients(col):
    s = bpy.context.scene
    # Ensure clean Rigid Body world
    if not s.rigidbody_world:
        bpy.ops.rigidbody.world_add()
    rbw = s.rigidbody_world
    rbw.substeps_per_frame = 20
    rbw.solver_iterations = 30
    rbw.point_cache.frame_start = 1
    rbw.point_cache.frame_end = 55

    # Hidden watertight passive MESH collider 3.2mm inside glass wall + upper funnel collar
    coll_prof = _build_solid_shell_profile(inner_shrink=0.0032, outer_thick=0.012, z_floor=0.0070, funnel_top=0.29)
    collider = screw_lathe("Teapot_RigidCollider", coll_prof, steps=72, subsurf=0, col=col, apply_mods=True)
    collider.hide_render = True
    bpy.context.view_layer.update()

    for o in bpy.context.selected_objects:
        o.select_set(False)
    collider.select_set(True)
    bpy.context.view_layer.objects.active = collider
    bpy.ops.rigidbody.object_add(type="PASSIVE")
    collider.rigid_body.collision_shape = "MESH"
    collider.rigid_body.mesh_source = "FINAL"
    collider.rigid_body.use_margin = True
    collider.rigid_body.collision_margin = 0.0005
    collider.rigid_body.friction = 0.65
    collider.rigid_body.restitution = 0.06

    # Build 4 orange half-slices + 5 lush mint sprigs staggered cleanly inside funnel (r < 0.032)
    orange_specs = [
        ("Orange_0", 0.034, (-0.012, -0.010, 0.140), (math.radians(72), math.radians(15), math.radians(24))),
        ("Orange_1", 0.033, ( 0.014,  0.006, 0.172), (math.radians(-64), math.radians(22), math.radians(-38))),
        ("Orange_2", 0.032, (-0.006,  0.012, 0.205), (math.radians(52), math.radians(-28), math.radians(82))),
        ("Orange_3", 0.031, ( 0.008, -0.012, 0.236), (math.radians(-58), math.radians(-18), math.radians(130))),
    ]
    mint_specs = [
        ("Mint_0", 0.88, (-0.014, -0.004, 0.156), (math.radians(25), math.radians(12), math.radians(40))),
        ("Mint_1", 0.92, ( 0.010, -0.010, 0.188), (math.radians(-20), math.radians(22), math.radians(-65))),
        ("Mint_2", 0.86, (-0.004,  0.010, 0.220), (math.radians(18), math.radians(-16), math.radians(145))),
        ("Mint_3", 0.90, ( 0.012,  0.008, 0.252), (math.radians(-15), math.radians(14), math.radians(-125))),
        ("Mint_4", 0.84, (-0.010, -0.006, 0.278), (math.radians(30), math.radians(-12), math.radians(15))),
    ]

    oranges = []
    mints = []
    for name, rad, loc, rot in orange_specs:
        o = build_orange_slice_mesh(name, radius=rad, thickness=0.0072, col=col)
        o.location = loc
        o.rotation_euler = rot
        oranges.append(o)
    for name, sc, loc, rot in mint_specs:
        m = build_mint_sprig_mesh(name, scale=sc, col=col)
        m.location = loc
        m.rotation_euler = rot
        mints.append(m)

    actives = oranges + mints
    for obj in actives:
        for o in bpy.context.selected_objects:
            o.select_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.rigidbody.object_add(type="ACTIVE")
        obj.rigid_body.collision_shape = "CONVEX_HULL"
        obj.rigid_body.use_margin = True
        obj.rigid_body.collision_margin = 0.0004
        obj.rigid_body.linear_damping = 0.35
        obj.rigid_body.angular_damping = 0.45
        obj.rigid_body.friction = 0.72
        obj.rigid_body.restitution = 0.04
        obj.rigid_body.mass = 0.014 if obj in oranges else 0.004

    # Step frames 1..55 so Bullet settles every ingredient cleanly into teapot bottom
    t0 = time.time()
    for f in range(1, 56):
        s.frame_set(f)
    deps = bpy.context.evaluated_depsgraph_get()
    settled_mats = {}
    for obj in actives:
        ev = obj.evaluated_get(deps)
        settled_mats[obj.name] = ev.matrix_world.copy()

    # Bake settled poses onto static meshes, remove rigid bodies & funnel collider
    for obj in actives:
        for o in bpy.context.selected_objects:
            o.select_set(False)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.rigidbody.object_remove()
        obj.matrix_world = settled_mats[obj.name]
    bpy.data.objects.remove(collider, do_unlink=True)
    if s.rigidbody_world:
        bpy.ops.rigidbody.world_remove()

    # Verify strict containment: EVERY vertex inside inner glass wall & above floor!
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    min_z_all = 9.0
    max_z_all = -9.0
    worst_margin = 9.0
    violations = []
    for obj in actives:
        ev = obj.evaluated_get(deps)
        mesh = ev.to_mesh()
        mw = ev.matrix_world
        for v in mesh.vertices:
            pw = mw @ v.co
            min_z_all = min(min_z_all, pw.z)
            max_z_all = max(max_z_all, pw.z)
            r = math.hypot(pw.x, pw.y)
            r_lim = teapot_inner_radius_at(pw.z) - 0.0005
            margin = r_lim - r
            worst_margin = min(worst_margin, margin)
            if pw.z < 0.0050 or margin < 0.0:
                violations.append((obj.name, round(pw.x, 4), round(pw.y, 4), round(pw.z, 4), round(r, 4), round(r_lim, 4)))
        ev.to_mesh_clear()

    print(
        f"[RB_VERIFY] items={len(actives)} settle_sec={time.time()-t0:.2f} "
        f"z=[{min_z_all:.4f},{max_z_all:.4f}] worst_wall_margin_mm={worst_margin*1000:.2f} violations={len(violations)}",
        flush=True,
    )
    if violations:
        raise AssertionError(f"RB_CONTAINMENT_FAILED (count={len(violations)}): sample={violations[:6]}")
    return oranges, mints


# ---------------------------------------------------------------------------
# Brushed-Steel Japanese Bell Jigger + Mantaflow FLIP Viscous Syrup Pour
# ---------------------------------------------------------------------------

def build_jigger_and_effector(col):
    rig = make_empty("JiggerRig", (0.062, 0.0, 0.262), col)
    rig.rotation_euler = (0.0, math.radians(-114.0), 0.0)

    # Double-cone Japanese bell jigger (hollow upper pouring bowl, rolled rims)
    prof = [
        (0.0190, -0.052), (0.0202, -0.050), (0.0168, -0.032), (0.0122, -0.014), (0.0085, -0.002),
        (0.0085, 0.002), (0.0135, 0.016), (0.0215, 0.044), (0.0258, 0.068), (0.0268, 0.070),
        (0.0246, 0.070), (0.0200, 0.044), (0.0120, 0.016), (0.0070, 0.003), (0.0, 0.002),
    ]
    body = screw_lathe("Jigger_Body", prof, steps=64, subsurf=1, col=col, apply_mods=True)
    body.data.materials.append(mat_brushed_steel())
    body.parent = rig

    band = screw_lathe("Jigger_GoldBand", [(0.0, -0.0045), (0.0092, -0.0045), (0.0104, -0.0038), (0.0104, 0.0038), (0.0092, 0.0045), (0.0, 0.0045)], steps=48, subsurf=0, col=col, apply_mods=True)
    band.data.materials.append(mat_gold("Mat_JiggerGold", "#E6BE68", 0.10))
    band.parent = rig

    bpy.context.view_layer.update()
    mw = rig.matrix_world
    lip_world = mw @ Vector((-0.0255, 0.0, 0.069))
    inflow_world = mw @ Vector((-0.0175, 0.0, 0.0575))

    # Thick Mantaflow guide effector along lower underside of bell lip (prevents backward drip!)
    bm_e = bmesh.new()
    bmesh.ops.create_cube(bm_e, size=1.0, matrix=Matrix.Diagonal((0.060, 0.056, 0.012, 1.0)))
    emesh = bpy.data.meshes.new("Jigger_FluidEffector")
    bm_e.to_mesh(emesh)
    bm_e.free()
    j_eff = bpy.data.objects.new("Jigger_FluidEffector", emesh)
    j_eff.location = mw @ Vector((-0.036, 0.0, 0.044))
    j_eff.rotation_euler = rig.rotation_euler.copy()
    j_eff.hide_render = True
    link_obj(j_eff, col)

    print(f"[JIGGER] lip_world={tuple(round(c,4) for c in lip_world)} inflow_world={tuple(round(c,4) for c in inflow_world)}", flush=True)
    return rig, lip_world, inflow_world, j_eff


def _join_duplicates(objs, name: str, col):
    dups = []
    for src in objs:
        d = src.copy()
        d.data = src.data.copy()
        link_obj(d, col)
        dups.append(d)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for d in dups:
        d.select_set(True)
    bpy.context.view_layer.objects.active = dups[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    return joined


def _build_fluid_cavity_block_profile() -> list[tuple[float, float]]:
    """Solid carved-cavity obstacle block extending past the entire domain X/Y corners.

    Mathematically eliminates leakage below z=0.129m or underneath the glass floor:
    zero empty voxels exist outside the teapot wall inside the simulation domain.
    """
    prof: list[tuple[float, float]] = [
        (0.0, 0.0058), (0.018, 0.0058), (0.036, 0.0058),
    ]
    for _, z in _teapot_outer_smooth():
        if 0.0065 <= z <= 0.1288:
            prof.append((max(0.012, teapot_inner_radius_at(z)), z))
    prof.append((teapot_inner_radius_at(0.1285), 0.1290))
    # Horizontal shelf past domain corner (hypot(0.100, 0.100) = 0.1414 < 0.145)
    prof.extend([
        (0.080, 0.1290), (0.115, 0.1290), (0.145, 0.1290),
        (0.145, 0.0650), (0.145, -0.0200),
        (0.080, -0.0200), (0.0, -0.0200),
    ])
    return prof


def simulate_mantaflow_pour(col, oranges, j_eff, inflow_world: Vector, lip_world: Vector, res: int, cache_dir: Path, hero_frame: int):
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)

    # 1) Zero-leakage carved-cavity solid block effector extending past all domain corners
    tp_eff_prof = _build_fluid_cavity_block_profile()
    tp_eff = screw_lathe("Teapot_FluidEffector", tp_eff_prof, steps=72, subsurf=0, col=col, apply_mods=True)
    tp_eff.hide_render = True
    bm_chk = bmesh.new(); bm_chk.from_mesh(tp_eff.data)
    non_manifold = sum(1 for e in bm_chk.edges if not e.is_manifold)
    eff_vol = bm_chk.calc_volume()
    bm_chk.free()
    print(f"[EFF_CHECK] non_manifold_edges={non_manifold} volume={eff_vol:.6f}m3", flush=True)

    # 2) Settled orange slices effector so pouring syrup impacts & splashes around real fruit!
    ing_eff = _join_duplicates(oranges, "Ingredients_FluidEffector", col)
    ing_eff.hide_render = True

    for eff, sub in ((tp_eff, 2), (j_eff, 2), (ing_eff, 1)):
        m = eff.modifiers.new("Fluid", "FLUID")
        m.fluid_type = "EFFECTOR"
        m.effector_settings.effector_type = "COLLISION"
        m.effector_settings.subframes = sub
        m.effector_settings.surface_distance = 0.0

    # 3) Pre-existing ruby pool strictly inside the open teapot cavity (z=0.0085..0.034m)
    pool_prof = [(0.0, 0.0085)]
    for z in (0.010, 0.016, 0.023, 0.030, 0.034):
        pool_prof.append((teapot_inner_radius_at(z) - 0.0025, z))
    pool_prof.append((0.0, 0.034))
    base_pool = screw_lathe("BasePool_Flow", pool_prof, steps=56, subsurf=0, col=col, apply_mods=True)
    base_pool.hide_render = True
    mpool = base_pool.modifiers.new("Fluid", "FLUID")
    mpool.fluid_type = "FLOW"
    mpool.flow_settings.flow_type = "LIQUID"
    mpool.flow_settings.flow_behavior = "GEOMETRY"

    # 4) Viscous syrup INFLOW emitter strictly inside jigger bowl just behind lower pouring lip!
    bm_in = bmesh.new()
    bmesh.ops.create_icosphere(bm_in, subdivisions=2, radius=0.0062)
    in_mesh = bpy.data.meshes.new("JiggerLip_Inflow")
    bm_in.to_mesh(in_mesh)
    bm_in.free()
    inflow = bpy.data.objects.new("JiggerLip_Inflow", in_mesh)
    inflow.location = inflow_world
    inflow.hide_render = True
    link_obj(inflow, col)
    minf = inflow.modifiers.new("Fluid", "FLUID")
    minf.fluid_type = "FLOW"
    minf.flow_settings.flow_type = "LIQUID"
    minf.flow_settings.flow_behavior = "INFLOW"
    minf.flow_settings.use_inflow = True
    minf.flow_settings.subframes = 2
    minf.flow_settings.use_initial_velocity = True
    minf.flow_settings.velocity_coord = (-0.18, 0.0, -0.45)

    # 5) Domain floor flush with glass floor cushion (z=0.0055); zero void exists below or outside!
    dmin = Vector((-0.100, -0.100, 0.0055))
    dmax = Vector(( 0.100,  0.100,  0.2680))
    bm_dom = bmesh.new()
    bmesh.ops.create_cube(bm_dom, size=1.0, matrix=Matrix.Translation((dmin + dmax) * 0.5) @ Matrix.Diagonal((*((dmax - dmin)), 1.0)))
    dom_mesh = bpy.data.meshes.new("Fluid_Domain")
    bm_dom.to_mesh(dom_mesh)
    bm_dom.free()
    domain = bpy.data.objects.new("Fluid_Domain", dom_mesh)
    domain.data.materials.append(mat_ruby_syrup_flip())
    shade_smooth(domain)
    set_caustics_flag(domain, caster=True, receiver=False)
    link_obj(domain, col)

    mdom = domain.modifiers.new("Fluid", "FLUID")
    mdom.fluid_type = "DOMAIN"
    ds = mdom.domain_settings
    ds.domain_type = "LIQUID"
    ds.resolution_max = res
    ds.use_fractions = True
    ds.flip_ratio = 0.96
    ds.use_viscosity = True
    ds.viscosity_value = 0.0012
    if hasattr(ds, "surface_tension"):
        ds.surface_tension = 0.003
    if hasattr(ds, "timesteps_max"):
        ds.timesteps_max = 4
    ds.use_mesh = True
    ds.mesh_scale = 2
    ds.mesh_particle_radius = 1.75
    ds.mesh_smoothen_pos = 2
    ds.mesh_smoothen_neg = 2
    ds.cache_type = "ALL"
    ds.cache_directory = str(cache_dir)
    ds.cache_frame_start = 1
    ds.cache_frame_end = 18
    ds.use_collision_border_bottom = True
    ds.use_collision_border_front = True
    ds.use_collision_border_back = True
    ds.use_collision_border_left = True
    ds.use_collision_border_right = True
    ds.use_collision_border_top = True

    s = bpy.context.scene
    s.frame_start = 1
    s.frame_end = 18
    for o in bpy.context.selected_objects:
        o.select_set(False)
    domain.select_set(True)
    bpy.context.view_layer.objects.active = domain

    t0 = time.time()
    print(f"[FLIP] Baking Mantaflow FLIP res={res} frames=1..18 cache={cache_dir} ...", flush=True)
    ret = bpy.ops.fluid.bake_all()
    bake_sec = time.time() - t0
    print(f"[FLIP] Bake finished status={ret} sec={bake_sec:.1f}", flush=True)

    pref = min(18, max(10, hero_frame))
    candidates = [pref] + [f for f in range(18, 9, -1) if f != pref]
    best = None
    for f in candidates:
        s.frame_set(f)
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        ev = domain.evaluated_get(deps)
        mesh = ev.to_mesh()
        n_v = len(mesh.vertices)
        if n_v > 0:
            zs = [(ev.matrix_world @ v.co).z for v in mesh.vertices]
            z_min, z_max = min(zs), max(zs)
            bands = [0] * 10
            leaks = 0
            for v in mesh.vertices:
                pw = ev.matrix_world @ v.co
                if 0.03 <= pw.z <= 0.205:
                    bi = min(9, int((pw.z - 0.03) / (0.175 / 10)))
                    bands[bi] += 1
                if pw.z < 0.125:
                    r = math.hypot(pw.x, pw.y)
                    if r > teapot_inner_radius_at(pw.z) + 0.0028:
                        leaks += 1
            empty_bands = sum(1 for c in bands if c == 0)
            info = (f, n_v, z_min, z_max, empty_bands, leaks, bands)
            if best is None or (leaks < best[5]) or (leaks == best[5] and empty_bands < best[4]) or (leaks == best[5] and empty_bands == best[4] and n_v > best[1]):
                best = info
            ev.to_mesh_clear()
            if n_v > 2000 and z_max >= 0.205 and z_min <= 0.018 and empty_bands == 0 and leaks == 0:
                best = info
                break
        else:
            ev.to_mesh_clear()

    if best is None:
        raise RuntimeError("FLIP_VERIFY_FAILED: domain produced zero vertices across all candidate frames!")

    bf, bn, bzmin, bzmax, bempty, bleaks, bbands = best
    s.frame_set(bf)
    print(
        f"[FLIP_VERIFY] frame={bf} verts={bn} z=[{bzmin:.4f},{bzmax:.4f}] "
        f"empty_bands={bempty} leaks_outside_glass={bleaks} bands={bbands} bake_sec={bake_sec:.1f}",
        flush=True,
    )
    if bn < 2000 or bzmax < 0.200 or bzmin > 0.020 or bempty > 0:
        raise AssertionError(f"FLIP_CONTINUITY_FAILED: frame={bf} verts={bn} z=[{bzmin:.4f},{bzmax:.4f}] empty_bands={bempty}")
    if bleaks > 0:
        raise AssertionError(f"FLIP_LEAKAGE_FAILED: {bleaks} vertices leaked outside teapot wall below mouth!")
    return domain, bf, bake_sec, bn, bleaks


# ---------------------------------------------------------------------------
# Three-Point Softbox Rig + Reflection-Only HDRI + Backlit Steam + Dark Table
# ---------------------------------------------------------------------------

def _area_light(name, loc, sx, sy, energy, hex_col, target=(0, 0, 0.11), spread_deg=80.0, caustics=False, col=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size = sx
    ld.size_y = sy
    ld.energy = energy
    ld.color = srgb(hex_col)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(spread_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.visible_camera = False
    link_obj(obj, col)
    tgt = make_empty(f"{name}_Tgt", target, col)
    aim_at(obj, tgt)
    set_light_caustics(obj, caustics)
    return obj


def setup_studio_lighting_v3(col):
    # Reflection-Only Procedural Studio HDRI (rich strips + dark contrast bands for glossy/transmission ONLY!)
    w = bpy.data.worlds.new("StudioWorld_v3")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx_ray = nt.nodes.new("ShaderNodeMath"); mx_ray.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Glossy Ray"], mx_ray.inputs[0])
    nt.links.new(lp.outputs["Is Transmission Ray"], mx_ray.inputs[1])

    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (*srgb("#0D0705"), 1.0)
    bg_cam.inputs["Strength"].default_value = 0.015

    # Procedural HDRI reflection strips
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    # Vertical softbox bands along X (azimuthal strips reflected in borosilicate glass & brushed steel!)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 0.85
    wave.inputs["Distortion"].default_value = 0.4
    nt.links.new(tc.outputs["Generated"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.56
    ramp.color_ramp.elements[0].color = (0.04, 0.03, 0.025, 1.0)
    e_hi = ramp.color_ramp.elements.new(0.84)
    e_hi.color = (*srgb("#FFF2DF"), 1.0)
    ramp.color_ramp.elements[1].position = 0.96
    ramp.color_ramp.elements[1].color = (*srgb("#FFCF90"), 1.0)
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])

    bg_ref = nt.nodes.new("ShaderNodeBackground")
    bg_ref.inputs["Strength"].default_value = 0.85
    nt.links.new(ramp.outputs["Color"], bg_ref.inputs["Color"])

    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mx_ray.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_ref.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # Dark roasted-walnut artisan tabletop (z=0.0, Cycles caustics RECEIVER!)
    bm_t = bmesh.new()
    bmesh.ops.create_grid(bm_t, x_segments=4, y_segments=4, size=1.1, matrix=Matrix.Translation((0.0, 0.0, 0.0)))
    tmesh = bpy.data.meshes.new("StudioTable")
    bm_t.to_mesh(tmesh)
    bm_t.free()
    table = bpy.data.objects.new("StudioTable", tmesh)
    table.data.materials.append(mat_dark_table())
    set_caustics_flag(table, caster=False, receiver=True)
    link_obj(table, col)

    # Moody warm-umber backdrop wall cleanly behind table
    bm_b = bmesh.new()
    bmesh.ops.create_grid(
        bm_b, x_segments=4, y_segments=4, size=1.3,
        matrix=Matrix.Translation((0.0, 0.58, 0.25)) @ Matrix.Rotation(math.radians(90.0), 4, "X"),
    )
    bmesh_d = bpy.data.meshes.new("StudioBackdrop")
    bm_b.to_mesh(bmesh_d)
    bm_b.free()
    bd = bpy.data.objects.new("StudioBackdrop", bmesh_d)
    bd.data.materials.append(mat_moody_backdrop())
    link_obj(bd, col)

    # Three-point softbox lighting
    _area_light("KeySoftbox_L", (-0.48, -0.36, 0.40), 0.34, 0.56, 32.0, "#FFF6E8", (0.01, -0.02, 0.10), 62.0, True, col)
    _area_light("FillSoftbox_R", (0.52, -0.34, 0.22), 0.48, 0.48, 4.0, "#F4E8DC", (0.02, 0.0, 0.10), 105.0, False, col)
    _area_light("RimBack_R", (0.24, 0.42, 0.30), 0.24, 0.64, 34.0, "#FFD090", (0.00, 0.0, 0.14), 48.0, True, col)

    # Negative-fill glossy edge cards framing blown glass contours
    neg_mat = mat_neg_fill()
    for nm, loc, rot_z in (("NegFill_L", (-0.40, 0.02, 0.16), 88.0), ("NegFill_R", (0.42, 0.02, 0.16), -88.0)):
        bm_c = bmesh.new()
        bmesh.ops.create_grid(bm_c, x_segments=1, y_segments=1, size=0.32)
        cm = bpy.data.meshes.new(nm)
        bm_c.to_mesh(cm)
        bm_c.free()
        card = bpy.data.objects.new(nm, cm)
        card.location = loc
        card.rotation_euler = (math.radians(90.0), 0.0, math.radians(rot_z))
        card.data.materials.append(neg_mat)
        card.visible_camera = False
        card.visible_diffuse = False
        card.visible_shadow = False
        card.visible_glossy = True
        card.visible_transmission = True
        link_obj(card, col)

    # Soft backlit volumetric steam rising gently out of the open teapot mouth
    bm_s = bmesh.new()
    bmesh.ops.create_cube(bm_s, size=1.0, matrix=Matrix.Translation((0.0, 0.0, 0.07)) @ Matrix.Diagonal((0.18, 0.18, 0.14, 1.0)))
    sm = bpy.data.meshes.new("SteamVolumeDomain")
    bm_s.to_mesh(sm)
    bm_s.free()
    steam = bpy.data.objects.new("SteamVolumeDomain", sm)
    steam.location = (0.004, 0.012, 0.125)
    steam.data.materials.append(mat_volumetric_steam())
    link_obj(steam, col)


def build_hero_camera(col):
    cd = bpy.data.cameras.new("HeroCam")
    cd.lens = 68.0
    cd.sensor_width = 36.0
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.02
    cd.clip_end = 10.0
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 9.0
    tgt = make_empty("HeroCam_Target", (0.012, -0.015, 0.128), col)
    cd.dof.focus_object = tgt
    cam = bpy.data.objects.new("HeroCam", cd)
    cam.location = (0.055, -0.560, 0.162)
    aim_at(cam, tgt)
    link_obj(cam, col)
    bpy.context.scene.camera = cam
    return cam, tgt


def verify_framing(s, cam):
    # Full product hero envelope: teapot + spout tip + foreground lid + tilted jigger
    pts = [
        Vector((-0.105, -0.08, 0.000)),
        Vector(( 0.135, -0.14, 0.000)),
        Vector(( 0.135,  0.08, 0.000)),
        Vector((-0.105,  0.08, 0.000)),
        Vector((-0.105, -0.08, 0.285)),
        Vector(( 0.135, -0.08, 0.285)),
    ]
    ndc = [world_to_camera_view(s, cam, p) for p in pts]
    vmin, vmax = min(p.y for p in ndc), max(p.y for p in ndc)
    umin, umax = min(p.x for p in ndc), max(p.x for p in ndc)
    cov_v = vmax - vmin
    print(
        f"[FRAME_VERIFY] lens={cam.data.lens:.0f}mm f/{cam.data.dof.aperture_fstop:.1f} "
        f"u=[{umin:.2f},{umax:.2f}] v=[{vmin:.2f},{vmax:.2f}] vert_coverage={cov_v*100:.1f}%",
        flush=True,
    )
    return cov_v


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["dry_sim", "render"], default="dry_sim")
    ap.add_argument("--res", type=int, default=64)
    ap.add_argument("--samples", type=int, default=8)
    ap.add_argument("--adaptive", type=float, default=0.02)
    ap.add_argument("--hero-frame", type=int, default=16)
    ap.add_argument("--tex-dir", default="/tmp/kamolon_textures")
    ap.add_argument("--cache-dir", default="/tmp/pour_v3_cache")
    ap.add_argument("--out", default="/tmp/syrup_pour_test.png")
    ap.add_argument("--preview-out", default="/tmp/pour_v3_sanity.png")
    ap.add_argument("--metrics-out", default="")
    args = ap.parse_args(argv)

    global TEX_DIR
    TEX_DIR = Path(args.tex_dir)

    res_x, res_y = (270, 480) if args.mode == "dry_sim" else (RES_X, RES_Y)
    s = reset_scene(res_x=res_x, res_y=res_y)
    backend, devs = setup_cycles_agx(samples=args.samples, adaptive_threshold=args.adaptive, exposure=-0.10)

    col_hero = get_col("Hero")
    col_stage = get_col("Stage")
    col_sim = get_col("Sim")

    build_teapot_v3(col_hero)
    oranges, mints = simulate_rigid_ingredients(col_hero)
    _, lip_world, inflow_world, j_eff = build_jigger_and_effector(col_hero)
    _, hero_frame, bake_sec, flip_verts, flip_leaks = simulate_mantaflow_pour(
        col_sim, oranges, j_eff, inflow_world, lip_world,
        res=args.res, cache_dir=Path(args.cache_dir), hero_frame=args.hero_frame,
    )
    setup_studio_lighting_v3(col_stage)
    cam, _ = build_hero_camera(col_stage)
    bpy.context.view_layer.update()
    cov_v = verify_framing(s, cam)

    out_path = Path(args.preview_out if args.mode == "dry_sim" else args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_name(f".tmp_{out_path.name}")
    s.frame_set(hero_frame)
    s.render.filepath = str(tmp_path)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    render_sec = time.time() - t0
    if not tmp_path.exists():
        alt = Path(str(tmp_path) + ".png")
        if alt.exists():
            os.replace(alt, tmp_path)
    os.replace(tmp_path, out_path)
    sz = out_path.stat().st_size

    metrics = {
        "mode": args.mode,
        "gpu_backend": backend,
        "gpu_devices": devs,
        "res": f"{res_x}x{res_y}",
        "samples": args.samples,
        "adaptive": args.adaptive,
        "view_transform": s.view_settings.view_transform,
        "look": s.view_settings.look,
        "exposure": round(float(s.view_settings.exposure), 3),
        "caustics_reflective": bool(s.cycles.caustics_reflective),
        "caustics_refractive": bool(s.cycles.caustics_refractive),
        "flip_res": args.res,
        "flip_hero_frame": hero_frame,
        "flip_verts": flip_verts,
        "flip_leaks": flip_leaks,
        "flip_bake_sec": round(bake_sec, 2),
        "render_sec": round(render_sec, 2),
        "bytes": sz,
        "vertical_coverage_pct": round(cov_v * 100.0, 1),
        "fstop": 9.0,
        "lens_mm": 68.0,
        "output": str(out_path),
    }
    if args.metrics_out:
        mp = Path(args.metrics_out)
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(json.dumps(metrics, indent=2) + "\n")
    print(f"[RESULT] {json.dumps(metrics)}", flush=True)


if __name__ == "__main__":
    main()
