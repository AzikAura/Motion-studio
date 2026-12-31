"""
Blender 4.2 Cycles hero generator for figma-blender-deneme.
Reads accent hex, render resolution, and hero type directly from figma/tokens.json.
Supports both Gate 1 single-frame CPU proofs (--mode still) and Gate 2 Colab T4 loops (--mode loop).
"""

import argparse
import json
import math
import os
import pathlib
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--tokens", required=True, help="Path to figma/tokens.json")
    parser.add_argument("--scene", default="all", help="1|2|3|4|all")
    parser.add_argument("--mode", choices=["still", "loop"], default="still")
    parser.add_argument("--frame", type=int, default=22)
    parser.add_argument("--frames", default="1-75", help="e.g. 1-75")
    parser.add_argument("--res", type=int, default=1840)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--device", choices=["CPU", "OPTIX", "CUDA"], default="CPU")
    parser.add_argument("--hdri", default="", help="Path to studio HDRI .hdr")
    parser.add_argument("--out", required=True, help="Output directory")
    parser.add_argument("--save-blend", action="store_true")
    parser.add_argument("--prefix", default="hero_test_", help="Still filename prefix")
    parser.add_argument("--loop-period", type=int, default=150, help="Frames per seamless loop (5s @ 30fps)")
    return parser.parse_args(argv)


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgb(h: str):
    h = h.lstrip("#")
    r = srgb_to_linear(int(h[0:2], 16) / 255.0)
    g = srgb_to_linear(int(h[2:4], 16) / 255.0)
    b = srgb_to_linear(int(h[4:6], 16) / 255.0)
    return (r, g, b)


def scale_rgb(rgb, factor: float):
    return (max(0.0, rgb[0] * factor), max(0.0, rgb[1] * factor), max(0.0, rgb[2] * factor))


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_smooth(obj):
    if obj.type != "MESH":
        return
    mesh = obj.data
    n_polys = len(mesh.polygons)
    if n_polys > 0:
        mesh.polygons.foreach_set("use_smooth", [True] * n_polys)
    mesh.update()


def set_bsdf_input(bsdf, name, value):
    sock = bsdf.inputs.get(name)
    if sock is not None:
        sock.default_value = value


def make_parallel_transport_tube(name, curve_fn, radius_fn, u_steps=280, v_steps=52, close_loop=True):
    """Build a twist-free smooth parametric tube using parallel transport framing."""
    pts = [curve_fn(2.0 * math.pi * i / u_steps) for i in range(u_steps)]
    tangents = []
    for i in range(u_steps):
        p_prev = pts[(i - 1) % u_steps]
        p_next = pts[(i + 1) % u_steps]
        t = (p_next - p_prev).normalized()
        tangents.append(t)

    # Initial normal orthogonal to t[0]
    up = Vector((0.0, 0.0, 1.0))
    if abs(tangents[0].dot(up)) > 0.9:
        up = Vector((0.0, 1.0, 0.0))
    normals = [(tangents[0].cross(up)).normalized()]

    for i in range(1, u_steps):
        t_prev = tangents[i - 1]
        t_curr = tangents[i]
        axis = t_prev.cross(t_curr)
        if axis.length < 1e-7:
            normals.append(normals[-1].copy())
        else:
            axis.normalize()
            angle = math.acos(max(-1.0, min(1.0, t_prev.dot(t_curr))))
            rot = Matrix.Rotation(angle, 3, axis)
            n = (rot @ normals[-1]).normalized()
            # Re-orthogonalize
            n = (n - t_curr * n.dot(t_curr)).normalized()
            normals.append(n)

    # Close loop holonomy twist correction so start and end seams vanish
    if close_loop:
        t0 = tangents[0]
        t_last = tangents[-1]
        axis = t_last.cross(t0)
        if axis.length >= 1e-7:
            axis.normalize()
            ang = math.acos(max(-1.0, min(1.0, t_last.dot(t0))))
            n_wrap = (Matrix.Rotation(ang, 3, axis) @ normals[-1]).normalized()
        else:
            n_wrap = normals[-1].copy()
        n_wrap = (n_wrap - t0 * n_wrap.dot(t0)).normalized()
        dot_val = max(-1.0, min(1.0, normals[0].dot(n_wrap)))
        twist_err = math.acos(dot_val)
        if (n_wrap.cross(normals[0])).dot(t0) < 0:
            twist_err = -twist_err
        # Snap twist error to nearest multiple of 2*pi/1 if needed; apply linear spread
        for i in range(u_steps):
            frac = i / float(u_steps)
            rot = Matrix.Rotation(twist_err * frac, 3, tangents[i])
            normals[i] = (rot @ normals[i]).normalized()

    bm = bmesh.new()
    rings = []
    for i in range(u_steps):
        u = 2.0 * math.pi * i / u_steps
        p = pts[i]
        t = tangents[i]
        n = normals[i]
        b = (t.cross(n)).normalized()
        ring = []
        for j in range(v_steps):
            v = 2.0 * math.pi * j / v_steps
            rx, ry = radius_fn(u, v)
            pos = p + n * (math.cos(v) * rx) + b * (math.sin(v) * ry)
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    bm.verts.ensure_lookup_table()
    for i in range(u_steps):
        r0 = rings[i]
        r1 = rings[(i + 1) % u_steps]
        for j in range(v_steps):
            jn = (j + 1) % v_steps
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    set_smooth(obj)
    return obj


def build_world_and_lighting(scene_cfg, hdri_path: str):
    theme = scene_cfg["theme"]
    accent_lin = hex_to_linear_rgb(scene_cfg["accent"])
    bg_lin = hex_to_linear_rgb(scene_cfg["bg"])

    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out_node = nt.nodes.new("ShaderNodeOutputWorld")
    out_node.location = (680, 0)

    light_path = nt.nodes.new("ShaderNodeLightPath")
    light_path.location = (80, 320)

    # Transparent alpha for camera rays (film_transparent handles camera bg anyway)
    bg_trans = nt.nodes.new("ShaderNodeBackground")
    bg_trans.location = (220, -240)
    bg_trans.inputs["Color"].default_value = (bg_lin[0], bg_lin[1], bg_lin[2], 1.0)
    bg_trans.inputs["Strength"].default_value = 0.0

    # HDRI environment for glossy/diffuse reflections
    bg_env = nt.nodes.new("ShaderNodeBackground")
    bg_env.location = (40, 40)
    bg_env.inputs["Strength"].default_value = 0.78 if theme == "dark" else 1.15

    if hdri_path and os.path.exists(hdri_path):
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-680, 40)
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.location = (-460, 40)
        # Rotate studio softbox reflections slightly per scene
        rot_deg = {"01": 42, "02": -32, "03": 68, "04": -22}.get(scene_cfg["id"], 20)
        mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_deg))
        env_tex = nt.nodes.new("ShaderNodeTexEnvironment")
        env_tex.location = (-220, 40)
        img = bpy.data.images.load(hdri_path, check_existing=True)
        env_tex.image = img
        nt.links.new(tex_coord.outputs["Generated"], mapping.inputs["Vector"])
        nt.links.new(mapping.outputs["Vector"], env_tex.inputs["Vector"])
        nt.links.new(env_tex.outputs["Color"], bg_env.inputs["Color"])
    else:
        # Procedural crisp studio softbox dome fallback
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-680, 40)
        grad = nt.nodes.new("ShaderNodeTexGradient")
        grad.gradient_type = "LINEAR"
        grad.location = (-420, 40)
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.location = (-200, 40)
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.05, 1.0)
        ramp.color_ramp.elements[1].position = 0.72
        ramp.color_ramp.elements[1].color = (1.5, 1.5, 1.55, 1.0)
        nt.links.new(tex_coord.outputs["Generated"], grad.inputs["Vector"])
        nt.links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bg_env.inputs["Color"])

    # Clean bright studio backdrop strictly for Transmission rays on light-theme glass/refraction
    bg_refract = nt.nodes.new("ShaderNodeBackground")
    bg_refract.location = (40, -120)
    if theme == "light":
        bg_refract.inputs["Color"].default_value = (0.93, 0.94, 0.96, 1.0)
        bg_refract.inputs["Strength"].default_value = 1.45
    else:
        bg_refract.inputs["Color"].default_value = (0.10, 0.11, 0.13, 1.0)
        bg_refract.inputs["Strength"].default_value = 0.85

    mix_trans = nt.nodes.new("ShaderNodeMixShader")
    mix_trans.location = (280, 40)
    nt.links.new(light_path.outputs["Is Transmission Ray"], mix_trans.inputs["Fac"])
    nt.links.new(bg_env.outputs["Background"], mix_trans.inputs[1])
    nt.links.new(bg_refract.outputs["Background"], mix_trans.inputs[2])

    mix_cam = nt.nodes.new("ShaderNodeMixShader")
    mix_cam.location = (480, 80)
    nt.links.new(light_path.outputs["Is Camera Ray"], mix_cam.inputs["Fac"])
    nt.links.new(mix_trans.outputs["Shader"], mix_cam.inputs[1])
    nt.links.new(bg_trans.outputs["Background"], mix_cam.inputs[2])
    nt.links.new(mix_cam.outputs["Shader"], out_node.inputs["Surface"])

    # Studio area lights matching upper-left layout direction
    def add_area_light(name, loc, target, energy, color, size_x, size_y, spread_deg=85.0):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.shape = "RECTANGLE"
        ldata.size = size_x
        ldata.size_y = size_y
        ldata.energy = energy
        ldata.color = color
        if hasattr(ldata, "spread"):
            ldata.spread = math.radians(spread_deg)
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = Vector(loc)
        direction = Vector(target) - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        lobj.visible_camera = False
        bpy.context.collection.objects.link(lobj)
        return lobj

    # Large upper-left softbox key — crisp sweeping white reflection band
    add_area_light(
        "Key_Softbox_UL",
        loc=(-4.2, -3.2, 3.8),
        target=(0.0, 0.0, 0.0),
        energy=135.0 if theme == "dark" else 175.0,
        color=(1.0, 0.99, 0.98),
        size_x=2.8,
        size_y=1.9,
        spread_deg=66.0,
    )

    # Tall slim right-rear rim strip — separates glossy contour crisply
    add_area_light(
        "Rim_Strip_RR",
        loc=(4.0, 2.2, 2.0),
        target=(0.0, 0.0, 0.0),
        energy=175.0 if theme == "dark" else 155.0,
        color=(0.95, 0.98, 1.0),
        size_x=0.65,
        size_y=4.2,
        spread_deg=52.0,
    )

    # Top overhead long specular strip for liquid chrome crest highlights
    add_area_light(
        "Overhead_Strip",
        loc=(0.4, -1.6, 5.2),
        target=(0.0, 0.0, 0.0),
        energy=80.0 if theme == "dark" else 110.0,
        color=(1.0, 1.0, 1.0),
        size_x=3.6,
        size_y=0.45,
        spread_deg=56.0,
    )

    # Subtle accent-tinted low kicker fill so inner curves keep rich hue instead of dead black
    kicker_color = (
        min(1.0, accent_lin[0] * 0.90 + 0.10),
        min(1.0, accent_lin[1] * 0.90 + 0.10),
        min(1.0, accent_lin[2] * 0.90 + 0.10),
    )
    add_area_light(
        "Accent_Kicker_LR",
        loc=(2.8, -2.8, -2.6),
        target=(0.0, 0.0, 0.0),
        energy=55.0 if theme == "dark" else 42.0,
        color=kicker_color,
        size_x=2.4,
        size_y=1.4,
        spread_deg=82.0,
    )

    # Two dark negative-fill cards (visible ONLY in glossy/transmission reflections)
    # Creates sharp liquid-chrome contrast ribbons instead of flat washed lighting
    def add_neg_card(name, loc, target, sx, sy):
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
        mesh = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        obj.scale = (sx, sy, 1.0)
        obj.location = Vector(loc)
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
        mat = bpy.data.materials.new(name + "_Mat")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (0.005, 0.005, 0.006, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.98
        set_bsdf_input(bsdf, "Specular IOR Level", 0.0)
        obj.data.materials.append(mat)
        obj.visible_camera = False
        obj.visible_diffuse = False
        obj.visible_shadow = False
        obj.visible_glossy = True
        obj.visible_transmission = False if theme == "light" else True
        bpy.context.collection.objects.link(obj)
        return obj

    add_neg_card("NegFill_Right", (3.6, -2.0, 0.4), (0.0, 0.0, 0.0), 2.4, 3.8)
    add_neg_card("NegFill_LowLeft", (-3.2, -2.5, -2.2), (0.0, 0.0, 0.0), 2.8, 1.8)


def make_fresnel_liquid_metal_mat(name, accent_hex, core_darken=0.24, metallic=0.80, roughness=0.045,
                                  coat_rough=0.010, coat_ior=1.65, emission_edge=0.06, anisotropic=0.0):
    base_lin = hex_to_linear_rgb(accent_hex)
    deep_lin = scale_rgb(base_lin, core_darken)
    # Keep highlight saturated — minimal white lift so AgX doesn't desaturate to pastel
    edge_lin = (
        min(1.0, base_lin[0] * 1.12 + 0.01),
        min(1.0, base_lin[1] * 1.12 + 0.01),
        min(1.0, base_lin[2] * 1.12 + 0.01),
    )

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)

    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.location = (-420, 120)
    lw.inputs["Blend"].default_value = 0.35

    # Color transition from rich deep saturated core to blazing accent on curves
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-160, 180)
    ramp.color_ramp.elements[0].position = 0.12
    ramp.color_ramp.elements[0].color = (deep_lin[0], deep_lin[1], deep_lin[2], 1.0)
    e_mid = ramp.color_ramp.elements.new(0.45)
    e_mid.color = (base_lin[0], base_lin[1], base_lin[2], 1.0)
    ramp.color_ramp.elements[2].position = 0.85
    ramp.color_ramp.elements[2].color = (edge_lin[0], edge_lin[1], edge_lin[2], 1.0)

    # Subtle micro roughness breakup (keeps glossy specular mirror feel, zero plastic)
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-680, -180)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-440, -180)
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 3.0
    noise.inputs["Roughness"].default_value = 0.45
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.location = (-180, -180)
    r_map.inputs["From Min"].default_value = 0.3
    r_map.inputs["From Max"].default_value = 0.7
    r_map.inputs["To Min"].default_value = max(0.015, roughness * 0.65)
    r_map.inputs["To Max"].default_value = roughness * 1.45

    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])

    set_bsdf_input(bsdf, "Metallic", metallic)
    set_bsdf_input(bsdf, "IOR", 1.55)
    set_bsdf_input(bsdf, "Specular IOR Level", 0.65)
    set_bsdf_input(bsdf, "Anisotropic", anisotropic)
    set_bsdf_input(bsdf, "Coat Weight", 1.0)
    set_bsdf_input(bsdf, "Coat Roughness", coat_rough)
    set_bsdf_input(bsdf, "Coat IOR", coat_ior)
    set_bsdf_input(bsdf, "Coat Tint", (1.0, 1.0, 1.0, 1.0))

    if emission_edge > 0.0:
        lw_em = nt.nodes.new("ShaderNodeLayerWeight")
        lw_em.location = (-420, -40)
        lw_em.inputs["Blend"].default_value = 0.25
        em_mult = nt.nodes.new("ShaderNodeMath")
        em_mult.operation = "MULTIPLY"
        em_mult.location = (-120, -40)
        em_mult.inputs[1].default_value = emission_edge
        nt.links.new(lw_em.outputs["Fresnel"], em_mult.inputs[0])
        nt.links.new(em_mult.outputs["Value"], bsdf.inputs["Emission Strength"])
        set_bsdf_input(bsdf, "Emission Color", (base_lin[0], base_lin[1], base_lin[2], 1.0))

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_optical_glass_mat(name, accent_hex, absorption_density=4.2):
    base_lin = hex_to_linear_rgb(accent_hex)
    # Slightly richer blue tint for glass surface so thin edges remain electric blue
    surf_tint = (
        min(1.0, base_lin[0] * 0.55 + 0.30),
        min(1.0, base_lin[1] * 0.65 + 0.30),
        min(1.0, base_lin[2] * 0.95 + 0.08),
    )
    vol_color = (
        max(0.015, base_lin[0]),
        max(0.04, base_lin[1]),
        max(0.18, base_lin[2]),
    )

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (560, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 120)
    set_bsdf_input(bsdf, "Base Color", (surf_tint[0], surf_tint[1], surf_tint[2], 1.0))
    set_bsdf_input(bsdf, "Metallic", 0.0)
    set_bsdf_input(bsdf, "Roughness", 0.018)
    set_bsdf_input(bsdf, "IOR", 1.54)
    set_bsdf_input(bsdf, "Transmission Weight", 0.96)
    set_bsdf_input(bsdf, "Specular IOR Level", 0.72)
    set_bsdf_input(bsdf, "Coat Weight", 1.0)
    set_bsdf_input(bsdf, "Coat Roughness", 0.008)
    set_bsdf_input(bsdf, "Coat IOR", 1.62)
    set_bsdf_input(bsdf, "Coat Tint", (0.76, 0.86, 1.0, 1.0))

    # Colored volume absorption gives true thick-crystal sapphire/cobalt depth
    vol = nt.nodes.new("ShaderNodeVolumeAbsorption")
    vol.location = (180, -180)
    vol.inputs["Color"].default_value = (vol_color[0], vol_color[1], vol_color[2], 1.0)
    vol.inputs["Density"].default_value = absorption_density

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    return mat


def build_hero_01_liquid_acid(accent_hex, loop_period):
    """Sculptural twisted molten organic acid-green form + orbiting glossy droplets."""
    pivot = bpy.data.objects.new("Hero_Pivot", None)
    bpy.context.collection.objects.link(pivot)

    def curve_fn(u):
        # Sweeping organic liquid loop with dynamic 3D wave
        R = 0.90 + 0.16 * math.cos(2.0 * u) + 0.09 * math.sin(3.0 * u)
        x = R * math.cos(u)
        y = R * math.sin(u) * 0.92
        z = 0.56 * math.sin(2.0 * u + 0.4) + 0.18 * math.cos(3.0 * u)
        return Vector((x, y, z))

    def radius_fn(u, v):
        # Lush varying molten thickness + helical soft liquid ridges
        swell = 0.34 + 0.125 * math.sin(3.0 * u + 0.6) + 0.055 * math.cos(2.0 * u)
        ridge = 1.0 + 0.16 * math.cos(3.0 * v + 4.0 * u)
        rx = swell * ridge * 1.12
        ry = swell * (1.0 - 0.10 * math.sin(3.0 * v + 4.0 * u)) * 0.92
        return (rx, ry)

    main_obj = make_parallel_transport_tube("Liquid_Acid_Core", curve_fn, radius_fn, u_steps=280, v_steps=56)
    sub = main_obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1

    mat = make_fresnel_liquid_metal_mat(
        "M_Liquid_AcidGreen",
        accent_hex,
        core_darken=0.40,
        metallic=0.58,
        roughness=0.040,
        coat_rough=0.009,
        coat_ior=1.68,
        emission_edge=0.24,
    )
    main_obj.data.materials.append(mat)
    main_obj.parent = pivot

    # 4 glossy orbiting satellite liquid droplets floating clearly around form
    drop_specs = [
        (0.15, 1.36, -0.35, 0.88),
        (0.105, -1.26, -0.25, 0.94),
        (0.125, 0.72, -1.10, -0.92),
        (0.09, -0.82, 0.96, -0.78),
    ]
    for idx, (rad, dx, dy, dz) in enumerate(drop_specs):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=36, v_segments=24, radius=rad)
        mesh = bpy.data.meshes.new(f"Droplet_{idx}_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        d = bpy.data.objects.new(f"Droplet_{idx}", mesh)
        bpy.context.collection.objects.link(d)
        d.location = Vector((dx, dy, dz))
        d.scale = (1.16, 0.94, 0.96)
        d.rotation_euler = (0.4 * idx, 0.6 * idx, 0.9 * idx)
        d.data.materials.append(mat)
        set_smooth(d)
        d.parent = pivot

    # Seamless 5s sculptural rotation
    pivot.rotation_euler = (math.radians(38), math.radians(-18), 0.0)
    pivot.keyframe_insert(data_path="rotation_euler", frame=1)
    pivot.rotation_euler = (math.radians(48), math.radians(-6), math.radians(180))
    pivot.keyframe_insert(data_path="rotation_euler", frame=loop_period // 2 + 1)
    pivot.rotation_euler = (math.radians(38), math.radians(-18), math.radians(360))
    pivot.keyframe_insert(data_path="rotation_euler", frame=loop_period + 1)
    set_linear_or_smooth_fcurves(pivot, "BEZIER")
    return pivot, [main_obj] + [o for o in pivot.children if o.name.startswith("Droplet_")]


def build_hero_02_glass_ring(accent_hex, loop_period):
    """Fluted optical electric-blue crystal glass ring + tilted luminous inner core halo."""
    pivot = bpy.data.objects.new("Hero_Pivot", None)
    bpy.context.collection.objects.link(pivot)

    def curve_fn(u):
        R = 0.96
        return Vector((R * math.cos(u), R * math.sin(u), 0.05 * math.sin(2.0 * u)))

    def radius_fn(u, v):
        flute = 1.0 + 0.095 * math.sin(10.0 * v + 4.0 * u) + 0.035 * math.cos(5.0 * v - 2.0 * u)
        r = 0.36 * flute
        return (r, r * 1.05)

    ring_obj = make_parallel_transport_tube("Glass_Ring_Main", curve_fn, radius_fn, u_steps=260, v_steps=72)
    sub = ring_obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1

    glass_mat = make_optical_glass_mat("M_Glass_ElectricBlue", accent_hex, absorption_density=4.8)
    ring_obj.data.materials.append(glass_mat)
    ring_obj.parent = pivot

    # Sleek metallic-enamel electric-blue inner accent halo
    def halo_curve(u):
        r = 0.60
        return Vector((r * math.cos(u), r * math.sin(u), 0.0))

    halo_obj = make_parallel_transport_tube("Halo_Inner", halo_curve, lambda u, v: (0.042, 0.042), u_steps=160, v_steps=28)
    halo_mat = make_fresnel_liquid_metal_mat(
        "M_Halo_ElectricBlue",
        accent_hex,
        core_darken=0.55,
        metallic=0.92,
        roughness=0.06,
        coat_rough=0.015,
        emission_edge=0.22,
    )
    halo_obj.data.materials.append(halo_mat)
    halo_obj.rotation_euler = (math.radians(52), math.radians(-24), 0.0)
    halo_obj.parent = pivot

    pivot.rotation_euler = (math.radians(58), math.radians(-18), math.radians(12))
    pivot.keyframe_insert(data_path="rotation_euler", frame=1)
    pivot.rotation_euler = (math.radians(46), math.radians(-8), math.radians(192))
    pivot.keyframe_insert(data_path="rotation_euler", frame=loop_period // 2 + 1)
    pivot.rotation_euler = (math.radians(58), math.radians(-18), math.radians(372))
    pivot.keyframe_insert(data_path="rotation_euler", frame=loop_period + 1)
    set_linear_or_smooth_fcurves(pivot, "BEZIER")

    # Independent counter-tilt animation on inner halo
    halo_obj.keyframe_insert(data_path="rotation_euler", frame=1)
    halo_obj.rotation_euler = (math.radians(52), math.radians(-24), math.radians(-360))
    halo_obj.keyframe_insert(data_path="rotation_euler", frame=loop_period + 1)
    set_linear_or_smooth_fcurves(halo_obj, "LINEAR")

    return pivot, [ring_obj, halo_obj]


def build_hero_03_red_ribbon(accent_hex, loop_period):
    """Bold sculptural seamless twisted liquid-metal crimson infinity wave ribbon."""
    pivot = bpy.data.objects.new("Hero_Pivot", None)
    bpy.context.collection.objects.link(pivot)

    def curve_fn(u):
        # Smooth, wide non-pinching 3D infinity wave loop
        x = 1.02 * math.sin(u)
        y = 0.50 * math.sin(2.0 * u)
        z = 0.72 * math.cos(u) + 0.16 * math.cos(3.0 * u)
        return Vector((x, y, z))

    # Build twist-free holonomy-closed parallel-transport frame + smooth integer twist (2*u)
    u_steps, v_steps = 320, 56
    pts = [curve_fn(2.0 * math.pi * i / u_steps) for i in range(u_steps)]
    tangents = [(pts[(i + 1) % u_steps] - pts[(i - 1) % u_steps]).normalized() for i in range(u_steps)]
    up = Vector((0.0, 1.0, 0.0))
    normals = [(tangents[0].cross(up)).normalized()]
    for i in range(1, u_steps):
        t_prev, t_curr = tangents[i - 1], tangents[i]
        axis = t_prev.cross(t_curr)
        if axis.length < 1e-7:
            normals.append(normals[-1].copy())
        else:
            axis.normalize()
            ang = math.acos(max(-1.0, min(1.0, t_prev.dot(t_curr))))
            n = (Matrix.Rotation(ang, 3, axis) @ normals[-1]).normalized()
            n = (n - t_curr * n.dot(t_curr)).normalized()
            normals.append(n)

    # Holonomy loop closure so u=0 and u=2pi match seamlessly
    t0, t_last = tangents[0], tangents[-1]
    ax_wrap = t_last.cross(t0)
    if ax_wrap.length >= 1e-7:
        ax_wrap.normalize()
        ang_w = math.acos(max(-1.0, min(1.0, t_last.dot(t0))))
        n_wrap = (Matrix.Rotation(ang_w, 3, ax_wrap) @ normals[-1]).normalized()
    else:
        n_wrap = normals[-1].copy()
    n_wrap = (n_wrap - t0 * n_wrap.dot(t0)).normalized()
    twist_err = math.acos(max(-1.0, min(1.0, normals[0].dot(n_wrap))))
    if (n_wrap.cross(normals[0])).dot(t0) < 0:
        twist_err = -twist_err
    for i in range(u_steps):
        frac = i / float(u_steps)
        normals[i] = (Matrix.Rotation(twist_err * frac, 3, tangents[i]) @ normals[i]).normalized()

    bm = bmesh.new()
    rings = []
    for i in range(u_steps):
        u = 2.0 * math.pi * i / u_steps
        p, t, n = pts[i], tangents[i], normals[i]
        b = (t.cross(n)).normalized()
        # Integer multiple 2*u guarantees exact seamless closure with zero kink
        twist = 2.0 * u
        nt_rot = n * math.cos(twist) + b * math.sin(twist)
        bt_rot = -n * math.sin(twist) + b * math.cos(twist)
        w = 0.275 + 0.035 * math.cos(2.0 * u)
        h = 0.145 + 0.02 * math.sin(2.0 * u)
        ring = []
        for j in range(v_steps):
            v = 2.0 * math.pi * j / v_steps
            cv, sv = math.cos(v), math.sin(v)
            px = math.copysign(abs(cv) ** 0.78, cv) * w
            py = math.copysign(abs(sv) ** 0.78, sv) * h
            ring.append(bm.verts.new(p + nt_rot * px + bt_rot * py))
        rings.append(ring)

    for i in range(u_steps):
        r0, r1 = rings[i], rings[(i + 1) % u_steps]
        for j in range(v_steps):
            jn = (j + 1) % v_steps
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Red_Ribbon_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    ribbon_obj = bpy.data.objects.new("Red_Ribbon_Main", mesh)
    bpy.context.collection.objects.link(ribbon_obj)
    set_smooth(ribbon_obj)
    sub = ribbon_obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1

    red_mat = make_fresnel_liquid_metal_mat(
        "M_Anodized_Crimson",
        accent_hex,
        core_darken=0.30,
        metallic=0.78,
        roughness=0.048,
        coat_rough=0.010,
        coat_ior=1.64,
        emission_edge=0.11,
        anisotropic=0.18,
    )
    ribbon_obj.data.materials.append(red_mat)
    ribbon_obj.parent = pivot

    pivot.rotation_euler = (math.radians(16), math.radians(-18), math.radians(-24))
    pivot.keyframe_insert(data_path="rotation_euler", frame=1)
    pivot.rotation_euler = (math.radians(26), math.radians(-6), math.radians(156))
    pivot.keyframe_insert(data_path="rotation_euler", frame=loop_period // 2 + 1)
    pivot.rotation_euler = (math.radians(16), math.radians(-18), math.radians(336))
    pivot.keyframe_insert(data_path="rotation_euler", frame=loop_period + 1)
    set_linear_or_smooth_fcurves(pivot, "BEZIER")

    return pivot, [ribbon_obj]


def build_hero_04_violet_knot(accent_hex, loop_period):
    """Sculptural (2, 3) trefoil torus knot in glossy dichroic amethyst-violet."""
    pivot = bpy.data.objects.new("Hero_Pivot", None)
    bpy.context.collection.objects.link(pivot)

    def curve_fn(u):
        x = (math.sin(u) + 2.0 * math.sin(2.0 * u)) * 0.42
        y = (math.cos(u) - 2.0 * math.cos(2.0 * u)) * 0.42
        z = -math.sin(3.0 * u) * 0.44
        return Vector((x, y, z))

    def radius_fn(u, v):
        flute = 1.0 + 0.055 * math.cos(6.0 * v + 3.0 * u)
        r = 0.275 * flute
        return (r, r)

    knot_obj = make_parallel_transport_tube("Violet_Knot_Main", curve_fn, radius_fn, u_steps=360, v_steps=56)
    sub = knot_obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1

    # AgX matrix rotates pure violet slightly toward indigo-blue; compensate hue slightly warmer
    # so rendered pixels visually match Figma token #7B2FFF side-by-side.
    base_lin = hex_to_linear_rgb(accent_hex)
    comp_hex = "#{:02X}{:02X}{:02X}".format(
        min(255, int(round((min(1.0, base_lin[0] * 1.48) ** (1 / 2.2)) * 255))),
        min(255, int(round((max(0.0, base_lin[1] * 0.72) ** (1 / 2.2)) * 255))),
        min(255, int(round((min(1.0, base_lin[2] * 0.88) ** (1 / 2.2)) * 255))),
    )
    print(f"[AGX_COMP] scene=04 token={accent_hex} -> blender_mat={comp_hex}")
    violet_mat = make_fresnel_liquid_metal_mat(
        "M_Dichroic_Amethyst",
        comp_hex,
        core_darken=0.38,
        metallic=0.60,
        roughness=0.036,
        coat_rough=0.008,
        coat_ior=1.72,
        emission_edge=0.09,
    )

    knot_obj.data.materials.append(violet_mat)
    knot_obj.parent = pivot

    pivot.rotation_euler = (math.radians(22), math.radians(16), math.radians(18))
    pivot.keyframe_insert(data_path="rotation_euler", frame=1)
    pivot.rotation_euler = (math.radians(32), math.radians(6), math.radians(198))
    pivot.keyframe_insert(data_path="rotation_euler", frame=loop_period // 2 + 1)
    pivot.rotation_euler = (math.radians(22), math.radians(16), math.radians(378))
    pivot.keyframe_insert(data_path="rotation_euler", frame=loop_period + 1)
    set_linear_or_smooth_fcurves(pivot, "BEZIER")

    return pivot, [knot_obj]


def set_linear_or_smooth_fcurves(obj, interp="BEZIER"):
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def setup_auto_camera(objs, loop_period, sample_frames=(1, 22, 45, 75, 110)):
    cam_data = bpy.data.cameras.new("HeroCam")
    cam_data.lens = 85.0
    cam_data.sensor_width = 36.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("HeroCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    scene = bpy.context.scene
    tan_half_fov = (cam_data.sensor_width * 0.5) / cam_data.lens
    target_half = 0.395  # 79% frame coverage max -> >=10.5% clean margin every side

    # Collect sampled world-space vertices across loop frames
    all_pts = []
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    for f in sample_frames:
        scene.frame_set(f)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for o in objs:
            eval_o = o.evaluated_get(depsgraph)
            me = eval_o.to_mesh()
            mw = eval_o.matrix_world
            step = max(1, len(me.vertices) // 600)
            for idx in range(0, len(me.vertices), step):
                wp = mw @ me.vertices[idx].co
                all_pts.append(wp)
                min_v.x = min(min_v.x, wp.x)
                min_v.y = min(min_v.y, wp.y)
                min_v.z = min(min_v.z, wp.z)
                max_v.x = max(max_v.x, wp.x)
                max_v.y = max(max_v.y, wp.y)
                max_v.z = max(max_v.z, wp.z)
            eval_o.to_mesh_clear()

    center = (min_v + max_v) * 0.5
    # Exact perspective camera distance along -Y so max(|x-cx|, |z-cz|) / (d * tan_half_fov) <= target_half
    cam_dist = 4.0
    for _ in range(12):
        max_ndc = 0.0
        for p in all_pts:
            depth = max(0.1, p.y - (center.y - cam_dist))
            rx = abs(p.x - center.x) / (depth * tan_half_fov)
            rz = abs(p.z - center.z) / (depth * tan_half_fov)
            m = max(rx, rz)
            if m > max_ndc:
                max_ndc = m
        cam_dist *= (max_ndc / (target_half * 2.0))

    cam_obj.location = center + Vector((0.0, -cam_dist, 0.0))
    direction = center - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    print(f"[CAMERA] dist={cam_dist:.3f} pts={len(all_pts)} center={tuple(round(v, 3) for v in center)}")
    return cam_obj


def configure_cycles(res: int, samples: int, device: str, transparent: bool = True):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15

    # Color management: AgX
    scene.display_settings.display_device = "sRGB"
    scene.view_settings.view_transform = "AgX"
    for look_candidate in ("AgX - Medium High Contrast", "AgX - Punchy", "None"):
        try:
            scene.view_settings.look = look_candidate
            break
        except TypeError:
            continue
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    cycles = scene.cycles
    cycles.samples = samples
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.025
    cycles.max_bounces = 12
    cycles.diffuse_bounces = 4
    cycles.glossy_bounces = 8
    cycles.transmission_bounces = 12
    cycles.transparent_max_bounces = 8
    cycles.volume_bounces = 2
    cycles.sample_clamp_indirect = 10.0
    cycles.use_denoising = True

    if device in ("OPTIX", "CUDA"):
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = device
        prefs.get_devices()
        enabled_any = False
        for d in prefs.devices:
            if d.type == device:
                d.use = True
                enabled_any = True
            else:
                d.use = False
        if enabled_any:
            cycles.device = "GPU"
            cycles.denoiser = "OPTIX" if device == "OPTIX" else "OPENIMAGEDENOISE"
        else:
            print(f"[WARN] No {device} device found; falling back to CPU.")
            cycles.device = "CPU"
            cycles.denoiser = "OPENIMAGEDENOISE"
    else:
        cycles.device = "CPU"
        cycles.denoiser = "OPENIMAGEDENOISE"
    cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"


def parse_range(s: str):
    if "-" in s:
        a, b = s.split("-", 1)
        return list(range(int(a), int(b) + 1))
    return [int(s)]


def run_scene(scene_cfg, args):
    clear_scene()
    build_world_and_lighting(scene_cfg, args.hdri)

    ht = scene_cfg["heroType"]
    accent = scene_cfg["accent"]
    if ht == "liquid_acid_green":
        _, objs = build_hero_01_liquid_acid(accent, args.loop_period)
    elif ht == "glass_blue_ring":
        _, objs = build_hero_02_glass_ring(accent, args.loop_period)
    elif ht == "metallic_red_ribbon":
        _, objs = build_hero_03_red_ribbon(accent, args.loop_period)
    elif ht == "violet_torus_knot":
        _, objs = build_hero_04_violet_knot(accent, args.loop_period)
    else:
        raise ValueError(f"Unknown heroType: {ht}")

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = args.loop_period
    setup_auto_camera(objs, args.loop_period)
    configure_cycles(args.res, args.samples, args.device, transparent=True)

    out_dir = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.save_blend:
        blend_path = out_dir / f"hero_{scene_cfg['id']}.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"[SAVED] {blend_path}")

    if args.mode == "still":
        f = args.frame
        bpy.context.scene.frame_set(f)
        out_file = out_dir / f"{args.prefix}{scene_cfg['id']}.png"
        bpy.context.scene.render.filepath = str(out_file)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(f"[RENDERED] scene={scene_cfg['id']} frame={f} res={args.res} samples={args.samples} device={bpy.context.scene.cycles.device} sec={dt:.2f} file={out_file}")
    else:
        scene_out = out_dir / f"loop_{scene_cfg['id']}"
        scene_out.mkdir(parents=True, exist_ok=True)
        frames = parse_range(args.frames)
        t0 = time.time()
        for f in frames:
            out_file = scene_out / f"f_{f:04d}.png"
            if out_file.exists() and out_file.stat().st_size > 1000:
                print(f"[SKIP] {out_file}")
                continue
            bpy.context.scene.frame_set(f)
            bpy.context.scene.render.filepath = str(out_file)
            bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        print(f"[LOOP_DONE] scene={scene_cfg['id']} frames={len(frames)} sec={dt:.2f} dir={scene_out}")


def main():
    args = parse_args()
    with open(args.tokens, "r", encoding="utf-8") as fh:
        tokens = json.load(fh)
    scenes = tokens["scenes"]
    if args.scene != "all":
        target = f"{int(args.scene):02d}"
        scenes = [s for s in scenes if s["id"] == target]
        if not scenes:
            raise ValueError(f"Scene {args.scene} not found in tokens.json")
    for s in scenes:
        run_scene(s, args)


if __name__ == "__main__":
    main()
