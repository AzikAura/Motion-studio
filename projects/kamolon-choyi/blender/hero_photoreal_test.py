"""Kamolon Choyi photoreal hero-frame test (strawberry puree pour).

Built on blender-photoreal-product kit. Judged by qa-rubric.md, not by
code completion. Local CPU: low-res lookdev only. Final hero on Colab.

Usage:
  blender -b --factory-startup --python hero_photoreal_test.py -- \
      --samples 64 --res 540x960 --out /tmp/hero.png
"""
import argparse
import math
import os
import random
import sys

import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.append(os.path.join(
    ROOT, ".agents", "skills", "blender-photoreal-product", "scripts"))
import photoreal_kit as pk  # noqa: E402

random.seed(11)
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
LIB = os.path.join(ROOT, "assets", "cc0")  # fetch_cc0_assets.py output


def lathe(name, profile, material, seg=72, loc=(0, 0, 0)):
    verts, faces = [], []
    for r, z in profile:
        for i in range(seg):
            a = 2 * math.pi * i / seg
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
    for p in me.polygons:
        p.use_smooth = True
    return ob


def tube(name, pts, radius, material, radii=None):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 5
    cu.resolution_u = 24
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, pts)):
        bp.co = p
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
        if radii:
            bp.radius = radii[i]
    ob = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(ob)
    if material:
        cu.materials.append(material)
    return ob


def sphere(name, loc, scale, material, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=seg, ring_count=max(8, seg // 2), location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    if material:
        ob.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return ob


def leaf(name, loc, size, rot, material):
    # Pointed-oval leaf with folded center vein.
    verts, faces = [], []
    rows = 9
    for j in range(rows):
        t = j / (rows - 1)
        w = size * 0.42 * math.sin(math.pi * (0.12 + 0.82 * t))
        y = (t - 0.5) * size * 2
        fold = size * 0.16 * math.sin(math.pi * t)
        verts += [(-w, y, 0), (0, y, fold), (w, y, 0)]
    for j in range(rows - 1):
        a = j * 3
        faces += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    me.materials.append(material)
    for p in me.polygons:
        p.use_smooth = True
    sol = ob.modifiers.new("sol", 'SOLIDIFY')
    sol.thickness = 0.0006
    return ob


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)

    glass = pk.glass("teapot_glass", tint=(0.99, 0.97, 0.94), roughness=0.03)
    amber_glass = pk.glass("amber_glass", tint=(0.96, 0.88, 0.74), roughness=0.06)
    gold = pk.gold()
    steel = pk.brushed_steel()
    tea = pk.liquid("amber_tea", (0.48, 0.18, 0.03), transmission=0.65,
                    roughness=0.06, sss=0.25)
    puree = pk.puree()
    mint_mat = pk.principled("mint", (0.04, 0.30, 0.08), roughness=0.55,
                             sss=0.35, sss_color=(0.08, 0.45, 0.12),
                             noise_rough=0.12, noise_scale=30.0, bump=0.3)
    peel = pk.principled("orange_peel", (0.85, 0.38, 0.03), roughness=0.55,
                         sss=0.25, sss_color=(0.8, 0.3, 0.03),
                         noise_rough=0.15, noise_scale=45.0, bump=0.5)
    berry = pk.principled("strawberry", (0.62, 0.04, 0.06), roughness=0.28,
                          sss=0.4, sss_color=(0.75, 0.08, 0.07),
                          noise_rough=0.08, noise_scale=35.0, bump=0.35)

    # Real CC0 PBR set (library), procedural only as fallback.
    if os.path.isdir(LIB):
        counter_mat = pk.pbr_material(
            "counter_kitchen_wood", os.path.join(LIB, "kitchen_wood"),
            "kitchen_wood", scale=3.0, roughness_mult=0.85)
        pk.cafe_set(counter_mat=counter_mat)
        wall = bpy.data.objects.get("cafe_wall")
        if wall:
            wall.data.materials.clear()
            wall.data.materials.append(pk.pbr_material(
                "wall_clay_plaster", os.path.join(LIB, "clay_plaster"),
                "clay_plaster", scale=2.0))
        # Real scanned models for set dressing (defocused background).
        pk.append_model(
            os.path.join(LIB, "wine_bottles_01", "wine_bottles_01_2k.blend"),
            loc=(-0.55, 1.24, 0.44), scale=0.85)
        pk.append_model(
            os.path.join(LIB, "wine_bottles_01", "wine_bottles_01_2k.blend"),
            loc=(0.35, 1.24, 0.76), scale=0.8, rot_z=0.4)
        pk.append_model(
            os.path.join(LIB, "lemon", "lemon_2k.blend"),
            loc=(0.24, -0.16, 0.0), scale=1.0, rot_z=0.7)
        pk.append_model(
            os.path.join(LIB, "tea_set_01", "tea_set_01_2k.blend"),
            object_names=["tea_set_01_cup_small_01",
                          "tea_set_01_saucer_circular_03"],
            loc=(-0.27, -0.14, 0.0), scale=0.9, rot_z=-0.5)
        pk.relink_missing_textures([LIB])
    else:
        pk.cafe_set()

    # Teapot body with real wall thickness (outer -> rim -> inner profile).
    body_profile = [
        (0.001, 0.004), (0.045, 0.004), (0.072, 0.010), (0.086, 0.038),
        (0.090, 0.080), (0.086, 0.118), (0.072, 0.148), (0.063, 0.164),
        (0.062, 0.172), (0.057, 0.172), (0.057, 0.152), (0.068, 0.138),
        (0.080, 0.112), (0.084, 0.078), (0.080, 0.040), (0.066, 0.016),
        (0.040, 0.011), (0.001, 0.011),
    ]
    body = lathe("teapot_body", body_profile, glass)
    try:
        body.visible_shadow = True
    except Exception:
        pass

    # Liquid volume + meniscus + ripple rings at pour impact.
    liquid_profile = [
        (0.001, 0.013), (0.040, 0.013), (0.064, 0.018), (0.078, 0.042),
        (0.082, 0.078), (0.079, 0.104), (0.001, 0.106),
    ]
    lathe("tea_liquid", liquid_profile, tea)
    for i, r in enumerate((0.012, 0.024, 0.038)):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=48, minor_segments=8, major_radius=r,
            minor_radius=0.0012, location=(-0.018, -0.010, 0.1075))
        ring = bpy.context.object
        ring.name = f"ripple_{i}"
        ring.scale.z = 0.35
        ring.data.materials.append(puree if i == 0 else tea)

    # Spout (tapered lathe, rotated) and handle (amber glass tube).
    spout_profile = [(0.026, 0), (0.024, 0.03), (0.020, 0.065),
                     (0.019, 0.085), (0.016, 0.085), (0.017, 0.06),
                     (0.020, 0.025), (0.022, 0.0)]
    spout = lathe("spout", spout_profile, amber_glass, seg=48)
    spout.location = (-0.082, 0, 0.088)
    spout.rotation_euler = (0, math.radians(52), 0)
    tube("handle", [(0.068, 0, 0.150), (0.125, 0, 0.148), (0.148, 0, 0.095),
                    (0.128, 0, 0.045), (0.082, 0, 0.040)], 0.0075, amber_glass)

    # Lid resting on counter, right foreground: gold disc + crystal knob.
    lid_profile = [(0.001, 0.010), (0.045, 0.010), (0.062, 0.006),
                   (0.064, 0.0), (0.001, 0.0)]
    lid = lathe("lid", lid_profile, gold, seg=64, loc=(0.135, -0.085, 0.002))
    lid.rotation_euler = (math.radians(6), math.radians(-4), 0)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=24, radius=0.008, depth=0.018, location=(0.135, -0.085, 0.020))
    stem = bpy.context.object
    stem.name = "knob_stem"
    stem.data.materials.append(gold)
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=2, radius=0.016, location=(0.135, -0.085, 0.042))
    knob = bpy.context.object
    knob.name = "crystal_knob"
    knob.data.materials.append(pk.glass("crystal", roughness=0.02))
    for p in knob.data.polygons:
        p.use_smooth = False

    # Orange slices inside, textured face + peel rim.
    slice_tex_path = os.path.join(PROJECT, "orange_slice.png")
    face_mat = bpy.data.materials.new("orange_face")
    face_mat.use_nodes = True
    bsdf = face_mat.node_tree.nodes["Principled BSDF"]
    pk._set(bsdf, "Roughness", 0.42)
    pk._set(bsdf, "Subsurface Weight", 0.3)
    if os.path.exists(slice_tex_path):
        img = bpy.data.images.load(slice_tex_path)
        tex = face_mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        face_mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        pk._set(bsdf, "Base Color", (0.95, 0.45, 0.05, 1))
    for i, (x, y, z, tilt, spin) in enumerate([
            (-0.038, -0.045, 0.072, 78, 0.4),
            (0.042, -0.040, 0.092, 84, -0.5),
            (0.002, -0.058, 0.045, 70, 1.1)]):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=48, radius=0.034, depth=0.007, location=(x, y, z),
            rotation=(math.radians(tilt), 0, spin))
        sl = bpy.context.object
        sl.name = f"orange_slice_{i}"
        sl.data.materials.append(face_mat)
        bpy.ops.mesh.primitive_torus_add(
            major_segments=48, minor_segments=10, major_radius=0.034,
            minor_radius=0.0030, location=(x, y, z),
            rotation=(math.radians(tilt), 0, spin))
        rim = bpy.context.object
        rim.name = f"orange_rim_{i}"
        rim.data.materials.append(peel)

    # Mint leaves + strawberry chunks inside/front.
    for i, (x, y, z, rx, rz) in enumerate([
            (-0.055, -0.038, 0.098, 1.1, 0.6), (0.055, -0.045, 0.068, 1.3, -0.8),
            (0.018, -0.062, 0.088, 0.9, 2.2), (-0.020, -0.060, 0.052, 1.4, 1.4),
            (0.062, -0.020, 0.105, 1.0, -2.0)]):
        leaf(f"mint_{i}", (x, y, z), 0.020, (rx, 0.2, rz), mint_mat)
    for i in range(7):
        a = random.uniform(-1.1, 1.1)
        r = random.uniform(0.025, 0.062)
        sphere(f"berry_{i}",
               (r * math.sin(a), -abs(r * math.cos(a)) * 0.75,
                random.uniform(0.030, 0.095)),
               (0.009, 0.007, 0.011), berry, seg=18)

    # Condensation droplets on front outer wall.
    drop_mat = pk.glass("condensation", roughness=0.08)
    for i in range(60):
        a = random.uniform(-1.15, 1.15)  # front hemisphere (camera at -Y)
        z = random.uniform(0.035, 0.155)
        r_body = 0.090 - 0.16 * max(0.0, z - 0.09) ** 1.2
        x = r_body * math.sin(a)
        y = -r_body * math.cos(a) - 0.0008
        s = random.uniform(0.00035, 0.0011)
        sphere(f"drop_{i}", (x, y, z), (s, s * 0.55, s * 1.25), drop_mat, seg=10)

    # Jigger above-left, tilted, puree surface visible in upper cone.
    jigger = bpy.data.objects.new("jigger_root", None)
    bpy.context.collection.objects.link(jigger)
    jigger.location = (-0.070, -0.035, 0.270)
    jigger.rotation_euler = (math.radians(10), math.radians(48), math.radians(0))
    upper = lathe("jigger_upper",
                  [(0.004, 0), (0.030, 0.052), (0.032, 0.056),
                   (0.028, 0.056), (0.003, 0.004)], steel, seg=56)
    lower = lathe("jigger_lower",
                  [(0.003, -0.004), (0.021, -0.040), (0.022, -0.044),
                   (0.019, -0.044), (0.002, -0.008)], steel, seg=56)
    band = lathe("jigger_band",
                 [(0.009, -0.006), (0.010, 0.0), (0.009, 0.006)], steel, seg=40)
    puree_top = lathe("jigger_puree",
                      [(0.001, 0.028), (0.017, 0.028), (0.019, 0.033),
                       (0.001, 0.034)], puree, seg=48)
    for ob in (upper, lower, band, puree_top):
        ob.parent = jigger

    # Puree stream: jigger lip -> impact point, thick, continuous, tapered.
    tube("puree_stream",
         [(-0.027, -0.034, 0.301), (-0.024, -0.028, 0.252),
          (-0.027, -0.020, 0.198), (-0.020, -0.013, 0.148),
          (-0.018, -0.010, 0.108)],
         0.0029, puree, radii=[1.30, 1.02, 0.86, 0.76, 0.95])
    # Splash crown + droplets.
    bpy.ops.mesh.primitive_torus_add(
        major_segments=40, minor_segments=10, major_radius=0.010,
        minor_radius=0.0032, location=(-0.018, -0.010, 0.110))
    crown = bpy.context.object
    crown.name = "splash_crown"
    crown.scale.z = 0.55
    crown.data.materials.append(puree)
    for i in range(16):
        a = random.uniform(0, 2 * math.pi)
        r = random.uniform(0.008, 0.030)
        s = random.uniform(0.0012, 0.0032)
        sphere(f"splash_{i}",
               (-0.018 + r * math.cos(a), -0.010 + r * math.sin(a) * 0.7,
                0.110 + random.uniform(0.002, 0.020)),
               (s, s, s * 1.3), puree, seg=12)

    # Steam: volumetric wisps above opening, backlit.
    steam_mat = bpy.data.materials.new("steam_volume")
    steam_mat.use_nodes = True
    nt = steam_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.96, 0.94, 0.92, 1)
    vol.inputs["Density"].default_value = 0.7
    if "Anisotropy" in vol.inputs:
        vol.inputs["Anisotropy"].default_value = 0.35
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 5.0
    noise.inputs["Detail"].default_value = 5.0
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.42
    ramp.inputs["From Max"].default_value = 0.92
    ramp.inputs["To Min"].default_value = 0.0
    ramp.inputs["To Max"].default_value = 0.45
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], vol.inputs["Density"])
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    for i, (x, y, z, sx, sz) in enumerate([
            (0.0, 0.02, 0.27, 0.032, 0.09), (0.035, 0.04, 0.33, 0.040, 0.11),
            (-0.035, 0.03, 0.31, 0.028, 0.10), (0.01, 0.06, 0.41, 0.050, 0.13)]):
        wisp = sphere(f"steam_{i}", (x, y, z), (sx, sx * 0.8, sz), steam_mat, seg=24)
        wisp.visible_shadow = False

    # Fresh garnish on counter: orange half + mint sprig (foreground depth).
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=36, ring_count=18, radius=0.042, location=(-0.155, -0.115, 0.030))
    half = bpy.context.object
    half.name = "orange_half"
    half.scale = (1, 1, 0.72)
    half.rotation_euler = (math.radians(24), 0, math.radians(-18))
    half.data.materials.append(peel)
    bpy.ops.object.shade_smooth()
    leaf("mint_counter_1", (-0.105, -0.135, 0.006), 0.024,
         (0, 0, 0.7), mint_mat)
    leaf("mint_counter_2", (-0.088, -0.128, 0.006), 0.020,
         (0, 0, -0.5), mint_mat)

    pk.backlit_steam_rig(target=(0, 0, 0.14), scale=0.62)
    pk.product_camera(loc=(0.15, -0.74, 0.30), target=(-0.01, 0, 0.152),
                      lens=64, fstop=4.0)
    return bpy.context.scene


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res", default="540x960")
    ap.add_argument("--out", default="/tmp/kamolon_hero.png")
    args = ap.parse_args(argv)
    res_x, res_y = (int(v) for v in args.res.lower().split("x"))
    build()
    pk.cycles_hero(samples=args.samples, res_x=res_x, res_y=res_y,
                   adaptive=0.03 if args.samples < 128 else 0.015)
    hdri = os.path.join(LIB, "comfy_cafe_2k.hdr")
    if os.path.exists(hdri):
        pk.hdri_world(hdri, strength=0.4, rotation_z=0.6)
    sc = bpy.context.scene
    sc.render.filepath = args.out
    sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    print(f"HERO_DONE {args.out} {res_x}x{res_y} samples={args.samples}")


if __name__ == "__main__":
    main()
