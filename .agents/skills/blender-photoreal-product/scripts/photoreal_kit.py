"""Photoreal product kit for Motion Studio (Blender bpy helpers).

Import from a scene script:
    import sys; sys.path.append('.agents/skills/blender-photoreal-product/scripts')
    import photoreal_kit as pk

Presets are a floor, not a finish: tune to Aura's reference, then judge
with references/qa-rubric.md. Blender 4.x/5.x tolerant input setting.
"""
import math
import bpy
from mathutils import Vector


def _set(bsdf, name, value):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def principled(name, color=(1, 1, 1), roughness=0.4, metallic=0.0,
               transmission=0.0, ior=1.45, alpha=1.0, sss=0.0,
               sss_color=None, emission=None, emission_strength=0.0,
               noise_rough=0.0, noise_scale=8.0, bump=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    _set(b, "Base Color", (*color, 1))
    _set(b, "Roughness", roughness)
    _set(b, "Metallic", metallic)
    _set(b, "Transmission Weight", transmission)
    _set(b, "Transmission", transmission)
    _set(b, "IOR", ior)
    _set(b, "Alpha", alpha)
    _set(b, "Subsurface Weight", sss)
    _set(b, "Subsurface", sss)
    if sss_color:
        _set(b, "Subsurface Radius", tuple(c * 0.01 for c in sss_color[:3]))
    if emission:
        _set(b, "Emission Color", (*emission, 1))
        _set(b, "Emission", (*emission, 1))
        _set(b, "Emission Strength", emission_strength)
    if noise_rough or bump:
        tex = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 4.0
        nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
        if noise_rough:
            ramp = nt.nodes.new("ShaderNodeMapRange")
            ramp.inputs["From Min"].default_value = 0.25
            ramp.inputs["From Max"].default_value = 0.85
            ramp.inputs["To Min"].default_value = max(0.0, roughness - noise_rough)
            ramp.inputs["To Max"].default_value = min(1.0, roughness + noise_rough)
            nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
            nt.links.new(ramp.outputs["Result"], b.inputs["Roughness"])
        if bump:
            bn = nt.nodes.new("ShaderNodeBump")
            bn.inputs["Strength"].default_value = bump
            bn.inputs["Distance"].default_value = 0.002
            nt.links.new(noise.outputs["Fac"], bn.inputs["Height"])
            nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    if alpha < 1.0:
        try:
            m.surface_render_method = 'DITHERED'
        except Exception:
            pass
    return m


def glass(name="glass", tint=(0.98, 0.99, 1.0), roughness=0.05):
    return principled(name, tint, roughness=roughness, transmission=1.0,
                      ior=1.5, noise_rough=0.04, noise_scale=18.0, bump=0.15)


def liquid(name, color, transmission=0.85, roughness=0.08, sss=0.0):
    return principled(name, color, roughness=roughness,
                      transmission=transmission, ior=1.33, sss=sss,
                      sss_color=(0.6, 0.15, 0.05))


def puree(name="strawberry_puree"):
    return principled(name, (0.40, 0.012, 0.028), roughness=0.22,
                      transmission=0.15, ior=1.35, sss=0.45,
                      sss_color=(0.7, 0.08, 0.06),
                      noise_rough=0.08, noise_scale=22.0, bump=0.25)


def brushed_steel(name="brushed_steel"):
    return principled(name, (0.72, 0.74, 0.78), roughness=0.32, metallic=1.0,
                      noise_rough=0.12, noise_scale=60.0, bump=0.08)


def gold(name="gold"):
    return principled(name, (0.83, 0.60, 0.20), roughness=0.24, metallic=1.0,
                      noise_rough=0.07, noise_scale=40.0, bump=0.05)


def wood_counter(name="wood_counter"):
    """Procedural fallback; prefer CC0 PBR texture set when available."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    _set(b, "Roughness", 0.52)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0, 6.0, 1.0)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.inputs["Scale"].default_value = 3.0
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.09, 0.045, 0.018, 1)
    ramp.color_ramp.elements[1].color = (0.27, 0.15, 0.07, 1)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 14.0
    bn = nt.nodes.new("ShaderNodeBump")
    bn.inputs["Strength"].default_value = 0.25
    bn.inputs["Distance"].default_value = 0.003
    nt.links.new(tex.outputs["Object"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bn.inputs["Height"])
    nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    return m


def _look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def area_light(name, loc, energy, size_x, size_y, color=(1, 0.92, 0.82),
               target=(0, 0, 0.15)):
    li = bpy.data.lights.new(name, 'AREA')
    li.energy = energy
    li.shape = 'RECTANGLE'
    li.size = size_x
    li.size_y = size_y
    li.color = color
    ob = bpy.data.objects.new(name, li)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    _look_at(ob, target)
    return ob


def bounce_card(name, loc, size, color=(1, 1, 1), emission=0.0,
                target=(0, 0, 0.15)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = (size[0] / 2, size[1] / 2, 1)
    mat = principled(name + "_mat", color, roughness=0.9,
                     emission=color if emission else None,
                     emission_strength=emission)
    ob.data.materials.append(mat)
    _look_at(ob, target)
    ob.visible_camera = emission > 0
    return ob


def cafe_window_rig(target=(0, 0, 0.15), scale=1.0):
    """Warm cafe window key + strip rim + fill. Units ~meters, product at origin."""
    s = scale
    area_light("key_softbox", (-0.85*s, -0.75*s, 0.85*s), 14, 0.9*s, 1.3*s,
               (1, 0.90, 0.78), target)
    area_light("strip_rim", (0.75*s, 0.55*s, 0.75*s), 10, 0.12*s, 1.1*s,
               (1, 0.95, 0.88), target)
    area_light("top_soft", (0.1*s, -0.25*s, 1.25*s), 5, 0.8*s, 0.8*s,
               (1, 0.94, 0.86), target)
    bounce_card("fill_card", (0.85*s, -0.65*s, 0.35*s), (0.8*s, 1.0*s),
                (0.92, 0.94, 0.98), emission=0.15, target=target)
    bounce_card("black_card", (-0.95*s, 0.35*s, 0.4*s), (0.6*s, 1.0*s),
                (0.02, 0.02, 0.02), emission=0.0, target=target)


def backlit_steam_rig(target=(0, 0, 0.25), scale=1.0):
    cafe_window_rig(target=target, scale=scale)
    s = scale
    area_light("steam_back", (0.15*s, 0.85*s, 0.65*s), 16, 0.5*s, 0.7*s,
               (1, 0.88, 0.72), target)


def cafe_set(counter_mat=None, width=3.2, depth=2.4, shelf_z=(0.42, 0.74),
             seed=7):
    """Counter + defocused shelves/bottles/practicals. Product sits at origin, counter top z=0."""
    import random
    rnd = random.Random(seed)
    if counter_mat is None:
        counter_mat = wood_counter()
    bpy.ops.mesh.primitive_cube_add(location=(0, 0.25, -0.06))
    counter = bpy.context.object
    counter.name = "counter"
    counter.scale = (width/2, depth/2, 0.06)
    counter.data.materials.append(counter_mat)
    bev = counter.modifiers.new("bev", 'BEVEL')
    bev.width = 0.008
    bev.segments = 2

    wall_mat = principled("cafe_wall", (0.21, 0.14, 0.09), roughness=0.92,
                          noise_rough=0.05, noise_scale=5.0, bump=0.2)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 1.45, 0.75))
    wall = bpy.context.object
    wall.name = "cafe_wall"
    wall.scale = (2.4, 1.1, 1)
    wall.rotation_euler = (math.radians(90), 0, 0)
    wall.data.materials.append(wall_mat)

    shelf_mat = principled("shelf_wood", (0.20, 0.11, 0.05), roughness=0.7,
                           noise_rough=0.08, noise_scale=9.0)
    bottle_mats = [
        principled("bottle_amber", (0.25, 0.10, 0.02), roughness=0.15,
                   transmission=0.7, ior=1.5),
        principled("bottle_green", (0.03, 0.12, 0.05), roughness=0.15,
                   transmission=0.7, ior=1.5),
        principled("bottle_dark", (0.05, 0.04, 0.04), roughness=0.25),
        principled("jar_cream", (0.55, 0.48, 0.38), roughness=0.6),
    ]
    for zi, z in enumerate(shelf_z):
        bpy.ops.mesh.primitive_cube_add(location=(0, 1.28, z))
        shelf = bpy.context.object
        shelf.name = f"shelf_{zi}"
        shelf.scale = (1.35, 0.09, 0.018)
        shelf.data.materials.append(shelf_mat)
        x = -1.2
        while x < 1.15:
            h = rnd.uniform(0.16, 0.30)
            r = rnd.uniform(0.030, 0.052)
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=20, radius=r, depth=h,
                location=(x, 1.28 + rnd.uniform(-0.02, 0.02), z + 0.018 + h/2))
            bottle = bpy.context.object
            bottle.name = "set_bottle"
            bottle.data.materials.append(rnd.choice(bottle_mats))
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=14, radius=r*0.42, depth=0.055,
                location=(x, bottle.location.y, z + 0.018 + h + 0.027))
            neck = bpy.context.object
            neck.name = "set_bottle_neck"
            neck.data.materials.append(bottle.data.materials[0])
            x += rnd.uniform(0.11, 0.20)

    bulb_mat = principled("practical_bulb", (1, 0.82, 0.55), roughness=0.4,
                          emission=(1, 0.72, 0.42), emission_strength=6.0)
    cord_mat = principled("cord", (0.02, 0.02, 0.02), roughness=0.8)
    for i, x in enumerate((-0.95, -0.35, 0.35, 0.95)):
        z = 0.88 + (0.05 if i % 2 else -0.02)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=8, radius=0.004, depth=0.55, location=(x, 1.05, z + 0.30))
        cord = bpy.context.object
        cord.name = "practical_cord"
        cord.data.materials.append(cord_mat)
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=20, ring_count=12, radius=0.035, location=(x, 1.05, z))
        bulb = bpy.context.object
        bulb.name = "practical_bulb"
        bulb.data.materials.append(bulb_mat)
    return counter


def product_camera(loc, target, lens=70, fstop=4.0, focus_dist=None):
    cam = bpy.data.cameras.new("hero_cam")
    ob = bpy.data.objects.new("hero_cam", cam)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    _look_at(ob, target)
    cam.lens = lens
    cam.clip_start = 0.01
    cam.clip_end = 20
    cam.dof.use_dof = True
    cam.dof.aperture_fstop = fstop
    cam.dof.focus_distance = focus_dist or (Vector(target) - Vector(loc)).length
    bpy.context.scene.camera = ob
    return ob


def cycles_hero(samples=192, res_x=1080, res_y=1920, adaptive=0.02):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = adaptive
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.max_bounces = 12
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 8
    sc.cycles.transmission_bounces = 12
    sc.cycles.transparent_max_bounces = 16
    sc.cycles.volume_bounces = 4
    sc.cycles.caustics_reflective = True
    sc.cycles.caustics_refractive = True
    try:
        sc.cycles.use_fast_gi = False
    except Exception:
        pass
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'None'
    except Exception:
        pass
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    if sc.world is None:
        sc.world = bpy.data.worlds.new("world")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.05, 0.035, 0.025, 1)
        bg.inputs[1].default_value = 0.35
    return sc


def pbr_material(name, folder, slug, scale=1.0, roughness_mult=1.0):
    """Real PBR texture set from the CC0 library (fetch_cc0_assets.py).

    Expects <folder>/<slug>_diffuse_2k.jpg, _rough_, _nor_gl_ maps.
    UV coordinates with mapping scale; object needs UVs (cube/plane default).
    """
    import os
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tex.outputs["UV"], mapping.inputs["Vector"])

    def img_node(suffix, colorspace):
        path = os.path.join(folder, f"{slug}_{suffix}_2k.jpg")
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(path)
        node.image.colorspace_settings.name = colorspace
        node.extension = 'REPEAT'
        nt.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    diffuse = img_node("diffuse", 'sRGB')
    nt.links.new(diffuse.outputs["Color"], b.inputs["Base Color"])
    rough = img_node("rough", 'Non-Color')
    if roughness_mult != 1.0:
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = roughness_mult
        nt.links.new(rough.outputs["Color"], mul.inputs[0])
        nt.links.new(mul.outputs[0], b.inputs["Roughness"])
    else:
        nt.links.new(rough.outputs["Color"], b.inputs["Roughness"])
    normal_tex = img_node("nor_gl", 'Non-Color')
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.85
    nt.links.new(normal_tex.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    return m


def hdri_world(path, strength=0.35, rotation_z=0.0):
    """HDRI environment for reflections/fill. Key light still comes from rig."""
    sc = bpy.context.scene
    if sc.world is None:
        sc.world = bpy.data.worlds.new("world")
    sc.world.use_nodes = True
    nt = sc.world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(path)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (0, 0, rotation_z)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tex.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs["Surface"])
    return sc.world


def append_model(blend_path, object_names=None, loc=(0, 0, 0), scale=1.0,
                 rot_z=0.0):
    """Append CC0 model objects from a library .blend into the scene.

    Returns list of appended objects, moved/scaled as a group around loc.
    Materials come with the model; if a texture path is missing, Blender
    shows magenta - then relink from the same library folder or assign a
    kit PBR material. Check the render, never assume.
    """
    import os
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(blend_path, link=False) as (src, dst):
        names = object_names or list(src.objects)
        dst.objects = [n for n in names if n in src.objects]
    new = [o for o in bpy.data.objects if o not in before]
    for ob in new:
        if ob.name not in bpy.context.collection.objects:
            try:
                bpy.context.collection.objects.link(ob)
            except Exception:
                pass
    if new:
        # group transform around the appended set's own origin
        import math as _math
        cos_z, sin_z = _math.cos(rot_z), _math.sin(rot_z)
        for ob in new:
            x, y, z = ob.location
            ob.location = (loc[0] + scale * (x * cos_z - y * sin_z),
                           loc[1] + scale * (x * sin_z + y * cos_z),
                           loc[2] + scale * z)
            ob.scale = tuple(s * scale for s in ob.scale)
            ob.rotation_euler.z += rot_z
    return new


def relink_missing_textures(search_dirs):
    """Find missing image textures by basename in library folders.

    Appended Poly Haven models reference texture paths from the author's
    machine; without relink they render magenta. Returns relinked count.
    """
    import os
    index = {}
    for d in search_dirs:
        for root, _dirs, files in os.walk(d):
            for f in files:
                index.setdefault(f.lower(), os.path.join(root, f))
    fixed = 0
    for img in bpy.data.images:
        path = bpy.path.abspath(img.filepath) if img.filepath else ""
        if path and os.path.exists(path):
            continue
        base = os.path.basename(img.filepath or img.name).lower()
        # author names differ; match by map type + asset slug fragments
        cand = index.get(base)
        if cand is None:
            for key, val in index.items():
                if base.split('.')[0] in key or key.split('.')[0] in base:
                    cand = val
                    break
        if cand:
            img.filepath = cand
            try:
                img.reload()
            except Exception:
                pass
            fixed += 1
    return fixed
