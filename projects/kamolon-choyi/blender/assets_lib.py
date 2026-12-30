"""Photorealistic Blender 4.3 asset library & Cycles studio setup for Kamolon Choyi.

Hero teapot matches projects/kamolon-choyi/referans-caydanlik.jpg:
- Squat double-walled borosilicate glass body with wide neck
- Straight angled tubular glass spout with coiled steel spring strainer inside
- Graceful curved champagne-gold ribbon handle
- Mirror-polished flat gold lid + inner sealing collar + stepped pedestal + faceted crystal knob
- Recipe ingredients ONLY (no apple): orange half-slices, fresh mint, dark Earl Grey leaves,
  glowing amber tea.
"""
from __future__ import annotations

import math
import os
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

TEX_DIR = Path("/tmp/kamolon_render/textures")


# ---------------------------------------------------------------------------
# Color & Node Helpers (Blender 4.3 safe)
# ---------------------------------------------------------------------------

def srgb(hex_str: str) -> tuple[float, float, float]:
    h = hex_str.lstrip("#")
    vals = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in vals)


def set_input(node, names, val):
    if isinstance(names, str):
        names = (names,)
    for name in names:
        if name in node.inputs:
            node.inputs[name].default_value = val
            return node.inputs[name]
    return None


def get_input(node, names):
    if isinstance(names, str):
        names = (names,)
    for name in names:
        if name in node.inputs:
            return node.inputs[name]
    return None


def load_image(path: Path, colorspace: str = "sRGB"):
    name = path.name
    if name in bpy.data.images:
        img = bpy.data.images[name]
    else:
        img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def get_or_make_col(name: str):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col=None):
    col = col or bpy.context.scene.collection
    if obj.name not in col.objects:
        col.objects.link(obj)
    return obj


def shade_smooth(obj):
    if obj.type != "MESH" or not obj.data.polygons:
        return
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.update()


def shade_flat(obj):
    if obj.type != "MESH" or not obj.data.polygons:
        return
    obj.data.polygons.foreach_set("use_smooth", [False] * len(obj.data.polygons))
    obj.data.update()


def recalc_normals(bm: bmesh.types.BMesh):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def make_empty(name: str, loc=(0, 0, 0), col=None):
    obj = bpy.data.objects.new(name, None)
    obj.location = loc
    return link_obj(obj, col)


def aim_at(obj, target, track_axis="TRACK_NEGATIVE_Z", up_axis="UP_Y"):
    if not isinstance(target, bpy.types.Object):
        target = make_empty(f"_tgt_{obj.name}", target)
    c = obj.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis = track_axis
    c.up_axis = up_axis
    return c


def key_bezier(obj, data_path: str, frame: int, interpolation="BEZIER"):
    obj.keyframe_insert(data_path=data_path, frame=frame)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if fc.data_path == data_path:
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - frame) < 0.01:
                        kp.interpolation = interpolation
                        kp.handle_left_type = "AUTO_CLAMPED"
                        kp.handle_right_type = "AUTO_CLAMPED"


def set_all_bezier(obj):
    if not (obj.animation_data and obj.animation_data.action):
        return
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            if kp.interpolation == "LINEAR":
                continue
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"


def set_visibility_keys(obj, visible_ranges: list[tuple[int, int]]):
    """Hide/show an object outside specified inclusive frame ranges."""
    all_pts = sorted({p for a, b in visible_ranges for p in (a - 1, a, b, b + 1)})
    for f in all_pts:
        vis = any(a <= f <= b for a, b in visible_ranges)
        obj.hide_render = not vis
        obj.hide_viewport = not vis
        obj.keyframe_insert(data_path="hide_render", frame=f)
        obj.keyframe_insert(data_path="hide_viewport", frame=f)


# ---------------------------------------------------------------------------
# Cycles Render Setup
# ---------------------------------------------------------------------------

def hide_hierarchy(obj, hidden: bool = True):
    obj.hide_render = hidden
    obj.hide_viewport = hidden
    for ch in obj.children_recursive:
        ch.hide_render = hidden
        ch.hide_viewport = hidden


def reset_scene(fps: int = 30, res_x: int = 1080, res_y: int = 1920, rgba: bool = False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = fps
    s.render.resolution_x = res_x
    s.render.resolution_y = res_y
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA" if rgba else "RGB"
    s.render.image_settings.color_depth = "8"
    s.render.use_file_extension = True
    return s


def setup_cycles(samples: int = 36, adaptive_threshold: float = 0.04, transparent: bool = False):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = adaptive_threshold
    s.cycles.adaptive_min_samples = max(8, samples // 3)
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    if hasattr(s.cycles, "denoising_prefilter"):
        s.cycles.denoising_prefilter = "ACCURATE"

    s.cycles.max_bounces = 6
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 3
    s.cycles.transmission_bounces = 6
    s.cycles.transparent_max_bounces = 16
    s.cycles.volume_bounces = 0
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_direct = 10.0
    s.cycles.sample_clamp_indirect = 4.0
    s.cycles.blur_glossy = 0.35

    s.render.film_transparent = transparent
    if hasattr(s.cycles, "film_transparent_glass"):
        s.cycles.film_transparent_glass = transparent
    if hasattr(s.cycles, "film_transparent_roughness"):
        s.cycles.film_transparent_roughness = 0.08
    if transparent:
        s.render.image_settings.color_mode = "RGBA"

    s.render.use_persistent_data = True
    s.cycles.threads_mode = "AUTO"

    # AgX color management (Blender 4.3)
    vt = s.view_settings
    transforms = {v.identifier for v in vt.bl_rna.properties["view_transform"].enum_items}
    vt.view_transform = "AgX" if "AgX" in transforms else "Filmic"
    looks = {v.identifier for v in vt.bl_rna.properties["look"].enum_items}
    for cand in ("AgX - Medium High Contrast", "Medium High Contrast", "None"):
        if cand in looks:
            vt.look = cand
            break
    vt.exposure = -0.10
    vt.gamma = 1.0


# ---------------------------------------------------------------------------
# Materials (Photorealistic PBR + Shadow-Ray Glass/Liquid Trick)
# ---------------------------------------------------------------------------

def mat_borosilicate_glass(name="Mat_BorosilicateGlass", roughness=0.012, tint=(0.975, 0.985, 0.970), steamed=False):
    key = f"{name}_Steamed" if steamed else name
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (*tint, 1.0)
    glass.inputs["Roughness"].default_value = roughness
    glass.inputs["IOR"].default_value = 1.47

    if steamed:
        # Procedural upper-wall micro-condensation & frost (fast, zero extra geometry!)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value = 0.052
        ramp.inputs["From Max"].default_value = 0.118
        ramp.inputs["To Min"].default_value = 0.0
        ramp.inputs["To Max"].default_value = 1.0

        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = 260.0
        vor.inputs["Randomness"].default_value = 0.90

        drop_mask = nt.nodes.new("ShaderNodeMapRange")
        drop_mask.inputs["From Min"].default_value = 0.10
        drop_mask.inputs["From Max"].default_value = 0.34
        drop_mask.inputs["To Min"].default_value = 1.0
        drop_mask.inputs["To Max"].default_value = 0.0

        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = 32.0
        ns.inputs["Detail"].default_value = 4.0

        frost_mul = nt.nodes.new("ShaderNodeMath")
        frost_mul.operation = "MULTIPLY"
        rough_map = nt.nodes.new("ShaderNodeMapRange")
        rough_map.inputs["From Min"].default_value = 0.0
        rough_map.inputs["From Max"].default_value = 1.0
        rough_map.inputs["To Min"].default_value = roughness
        rough_map.inputs["To Max"].default_value = 0.14

        bump_mul = nt.nodes.new("ShaderNodeMath")
        bump_mul.operation = "MULTIPLY"
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.28
        bump.inputs["Distance"].default_value = 0.0012

        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], ramp.inputs["Value"])
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], drop_mask.inputs["Value"])
        nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
        nt.links.new(ramp.outputs["Result"], frost_mul.inputs[0])
        nt.links.new(ns.outputs["Fac"], frost_mul.inputs[1])
        nt.links.new(frost_mul.outputs["Value"], rough_map.inputs["Value"])
        nt.links.new(rough_map.outputs["Result"], glass.inputs["Roughness"])
        nt.links.new(ramp.outputs["Result"], bump_mul.inputs[0])
        nt.links.new(drop_mask.outputs["Result"], bump_mul.inputs[1])
        nt.links.new(bump_mul.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], glass.inputs["Normal"])

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.985, 0.98, 0.96, 1.0)

    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mat_crystal_knob(name="Mat_CrystalKnob"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    glass = nt.nodes.new("ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (1.0, 0.995, 0.98, 1.0)
    glass.inputs["Roughness"].default_value = 0.004
    glass.inputs["IOR"].default_value = 1.62
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (0.99, 0.99, 0.99, 1.0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(glass.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mat_gold(name="Mat_ChampagneGold", hex_col="#EAC772", roughness=0.08):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb(hex_col), 1.0))
    set_input(bsdf, "Metallic", 1.0)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.06)

    # Subtle micro-polish variation
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 120.0
    ns.inputs["Detail"].default_value = 4.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = max(0.03, roughness - 0.025)
    mr.inputs["To Max"].default_value = roughness + 0.04
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    return m


def mat_steel(name="Mat_BrushedSteel", hex_col="#D8DCE0", roughness=0.18):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb(hex_col), 1.0))
    set_input(bsdf, "Metallic", 1.0)
    set_input(bsdf, "Roughness", roughness)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 45.0)
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 28.0
    ns.inputs["Detail"].default_value = 6.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = max(0.05, roughness - 0.07)
    mr.inputs["To Max"].default_value = roughness + 0.09
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    return m


def mat_silicone_seal(name="Mat_SiliconeSeal"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (0.94, 0.93, 0.90, 1.0))
    set_input(bsdf, "Roughness", 0.35)
    set_input(bsdf, ("Transmission Weight", "Transmission"), 0.55)
    set_input(bsdf, "IOR", 1.41)
    return m


def mat_liquid_amber(
    name="Mat_AmberTea",
    surf_hex="#FFEAD0",
    vol_hex="#DE580B",
    shadow_hex="#F28C22",
    density=16.5,
    roughness=0.015,
    ior=1.333,
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.name = "LiquidBSDF"
    set_input(bsdf, "Base Color", (*srgb(surf_hex), 1.0))
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "IOR", ior)
    set_input(bsdf, ("Transmission Weight", "Transmission"), 1.0)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.4)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.01)

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.name = "ShadowTrans"
    trans.inputs["Color"].default_value = (*srgb(shadow_hex), 1.0)

    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.name = "LiquidVol"
    vol.inputs["Color"].default_value = (*srgb(vol_hex), 1.0)
    vol.inputs["Density"].default_value = density
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m


def mat_pour_liquid(name, color_hex, roughness=0.04, transmission=0.82, ior=1.36, density=18.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")

    lin = srgb(color_hex)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    set_input(bsdf, "Base Color", (*lin, 1.0))
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "IOR", ior)
    set_input(bsdf, ("Transmission Weight", "Transmission"), transmission)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.85)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.02)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.25 if transmission < 0.5 else 0.0)

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (*[min(1.0, c * 1.15) for c in lin], 1.0)

    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    if transmission > 0.35:
        vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
        vol.inputs["Color"].default_value = (*lin, 1.0)
        vol.inputs["Density"].default_value = density
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return m


def mat_orange_flesh(name="Mat_OrangeFlesh"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "IOR", 1.38)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.85)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.09)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.45)
    set_input(bsdf, "Subsurface Scale", 0.008)
    set_input(bsdf, "Roughness", 0.16)

    albedo_p = TEX_DIR / "orange_flesh_albedo.png"
    bump_p = TEX_DIR / "orange_flesh_bump.png"
    rough_p = TEX_DIR / "orange_flesh_rough.png"
    if albedo_p.exists():
        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = load_image(albedo_p, "sRGB")
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        set_input(bsdf, "Base Color", (*srgb("#F5871E"), 1.0))

    if rough_p.exists():
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = load_image(rough_p, "Non-Color")
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    if bump_p.exists():
        tex_b = nt.nodes.new("ShaderNodeTexImage")
        tex_b.image = load_image(bump_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.25
        bp.inputs["Distance"].default_value = 0.0018
        nt.links.new(tex_b.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_orange_peel(name="Mat_OrangePeel"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Roughness", 0.34)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.45)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.18)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.22)
    set_input(bsdf, "Subsurface Scale", 0.004)

    albedo_p = TEX_DIR / "orange_peel_albedo.png"
    bump_p = TEX_DIR / "orange_peel_bump.png"
    if albedo_p.exists():
        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = load_image(albedo_p, "sRGB")
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        set_input(bsdf, "Base Color", (*srgb("#EA6A0E"), 1.0))

    if bump_p.exists():
        tex_b = nt.nodes.new("ShaderNodeTexImage")
        tex_b.image = load_image(bump_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.32
        bp.inputs["Distance"].default_value = 0.0012
        nt.links.new(tex_b.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_mint_leaf(name="Mat_MintLeaf"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Roughness", 0.32)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.38)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.15)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.35)
    set_input(bsdf, "Subsurface Scale", 0.005)
    set_input(bsdf, ("Specular IOR Level", "Specular"), 0.55)

    albedo_p = TEX_DIR / "mint_leaf_albedo.png"
    bump_p = TEX_DIR / "mint_leaf_bump.png"
    if albedo_p.exists():
        tex_a = nt.nodes.new("ShaderNodeTexImage")
        tex_a.image = load_image(albedo_p, "sRGB")
        nt.links.new(tex_a.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        set_input(bsdf, "Base Color", (*srgb("#227038"), 1.0))

    if bump_p.exists():
        tex_b = nt.nodes.new("ShaderNodeTexImage")
        tex_b.image = load_image(bump_p, "Non-Color")
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.35
        bp.inputs["Distance"].default_value = 0.0014
        nt.links.new(tex_b.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def mat_walnut(name="Mat_WalnutWood"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Roughness", 0.32)
    set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.35)
    set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.22)
    wp = TEX_DIR / "walnut_wood.png"
    if wp.exists():
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = load_image(wp, "sRGB")
        nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.14
        bp.inputs["Distance"].default_value = 0.001
        nt.links.new(tx.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        set_input(bsdf, "Base Color", (*srgb("#3C2112"), 1.0))
    return m


def mat_earl_grey(name="Mat_EarlGreyLeaf", bergamot=False):
    key = name + ("_Berg" if bergamot else "")
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    if bergamot:
        set_input(bsdf, "Base Color", (*srgb("#2C4F8C"), 1.0))
        set_input(bsdf, "Roughness", 0.55)
    else:
        set_input(bsdf, "Base Color", (*srgb("#211610"), 1.0))
        set_input(bsdf, "Roughness", 0.42)
        set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.25)
    return m


def mat_rubber(name="Mat_MatteRubber"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb("#181616"), 1.0))
    set_input(bsdf, "Roughness", 0.72)
    return m


def mat_wax(name="Mat_CandleWax"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb("#FFF4DF"), 1.0))
    set_input(bsdf, "Roughness", 0.35)
    set_input(bsdf, ("Subsurface Weight", "Subsurface"), 0.75)
    set_input(bsdf, "Subsurface Scale", 0.015)
    return m


def mat_flame(name="Mat_CandleFlame"):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.08
    ramp.color_ramp.elements[0].color = (*srgb("#FFF6D0"), 1.0)
    e1 = ramp.color_ramp.elements.new(0.42)
    e1.color = (*srgb("#FFA62B"), 1.0)
    ramp.color_ramp.elements[1].position = 0.90
    ramp.color_ramp.elements[1].color = (*srgb("#E0450C"), 1.0)

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 28.0
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.95
    mr.inputs["To Min"].default_value = 0.95
    mr.inputs["To Max"].default_value = 0.15

    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(mr.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mat_steam_wisp(name="Mat_SteamWisp", opacity=0.32, warm_hex="#FFF4E2", seed_offset=0.0):
    m = bpy.data.materials.new(f"{name}_{seed_offset:.2f}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "SteamScroll"
    mp.inputs["Location"].default_value = (seed_offset, 0.0, 0.0)
    mp.inputs["Scale"].default_value = (1.6, 1.0, 2.2)

    # Soft radial horizontal falloff & vertical fade via UV
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    # U centered around 0.5 -> Gaussian-like fade
    sub_u = nt.nodes.new("ShaderNodeMath")
    sub_u.operation = "SUBTRACT"
    sub_u.inputs[1].default_value = 0.5
    abs_u = nt.nodes.new("ShaderNodeMath")
    abs_u.operation = "ABSOLUTE"
    fade_u = nt.nodes.new("ShaderNodeMapRange")
    fade_u.inputs["From Min"].default_value = 0.05
    fade_u.inputs["From Max"].default_value = 0.48
    fade_u.inputs["To Min"].default_value = 1.0
    fade_u.inputs["To Max"].default_value = 0.0

    # Vertical fade in/out
    ramp_v = nt.nodes.new("ShaderNodeValToRGB")
    ramp_v.color_ramp.elements[0].position = 0.02
    ramp_v.color_ramp.elements[0].color = (0, 0, 0, 1)
    ev1 = ramp_v.color_ramp.elements.new(0.22)
    ev1.color = (1, 1, 1, 1)
    ev2 = ramp_v.color_ramp.elements.new(0.55)
    ev2.color = (0.75, 0.75, 0.75, 1)
    ramp_v.color_ramp.elements[1].position = 0.96
    ramp_v.color_ramp.elements[1].color = (0, 0, 0, 1)

    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 3.8
    ns.inputs["Detail"].default_value = 5.0
    ns.inputs["Roughness"].default_value = 0.58
    ns.inputs["Distortion"].default_value = 0.85

    nr = nt.nodes.new("ShaderNodeMapRange")
    nr.inputs["From Min"].default_value = 0.34
    nr.inputs["From Max"].default_value = 0.78
    nr.inputs["To Min"].default_value = 0.0
    nr.inputs["To Max"].default_value = opacity

    mul1 = nt.nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"

    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*srgb(warm_hex), 1.0)
    em.inputs["Strength"].default_value = 1.65

    # Disable shadows from steam planes
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix_vis = nt.nodes.new("ShaderNodeMixShader")
    mix_sh = nt.nodes.new("ShaderNodeMixShader")

    nt.links.new(tc.outputs["UV"], sep.inputs["Vector"])
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(sep.outputs["X"], sub_u.inputs[0])
    nt.links.new(sub_u.outputs["Value"], abs_u.inputs[0])
    nt.links.new(abs_u.outputs["Value"], fade_u.inputs["Value"])
    nt.links.new(sep.outputs["Y"], ramp_v.inputs["Fac"])
    nt.links.new(ns.outputs["Fac"], nr.inputs["Value"])
    nt.links.new(fade_u.outputs["Result"], mul1.inputs[0])
    nt.links.new(ramp_v.outputs["Color"], mul1.inputs[1])
    nt.links.new(mul1.outputs["Value"], mul2.inputs[0])
    nt.links.new(nr.outputs["Result"], mul2.inputs[1])
    nt.links.new(mul2.outputs["Value"], mix_vis.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix_vis.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_vis.inputs[2])
    nt.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs["Fac"])
    nt.links.new(mix_vis.outputs["Shader"], mix_sh.inputs[1])
    nt.links.new(trans.outputs["BSDF"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])
    return m


def mat_typo_plate(png_path: Path, emission_strength: float = 0.92):
    m = bpy.data.materials.new(f"Mat_{png_path.stem}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = load_image(png_path, "sRGB")
    tex.extension = "CLIP"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = emission_strength
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return m


def mat_cyclorama(name: str, hex_col: str, roughness: float = 0.48, specular: float = 0.42):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    set_input(bsdf, "Base Color", (*srgb(hex_col), 1.0))
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, ("Specular IOR Level", "Specular"), specular)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 35.0
    ns.inputs["Detail"].default_value = 3.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = max(0.25, roughness - 0.08)
    mr.inputs["To Max"].default_value = min(0.85, roughness + 0.08)
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    return m


# ---------------------------------------------------------------------------
# Mesh Builders — Exact Hero Teapot (matches referans-caydanlik.jpg)
# ---------------------------------------------------------------------------

def _revolve_profile(name: str, profile_rz: list[tuple[float, float]], segs: int = 72, cap_bottom=False, cap_top=False):
    bm = bmesh.new()
    rings = []
    for r, z in profile_rz:
        if r <= 1e-6:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            ring = []
            for i in range(segs):
                ang = 2.0 * math.pi * i / segs
                ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            rings.append(ring)

    for a_ring, b_ring in zip(rings[:-1], rings[1:]):
        if len(a_ring) == 1 and len(b_ring) > 1:
            c = a_ring[0]
            for i in range(segs):
                bm.faces.new((c, b_ring[(i + 1) % segs], b_ring[i]))
        elif len(a_ring) > 1 and len(b_ring) == 1:
            c = b_ring[0]
            for i in range(segs):
                bm.faces.new((a_ring[i], a_ring[(i + 1) % segs], c))
        elif len(a_ring) > 1 and len(b_ring) > 1:
            for i in range(segs):
                ni = (i + 1) % segs
                bm.faces.new((a_ring[i], a_ring[ni], b_ring[ni], b_ring[i]))

    if cap_bottom and len(rings[0]) > 1:
        bm.faces.new(list(reversed(rings[0])))
    if cap_top and len(rings[-1]) > 1:
        bm.faces.new(rings[-1])

    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    shade_smooth(obj)
    return obj


def _teapot_outer_pts():
    """Squat bulbous borosilicate silhouette matching referans-caydanlik.jpg (meters)."""
    return [
        (0.000, 0.000),
        (0.046, 0.000),
        (0.062, 0.004),
        (0.075, 0.014),
        (0.084, 0.029),
        (0.088, 0.046),
        (0.087, 0.064),
        (0.082, 0.080),
        (0.072, 0.094),
        (0.061, 0.104),
        (0.0565, 0.111),
        (0.056, 0.123),
        (0.0568, 0.129),
    ]


def teapot_inner_radius_at(z: float) -> float:
    pts = _teapot_outer_pts()
    wall = 0.0030
    if z <= pts[0][1] + wall:
        return 0.042
    for (r0, z0), (r1, z1) in zip(pts[:-1], pts[1:]):
        if z0 <= z <= z1 and z1 > z0:
            t = (z - z0) / (z1 - z0)
            return max(0.01, (r0 + (r1 - r0) * t) - wall)
    return 0.052


def build_teapot(col=None, with_lid=True, steamed=False, liquid_level=0.095, amber_density=16.5):
    col = col or get_or_make_col("Teapot")
    rig = make_empty("TeapotRig", (0, 0, 0), col)
    glass_mat = mat_borosilicate_glass(steamed=steamed)
    gold_mat = mat_gold()
    steel_mat = mat_steel("Mat_SpoutCoilSteel", "#D8DCE2", 0.10)
    crystal_mat = mat_crystal_knob()
    seal_mat = mat_silicone_seal()

    # 1. Double-walled borosilicate glass body (outer + lip + inner back to center)
    outer = _teapot_outer_pts()
    wall = 0.0030
    inner = []
    for r, z in reversed(outer[1:]):
        ir = max(0.0, r - wall) if z > 0.008 else max(0.0, r - wall * 0.8)
        iz = max(0.0035, z)
        inner.append((ir, iz))
    # Smooth rounded lip at top rim
    lip_mid_r = outer[-1][0] - wall * 0.5
    profile = outer + [(lip_mid_r, outer[-1][1] + 0.0012)] + inner + [(0.0, 0.0035)]
    body = _revolve_profile("Teapot_GlassBody", profile, segs=80)
    body.data.materials.append(glass_mat)
    link_obj(body, col).parent = rig

    # 2. Angled tubular glass spout on -X with subtle pouring lip
    spout_len = 0.060
    spout_angle = math.radians(33.0)
    spout_prof = [
        (0.0165, 0.000),
        (0.0156, 0.018),
        (0.0148, 0.042),
        (0.0152, 0.056),
        (0.0162, spout_len),
        (0.0142, spout_len + 0.0015),
        (0.0124, spout_len),
        (0.0124, 0.040),
        (0.0132, 0.016),
        (0.0140, 0.000),
        (0.0165, 0.000),
    ]
    spout = _revolve_profile("Teapot_Spout", spout_prof, segs=48)
    spout.data.materials.append(glass_mat)
    spout.location = (-0.072, 0.0, 0.064)
    spout.rotation_euler = (0.0, -math.pi * 0.5 + spout_angle, 0.0)
    link_obj(spout, col).parent = rig

    # Coiled steel spring strainer tucked inside the spout entrance
    coil_curve = bpy.data.curves.new("SpoutCoilCurve", "CURVE")
    coil_curve.dimensions = "3D"
    coil_curve.bevel_depth = 0.00095
    coil_curve.bevel_resolution = 5
    sp = coil_curve.splines.new("POLY")
    n_pts = 96
    sp.points.add(n_pts - 1)
    for i in range(n_pts):
        t = i / (n_pts - 1)
        ang = t * 6.5 * 2.0 * math.pi
        rr = 0.0118
        sp.points[i].co = (rr * math.cos(ang), rr * math.sin(ang), 0.003 + t * 0.018, 1.0)
    coil_obj = bpy.data.objects.new("Teapot_SpoutStrainer", coil_curve)
    coil_obj.data.materials.append(steel_mat)
    coil_obj.location = spout.location.copy()
    coil_obj.rotation_euler = spout.rotation_euler.copy()
    link_obj(coil_obj, col).parent = rig

    # 3. Graceful champagne-gold curved ribbon handle on +X
    h_curve = bpy.data.curves.new("HandleCurve", "CURVE")
    h_curve.dimensions = "3D"
    h_curve.resolution_u = 28
    h_curve.bevel_depth = 0.0046
    h_curve.bevel_resolution = 8
    h_curve.extrude = 0.0042  # subtle flat ribbon width matching reference!
    bsp = h_curve.splines.new("BEZIER")
    pts_h = [
        ((0.055, 0.0, 0.109), (0.050, 0.0, 0.108), (0.075, 0.0, 0.117)),
        ((0.125, 0.0, 0.106), (0.104, 0.0, 0.118), (0.145, 0.0, 0.088)),
        ((0.142, 0.0, 0.052), (0.150, 0.0, 0.072), (0.130, 0.0, 0.032)),
        ((0.076, 0.0, 0.025), (0.104, 0.0, 0.024), (0.070, 0.0, 0.026)),
    ]
    bsp.bezier_points.add(len(pts_h) - 1)
    for bp, (co, hl, hr) in zip(bsp.bezier_points, pts_h):
        bp.co = co
        bp.handle_left = hl
        bp.handle_right = hr
    handle_obj = bpy.data.objects.new("Teapot_GoldHandle", h_curve)
    handle_obj.data.materials.append(gold_mat)
    link_obj(handle_obj, col).parent = rig

    # Small gold collar mounts where handle joins glass wall
    for cname, loc, rot in [
        ("HandleMount_Top", (0.056, 0.0, 0.109), (0.0, math.radians(82), 0.0)),
        ("HandleMount_Bot", (0.077, 0.0, 0.025), (0.0, math.radians(95), 0.0)),
    ]:
        mount = _revolve_profile(cname, [(0.0085, -0.003), (0.009, 0.002), (0.006, 0.005), (0.0, 0.005)], segs=32, cap_bottom=True)
        mount.data.materials.append(gold_mat)
        mount.location = loc
        mount.rotation_euler = rot
        link_obj(mount, col).parent = rig

    # 4. Removable LidRig (flat polished gold disc + inner seal + stepped pedestal + faceted crystal knob)
    lid_rig = make_empty("LidRig", (0, 0, 0), col)
    lid_rig.parent = rig

    lid_prof = [
        (0.000, 0.129),
        (0.053, 0.129),
        (0.059, 0.1295),
        (0.0608, 0.1325),
        (0.0605, 0.136),
        (0.0585, 0.138),
        (0.014, 0.138),
        (0.011, 0.140),
        (0.009, 0.143),
        (0.0108, 0.146),
        (0.0072, 0.150),
        (0.0068, 0.155),
        (0.0105, 0.1585),
        (0.0112, 0.1615),
        (0.000, 0.1615),
    ]
    lid_obj = _revolve_profile("Teapot_GoldLid", lid_prof, segs=64)
    lid_obj.data.materials.append(gold_mat)
    link_obj(lid_obj, col).parent = lid_rig

    # Inner translucent sealing collar under lid visible through neck
    seal_prof = [
        (0.0505, 0.115),
        (0.0528, 0.116),
        (0.0528, 0.129),
        (0.0495, 0.129),
        (0.0495, 0.115),
    ]
    seal_obj = _revolve_profile("Teapot_LidSeal", seal_prof, segs=56)
    seal_obj.data.materials.append(seal_mat)
    link_obj(seal_obj, col).parent = lid_rig

    # Faceted diamond-cut crystal knob
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0185)
    # Gently squash vertically to match reference crystal globe
    for v in bm.verts:
        v.co.z *= 0.94
        v.co.z += 0.1775
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0004, segments=1, affect="EDGES", clamp_overlap=True)
    recalc_normals(bm)
    knob_mesh = bpy.data.meshes.new("Teapot_CrystalKnob")
    bm.to_mesh(knob_mesh)
    bm.free()
    knob_obj = bpy.data.objects.new("Teapot_CrystalKnob", knob_mesh)
    shade_flat(knob_obj)  # razor-sharp flat crystal facets!
    knob_obj.data.materials.append(crystal_mat)
    link_obj(knob_obj, col).parent = lid_rig

    if not with_lid:
        hide_hierarchy(lid_rig, True)

    # 5. Dynamic Liquid Volume (matches inner teapot cavity snugly with curved meniscus)
    liq_obj = build_teapot_liquid(col, height=liquid_level, density=amber_density)
    liq_obj.parent = rig

    return {"rig": rig, "body": body, "spout": spout, "handle": handle_obj, "lid": lid_rig, "liquid": liq_obj}


def build_teapot_liquid(col, height=0.095, mat=None, density=12.5):
    height = max(0.012, min(0.112, height))
    pts = []
    step_zs = [0.0045 + (height - 0.0045) * i / 18.0 for i in range(19)]
    pts.append((0.0, 0.0045))
    for z in step_zs:
        r = teapot_inner_radius_at(z) - 0.0006
        pts.append((r, z))
    # Subtle raised meniscus lip at the glass wall + flat top surface
    top_r = teapot_inner_radius_at(height) - 0.0006
    pts.append((top_r, height + 0.0020))
    pts.append((top_r * 0.94, height + 0.0002))
    pts.append((0.0, height))
    obj = _revolve_profile("Teapot_Liquid", pts, segs=72)
    obj.data.materials.append(mat or mat_liquid_amber(density=density))
    return link_obj(obj, col)


def build_condensation_droplets(col, count=115, z_min=0.035, z_max=0.115, seed=7):
    """Fine glistening water droplets clinging inside upper glass wall."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(count):
        z = rng.uniform(z_min, z_max)
        ang = rng.uniform(0.0, 2.0 * math.pi)
        # Skip spout/handle exact centers slightly
        r = teapot_inner_radius_at(z) - 0.0012
        sz = rng.uniform(0.0011, 0.0031)
        mat_xform = (
            Matrix.Translation((r * math.cos(ang), r * math.sin(ang), z))
            @ Matrix.Rotation(ang, 4, "Z")
            @ Matrix.Diagonal((0.42, 1.0, 1.18, 1.0))
        )
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=sz, matrix=mat_xform)
    recalc_normals(bm)
    mesh = bpy.data.meshes.new("CondensationDroplets")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("CondensationDroplets", mesh)
    shade_smooth(obj)
    obj.data.materials.append(mat_borosilicate_glass("Mat_WaterDrop", roughness=0.005, tint=(1.0, 1.0, 1.0)))
    return link_obj(obj, col)


# ---------------------------------------------------------------------------
# Recipe Ingredient & Bar-Tool Builders
# ---------------------------------------------------------------------------

def build_orange_slice(name="OrangeSlice", radius=0.037, thickness=0.0085, arc_deg=182.0, col=None):
    """UV-mapped thick curved citrus half-slice with separate peel & juicy pulp materials."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    segs_a = 28
    segs_r = 6
    arc = math.radians(arc_deg)
    a0 = -arc * 0.5
    ht = thickness * 0.5

    # Build top & bottom faces in fan grid
    top_rings = []
    bot_rings = []
    for ir in range(segs_r + 1):
        rr = radius * (ir / segs_r)
        tr, br = [], []
        for ia in range(segs_a + 1):
            ang = a0 + arc * (ia / segs_a)
            x = rr * math.cos(ang)
            y = rr * math.sin(ang)
            # Subtle organic curl
            z_off = 0.0020 * ((rr / radius) ** 2) * math.cos(ang * 1.4)
            tr.append(bm.verts.new((x, y, ht + z_off)))
            br.append(bm.verts.new((x, y, -ht + z_off)))
        top_rings.append(tr)
        bot_rings.append(br)

    # Top & bottom pulp faces (material index 0 = flesh)
    for ir in range(segs_r):
        for ia in range(segs_a):
            f_top = bm.faces.new((
                top_rings[ir][ia], top_rings[ir + 1][ia],
                top_rings[ir + 1][ia + 1], top_rings[ir][ia + 1],
            ))
            f_top.material_index = 0
            f_bot = bm.faces.new((
                bot_rings[ir][ia], bot_rings[ir][ia + 1],
                bot_rings[ir + 1][ia + 1], bot_rings[ir + 1][ia],
            ))
            f_bot.material_index = 0
            for f in (f_top, f_bot):
                for loop in f.loops:
                    co = loop.vert.co
                    loop[uv_layer].uv = (0.5 + co.x / (2.0 * radius), 0.5 + co.y / (2.0 * radius))

    # Outer curved peel wall (material index 1 = peel)
    for ia in range(segs_a):
        f = bm.faces.new((
            top_rings[segs_r][ia], bot_rings[segs_r][ia],
            bot_rings[segs_r][ia + 1], top_rings[segs_r][ia + 1],
        ))
        f.material_index = 1
        u0 = ia / segs_a
        u1 = (ia + 1) / segs_a
        uvs = [(u0, 1.0), (u0, 0.0), (u1, 0.0), (u1, 1.0)]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv

    # Flat straight cut edges (left/right radii) -> pith/flesh edge (mat 0)
    for ir in range(segs_r):
        for ia in (0, segs_a):
            if ia == 0:
                f = bm.faces.new((
                    top_rings[ir][0], bot_rings[ir][0],
                    bot_rings[ir + 1][0], top_rings[ir + 1][0],
                ))
            else:
                f = bm.faces.new((
                    top_rings[ir + 1][segs_a], bot_rings[ir + 1][segs_a],
                    bot_rings[ir][segs_a], top_rings[ir][segs_a],
                ))
            f.material_index = 0
            for loop in f.loops:
                co = loop.vert.co
                loop[uv_layer].uv = (0.5 + co.x / (2.0 * radius), 0.5 + co.y / (2.0 * radius))

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_orange_flesh())
    obj.data.materials.append(mat_orange_peel())
    shade_smooth(obj)
    return link_obj(obj, col)


def build_mint_leaf(name="MintLeaf", length=0.036, width=0.022, col=None):
    """Curved serrated-contour UV-mapped mint leaf with realistic vein arch."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    nu, nv = 6, 12
    grid = []
    for iv in range(nv + 1):
        v = iv / nv
        # Ovate pointed leaf silhouette + subtle serration
        w_env = math.sin(math.pi * (v ** 0.80))
        serrate = 1.0 + 0.08 * math.sin(v * 9.0 * math.pi) if 0.1 < v < 0.92 else 1.0
        half_w = 0.5 * width * w_env * serrate
        row = []
        for iu in range(nu + 1):
            u = iu / nu
            x = (u - 0.5) * 2.0 * half_w
            y = v * length
            # Arch downward along length + V-fold upward from central midrib
            z = -0.008 * ((v - 0.35) ** 2) + 0.004 * abs(u - 0.5)
            z += 0.0009 * math.sin(v * 10.0 * math.pi) * (1.0 - abs(u - 0.5) * 1.4)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    for iv in range(nv):
        for iu in range(nu):
            f = bm.faces.new((
                grid[iv][iu], grid[iv][iu + 1],
                grid[iv + 1][iu + 1], grid[iv + 1][iu],
            ))
            uvs = [
                (iu / nu, iv / nv),
                ((iu + 1) / nu, iv / nv),
                ((iu + 1) / nu, (iv + 1) / nv),
                (iu / nu, (iv + 1) / nv),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat_mint_leaf())
    mod = obj.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = 0.0009
    shade_smooth(obj)
    return link_obj(obj, col)


def build_mint_sprig(name="MintSprig", col=None, scale=1.0):
    rig = make_empty(name, (0, 0, 0), col)
    configs = [
        ((0.0, 0.0, 0.0), (0.18, 0.0, 0.0), 1.05 * scale),
        ((0.0, 0.0, 0.002), (0.25, 0.1, 1.35), 0.92 * scale),
        ((0.0, 0.0, 0.002), (0.25, -0.1, -1.35), 0.90 * scale),
        ((0.0, 0.004, 0.005), (0.48, 0.0, 2.85), 0.72 * scale),
        ((0.0, 0.005, 0.006), (0.55, 0.12, -2.55), 0.65 * scale),
    ]
    for idx, (loc, rot, sc) in enumerate(configs):
        lf = build_mint_leaf(f"{name}_L{idx}", length=0.036 * sc, width=0.022 * sc, col=col)
        lf.location = loc
        lf.rotation_euler = rot
        lf.parent = rig
    return rig


def build_muddler(col=None):
    """Turned walnut bar muddler with brushed steel neck & dark studded crushing head."""
    rig = make_empty("MuddlerRig", (0, 0, 0), col)
    handle_prof = [
        (0.000, 0.024),
        (0.013, 0.024),
        (0.0135, 0.045),
        (0.0112, 0.095),
        (0.0138, 0.150),
        (0.0175, 0.190),
        (0.0168, 0.212),
        (0.010, 0.222),
        (0.000, 0.224),
    ]
    h_obj = _revolve_profile("Muddler_Walnut", handle_prof, segs=40)
    h_obj.data.materials.append(mat_walnut())
    link_obj(h_obj, col).parent = rig

    neck_prof = [(0.0125, 0.014), (0.0145, 0.016), (0.0145, 0.026), (0.0125, 0.026)]
    n_obj = _revolve_profile("Muddler_Collar", neck_prof, segs=40, cap_bottom=True, cap_top=True)
    n_obj.data.materials.append(mat_gold("Mat_MuddlerGold", "#D9B05B", 0.16))
    link_obj(n_obj, col).parent = rig

    head_prof = [(0.0, 0.0), (0.0155, 0.0), (0.0168, 0.003), (0.0165, 0.014), (0.013, 0.015), (0.0, 0.015)]
    hd_obj = _revolve_profile("Muddler_Head", head_prof, segs=40)
    hd_obj.data.materials.append(mat_rubber("Mat_MuddlerHead"))
    link_obj(hd_obj, col).parent = rig
    return rig


def build_jigger(col=None):
    """Japanese double hourglass steel jigger (30ml bottom / 45ml top) with gold waist ring."""
    rig = make_empty("JiggerRig", (0, 0, 0), col)
    prof = [
        # Outer from bottom rim to top rim
        (0.0195, -0.052),
        (0.0205, -0.050),
        (0.0172, -0.032),
        (0.0125, -0.014),
        (0.0085, -0.002),
        (0.0085, 0.002),
        (0.0135, 0.016),
        (0.0215, 0.044),
        (0.0258, 0.068),
        (0.0268, 0.070),
        # Inner top cup
        (0.0246, 0.070),
        (0.0200, 0.044),
        (0.0120, 0.016),
        (0.0070, 0.003),
        (0.0, 0.002),
    ]
    body = _revolve_profile("Jigger_Body", prof, segs=64)
    body.data.materials.append(mat_steel("Mat_JiggerSteel", "#E2E6EA", 0.14))
    link_obj(body, col).parent = rig

    band_prof = [(0.0088, -0.0045), (0.0102, -0.0040), (0.0102, 0.0040), (0.0088, 0.0045)]
    band = _revolve_profile("Jigger_GoldBand", band_prof, segs=48, cap_bottom=True, cap_top=True)
    band.data.materials.append(mat_gold("Mat_JiggerGold", "#E6BE64", 0.10))
    link_obj(band, col).parent = rig
    return rig


def build_pour_stream(name: str, mat, radius_top=0.0060, radius_bot=0.0036, height=0.14, curve_x=0.022, col=None):
    """Smooth parabolic liquid stream curving smoothly down into the teapot neck."""
    bm = bmesh.new()
    segs_v = 24
    segs_r = 20
    rings = []
    for iv in range(segs_v + 1):
        t = iv / segs_v
        x = curve_x * (1.0 - (1.0 - t) ** 2.0) - curve_x
        z = height * (1.0 - t ** 1.35)
        r = radius_top * (1.0 - t) + radius_bot * t
        r *= 1.0 + 0.06 * math.sin(t * 14.0)
        ring = []
        for ir in range(segs_r):
            ang = 2.0 * math.pi * ir / segs_r
            ring.append(bm.verts.new((x + r * math.cos(ang), r * math.sin(ang), z)))
        rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(segs_r):
            ni = (i + 1) % segs_r
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    shade_smooth(obj)
    return link_obj(obj, col)


def build_bar_spoon(col=None):
    """Helical twisted polished gold bar spoon with teardrop concave bowl."""
    rig = make_empty("BarSpoonRig", (0, 0, 0), col)
    gold = mat_gold("Mat_SpoonGold", "#EBC46A", 0.07)

    # Helical twisted shaft (2 intertwined strands for crisp spiral look)
    for k, phase in enumerate((0.0, math.pi)):
        cv = bpy.data.curves.new(f"SpoonShaft_{k}", "CURVE")
        cv.dimensions = "3D"
        cv.bevel_depth = 0.0017
        cv.bevel_resolution = 5
        sp = cv.splines.new("POLY")
        n = 80
        sp.points.add(n - 1)
        for i in range(n):
            t = i / (n - 1)
            z = 0.032 + t * 0.255
            twist = t * 13.0 * math.pi + phase
            rr = 0.0019 if t < 0.88 else 0.0019 * (1.0 - (t - 0.88) / 0.12)
            sp.points[i].co = (rr * math.cos(twist), rr * math.sin(twist), z, 1.0)
        obj = bpy.data.objects.new(f"SpoonShaft_{k}", cv)
        obj.data.materials.append(gold)
        link_obj(obj, col).parent = rig

    # Spoon bowl at bottom
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=1.0)
    for v in bm.verts:
        v.co.x *= 0.011
        v.co.y *= 0.0038
        v.co.z *= 0.019
        if v.co.y > 0.0012:
            v.co.y -= (0.019 - abs(v.co.z)) * 0.08
        v.co.z += 0.018
    recalc_normals(bm)
    mesh = bpy.data.meshes.new("SpoonBowl")
    bm.to_mesh(mesh)
    bm.free()
    bowl = bpy.data.objects.new("SpoonBowl", mesh)
    bowl.data.materials.append(gold)
    shade_smooth(bowl)
    link_obj(bowl, col).parent = rig
    return rig


def build_earl_grey_leaves(col=None, count=68, seed=21):
    """Twisted rolled dark black tea leaves + delicate blue bergamot petals."""
    rng = random.Random(seed)
    black_mat = mat_earl_grey(bergamot=False)
    blue_mat = mat_earl_grey(bergamot=True)
    leaves = []
    for i in range(count):
        is_berg = (i % 9 == 0)
        bm = bmesh.new()
        segs = 6
        length = rng.uniform(0.009, 0.018) if not is_berg else rng.uniform(0.005, 0.009)
        width = rng.uniform(0.0022, 0.0038)
        curve_amt = rng.uniform(0.002, 0.006)
        twist_amt = rng.uniform(0.6, 2.2)
        prev = None
        for s in range(segs + 1):
            t = s / segs
            w = width * math.sin(math.pi * max(0.08, min(0.95, t)))
            cx = (t - 0.5) * length
            cy = curve_amt * math.sin(t * math.pi)
            ang = t * twist_amt
            dx, dy = -w * 0.5 * math.sin(ang), w * 0.5 * math.cos(ang)
            v0 = bm.verts.new((cx + dx, cy + dy * 0.3, -w * 0.5 * math.cos(ang)))
            v1 = bm.verts.new((cx - dx, cy - dy * 0.3, w * 0.5 * math.cos(ang)))
            if prev:
                bm.faces.new((prev[0], prev[1], v1, v0))
            prev = (v0, v1)
        recalc_normals(bm)
        mesh = bpy.data.meshes.new(f"TeaLeaf_{i}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"TeaLeaf_{i}", mesh)
        obj.data.materials.append(blue_mat if is_berg else black_mat)
        mod = obj.modifiers.new("Sol", "SOLIDIFY")
        mod.thickness = 0.0005
        shade_smooth(obj)
        link_obj(obj, col)
        leaves.append(obj)
    return leaves


def build_steam_wand(col=None):
    """Chrome espresso steam wand with curved elbow, matte rubber sleeve & brass tip."""
    rig = make_empty("SteamWandRig", (0, 0, 0), col)
    chrome = mat_steel("Mat_WandChrome", "#E8ECEF", 0.06)
    brass = mat_gold("Mat_WandBrass", "#DEB254", 0.16)
    rubber = mat_rubber()

    cv = bpy.data.curves.new("WandPipe", "CURVE")
    cv.dimensions = "3D"
    cv.bevel_depth = 0.0052
    cv.bevel_resolution = 10
    bsp = cv.splines.new("BEZIER")
    pts = [
        ((0.0, 0.0, 0.015), (0.0, 0.0, -0.02), (0.0, 0.0, 0.06)),
        ((0.022, 0.0, 0.13), (0.002, 0.0, 0.095), (0.042, 0.0, 0.165)),
        ((0.068, 0.0, 0.21), (0.052, 0.0, 0.19), (0.085, 0.0, 0.23)),
    ]
    bsp.bezier_points.add(len(pts) - 1)
    for bp, (co, hl, hr) in zip(bsp.bezier_points, pts):
        bp.co = co
        bp.handle_left = hl
        bp.handle_right = hr
    pipe = bpy.data.objects.new("Wand_Pipe", cv)
    pipe.data.materials.append(chrome)
    link_obj(pipe, col).parent = rig

    # Rubber thermal sleeve midway
    cv2 = bpy.data.curves.new("WandGrip", "CURVE")
    cv2.dimensions = "3D"
    cv2.bevel_depth = 0.0076
    cv2.bevel_resolution = 10
    sp2 = cv2.splines.new("BEZIER")
    sp2.bezier_points.add(1)
    sp2.bezier_points[0].co = (0.006, 0.0, 0.062)
    sp2.bezier_points[0].handle_left = (0.003, 0.0, 0.045)
    sp2.bezier_points[0].handle_right = (0.011, 0.0, 0.080)
    sp2.bezier_points[1].co = (0.028, 0.0, 0.140)
    sp2.bezier_points[1].handle_left = (0.020, 0.0, 0.120)
    sp2.bezier_points[1].handle_right = (0.036, 0.0, 0.160)
    grip = bpy.data.objects.new("Wand_Grip", cv2)
    grip.data.materials.append(rubber)
    link_obj(grip, col).parent = rig

    # Faceted brass steam nozzle tip
    nozzle_prof = [
        (0.0, 0.0),
        (0.0062, 0.002),
        (0.0074, 0.007),
        (0.0074, 0.015),
        (0.0062, 0.018),
        (0.0, 0.018),
    ]
    nozzle = _revolve_profile("Wand_Nozzle", nozzle_prof, segs=12)
    nozzle.data.materials.append(brass)
    link_obj(nozzle, col).parent = rig
    return rig


def build_steam_plumes(col=None, origin=(0, 0, 0.11), count=10, width=0.095, height=0.22, opacity=0.30, warm_hex="#FFF1DB", seed=11):
    """Multi-layered undulating procedural wispy steam ribbons (fast & silky in Cycles)."""
    rng = random.Random(seed)
    rig = make_empty("SteamPlumesRig", origin, col)
    ribbons = []
    for i in range(count):
        bm = bmesh.new()
        uv_layer = bm.loops.layers.uv.new("UVMap")
        nu, nv = 4, 10
        w = width * rng.uniform(0.75, 1.35)
        h = height * rng.uniform(0.75, 1.25)
        grid = []
        swirl = rng.uniform(-0.022, 0.022)
        for iv in range(nv + 1):
            v = iv / nv
            z = v * h
            cx = swirl * math.sin(v * 2.2 * math.pi + i)
            cy = 0.012 * math.cos(v * 1.8 * math.pi + i * 0.7)
            row = []
            for iu in range(nu + 1):
                u = iu / nu
                x = cx + (u - 0.5) * w * (0.55 + 0.85 * v)
                y = cy + 0.008 * math.sin((u - 0.5) * 3.0)
                row.append(bm.verts.new((x, y, z)))
            grid.append(row)
        for iv in range(nv):
            for iu in range(nu):
                f = bm.faces.new((
                    grid[iv][iu], grid[iv][iu + 1],
                    grid[iv + 1][iu + 1], grid[iv + 1][iu],
                ))
                uvs = [
                    (iu / nu, iv / nv),
                    ((iu + 1) / nu, iv / nv),
                    ((iu + 1) / nu, (iv + 1) / nv),
                    (iu / nu, (iv + 1) / nv),
                ]
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv
        recalc_normals(bm)
        mesh = bpy.data.meshes.new(f"SteamRibbon_{i}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"SteamRibbon_{i}", mesh)
        obj.rotation_euler = (0.0, 0.0, rng.uniform(-0.55, 0.55))
        obj.location = (rng.uniform(-0.024, 0.024), rng.uniform(-0.018, 0.018), rng.uniform(-0.01, 0.02))
        mat = mat_steam_wisp(opacity=opacity * rng.uniform(0.7, 1.15), warm_hex=warm_hex, seed_offset=i * 1.37)
        obj.data.materials.append(mat)
        obj.visible_shadow = False
        shade_smooth(obj)
        link_obj(obj, col).parent = rig
        ribbons.append((obj, mat))
    return rig, ribbons


def animate_steam_plumes(ribbons, f_start: int, f_end: int, speed: float = 0.045, active_scale: float = 1.0):
    for i, (obj, mat) in enumerate(ribbons):
        mp = mat.node_tree.nodes.get("SteamScroll")
        if mp:
            mp.inputs["Location"].default_value = (i * 1.37, 0.0, 0.0)
            mp.inputs["Location"].keyframe_insert("default_value", frame=f_start)
            mp.inputs["Location"].default_value = (i * 1.37 + 0.3, -speed * (f_end - f_start), 0.0)
            mp.inputs["Location"].keyframe_insert("default_value", frame=f_end)
        obj.scale = (0.75 * active_scale, 0.75 * active_scale, 0.45 * active_scale)
        key_bezier(obj, "scale", f_start)
        obj.scale = (1.05 * active_scale, 1.05 * active_scale, 1.12 * active_scale)
        key_bezier(obj, "scale", f_end)


def build_candle_warmer(col=None):
    """Openwork brushed-gold & clear glass candle tea-warmer stand with glowing tealight flame."""
    rig = make_empty("CandleWarmerRig", (0, 0, 0), col)
    gold = mat_gold("Mat_WarmerGold", "#D9AC54", 0.16)
    glass = mat_borosilicate_glass("Mat_WarmerGlass", roughness=0.03)
    steel = mat_steel("Mat_TealightCup", "#C5CBD0", 0.25)

    # Bottom weighted gold base ring (z = 0..0.008)
    base = _revolve_profile("Warmer_Base", [
        (0.0, 0.0), (0.068, 0.0), (0.072, 0.004), (0.068, 0.008),
        (0.025, 0.008), (0.022, 0.011), (0.0, 0.011),
    ], segs=64)
    base.data.materials.append(gold)
    link_obj(base, col).parent = rig

    # Top circular resting ring supporting the teapot at z = 0.060
    top_ring = _revolve_profile("Warmer_TopRing", [
        (0.048, 0.053), (0.066, 0.053), (0.069, 0.0565), (0.066, 0.060),
        (0.050, 0.060), (0.048, 0.0565), (0.048, 0.053),
    ], segs=64)
    top_ring.data.materials.append(gold)
    link_obj(top_ring, col).parent = rig

    # 6 slender arched gold pillars creating open flame windows
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        cv = bpy.data.curves.new(f"WarmerArch_{i}", "CURVE")
        cv.dimensions = "3D"
        cv.bevel_depth = 0.0028
        cv.bevel_resolution = 5
        sp = cv.splines.new("BEZIER")
        sp.bezier_points.add(1)
        sp.bezier_points[0].co = (0.064 * math.cos(ang), 0.064 * math.sin(ang), 0.007)
        sp.bezier_points[0].handle_left = (0.064 * math.cos(ang), 0.064 * math.sin(ang), 0.002)
        sp.bezier_points[0].handle_right = (0.072 * math.cos(ang), 0.072 * math.sin(ang), 0.025)
        sp.bezier_points[1].co = (0.063 * math.cos(ang), 0.063 * math.sin(ang), 0.056)
        sp.bezier_points[1].handle_left = (0.071 * math.cos(ang), 0.071 * math.sin(ang), 0.039)
        sp.bezier_points[1].handle_right = (0.063 * math.cos(ang), 0.063 * math.sin(ang), 0.060)
        pillar = bpy.data.objects.new(f"WarmerPillar_{i}", cv)
        pillar.data.materials.append(gold)
        link_obj(pillar, col).parent = rig

    # Subtle inner clear glass wind shield cylinder
    shield = _revolve_profile("Warmer_GlassShield", [
        (0.052, 0.009), (0.052, 0.052), (0.050, 0.052), (0.050, 0.009), (0.052, 0.009),
    ], segs=48)
    shield.data.materials.append(glass)
    link_obj(shield, col).parent = rig

    # Tealight aluminum cup + wax + teardrop emissive flame
    cup = _revolve_profile("Tealight_Cup", [
        (0.0, 0.011), (0.019, 0.011), (0.020, 0.023), (0.0192, 0.023), (0.0185, 0.012), (0.0, 0.012),
    ], segs=36)
    cup.data.materials.append(steel)
    link_obj(cup, col).parent = rig

    wax = _revolve_profile("Tealight_Wax", [
        (0.0, 0.0125), (0.0185, 0.0125), (0.0185, 0.0215), (0.016, 0.0205), (0.0, 0.0200),
    ], segs=36)
    wax.data.materials.append(mat_wax())
    link_obj(wax, col).parent = rig

    flame_prof = [
        (0.0, 0.022),
        (0.0042, 0.025),
        (0.0052, 0.030),
        (0.0036, 0.037),
        (0.0014, 0.044),
        (0.0, 0.048),
    ]
    flame = _revolve_profile("Tealight_Flame", flame_prof, segs=24)
    flame.data.materials.append(mat_flame())
    flame.visible_shadow = False
    link_obj(flame, col).parent = rig

    # Warm flickering candle point light positioned just above flame
    ld = bpy.data.lights.new("CandlePointLight", "POINT")
    ld.color = srgb("#FF9B32")
    ld.energy = 11.0
    ld.shadow_soft_size = 0.014
    lobj = bpy.data.objects.new("CandlePointLight", ld)
    lobj.location = (0.0, 0.0, 0.036)
    link_obj(lobj, col).parent = rig

    return {"rig": rig, "flame": flame, "light": lobj, "top_z": 0.060}


def build_bubbles(col=None, count=48, z_min=0.020, z_max=0.095, r_max=0.070, seed=31):
    rng = random.Random(seed)
    mat_b = mat_borosilicate_glass("Mat_MicroBubble", roughness=0.004, tint=(1.0, 0.96, 0.88))
    bm = bmesh.new()
    for _ in range(count):
        rr = rng.uniform(0.008, r_max)
        ang = rng.uniform(0.0, 2.0 * math.pi)
        z = rng.uniform(z_min, z_max)
        rad = rng.uniform(0.0010, 0.0032)
        bmesh.ops.create_icosphere(
            bm, subdivisions=1, radius=rad,
            matrix=Matrix.Translation((rr * math.cos(ang), rr * math.sin(ang), z)),
        )
    recalc_normals(bm)
    mesh = bpy.data.meshes.new("TeaBubbles")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("TeaBubbles", mesh)
    obj.data.materials.append(mat_b)
    obj.visible_shadow = False
    shade_smooth(obj)
    return link_obj(obj, col)


# ---------------------------------------------------------------------------
# Stage, Lighting & Editorial 3D Typography Backdrop
# ---------------------------------------------------------------------------

def _area_light(name, loc, size, size_y, energy, hex_col, target=(0, 0, 0.08), col=None):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size = size
    ld.size_y = size_y
    ld.energy = energy
    ld.color = srgb(hex_col)
    if hasattr(ld, "spread"):
        ld.spread = math.radians(105)
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    link_obj(lo, col)
    aim_at(lo, target)
    return lo


def setup_stage(mood: str = "dark"):
    """Curved product-studio cyclorama + calibrated glass-photography lighting rig."""
    col = get_or_make_col("Stage")

    # World ambient
    w = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]

    if mood == "cream":
        bg_hex = "#EDE2D1"
        floor_hex = "#EFE5D5"
        bg.inputs[0].default_value = (*srgb("#FFF6E8"), 1.0)
        bg.inputs[1].default_value = 0.72
        floor_rough = 0.42
        floor_spec = 0.48
    elif mood == "candle":
        bg_hex = "#120B07"
        floor_hex = "#180F0A"
        bg.inputs[0].default_value = (*srgb("#1E120B"), 1.0)
        bg.inputs[1].default_value = 0.22
        floor_rough = 0.34
        floor_spec = 0.58
    else:  # "dark"
        bg_hex = "#160E0A"
        floor_hex = "#1E140E"
        bg.inputs[0].default_value = (*srgb("#2A1C14"), 1.0)
        bg.inputs[1].default_value = 0.34
        floor_rough = 0.38
        floor_spec = 0.55

    # Curved seamless studio cyclorama sweep behind hero object (+Y)
    bm = bmesh.new()
    segs_y = 28
    half_w = 1.6
    profile = []
    # Floor forward from y=-0.9 to y=+0.32, curving smoothly up to z=1.4 at y=+0.78
    for i in range(10):
        t = i / 9.0
        profile.append((-0.9 + t * 1.22, 0.0))
    rad = 0.46
    for i in range(1, 13):
        ang = -math.pi * 0.5 + (math.pi * 0.5) * (i / 12.0)
        profile.append((0.32 + rad * math.cos(ang), rad + rad * math.sin(ang)))
    for i in range(1, 8):
        profile.append((0.32 + rad, rad + i * 0.14))

    rows = []
    for y, z in profile:
        v0 = bm.verts.new((-half_w, y, z))
        v1 = bm.verts.new((half_w, y, z))
        rows.append((v0, v1))
    for r0, r1 in zip(rows[:-1], rows[1:]):
        bm.faces.new((r0[0], r0[1], r1[1], r1[0]))
    recalc_normals(bm)
    cmesh = bpy.data.meshes.new("Cyclorama")
    bm.to_mesh(cmesh)
    bm.free()
    cyc = bpy.data.objects.new("Cyclorama", cmesh)
    cyc.data.materials.append(mat_cyclorama(f"Mat_Cyc_{mood}", floor_hex, roughness=floor_rough, specular=floor_spec))
    shade_smooth(cyc)
    link_obj(cyc, col)

    # Signature vertical glass-reflection strip softboxes (left cool-cream + right warm gold)
    if mood == "cream":
        _area_light("StripKey_L", (-0.52, -0.34, 0.24), 0.16, 0.72, 26.0, "#FFF9F0", (0, 0, 0.09), col)
        _area_light("StripRim_R", (0.50, -0.10, 0.20), 0.16, 0.65, 22.0, "#FFE8C4", (0, 0, 0.09), col)
        _area_light("TopSoft", (0.0, -0.18, 0.68), 0.65, 0.55, 16.0, "#FFFFFF", (0, 0, 0.08), col)
        _area_light("BackGlow", (0.0, 0.26, 0.14), 0.36, 0.32, 12.0, "#FFF4DF", (0, 0, 0.08), col)
    elif mood == "candle":
        _area_light("StripKey_L", (-0.54, -0.32, 0.24), 0.14, 0.72, 19.0, "#FFF1DA", (0, 0, 0.14), col)
        _area_light("StripRim_R", (0.52, -0.05, 0.22), 0.16, 0.70, 26.0, "#FFB85C", (0, 0, 0.14), col)
        _area_light("TopAccent", (0.02, -0.12, 0.66), 0.42, 0.38, 12.0, "#FFE8C8", (0, 0, 0.14), col)
        _area_light("AmberBack", (0.0, 0.28, 0.16), 0.30, 0.28, 28.0, "#FF9A3C", (0, 0, 0.14), col)
    else:  # dark
        _area_light("StripKey_L", (-0.52, -0.34, 0.24), 0.14, 0.70, 24.0, "#FFF5E6", (0, 0, 0.09), col)
        _area_light("StripRim_R", (0.50, -0.04, 0.20), 0.16, 0.66, 26.0, "#FFC978", (0, 0, 0.09), col)
        _area_light("TopFill", (0.0, -0.16, 0.66), 0.56, 0.44, 13.0, "#FFF8ED", (0, 0, 0.08), col)
        _area_light("BackTrans", (0.0, 0.28, 0.12), 0.30, 0.28, 24.0, "#FFBB66", (0, 0, 0.08), col)
    return cyc


def add_typo_plane(png_name: str, loc=(0.0, 0.23, 0.21), width=0.40, height=0.40, emission=0.95, col=None):
    """Place a large crisp transparent editorial typography plate in 3D behind the glass hero."""
    png_path = TEX_DIR / png_name
    if not png_path.exists():
        return None
    col = col or get_or_make_col("Stage")
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((hw, 0.0, -hh))
    v2 = bm.verts.new((hw, 0.0, hh))
    v3 = bm.verts.new((-hw, 0.0, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_layer].uv = uv
    recalc_normals(bm)
    mesh = bpy.data.meshes.new(f"Typo_{png_name}")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"Typo_{png_name}", mesh)
    obj.location = loc
    obj.data.materials.append(mat_typo_plate(png_path, emission_strength=emission))
    obj.visible_shadow = False
    return link_obj(obj, col)


def add_camera(name="HeroCam", loc=(0.0, -0.58, 0.16), target=(0.0, 0.0, 0.115), lens=68.0, fstop=4.0, use_dof=True):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.02
    cd.clip_end = 15.0
    cd.dof.use_dof = use_dof
    cd.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new(name, cd)
    cam.location = loc
    tgt = make_empty(f"{name}_Target", target, get_or_make_col("Stage"))
    aim_at(cam, tgt)
    cd.dof.focus_object = tgt
    link_obj(cam, get_or_make_col("Stage"))
    bpy.context.scene.camera = cam
    return cam, tgt


def build_isolated_lid(col=None):
    """Exact polished gold lid + inner seal + turned pedestal + diamond-cut crystal knob centered at origin."""
    col = col or get_or_make_col("Lid")
    rig = make_empty("IsolatedLidRig", (0, 0, 0), col)
    gold_mat = mat_gold()
    crystal_mat = mat_crystal_knob()
    seal_mat = mat_silicone_seal()

    # Shift lid base from z=0.129 down to z=0.0 so bottom rim sits cleanly at origin
    z0 = 0.129
    lid_prof = [
        (0.000, 0.129 - z0), (0.053, 0.129 - z0), (0.059, 0.1295 - z0),
        (0.0608, 0.1325 - z0), (0.0605, 0.136 - z0), (0.0585, 0.138 - z0),
        (0.014, 0.138 - z0), (0.011, 0.140 - z0), (0.009, 0.143 - z0),
        (0.0108, 0.146 - z0), (0.0072, 0.150 - z0), (0.0068, 0.155 - z0),
        (0.0105, 0.1585 - z0), (0.0112, 0.1615 - z0), (0.000, 0.1615 - z0),
    ]
    lid_obj = _revolve_profile("Iso_GoldLid", lid_prof, segs=64)
    lid_obj.data.materials.append(gold_mat)
    link_obj(lid_obj, col).parent = rig

    seal_prof = [
        (0.0505, 0.115 - z0), (0.0528, 0.116 - z0), (0.0528, 0.129 - z0),
        (0.0495, 0.129 - z0), (0.0495, 0.115 - z0),
    ]
    seal_obj = _revolve_profile("Iso_LidSeal", seal_prof, segs=56)
    seal_obj.data.materials.append(seal_mat)
    link_obj(seal_obj, col).parent = rig

    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.0185)
    for v in bm.verts:
        v.co.z *= 0.94
        v.co.z += 0.1775 - z0
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0004, segments=1, affect="EDGES", clamp_overlap=True)
    recalc_normals(bm)
    knob_mesh = bpy.data.meshes.new("Iso_CrystalKnob")
    bm.to_mesh(knob_mesh)
    bm.free()
    knob_obj = bpy.data.objects.new("Iso_CrystalKnob", knob_mesh)
    shade_flat(knob_obj)
    knob_obj.data.materials.append(crystal_mat)
    link_obj(knob_obj, col).parent = rig
    return rig


def setup_transparent_studio(mood: str = "dark", backlight_energy: float = 9.0):
    """Calibrated luxury product-glassware lighting rig with film_transparent (no visible camera lights)."""
    col = get_or_make_col("Stage")
    w = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]

    if mood == "cream":
        bg.inputs[0].default_value = (*srgb("#FFF4E2"), 1.0)
        bg.inputs[1].default_value = 0.38
        l_col, r_col, l_e, r_e, top_e = "#FFFFFF", "#FFE5BC", 11.5, 13.0, 8.5
    elif mood == "candle":
        bg.inputs[0].default_value = (*srgb("#22140B"), 1.0)
        bg.inputs[1].default_value = 0.10
        l_col, r_col, l_e, r_e, top_e = "#FFF1DA", "#FFBA5C", 11.0, 15.5, 7.0
    else:
        bg.inputs[0].default_value = (*srgb("#2B1C12"), 1.0)
        bg.inputs[1].default_value = 0.14
        l_col, r_col, l_e, r_e, top_e = "#FFF6E8", "#FFCB78", 10.5, 13.5, 7.5

    def _strip(name, loc, sx, sy, energy, hex_col, target=(0, 0, 0.10), spread_deg=85):
        lo = _area_light(name, loc, sx, sy, energy, hex_col, target, col)
        lo.visible_camera = False
        if hasattr(lo.data, "spread"):
            lo.data.spread = math.radians(spread_deg)
        return lo

    _strip("StripKey_L", (-0.54, -0.34, 0.22), 0.11, 0.66, l_e, l_col, (0, 0, 0.10), 85)
    _strip("StripRim_R", (0.54, -0.10, 0.22), 0.12, 0.62, r_e, r_col, (0, 0, 0.10), 85)
    _strip("TopSoft", (0.0, -0.10, 0.65), 0.44, 0.36, top_e, "#FFF9F0", (0, 0, 0.09), 95)
    if backlight_energy > 0.0:
        _strip("BackGlow", (0.0, 0.34, 0.14), 0.24, 0.22, backlight_energy, "#FFB254", (0, 0, 0.09), 45)
