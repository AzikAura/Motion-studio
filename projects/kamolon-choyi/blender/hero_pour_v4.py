"""Kamolon Choyi — Photoreal Hero Frame v4 (Strawberry Puree Pour).

Targets 04-jigger-kirmizi quality level (inspiration, original composition):
  - Cleaned Hunyuan3D teapot v2 (kamolon_teapot_v2.blend): smooth shoulder,
    tapered angled spout, 2.8mm solidified glass wall, faceted crystal knob.
  - Real CC0 Poly Haven cafe set: american_walnut_veneer counter, clay_plaster
    wall, CoffeeCart_01, Shelf_01 / wooden_display_shelves_01, wine_bottles_01,
    tea_set_01, brass_goblets, vintage_electric_kettle, hanging_industrial_lamp,
    lightbulb_01, comfy_cafe_2k.hdr reflection world. Zero magenta guarantee.
  - Rigid-body settled orange slices (4), lemon slices (2), veined mint sprigs (5),
    plus Earl Grey leaves at bottom — asserted strictly inside inner glass wall.
  - Real raycast condensation droplets + misty condensation roughness mask.
  - Brushed steel double-cone jigger pouring thick viscous strawberry puree
    (--stream-mode flip for Colab Mantaflow FLIP or sculpt for local lookdev).
  - Backlit anisotropic volumetric steam with smooth radial fade (no hard box).
  - Cycles AgX, caustics, OIDN ACCURATE. ZERO typography, ZERO flat backdrop.
"""
import argparse
import json
import math
import os
import random
import sys
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
KIT_DIR = REPO_ROOT / ".agents" / "skills" / "blender-photoreal-product" / "scripts"
for _p in (str(HERE), str(KIT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import photoreal_kit as pk  # noqa: E402


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--teapot-blend", default=str(HERE.parent / "models" / "kamolon_teapot_v2.blend"))
    ap.add_argument("--cc0-dir", default=str(REPO_ROOT / "assets" / "cc0"))
    ap.add_argument("--cc0-uncomp-dir", default="/tmp/cc0_uncomp")
    ap.add_argument("--tex-dir", default="/tmp/kamolon_textures")
    ap.add_argument("--mode", choices=["build_and_render", "bake_and_render", "render_from_blend"], default="build_and_render")
    ap.add_argument("--stream-mode", choices=["sculpt", "flip"], default="sculpt")
    ap.add_argument("--blend-out", default="/tmp/hero_v4.blend")
    ap.add_argument("--blend-in", default="")
    ap.add_argument("--flip-cache", default="/tmp/hero_v4_flip_cache")
    ap.add_argument("--flip-res", type=int, default=96)
    ap.add_argument("--flip-frame", type=int, default=20)
    ap.add_argument("--res", default="1080x1920")
    ap.add_argument("--samples", type=int, default=192)
    ap.add_argument("--adaptive", type=float, default=0.015)
    ap.add_argument("--out", default="/tmp/hero_v1.png")
    ap.add_argument("--metrics-out", default="")
    ap.add_argument("--exposure", type=float, default=-0.35)
    ap.add_argument("--lens", type=float, default=64.0)
    ap.add_argument("--fstop", type=float, default=3.2)
    ap.add_argument("--cam-x", type=float, default=-0.105)
    ap.add_argument("--cam-y", type=float, default=-0.755)
    ap.add_argument("--cam-z", type=float, default=0.236)
    ap.add_argument("--tgt-x", type=float, default=0.020)
    ap.add_argument("--tgt-y", type=float, default=-0.008)
    ap.add_argument("--tgt-z", type=float, default=0.128)
    ap.add_argument("--hdri-strength", type=float, default=0.14)
    ap.add_argument("--hdri-rot", type=float, default=0.55)
    ap.add_argument("--key-energy", type=float, default=5.0)
    ap.add_argument("--rim-energy", type=float, default=4.8)
    ap.add_argument("--steam-backlight", type=float, default=9.0)
    ap.add_argument("--fill-energy", type=float, default=0.65)
    ap.add_argument("--steam-density", type=float, default=1.35)
    ap.add_argument("--puree-hue-shift", type=float, default=0.50)
    ap.add_argument("--puree-radius-mult", type=float, default=1.0)
    ap.add_argument("--teapot-rot-z", type=float, default=-10.0)
    ap.add_argument("--cpu-only", action="store_true")
    ap.add_argument("--look", default="AgX - Medium High Contrast")
    return ap.parse_args(argv)


def set_bsdf(bsdf, name, val):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = val


def shade_smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True
    obj.data.update()


def world_bbox(objs):
    pts = []
    for ob in objs:
        if ob is None or ob.type != "MESH":
            continue
        for c in ob.bound_box:
            pts.append(ob.matrix_world @ Vector(c))
    if not pts:
        return Vector(), Vector()
    return (
        Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
        Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))),
    )


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def seat_group_on_z(objs, z_surface, center_xy=None):
    bpy.context.view_layer.update()
    lo, hi = world_bbox(objs)
    dz = z_surface - lo.z
    dx = dy = 0.0
    if center_xy is not None:
        dx = center_xy[0] - 0.5 * (lo.x + hi.x)
        dy = center_xy[1] - 0.5 * (lo.y + hi.y)
    # Move only top-level objects inside group to avoid double-translating children
    ob_set = set(objs)
    for o in objs:
        if o.parent not in ob_set:
            o.location.x += dx
            o.location.y += dy
            o.location.z += dz
    bpy.context.view_layer.update()


def append_and_place(blend_path, names, loc_xy, z_surface, scale=1.0, rot_z=0.0):
    if not os.path.exists(blend_path):
        print(f"[CC0_MISSING_BLEND] {blend_path}", flush=True)
        return []
    objs = pk.append_model(blend_path, object_names=names, loc=(0, 0, 0), scale=scale, rot_z=rot_z)
    meshes = [o for o in objs if o.type == "MESH"]
    seat_group_on_z(meshes, z_surface, center_xy=loc_xy)
    return objs


def check_missing_textures():
    missing = []
    for img in bpy.data.images:
        if img.packed_file is not None:
            continue
        fp = bpy.path.abspath(img.filepath) if img.filepath else ""
        if img.source == "FILE" and (not fp or not os.path.exists(fp)):
            missing.append((img.name, img.filepath))
    return missing


def load_image_cached(path, colorspace="sRGB"):
    p = str(path)
    img = bpy.data.images.load(p, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def make_pbr_cc0_tuned(name, folder, slug, scale=2.0, val_mult=1.0, sat_mult=1.0, rough_mult=1.0, rough_add=0.0, coat=0.0, spec=0.5, norm_str=0.85, rot_z_deg=0.0, tint=None):
    m = pk.pbr_material(name, folder, slug, scale=scale, roughness_mult=1.0)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if rot_z_deg:
        for n in nt.nodes:
            if n.type == "MAPPING":
                n.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_z_deg))
    # Insert HSV (+ optional tint multiply) between diffuse and Base Color
    bc_in = bsdf.inputs["Base Color"]
    if bc_in.is_linked:
        src = bc_in.links[0].from_socket
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = sat_mult
        hsv.inputs["Value"].default_value = val_mult
        nt.links.new(src, hsv.inputs["Color"])
        last_out = hsv.outputs["Color"]
        if tint is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["B"].default_value = (tint[0], tint[1], tint[2], 1.0)
            nt.links.new(last_out, mix.inputs["A"])
            last_out = mix.outputs["Result"]
        nt.links.new(last_out, bc_in)
    # Tune roughness
    r_in = bsdf.inputs["Roughness"]
    if r_in.is_linked:
        src = r_in.links[0].from_socket
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 1.0
        mr.inputs["To Min"].default_value = max(0.04, rough_add)
        mr.inputs["To Max"].default_value = min(0.98, rough_mult + rough_add)
        nt.links.new(src, mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], r_in)
    set_bsdf(bsdf, "Coat Weight", coat)
    set_bsdf(bsdf, "Coat Roughness", 0.16)
    set_bsdf(bsdf, "Specular IOR Level", spec)
    for n in nt.nodes:
        if n.type == "NORMAL_MAP":
            n.inputs["Strength"].default_value = norm_str
    return m


def make_borosilicate_glass():
    m = bpy.data.materials.new("Mat_BorosilicateGlass_v4")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, "Base Color", (0.992, 0.980, 0.962, 1.0))
    set_bsdf(bsdf, "Transmission Weight", 1.0)
    set_bsdf(bsdf, "IOR", 1.48)
    set_bsdf(bsdf, "Specular IOR Level", 0.55)
    set_bsdf(bsdf, "Coat Weight", 0.12)
    set_bsdf(bsdf, "Coat Roughness", 0.025)

    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex.outputs["Object"], sep.inputs["Vector"])

    # Height band mask for subtle misty condensation (z in 0.048..0.098m)
    z_up = nt.nodes.new("ShaderNodeMapRange")
    z_up.clamp = True
    z_up.inputs["From Min"].default_value = 0.046
    z_up.inputs["From Max"].default_value = 0.056
    nt.links.new(sep.outputs["Z"], z_up.inputs["Value"])

    z_dn = nt.nodes.new("ShaderNodeMapRange")
    z_dn.clamp = True
    z_dn.inputs["From Min"].default_value = 0.094
    z_dn.inputs["From Max"].default_value = 0.106
    z_dn.inputs["To Min"].default_value = 1.0
    z_dn.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Z"], z_dn.inputs["Value"])

    z_band = nt.nodes.new("ShaderNodeMath")
    z_band.operation = "MULTIPLY"
    nt.links.new(z_up.outputs["Result"], z_band.inputs[0])
    nt.links.new(z_dn.outputs["Result"], z_band.inputs[1])

    # Patchy noise for misty areas
    noise_macro = nt.nodes.new("ShaderNodeTexNoise")
    noise_macro.inputs["Scale"].default_value = 34.0
    noise_macro.inputs["Detail"].default_value = 5.0
    noise_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(tex.outputs["Object"], noise_macro.inputs["Vector"])

    mist_patch = nt.nodes.new("ShaderNodeMapRange")
    mist_patch.clamp = True
    mist_patch.inputs["From Min"].default_value = 0.50
    mist_patch.inputs["From Max"].default_value = 0.72
    mist_patch.inputs["To Min"].default_value = 0.0
    mist_patch.inputs["To Max"].default_value = 1.0
    nt.links.new(noise_macro.outputs["Fac"], mist_patch.inputs["Value"])

    mist_fac = nt.nodes.new("ShaderNodeMath")
    mist_fac.operation = "MULTIPLY"
    nt.links.new(z_band.outputs["Value"], mist_fac.inputs[0])
    nt.links.new(mist_patch.outputs["Result"], mist_fac.inputs[1])

    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.clamp = True
    rough_map.inputs["From Min"].default_value = 0.0
    rough_map.inputs["From Max"].default_value = 1.0
    rough_map.inputs["To Min"].default_value = 0.014
    rough_map.inputs["To Max"].default_value = 0.115
    nt.links.new(mist_fac.outputs["Value"], rough_map.inputs["Value"])
    nt.links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    # Very subtle micro-bump in misty condensation only
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.0004
    bump_mul = nt.nodes.new("ShaderNodeMath")
    bump_mul.operation = "MULTIPLY"
    nt.links.new(mist_fac.outputs["Value"], bump_mul.inputs[0])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 320.0
    nt.links.new(tex.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], bump_mul.inputs[1])
    nt.links.new(bump_mul.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = (0.97, 0.90, 0.78, 1.0)
    vol.inputs["Density"].default_value = 1.6

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m


def make_water_droplet_mat():
    m = bpy.data.materials.new("Mat_CondensationDrop")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_bsdf(bsdf, "Base Color", (1.0, 1.0, 1.0, 1.0))
    set_bsdf(bsdf, "Transmission Weight", 1.0)
    set_bsdf(bsdf, "IOR", 1.333)
    set_bsdf(bsdf, "Roughness", 0.015)
    set_bsdf(bsdf, "Specular IOR Level", 0.55)
    return m


def make_brushed_gold():
    m = bpy.data.materials.new("Mat_BrushedGold_v4")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_bsdf(bsdf, "Base Color", (0.89, 0.67, 0.25, 1.0))
    set_bsdf(bsdf, "Metallic", 1.0)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 140.0
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = 0.11
    mr.inputs["To Max"].default_value = 0.22
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.0005
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_cut_crystal():
    m = bpy.data.materials.new("Mat_CutCrystal_v4")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_bsdf(bsdf, "Base Color", (0.995, 0.995, 1.0, 1.0))
    set_bsdf(bsdf, "Transmission Weight", 1.0)
    set_bsdf(bsdf, "IOR", 1.56)
    set_bsdf(bsdf, "Roughness", 0.006)
    set_bsdf(bsdf, "Specular IOR Level", 0.65)
    set_bsdf(bsdf, "Coat Weight", 0.30)
    set_bsdf(bsdf, "Coat Roughness", 0.005)
    return m


def make_brushed_steel_jigger():
    m = bpy.data.materials.new("Mat_BrushedSteel_Jigger_v4")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_bsdf(bsdf, "Base Color", (0.54, 0.54, 0.56, 1.0))
    set_bsdf(bsdf, "Metallic", 0.98)
    set_bsdf(bsdf, "Anisotropic", 0.72)
    set_bsdf(bsdf, "Anisotropic Rotation", 0.25)

    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    # Stretch horizontally around cone lathe axis for fine brushed rings
    mp.inputs["Scale"].default_value = (12.0, 12.0, 420.0)
    nt.links.new(tex.outputs["Object"], mp.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.75
    mr.inputs["To Min"].default_value = 0.19
    mr.inputs["To Max"].default_value = 0.31
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.055
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def make_strawberry_puree(hue_shift=0.50):
    m = bpy.data.materials.new("Mat_StrawberryPuree_v4")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tex = nt.nodes.new("ShaderNodeTexCoord")
    # Rich ruby pulp/seed breakup (deep crimson core, backlit jewel-red edge)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 180.0
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.26
    ramp.color_ramp.elements[0].color = (0.14, 0.002, 0.003, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.38, 0.007, 0.009, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Hue"].default_value = hue_shift
    hsv.inputs["Saturation"].default_value = 1.08
    hsv.inputs["Value"].default_value = 0.96
    nt.links.new(ramp.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])

    set_bsdf(bsdf, "Transmission Weight", 0.34)
    set_bsdf(bsdf, "IOR", 1.37)
    set_bsdf(bsdf, "Subsurface Weight", 0.16)
    set_bsdf(bsdf, "Subsurface Scale", 0.0032)
    set_bsdf(bsdf, "Subsurface Radius", (0.85, 0.02, 0.01))
    set_bsdf(bsdf, "Coat Weight", 1.0)
    set_bsdf(bsdf, "Coat Roughness", 0.016)
    set_bsdf(bsdf, "Specular IOR Level", 0.58)

    rm = nt.nodes.new("ShaderNodeMapRange")
    rm.inputs["From Min"].default_value = 0.25
    rm.inputs["From Max"].default_value = 0.75
    rm.inputs["To Min"].default_value = 0.035
    rm.inputs["To Max"].default_value = 0.095
    nt.links.new(noise.outputs["Fac"], rm.inputs["Value"])
    nt.links.new(rm.outputs["Result"], bsdf.inputs["Roughness"])

    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 480.0
    nt.links.new(tex.outputs["Object"], vor.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.065
    bump.inputs["Distance"].default_value = 0.0004
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = (0.58, 0.012, 0.010, 1.0)
    vol.inputs["Density"].default_value = 88.0

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m


def make_ruby_tea_liquid():
    m = bpy.data.materials.new("Mat_RubyAmberTea_v4")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_bsdf(bsdf, "Base Color", (0.94, 0.42, 0.14, 1.0))
    set_bsdf(bsdf, "Transmission Weight", 0.96)
    set_bsdf(bsdf, "IOR", 1.335)
    set_bsdf(bsdf, "Roughness", 0.015)
    set_bsdf(bsdf, "Subsurface Weight", 0.0)
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.inputs["Color"].default_value = (0.78, 0.13, 0.025, 1.0)
    vol.inputs["Density"].default_value = 20.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m


def make_citrus_mats(tex_dir: Path, is_lemon=False):
    prefix = "Lemon" if is_lemon else "Orange"
    flesh = bpy.data.materials.new(f"Mat_{prefix}Flesh_v4")
    flesh.use_nodes = True
    nt = flesh.node_tree
    b = nt.nodes["Principled BSDF"]
    ap = tex_dir / "orange_flesh_albedo.png"
    if ap.exists():
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = load_image_cached(ap, "sRGB")
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        if is_lemon:
            hsv.inputs["Hue"].default_value = 0.568
            hsv.inputs["Saturation"].default_value = 0.90
            hsv.inputs["Value"].default_value = 0.94
        else:
            hsv.inputs["Hue"].default_value = 0.50
            hsv.inputs["Saturation"].default_value = 1.12
            hsv.inputs["Value"].default_value = 0.85
        nt.links.new(ti.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], b.inputs["Base Color"])
    else:
        set_bsdf(b, "Base Color", (0.86, 0.70, 0.12, 1.0) if is_lemon else (0.84, 0.36, 0.03, 1.0))
    rp = tex_dir / "orange_flesh_rough.png"
    if rp.exists():
        tr = nt.nodes.new("ShaderNodeTexImage")
        tr.image = load_image_cached(rp, "Non-Color")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 0.28
        mr.inputs["To Max"].default_value = 0.62
        nt.links.new(tr.outputs["Color"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    else:
        set_bsdf(b, "Roughness", 0.38)
    bp = tex_dir / "orange_flesh_bump.png"
    if bp.exists():
        tb = nt.nodes.new("ShaderNodeTexImage")
        tb.image = load_image_cached(bp, "Non-Color")
        bn = nt.nodes.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = 0.32
        bn.inputs["Distance"].default_value = 0.0012
        nt.links.new(tb.outputs["Color"], bn.inputs["Height"])
        nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    set_bsdf(b, "Subsurface Weight", 0.14)
    set_bsdf(b, "Subsurface Scale", 0.003)
    set_bsdf(b, "Subsurface Radius", (0.95, 0.78, 0.18) if is_lemon else (0.95, 0.42, 0.08))
    set_bsdf(b, "Coat Weight", 0.35)
    set_bsdf(b, "Coat Roughness", 0.12)

    peel = bpy.data.materials.new(f"Mat_{prefix}Peel_v4")
    peel.use_nodes = True
    nt2 = peel.node_tree
    b2 = nt2.nodes["Principled BSDF"]
    pp = tex_dir / "orange_peel_albedo.png"
    if pp.exists():
        ti2 = nt2.nodes.new("ShaderNodeTexImage")
        ti2.image = load_image_cached(pp, "sRGB")
        hsv2 = nt2.nodes.new("ShaderNodeHueSaturation")
        if is_lemon:
            hsv2.inputs["Hue"].default_value = 0.575
            hsv2.inputs["Saturation"].default_value = 0.90
            hsv2.inputs["Value"].default_value = 0.92
        else:
            hsv2.inputs["Hue"].default_value = 0.50
            hsv2.inputs["Saturation"].default_value = 1.12
            hsv2.inputs["Value"].default_value = 0.85
        nt2.links.new(ti2.outputs["Color"], hsv2.inputs["Color"])
        nt2.links.new(hsv2.outputs["Color"], b2.inputs["Base Color"])
    else:
        set_bsdf(b2, "Base Color", (0.84, 0.66, 0.08, 1.0) if is_lemon else (0.82, 0.32, 0.02, 1.0))
    pb = tex_dir / "orange_peel_bump.png"
    if pb.exists():
        tb2 = nt2.nodes.new("ShaderNodeTexImage")
        tb2.image = load_image_cached(pb, "Non-Color")
        bn2 = nt2.nodes.new("ShaderNodeBump")
        bn2.inputs["Strength"].default_value = 0.44
        bn2.inputs["Distance"].default_value = 0.001
        nt2.links.new(tb2.outputs["Color"], bn2.inputs["Height"])
        nt2.links.new(bn2.outputs["Normal"], b2.inputs["Normal"])
    set_bsdf(b2, "Roughness", 0.40)
    set_bsdf(b2, "Subsurface Weight", 0.12)
    set_bsdf(b2, "Subsurface Scale", 0.003)
    set_bsdf(b2, "Coat Weight", 0.35)
    set_bsdf(b2, "Coat Roughness", 0.12)
    return flesh, peel


def make_mint_mat(tex_dir: Path):
    m = bpy.data.materials.new("Mat_MintLeaf_v4")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    ap = tex_dir / "mint_leaf_albedo.png"
    if ap.exists():
        ti = nt.nodes.new("ShaderNodeTexImage")
        ti.image = load_image_cached(ap, "sRGB")
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = 1.08
        hsv.inputs["Value"].default_value = 0.72
        nt.links.new(ti.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], b.inputs["Base Color"])
    else:
        set_bsdf(b, "Base Color", (0.03, 0.22, 0.05, 1.0))
    bp = tex_dir / "mint_leaf_bump.png"
    if bp.exists():
        tb = nt.nodes.new("ShaderNodeTexImage")
        tb.image = load_image_cached(bp, "Non-Color")
        bn = nt.nodes.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = 0.42
        bn.inputs["Distance"].default_value = 0.001
        nt.links.new(tb.outputs["Color"], bn.inputs["Height"])
        nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    set_bsdf(b, "Roughness", 0.46)
    set_bsdf(b, "Subsurface Weight", 0.12)
    set_bsdf(b, "Subsurface Scale", 0.002)
    set_bsdf(b, "Subsurface Radius", (0.12, 0.55, 0.14))
    set_bsdf(b, "Coat Weight", 0.25)
    set_bsdf(b, "Coat Roughness", 0.18)
    return m


# ---------------------------------------------------------------------------
# Geometry Builders
# ---------------------------------------------------------------------------

def lathe(name, profile, material, seg=72, loc=(0, 0, 0)):
    verts, faces = [], []
    for r, z in profile:
        for i in range(seg):
            a = 2.0 * math.pi * i / seg
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(profile) - 1):
        for i in range(seg):
            a = j * seg + i
            b = j * seg + (i + 1) % seg
            c = (j + 1) * seg + (i + 1) % seg
            d = (j + 1) * seg + i
            faces.append((a, b, c, d))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    if material:
        me.materials.append(material)
    shade_smooth(ob)
    return ob


def build_citrus_slice(name, flesh_mat, peel_mat, radius=0.032, thickness=0.0068, arc_deg=182.0):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs_a, segs_r = 44, 10
    arc = math.radians(arc_deg)
    a0 = -arc * 0.5
    top_rings, bot_rings = [], []
    for ir in range(segs_r + 1):
        rf = ir / segs_r
        r = max(0.0004, rf * radius)
        ht = 0.5 * thickness * (1.0 - 0.14 * (rf ** 6))
        tr, br = [], []
        for ia in range(segs_a + 1):
            a = a0 + (ia / segs_a) * arc
            x, y = r * math.sin(a), r * math.cos(a)
            tr.append(bm.verts.new((x, y, ht)))
            br.append(bm.verts.new((x, y, -ht)))
        top_rings.append(tr)
        bot_rings.append(br)

    def uv_of(rf, ang):
        return (0.5 + 0.48 * rf * math.sin(ang), 0.5 + 0.48 * rf * math.cos(ang))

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
        fr = bm.faces.new((top_rings[-1][ia], bot_rings[-1][ia], bot_rings[-1][ia + 1], top_rings[-1][ia + 1]))
        fr.material_index = 1
        u0, u1 = ia / segs_a, (ia + 1) / segs_a
        for lp, uv in zip(fr.loops, [(u0, 1.0), (u0, 0.0), (u1, 0.0), (u1, 1.0)]):
            lp[uv_layer].uv = uv
    for ir in range(segs_r):
        f1 = bm.faces.new((top_rings[ir + 1][0], bot_rings[ir + 1][0], bot_rings[ir][0], top_rings[ir][0]))
        f1.material_index = 0
        f2 = bm.faces.new((top_rings[ir][-1], bot_rings[ir][-1], bot_rings[ir + 1][-1], top_rings[ir + 1][-1]))
        f2.material_index = 0
        for lp in list(f1.loops) + list(f2.loops):
            lp[uv_layer].uv = (0.5, 0.5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(flesh_mat)
    me.materials.append(peel_mat)
    shade_smooth(ob)
    return ob


def build_mint_sprig(name, mint_mat, scale=0.88):
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for loc, rot, sc, curl in [
        ((0.0, 0.0, 0.0), (0.20, 0.05, 0.08), 1.02 * scale, 1.15),
        ((0.0, 0.0, 0.002), (0.28, 0.14, 1.28), 0.90 * scale, 0.95),
        ((0.0, 0.0, 0.002), (0.24, -0.12, -1.32), 0.86 * scale, 1.05),
        ((0.0, 0.004, 0.005), (0.45, 0.08, 2.75), 0.68 * scale, 0.88),
        ((0.0, 0.005, 0.006), (0.50, -0.10, -2.45), 0.62 * scale, 1.10),
    ]:
        xf = Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
        nu, nv = 10, 16
        length, width = 0.032 * sc, 0.020 * sc
        grid = []
        for iv in range(nv + 1):
            v = iv / nv
            w_env = math.sin(math.pi * (v ** 0.78))
            tooth = 0.0
            if 0.08 < v < 0.94:
                ph = (v * 9.5) % 1.0
                tooth = 0.14 * (ph ** 0.6 if ph < 0.72 else (1.0 - ph) / 0.28)
            hw = 0.5 * width * w_env * (0.94 + tooth)
            row = []
            for iu in range(nu + 1):
                u = iu / nu
                du = u - 0.5
                pucker = 0.0010 * (math.sin((v * 12.0 - abs(du) * 10.0) * math.pi) ** 2) * (1.0 - abs(du) * 1.4)
                z = (-0.0085 * curl * ((v - 0.30) ** 2)) + (0.0040 * abs(du)) + pucker
                row.append(bm.verts.new(xf @ Vector((du * 2.0 * hw, v * length, z))))
            grid.append(row)
        for iv in range(nv):
            for iu in range(nu):
                f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
                for lp, uv in zip(f.loops, [(iu / nu, iv / nv), ((iu + 1) / nu, iv / nv), ((iu + 1) / nu, (iv + 1) / nv), (iu / nu, (iv + 1) / nv)]):
                    lp[uv_layer].uv = uv
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mint_mat)
    mod = ob.modifiers.new("Sol", "SOLIDIFY")
    mod.thickness = 0.0006
    shade_smooth(ob)
    return ob


def extract_inner_radius_profile(body_obj, z_step=0.004):
    """Measure true solidified inner (p05) & outer (p95) glass radii on centered teapot (no spout/handle)."""
    bpy.context.view_layer.update()
    mw = body_obj.matrix_world
    bins = {}
    for v in body_obj.data.vertices:
        p = mw @ v.co
        if 0.004 <= p.z <= 0.106 and abs(p.y) > 0.020:
            r = math.hypot(p.x, p.y)
            zb = int(round(p.z / z_step))
            bins.setdefault(zb, []).append(r)
    bins_in, bins_out = {}, {}
    for zb, rs in bins.items():
        if len(rs) < 10:
            continue
        rs.sort()
        bins_in[zb] = rs[int(0.05 * (len(rs) - 1))]
        bins_out[zb] = rs[int(0.95 * (len(rs) - 1))]
    zs = sorted(bins_in.keys())
    sample_info = {round(k * z_step, 3): (round(bins_in[k], 4), round(bins_out[k], 4)) for k in zs if k in (2, 5, 8, 12, 16, 20, 24)}
    print(f"[CAVITY_PROFILE] bins={len(zs)} samples={sample_info}", flush=True)

    def _interp(tbl, z, fallback):
        if not zs:
            return fallback
        f = z / z_step
        k0 = int(math.floor(f))
        k_lo = max((k for k in zs if k <= k0), default=zs[0])
        k_hi = min((k for k in zs if k >= k0 + 1), default=zs[-1])
        r0, r1 = tbl[k_lo], tbl[k_hi]
        t = 0.0 if k_hi == k_lo else (f - k_lo) / (k_hi - k_lo)
        return r0 * (1.0 - t) + r1 * t

    def r_inner_at(z, wall=0.0):
        return max(0.020, _interp(bins_in, z, 0.055) - wall)

    def r_outer_at(z):
        return max(0.024, _interp(bins_out, z, 0.060))

    return r_inner_at, r_outer_at


def build_inner_cavity_proxy(name, r_inner_at, z_bot=0.005, z_top=0.105, wall_thick=0.012):
    """Clean watertight solid container block with carved teapot cavity for RB + Mantaflow FLIP."""
    segs = 64
    outer_r = 0.095
    steps = 26
    prof = [(0.001, z_bot)]
    for i in range(steps + 1):
        z = z_bot + (z_top - z_bot) * (i / steps)
        prof.append((r_inner_at(z, wall=0.0012), z))
    prof.append((outer_r, z_top))
    prof.append((outer_r, z_bot - wall_thick))
    prof.append((0.001, z_bot - wall_thick))
    ob = lathe(name, prof, None, seg=segs)
    return ob


def build_tea_liquid(r_inner_at, r_outer_at, z_level=0.034, hit_xy=(0.0, -0.004)):
    """Exact inner glass contact (+0.4mm overlap, strictly inside outer wall), meniscus, ripples."""
    segs = 72
    z_bot = 0.0065
    prof = [(0.0008, z_bot)]
    steps = 18
    for i in range(steps + 1):
        z = z_bot + (z_level - z_bot) * (i / steps)
        r = min(r_inner_at(z, wall=-0.0004), r_outer_at(z) - 0.0018)
        prof.append((r, z))
    r_top = min(r_inner_at(z_level, wall=-0.0004), r_outer_at(z_level) - 0.0018)
    verts, faces = [], []
    for r, z in prof:
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            verts.append((r * math.cos(a), r * math.sin(a), z))
    n_rings = 16
    for ir in range(1, n_rings):
        rf = 1.0 - ir / n_rings
        r = max(0.001, rf * r_top)
        men = 0.0020 * (rf ** 6)
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            x, y = r * math.cos(a), r * math.sin(a)
            d = math.hypot(x - hit_xy[0], y - hit_xy[1])
            rip = 0.0012 * math.sin(d * 340.0) * math.exp(-d * 48.0)
            verts.append((x, y, z_level + men + rip))
    center_idx = len(verts)
    verts.append((0.0, 0.0, z_level + 0.0008))

    total_rings = len(prof) + (n_rings - 1)
    for j in range(total_rings - 1):
        for i in range(segs):
            a = j * segs + i
            b = j * segs + (i + 1) % segs
            c = (j + 1) * segs + (i + 1) % segs
            d = (j + 1) * segs + i
            faces.append((a, b, c, d))
    last_base = (total_rings - 1) * segs
    for i in range(segs):
        faces.append((last_base + i, last_base + (i + 1) % segs, center_idx))

    me = bpy.data.meshes.new("Tea_Base_Liquid")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new("Tea_Base_Liquid", me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(make_ruby_tea_liquid())
    shade_smooth(ob)
    ob.cycles.is_caustics_caster = True
    ob.cycles.is_caustics_receiver = True
    bpy.context.view_layer.update()

    # Hard containment assertion: liquid must NEVER protrude outside outer glass wall
    worst_gap_mm = 999.0
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        gap_mm = (r_outer_at(p.z) - 0.0015 - math.hypot(p.x, p.y)) * 1000.0
        worst_gap_mm = min(worst_gap_mm, gap_mm)
        assert math.hypot(p.x, p.y) < r_outer_at(p.z) - 0.0015, (
            f"Tea_Base_Liquid protrudes outside glass at z={p.z:.4f}: "
            f"r={math.hypot(p.x, p.y):.4f} >= r_out-1.5mm={r_outer_at(p.z)-0.0015:.4f}"
        )
    print(f"[TEA_LIQUID_VERIFY] z_level={z_level:.3f} max_r={max(math.hypot(v.co.x, v.co.y) for v in ob.data.vertices):.4f} worst_outer_margin_mm={worst_gap_mm:.2f}", flush=True)
    return ob


def add_earl_grey_leaves(r_inner_at, rng):
    mat = bpy.data.materials.new("Mat_EarlGreyLeaves")
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    set_bsdf(b, "Base Color", (0.045, 0.032, 0.018, 1.0))
    set_bsdf(b, "Roughness", 0.55)
    bm = bmesh.new()
    for _ in range(90):
        ang = rng.uniform(0, 2 * math.pi)
        r_max = r_inner_at(0.010, wall=0.008)
        rr = math.sqrt(rng.random()) * r_max
        cx, cy = rr * math.cos(ang), rr * math.sin(ang)
        cz = rng.uniform(0.006, 0.014)
        l = rng.uniform(0.005, 0.011)
        w = rng.uniform(0.0018, 0.0036)
        xf = Matrix.Translation((cx, cy, cz)) @ Euler((rng.uniform(-0.8, 0.8), rng.uniform(-0.8, 0.8), rng.uniform(0, 6.28))).to_matrix().to_4x4()
        v0 = bm.verts.new(xf @ Vector((-l * 0.5, 0, 0)))
        v1 = bm.verts.new(xf @ Vector((0, w * 0.5, 0.001)))
        v2 = bm.verts.new(xf @ Vector((l * 0.5, 0, -0.0005)))
        v3 = bm.verts.new(xf @ Vector((0, -w * 0.5, 0.0012)))
        bm.faces.new((v0, v1, v2, v3))
    me = bpy.data.meshes.new("EarlGrey_Leaves")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("EarlGrey_Leaves", me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    shade_smooth(ob)
    return ob


def place_and_settle_ingredients(body_obj, r_inner_at, tex_dir: Path, rng):
    """Settle 4 orange slices, 2 lemon slices, 5 mint sprigs strictly inside teapot via RB mesh collision."""
    o_flesh, o_peel = make_citrus_mats(tex_dir, is_lemon=False)
    l_flesh, l_peel = make_citrus_mats(tex_dir, is_lemon=True)
    m_mat = make_mint_mat(tex_dir)

    col = bpy.data.collections.new("Teapot_Ingredients")
    bpy.context.scene.collection.children.link(col)

    # Two-tier hero arrangement inside centered teapot (bottom bed + upright front-facing slices peeking above z=0.034 tea!)
    specs = [
        # Bottom bed tilted toward front camera wall (-Y)
        ("Orange_Slice_0", "orange", (-0.018, -0.028, 0.026), (1.36, 0.14, 0.22), 0.029),
        ("Orange_Slice_1", "orange", (0.022, -0.024, 0.026), (1.32, -0.22, -0.35), 0.028),
        ("Orange_Slice_2", "orange", (-0.020, 0.016, 0.024), (1.10, 0.30, 1.95), 0.027),
        ("Lemon_Slice_0", "lemon", (0.004, -0.030, 0.025), (1.42, -0.14, -0.08), 0.026),
        ("Lemon_Slice_1", "lemon", (0.018, 0.014, 0.025), (1.02, -0.28, -2.05), 0.026),
        # Upper hero layer propped above the tea line facing camera
        ("Orange_Slice_3", "orange", (-0.014, -0.022, 0.056), (1.28, 0.20, 0.28), 0.027),
        ("Lemon_Slice_2", "lemon", (0.018, -0.018, 0.058), (1.24, -0.22, -0.30), 0.026),
    ]
    items = []
    for name, kind, loc, rot, rad in specs:
        if kind == "orange":
            ob = build_citrus_slice(name, o_flesh, o_peel, radius=rad, thickness=0.0068, arc_deg=184.0)
        else:
            ob = build_citrus_slice(name, l_flesh, l_peel, radius=rad, thickness=0.0064, arc_deg=184.0)
        ob.location = loc
        ob.rotation_euler = rot
        items.append(ob)

    mint_specs = [
        ("Mint_0", (-0.018, -0.028, 0.058), (0.35, 0.16, 0.45), 0.90),
        ("Mint_1", (0.022, -0.020, 0.060), (0.28, -0.20, -1.05), 0.88),
        ("Mint_2", (-0.026, -0.008, 0.044), (0.50, 0.28, 1.35), 0.82),
        ("Mint_3", (0.002, -0.014, 0.066), (0.24, 0.10, 2.25), 0.84),
        ("Mint_4", (0.014, -0.032, 0.032), (0.82, -0.24, -0.35), 0.78),
        ("Mint_5", (-0.006, 0.008, 0.052), (0.32, -0.14, 1.75), 0.82),
    ]
    for name, loc, rot, sc in mint_specs:
        ob = build_mint_sprig(name, m_mat, scale=sc)
        ob.location = loc
        ob.rotation_euler = rot
        items.append(ob)

    # Guarantee strict containment inside true p05 inner glass wall
    def clamp_obj(ob):
        bpy.context.view_layer.update()
        margin = 0.0030
        for _ in range(5):
            mw = ob.matrix_world
            shift_xy = Vector((0.0, 0.0))
            dz_min = 0.0
            worst_over = 0.0
            for v in ob.data.vertices:
                p = mw @ v.co
                if p.z < 0.0075:
                    dz_min = max(dz_min, 0.0075 - p.z)
                r = math.hypot(p.x, p.y)
                r_lim = r_inner_at(max(0.008, min(0.098, p.z)), wall=0.0) - margin
                if r > r_lim and r > 1e-5:
                    over = r - r_lim
                    if over > worst_over:
                        worst_over = over
                        shift_xy = Vector((-p.x / r, -p.y / r)) * (over + 0.0010)
            if worst_over <= 0.0 and dz_min <= 0.0:
                break
            ob.location.x += shift_xy.x
            ob.location.y += shift_xy.y
            ob.location.z += dz_min
        bpy.context.view_layer.update()

    # Run short RB settle against inner cavity proxy
    proxy = build_inner_cavity_proxy("_RB_Teapot_Proxy", r_inner_at, z_bot=0.0065, z_top=0.105)
    proxy.hide_render = True
    sc = bpy.context.scene
    if sc.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    rw = sc.rigidbody_world
    rw.substeps_per_frame = 20
    rw.solver_iterations = 24
    rw.point_cache.frame_start = 1
    rw.point_cache.frame_end = 22

    for ob in [proxy] + items:
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.rigidbody.object_add()
        if ob is proxy:
            ob.rigid_body.type = "PASSIVE"
            ob.rigid_body.collision_shape = "MESH"
            ob.rigid_body.mesh_source = "BASE"
            ob.rigid_body.friction = 0.78
            ob.rigid_body.collision_margin = 0.001
        else:
            ob.rigid_body.type = "ACTIVE"
            ob.rigid_body.collision_shape = "CONVEX_HULL"
            ob.rigid_body.mass = 0.018 if "Slice" in ob.name else 0.004
            ob.rigid_body.linear_damping = 0.72
            ob.rigid_body.angular_damping = 0.78
            ob.rigid_body.collision_margin = 0.001
            clamp_obj(ob)

    for f in range(1, 10):
        sc.frame_set(f)
    # Freeze simulated transforms directly into objects and remove RB
    for ob in items:
        mw = ob.matrix_world.copy()
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.rigidbody.object_remove()
        ob.matrix_world = mw
        clamp_obj(ob)
    bpy.ops.object.select_all(action="DESELECT")
    proxy.select_set(True)
    bpy.context.view_layer.objects.active = proxy
    bpy.ops.rigidbody.object_remove()
    bpy.data.objects.remove(proxy, do_unlink=True)
    sc.frame_set(1)

    # Strict vertex containment verification audit against true p05 inner glass wall
    violations = 0
    worst_mm = 999.0
    for ob in items:
        mw = ob.matrix_world
        for v in ob.data.vertices:
            p = mw @ v.co
            r_lim = r_inner_at(max(0.006, min(0.102, p.z)), wall=0.0)
            margin_mm = (r_lim - math.hypot(p.x, p.y)) * 1000.0
            worst_mm = min(worst_mm, margin_mm)
            if margin_mm < 0.0 or p.z < 0.006:
                violations += 1
    print(f"[RB_VERIFY] items={len(items)} violations={violations} worst_wall_margin_mm={worst_mm:.2f}", flush=True)
    return items, {"items": len(items), "violations": violations, "worst_wall_margin_mm": round(worst_mm, 2)}


def add_condensation_droplets(body_obj, rng, count=210):
    """Raycast flattened clear water droplets onto the outer glass upper wall (zero floating)."""
    deps = bpy.context.evaluated_depsgraph_get()
    eval_body = body_obj.evaluated_get(deps)
    inv = body_obj.matrix_world.inverted()
    mat = make_water_droplet_mat()

    bm = bmesh.new()
    placed = 0
    for _ in range(count * 4):
        if placed >= count:
            break
        # Front & side visible arc centered around camera-facing -Y
        ang = rng.uniform(-1.95, 1.55) - math.pi * 0.5
        z = rng.uniform(0.048, 0.098)
        origin_w = Vector((0.12 * math.cos(ang), 0.12 * math.sin(ang), z))
        target_w = Vector((0.0, 0.0, z))
        dir_w = (target_w - origin_w).normalized()
        ok, loc_l, nrm_l, _fi = eval_body.ray_cast(inv @ origin_w, (inv.to_3x3() @ dir_w).normalized(), distance=0.12)
        if not ok:
            continue
        loc_w = body_obj.matrix_world @ loc_l
        nrm_w = (body_obj.matrix_world.to_3x3() @ nrm_l).normalized()
        # Exclude spout region on -X and handle weld on +X
        if loc_w.x < -0.052 or (loc_w.x > 0.048 and abs(loc_w.y) < 0.012):
            continue
        r_drop = rng.uniform(0.00038, 0.00125)
        if rng.random() < 0.16:
            r_drop *= rng.uniform(1.15, 1.55)
        # Orient droplet flattened against glass normal, slightly elongated downward by gravity
        z_ax = nrm_w
        up = Vector((0, 0, 1))
        x_ax = up.cross(z_ax).normalized()
        y_ax = z_ax.cross(x_ax).normalized()
        rot_m = Matrix((x_ax, y_ax, z_ax)).transposed().to_4x4()
        xf = Matrix.Translation(loc_w + nrm_w * (r_drop * 0.12)) @ rot_m @ Matrix.Diagonal((r_drop, r_drop * 1.28, r_drop * 0.52, 1.0))
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0, matrix=xf)
        placed += 1

    me = bpy.data.meshes.new("Condensation_Droplets")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Condensation_Droplets", me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    shade_smooth(ob)
    print(f"[CONDENSATION] placed={placed}", flush=True)
    return ob


def build_jigger_and_puree_pool(puree_mat):
    """High-res brushed stainless steel double-cone bar jigger tilted above teapot mouth."""
    steel = make_brushed_steel_jigger()
    root = bpy.data.objects.new("Jigger_Root", None)
    bpy.context.collection.objects.link(root)
    # Poised above-right of open teapot mouth, tilted toward -X (spout side / mouth center)
    root.location = (0.050, -0.010, 0.236)
    root.rotation_euler = (math.radians(6.0), math.radians(-60.0), math.radians(-12.0))

    # Upper 50ml cone (hollow with real 1.1mm wall + rolled lip rim)
    upper_prof = [
        (0.0092, 0.004), (0.0120, 0.010), (0.0298, 0.056), (0.0310, 0.0585),
        (0.0306, 0.0600), (0.0287, 0.0595), (0.0278, 0.0565), (0.0106, 0.011),
        (0.0080, 0.005), (0.0092, 0.004),
    ]
    lower_prof = [
        (0.0092, -0.004), (0.0110, -0.009), (0.0226, -0.043), (0.0235, -0.045),
        (0.0218, -0.0455), (0.0206, -0.0425), (0.0095, -0.010), (0.0080, -0.005),
    ]
    band_prof = [
        (0.0090, -0.006), (0.0114, -0.0045), (0.0120, 0.0), (0.0114, 0.0045), (0.0090, 0.006),
    ]
    upper = lathe("Jigger_Upper", upper_prof, steel, seg=72)
    lower = lathe("Jigger_Lower", lower_prof, steel, seg=72)
    band = lathe("Jigger_Band", band_prof, steel, seg=64)
    for ob in (upper, lower, band):
        ob.parent = root

    bpy.context.view_layer.update()
    # Exact lip point on the lowest pouring edge of upper cone (in world space)
    mw = upper.matrix_world
    lip_pts = [mw @ Vector((0.0298 * math.cos(a), 0.0298 * math.sin(a), 0.0585)) for a in [i * 2 * math.pi / 72 for i in range(72)]]
    lip_w = min(lip_pts, key=lambda p: p.z)
    lip_dir_x = Vector((lip_w.x - root.location.x, lip_w.y - root.location.y, 0.0)).normalized()
    print(f"[JIGGER_LIP] world={[round(c,4) for c in lip_w]}", flush=True)

    # Puree pool clipped smoothly inside upper cone strictly below steel rim
    bm = bmesh.new()
    cone_pts = []
    segs = 48
    z_top = lip_w.z - 0.0006
    for iz in range(14):
        zt = 0.010 + (0.057 - 0.010) * (iz / 13.0)
        r = 0.0104 + (0.0276 - 0.0104) * ((zt - 0.010) / (0.057 - 0.010))
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            pw = mw @ Vector((r * math.cos(a), r * math.sin(a), zt))
            if pw.z > z_top:
                pw.z = z_top
            ring.append(bm.verts.new(pw))
        cone_pts.append(ring)
    for j in range(len(cone_pts) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((cone_pts[j][i], cone_pts[j][ni], cone_pts[j + 1][ni], cone_pts[j + 1][i]))
    bm.faces.new(cone_pts[-1])
    bm.faces.new(list(reversed(cone_pts[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Jigger_Puree_Pool")
    bm.to_mesh(me)
    bm.free()
    pool = bpy.data.objects.new("Jigger_Puree_Pool", me)
    bpy.context.collection.objects.link(pool)
    me.materials.append(puree_mat)
    shade_smooth(pool)
    return root, lip_w, lip_dir_x


def build_sculpted_puree_stream(lip_w, hit_w, puree_mat, rng, radius_mult=1.0):
    """Organic viscous puree ribbon + splash crown + ruby droplets (fast local lookdev & fallback)."""
    segs = 32
    rings_n = 48
    bm = bmesh.new()
    rings = []
    # Smooth gravity parabola tucked cleanly inside the pouring lip (no fin poking above rim)
    p0 = lip_w + Vector((0.002, 0.0, -0.0006))
    p1 = lip_w + Vector((-0.008, 0.001, -0.026))
    p2 = Vector((hit_w.x + 0.003, hit_w.y, hit_w.z + 0.070))
    p3 = Vector((hit_w.x, hit_w.y, hit_w.z - 0.003))

    def bezier(t):
        u = 1.0 - t
        return u**3 * p0 + 3 * u**2 * t * p1 + 3 * u * t**2 * p2 + t**3 * p3

    for j in range(rings_n + 1):
        t = j / rings_n
        c = bezier(t)
        c_next = bezier(min(1.0, t + 0.01))
        c_prev = bezier(max(0.0, t - 0.01))
        tang = (c_next - c_prev).normalized()
        ref = Vector((0, 1, 0)) if abs(tang.y) < 0.9 else Vector((1, 0, 0))
        u_ax = tang.cross(ref).normalized()
        v_ax = tang.cross(u_ax).normalized()
        # Clean glossy lip fold tapering naturally with gravity + viscous organic swell
        rx = (0.0052 * (1.0 - t)**2.0 + 0.0036 * (1.0 - 0.25 * t) + 0.0005 * math.sin(t * 21.0)) * radius_mult
        ry = (0.0040 * (1.0 - t)**1.8 + 0.0034 * (1.0 - 0.20 * t) + 0.0004 * math.cos(t * 17.0)) * radius_mult
        if t > 0.88:
            flare = ((t - 0.88) / 0.12) ** 1.6
            rx += 0.0028 * flare
            ry += 0.0028 * flare
        ring = []
        twist = t * 1.4
        for i in range(segs):
            a = 2.0 * math.pi * i / segs + twist
            lob = 1.0 + 0.09 * math.sin(3.0 * a + t * 9.0) + 0.05 * math.cos(2.0 * a - t * 13.0)
            pt = c + u_ax * (rx * lob * math.cos(a)) + v_ax * (ry * lob * math.sin(a))
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    for j in range(rings_n):
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((rings[j][i], rings[j][ni], rings[j + 1][ni], rings[j + 1][i]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))

    # Organic splash crown + viscous collar at impact point
    crown_segs = 36
    c_rings = []
    for kz in range(6):
        kf = kz / 5.0
        rr = 0.0065 + 0.0115 * kf
        ring = []
        for i in range(crown_segs):
            a = 2.0 * math.pi * i / crown_segs
            wave = 0.0020 + 0.0058 * (0.5 + 0.5 * math.sin(7.0 * a + 0.4)) * kf
            ring.append(bm.verts.new(Vector((hit_w.x + rr * math.cos(a), hit_w.y + rr * math.sin(a), hit_w.z - 0.001 + wave))))
        c_rings.append(ring)
    for j in range(len(c_rings) - 1):
        for i in range(crown_segs):
            ni = (i + 1) % crown_segs
            bm.faces.new((c_rings[j][i], c_rings[j][ni], c_rings[j + 1][ni], c_rings[j + 1][i]))

    # 14 crisp viscous droplets around impact (strictly inside teapot!)
    for _ in range(14):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.010, 0.026)
        zz = hit_w.z + rng.uniform(0.004, 0.026)
        dr = rng.uniform(0.0012, 0.0026)
        xf = Matrix.Translation((hit_w.x + rr * math.cos(a), hit_w.y + rr * math.sin(a), zz)) @ Matrix.Diagonal((dr, dr, dr * 1.35, 1.0))
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=1.0, matrix=xf)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Puree_Stream")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Puree_Stream", me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(puree_mat)
    shade_smooth(ob)
    ob.cycles.is_caustics_caster = True
    return ob


def bake_flip_puree_stream(lip_w, hit_w, r_inner_at, puree_mat, cache_dir: str, flip_res=80, target_frame=18):
    """Bake viscous strawberry puree FLIP pour from jigger lip into teapot cavity (Blender 4.2 safe)."""
    cdir = Path(cache_dir)
    cdir.mkdir(parents=True, exist_ok=True)
    # Create isolated collections for fluid & effector groups
    col_eff = bpy.data.collections.new("FLIP_Eff_Hero")
    col_fl = bpy.data.collections.new("FLIP_Flow_Hero")
    bpy.context.scene.collection.children.link(col_eff)
    bpy.context.scene.collection.children.link(col_fl)

    # Effector: carved solid teapot cavity block (prevents ANY tunneling!)
    eff = build_inner_cavity_proxy("FLIP_Teapot_Effector", r_inner_at, z_bot=0.0055, z_top=0.105, wall_thick=0.014)
    for c in list(eff.users_collection):
        c.objects.unlink(eff)
    col_eff.objects.link(eff)
    fm_e = eff.modifiers.new("Fluid", "FLUID")
    fm_e.fluid_type = "EFFECTOR"
    fm_e.effector_settings.effector_type = "COLLISION"
    fm_e.effector_settings.surface_distance = 0.0005
    eff.hide_render = True

    # Hidden tea-surface collider so viscous puree mounds & splashes right at z=0.034
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=48, radius=max(0.025, r_inner_at(0.031) - 0.002), depth=0.006, location=(0.0, 0.0, 0.031)
    )
    tcol = bpy.context.object
    tcol.name = "FLIP_TeaSurface_Collider"
    for c in list(tcol.users_collection):
        c.objects.unlink(tcol)
    col_eff.objects.link(tcol)
    fm_tc = tcol.modifiers.new("Fluid", "FLUID")
    fm_tc.fluid_type = "EFFECTOR"
    fm_tc.effector_settings.effector_type = "COLLISION"
    fm_tc.effector_settings.surface_distance = 0.0005
    tcol.hide_render = True

    # Inflow nozzle tucked cleanly right inside the jigger lip
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.0052, location=lip_w + Vector((0.001, 0.0, -0.0022)))
    inflow = bpy.context.object
    inflow.name = "FLIP_Puree_Inflow"
    for c in list(inflow.users_collection):
        c.objects.unlink(inflow)
    col_fl.objects.link(inflow)
    fm_f = inflow.modifiers.new("Fluid", "FLUID")
    fm_f.fluid_type = "FLOW"
    fs = fm_f.flow_settings
    fs.flow_type = "LIQUID"
    fs.flow_behavior = "INFLOW"
    fs.use_initial_velocity = True
    vdir = (hit_w - lip_w)
    vdir.z = 0.0
    if vdir.length > 1e-5:
        vdir.normalize()
    fs.velocity_coord = (vdir.x * 0.11, vdir.y * 0.11, -0.28)
    inflow.hide_render = True

    # Domain box tightly wrapping lip -> teapot cavity
    dom_z_lo, dom_z_hi = 0.004, lip_w.z + 0.014
    dom_cx, dom_cy = 0.0, 0.0
    dom_sx, dom_sy = 0.135, 0.130
    dom_sz = dom_z_hi - dom_z_lo
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(dom_cx, dom_cy, 0.5 * (dom_z_lo + dom_z_hi)))
    dom = bpy.context.object
    dom.name = "Puree_Stream_FLIP"
    dom.scale = (dom_sx, dom_sy, dom_sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    fm_d = dom.modifiers.new("Fluid", "FLUID")
    fm_d.fluid_type = "DOMAIN"
    ds = fm_d.domain_settings
    ds.domain_type = "LIQUID"
    ds.resolution_max = flip_res
    ds.use_mesh = True
    ds.mesh_scale = 2
    ds.mesh_particle_radius = 1.6
    ds.use_viscosity = True
    # Thick strawberry puree viscosity
    ds.viscosity_value = 0.0035
    ds.effector_group = col_eff
    ds.fluid_group = col_fl
    ds.cache_type = "ALL"
    # Set end BEFORE start (Blender 4.2 clamps start to default end=250)
    ds.cache_frame_end = target_frame + 2
    ds.cache_frame_start = 1
    ds.cache_mesh_format = "BOBJECT"
    # Assign cache_directory LAST so RNA callbacks don't reset caches
    ds.cache_directory = str(cdir)
    dom.data.materials.append(puree_mat)
    shade_smooth(dom)
    dom.cycles.is_caustics_caster = True

    done_marker = cdir / f".done_res{flip_res}_f{target_frame}"
    t0 = time.time()
    if not done_marker.exists():
        bpy.ops.object.select_all(action="DESELECT")
        dom.select_set(True)
        bpy.context.view_layer.objects.active = dom
        bpy.ops.fluid.bake_all()
        done_marker.write_text(f"res={flip_res} f={target_frame}")
        bake_sec = round(time.time() - t0, 1)
    else:
        bake_sec = 0.0
        print(f"[FLIP_SKIP] reused {done_marker}", flush=True)

    sc = bpy.context.scene
    sc.frame_set(target_frame)
    deps = bpy.context.evaluated_depsgraph_get()
    ed = dom.evaluated_get(deps)
    em = ed.to_mesh()
    verts = len(em.vertices)
    leaks = 0
    for v in em.vertices:
        pw = dom.matrix_world @ v.co
        if pw.z < 0.102:
            r_lim = r_inner_at(max(0.006, pw.z)) + 0.0030
            if math.hypot(pw.x, pw.y) > r_lim:
                leaks += 1
    ed.to_mesh_clear()
    print(f"[FLIP_VERIFY] res={flip_res} f={target_frame} verts={verts} leaks={leaks} bake_sec={bake_sec}s", flush=True)

    # Add a tiny seamless lip-bridge fillet tucked inside the jigger rim so inflow never shows a flat top cap
    bridge = build_sculpted_lip_bridge(lip_w, puree_mat)
    return dom, {"res": flip_res, "frame": target_frame, "verts": verts, "leaks": leaks, "bake_sec": bake_sec}


def build_sculpted_lip_bridge(lip_w, puree_mat):
    bm = bmesh.new()
    xf = Matrix.Translation(lip_w + Vector((0.001, 0.0, -0.0015))) @ Matrix.Diagonal((0.0052, 0.0042, 0.0038, 1.0))
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=1.0, matrix=xf)
    me = bpy.data.meshes.new("Puree_Lip_Bridge")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Puree_Lip_Bridge", me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(puree_mat)
    shade_smooth(ob)
    return ob


def build_backlit_steam_volume(density_mult=2.6):
    """Single soft bounding domain with smooth spherical fade + vertical rising curl noise (no hard box edges)."""
    mat = bpy.data.materials.new("Mat_SteamVolume_v4")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.98, 0.94, 0.90, 1.0)
    if "Anisotropy" in vol.inputs:
        vol.inputs["Anisotropy"].default_value = 0.72

    tex = nt.nodes.new("ShaderNodeTexCoord")
    # Generated coords in [0..1] -> center at (0.5,0.5,0.5) for smooth radial fade to 0 at boundary
    mp_c = nt.nodes.new("ShaderNodeMapping")
    mp_c.inputs["Location"].default_value = (-0.5, -0.5, -0.5)
    mp_c.inputs["Scale"].default_value = (2.15, 2.15, 2.08)
    nt.links.new(tex.outputs["Generated"], mp_c.inputs["Vector"])
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    nt.links.new(mp_c.outputs["Vector"], grad.inputs["Vector"])

    # Delicate vertical rising curl wisps
    mp_n = nt.nodes.new("ShaderNodeMapping")
    mp_n.inputs["Scale"].default_value = (36.0, 36.0, 10.0)
    mp_n.inputs["Location"].default_value = (0.4, -0.2, 0.7)
    nt.links.new(tex.outputs["Object"], mp_n.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1.9
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.62
    noise.inputs["Distortion"].default_value = 2.4
    nt.links.new(mp_n.outputs["Vector"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.clamp = True
    ramp.inputs["From Min"].default_value = 0.55
    ramp.inputs["From Max"].default_value = 0.76
    ramp.inputs["To Min"].default_value = 0.0
    ramp.inputs["To Max"].default_value = density_mult
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(grad.outputs["Fac"], mul.inputs[0])
    nt.links.new(ramp.outputs["Result"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], vol.inputs["Density"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.012, 0.012, 0.172))
    dom = bpy.context.object
    dom.name = "Steam_Volume"
    dom.scale = (0.088, 0.088, 0.155)
    bpy.ops.object.transform_apply(scale=True)
    dom.data.materials.append(mat)
    dom.visible_shadow = False
    return dom


# ---------------------------------------------------------------------------
# Cafe Set (Real CC0 Poly Haven Assets)
# ---------------------------------------------------------------------------

def _resolve_blend(cc0_dir: Path, uncomp_dir: Path, slug: str) -> str:
    cand_raw = uncomp_dir / f"{slug}_2k_raw.blend"
    if cand_raw.exists():
        return str(cand_raw)
    return str(cc0_dir / slug / f"{slug}_2k.blend")


def _darken_material_hsv(mat, val=0.28, sat=1.05):
    if not mat or not mat.use_nodes or not mat.node_tree:
        return
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    bc = bsdf.inputs["Base Color"]
    if bc.is_linked:
        src = bc.links[0].from_socket
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = sat
        hsv.inputs["Value"].default_value = val
        nt.links.new(src, hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], bc)
    else:
        c = bc.default_value
        bc.default_value = (c[0] * val, c[1] * val, c[2] * val, c[3])


def build_cc0_cafe_set(cc0_dir: Path, uncomp_dir: Path, used_assets: list):
    # Hero bar counter (kitchen_wood with warm dark rustic walnut tint + horizontal grain)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.06, -0.030))
    counter = bpy.context.object
    counter.name = "Cafe_Counter"
    counter.scale = (1.65, 0.92, 0.060)
    bpy.ops.object.transform_apply(scale=True)
    bev = counter.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.004
    bev.segments = 3
    bpy.ops.object.modifier_apply(modifier=bev.name)

    # Clean world-proportional UVs after bevel so plank grain is crisp and unstretched
    bm_c = bmesh.new()
    bm_c.from_mesh(counter.data)
    uv_l = bm_c.loops.layers.uv.verify()
    for f in bm_c.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for lp in f.loops:
            co = lp.vert.co
            if az >= ax and az >= ay:
                lp[uv_l].uv = (co.x * 1.45, co.y * 1.45)
            elif ay >= ax:
                lp[uv_l].uv = (co.x * 1.45, co.z * 1.45)
            else:
                lp[uv_l].uv = (co.y * 1.45, co.z * 1.45)
    bm_c.to_mesh(counter.data)
    bm_c.free()
    counter.data.update()

    kw_dir = cc0_dir / "kitchen_wood"
    c_mat = make_pbr_cc0_tuned(
        "Mat_Counter_RusticWood_CC0", str(kw_dir), "kitchen_wood",
        scale=1.0, val_mult=0.26, sat_mult=1.20, rough_mult=0.38, rough_add=0.28,
        coat=0.04, spec=0.38, norm_str=1.55, rot_z_deg=90.0, tint=(0.56, 0.34, 0.20),
    )
    counter.data.materials.append(c_mat)
    used_assets.append("kitchen_wood")

    # Rear back bar counter (kitchen_wood, darker espresso-umber)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 1.05, 0.02))
    back_c = bpy.context.object
    back_c.name = "Cafe_Back_Counter"
    back_c.scale = (2.6, 0.55, 0.04)
    bpy.ops.object.transform_apply(scale=True)
    kw_mat = make_pbr_cc0_tuned(
        "Mat_BackWood_CC0", str(kw_dir), "kitchen_wood",
        scale=2.4, val_mult=0.14, sat_mult=1.15, rough_mult=0.78, rough_add=0.14,
        norm_str=0.95, rot_z_deg=90.0, tint=(0.60, 0.38, 0.22),
    )
    back_c.data.materials.append(kw_mat)

    # Warm dark moody clay_plaster back wall (no flat color void!)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 1.62, 0.72), rotation=(math.radians(90), 0, 0))
    wall = bpy.context.object
    wall.name = "Cafe_Back_Wall"
    wall.scale = (3.4, 2.2, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    cp_dir = cc0_dir / "clay_plaster"
    wall_mat = make_pbr_cc0_tuned(
        "Mat_Wall_ClayPlaster_CC0", str(cp_dir), "clay_plaster",
        scale=2.6, val_mult=0.22, sat_mult=1.20, rough_mult=0.88, rough_add=0.06, spec=0.22, norm_str=1.25,
    )
    wall.data.materials.append(wall_mat)
    used_assets.append("clay_plaster")

    # Side walls to enclose HDRI reflections softly
    for sx in (-1.55, 1.55):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(sx, 0.55, 0.72), rotation=(math.radians(90), 0, math.radians(90)))
        sw = bpy.context.object
        sw.name = f"Cafe_SideWall_{'L' if sx < 0 else 'R'}"
        sw.scale = (2.4, 2.2, 1.0)
        sw.data.materials.append(wall_mat)

    # Floating dark wood shelves on back wall for defocused bottles + cups
    for zi, sz in enumerate((0.40, 0.70)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.08, 1.48, sz))
        sh = bpy.context.object
        sh.name = f"Cafe_Shelf_{zi}"
        sh.scale = (1.65, 0.22, 0.026)
        bpy.ops.object.transform_apply(scale=True)
        sh.data.materials.append(kw_mat)

    # Real scanned CC0 Poly Haven models (Blender 4.2 readable)
    wb_blend = _resolve_blend(cc0_dir, uncomp_dir, "wine_bottles_01")
    append_and_place(wb_blend, None, (0.28, 1.46), 0.413, scale=1.05, rot_z=0.35)
    append_and_place(
        wb_blend,
        ["wine_bottles_01_burgundy", "wine_bottles_01_bordeaux", "wine_bottles_01_alsace"],
        (-0.22, 1.47), 0.713, scale=1.02, rot_z=-0.25,
    )
    append_and_place(
        wb_blend,
        ["wine_bottles_01_champagne", "wine_bottles_01_alsace"],
        (0.40, 1.02), 0.040, scale=1.05, rot_z=0.55,
    )
    used_assets.append("wine_bottles_01")

    ts1 = append_and_place(
        _resolve_blend(cc0_dir, uncomp_dir, "tea_set_01"),
        ["tea_set_01_cup_small_01", "tea_set_01_saucer_circular_03", "tea_set_01_cup_small_02", "tea_set_01_saucer_circular_04"],
        (-0.34, 1.45), 0.413, scale=1.15, rot_z=-0.45,
    )
    ts2 = append_and_place(
        _resolve_blend(cc0_dir, uncomp_dir, "tea_set_01"),
        ["tea_set_01_sugar_cup_01", "tea_set_01_sugar_cup_01_lid", "tea_set_01_teapot_01", "tea_set_01_teapot_01_lid"],
        (-0.46, 1.02), 0.040, scale=0.95, rot_z=-0.35,
    )
    used_assets.append("tea_set_01")
    ts_mats = {m for o in (ts1 + ts2) if o.type == "MESH" for m in o.data.materials if m}
    for m in ts_mats:
        _darken_material_hsv(m, val=0.24, sat=1.05)

    append_and_place(_resolve_blend(cc0_dir, uncomp_dir, "brass_vase_01"), None, (-0.56, 0.98), 0.040, scale=1.05, rot_z=0.65)
    append_and_place(_resolve_blend(cc0_dir, uncomp_dir, "brass_vase_01"), None, (0.04, 1.46), 0.413, scale=0.88, rot_z=0.18)
    used_assets.append("brass_vase_01")

    cv = append_and_place(_resolve_blend(cc0_dir, uncomp_dir, "ceramic_vase_01"), None, (0.36, 1.46), 0.713, scale=1.05, rot_z=0.15)
    used_assets.append("ceramic_vase_01")
    cv_mats = {m for o in cv if o.type == "MESH" for m in o.data.materials if m}
    for m in cv_mats:
        _darken_material_hsv(m, val=0.35, sat=1.05)

    # Hanging industrial lamps + warm glowing Edison bulbs for creamy golden bokeh
    bulb_mat = bpy.data.materials.new("Mat_WarmPracticalBulb")
    bulb_mat.use_nodes = True
    bb = bulb_mat.node_tree.nodes["Principled BSDF"]
    set_bsdf(bb, "Base Color", (1.0, 0.78, 0.42, 1.0))
    set_bsdf(bb, "Emission Color", (1.0, 0.64, 0.26, 1.0))
    set_bsdf(bb, "Emission Strength", 12.0)

    lamp_blend = _resolve_blend(cc0_dir, uncomp_dir, "hanging_industrial_lamp")
    used_assets.append("hanging_industrial_lamp")
    lamp_spots = [(-0.26, 1.24, 0.56), (0.34, 1.32, 0.62), (0.04, 1.38, 0.82)]
    for idx, (lx, ly, lz) in enumerate(lamp_spots):
        append_and_place(lamp_blend, None, (lx, ly), lz - 0.04, scale=0.72, rot_z=idx * 0.8)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.025, location=(lx, ly, lz))
        b = bpy.context.object
        b.name = f"Practical_Bulb_{idx}"
        b.data.materials.append(bulb_mat)
        pl = bpy.data.lights.new(f"Practical_Pt_{idx}", "POINT")
        pl.energy = 7.0
        pl.color = (1.0, 0.62, 0.24)
        pl.shadow_soft_size = 0.08
        po = bpy.data.objects.new(f"Practical_Pt_{idx}", pl)
        po.location = (lx, ly - 0.06, lz - 0.04)
        bpy.context.collection.objects.link(po)

    # Clean missing auxiliary maps (labels/emissive/alpha) so zero magenta or broken paths exist
    blank_paper_palettes = {
        "ftero_vinea_01": (0.47, 0.44, 0.39, 1.0),
        "ftero_vinea_02": (0.09, 0.08, 0.07, 1.0),
        "intertwine": (0.42, 0.38, 0.31, 1.0),
        "clearwater": (0.49, 0.47, 0.43, 1.0),
    }
    cleaned_nodes = []
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        nt = mat.node_tree
        ml = mat.name.lower()
        # Replace third-party wine label materials with clean unbranded matte paper bands
        matched_pal = next((col for k, col in blank_paper_palettes.items() if k in ml), None)
        if matched_pal is not None:
            nt.nodes.clear()
            out_n = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            set_bsdf(bsdf, "Base Color", matched_pal)
            set_bsdf(bsdf, "Roughness", 0.82)
            set_bsdf(bsdf, "Specular IOR Level", 0.25)
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 320.0
            noise.inputs["Detail"].default_value = 6.0
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.08
            bump.inputs["Distance"].default_value = 0.001
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
            nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])
            cleaned_nodes.append(f"unbrand:{mat.name}")
            continue

        # Remove individual missing auxiliary TEX_IMAGE links (emissive, alpha, glass_nor_gl)
        for n in list(nt.nodes):
            if n.type == "TEX_IMAGE" and n.image is not None:
                fp_low = (n.image.filepath or n.image.name).lower()
                if any(tok in fp_low for tok in ("_emissive", "_alpha", "glass_nor_gl", "paper_nor_gl")):
                    for out_sock in n.outputs:
                        for lnk in list(out_sock.links):
                            if lnk.to_socket.name == "Emission Color" and lnk.to_node.type == "BSDF_PRINCIPLED":
                                set_bsdf(lnk.to_node, "Emission Strength", 0.0)
                            if lnk.to_node.type == "NORMAL_MAP":
                                lnk.to_node.inputs["Strength"].default_value = 0.0
                            nt.links.remove(lnk)
                    nt.nodes.remove(n)
                    cleaned_nodes.append(f"unlink:{mat.name}:{os.path.basename(fp_low)}")

    # Relink ALL appended Poly Haven PBR textures cleanly (matches .exr -> .jpg etc.)
    relinked = pk.relink_missing_textures([str(cc0_dir)])
    # Remove any orphaned/unlinked image datablocks whose files do not exist (e.g., author HDRIs)
    removed_orphans = []
    for img in list(bpy.data.images):
        if img.source != "FILE" or img.packed_file:
            continue
        p = bpy.path.abspath(img.filepath) if img.filepath else ""
        if not (p and os.path.exists(p)) and img.users == 0:
            removed_orphans.append(img.name)
            bpy.data.images.remove(img)
    print(f"[CC0_RELINK] relinked={relinked} cleaned={len(cleaned_nodes)} orphans_removed={len(removed_orphans)}", flush=True)
    if cleaned_nodes:
        print(f"[TEX_CLEANUP] {cleaned_nodes[:12]}", flush=True)
    if removed_orphans:
        print(f"[TEX_ORPHANS] {removed_orphans[:12]}", flush=True)


# ---------------------------------------------------------------------------
# Lighting, Camera, Cycles & Framing Measurement
# ---------------------------------------------------------------------------

def setup_lighting_and_world(args, cc0_dir: Path, used_assets: list):
    hdri_path = cc0_dir / "comfy_cafe_2k.hdr"
    if hdri_path.exists():
        pk.hdri_world(str(hdri_path), strength=args.hdri_strength, rotation_z=args.hdri_rot)
        used_assets.append("comfy_cafe_2k.hdr")
    else:
        print("[WARN] comfy_cafe_2k.hdr missing!", flush=True)

    target = (0.0, 0.0, 0.085)

    def mk_area(name, loc, energy, sx, sy, color, tgt, spread_deg=85.0, shape="RECTANGLE", cam_vis=False, glossy_vis=True):
        li = bpy.data.lights.new(name, "AREA")
        li.energy = energy
        li.shape = shape
        li.size = sx
        li.size_y = sy
        li.color = color
        if hasattr(li, "spread"):
            li.spread = math.radians(spread_deg)
        ob = bpy.data.objects.new(name, li)
        ob.location = loc
        bpy.context.collection.objects.link(ob)
        look_at(ob, tgt)
        ob.visible_camera = cam_vis
        ob.visible_glossy = glossy_vis
        return ob

    # Warm cafe-window tall strip key (camera-left) for smooth curved glass highlight
    mk_area("Key_Softbox_L", (-0.84, -0.22, 0.44), args.key_energy, 0.30, 0.92, (1.0, 0.89, 0.74), target, spread_deg=62.0, shape="RECTANGLE")
    # Tall crisp strip rim (back-right) to carve glass contour, gold handle & brushed steel jigger
    mk_area("Strip_Rim_R", (0.62, 0.36, 0.32), args.rim_energy, 0.09, 0.82, (1.0, 0.93, 0.82), (0.02, 0.0, 0.14), spread_deg=48.0)
    # Dedicated warm backlit steam + translucent crimson puree light (no glossy counter/glass stripe)
    mk_area("Backlit_Steam_Puree", (-0.18, 0.54, 0.28), args.steam_backlight, 0.24, 0.38, (1.0, 0.86, 0.68), (-0.01, 0.0, 0.175), spread_deg=36.0, glossy_vis=False)
    # Gentle cool fill card right (keep moody shadows rich, no extra glare)
    mk_area("Fill_Soft_R", (0.72, -0.52, 0.28), args.fill_energy, 0.72, 0.75, (0.94, 0.94, 1.0), target, spread_deg=95.0, glossy_vis=False)
    # Subtle soft top sheen for jigger rim & crystal facets (no square sticker reflection in glass)
    mk_area("Top_Soft_Key", (0.05, -0.22, 0.92), 1.2, 0.40, 0.40, (1.0, 0.94, 0.86), (0.02, 0.0, 0.22), spread_deg=55.0, glossy_vis=False)

    # Warm amber wall graze spot for moody cafe back-wall depth
    sp = bpy.data.lights.new("Cafe_Wall_Graze", "SPOT")
    sp.energy = 32.0
    sp.color = (1.0, 0.56, 0.20)
    sp.spot_size = math.radians(75.0)
    sp.spot_blend = 0.78
    sp.shadow_soft_size = 0.28
    spo = bpy.data.objects.new("Cafe_Wall_Graze", sp)
    spo.location = (0.0, 0.72, 0.90)
    bpy.context.collection.objects.link(spo)
    look_at(spo, (0.0, 1.58, 0.45))

    # Negative fill cards (carve clean dark edges into borosilicate glass & brushed steel)
    neg_mat = bpy.data.materials.new("Mat_NegFill")
    neg_mat.use_nodes = True
    set_bsdf(neg_mat.node_tree.nodes["Principled BSDF"], "Base Color", (0.008, 0.008, 0.008, 1.0))
    set_bsdf(neg_mat.node_tree.nodes["Principled BSDF"], "Roughness", 0.95)
    for name, loc, sz in (("NegFill_L", (-0.42, 0.12, 0.24), (0.34, 0.65)), ("NegFill_R", (0.44, -0.05, 0.24), (0.30, 0.65))):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc)
        card = bpy.context.object
        card.name = name
        card.scale = (sz[0], sz[1], 1.0)
        card.data.materials.append(neg_mat)
        look_at(card, target)
        card.visible_camera = False
        card.visible_diffuse = False


def measure_ndc_coverage(cam, objs):
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    us, vs = [], []
    for ob in objs:
        if ob is None or ob.type != "MESH":
            continue
        for c in ob.bound_box:
            p = ob.matrix_world @ Vector(c)
            uv = world_to_camera_view(sc, cam, p)
            us.append(uv.x)
            vs.append(uv.y)
    if not us:
        return {}
    return {
        "u_min": round(min(us), 3),
        "u_max": round(max(us), 3),
        "v_min": round(min(vs), 3),
        "v_max": round(max(vs), 3),
        "width_pct": round((max(us) - min(us)) * 100.0, 1),
        "height_pct": round((max(vs) - min(vs)) * 100.0, 1),
    }


def configure_cycles(args):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    res_x, res_y = (int(v) for v in args.res.lower().split("x"))
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"

    sc.cycles.samples = args.samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = args.adaptive
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    try:
        sc.cycles.denoising_prefilter = "ACCURATE"
    except Exception:
        pass
    sc.cycles.max_bounces = 14
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 8
    sc.cycles.transmission_bounces = 14
    sc.cycles.transparent_max_bounces = 20
    sc.cycles.volume_bounces = 4
    sc.cycles.caustics_reflective = True
    sc.cycles.caustics_refractive = True
    sc.cycles.sample_clamp_indirect = 8.0
    try:
        sc.cycles.use_fast_gi = False
    except Exception:
        pass

    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = args.look
    except Exception:
        pass
    sc.view_settings.exposure = args.exposure
    sc.view_settings.gamma = 1.0

    # GPU activation
    backend = "CPU"
    devices = ["CPU"]
    if not args.cpu_only:
        cprefs = bpy.context.preferences.addons["cycles"].preferences
        for try_type in ("OPTIX", "CUDA"):
            try:
                cprefs.compute_device_type = try_type
                cprefs.get_devices()
                gpus = [d for d in cprefs.devices if d.type == try_type]
                if gpus:
                    for d in cprefs.devices:
                        d.use = (d.type == try_type)
                    sc.cycles.device = "GPU"
                    backend = try_type
                    devices = [d.name for d in gpus]
                    break
            except Exception:
                continue
        if backend == "CPU":
            sc.cycles.device = "CPU"
    else:
        sc.cycles.device = "CPU"
    print(f"[CYCLES] backend={backend} devices={devices} samples={args.samples} res={res_x}x{res_y} look={sc.view_settings.look} exp={args.exposure}", flush=True)
    return backend, devices


def build_scene(args):
    rng = random.Random(20261231)
    cc0_dir = Path(args.cc0_dir).resolve()
    tex_dir = Path(args.tex_dir).resolve()
    used_assets = []

    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Append cleaned teapot v2 collection
    with bpy.data.libraries.load(str(Path(args.teapot_blend).resolve()), link=False) as (src, dst):
        dst.collections = [c for c in src.collections if "Kamolon_Teapot_v2" in c]
    tp_col = dst.collections[0]
    bpy.context.scene.collection.children.link(tp_col)

    body = bpy.data.objects["Teapot_Body"]
    spout = bpy.data.objects.get("Teapot_Spout_Glass")
    handle = bpy.data.objects["Teapot_Handle"]
    lid_root = bpy.data.objects["Teapot_Lid_Root"]
    lid_gold = bpy.data.objects["Teapot_Lid_Gold"]
    lid_crystal = bpy.data.objects["Teapot_Lid_Crystal"]

    # Assign photoreal kit-calibrated materials
    glass_mat = make_borosilicate_glass()
    gold_mat = make_brushed_gold()
    crystal_mat = make_cut_crystal()
    puree_mat = make_strawberry_puree(hue_shift=args.puree_hue_shift)

    body.data.materials.clear(); body.data.materials.append(glass_mat)
    if spout:
        spout.data.materials.clear(); spout.data.materials.append(glass_mat)
        spout.cycles.is_caustics_caster = True
        spout.cycles.is_caustics_receiver = True
    handle.data.materials.clear(); handle.data.materials.append(gold_mat)
    lid_gold.data.materials.clear(); lid_gold.data.materials.append(gold_mat)
    lid_crystal.data.materials.clear(); lid_crystal.data.materials.append(crystal_mat)

    body.cycles.is_caustics_caster = True
    body.cycles.is_caustics_receiver = True
    lid_crystal.cycles.is_caustics_caster = True

    # Center circular belly on XY before parenting & rotating around Z
    bpy.context.view_layer.update()
    belly_pts = [body.matrix_world @ v.co for v in body.data.vertices if 0.020 <= (body.matrix_world @ v.co).z <= 0.055 and abs((body.matrix_world @ v.co).y) > 0.025]
    cx_w = 0.5 * (min(p.x for p in belly_pts) + max(p.x for p in belly_pts))
    cy_w = 0.5 * (min(p.y for p in belly_pts) + max(p.y for p in belly_pts))
    print(f"[TEAPOT_CENTER] shift=({-cx_w:.4f}, {-cy_w:.4f}, 0.0)", flush=True)
    for part in (body, spout, handle):
        if part is not None:
            part.location.x -= cx_w
            part.location.y -= cy_w
    bpy.context.view_layer.update()

    # Rotate teapot subtly (spout toward camera-left, handle toward right)
    tp_root = bpy.data.objects.new("Teapot_Hero_Root", None)
    bpy.context.collection.objects.link(tp_root)
    tp_root.rotation_euler = (0.0, 0.0, math.radians(args.teapot_rot_z))
    body.parent = tp_root
    if spout:
        spout.parent = tp_root
    handle.parent = tp_root
    bpy.context.view_layer.update()

    # Seat lid assembly flat on front-right dark wood bar counter inside frame (u_max <= 0.96)
    lid_root.parent = None
    lid_root.location = (0.086, -0.088, 0.0)
    lid_root.rotation_euler = (0.0, 0.0, math.radians(24.0))
    bpy.context.view_layer.update()
    lo_lid, _ = world_bbox([lid_gold, lid_crystal])
    lid_root.location.z -= lo_lid.z
    bpy.context.view_layer.update()

    # Measure true solidified inner/outer glass cavity for liquid, fruit containment & FLIP
    r_inner_at, r_outer_at = extract_inner_radius_profile(body)
    hit_w = Vector((0.0, -0.004, 0.035))
    tea_liq = build_tea_liquid(r_inner_at, r_outer_at, z_level=0.034, hit_xy=(hit_w.x, hit_w.y))
    add_earl_grey_leaves(r_inner_at, rng)
    _items, rb_audit = place_and_settle_ingredients(body, r_inner_at, tex_dir, rng)
    add_condensation_droplets(body, rng, count=220)

    # Jigger + puree pool + continuous puree pour
    jigger_root, lip_w, _lip_dir = build_jigger_and_puree_pool(puree_mat)
    jigger_upper = bpy.data.objects["Jigger_Upper"]
    jigger_lower = bpy.data.objects["Jigger_Lower"]

    flip_audit = {}
    if args.stream_mode == "flip":
        stream_obj, flip_audit = bake_flip_puree_stream(
            lip_w, hit_w, r_inner_at, puree_mat,
            cache_dir=args.flip_cache, flip_res=args.flip_res, target_frame=args.flip_frame,
        )
    else:
        stream_obj = build_sculpted_puree_stream(lip_w, hit_w, puree_mat, rng, radius_mult=args.puree_radius_mult)

    build_backlit_steam_volume(density_mult=args.steam_density)
    uncomp_dir = Path(args.cc0_uncomp_dir).resolve()
    build_cc0_cafe_set(cc0_dir, uncomp_dir, used_assets)
    setup_lighting_and_world(args, cc0_dir, used_assets)

    # Hero product camera
    cam_d = bpy.data.cameras.new("HeroCam")
    cam = bpy.data.objects.new("HeroCam", cam_d)
    bpy.context.collection.objects.link(cam)
    cam.location = (args.cam_x, args.cam_y, args.cam_z)
    cam_d.lens = args.lens
    cam_d.clip_start = 0.01
    cam_d.clip_end = 25.0
    look_at(cam, (args.tgt_x, args.tgt_y, args.tgt_z))
    cam_d.dof.use_dof = True
    cam_d.dof.aperture_fstop = args.fstop
    # Focus right on front third of teapot glass / puree stream
    cam_d.dof.focus_distance = (Vector((0.0, -0.025, 0.088)) - cam.location).length
    bpy.context.scene.camera = cam
    bpy.context.view_layer.update()

    missing = check_missing_textures()
    print(f"[TEX_AUDIT] missing={len(missing)} {missing[:10]}", flush=True)
    res_x, res_y = (int(v) for v in args.res.lower().split("x"))
    bpy.context.scene.render.resolution_x = res_x
    bpy.context.scene.render.resolution_y = res_y
    bpy.context.scene.render.resolution_percentage = 100
    cov_objs = [o for o in (body, spout, handle, jigger_upper, jigger_lower, stream_obj, lid_gold, lid_crystal) if o is not None]
    cov = measure_ndc_coverage(cam, cov_objs)
    print(f"[FRAMING] {cov}", flush=True)
    return {
        "used_cc0_assets": sorted(set(used_assets)),
        "missing_textures": len(missing),
        "rb_audit": rb_audit,
        "flip_audit": flip_audit,
        "framing": cov,
        "stream_mode": args.stream_mode,
    }


def main():
    args = parse_args()
    t0 = time.time()
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)

    audit = {}
    if args.mode == "render_from_blend":
        assert args.blend_in and os.path.exists(args.blend_in), f"Missing --blend-in {args.blend_in}"
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.blend_in))
        sc = bpy.context.scene
        if args.stream_mode == "flip":
            sc.frame_set(args.flip_frame)
        # Allow fast lighting/exposure/material tuning on reopened baked blend
        cam = sc.camera
        cam.location = (args.cam_x, args.cam_y, args.cam_z)
        cam.data.lens = args.lens
        cam.data.dof.aperture_fstop = args.fstop
        look_at(cam, (args.tgt_x, args.tgt_y, args.tgt_z))
        for nm, en in (("Key_Softbox_L", args.key_energy), ("Strip_Rim_R", args.rim_energy), ("Backlit_Steam_Puree", args.steam_backlight), ("Fill_Soft_R", args.fill_energy)):
            lo = bpy.data.objects.get(nm)
            if lo and lo.data:
                lo.data.energy = en
        if sc.world and sc.world.use_nodes:
            bg = sc.world.node_tree.nodes.get("Background")
            if bg:
                bg.inputs["Strength"].default_value = args.hdri_strength
        audit["reopened"] = args.blend_in
    else:
        audit = build_scene(args)
        assert audit["missing_textures"] == 0, f"Missing CC0 textures found: {audit['missing_textures']}"
        Path(args.blend_out).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.blend_out))
        print(f"[SAVED_BLEND] {args.blend_out}", flush=True)

    backend, devices = configure_cycles(args)
    sc = bpy.context.scene
    if args.stream_mode == "flip":
        sc.frame_set(args.flip_frame)
    sc.render.filepath = os.path.abspath(args.out)
    t_r = time.time()
    bpy.ops.render.render(write_still=True)
    r_sec = round(time.time() - t_r, 2)
    f_bytes = os.path.getsize(args.out) if os.path.exists(args.out) else 0
    audit.update({
        "out": args.out,
        "bytes": f_bytes,
        "gpu_backend": backend,
        "gpu_devices": devices,
        "samples": args.samples,
        "adaptive": args.adaptive,
        "res": args.res,
        "exposure": args.exposure,
        "look": sc.view_settings.look,
        "render_sec": r_sec,
        "total_sec": round(time.time() - t0, 2),
    })
    print(f"[HERO_DONE] {json.dumps(audit)}", flush=True)
    if args.metrics_out:
        Path(args.metrics_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.metrics_out).write_text(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
