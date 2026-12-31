"""Clean Hunyuan3D 2.0 raw teapot mesh in Blender 4.2 LTS and render clay gate views.

Separates:
  - Teapot_Body   (hollow vessel + hollow spout, solidified inner wall)
  - Teapot_Handle (solid loop handle on +X, preserved un-hollowed for gold PBR later)
  - Teapot_Lid    (flat lid + stem + crystal knob, closed underside + recessed seating lip)

Saves:
  - kamolon_teapot_clean.blend
  - kamolon_teapot_clean.glb
  - clay-v4/teapot_mesh_audit.json
  - clay-v4/clay_front_match.png
  - clay-v4/clay_lid_open_34.png
  - clay-v4/clay_top.png
  - clay-v4/clay_rear_34.png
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


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--blend-out", required=True)
    ap.add_argument("--glb-out", required=True)
    ap.add_argument("--rot-x-deg", type=float, default=0.0)
    ap.add_argument("--rot-y-deg", type=float, default=0.0)
    ap.add_argument("--rot-z-deg", type=float, default=0.0)
    ap.add_argument("--target-width", type=float, default=0.185)
    ap.add_argument("--voxel", type=float, default=0.00075)
    ap.add_argument("--target-faces", type=int, default=40000)
    ap.add_argument("--lid-z", type=float, default=-1.0)
    ap.add_argument("--lid-r-cut", type=float, default=-1.0)
    ap.add_argument("--solidify-thickness", type=float, default=0.0028)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res", type=int, default=1024)
    ap.add_argument("--skip-render", action="store_true")
    return ap.parse_args(argv)


def clear_materials(obj):
    obj.data.materials.clear()


def apply_transform(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def remove_small_islands(obj, min_ratio=0.01):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    visited = set()
    comps = []
    for v in bm.verts:
        if v.index in visited:
            continue
        q = deque([v])
        visited.add(v.index)
        comp = []
        while q:
            cur = q.popleft()
            comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    visited.add(ov.index)
                    q.append(ov)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    keep_min = max(20, int(len(comps[0]) * min_ratio)) if comps else 0
    to_del = []
    for c in comps[1:]:
        if len(c) < keep_min:
            to_del.extend(c)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return len(comps), len(to_del)


def mesh_euler_and_stats(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    v = len(bm.verts)
    e = len(bm.edges)
    f = len(bm.faces)
    non_manifold = sum(1 for ed in bm.edges if not ed.is_manifold)
    boundary = sum(1 for ed in bm.edges if ed.is_boundary)
    # connected components
    seen = set()
    comps = 0
    for vert in bm.verts:
        if vert.index in seen:
            continue
        comps += 1
        q = deque([vert])
        seen.add(vert.index)
        while q:
            cur = q.popleft()
            for ed in cur.link_edges:
                ov = ed.other_vert(cur)
                if ov.index not in seen:
                    seen.add(ov.index)
                    q.append(ov)
    bm.free()
    return {
        "verts": v,
        "edges": e,
        "faces": f,
        "euler": v - e + f,
        "components": comps,
        "non_manifold_edges": non_manifold,
        "boundary_edges": boundary,
    }


def world_bbox(objs):
    pts = []
    for ob in objs:
        for corner in ob.bound_box:
            pts.append(ob.matrix_world @ Vector(corner))
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def center_and_scale(obj, rot_x_deg, rot_y_deg, rot_z_deg, target_width):
    rot = Euler(
        (math.radians(rot_x_deg), math.radians(rot_y_deg), math.radians(rot_z_deg)),
        "XYZ",
    ).to_matrix().to_4x4()
    obj.matrix_world = rot @ obj.matrix_world
    apply_transform(obj)

    lo, hi = world_bbox([obj])
    h = hi.z - lo.z
    # Center XY on lower-mid belly slice so spout/handle asymmetry doesn't shift origin
    z0, z1 = lo.z + 0.14 * h, lo.z + 0.44 * h
    slice_pts = [v.co for v in obj.data.vertices if z0 <= v.co.z <= z1]
    if slice_pts:
        # Use Y median and X trimmed centroid (middle 60% of X to drop spout/handle)
        ys = sorted(p.y for p in slice_pts)
        cy = ys[len(ys) // 2]
        xs = sorted(p.x for p in slice_pts)
        mid_xs = xs[int(len(xs) * 0.25):int(len(xs) * 0.75)]
        cx = sum(mid_xs) / len(mid_xs) if mid_xs else xs[len(xs) // 2]
    else:
        cx = 0.5 * (lo.x + hi.x)
        cy = 0.5 * (lo.y + hi.y)

    obj.location = (-cx, -cy, -lo.z)
    apply_transform(obj)

    lo2, hi2 = world_bbox([obj])
    span_x = hi2.x - lo2.x
    scale = target_width / max(span_x, 1e-6)
    obj.scale = (scale, scale, scale)
    apply_transform(obj)

    # Re-seat Z=0 and center belly again cleanly
    lo3, hi3 = world_bbox([obj])
    h3 = hi3.z - lo3.z
    body_pts = [v.co for v in obj.data.vertices if lo3.z + 0.12 * h3 <= v.co.z <= lo3.z + 0.42 * h3 and abs(v.co.y) > 0.002]
    if body_pts:
        # Pure belly radius estimate from |x| < 0.020
        yz = [abs(p.y) for p in body_pts if abs(p.x) < 0.020]
        r_est = max(yz) if yz else 0.055
        # Find belly center using vertices inside circle approx
        xs_c = [v.co.x for v in obj.data.vertices if lo3.z + 0.10 * h3 <= v.co.z <= lo3.z + 0.38 * h3 and abs(v.co.x) <= r_est * 1.15]
        ys_c = [v.co.y for v in obj.data.vertices if lo3.z + 0.10 * h3 <= v.co.z <= lo3.z + 0.38 * h3 and abs(v.co.x) <= r_est * 1.15]
        if xs_c and ys_c:
            cx3 = 0.5 * (min(xs_c) + max(xs_c))
            cy3 = 0.5 * (min(ys_c) + max(ys_c))
            obj.location = (-cx3, -cy3, -lo3.z)
            apply_transform(obj)

    # Log left/right radial profile hint (spout = thick short left, handle = wide loop right)
    lo4, hi4 = world_bbox([obj])
    print(f"[ORIENT] bbox lo={[round(c,4) for c in lo4]} hi={[round(c,4) for c in hi4]} dims={[round(hi4[i]-lo4[i],4) for i in range(3)]}", flush=True)
    return lo4, hi4


def estimate_body_radius_profile(obj, z_max):
    """Estimate pure glass revolution radius R_body(z) from central |x|<0.018 strip (no spout/handle)."""
    bins = {}
    for v in obj.data.vertices:
        if abs(v.co.x) < 0.018:
            zb = int(round(v.co.z / 0.004))
            r = abs(v.co.y)
            if r > bins.get(zb, 0.0):
                bins[zb] = r
    def r_at(z):
        zb = int(round(z / 0.004))
        vals = [bins.get(k, 0.0) for k in (zb - 1, zb, zb + 1) if k in bins]
        return max(vals) if vals else 0.055
    r_max = max(bins.values()) if bins else 0.060
    print(f"[PROFILE] pure_body_r_max={r_max:.4f}m bins={len(bins)}", flush=True)
    return r_at, r_max, bins


def detect_lid_seam(obj, z_max, r_at):
    """Find neck/lid groove z just below the overhanging lid disc (around 58-78% of total height)."""
    step = 0.002
    profile = []
    z = 0.48 * z_max
    while z <= 0.84 * z_max:
        rs = [
            math.hypot(v.co.x, v.co.y)
            for v in obj.data.vertices
            if z <= v.co.z < z + step and abs(v.co.y) <= r_at(z) + 0.025 and v.co.x < 0.065 and v.co.x > -0.065
        ]
        # Use 90th percentile of central region excluding spout/handle stems
        rs_central = [r for r in rs if r < 0.060]
        r_med = sorted(rs_central)[int(0.95 * (len(rs_central) - 1))] if rs_central else 0.0
        profile.append((round(z, 4), round(r_med, 4)))
        z += step

    print("[LID_PROFILE] " + " ".join(f"{pz:.3f}:{pr:.3f}" for pz, pr in profile), flush=True)

    # Heuristic: lid disc has a sharp local drop in radius just below it going down into the neck,
    # and sharp drop going up toward the knob stem. Look for largest step jump (r[i+1] - r[i]) in 0.56..0.78*z_max
    best_z = 0.68 * z_max
    best_score = -1.0
    for i in range(1, len(profile) - 2):
        pz, pr = profile[i]
        if not (0.55 * z_max <= pz <= 0.78 * z_max):
            continue
        r_above = max(profile[i + 1][1], profile[i + 2][1])
        r_below = profile[i - 1][1]
        if 0.032 <= r_above <= 0.056 and r_above > r_below:
            jump = r_above - r_below
            # Slight bonus near 0.68*z_max (typical teapot lid height)
            score = jump - 0.008 * abs(pz - 0.68 * z_max)
            if score > best_score:
                best_score = score
                best_z = pz + 0.0005

    # Determine cut radius covering the lid disc without touching handle/spout
    r_near = [r for pz, r in profile if abs(pz - best_z) <= 0.008]
    r_cut = max(r_near) + 0.007 if r_near else 0.052
    r_cut = max(0.044, min(0.060, r_cut))
    print(f"[LID_DETECT] z_lid={best_z:.4f}m ({best_z/z_max*100:.1f}% H) r_cut={r_cut:.4f}m score={best_score:.5f}", flush=True)
    return best_z, r_cut


def separate_lid_and_body(src_obj, z_lid, r_cut):
    """Bisect central neck cylinder at z_lid into Teapot_Lid (closed underside + lip) and Teapot_Body (open mouth)."""
    # Duplicate src_obj into lid and body copies
    def dup(name):
        c = src_obj.copy()
        c.data = src_obj.data.copy()
        c.name = name
        bpy.context.collection.objects.link(c)
        return c

    body_obj = dup("Teapot_Body")
    lid_obj = dup("Teapot_Lid")

    # Bisect plane on body (keep only faces NOT in the central lid zone)
    # Using bmesh bisect restricted to vertices near r < r_cut
    def clean_cut(obj, keep_lid: bool):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()

        # Select only geometry inside cylinder r < r_cut and near z_lid band for clean horizontal cut
        sel_geom = []
        for f in bm.faces:
            fc = f.calc_center_median()
            if math.hypot(fc.x, fc.y) < r_cut and abs(fc.z - z_lid) < 0.018:
                sel_geom.append(f)
        sel_edges = {e for f in sel_geom for e in f.edges}
        sel_verts = {v for f in sel_geom for v in f.verts}
        geom = list(sel_geom) + list(sel_edges) + list(sel_verts)
        if geom:
            bmesh.ops.bisect_plane(
                bm,
                geom=geom,
                plane_co=(0.0, 0.0, z_lid),
                plane_no=(0.0, 0.0, 1.0),
                clear_inner=False,
                clear_outer=False,
            )

        bm.faces.ensure_lookup_table()
        to_del = []
        for f in bm.faces:
            fc = f.calc_center_median()
            r = math.hypot(fc.x, fc.y)
            in_lid_zone = (fc.z > z_lid + 1e-5) and (r < r_cut)
            if keep_lid:
                if not in_lid_zone:
                    to_del.append(f)
            else:
                if in_lid_zone:
                    to_del.append(f)
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context="FACES")

        # Keep only largest connected component on lid (knob+disc); on body drop tiny shards
        bm.verts.ensure_lookup_table()
        visited = set()
        comps = []
        for v in bm.verts:
            if v.index in visited:
                continue
            q = deque([v])
            visited.add(v.index)
            comp = []
            while q:
                cur = q.popleft()
                comp.append(cur)
                for ed in cur.link_edges:
                    ov = ed.other_vert(cur)
                    if ov.index not in visited:
                        visited.add(ov.index)
                        q.append(ov)
            comps.append(comp)
        comps.sort(key=len, reverse=True)
        if keep_lid and len(comps) > 1:
            # Keep component with highest Z (the crystal knob + lid)
            comps.sort(key=lambda c: max(v.co.z for v in c), reverse=True)
            del_v = [v for c in comps[1:] for v in c]
            bmesh.ops.delete(bm, geom=del_v, context="VERTS")
        elif not keep_lid and len(comps) > 1:
            keep_min = max(100, int(len(comps[0]) * 0.02))
            del_v = [v for c in comps[1:] if len(c) < keep_min for v in c]
            if del_v:
                bmesh.ops.delete(bm, geom=del_v, context="VERTS")

        # On lid: cap the flat bottom boundary loop & add inner seating lip
        if keep_lid:
            bedges = [e for e in bm.edges if e.is_boundary]
            if bedges:
                # Compute loop radius
                bverts = list({v for e in bedges for v in e.verts})
                r_lid_loop = sum(math.hypot(v.co.x, v.co.y) for v in bverts) / max(1, len(bverts))
                bmesh.ops.holes_fill(bm, edges=bedges, sides=0)
                # Ensure flat bottom normals point down
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
                bm.to_mesh(obj.data)
                bm.free()
                obj.data.update()
                # Add a recessed inner flange lip (4 mm tall) so lid seats cleanly inside neck
                flange_r = max(0.025, r_lid_loop - 0.0042)
                bpy.ops.mesh.primitive_cylinder_add(
                    vertices=48,
                    radius=flange_r,
                    depth=0.0045,
                    location=(0.0, 0.0, z_lid - 0.0022),
                )
                flange = bpy.context.object
                flange.name = "Lid_Flange_Tmp"
                bpy.ops.object.select_all(action="DESELECT")
                obj.select_set(True)
                flange.select_set(True)
                bpy.context.view_layer.objects.active = obj
                bpy.ops.object.join()
                return r_lid_loop
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        return 0.0

    r_loop = clean_cut(lid_obj, keep_lid=True)
    clean_cut(body_obj, keep_lid=False)
    print(f"[LID_SPLIT] r_lid_loop={r_loop:.4f}m body_verts={len(body_obj.data.vertices)} lid_verts={len(lid_obj.data.vertices)}", flush=True)
    return body_obj, lid_obj


def separate_handle_and_open_spout(body_obj, r_at, r_body_max):
    """Split solid +X handle loop off Teapot_Body so Solidify only thickens glass body & spout."""
    bm = bmesh.new()
    bm.from_mesh(body_obj.data)
    bm.faces.ensure_lookup_table()
    bm.verts.ensure_lookup_table()

    # Handle faces lie on +X strictly outside the pure glass body revolution radius + small weld offset
    handle_face_ids = set()
    for f in bm.faces:
        fc = f.calc_center_median()
        if fc.x > 0.015:
            rb = r_at(fc.z)
            r_xy = math.hypot(fc.x, fc.y)
            # Only exclude from body if clearly outside body wall (handle arches out to ~0.09-0.105m)
            if r_xy > rb + 0.0035 and fc.x > rb * 0.72:
                handle_face_ids.add(f.index)

    bm.free()
    print(f"[HANDLE_DETECT] candidate_handle_faces={len(handle_face_ids)}", flush=True)

    handle_obj = None
    if len(handle_face_ids) > 100:
        # Duplicate body -> handle
        handle_obj = body_obj.copy()
        handle_obj.data = body_obj.data.copy()
        handle_obj.name = "Teapot_Handle"
        bpy.context.collection.objects.link(handle_obj)

        # Keep only handle_face_ids in handle_obj, keep largest connected component
        bm_h = bmesh.new()
        bm_h.from_mesh(handle_obj.data)
        bm_h.faces.ensure_lookup_table()
        del_h = [f for f in bm_h.faces if f.index not in handle_face_ids]
        bmesh.ops.delete(bm_h, geom=del_h, context="FACES")
        # Cap the two small weld ends so handle is a neat closed solid rod
        be_h = [e for e in bm_h.edges if e.is_boundary]
        if be_h:
            bmesh.ops.holes_fill(bm_h, edges=be_h, sides=0)
        bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
        bm_h.to_mesh(handle_obj.data)
        bm_h.free()
        handle_obj.data.update()

        # Remove handle faces from body_obj and fill the two small glass weld holes before Solidify
        bm_b = bmesh.new()
        bm_b.from_mesh(body_obj.data)
        bm_b.faces.ensure_lookup_table()
        del_b = [f for f in bm_b.faces if f.index in handle_face_ids]
        bmesh.ops.delete(bm_b, geom=del_b, context="FACES")
        # Fill ONLY small boundary loops (weld holes on +X), NOT the top neck mouth!
        bm_b.edges.ensure_lookup_table()
        bedges = [e for e in bm_b.edges if e.is_boundary]
        # Group boundary edges into connected loops
        bseen = set()
        small_loops = []
        for e in bedges:
            if e.index in bseen:
                continue
            q = deque([e])
            bseen.add(e.index)
            loop = []
            while q:
                ce = q.popleft()
                loop.append(ce)
                for v in ce.verts:
                    for ne in v.link_edges:
                        if ne.is_boundary and ne.index not in bseen:
                            bseen.add(ne.index)
                            q.append(ne)
            pts = [v.co for le in loop for v in le.verts]
            cx = sum(p.x for p in pts) / len(pts)
            cz = sum(p.z for p in pts) / len(pts)
            if cx > 0.025 and cz < max(p.z for p in [v.co for v in bm_b.verts]) - 0.008:
                small_loops.append(loop)
        filled_welds = 0
        for lp in small_loops:
            bmesh.ops.holes_fill(bm_b, edges=lp, sides=0)
            filled_welds += 1
        bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
        bm_b.to_mesh(body_obj.data)
        bm_b.free()
        body_obj.data.update()
        print(f"[HANDLE_SPLIT] filled_body_weld_holes={filled_welds} handle_verts={len(handle_obj.data.vertices)}", flush=True)

    # Open pouring tip of the thick short spout cleanly with a flat bisect_plane perpendicular to spout_dir
    bm_s = bmesh.new()
    bm_s.from_mesh(body_obj.data)
    bm_s.verts.ensure_lookup_table()
    bm_s.faces.ensure_lookup_table()
    x_min = min(v.co.x for v in bm_s.verts)
    tip_band = [v.co for v in bm_s.verts if v.co.x < x_min + 0.012]
    inner_band = [v.co for v in bm_s.verts if x_min + 0.014 <= v.co.x < x_min + 0.026]
    removed_tip = 0
    if tip_band and inner_band:
        c_tip = sum(tip_band, Vector()) / len(tip_band)
        c_in = sum(inner_band, Vector()) / len(inner_band)
        spout_dir = (c_tip - c_in).normalized()
        spout_verts = [v for v in bm_s.verts if v.co.x < -0.055]
        if spout_verts:
            p_max = max(v.co.dot(spout_dir) for v in spout_verts)
            cut_proj = p_max - 0.0040
            cut_co = spout_dir * cut_proj
            # Restrict bisect to spout end region so nothing else is touched
            sel_f = [f for f in bm_s.faces if f.calc_center_median().x < -0.060]
            sel_e = {e for f in sel_f for e in f.edges}
            sel_v = {v for f in sel_f for v in f.verts}
            geom = list(sel_f) + list(sel_e) + list(sel_v)
            if geom:
                bmesh.ops.bisect_plane(
                    bm_s,
                    geom=geom,
                    plane_co=cut_co,
                    plane_no=spout_dir,
                    clear_inner=False,
                    clear_outer=False,
                )
            bm_s.faces.ensure_lookup_table()
            del_tip = [
                f for f in bm_s.faces
                if f.calc_center_median().x < -0.060 and f.calc_center_median().dot(spout_dir) > cut_proj + 1e-5
            ]
            if del_tip:
                bmesh.ops.delete(bm_s, geom=del_tip, context="FACES")
                removed_tip = len(del_tip)
    bm_s.to_mesh(body_obj.data)
    bm_s.free()
    body_obj.data.update()
    print(f"[SPOUT_OPEN] x_min={x_min:.4f} removed_cap_faces={removed_tip}", flush=True)
    return handle_obj


def solidify_body_and_shade(body_obj, handle_obj, lid_obj, thickness):
    # Apply inward Solidify to glass vessel + spout
    bpy.ops.object.select_all(action="DESELECT")
    body_obj.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    sol = body_obj.modifiers.new("Glass_Wall", "SOLIDIFY")
    sol.thickness = thickness
    sol.offset = -1.0
    sol.use_even_offset = True
    sol.use_rim = True
    sol.use_quality_normals = True
    bpy.ops.object.modifier_apply(modifier=sol.name)

    # Smooth shading (Blender 4.2 compatible: no mesh.use_auto_smooth)
    for ob in [body_obj, handle_obj, lid_obj]:
        if ob is None:
            continue
        for p in ob.data.polygons:
            p.use_smooth = True
        ob.data.update()

    # Keep lid rim & crystal knob facets crisp using edge angle -> EdgeSplit modifier
    if lid_obj is not None:
        bpy.ops.object.select_all(action="DESELECT")
        lid_obj.select_set(True)
        bpy.context.view_layer.objects.active = lid_obj
        es = lid_obj.modifiers.new("Crisp_Facets", "EDGE_SPLIT")
        es.use_edge_angle = True
        es.split_angle = math.radians(38.0)
        es.use_edge_sharp = True
        bpy.ops.object.modifier_apply(modifier=es.name)


def make_clay_mat():
    m = bpy.data.materials.new("Mat_Clay_Gate")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.34, 0.33, 0.31, 1.0)
    b.inputs["Roughness"].default_value = 0.52
    b.inputs["Metallic"].default_value = 0.0
    if "Transmission Weight" in b.inputs:
        b.inputs["Transmission Weight"].default_value = 0.0
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.48
    return m


def make_sweep():
    """Seamless 360-degree curved studio bowl (zero horizon edge from any orbit angle)."""
    segs = 48
    rings = [
        (0.0, 0.0), (0.28, 0.0), (0.55, 0.0),
        (0.75, 0.03), (0.95, 0.14), (1.12, 0.34),
        (1.25, 0.65), (1.35, 1.10),
    ]
    verts = [(0.0, 0.0, 0.0)]
    for r, z in rings[1:]:
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            verts.append((r * math.cos(a), r * math.sin(a), z))
    faces = []
    # center fan
    for i in range(segs):
        faces.append((0, 1 + i, 1 + (i + 1) % segs))
    for rj in range(len(rings) - 2):
        base0 = 1 + rj * segs
        base1 = base0 + segs
        for i in range(segs):
            ni = (i + 1) % segs
            faces.append((base0 + i, base1 + i, base1 + ni, base0 + ni))
    me = bpy.data.meshes.new("Clay_Sweep")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new("Clay_Sweep", me)
    bpy.context.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    m = bpy.data.materials.new("Mat_Clay_Sweep")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.80, 0.80, 0.78, 1.0)
    b.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.08
    me.materials.append(m)
    return ob


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def setup_clay_lights(center):
    def area(name, loc, energy, sx, sy, color):
        li = bpy.data.lights.new(name, "AREA")
        li.energy = energy
        li.shape = "RECTANGLE"
        li.size = sx
        li.size_y = sy
        li.color = color
        ob = bpy.data.objects.new(name, li)
        bpy.context.collection.objects.link(ob)
        ob.location = loc
        look_at(ob, center)
        return ob

    area("Key_L", (-0.58, -0.45, 0.50), 22.0, 0.48, 0.62, (1.0, 0.96, 0.92))
    area("Rim_R", (0.52, 0.36, 0.40), 16.0, 0.22, 0.58, (0.92, 0.95, 1.0))
    area("Fill_Top", (0.28, -0.40, 0.78), 3.8, 0.70, 0.70, (0.95, 0.96, 1.0))


def setup_cycles_cpu(res, samples):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = -0.15
    if sc.world is None:
        sc.world = bpy.data.worlds.new("ClayWorld")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.65, 0.65, 0.64, 1.0)
        bg.inputs[1].default_value = 0.22


def main():
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    Path(args.blend_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.glb_out).parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=args.input)

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    assert mesh_objs, f"No meshes imported from {args.input}"
    bpy.ops.object.select_all(action="DESELECT")
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    if len(mesh_objs) > 1:
        bpy.ops.object.join()
    raw = bpy.context.view_layer.objects.active
    raw.name = "Teapot_Raw"
    apply_transform(raw)
    clear_materials(raw)

    n_comp_raw, n_del_floaters = remove_small_islands(raw, min_ratio=0.01)
    print(f"[IMPORT] comps={n_comp_raw} deleted_floater_verts={n_del_floaters} raw_verts={len(raw.data.vertices)}", flush=True)

    lo, hi = center_and_scale(raw, args.rot_x_deg, args.rot_y_deg, args.rot_z_deg, args.target_width)
    z_max = hi.z

    # Voxel Remesh + Decimate + mild Smooth
    bpy.ops.object.select_all(action="DESELECT")
    raw.select_set(True)
    bpy.context.view_layer.objects.active = raw
    rm = raw.modifiers.new("VoxelRemesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = args.voxel
    rm.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=rm.name)
    post_remesh_stats = mesh_euler_and_stats(raw)
    print(f"[REMESH] {post_remesh_stats}", flush=True)

    cur_faces = len(raw.data.polygons)
    if cur_faces > args.target_faces:
        dc = raw.modifiers.new("Decimate", "DECIMATE")
        dc.decimate_type = "COLLAPSE"
        dc.ratio = args.target_faces / cur_faces
        bpy.ops.object.modifier_apply(modifier=dc.name)

    sm = raw.modifiers.new("MildSmooth", "SMOOTH")
    sm.factor = 0.2
    sm.iterations = 2
    bpy.ops.object.modifier_apply(modifier=sm.name)

    lo2, hi2 = world_bbox([raw])
    r_at, r_body_max, _ = estimate_body_radius_profile(raw, hi2.z)
    if args.lid_z > 0:
        z_lid = args.lid_z
        r_cut = args.lid_r_cut if args.lid_r_cut > 0 else min(0.058, r_body_max + 0.002)
    else:
        z_lid, r_cut = detect_lid_seam(raw, hi2.z, r_at)
        if args.lid_r_cut > 0:
            r_cut = args.lid_r_cut

    body_obj, lid_obj = separate_lid_and_body(raw, z_lid, r_cut)
    # Remove raw temp object
    bpy.data.objects.remove(raw, do_unlink=True)

    handle_obj = separate_handle_and_open_spout(body_obj, r_at, r_body_max)
    solidify_body_and_shade(body_obj, handle_obj, lid_obj, args.solidify_thickness)

    # Put clean parts into Kamolon_Teapot collection
    col = bpy.data.collections.new("Kamolon_Teapot")
    bpy.context.scene.collection.children.link(col)
    parts = [p for p in (body_obj, handle_obj, lid_obj) if p is not None]
    for p in parts:
        for old_c in list(p.users_collection):
            old_c.objects.unlink(p)
        col.objects.link(p)

    # Save clean blend & GLB before adding studio clay sweep/lights
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.blend_out))
    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.abspath(args.glb_out),
        use_selection=True,
        export_format="GLB",
    )

    flo, fhi = world_bbox(parts)
    audit = {
        "input_glb": args.input,
        "rot_deg": [args.rot_x_deg, args.rot_y_deg, args.rot_z_deg],
        "voxel_m": args.voxel,
        "solidify_thickness_m": args.solidify_thickness,
        "lid_seam_z_m": round(z_lid, 4),
        "lid_r_cut_m": round(r_cut, 4),
        "pure_body_radius_m": round(r_body_max, 4),
        "bbox_lo_m": [round(x, 4) for x in flo],
        "bbox_hi_m": [round(x, 4) for x in fhi],
        "dimensions_m": [round(fhi[i] - flo[i], 4) for i in range(3)],
        "post_remesh": post_remesh_stats,
        "parts": {p.name: mesh_euler_and_stats(p) for p in parts},
    }
    (out_dir / "teapot_mesh_audit.json").write_text(json.dumps(audit, indent=2))
    print("[AUDIT] " + json.dumps(audit), flush=True)

    if args.skip_render:
        return

    # Pure clay render stage
    clay_mat = make_clay_mat()
    for p in parts:
        p.data.materials.clear()
        p.data.materials.append(clay_mat)

    make_sweep()
    center = Vector((0.0, 0.0, 0.50 * fhi.z))
    setup_clay_lights(center)
    setup_cycles_cpu(args.res, args.samples)

    cam_data = bpy.data.cameras.new("ClayCam")
    cam = bpy.data.objects.new("ClayCam", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    views = [
        ("clay_front_match.png", (0.0, -0.455, 0.165), (-0.002, 0.0, 0.070), 75.0, 0.0),
        ("clay_lid_open_34.png", (-0.26, -0.41, 0.290), (0.0, 0.0, 0.088), 68.0, 0.036),
        ("clay_top.png", (0.0, -0.02, 0.50), (0.0, 0.0, 0.055), 72.0, 0.0),
        ("clay_rear_34.png", (0.31, 0.38, 0.23), (0.0, 0.0, 0.070), 70.0, 0.0),
    ]
    base_lid_z = lid_obj.location.z if lid_obj else 0.0
    for fname, loc, tgt, lens, lift in views:
        if lid_obj:
            lid_obj.location.z = base_lid_z + lift
        cam.location = loc
        cam_data.lens = lens
        look_at(cam, tgt)
        bpy.context.scene.render.filepath = str(out_dir / fname)
        bpy.ops.render.render(write_still=True)
        print(f"[RENDER_OK] {fname}", flush=True)
    if lid_obj:
        lid_obj.location.z = base_lid_z


if __name__ == "__main__":
    main()
