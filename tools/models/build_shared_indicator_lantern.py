#!/usr/bin/env python3
"""
Procedural flame texture & Blender 5.3.0 generator for the global FantisFactory
Fantasy Production Indicator Lantern:
  - Assets generated:
      1. assets/textures/custom/indicator_lantern/T_FF_IndicatorFlame_Albedo.png
      2. assets/textures/custom/indicator_lantern/T_FF_IndicatorFlame_Reflection.png
      3. assets/blender/shared/SM_FF_IndicatorLantern.blend
      4. assets/exports/shared/meshes/SM_FF_IndicatorLantern.fbx
      5. assets/qa/shared/QA_SM_FF_IndicatorLantern.png
  - Exact pivot & footprint parity with vanilla SM_ProductionLight_01:
      * Wall mounting shield flush against Blender Y = 0.00 m
      * Lamp post & lantern cage centerline at Blender (0.00, +0.28, Z)
      * Total height Z = -0.05 .. +3.28 m
  - Live PerInstanceCustomData (Pattern, R, G, B) colors the 3D magical flame
    through MI_FF_IndicatorFlame (child of vanilla MI_ProdLight / MMU_ProductionLight)
    with strictly ZERO new base UMaterials (preserves 5 ShaderMapHashes).

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shared_indicator_lantern.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from PIL import Image

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "indicator_lantern"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "shared" / "SM_FF_IndicatorLantern.blend"
FBX_OUT = REPO_ROOT / "assets" / "exports" / "shared" / "meshes" / "SM_FF_IndicatorLantern.fbx"
QA_OUT = REPO_ROOT / "assets" / "qa" / "shared" / "QA_SM_FF_IndicatorLantern.png"

SUB_LIGHTS = [
    ("Studio_Key_Light", Vector((3.8, -3.2, 4.6)), 380.0, 2.2),
    ("Studio_Fill_Light", Vector((-3.6, -2.2, 2.2)), 180.0, 3.0),
    ("Studio_Rim_Light", Vector((-2.4, 3.6, 3.8)), 260.0, 2.2),
]


def generate_flame_textures() -> tuple[Path, Path]:
    """
    Generate 512x512 Albedo + ReflectionMap for MI_FF_IndicatorFlame (parent: MI_ProdLight):
      - Blender UV v=0 (bottom of PNG, row H-1) -> dark soot/wick collar (emissive=18)
      - Blender UV v=0.18..1.0 (upper PNG) -> muted neutral smoky base + full B-channel emissive mask
        with vertical flame-streak variation so PerInstanceCustomData RGB drives all state colors cleanly.
    """
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    size = 512
    # y=0 is top of image (v_blender=1.0), y=H-1 is bottom of image (v_blender=0.0)
    y_norm = np.linspace(1.0, 0.0, size, dtype=np.float32)[:, None]
    x_norm = np.linspace(0.0, 1.0, size, dtype=np.float32)[None, :]

    # Seamless horizontal flame lick modulation in U
    phase = x_norm * (2.0 * math.pi)
    lick_wave = (
        0.50 * np.sin(3.0 * phase + 1.8 * y_norm)
        + 0.30 * np.sin(5.0 * phase - 2.6 * y_norm)
        + 0.20 * np.cos(8.0 * phase + 4.1 * y_norm)
    )

    # Smoothstep from dark charred wick (v < 0.14) to luminous flame body (v >= 0.18)
    wick_t = np.clip((y_norm - 0.08) / 0.12, 0.0, 1.0)
    wick_smooth = wick_t * wick_t * (3.0 - 2.0 * wick_t)

    # Tip softness gradient (still bright so tip reads cleanly from distance)
    tip_fade = np.clip(1.0 - 0.22 * np.maximum(0.0, y_norm - 0.55) / 0.45, 0.72, 1.0)

    # Albedo: dark when extinguished/unpowered (0,0,0), slightly cool soot-grey on flame body
    r_alb = 24.0 + 38.0 * wick_smooth + 8.0 * lick_wave * wick_smooth
    g_alb = 20.0 + 44.0 * wick_smooth + 8.0 * lick_wave * wick_smooth
    b_alb = 22.0 + 48.0 * wick_smooth + 6.0 * lick_wave * wick_smooth
    albedo = np.stack(
        [
            np.clip(r_alb, 16, 86),
            np.clip(g_alb, 14, 88),
            np.clip(b_alb, 16, 92),
            np.full((size, size), 255.0, dtype=np.float32),
        ],
        axis=-1,
    ).astype(np.uint8)

    # ReflectionMap: R = Roughness (235 matte), G = Metallic (0), B = Emissive Mask (255 core), A = 255 AO
    emissive = (18.0 + 237.0 * wick_smooth * tip_fade + 12.0 * lick_wave * wick_smooth)
    refl = np.stack(
        [
            np.full((size, size), 235.0, dtype=np.float32),
            np.zeros((size, size), dtype=np.float32),
            np.clip(emissive, 14.0, 255.0),
            np.full((size, size), 255.0, dtype=np.float32),
        ],
        axis=-1,
    ).astype(np.uint8)

    bc_path = TEX_DIR / "T_FF_IndicatorFlame_Albedo.png"
    refl_path = TEX_DIR / "T_FF_IndicatorFlame_Reflection.png"
    Image.fromarray(albedo, mode="RGBA").save(bc_path)
    Image.fromarray(refl, mode="RGBA").save(refl_path)
    print(f"[OK] Generated {bc_path.name} & {refl_path.name} ({size}x{size})")
    return bc_path, refl_path


def _ensure_flame_preview_material(bc_path: Path, refl_path: Path) -> bpy.types.Material:
    """Create Blender preview material for MI_FF_IndicatorFlame (slot name maps in UE manifest)."""
    name = "MI_FF_IndicatorFlame"
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.20, 0.08, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.14, 1.0, 0.34, 1.0)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 4.5
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.008,
    smooth: bool = True,
    sharp_deg: float = 40.0,
    recalc_normals: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=sharp_deg,
        recalc_normals=recalc_normals,
    )


def _bm_loft_tube_var(
    rings: list[tuple[Vector, float, float, float]],
    segs: int,
    preserve_uv: bool = False,
) -> bmesh.types.BMesh:
    """Loft closed tube across [(center, rx, ry, v_coord), ...] capping bottom & top poles."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    tag_layer = (
        bm.faces.layers.int.get(mp._PRESERVE_UV_LAYER) or bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)
    ) if preserve_uv else None

    v_rings: list[list[bmesh.types.BMVert]] = []
    for c, rx, ry, _v in rings:
        ring_v = []
        for i in range(segs):
            th = (2.0 * math.pi * i) / segs
            p = c + Vector((rx * math.cos(th), ry * math.sin(th), 0.0))
            ring_v.append(bm.verts.new(p))
        v_rings.append(ring_v)

    bot_v = bm.verts.new(rings[0][0] + Vector((0.0, 0.0, -0.005)))
    top_v = bm.verts.new(rings[-1][0] + Vector((0.0, 0.0, 0.015)))

    for r_idx in range(len(v_rings) - 1):
        r0 = v_rings[r_idx]
        r1 = v_rings[r_idx + 1]
        v0 = rings[r_idx][3]
        v1 = rings[r_idx + 1][3]
        for i in range(segs):
            ni = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
            if tag_layer is not None:
                f[tag_layer] = 1
            if preserve_uv:
                u0 = 0.02 + 0.96 * (i / segs)
                u1 = 0.02 + 0.96 * ((i + 1) / segs)
                for loop, uv in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                    loop[uv_layer].uv = uv

    for i in range(segs):
        ni = (i + 1) % segs
        fb = bm.faces.new((v_rings[0][ni], v_rings[0][i], bot_v))
        ft = bm.faces.new((v_rings[-1][i], v_rings[-1][ni], top_v))
        if tag_layer is not None:
            fb[tag_layer] = 1
            ft[tag_layer] = 1
        if preserve_uv:
            for lp in fb.loops:
                lp[uv_layer].uv = (0.5, 0.02)
            for lp in ft.loops:
                lp[uv_layer].uv = (0.5, 0.98)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_loft_scroll_bar(
    pts: list[tuple[float, float, float]],
    hx: float,
    hy_z: float,
) -> bmesh.types.BMesh:
    """Watertight swept iron strap along polyline in YZ plane (hx = half-width X, hy_z = half-thickness)."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    n = len(pts)
    pvec = [Vector(p) for p in pts]
    for idx, p in enumerate(pvec):
        if idx == 0:
            tan = (pvec[1] - pvec[0]).normalized()
        elif idx == n - 1:
            tan = (pvec[-1] - pvec[-2]).normalized()
        else:
            tan = (pvec[idx + 1] - pvec[idx - 1]).normalized()
        side = Vector((1.0, 0.0, 0.0))
        up = side.cross(tan).normalized()
        corners = [
            p - side * hx - up * hy_z,
            p + side * hx - up * hy_z,
            p + side * hx + up * hy_z,
            p - side * hx + up * hy_z,
        ]
        rings.append([bm.verts.new(c) for c in corners])
    for i in range(n - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((a[k], a[nk], b[nk], b[k]))
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_tapered_open_hex_glass(
    cy: float,
    z0: float,
    z1: float,
    r0: float,
    r1: float,
    segments: int = 6,
) -> bmesh.types.BMesh:
    """Single-walled tapered crystal lantern glass panes with strictly outward normals & preserved UVs."""
    bm = bmesh.new()
    bot_ring: list[bmesh.types.BMVert] = []
    top_ring: list[bmesh.types.BMVert] = []
    for k in range(segments):
        th = 2.0 * math.pi * k / float(segments)
        bot_ring.append(bm.verts.new((r0 * math.cos(th), cy + r0 * math.sin(th), z0)))
        top_ring.append(bm.verts.new((r1 * math.cos(th), cy + r1 * math.sin(th), z1)))

    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    tag_layer = bm.faces.layers.int.get(mp._PRESERVE_UV_LAYER) or bm.faces.layers.int.new(mp._PRESERVE_UV_LAYER)
    for k in range(segments):
        kn = (k + 1) % segments
        u0 = (k / float(segments)) * 2.0
        u1 = ((k + 1) / float(segments)) * 2.0
        face = bm.faces.new((bot_ring[k], bot_ring[kn], top_ring[kn], top_ring[k]))
        face[tag_layer] = 1
        face.smooth = False
        for loop, uv in zip(face.loops, ((u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0))):
            loop[uv_layer].uv = uv
    return bm


def _build_flame_bmesh(cy: float) -> bmesh.types.BMesh:
    """Sculpt volumetric teardrop magical flame core + 3 spiralling flame licks around (0, cy, Z)."""
    bm = bmesh.new()

    # Core teardrop flame Z = 1.97 .. 2.66 (v = 0.02 -> 0.98)
    core_profile = [
        # (z, dx, dy, rx, ry, v)
        (1.970,  0.000, 0.000, 0.048, 0.048, 0.02),
        (2.035,  0.004, 0.002, 0.095, 0.095, 0.14),
        (2.125,  0.010, 0.006, 0.128, 0.128, 0.28),
        (2.230,  0.006, 0.010, 0.124, 0.120, 0.44),
        (2.345, -0.008, 0.005, 0.096, 0.092, 0.60),
        (2.460, -0.012, -0.006, 0.060, 0.058, 0.76),
        (2.565,  0.004, -0.008, 0.028, 0.028, 0.90),
        (2.655,  0.012,  0.004, 0.008, 0.008, 0.98),
    ]
    core_rings = [
        (Vector((dx, cy + dy, z)), rx, ry, v)
        for (z, dx, dy, rx, ry, v) in core_profile
    ]
    core_bm = _bm_loft_tube_var(core_rings, segs=10, preserve_uv=True)
    mp._append_bm(bm, core_bm)

    # 3 spiralling asymmetric flame tongues hugging core
    for k in range(3):
        a0 = math.radians(k * 120.0 + 18.0)
        z_top = 2.46 + (k % 2) * 0.08
        t_rings = []
        steps = 5
        for s in range(steps):
            u_t = s / float(steps - 1)
            z = 2.00 + u_t * (z_top - 2.00)
            ang = a0 + u_t * 0.85
            orbit_r = 0.092 * math.sin(math.pi * (0.12 + 0.76 * u_t)) + 0.018
            rad = max(0.007, 0.046 * math.sin(math.pi * (0.15 + 0.80 * u_t)) * (1.0 - 0.35 * u_t))
            v_uv = 0.14 + 0.82 * u_t
            t_rings.append((Vector((orbit_r * math.cos(ang), cy + orbit_r * math.sin(ang), z)), rad, rad * 0.85, v_uv))
        lick_bm = _bm_loft_tube_var(t_rings, segs=5, preserve_uv=True)
        mp._append_bm(bm, lick_bm)

    return bm


def build_indicator_lantern() -> None:
    bc_path, refl_path = generate_flame_textures()

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    col = toolkit._get_or_create_collection("Export_Model")

    mats = mp.ensure_t9_materials()
    mats["MI_FF_IndicatorFlame"] = _ensure_flame_preview_material(bc_path, refl_path)

    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    glass = mats["M_FF_ClearCisternGlass"]
    flame_mat = mats["MI_FF_IndicatorFlame"]

    parts: list[bpy.types.Object] = []
    cy = 0.28  # Matches vanilla SM_ProductionLight_01 post centerline (Blender +0.28m)

    # 1. Wall-Mount Shield Backplate & Anchoring Foot Shoe (flush at Blender Y = 0.00 m!)
    parts.append(_p("Lant_WallPlate", mp.bm_box((0.0, 0.025, 0.22), (0.28, 0.05, 0.52)), iron, col, bevel=0.010))
    for rz in (0.04, 0.42):
        parts.append(_p(f"Lant_WallBand_{rz:.2f}", mp.bm_box((0.0, 0.045, rz), (0.31, 0.055, 0.075)), brass, col, bevel=0.0))
        for sx in (-0.095, 0.095):
            parts.append(_p(f"Lant_Riv_{sx:.2f}_{rz:.2f}", mp.bm_cylinder((sx, 0.068, rz), 0.018, 0.024, 6, "Y"), iron, col, bevel=0.0))

    # Flat anchoring shoe on Z = 0 supporting top-mounted pedestals cleanly across Y=[0.00, +0.36]
    parts.append(_p("Lant_FootShoe", mp.bm_box((0.0, 0.19, 0.00), (0.26, 0.34, 0.085)), iron, col, bevel=0.008))

    # Scrolled S-curve wrought-iron gooseneck arm + lower diagonal strut
    scroll_pts = [
        (0.0, 0.035, 0.36),
        (0.0, 0.120, 0.48),
        (0.0, 0.220, 0.72),
        (0.0, 0.275, 1.04),
        (0.0, cy, 1.38),
    ]
    parts.append(_p("Lant_ScrollArm", _bm_loft_scroll_bar(scroll_pts, 0.036, 0.034), iron, col, bevel=0.0))
    parts.append(_p("Lant_LowerStrut", mp.bm_beam((0.0, 0.04, 0.08), (0.0, cy, 0.46), 0.065, 0.065), iron, col, bevel=0.0))

    # 2. Fluted Forged Lamp Post (0.0, +0.28, Z=0.04..1.72)
    parts.append(_p("Lant_PostPedestal", mp.bm_frustum(0.04, 0.16, 0.115, 0.115, 0.082, 0.082, cx=0.0, cy=cy), brass, col, bevel=0.0))
    parts.append(_p("Lant_PostShaft", mp.bm_cylinder((0.0, cy, 0.90), 0.068, 1.50, 8, "Z", radius2=0.056), iron, col, bevel=0.0))
    for cz, r_out in ((0.56, 0.094), (1.14, 0.088)):
        parts.append(_p(f"Lant_PostCollar_{cz:.2f}", mp.bm_tube_ring((0.0, cy, cz), r_out, 0.052, 0.065, 8, "Z"), brass, col, bevel=0.0))

    # Flared Iron Pendant & Capital Bracket under Lantern Bowl
    parts.append(_p("Lant_DropPend", mp.bm_frustum(1.56, 1.72, 0.05, 0.05, 0.135, 0.135, cx=0.0, cy=cy), iron, col, bevel=0.0))
    parts.append(_p("Lant_DishRing", mp.bm_cylinder((0.0, cy, 1.78), 0.24, 0.12, 6, "Z", radius2=0.255), iron, col, bevel=0.008))

    # 3. Burnished Brass Oil Reservoir & Fluted Burner/Wick Cup (Z = 1.84 .. 1.98)
    parts.append(_p("Lant_OilBowl", mp.bm_cylinder((0.0, cy, 1.89), 0.165, 0.11, 8, "Z", radius2=0.14), brass, col, bevel=0.0))
    parts.append(_p("Lant_WickCollar", mp.bm_cylinder((0.0, cy, 1.96), 0.078, 0.065, 8, "Z", radius2=0.064), brass, col, bevel=0.0))

    # 4. Hexagonal Gothic Lantern Cage (Z = 1.84 .. 2.75) - rotated 30 deg so flat facets face +-Y
    for k in range(6):
        th = math.radians(k * 60.0)
        x0, y0 = 0.232 * math.cos(th), cy + 0.232 * math.sin(th)
        x1, y1 = 0.305 * math.cos(th), cy + 0.305 * math.sin(th)
        parts.append(_p(f"Lant_Mullion_{k}", mp.bm_beam((x0, y0, 1.84), (x1, y1, 2.74), 0.032, 0.032), iron, col, bevel=0.0))

    # Lower, mid, and upper hexagonal iron/brass cage frames (open rings outside glass)
    parts.append(_p("Lant_SillRing", mp.bm_tube_ring((0.0, cy, 1.86), 0.248, 0.215, 0.055, 6, "Z"), iron, col, bevel=0.0))
    parts.append(_p("Lant_MidBand", mp.bm_tube_ring((0.0, cy, 2.29), 0.278, 0.252, 0.042, 6, "Z"), iron, col, bevel=0.0))
    parts.append(_p("Lant_EaveCornice", mp.bm_tube_ring((0.0, cy, 2.74), 0.345, 0.265, 0.072, 6, "Z"), brass, col, bevel=0.005))

    # 5. Steep Peaked Gothic Roof, Cupola & Finial (Z = 2.77 .. 3.28)
    parts.append(_p("Lant_RoofHood", mp.bm_frustum(2.77, 3.06, 0.320, 0.320, 0.115, 0.115, cx=0.0, cy=cy), iron, col, bevel=0.008))
    parts.append(_p("Lant_RoofCollar", mp.bm_cylinder((0.0, cy, 3.08), 0.125, 0.055, 6, "Z"), brass, col, bevel=0.0))
    parts.append(_p("Lant_Cupola", mp.bm_frustum(3.10, 3.20, 0.088, 0.088, 0.036, 0.036, cx=0.0, cy=cy), iron, col, bevel=0.0))
    parts.append(_p("Lant_Finial", mp.bm_frustum(3.20, 3.29, 0.032, 0.032, 0.005, 0.005, cx=0.0, cy=cy), brass, col, bevel=0.0))

    # 6. Clear Crystal Hexagonal Glass Panes (single-walled, inset ~1.5 cm inside iron mullions, 0 Z-fighting)
    parts.append(_p(
        "Lant_Glass",
        _bm_tapered_open_hex_glass(cy, 1.87, 2.72, 0.210, 0.274, segments=6),
        glass,
        col,
        bevel=0.0,
        smooth=False,
        recalc_normals=False,
    ))

    # 7. Sculpted Volumetric 3D Magical Flame (slot MI_FF_IndicatorFlame)
    parts.append(_p("Lant_Flame", _build_flame_bmesh(cy), flame_mat, col, bevel=0.0, smooth=True, sharp_deg=70.0, recalc_normals=False))

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    print(f"[SM_FF_IndicatorLantern] Pre-export tris={tris} (budget 2500)")
    if tris > 2500:
        raise RuntimeError(f"SM_FF_IndicatorLantern pre-export tri count {tris} exceeds 2500!")

    mp.finalize_and_export_hero(
        mesh_name="SM_FF_IndicatorLantern",
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=iron,
        cam_loc=Vector((2.15, -1.75, 2.35)),
        target=Vector((0.0, 0.22, 1.65)),
        lights=SUB_LIGHTS,
        blend_out=BLEND_OUT,
        fbx_out=FBX_OUT,
        cam_lens=40.0,
        texels_per_meter=0.80,
        sockets=[],
        qa_out=QA_OUT,
    )


if __name__ == "__main__":
    build_indicator_lantern()
