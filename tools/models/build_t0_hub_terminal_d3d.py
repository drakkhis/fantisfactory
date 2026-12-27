#!/usr/bin/env python3
"""
Phase 4 Assembler & Ledger-Page Restorer for The HUB Milestone Podium
("Keeper's Ledger" / SM_FF_HubTerminal, overriding Build_HubTerminal_C).

Inputs:
  - pipeline/ai_refinement/clean_retopo/hub_milestone_podium_baked.blend (LowMesh, 4,800 tris)
  - assets/textures/custom/hub_img2mesh/T_FF_HubTerminal_{BaseColor,NormalDX,ORM}.png

Steps performed deterministically:
  1. Smoothly flattens the corrugated Direct3D page relief on LowMesh while keeping
     the mesh 100% watertight and all stone/oak/brass/lantern topology intact.
  2. Restores clean, upright illuminated medieval Guild Charter artwork onto the exact
     barycentric UV triangles of both open ledger pages (BaseColor + flat DX Normal +
     matte paper ORM), with a 6px bleed dilation guard so mipmaps never sample borders.
  3. Orients & scales SM_FF_HubTerminal cleanly to 0.975 x 0.859 x 1.700 m centered at
     (0.0, -0.56) with Z in [+1.340, +3.040] m (matching HubTerminalStage1and2_static +
     Keep -66.6 cm mount offset), adds Lightmap UV1, WeightedNormal, white Col vertex
     color, UCX_SM_FF_HubTerminal_01 collision, exports FBX, and renders QA strip.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t0_hub_terminal_d3d.py
"""

from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

BAKED_BLEND = REPO_ROOT / "pipeline" / "ai_refinement" / "clean_retopo" / "hub_milestone_podium_baked.blend"
TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "hub_img2mesh"
BC_TEX = TEX_DIR / "T_FF_HubTerminal_BaseColor.png"
NX_TEX = TEX_DIR / "T_FF_HubTerminal_NormalDX.png"
ORM_TEX = TEX_DIR / "T_FF_HubTerminal_ORM.png"

BLEND_OUT = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_HubTerminal.blend"
FBX_OUT = REPO_ROOT / "assets" / "exports" / "tier00" / "SM_FF_HubTerminal.fbx"
QA_OUT = REPO_ROOT / "assets" / "exports" / "tier00" / "qa" / "QA_SM_FF_HubTerminal.png"

# Verified 3D bounding boxes for the two open ledger pages inside hub_milestone_podium_baked.blend
# (x_min, x_max, y_min, y_max, z_min, z_max, is_left) — UV-layout-independent at any poly budget!
PAGE_BOXES_3D = (
    ("LEFT", -0.140, -0.004, -0.175, +0.020, +0.162, +0.252, True),
    ("RIGHT", +0.004, +0.138, -0.175, +0.020, +0.162, +0.252, False),
)


def _set_white_byte_color(mesh: bpy.types.Mesh, name: str = "Col") -> None:
    attr = mesh.color_attributes.get(name)
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            mesh.color_attributes.remove(attr)
        attr = mesh.color_attributes.new(name=name, type="BYTE_COLOR", domain="CORNER")
    n_loops = len(mesh.loops)
    if n_loops > 0:
        attr.data.foreach_set("color", [1.0] * (n_loops * 4))


def _keep_only_uvmap(mesh: bpy.types.Mesh) -> None:
    if len(mesh.uv_layers) == 0:
        mesh.uv_layers.new(name="UVMap")
    else:
        if "UVMap" not in mesh.uv_layers:
            mesh.uv_layers[0].name = "UVMap"
        for uv in list(mesh.uv_layers):
            if uv.name != "UVMap":
                mesh.uv_layers.remove(uv)
    uv0 = mesh.uv_layers["UVMap"]
    mesh.uv_layers.active = uv0
    uv0.active_render = True


def _append_lowmesh(baked_blend: Path, export_col: bpy.types.Collection) -> bpy.types.Object:
    if not baked_blend.exists():
        raise FileNotFoundError(f"Missing baked blend file: {baked_blend}")
    with bpy.data.libraries.load(str(baked_blend), link=False) as (data_from, data_to):
        if "LowMesh" not in data_from.objects:
            raise RuntimeError(f"'LowMesh' object not found inside {baked_blend}")
        data_to.objects = ["LowMesh"]
    lo = bpy.data.objects.get("LowMesh") or data_to.objects[0]
    toolkit._link_exclusively(lo, export_col)
    return lo


def _collect_page_faces_3d(
    bm: bmesh.types.BMesh, box3d: tuple[float, float, float, float, float, float]
) -> set[bmesh.types.BMFace]:
    x0, x1, y0, y1, z0, z1 = box3d
    faces: set[bmesh.types.BMFace] = set()
    for f in bm.faces:
        if f.normal.z < 0.65:
            continue
        c = f.calc_center_median()
        if x0 <= c.x <= x1 and y0 <= c.y <= y1 and z0 <= c.z <= z1:
            faces.add(f)
    return faces


def _draw_ink_text_lines(
    draw: ImageDraw.ImageDraw,
    rng: random.Random,
    x0: int,
    x1: int,
    y_start: int,
    n_lines: int,
    spacing: int = 16,
    ink: tuple[int, int, int] = (72, 50, 30),
) -> None:
    for r in range(n_lines):
        yy = y_start + r * spacing
        cx = x0
        line_end = x1 - (rng.randint(40, 110) if r == n_lines - 1 else rng.randint(0, 18))
        while cx < line_end - 18:
            seg = min(rng.randint(16, 48), line_end - cx)
            w_thick = 2 if rng.random() > 0.25 else 3
            draw.line([(cx, yy), (cx + seg, yy + rng.randint(-1, 1))], fill=ink, width=w_thick)
            cx += seg + rng.randint(7, 13)


def _synthesize_charter_page(is_left: bool, w: int = 512, h: int = 768) -> np.ndarray:
    """Render an upright, crisp medieval Guild Charter page (w x h uint8 RGB)."""
    rng = random.Random(1042 if is_left else 2089)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    s = xx / max(w - 1, 1)
    t = yy / max(h - 1, 1)

    # Warm cream aged parchment base with subtle paper fiber noise + edge warmth
    np_rng = np.random.default_rng(1042 if is_left else 2089)
    grain = np_rng.normal(0.0, 2.6, size=(h, w, 1)).astype(np.float32)
    edge_dist = np.maximum(np.abs(s - 0.5) * 2.0, np.abs(t - 0.5) * 2.0)
    vig = np.clip((edge_dist - 0.65) / 0.35, 0.0, 1.0) ** 1.6
    # Subtle spine shadow near book fold (right edge for left page, left edge for right page)
    spine_d = (1.0 - s) if is_left else s
    spine_sh = np.clip((0.14 - spine_d) / 0.14, 0.0, 1.0) ** 1.8

    base = np.zeros((h, w, 3), dtype=np.float32)
    base[:, :, 0] = 235.0 - 20.0 * vig - 52.0 * spine_sh
    base[:, :, 1] = 218.0 - 26.0 * vig - 56.0 * spine_sh
    base[:, :, 2] = 178.0 - 30.0 * vig - 54.0 * spine_sh
    base = np.clip(base + grain, 0, 255).astype(np.uint8)

    img = Image.fromarray(base, mode="RGB")
    draw = ImageDraw.Draw(img)

    ink_dark = (68, 46, 28)
    ink_mid = (96, 68, 42)
    crimson = (146, 46, 32)
    gold = (176, 132, 48)

    # Outer double-ruled illuminated frame (shifted slightly away from spine)
    m_out_l = 42 if is_left else 62
    m_out_r = w - (62 if is_left else 42)
    m_top, m_bot = 46, h - 46
    draw.rectangle([m_out_l, m_top, m_out_r, m_bot], outline=ink_mid, width=4)
    draw.rectangle([m_out_l + 10, m_top + 10, m_out_r - 10, m_bot - 10], outline=crimson, width=2)
    for cx, cy in ((m_out_l + 5, m_top + 5), (m_out_r - 5, m_top + 5), (m_out_l + 5, m_bot - 5), (m_out_r - 5, m_bot - 5)):
        draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=gold, outline=ink_dark, width=2)

    ix0, ix1 = m_out_l + 28, m_out_r - 28

    if is_left:
        # Illuminated Drop-Cap + Header Block
        draw.rectangle([ix0, m_top + 26, ix0 + 68, m_top + 94], fill=(164, 54, 34), outline=gold, width=3)
        draw.line([(ix0 + 16, m_top + 80), (ix0 + 16, m_top + 40), (ix0 + 34, m_top + 62), (ix0 + 52, m_top + 40), (ix0 + 52, m_top + 80)], fill=(238, 214, 152), width=4)
        draw.line([(ix0 + 82, m_top + 40), (ix1 - 12, m_top + 40)], fill=crimson, width=4)
        _draw_ink_text_lines(draw, rng, ix0 + 82, ix1, m_top + 62, 3, spacing=15, ink=ink_dark)
        _draw_ink_text_lines(draw, rng, ix0, ix1, m_top + 114, 4, spacing=17, ink=ink_dark)

        # Framed Medieval Keep & Spire Gateway Elevation Schematic
        fx0, fy0, fx1, fy1 = ix0 + 6, m_top + 194, ix1 - 6, m_bot - 148
        draw.rectangle([fx0, fy0, fx1, fy1], outline=ink_mid, width=3)
        fcx = (fx0 + fx1) // 2
        gnd_y = fy1 - 36
        # Ground & Plinth
        draw.line([(fx0 + 18, gnd_y), (fx1 - 18, gnd_y)], fill=ink_dark, width=3)
        draw.rectangle([fcx - 110, gnd_y - 26, fcx + 110, gnd_y], outline=ink_dark, width=3)
        # Flanking Towers & Pitched Gable
        draw.rectangle([fcx - 94, gnd_y - 165, fcx - 56, gnd_y - 26], outline=ink_dark, width=3)
        draw.polygon([(fcx - 102, gnd_y - 165), (fcx - 75, gnd_y - 220), (fcx - 48, gnd_y - 165)], outline=ink_dark, width=3)
        draw.rectangle([fcx + 56, gnd_y - 165, fcx + 94, gnd_y - 26], outline=ink_dark, width=3)
        draw.polygon([(fcx + 48, gnd_y - 165), (fcx + 75, gnd_y - 220), (fcx + 102, gnd_y - 165)], outline=ink_dark, width=3)
        # Central Spire & Gateway Arch
        draw.polygon([(fcx - 56, gnd_y - 150), (fcx, fy0 + 26), (fcx + 56, gnd_y - 150)], outline=ink_dark, width=3)
        draw.line([(fcx, fy0 + 18), (fcx, gnd_y - 20)], fill=crimson, width=2)
        draw.arc([fcx - 36, gnd_y - 112, fcx + 36, gnd_y - 26], 180, 360, fill=ink_dark, width=3)
        draw.line([(fcx - 36, gnd_y - 69), (fcx - 36, gnd_y - 26)], fill=ink_dark, width=3)
        draw.line([(fcx + 36, gnd_y - 69), (fcx + 36, gnd_y - 26)], fill=ink_dark, width=3)
        # Concentric Geometric Construction Arcs
        draw.arc([fcx - 118, gnd_y - 236, fcx + 118, gnd_y], 195, 345, fill=ink_mid, width=2)

        _draw_ink_text_lines(draw, rng, ix0, ix1, fy1 + 24, 5, spacing=18, ink=ink_dark)
    else:
        # Illuminated Header Line + Two Engineering Vignettes (Arch & Astrolabe)
        draw.line([(ix0, m_top + 38), (ix1 - 40, m_top + 38)], fill=crimson, width=4)
        box_w = (ix1 - ix0 - 18) // 2
        b1x0, b1x1 = ix0, ix0 + box_w
        b2x0, b2x1 = ix0 + box_w + 18, ix1
        by0, by1 = m_top + 60, m_top + 250
        draw.rectangle([b1x0, by0, b1x1, by1], outline=ink_mid, width=3)
        draw.rectangle([b2x0, by0, b2x1, by1], outline=ink_mid, width=3)

        # Left vignette: Timber Truss & Stone Archway
        cx1, cy1 = (b1x0 + b1x1) // 2, by1 - 26
        draw.rectangle([cx1 - 46, by0 + 48, cx1 + 46, cy1], outline=ink_dark, width=3)
        draw.polygon([(cx1 - 54, by0 + 48), (cx1, by0 + 16), (cx1 + 54, by0 + 48)], outline=ink_dark, width=3)
        draw.arc([cx1 - 24, cy1 - 64, cx1 + 24, cy1 - 12], 180, 360, fill=ink_dark, width=3)
        draw.line([(cx1 - 24, cy1 - 38), (cx1 - 24, cy1)], fill=ink_dark, width=3)
        draw.line([(cx1 + 24, cy1 - 38), (cx1 + 24, cy1)], fill=ink_dark, width=3)

        # Right vignette: Astrolabe / Gear Seal & Compass Lines
        cx2, cy2 = (b2x0 + b2x1) // 2, (by0 + by1) // 2
        for r in (56, 40, 18):
            draw.ellipse([cx2 - r, cy2 - r, cx2 + r, cy2 + r], outline=ink_dark, width=2 if r < 56 else 3)
        draw.line([(cx2 - 64, cy2), (cx2 + 64, cy2)], fill=crimson, width=2)
        draw.line([(cx2, cy2 - 64), (cx2, cy2 + 64)], fill=crimson, width=2)
        draw.line([(cx2 - 42, cy2 - 42), (cx2 + 42, cy2 + 42)], fill=ink_mid, width=2)

        # Milestone Ledger Rows with Gold/Crimson Wax Seal Checkmarks
        draw.line([(ix0, by1 + 22), (ix1, by1 + 22)], fill=ink_mid, width=2)
        _draw_ink_text_lines(draw, rng, ix0, ix1, by1 + 40, 2, spacing=17, ink=ink_dark)

        row_y = by1 + 92
        for k in range(5):
            draw.rectangle([ix0 + 4, row_y - 10, ix0 + 26, row_y + 12], outline=ink_dark, width=2, fill=gold if k < 3 else None)
            if k < 3:
                draw.line([(ix0 + 8, row_y + 2), (ix0 + 13, row_y + 8), (ix0 + 22, row_y - 5)], fill=crimson, width=3)
            _draw_ink_text_lines(draw, rng, ix0 + 40, ix1, row_y - 4, 2, spacing=14, ink=ink_dark)
            row_y += 46

        # Guild Wax Signet Circle Bottom-Right
        sx, sy = ix1 - 46, m_bot - 56
        draw.ellipse([sx - 28, sy - 28, sx + 28, sy + 28], fill=(154, 48, 34), outline=ink_dark, width=3)
        draw.ellipse([sx - 18, sy - 18, sx + 18, sy + 18], outline=gold, width=2)

    return np.asarray(img, dtype=np.uint8)


def _rasterize_and_restore_page_textures(src_mesh: bpy.types.Mesh) -> None:
    """Smoothly restore flat DX normals, matte paper ORM, and illuminated pages on UV islands."""
    for p in (BC_TEX, NX_TEX, ORM_TEX):
        if not p.exists():
            raise FileNotFoundError(f"Missing Phase 3 texture: {p}")

    bc_arr = np.asarray(Image.open(BC_TEX).convert("RGB"), dtype=np.uint8).copy()
    nx_arr = np.asarray(Image.open(NX_TEX).convert("RGB"), dtype=np.uint8).copy()
    orm_arr = np.asarray(Image.open(ORM_TEX).convert("RGB"), dtype=np.uint8).copy()
    h, w, _ = bc_arr.shape

    bm = bmesh.new()
    bm.from_mesh(src_mesh)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bm.normal_update()
    uv_lay = bm.loops.layers.uv["UVMap"]

    # Slight paper texture noise for NormalDX & ORM so paper feels tactile in UE5 lighting
    rng = np.random.default_rng(7711)

    for label, x0_b, x1_b, y0_b, y1_b, z0_b, z1_b, is_left in PAGE_BOXES_3D:
        page_faces = _collect_page_faces_3d(bm, (x0_b, x1_b, y0_b, y1_b, z0_b, z1_b))
        if not page_faces:
            raise RuntimeError(f"No 3D faces found for {label} book page")

        tris: list[tuple[np.ndarray, np.ndarray]] = []
        all_xy: list[tuple[float, float]] = []
        all_uv_px: list[tuple[float, float]] = []
        for f in page_faces:
            lps = list(f.loops)
            uvs_px = np.array(
                [[l[uv_lay].uv.x * w, (1.0 - l[uv_lay].uv.y) * h] for l in lps],
                dtype=np.float64,
            )
            xys_3d = np.array([[l.vert.co.x, l.vert.co.y] for l in lps], dtype=np.float64)
            tris.append((uvs_px, xys_3d))
            all_xy.extend((float(p[0]), float(p[1])) for p in xys_3d)
            all_uv_px.extend((float(p[0]), float(p[1])) for p in uvs_px)

        xs = [p[0] for p in all_xy]
        ys = [p[1] for p in all_xy]
        x_min, x_max = min(xs), max(xs)
        y_min, y_max = min(ys), max(ys)

        # Cropped pixel region spanning all UV triangles of this page + bleed pad
        pad = 12
        px0 = max(0, int(math.floor(min(p[0] for p in all_uv_px))) - pad)
        px1 = min(w, int(math.ceil(max(p[0] for p in all_uv_px))) + pad)
        py0 = max(0, int(math.floor(min(p[1] for p in all_uv_px))) - pad)
        py1 = min(h, int(math.ceil(max(p[1] for p in all_uv_px))) + pad)
        pw, ph = px1 - px0, py1 - py0

        island_mask = np.zeros((ph, pw), dtype=bool)
        world_x = np.zeros((ph, pw), dtype=np.float32)
        world_y = np.zeros((ph, pw), dtype=np.float32)

        for uvs_px, xys_3d in tris:
            (uA, vA), (uB, vB), (uC, vC) = uvs_px
            denom = (vB - vC) * (uA - uC) + (uC - uB) * (vA - vC)
            if abs(denom) < 1e-8:
                continue
            tx0 = max(px0, int(math.floor(min(uA, uB, uC))))
            tx1 = min(px1, int(math.ceil(max(uA, uB, uC))) + 1)
            ty0 = max(py0, int(math.floor(min(vA, vB, vC))))
            ty1 = min(py1, int(math.ceil(max(vA, vB, vC))) + 1)
            if tx1 <= tx0 or ty1 <= ty0:
                continue
            yy_t, xx_t = np.mgrid[ty0:ty1, tx0:tx1].astype(np.float64)
            gx = xx_t + 0.5
            gy = yy_t + 0.5
            inv_d = 1.0 / denom
            wA = ((vB - vC) * (gx - uC) + (uC - uB) * (gy - vC)) * inv_d
            wB = ((vC - vA) * (gx - uC) + (uA - uC) * (gy - vC)) * inv_d
            wC = 1.0 - wA - wB
            inside = (wA >= -1e-4) & (wB >= -1e-4) & (wC >= -1e-4)
            if np.any(inside):
                sl = (slice(ty0 - py0, ty1 - py0), slice(tx0 - px0, tx1 - px0))
                island_mask[sl][inside] = True
                world_x[sl][inside] = (wA[inside] * xys_3d[0, 0] + wB[inside] * xys_3d[1, 0] + wC[inside] * xys_3d[2, 0]).astype(np.float32)
                world_y[sl][inside] = (wA[inside] * xys_3d[0, 1] + wB[inside] * xys_3d[1, 1] + wC[inside] * xys_3d[2, 1]).astype(np.float32)

        # Synthesize upright crisp charter page & sample using exact 3D page (s, t)
        page_rgb = _synthesize_charter_page(is_left=is_left, w=512, h=768)
        ph_tex, pw_tex, _ = page_rgb.shape

        s_norm = np.clip((world_x - x_min) / max(x_max - x_min, 1e-6), 0.0, 1.0)
        t_norm = np.clip((y_max - world_y) / max(y_max - y_min, 1e-6), 0.0, 1.0)

        # Bilinear lookup into crisp 512x768 artwork
        fx = s_norm * (pw_tex - 1)
        fy = t_norm * (ph_tex - 1)
        ix0_p = np.clip(np.floor(fx).astype(np.int32), 0, pw_tex - 2)
        iy0_p = np.clip(np.floor(fy).astype(np.int32), 0, ph_tex - 2)
        ax = (fx - ix0_p)[..., None]
        ay = (fy - iy0_p)[..., None]
        p00 = page_rgb[iy0_p, ix0_p].astype(np.float32)
        p10 = page_rgb[iy0_p, ix0_p + 1].astype(np.float32)
        p01 = page_rgb[iy0_p + 1, ix0_p].astype(np.float32)
        p11 = page_rgb[iy0_p + 1, ix0_p + 1].astype(np.float32)
        sampled_bc = (p00 * (1 - ax) * (1 - ay) + p10 * ax * (1 - ay) + p01 * (1 - ax) * ay + p11 * ax * ay)
        sampled_bc = np.clip(sampled_bc + 0.5, 0, 255).astype(np.uint8)

        # Spine shadow & gentle tangent normal arch near center fold
        spine_d = (1.0 - s_norm) if is_left else s_norm
        spine_curve = np.clip((0.15 - spine_d) / 0.15, 0.0, 1.0)
        nx_val = np.full((ph, pw, 3), [128.0, 128.0, 255.0], dtype=np.float32)
        nx_tilt = (22.0 if is_left else -22.0) * spine_curve
        nx_val[:, :, 0] += nx_tilt + rng.normal(0.0, 1.0, size=(ph, pw))
        nx_val[:, :, 1] += rng.normal(0.0, 1.0, size=(ph, pw))
        sampled_nx = np.clip(nx_val + 0.5, 0, 255).astype(np.uint8)

        ao_val = 242.0 - 65.0 * (spine_curve ** 1.6)
        sampled_orm = np.zeros((ph, pw, 3), dtype=np.uint8)
        sampled_orm[:, :, 0] = np.clip(ao_val, 160, 250).astype(np.uint8)
        sampled_orm[:, :, 1] = 224  # crisp matte parchment roughness
        sampled_orm[:, :, 2] = 0    # dielectric

        # Dilate 6px bleed outward into UV margin without spilling onto unrelated islands (16px gap)
        valid = island_mask.copy()
        bc_patch = bc_arr[py0:py1, px0:px1].copy()
        nx_patch = nx_arr[py0:py1, px0:px1].copy()
        orm_patch = orm_arr[py0:py1, px0:px1].copy()

        bc_patch[valid] = sampled_bc[valid]
        nx_patch[valid] = sampled_nx[valid]
        orm_patch[valid] = sampled_orm[valid]

        for _step in range(6):
            grown = valid.copy()
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                src_y = slice(max(0, -dy), ph - max(0, dy))
                dst_y = slice(max(0, dy), ph - max(0, -dy))
                src_x = slice(max(0, -dx), pw - max(0, dx))
                dst_x = slice(max(0, dx), pw - max(0, -dx))
                fill = valid[src_y, src_x] & (~grown[dst_y, dst_x])
                if np.any(fill):
                    bc_patch[dst_y, dst_x][fill] = bc_patch[src_y, src_x][fill]
                    nx_patch[dst_y, dst_x][fill] = nx_patch[src_y, src_x][fill]
                    orm_patch[dst_y, dst_x][fill] = orm_patch[src_y, src_x][fill]
                    grown[dst_y, dst_x][fill] = True
            valid = grown

        bc_arr[py0:py1, px0:px1] = bc_patch
        nx_arr[py0:py1, px0:px1] = nx_patch
        orm_arr[py0:py1, px0:px1] = orm_patch
        print(f"[PAGE_TEX] Restored {label} charter page ({int(island_mask.sum()):,} px, reader X=[{x_min:+.3f},{x_max:+.3f}], Y=[{y_min:+.3f},{y_max:+.3f}])")

    bm.free()
    Image.fromarray(bc_arr, mode="RGB").save(BC_TEX, format="PNG")
    Image.fromarray(nx_arr, mode="RGB").save(NX_TEX, format="PNG")
    Image.fromarray(orm_arr, mode="RGB").save(ORM_TEX, format="PNG")


def _flatten_page_geometry(mesh: bpy.types.Mesh) -> None:
    """Project corrugated Direct3D book page vertices smoothly onto curved open-book planes."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    for label, x0_b, x1_b, y0_b, y1_b, z0_b, z1_b, _is_left in PAGE_BOXES_3D:
        p_faces = _collect_page_faces_3d(bm, (x0_b, x1_b, y0_b, y1_b, z0_b, z1_b))
        if not p_faces:
            continue
        p_verts = {v for f in p_faces for v in f.verts}
        pts = np.array([[v.co.x, v.co.y, v.co.z] for v in p_verts], dtype=np.float64)
        A = np.c_[pts[:, 0], pts[:, 1], np.ones(len(pts))]
        coef, *_ = np.linalg.lstsq(A, pts[:, 2], rcond=None)
        x_min, x_max = float(pts[:, 0].min()), float(pts[:, 0].max())

        smoothed_int = 0
        shaved_bnd = 0
        for v in p_verts:
            z_plane = float(coef[0] * v.co.x + coef[1] * v.co.y + coef[2])
            s = (v.co.x - x_min) / max(x_max - x_min, 1e-6)
            z_arch = z_plane + 0.004 * math.sin(math.pi * max(0.0, min(1.0, s)))
            if all(lf in p_faces for lf in v.link_faces):
                v.co.z = z_arch
                smoothed_int += 1
            elif v.co.z > z_arch + 0.0025:
                # Shave high corrugated spikes along upper page rim while keeping book thickness & spine crease
                v.co.z = z_arch + 0.0025
                shaved_bnd += 1
        print(f"[PAGE_GEO] Smoothed {label} page: {smoothed_int} interior verts flattened, {shaved_bnd} rim spikes shaved")

    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()


def build_hub_terminal() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")

    for obj in list(export_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    lo = _append_lowmesh(BAKED_BLEND, export_col)
    _keep_only_uvmap(lo.data)

    # Restore clean upright medieval ledger artwork in 2D texture maps BEFORE binding PBR preview material
    _rasterize_and_restore_page_textures(lo.data)

    # Smoothly flatten corrugated open-book relief on LowMesh while keeping watertight manifold topology
    _flatten_page_geometry(lo.data)

    # Assign DX-aware preview PBR material from restored textures
    mat_term = toolkit._build_pbr_material_from_paths("M_FF_HubTerminal", BC_TEX, NX_TEX, ORM_TEX)
    lo.data.materials.clear()
    lo.data.materials.append(mat_term)

    # Keep 0 deg Z rotation (verified: rear crest/lanterns at +Y, front sloped ledger & shield at -Y)
    # Uniformly scale so total height matches vanilla 1.700m (~0.975 x 0.859 x 1.700 m)
    bpy.ops.object.select_all(action="DESELECT")
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    zs = [v.co.z for v in lo.data.vertices]
    scale_factor = 1.700 / max(max(zs) - min(zs), 1e-4)
    lo.matrix_world = Matrix.Diagonal((scale_factor, scale_factor, scale_factor, 1.0)) @ lo.matrix_world
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    verts_co = [lo.matrix_world @ v.co for v in lo.data.vertices]
    min_x, max_x = min(v.x for v in verts_co), max(v.x for v in verts_co)
    min_y, max_y = min(v.y for v in verts_co), max(v.y for v in verts_co)
    min_z = min(v.z for v in verts_co)

    # Seat at XY=(0.0, -0.56), Z in [+1.340, +3.040]m matching HubTerminalStage1and2_static + Keep -66.6cm offset
    shift = Vector((-(min_x + max_x) * 0.5, -0.56 - (min_y + max_y) * 0.5, 1.340 - min_z))
    lo.location += shift
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    mesh_name = "SM_FF_HubTerminal"
    lo.name = mesh_name
    lo.data.name = f"{mesh_name}_Mesh"
    _keep_only_uvmap(lo.data)

    # Create UV1 Lightmap without altering UV0 UVMap
    uv1 = lo.data.uv_layers.new(name="Lightmap")
    lo.data.uv_layers.active = uv1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    lo.data.uv_layers.active = lo.data.uv_layers["UVMap"]
    lo.data.uv_layers["UVMap"].active_render = True

    mp.apply_weighted_normals(lo)
    _set_white_byte_color(lo.data, "Col")

    pts = [lo.matrix_world @ Vector(c) for c in lo.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    tris = sum(max(1, len(p.vertices) - 2) for p in lo.data.polygons)

    # UCX collision wrapper
    mat_iron = mp.ensure_t0_materials()["M_FF_WroughtIron"]
    ucx = mp.create_part(
        f"UCX_{mesh_name}_01",
        mp.bm_box((0.0, -0.56, 2.19), (max(1.16, sz[0] + 0.04), max(0.84, sz[1] + 0.04), 1.70)),
        mat_iron,
        export_col,
        bevel_width=0.0,
        smooth=False,
    )
    ucx.display_type = "WIRE"
    ucx.hide_render = True

    # Frame Studio_Icon_Camera from front -Y 3/4 hero angle
    cam_loc = Vector((-2.4, -3.1, 3.05))
    target = Vector((0.0, -0.56, 2.19))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 46.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in (
        ("Studio_Key_Light", Vector((-3.6, -4.0, 5.2)), 200.0, 2.8),
        ("Studio_Fill_Light", Vector((3.4, -3.2, 3.8)), 95.0, 3.2),
        ("Studio_Rim_Light", Vector((2.6, 3.2, 4.8)), 120.0, 2.8),
    ):
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    mat_names = [m.name if m else "<None>" for m in lo.data.materials]
    uv_names = [u.name for u in lo.data.uv_layers]
    print(
        f"[OK] Built {mesh_name}: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, "
        f"min=({mn[0]:.3f}, {mn[1]:.3f}, {mn[2]:.3f}), max=({mx[0]:.3f}, {mx[1]:.3f}, {mx[2]:.3f}), "
        f"tris={tris:,}, mats={mat_names}, uvs={uv_names}"
    )

    if tris > 50000:
        raise RuntimeError(f"Triangle budget exceeded: {tris} > 50000")
    if uv_names != ["UVMap", "Lightmap"]:
        raise RuntimeError(f"Unexpected UV layers: {uv_names}")

    BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    rc = toolkit.cmd_validate_export(BLEND_OUT, FBX_OUT)
    if rc != 0:
        return rc

    mp.render_qa_sheet(BLEND_OUT, QA_OUT, cam_loc, target, cam_lens=46.0, samples=32)
    return 0


if __name__ == "__main__":
    raise SystemExit(build_hub_terminal())
