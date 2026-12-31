"""Teapot v2 micro-fixes starting from Hunyuan3D raw GLB (s7777_ref).

Preserves kamolon_teapot_clean.blend & clay-v4/clay_vs_ref.png intact.
Applies BEFORE Solidify so inner and outer glass walls match cleanly:
  1. Smooth shoulder horizontal crease (radial smoothing + Corrective Smooth).
  2. Taper spout slightly toward tip + angled pouring cut + relaxed rim + tapered wall thickness.
  3. Diamond-cut faceted crystal knob (Teapot_Lid_Crystal) + clean gold lid/stem collar (Teapot_Lid_Gold).

Outputs:
  - projects/kamolon-choyi/models/kamolon_teapot_v2.blend
  - projects/kamolon-choyi/models/kamolon_teapot_v2.glb
  - projects/kamolon-choyi/clay-v4/clay_v2_microfix_check.png
"""
import argparse
import json
import math
import os
import sys
from collections import deque
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clean_teapot_clay as ctc  # noqa: E402


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="projects/kamolon-choyi/models/hunyuan3d/teapot_raw_s7777_ref.glb")
    ap.add_argument("--blend-out", default="projects/kamolon-choyi/models/kamolon_teapot_v2.blend")
    ap.add_argument("--glb-out", default="projects/kamolon-choyi/models/kamolon_teapot_v2.glb")
    ap.add_argument("--check-out", default="projects/kamolon-choyi/clay-v4/clay_v2_microfix_check.png")
    ap.add_argument("--lid-z", type=float, default=0.108)
    ap.add_argument("--lid-r-cut", type=float, default=0.046)
    ap.add_argument("--target-width", type=float, default=0.185)
    ap.add_argument("--voxel", type=float, default=0.00075)
    ap.add_argument("--target-faces", type=int, default=44000)
    ap.add_argument("--solidify-thickness", type=float, default=0.0028)
    ap.add_argument("--samples", type=int, default=40)
    return ap.parse_args(argv)


def smooth_shoulder_crease(body_obj):
    """Smooth the horizontal tea-line crease on the glass belly/shoulder without touching spout/handle."""
    me = body_obj.data
    # Build pure glass radial profile R(z) from front/back strips |x| < 0.020
    bins = {}
    z_step = 0.002
    for v in me.vertices:
        if abs(v.co.x) < 0.022 and 0.020 <= v.co.z <= 0.107:
            zb = int(round(v.co.z / z_step))
            r = math.hypot(v.co.x, v.co.y)
            bins.setdefault(zb, []).append(r)

    zs = sorted(bins.keys())
    raw_r = {zb: sorted(bins[zb])[int(0.85 * (len(bins[zb]) - 1))] for zb in zs}

    # Gaussian smooth radial profile
    smooth_r = {}
    for zb in zs:
        num, den = 0.0, 0.0
        for oz in zs:
            d = (oz - zb)
            if abs(d) <= 7:
                w = math.exp(-0.5 * (d / 3.0) ** 2)
                num += w * raw_r[oz]
                den += w
        smooth_r[zb] = num / den

    # Enforce monotonic decrease from belly peak down to neck so bump disappears
    if zs:
        peak_zb = max(zs, key=lambda k: smooth_r[k] if k * z_step <= 0.055 else -1.0)
        cur = smooth_r[peak_zb]
        for zb in zs:
            if zb > peak_zb and zb * z_step <= 0.092:
                if smooth_r[zb] > cur:
                    smooth_r[zb] = cur
                else:
                    cur = smooth_r[zb]

    def r_target(z):
        f = z / z_step
        k0 = int(math.floor(f))
        k1 = k0 + 1
        t = f - k0
        r0 = smooth_r.get(k0, raw_r.get(min(zs, key=lambda k: abs(k - k0)), 0.055))
        r1 = smooth_r.get(k1, r0)
        return r0 * (1.0 - t) + r1 * t

    vg = body_obj.vertex_groups.get("VG_Shoulder") or body_obj.vertex_groups.new(name="VG_Shoulder")
    adjusted = 0
    for v in me.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        if not (0.044 <= z <= 0.096):
            continue
        # Exclude spout region on -X and handle weld region on +X
        if x < -0.046 and z > 0.048:
            continue
        if x > 0.044 and abs(y) < 0.018:
            continue
        # Smooth cosine band weight
        t = (z - 0.044) / (0.096 - 0.044)
        w = math.sin(math.pi * max(0.0, min(1.0, t))) ** 1.15
        # Fade gently near spout side margin
        if x < -0.032 and z > 0.050:
            w *= max(0.0, (x - (-0.046)) / 0.014)
        if x > 0.030 and abs(y) < 0.022:
            w *= max(0.0, (abs(y) - 0.014) / 0.008)
        if w <= 0.02:
            continue
        r = math.hypot(x, y)
        if r > 0.020:
            rt = r_target(z)
            nr = r * (1.0 - 0.90 * w) + rt * (0.90 * w)
            scale = nr / r
            v.co.x *= scale
            v.co.y *= scale
            vg.add([v.index], min(1.0, w), "REPLACE")
            adjusted += 1
    me.update()

    bpy.ops.object.select_all(action="DESELECT")
    body_obj.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    cs = body_obj.modifiers.new("Smooth_Shoulder", "CORRECTIVE_SMOOTH")
    cs.smooth_type = "LENGTH_WEIGHTED"
    cs.factor = 0.80
    cs.iterations = 18
    cs.vertex_group = vg.name
    bpy.ops.object.modifier_apply(modifier=cs.name)
    print(f"[SHOULDER_SMOOTH] adjusted_verts={adjusted}", flush=True)


def build_clean_angled_spout(body_obj):
    """Replace voxel-cut Hunyuan spout stub with a razor-smooth 64-seg tapered angled glass spout tube."""
    me = body_obj.data
    spout_pts = [v.co.copy() for v in me.vertices if v.co.x < -0.056 and 0.048 <= v.co.z <= 0.104]
    base_pts = [p for p in spout_pts if -0.066 <= p.x <= -0.056]
    tip_pts = [p for p in spout_pts if p.x < -0.078]
    if base_pts and tip_pts:
        c_base = sum(base_pts, Vector()) / len(base_pts)
        c_tip = sum(tip_pts, Vector()) / len(tip_pts)
        axis = (c_tip - c_base).normalized()
    else:
        c_base = Vector((-0.058, 0.0, 0.068))
        axis = Vector((-0.88, 0.0, 0.47)).normalized()

    # Slice off only outer voxel spout stub (positive offset leaves shoulder wall intact so zero gap appears!)
    bm = bmesh.new()
    bm.from_mesh(body_obj.data)
    bm.faces.ensure_lookup_table()
    cut_co = c_base + axis * 0.006
    sel_f = [f for f in bm.faces if f.calc_center_median().x < -0.052 and f.calc_center_median().z > 0.048]
    sel_e = {e for f in sel_f for e in f.edges}
    sel_v = {v for f in sel_f for v in f.verts}
    if sel_f:
        bmesh.ops.bisect_plane(
            bm,
            geom=list(sel_f) + list(sel_e) + list(sel_v),
            plane_co=cut_co,
            plane_no=axis,
            clear_inner=False,
            clear_outer=False,
        )
        bm.faces.ensure_lookup_table()
        del_f = [
            f for f in bm.faces
            if f.calc_center_median().x < -0.052
            and f.calc_center_median().z > 0.048
            and (f.calc_center_median() - cut_co).dot(axis) > 1e-4
        ]
        if del_f:
            bmesh.ops.delete(bm, geom=del_f, context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(body_obj.data)
    bm.free()
    body_obj.data.update()

    # Build razor-smooth 64-seg hollow tapered borosilicate glass spout with rounded pouring lip
    segs = 64
    spout_len = 0.0365
    r_base_out = 0.0192
    r_tip_out = 0.0138
    wall_base = 0.0026
    wall_tip = 0.0018

    z_ax = axis.normalized()
    up = Vector((0.0, 0.0, 1.0))
    y_ax = z_ax.cross(up).normalized()
    x_ax = y_ax.cross(z_ax).normalized()
    bevel_tilt = -0.14  # gentle pouring cut leaning forward toward upper pour lip like reference

    profile_specs = [
        (-0.009, r_base_out * 1.12),  # deep collar tucked cleanly inside shoulder wall
        (-0.003, r_base_out * 1.05),
        (0.002, r_base_out),
        (0.012, r_base_out * 0.80 + r_tip_out * 0.20),
        (0.024, r_base_out * 0.34 + r_tip_out * 0.66),
        (spout_len - 0.0015, r_tip_out + 0.0002),
        (spout_len, r_tip_out - 0.0003),
        (spout_len + 0.0006, r_tip_out - wall_tip * 0.5),
        (spout_len, r_tip_out - wall_tip + 0.0002),
        (spout_len - 0.0018, r_tip_out - wall_tip),
        (0.024, (r_base_out * 0.34 + r_tip_out * 0.66) - (wall_base * 0.4 + wall_tip * 0.6)),
        (0.002, r_base_out - wall_base),
        (-0.009, r_base_out * 1.08 - wall_base),
    ]
    bm_sp = bmesh.new()
    rings = []
    for s_len, rr in profile_specs:
        ring = []
        # Blend bevel tilt only near tip (s_len >= 0.024)
        tilt_w = max(0.0, min(1.0, (s_len - 0.018) / (spout_len - 0.018)))
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            # x_ax points roughly upward perpendicular to spout
            ds = rr * math.cos(a) * bevel_tilt * tilt_w
            pt = c_base + z_ax * (s_len + ds) + x_ax * (rr * math.cos(a)) + y_ax * (rr * math.sin(a))
            ring.append(bm_sp.verts.new(pt))
        rings.append(ring)
    for j in range(len(rings)):
        nj = (j + 1) % len(rings)
        for i in range(segs):
            ni = (i + 1) % segs
            bm_sp.faces.new((rings[j][i], rings[j][ni], rings[nj][ni], rings[nj][i]))
    bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces)
    me_sp = bpy.data.meshes.new("Teapot_Spout_Glass")
    bm_sp.to_mesh(me_sp)
    bm_sp.free()
    sp_ob = bpy.data.objects.new("Teapot_Spout_Glass", me_sp)
    bpy.context.collection.objects.link(sp_ob)
    for p in me_sp.polygons:
        p.use_smooth = True
    print(f"[SPOUT_GLASS_OK] base={[round(c,4) for c in c_base]} axis={[round(c,3) for c in axis]} verts={len(me_sp.vertices)}", flush=True)
    return sp_ob


def seat_handle_cleanly(handle_obj):
    if handle_obj is None:
        return
    bpy.ops.object.select_all(action="DESELECT")
    handle_obj.select_set(True)
    bpy.context.view_layer.objects.active = handle_obj
    cs = handle_obj.modifiers.new("Handle_Smooth", "CORRECTIVE_SMOOTH")
    cs.smooth_type = "LENGTH_WEIGHTED"
    cs.factor = 0.55
    cs.iterations = 6
    bpy.ops.object.modifier_apply(modifier=cs.name)
    # Seat weld ends ~3.0 mm inward so handle connects flush with zero gap or pinch
    for v in handle_obj.data.vertices:
        if v.co.x < 0.068:
            w = max(0.0, min(1.0, (0.068 - v.co.x) / 0.020))
            v.co.x -= 0.0032 * w
    handle_obj.data.update()


def build_diamond_crystal_knob(center: Vector, radius=0.0124):
    """Build a crisp staggered diamond-cut faceted crystal sphere knob matching reference."""
    bm = bmesh.new()
    segs = 12
    # Latitude rings from bottom collar (-60°) to top table (+78°)
    ring_specs = [
        (-56.0, 0.58, 0.0),
        (-28.0, 0.90, 0.5),
        (0.0, 1.00, 0.0),
        (28.0, 0.91, 0.5),
        (56.0, 0.67, 0.0),
        (76.0, 0.36, 0.5),
    ]
    rings = []
    for lat_deg, r_fac, phase in ring_specs:
        lat = math.radians(lat_deg)
        z = math.sin(lat) * radius * 0.96
        r = r_fac * radius
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * (i + phase) / segs
            ring.append(bm.verts.new(center + Vector((r * math.cos(a), r * math.sin(a), z))))
        rings.append(ring)

    # Bottom cap (meets gold collar)
    bm.faces.new(list(reversed(rings[0])))
    # Staggered diamond-cut triangular facets
    for j in range(len(rings) - 1):
        r0, r1 = rings[j], rings[j + 1]
        even = (j % 2 == 0)
        for i in range(segs):
            ni = (i + 1) % segs
            if even:
                bm.faces.new((r0[i], r0[ni], r1[i]))
                bm.faces.new((r0[ni], r1[ni], r1[i]))
            else:
                bm.faces.new((r0[i], r0[ni], r1[ni]))
                bm.faces.new((r0[i], r1[ni], r1[i]))
    # Top flat crystal table
    bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Crisp micro-bevel on facet edges so Cycles catches fine diamond edge glints
    bmesh.ops.bevel(
        bm,
        geom=list(bm.edges),
        offset=0.00024,
        segments=1,
        affect="EDGES",
        clamp_overlap=True,
    )
    me = bpy.data.meshes.new("Teapot_Lid_Crystal")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new("Teapot_Lid_Crystal", me)
    bpy.context.collection.objects.link(ob)
    return ob


def split_lid_gold_and_crystal(lid_raw_obj, z_lid):
    """Replace rounded knob on Teapot_Lid with crisp faceted crystal knob + watertight gold collar."""
    # Find true stem center from z in [0.115, 0.123]
    stem_pts = [v.co for v in lid_raw_obj.data.vertices if 0.115 <= v.co.z <= 0.123]
    cx = sum(p.x for p in stem_pts) / len(stem_pts) if stem_pts else -0.0058
    cy = sum(p.y for p in stem_pts) / len(stem_pts) if stem_pts else 0.0
    print(f"[LID_CENTER] cx={cx:.4f} cy={cy:.4f}", flush=True)

    # Keep only the gold lid disc + flange + turned stem up to z=0.1225
    bm = bmesh.new()
    bm.from_mesh(lid_raw_obj.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.bisect_plane(
        bm,
        geom=list(bm.faces) + list(bm.edges) + list(bm.verts),
        plane_co=(cx, cy, 0.1225),
        plane_no=(0.0, 0.0, 1.0),
        clear_inner=False,
        clear_outer=True,
    )
    bedges = [e for e in bm.edges if e.is_boundary]
    if bedges:
        bmesh.ops.holes_fill(bm, edges=bedges, sides=0)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00012)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(lid_raw_obj.data)
    bm.free()
    lid_raw_obj.name = "Teapot_Lid_Gold"
    lid_raw_obj.data.update()

    # Add neat turned gold cup collar seated at top of stem holding the crystal knob
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=36, radius=0.0068, depth=0.0028, location=(cx, cy, 0.1220)
    )
    collar = bpy.context.object
    collar.name = "Gold_Collar_Tmp"
    bpy.ops.object.select_all(action="DESELECT")
    lid_raw_obj.select_set(True)
    collar.select_set(True)
    bpy.context.view_layer.objects.active = lid_raw_obj
    bpy.ops.object.join()

    # Smooth gold lid with crisp rim shading via angle-marked bevel/EdgeSplit-free WeightedNormal?
    # Use small smooth + WeightedNormal (wait: EdgeSplit is harmless for gold lid if needed; let's use angle-limited bevel 0.00025 or clean shade_smooth + sharp edge attribute)
    for p in lid_raw_obj.data.polygons:
        p.use_smooth = True
    bpy.ops.object.select_all(action="DESELECT")
    lid_raw_obj.select_set(True)
    bpy.context.view_layer.objects.active = lid_raw_obj
    es = lid_raw_obj.modifiers.new("Crisp_Lid_Rim", "EDGE_SPLIT")
    es.use_edge_angle = True
    es.split_angle = math.radians(40.0)
    bpy.ops.object.modifier_apply(modifier=es.name)

    crystal_obj = build_diamond_crystal_knob(Vector((cx, cy, 0.1322)), radius=0.0124)

    # Parent lid parts to Teapot_Lid_Root at lid bottom center (so it rests flat on counter z=0 when placed!)
    lid_root = bpy.data.objects.new("Teapot_Lid_Root", None)
    lid_root.location = (cx, cy, z_lid)
    bpy.context.collection.objects.link(lid_root)
    bpy.context.view_layer.update()
    inv = lid_root.matrix_world.inverted()
    for ob in (lid_raw_obj, crystal_obj):
        ob.parent = lid_root
        ob.matrix_parent_inverse = inv
    bpy.context.view_layer.update()
    return lid_root, lid_raw_obj, crystal_obj


def render_microfix_check(parts, out_path):
    """Render 1024x1024 side-by-side Front + Close-up knob/spout verification using clay material."""
    clay = ctc.make_clay_mat()
    for p in parts:
        p.data.materials.clear()
        p.data.materials.append(clay)
    # Give crystal knob slight glossy sheen in check so facets catch specular clearly
    knob = bpy.data.objects.get("Teapot_Lid_Crystal")
    if knob:
        km = bpy.data.materials.new("Mat_Clay_Crystal_Check")
        km.use_nodes = True
        b = km.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.72, 0.74, 0.78, 1.0)
        b.inputs["Roughness"].default_value = 0.08
        if "Transmission Weight" in b.inputs:
            b.inputs["Transmission Weight"].default_value = 0.85
        if "IOR" in b.inputs:
            b.inputs["IOR"].default_value = 1.56
        knob.data.materials.clear()
        knob.data.materials.append(km)

    ctc.make_sweep()
    ctc.setup_clay_lights(Vector((0.0, 0.0, 0.072)))
    ctc.setup_cycles_cpu(1024, 36)

    cam_d = bpy.data.cameras.new("CheckCam")
    cam = bpy.data.objects.new("CheckCam", cam_d)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    # Close-up angled 3/4 view showing faceted crystal knob + smooth shoulder + tapered angled spout
    cam.location = (-0.20, -0.36, 0.215)
    cam_d.lens = 74.0
    ctc.look_at(cam, (-0.008, 0.0, 0.076))
    bpy.context.scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print(f"[CHECK_RENDER_OK] {out_path}", flush=True)


def main():
    args = parse_args()
    Path(args.blend_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.glb_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.check_out).parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=args.input)
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    if len(mesh_objs) > 1:
        bpy.ops.object.join()
    raw = bpy.context.view_layer.objects.active
    raw.name = "Teapot_Raw"
    ctc.apply_transform(raw)
    ctc.clear_materials(raw)
    ctc.remove_small_islands(raw, min_ratio=0.01)
    ctc.center_and_scale(raw, 0.0, 0.0, 0.0, args.target_width)

    # Remesh + Decimate + Mild Smooth
    bpy.ops.object.select_all(action="DESELECT")
    raw.select_set(True)
    bpy.context.view_layer.objects.active = raw
    rm = raw.modifiers.new("VoxelRemesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = args.voxel
    rm.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=rm.name)

    cur_faces = len(raw.data.polygons)
    if cur_faces > args.target_faces:
        dc = raw.modifiers.new("Decimate", "DECIMATE")
        dc.decimate_type = "COLLAPSE"
        dc.ratio = args.target_faces / cur_faces
        bpy.ops.object.modifier_apply(modifier=dc.name)

    sm = raw.modifiers.new("MildSmooth", "SMOOTH")
    sm.factor = 0.25
    sm.iterations = 3
    bpy.ops.object.modifier_apply(modifier=sm.name)

    lo2, hi2 = ctc.world_bbox([raw])
    r_at, r_body_max, _ = ctc.estimate_body_radius_profile(raw, hi2.z)
    body_obj, lid_raw = ctc.separate_lid_and_body(raw, args.lid_z, args.lid_r_cut)
    bpy.data.objects.remove(raw, do_unlink=True)

    handle_obj = ctc.separate_handle_and_open_spout(body_obj, r_at, r_body_max)

    # --- Apply Aura's 3 micro-fixes ---
    smooth_shoulder_crease(body_obj)
    spout_obj = build_clean_angled_spout(body_obj)
    seat_handle_cleanly(handle_obj)

    # Solidify body cleanly (uniform 2.8mm blown glass wall; spout already has tapered 2.6->1.9mm wall!)
    bpy.ops.object.select_all(action="DESELECT")
    body_obj.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    sol = body_obj.modifiers.new("Glass_Wall", "SOLIDIFY")
    sol.thickness = args.solidify_thickness
    sol.offset = -1.0
    sol.use_even_offset = True
    sol.use_rim = True
    sol.use_quality_normals = True
    bpy.ops.object.modifier_apply(modifier=sol.name)

    for ob in (body_obj, spout_obj, handle_obj):
        if ob:
            for p in ob.data.polygons:
                p.use_smooth = True
            ob.data.update()

    lid_root, lid_gold, lid_crystal = split_lid_gold_and_crystal(lid_raw, args.lid_z)

    col = bpy.data.collections.new("Kamolon_Teapot_v2")
    bpy.context.scene.collection.children.link(col)
    all_objs = [o for o in (body_obj, spout_obj, handle_obj, lid_root, lid_gold, lid_crystal) if o is not None]
    for o in all_objs:
        for old_c in list(o.users_collection):
            old_c.objects.unlink(o)
        col.objects.link(o)

    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.blend_out))
    bpy.ops.object.select_all(action="DESELECT")
    for o in all_objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(args.glb_out), use_selection=True, export_format="GLB")

    mesh_parts = [o for o in (body_obj, spout_obj, handle_obj, lid_gold, lid_crystal) if o is not None]
    flo, fhi = ctc.world_bbox(mesh_parts)
    audit = {
        "dimensions_m": [round(fhi[i] - flo[i], 4) for i in range(3)],
        "parts": {o.name: ctc.mesh_euler_and_stats(o) for o in mesh_parts},
    }
    print("[V2_AUDIT] " + json.dumps(audit), flush=True)

    render_microfix_check(mesh_parts, args.check_out)


if __name__ == "__main__":
    main()
