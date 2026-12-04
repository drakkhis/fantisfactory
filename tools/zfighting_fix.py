#!/usr/bin/env python3
"""Automatic coplanar / near-coplanar Z-fighting resolver for FantisFactory Blender meshes."""

from __future__ import annotations

import re
from collections import defaultdict

import bmesh
import bpy
import numpy as np
from mathutils import Vector

DIST_TOL = 0.002  # 2.0 mm in meters
COS_TOL = 0.999  # ~2.56 degrees
MIN_OVERLAP_AREA = 1e-6  # 1 mm^2
MIN_OVERLAP_FRAC = 0.01  # 1% of smaller triangle
OFFSET = 0.0035  # 3.5 mm separation step


def _is_collision_or_proxy(name: str) -> bool:
    up = name.upper()
    return up.startswith(("UCX_", "UBX_", "USP_", "UCP_")) or "HIDDENVFXPROXY" in up or "VFXSOCKETS" in up


def _get_lod_group(name: str) -> str:
    m = re.search(r"_(LOD\d+)$", name, re.IGNORECASE)
    return m.group(1).upper() if m else "BASE"


def _clip_poly_halfplane(poly, a, b, eps=1e-9):
    if not poly:
        return []
    abx = b[0] - a[0]
    aby = b[1] - a[1]
    out = []
    n = len(poly)
    for k in range(n):
        p1 = poly[k]
        p2 = poly[(k + 1) % n]
        d1 = abx * (p1[1] - a[1]) - aby * (p1[0] - a[0])
        d2 = abx * (p2[1] - a[1]) - aby * (p2[0] - a[0])
        in1 = d1 >= -eps
        in2 = d2 >= -eps
        if in1 and in2:
            out.append(p2)
        elif in1 and not in2:
            denom = d1 - d2
            if abs(denom) > 1e-15:
                t = d1 / denom
                out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
        elif not in1 and in2:
            denom = d1 - d2
            if abs(denom) > 1e-15:
                t = d1 / denom
                out.append((p1[0] + t * (p2[0] - p1[0]), p1[1] + t * (p2[1] - p1[1])))
            out.append(p2)
    return out


def _poly_area_2d(poly) -> float:
    n = len(poly)
    if n < 3:
        return 0.0
    s = 0.0
    for k in range(n):
        x1, y1 = poly[k]
        x2, y2 = poly[(k + 1) % n]
        s += x1 * y2 - x2 * y1
    return 0.5 * abs(s)


def _tri_overlap_area_2d(v0_i, v1_i, v2_i, n_i, v0_j, v1_j, v2_j) -> float:
    ref = np.array([1.0, 0.0, 0.0]) if abs(n_i[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    u = np.cross(n_i, ref)
    u /= np.linalg.norm(u)
    v = np.cross(n_i, u)

    def proj(p):
        d = p - v0_i
        return (float(np.dot(d, u)), float(np.dot(d, v)))

    p_i = [proj(v0_i), proj(v1_i), proj(v2_i)]
    area_signed = 0.0
    for k in range(3):
        x1, y1 = p_i[k]
        x2, y2 = p_i[(k + 1) % 3]
        area_signed += x1 * y2 - x2 * y1
    if area_signed < 0:
        p_i = [p_i[0], p_i[2], p_i[1]]

    poly = [proj(v0_j), proj(v1_j), proj(v2_j)]
    for k in range(3):
        poly = _clip_poly_halfplane(poly, p_i[k], p_i[(k + 1) % 3])
        if len(poly) < 3:
            return 0.0
    return _poly_area_2d(poly)


def _find_coplanar_patch(bm, start_face):
    n0 = start_face.normal.copy()
    if n0.length < 1e-8:
        return {start_face}
    n0.normalize()
    c0 = start_face.calc_center_median()
    patch = {start_face}
    stack = [start_face]
    while stack:
        f = stack.pop()
        for e in f.edges:
            for f2 in e.link_faces:
                if f2 in patch or f2.normal.length < 1e-8:
                    continue
                if f2.normal.normalized().dot(n0) > 0.999 and abs((f2.calc_center_median() - c0).dot(n0)) < 1e-4:
                    patch.add(f2)
                    stack.append(f2)
    return patch


def _min_thickness_along_neg_n(verts, n_world: Vector, mat_inv_rot) -> float:
    n_loc = (mat_inv_rot @ n_world).normalized()
    min_d = 1e9
    for v in verts:
        for e in v.link_edges:
            d = (v.co - e.other_vert(v).co).dot(n_loc)
            if d > 1e-5:
                min_d = min(min_d, d)
    return min_d


def resolve_object_group(mesh_objs: list[bpy.types.Object], max_iters: int = 4) -> int:
    total_moved = 0
    for _it in range(max_iters):
        all_tris, tri_meta = [], []
        for oi, obj in enumerate(mesh_objs):
            mesh = obj.data
            mesh.calc_loop_triangles()
            nv, nt = len(mesh.vertices), len(mesh.loop_triangles)
            if nv == 0 or nt == 0:
                continue
            coords = np.empty(nv * 3, dtype=np.float64)
            mesh.vertices.foreach_get("co", coords)
            mat = np.array(obj.matrix_world, dtype=np.float64)
            coords_w = coords.reshape(nv, 3) @ mat[:3, :3].T + mat[:3, 3]
            tri_idx = np.empty(nt * 3, dtype=np.int32)
            mesh.loop_triangles.foreach_get("vertices", tri_idx)
            poly_idx = np.empty(nt, dtype=np.int32)
            mesh.loop_triangles.foreach_get("polygon_index", poly_idx)
            all_tris.append(coords_w[tri_idx.reshape(nt, 3)])
            for pi in poly_idx:
                tri_meta.append((oi, int(pi)))

        if not all_tris:
            break
        tris = np.concatenate(all_tris, axis=0)
        m_tris = len(tris)
        if m_tris < 2:
            break

        v0, v1, v2 = tris[:, 0, :], tris[:, 1, :], tris[:, 2, :]
        cross = np.cross(v1 - v0, v2 - v0)
        da = np.linalg.norm(cross, axis=1)
        valid = da > 2e-10
        if np.sum(valid) < 2:
            break

        tris = tris[valid]
        v0, v1, v2 = tris[:, 0, :], tris[:, 1, :], tris[:, 2, :]
        normals = cross[valid] / da[valid, None]
        areas = 0.5 * da[valid]
        centers = (v0 + v1 + v2) / 3.0
        tri_meta = [tri_meta[k] for k, ok in enumerate(valid) if ok]
        m_tris = len(tris)

        bmin = tris.min(axis=1) - DIST_TOL
        bmax = tris.max(axis=1) + DIST_TOL
        best_axis, best_cost, best_order, best_hi = 0, None, None, None
        for ax in range(3):
            order = np.argsort(bmin[:, ax])
            hi = np.searchsorted(bmin[order, ax], bmax[order, ax], side="right")
            cost = int(np.sum(hi - np.arange(m_tris) - 1))
            if best_cost is None or cost < best_cost:
                best_cost, best_axis, best_order, best_hi = cost, ax, order, hi

        order = best_order
        v0, v1, v2 = v0[order], v1[order], v2[order]
        normals, areas, centers = normals[order], areas[order], centers[order]
        bmin, bmax = bmin[order], bmax[order]
        tri_meta = [tri_meta[k] for k in order]
        hi = best_hi
        ax1, ax2 = [a for a in range(3) if a != best_axis]

        conflicts, seen_poly_pairs = [], set()
        for i in range(m_tris - 1):
            j_end = int(hi[i])
            if j_end <= i + 1:
                continue
            js = np.arange(i + 1, j_end)
            mask = (
                (bmax[i, ax1] >= bmin[js, ax1]) & (bmin[i, ax1] <= bmax[js, ax1])
                & (bmax[i, ax2] >= bmin[js, ax2]) & (bmin[i, ax2] <= bmax[js, ax2])
            )
            js = js[mask]
            if len(js) == 0:
                continue
            dots = normals[js] @ normals[i]
            js = js[dots > COS_TOL]
            if len(js) == 0:
                continue
            s_dists = (centers[js] - v0[i]) @ normals[i]
            mask_d = np.abs(s_dists) <= DIST_TOL
            js, s_dists = js[mask_d], s_dists[mask_d]
            for k, j in enumerate(js):
                ma, mb = tri_meta[i], tri_meta[j]
                if ma == mb:
                    continue
                pk = (min(ma, mb), max(ma, mb))
                if pk in seen_poly_pairs:
                    continue
                ov = _tri_overlap_area_2d(v0[i], v1[i], v2[i], normals[i], v0[j], v1[j], v2[j])
                if ov > MIN_OVERLAP_AREA and ov > MIN_OVERLAP_FRAC * min(areas[i], areas[j]):
                    seen_poly_pairs.add(pk)
                    conflicts.append((ma[0], ma[1], mb[0], mb[1], normals[i], float(s_dists[k])))

        if not conflicts:
            break

        bms = {}
        for oi, obj in enumerate(mesh_objs):
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bm.faces.ensure_lookup_table()
            bm.verts.ensure_lookup_table()
            bms[oi] = bm

        patch_cache = {}

        def get_patch_info(oi, fi, n_w):
            if (oi, fi) in patch_cache:
                return patch_cache[(oi, fi)]
            bm = bms[oi]
            if fi >= len(bm.faces):
                return None
            patch = _find_coplanar_patch(bm, bm.faces[fi])
            pkey = (oi, min(pf.index for pf in patch))
            info = (pkey, patch, n_w)
            for pf in patch:
                patch_cache[(oi, pf.index)] = info
            return info

        edges = defaultdict(set)
        patch_info_map = {}
        below_score = defaultdict(int)
        dup_faces_to_delete = defaultdict(set)
        same_patch_offsets = []
        for oi_a, pi_a, oi_b, pi_b, n_w, s_dist in conflicts:
            ia = get_patch_info(oi_a, pi_a, n_w)
            ib = get_patch_info(oi_b, pi_b, n_w)
            if ia is None or ib is None:
                continue
            if ia[0] == ib[0]:
                bm = bms[oi_a]
                fa, fb = bm.faces[pi_a], bm.faces[pi_b]
                if set(fa.verts) == set(fb.verts):
                    dup_faces_to_delete[oi_a].add(pi_b)
                else:
                    same_patch_offsets.append((oi_a, pi_a, pi_b, n_w))
                continue
            pa, pb = ia[0], ib[0]
            patch_info_map[pa] = ia
            patch_info_map[pb] = ib
            if s_dist > 1e-5:
                below_score[pa] += 1
            elif s_dist < -1e-5:
                below_score[pb] += 1
            edges[pa].add(pb)
            edges[pb].add(pa)

        def patch_area(pkey):
            return sum(pf.calc_area() for pf in patch_info_map[pkey][1])

        nodes = sorted(patch_info_map.keys(), key=lambda pk: (below_score[pk], -patch_area(pk)))
        color = {}
        for pk in nodes:
            used = {color[nb] for nb in edges[pk] if nb in color}
            c = 0
            while c in used:
                c += 1
            color[pk] = c

        vert_deltas = defaultdict(lambda: np.zeros(3, dtype=np.float64))
        for pk, c in color.items():
            if c == 0:
                continue
            t_oi = pk[0]
            _, patch, n_w = patch_info_map[pk]
            patch_verts = {v for pf in patch for v in pf.verts}
            if not patch_verts:
                continue
            mat_inv_rot = mesh_objs[t_oi].matrix_world.to_3x3().inverted()
            thick = _min_thickness_along_neg_n(patch_verts, Vector(n_w), mat_inv_rot)
            step = c * OFFSET
            delta_w = (n_w * step) if thick < step + 0.001 else (-n_w * step)
            for v in patch_verts:
                vert_deltas[(t_oi, v.index)] += delta_w

        if not vert_deltas and not dup_faces_to_delete and not same_patch_offsets:
            for bm in bms.values():
                bm.free()
            break

        for oi_a, pi_a, pi_b, n_w in same_patch_offsets:
            bm = bms[oi_a]
            fa, fb = bm.faces[pi_a], bm.faces[pi_b]
            unshared = [v for v in fb.verts if v not in fa.verts]
            if unshared:
                for v in unshared:
                    vert_deltas[(oi_a, v.index)] += -n_w * OFFSET

        for (oi, vi), delta_w in vert_deltas.items():
            mat_inv_rot = mesh_objs[oi].matrix_world.to_3x3().inverted()
            bms[oi].verts[vi].co += mat_inv_rot @ Vector(delta_w)
            total_moved += 1

        for oi, fis in dup_faces_to_delete.items():
            bm = bms[oi]
            faces_del = [bm.faces[fi] for fi in sorted(fis, reverse=True) if fi < len(bm.faces)]
            if faces_del:
                bmesh.ops.delete(bm, geom=faces_del, context="FACES")
                total_moved += len(faces_del)

        for oi, bm in bms.items():
            bm.normal_update()
            bm.to_mesh(mesh_objs[oi].data)
            bm.free()
            mesh_objs[oi].data.update()

    return total_moved


def resolve_zfighting(export_col: bpy.types.Collection) -> int:
    lod_groups: dict[str, list[bpy.types.Object]] = defaultdict(list)
    for obj in export_col.objects:
        if obj.type != "MESH" or _is_collision_or_proxy(obj.name):
            continue
        lod_groups[_get_lod_group(obj.name)].append(obj)
    total = 0
    for objs in lod_groups.values():
        total += resolve_object_group(objs)
    return total

    for v in verts:
        for e in v.link_edges:
            d = (v.co - e.other_vert(v).co).dot(n_loc)
            if d > 1e-5:
                min_d = min(min_d, d)
    return min_d
