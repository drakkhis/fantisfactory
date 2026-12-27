#!/usr/bin/env python3
"""
Phase 2 Equipment Procedural Blender 5.3.0 Generator:
  1. SM_FF_HoverGrip_L & SM_FF_HoverGrip_R  -> Equip_HoverPack_C 1P controller_l / controller_r grips
  2. SM_FF_SteamTimberSaw                   -> Equip_Chainsaw_C 1P/3P weapon mesh (RightHandle pivot)
  3. SM_FF_SteamTimberSaw_Item              -> Desc_Chainsaw_C grounded conveyor/pickup mesh + icons

All held/attached meshes remain in exact vanilla skeletal bind-pose component space (NEVER grounded!).
Only *_Item meshes are centered XY and grounded Z=0.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_phase2_equipment.py
"""

from __future__ import annotations

import argparse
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

REF_HOVER_1P = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Equipment"
    / "HoverPack"
    / "Mesh"
    / "SK_1pHoverPack_01.glb"
)
REF_CHAINSAW = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Equipment"
    / "Chainsaw"
    / "Mesh"
    / "SK_Chainsaw_01.glb"
)

EQUIP_T7_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "equipment"
BLEND_T7_DIR = REPO_ROOT / "assets" / "blender" / "tier07" / "equipment"
QA_T7_DIR = REPO_ROOT / "assets" / "exports" / "tier07" / "qa"
TEX_HOVER_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "tier07" / "hover_grip"

EQUIP_T3_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "equipment"
ITEM_T3_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "items"
ICON_T3_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "icons"
BLEND_T3_DIR = REPO_ROOT / "assets" / "blender" / "tier03" / "equipment"
QA_T3_DIR = REPO_ROOT / "assets" / "exports" / "tier03" / "qa"

for d in (
    EQUIP_T7_DIR,
    BLEND_T7_DIR,
    QA_T7_DIR,
    TEX_HOVER_DIR,
    EQUIP_T3_DIR,
    ITEM_T3_DIR,
    ICON_T3_DIR,
    BLEND_T3_DIR,
    QA_T3_DIR,
):
    d.mkdir(parents=True, exist_ok=True)

HOVER_BAKE_RES = 1024
HOVER_BAKE_MARGIN = 8

HOVER_PBR_SOURCES = {
    "mahogany": REPO_ROOT / "assets" / "textures" / "custom" / "mahogany" / "T_FF_Mahogany_BaseColor.png",
    "leather": REPO_ROOT / "assets" / "textures" / "ue_ready" / "brown_leather" / "T_brown_leather_BaseColor.png",
    "brass": REPO_ROOT / "assets" / "textures" / "custom" / "brass" / "T_FF_Brass_BaseColor.png",
    "sungold": REPO_ROOT / "assets" / "textures" / "custom" / "sungold" / "T_FF_SunGold_BaseColor.png",
    "mithril": REPO_ROOT / "assets" / "textures" / "ue_ready" / "Metal055A" / "T_Metal055A_BaseColor.png",
    "iron": REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron" / "T_FF_WroughtIron_BaseColor.png",
}

GRIP_LIGHTS = [
    ("Studio_Key_Light", Vector((0.35, -0.58, 1.48)), 95.0, 0.7),
    ("Studio_Fill_Light", Vector((0.98, -0.68, 1.05)), 55.0, 1.0),
    ("Studio_Rim_Light", Vector((0.68, 0.35, 1.42)), 75.0, 0.8),
]

SAW_LIGHTS = [
    ("Studio_Key_Light", Vector((1.35, -1.65, 1.25)), 240.0, 1.5),
    ("Studio_Fill_Light", Vector((-1.45, -1.20, 0.85)), 120.0, 2.0),
    ("Studio_Rim_Light", Vector((-0.85, 1.35, 1.15)), 165.0, 1.5),
]


def _setup_scene(ref_glb: Path | None = None) -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t4_materials()
    if ref_glb is not None and ref_glb.exists():
        before = {o.as_pointer() for o in bpy.data.objects}
        bpy.ops.import_scene.gltf(filepath=str(ref_glb))
        for o in list(bpy.data.objects):
            if o.as_pointer() not in before:
                if o.name == "Icosphere":
                    bpy.data.objects.remove(o, do_unlink=True)
                    continue
                toolkit._link_exclusively(o, ref_col)
                o.hide_render = True
                o.display_type = "WIRE"
    return export_col, mats


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.002,
    smooth: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1 if bevel > 0.0 else 0,
        smooth=smooth,
        sharp_angle_deg=44.0,
    )


def _bm_octa_crystal(center: tuple[float, float, float], r: float, h: float, rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bmesh.types.BMesh:
    bm = bmesh.new()
    sides = 6
    ring = [
        bm.verts.new((r * math.cos(2.0 * math.pi * k / sides), r * math.sin(2.0 * math.pi * k / sides), 0.0))
        for k in range(sides)
    ]
    top = bm.verts.new((0.0, 0.0, h * 0.5))
    bot = bm.verts.new((0.0, 0.0, -h * 0.5))
    for k in range(sides):
        kn = (k + 1) % sides
        bm.faces.new((ring[k], ring[kn], top))
        bm.faces.new((ring[kn], ring[k], bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


def _bm_torus_tilted(
    center: tuple[float, float, float],
    major_r: float,
    minor_r: float,
    rot_deg: tuple[float, float, float],
    major_seg: int = 18,
    minor_seg: int = 5,
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(major_seg):
        th = 2.0 * math.pi * i / float(major_seg)
        ct, st = math.cos(th), math.sin(th)
        ring: list[bmesh.types.BMVert] = []
        for j in range(minor_seg):
            ph = 2.0 * math.pi * j / float(minor_seg)
            rc = major_r + minor_r * math.cos(ph)
            ring.append(bm.verts.new((rc * ct, rc * st, minor_r * math.sin(ph))))
        rings.append(ring)
    for i in range(major_seg):
        inext = (i + 1) % major_seg
        r0, r1 = rings[i], rings[inext]
        for j in range(minor_seg):
            jn = (j + 1) % minor_seg
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(center)) @ rot_m, verts=bm.verts)
    return bm


# ---------------------------------------------------------------------------
# 1. Hover Pack 1P Arcane Control Grips (SM_FF_HoverGrip_L / SM_FF_HoverGrip_R)
# ---------------------------------------------------------------------------

def _add_hover_box_tex_chain(
    nt: bpy.types.NodeTree,
    img_path: Path,
    scale: float,
    x_pos: float,
    y_pos: float,
) -> bpy.types.Node:
    tex_coord = nt.nodes.get("FF_TexCoord") or nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.name = "FF_TexCoord"
    tex_coord.location = (-1250, 0)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (x_pos - 260, y_pos)
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    img = bpy.data.images.load(str(img_path), check_existing=True)
    img.colorspace_settings.name = "sRGB"

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (x_pos, y_pos)
    tex.image = img
    tex.projection = "BOX"
    tex.projection_blend = 0.25
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    return tex


def _build_hover_zone_material(
    name: str,
    bc_path: Path | None,
    box_scale: float,
    tint_rgba: tuple[float, float, float, float],
    metallic: float,
    rough_range: tuple[float, float],
    bump_strength: float = 0.14,
    bump_scale: float = 160.0,
    emissive: float = 0.0,
    solid_color: tuple[float, float, float, float] | None = None,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    a_metal = nt.nodes.new("ShaderNodeValue")
    a_metal.name = "FF_BakeMetallic"
    a_metal.outputs[0].default_value = metallic
    a_metal.location = (-200, -520)

    a_emit = nt.nodes.new("ShaderNodeValue")
    a_emit.name = "FF_BakeEmissive"
    a_emit.outputs[0].default_value = emissive
    a_emit.location = (-200, -640)

    if bc_path is not None:
        tex_bc = _add_hover_box_tex_chain(nt, bc_path, box_scale, -740, 260)
        vm_tint = nt.nodes.new("ShaderNodeVectorMath")
        vm_tint.operation = "MULTIPLY"
        vm_tint.inputs[1].default_value = tint_rgba[:3]
        vm_tint.location = (-360, 260)
        nt.links.new(tex_bc.outputs["Color"], vm_tint.inputs[0])
        nt.links.new(vm_tint.outputs["Vector"], bsdf.inputs["Base Color"])

        rgb2bw = nt.nodes.new("ShaderNodeRGBToBW")
        rgb2bw.location = (-440, 20)
        nt.links.new(tex_bc.outputs["Color"], rgb2bw.inputs["Color"])

        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-740, -180)
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.6
        tex_coord = nt.nodes.get("FF_TexCoord")
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        mix_h = nt.nodes.new("ShaderNodeMix")
        mix_h.data_type = "FLOAT"
        mix_h.inputs["Factor"].default_value = 0.35
        mix_h.location = (-240, -40)
        nt.links.new(rgb2bw.outputs["Val"], mix_h.inputs["A"])
        nt.links.new(noise.outputs["Fac"], mix_h.inputs["B"])

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.location = (-30, 60)
        map_r.inputs["From Min"].default_value = 0.15
        map_r.inputs["From Max"].default_value = 0.85
        map_r.inputs["To Min"].default_value = rough_range[0]
        map_r.inputs["To Max"].default_value = rough_range[1]
        nt.links.new(mix_h.outputs["Result"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-30, -180)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.0010
        nt.links.new(mix_h.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = solid_color or tint_rgba
        bsdf.inputs["Roughness"].default_value = 0.5 * (rough_range[0] + rough_range[1])

    return mat


def _build_hover_bake_zone_materials() -> dict[str, bpy.types.Material]:
    return {
        "mahogany": _build_hover_zone_material(
            "HoverZone_Mahogany",
            HOVER_PBR_SOURCES["mahogany"],
            box_scale=8.0,
            tint_rgba=(0.88, 0.78, 0.74, 1.0),
            metallic=0.0,
            rough_range=(0.48, 0.68),
            bump_strength=0.18,
            bump_scale=160.0,
        ),
        "leather": _build_hover_zone_material(
            "HoverZone_Leather",
            HOVER_PBR_SOURCES["leather"],
            box_scale=12.0,
            tint_rgba=(0.94, 0.84, 0.78, 1.0),
            metallic=0.0,
            rough_range=(0.56, 0.76),
            bump_strength=0.22,
            bump_scale=220.0,
        ),
        "brass": _build_hover_zone_material(
            "HoverZone_Brass",
            HOVER_PBR_SOURCES["brass"],
            box_scale=10.0,
            tint_rgba=(1.10, 1.02, 0.85, 1.0),
            metallic=0.94,
            rough_range=(0.24, 0.36),
            bump_strength=0.10,
            bump_scale=180.0,
        ),
        "sungold": _build_hover_zone_material(
            "HoverZone_SunGold",
            HOVER_PBR_SOURCES["sungold"],
            box_scale=10.0,
            tint_rgba=(1.06, 1.02, 0.94, 1.0),
            metallic=0.96,
            rough_range=(0.22, 0.32),
            bump_strength=0.08,
            bump_scale=180.0,
        ),
        "mithril": _build_hover_zone_material(
            "HoverZone_MithrilSteel",
            HOVER_PBR_SOURCES["mithril"],
            box_scale=10.0,
            tint_rgba=(1.08, 1.12, 1.20, 1.0),
            metallic=0.95,
            rough_range=(0.22, 0.34),
            bump_strength=0.10,
            bump_scale=180.0,
        ),
        "iron": _build_hover_zone_material(
            "HoverZone_WroughtIron",
            HOVER_PBR_SOURCES["iron"],
            box_scale=10.0,
            tint_rgba=(1.32, 1.38, 1.48, 1.0),
            metallic=0.88,
            rough_range=(0.44, 0.60),
            bump_strength=0.18,
            bump_scale=180.0,
        ),
        "cyan": _build_hover_zone_material(
            "HoverZone_ArcaneCyan",
            None,
            box_scale=1.0,
            tint_rgba=(0.12, 0.84, 1.0, 1.0),
            metallic=0.0,
            rough_range=(0.22, 0.24),
            emissive=1.0,
            solid_color=(0.12, 0.84, 1.0, 1.0),
        ),
    }


def _bm_curved_strap(
    z_start: float = -0.048,
    z_end: float = +0.048,
    ly: float = -0.011,
    x_base: float = 0.056,
    x_arch: float = 0.005,
    half_x: float = 0.0035,
    half_y: float = 0.011,
    segments: int = 6,
) -> bmesh.types.BMesh:
    """Create a curved rectangular strap arching over the back of the glove in controller_l local space."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(segments + 1):
        t = i / float(segments)
        lz = z_start + (z_end - z_start) * t
        lx = x_base + x_arch * math.sin(math.pi * t)
        rings.append([
            bm.verts.new((lx - half_x, ly - half_y, lz)),
            bm.verts.new((lx + half_x, ly - half_y, lz)),
            bm.verts.new((lx + half_x, ly + half_y, lz)),
            bm.verts.new((lx - half_x, ly + half_y, lz)),
        ])
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    for i in range(segments):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _extract_controller_l_matrix() -> Matrix:
    """Read controller_l component-space transform directly from the imported SK_1pHoverPack_01 armature."""
    for obj in bpy.data.objects:
        if obj.type == "ARMATURE" and "controller_l" in obj.data.bones:
            return obj.matrix_world @ obj.data.bones["controller_l"].matrix_local
    raise RuntimeError("Missing SK_1pHoverPack_01 armature / controller_l bone in Reference_NonExport")


def _create_hover_grip_parts_left(
    M_cl: Matrix,
    col: bpy.types.Collection,
    zone_mats: dict[str, bpy.types.Material],
) -> list[bpy.types.Object]:
    """
    Build Left Arcane Control Grip in exact controller_l bone-local space and transform by M_cl
    into SK_1pHoverPack_01 component space (+Z forward along grip, +X back of hand, +Y inward toward thumb).
    """
    def _pl(
        name: str,
        bm: bmesh.types.BMesh,
        zone_key: str,
        bevel: float = 0.0014,
        smooth: bool = True,
    ) -> bpy.types.Object:
        bmesh.ops.transform(bm, matrix=M_cl, verts=bm.verts)
        return _p(name, bm, zone_mats[zone_key], col, bevel, smooth)

    parts: list[bpy.types.Object] = [
        # 1. Carved mahogany grip core + stitched dark leather palm wrap inside cupped hand
        _pl("HG_Core", mp.bm_cylinder((0.0, -0.006, -0.003), 0.0155, 0.118, 12, "Z"), "mahogany", 0.0010),
        _pl("HG_LeatherGrip", mp.bm_cylinder((0.0, -0.006, -0.002), 0.0175, 0.092, 14, "Z"), "leather", 0.0010),
        # 2. Rear forged-iron pommel cap & brass collar ring
        _pl("HG_PommelRing", mp.bm_tube_ring((0.0, -0.006, -0.054), 0.0215, 0.0145, 0.012, 14, "Z"), "brass", 0.0),
        _pl("HG_PommelCap", mp.bm_cylinder((0.0, -0.006, -0.066), 0.0135, 0.016, 10, "Z", radius2=0.0205), "iron", 0.0010),
        _pl("HG_PommelFinial", _bm_octa_crystal((0.0, -0.006, -0.080), 0.009, 0.016), "sungold", 0.0, smooth=False),
        # 3. Forward brass neck collar & compact wrought-iron console head
        _pl("HG_NeckCollar", mp.bm_cylinder((0.0, -0.006, +0.052), 0.021, 0.022, 14, "Z", radius2=0.024), "brass", 0.0010),
        _pl("HG_ConsoleHead", mp.bm_box((0.0, -0.006, +0.068), (0.036, 0.034, 0.028)), "iron", 0.0018),
        # Brass thumb bezel + glowing cyan rune crystal centered on vanilla button_l (+0.000, +0.006, +0.072)
        _pl("HG_ThumbBezel", mp.bm_cylinder((0.000, +0.010, +0.072), 0.0115, 0.008, 12, "Y"), "sungold", 0.0008),
        _pl("HG_ThumbRune", _bm_octa_crystal((0.000, +0.015, +0.072), 0.0085, 0.009, (90.0, 0.0, 0.0)), "cyan", 0.0, smooth=False),
        # 4. Arched back-of-hand leather & brass strap clearing all fingers cleanly
        _pl("HG_StrapLugRear", mp.bm_beam((0.0, -0.006, -0.056), (0.038, -0.010, -0.056), 0.010, 0.014), "brass", 0.0010),
        _pl("HG_StrapElbowRear", mp.bm_beam((0.038, -0.010, -0.056), (0.057, -0.011, -0.048), 0.009, 0.016), "brass", 0.0010),
        _pl("HG_StrapLugFront", mp.bm_beam((0.0, -0.006, +0.056), (0.038, -0.010, +0.056), 0.010, 0.014), "brass", 0.0010),
        _pl("HG_StrapElbowFront", mp.bm_beam((0.038, -0.010, +0.056), (0.057, -0.011, +0.048), 0.009, 0.016), "brass", 0.0010),
        _pl("HG_BackStrap", _bm_curved_strap(), "leather", 0.0008),
        _pl("HG_BuckleRear", mp.bm_box((0.057, -0.011, -0.044), (0.010, 0.025, 0.011)), "brass", 0.0010),
        _pl("HG_BuckleFront", mp.bm_box((0.057, -0.011, +0.044), (0.010, 0.025, 0.011)), "brass", 0.0010),
        # 5. Forward Astrolabe Levitation Emitter along grip +Z axis
        _pl("HG_EmitterMount", mp.bm_beam((0.0, -0.006, +0.078), (0.0, -0.006, +0.092), 0.015, 0.015), "brass", 0.0012),
        _pl("HG_GyroOuter", _bm_torus_tilted((0.0, -0.006, +0.095), 0.028, 0.0040, (12.0, 0.0, 0.0), 18, 6), "sungold", 0.0),
        _pl("HG_GyroInner", _bm_torus_tilted((0.0, -0.006, +0.096), 0.019, 0.0033, (-16.0, 20.0, 0.0), 16, 5), "mithril", 0.0),
        _pl("HG_EmitterCore", _bm_octa_crystal((0.0, -0.006, +0.095), 0.011, 0.024), "cyan", 0.0, smooth=False),
    ]
    for lz_s in (-0.022, 0.0, 0.022):
        t_s = (lz_s + 0.048) / 0.096
        lx_stud = 0.056 + 0.005 * math.sin(math.pi * t_s) + 0.0035
        parts.append(_pl(f"HG_StrapStud_{lz_s:+.3f}", mp.bm_cylinder((lx_stud, -0.011, lz_s), 0.0045, 0.004, 8, "X"), "sungold", 0.0))
    for dx in (-0.028, +0.028):
        parts.append(_pl(f"HG_Node_{dx:+.3f}", _bm_octa_crystal((dx, -0.006, +0.095), 0.0050, 0.010), "cyan", 0.0, smooth=False))
    return parts


def _make_hover_bake_image(name: str, colorspace: str) -> bpy.types.Image:
    img = bpy.data.images.new(name, width=HOVER_BAKE_RES, height=HOVER_BAKE_RES, alpha=True, float_buffer=False)
    img.colorspace_settings.name = colorspace
    return img


def _set_hover_bake_targets(zone_mats: dict[str, bpy.types.Material], img: bpy.types.Image) -> None:
    for mat in zone_mats.values():
        nt = mat.node_tree
        node = nt.nodes.get("FF_BakeImageTarget")
        if node is None:
            node = nt.nodes.new("ShaderNodeTexImage")
            node.name = "FF_BakeImageTarget"
            node.location = (520, -320)
        node.image = img
        for n in nt.nodes:
            n.select = False
        node.select = True
        nt.nodes.active = node


def _wire_hover_scalar_to_emit(zone_mats: dict[str, bpy.types.Material], val_node_name: str) -> None:
    for mat in zone_mats.values():
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        emit = nt.nodes.get("FF_BakeEmitShader") or nt.nodes.new("ShaderNodeEmission")
        emit.name = "FF_BakeEmitShader"
        emit.location = (220, -480)
        val = nt.nodes.get(val_node_name)
        for lk in list(emit.inputs["Color"].links):
            nt.links.remove(lk)
        emit.inputs["Color"].default_value = (val.outputs[0].default_value,) * 3 + (1.0,)
        emit.inputs["Strength"].default_value = 1.0
        for lk in list(out.inputs["Surface"].links):
            nt.links.remove(lk)
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])


def _restore_hover_bsdf_surface(zone_mats: dict[str, bpy.types.Material]) -> None:
    for mat in zone_mats.values():
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        for lk in list(out.inputs["Surface"].links):
            nt.links.remove(lk)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _hover_img_to_u8(img: bpy.types.Image) -> np.ndarray:
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((HOVER_BAKE_RES, HOVER_BAKE_RES, 4))
    return np.clip(arr[::-1, :, :] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)


def _bake_hover_grip_textures(
    hero_obj: bpy.types.Object,
    zone_mats: dict[str, bpy.types.Material],
) -> dict[str, Path]:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.bake_type = "DIFFUSE"
    scene.render.bake.margin = HOVER_BAKE_MARGIN
    scene.render.bake.use_clear = True
    scene.render.bake.use_selected_to_active = False

    prev_hide = {o: o.hide_render for o in bpy.data.objects}
    for o in bpy.data.objects:
        o.hide_render = o != hero_obj

    bpy.ops.object.select_all(action="DESELECT")
    hero_obj.select_set(True)
    bpy.context.view_layer.objects.active = hero_obj
    hero_obj.data.uv_layers.active_index = 0
    hero_obj.data.uv_layers[0].active_render = True

    try:
        # 1. Albedo (sRGB): temporarily zero Metallic so metals keep rich albedo color
        for mat in zone_mats.values():
            bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Metallic"].default_value = 0.0
        img_bc = _make_hover_bake_image("HG_Bake_BC", "sRGB")
        _set_hover_bake_targets(zone_mats, img_bc)
        scene.cycles.samples = 16
        scene.render.bake.use_pass_direct = False
        scene.render.bake.use_pass_indirect = False
        scene.render.bake.use_pass_color = True
        bpy.ops.object.bake(type="DIFFUSE")
        for mat in zone_mats.values():
            bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Metallic"].default_value = mat.node_tree.nodes["FF_BakeMetallic"].outputs[0].default_value
        bc_arr = _hover_img_to_u8(img_bc)
        bc_rgb = bc_arr[..., :3].copy()
        bc_rgb[bc_arr[..., 3] < 128] = (46, 30, 22)
        bc_path = TEX_HOVER_DIR / "T_FF_HoverGrip_BC.png"
        Image.fromarray(bc_rgb, mode="RGB").save(bc_path)

        # 2. DirectX Tangent-Space Normal (G = -Y)
        img_n = _make_hover_bake_image("HG_Bake_N", "Non-Color")
        _set_hover_bake_targets(zone_mats, img_n)
        scene.cycles.samples = 8
        scene.render.bake.normal_space = "TANGENT"
        scene.render.bake.normal_r = "POS_X"
        scene.render.bake.normal_g = "NEG_Y"
        scene.render.bake.normal_b = "POS_Z"
        bpy.ops.object.bake(type="NORMAL")
        n_arr = _hover_img_to_u8(img_n)
        n_rgb = n_arr[..., :3].copy()
        n_rgb[n_arr[..., 3] < 128] = (128, 128, 255)
        n_path = TEX_HOVER_DIR / "T_FF_HoverGrip_N.png"
        Image.fromarray(n_rgb, mode="RGB").save(n_path)

        # 3. Ambient Occlusion (R=AO in [82,255], G=0, B=0 so paint masks stay zero)
        img_ao = _make_hover_bake_image("HG_Bake_AO", "Non-Color")
        _set_hover_bake_targets(zone_mats, img_ao)
        scene.cycles.samples = 64
        bpy.ops.object.bake(type="AO")
        ao_arr = _hover_img_to_u8(img_ao)
        ao_r = ao_arr[..., 0].astype(np.float32) / 255.0
        ao_r = np.clip(82.0 + (255.0 - 82.0) * ao_r + 0.5, 82.0, 255.0).astype(np.uint8)
        ao_r[ao_arr[..., 3] < 128] = 255
        zero_u8 = np.zeros_like(ao_r)
        ao_path = TEX_HOVER_DIR / "T_FF_HoverGrip_AOMasks.png"
        Image.fromarray(np.dstack([ao_r, zero_u8, zero_u8]), mode="RGB").save(ao_path)

        # 4. Roughness (G in Refl, clamped [56, 224])
        img_rough = _make_hover_bake_image("HG_Bake_Rough", "Non-Color")
        _set_hover_bake_targets(zone_mats, img_rough)
        scene.cycles.samples = 8
        bpy.ops.object.bake(type="ROUGHNESS")
        rough_arr = _hover_img_to_u8(img_rough)
        rough_g = np.clip(rough_arr[..., 0], 56, 224).astype(np.uint8)
        rough_g[rough_arr[..., 3] < 128] = 140

        # 5. Metallic (R in Refl) & EmissiveMask (B in Refl)
        _wire_hover_scalar_to_emit(zone_mats, "FF_BakeMetallic")
        img_metal = _make_hover_bake_image("HG_Bake_Metal", "Non-Color")
        _set_hover_bake_targets(zone_mats, img_metal)
        scene.cycles.samples = 4
        bpy.ops.object.bake(type="EMIT")
        metal_arr = _hover_img_to_u8(img_metal)
        metal_r = metal_arr[..., 0].copy()
        metal_r[metal_arr[..., 3] < 128] = 0

        _wire_hover_scalar_to_emit(zone_mats, "FF_BakeEmissive")
        img_em = _make_hover_bake_image("HG_Bake_Emit", "Non-Color")
        _set_hover_bake_targets(zone_mats, img_em)
        scene.cycles.samples = 4
        bpy.ops.object.bake(type="EMIT")
        em_arr = _hover_img_to_u8(img_em)
        em_b = np.where((em_arr[..., 3] >= 128) & (em_arr[..., 0] >= 128), np.uint8(255), np.uint8(0))
        _restore_hover_bsdf_surface(zone_mats)

        refl_path = TEX_HOVER_DIR / "T_FF_HoverGrip_Refl.png"
        Image.fromarray(np.dstack([metal_r, rough_g, em_b]), mode="RGB").save(refl_path)
    finally:
        for o, was_hidden in prev_hide.items():
            o.hide_render = was_hidden

    print(f"[OK] Baked {HOVER_BAKE_RES}x{HOVER_BAKE_RES} HoverGrip textures into {TEX_HOVER_DIR}", flush=True)
    return {"bc": bc_path, "n": n_path, "aomasks": ao_path, "refl": refl_path}


def _build_hover_baked_preview_material(tex_paths: dict[str, Path]) -> bpy.types.Material:
    """Single-slot Blender preview material matching UE5 MM_FactoryBaked_Equipment channels."""
    mat = bpy.data.materials.get("M_FF_HoverGrip_1P") or bpy.data.materials.new("M_FF_HoverGrip_1P")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (640, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-860, 0)

    def _load(p: Path, cs: str) -> bpy.types.Image:
        im = bpy.data.images.load(str(p), check_existing=False)
        im.colorspace_settings.name = cs
        return im

    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.location = (-560, 300)
    tex_bc.image = _load(tex_paths["bc"], "sRGB")
    nt.links.new(tex_coord.outputs["UV"], tex_bc.inputs["Vector"])

    tex_ao = nt.nodes.new("ShaderNodeTexImage")
    tex_ao.location = (-560, 40)
    tex_ao.image = _load(tex_paths["aomasks"], "Non-Color")
    nt.links.new(tex_coord.outputs["UV"], tex_ao.inputs["Vector"])
    sep_ao = nt.nodes.new("ShaderNodeSeparateColor")
    sep_ao.location = (-280, 40)
    nt.links.new(tex_ao.outputs["Color"], sep_ao.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.80
    mix_ao.location = (40, 240)
    nt.links.new(tex_bc.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(sep_ao.outputs["Red"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    tex_refl = nt.nodes.new("ShaderNodeTexImage")
    tex_refl.location = (-560, -220)
    tex_refl.image = _load(tex_paths["refl"], "Non-Color")
    nt.links.new(tex_coord.outputs["UV"], tex_refl.inputs["Vector"])
    sep_refl = nt.nodes.new("ShaderNodeSeparateColor")
    sep_refl.location = (-280, -220)
    nt.links.new(tex_refl.outputs["Color"], sep_refl.inputs["Color"])
    nt.links.new(sep_refl.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep_refl.outputs["Green"], bsdf.inputs["Roughness"])

    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (0.14, 0.82, 1.0, 1.0)
    if "Emission Strength" in bsdf.inputs:
        em_mul = nt.nodes.new("ShaderNodeMath")
        em_mul.operation = "MULTIPLY"
        em_mul.inputs[1].default_value = 4.0
        em_mul.location = (40, -140)
        nt.links.new(sep_refl.outputs["Blue"], em_mul.inputs[0])
        nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.location = (-560, -480)
    tex_n.image = _load(tex_paths["n"], "Non-Color")
    nt.links.new(tex_coord.outputs["UV"], tex_n.inputs["Vector"])
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-300, -480)
    nt.links.new(tex_n.outputs["Color"], sep_n.inputs["Color"])
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.inputs[0].default_value = 1.0
    inv_g.location = (-120, -500)
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (60, -480)
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    norm_map = nt.nodes.new("ShaderNodeNormalMap")
    norm_map.location = (180, -340)
    nt.links.new(comb_n.outputs["Color"], norm_map.inputs["Color"])
    nt.links.new(norm_map.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _set_hover_studio_rig(cam_loc: Vector, target: Vector, lights: list[tuple[str, Vector, float, float]]) -> None:
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 48.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in lights:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)


def build_hover_grips() -> None:
    # 1. Build Left Grip in exact SK_1pHoverPack_01 controller_l space, unwrap UV0/UV1, and Cycles-bake atlas
    col, mats = _setup_scene(REF_HOVER_1P)
    M_cl = _extract_controller_l_matrix()
    zone_mats = _build_hover_bake_zone_materials()
    parts_l = _create_hover_grip_parts_left(M_cl, col, zone_mats)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts_l:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts_l[0]
    bpy.ops.object.join()

    hero_l = bpy.context.active_object
    hero_l.name = "SM_FF_HoverGrip_L"
    hero_l.data.name = "SM_FF_HoverGrip_L"
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    while len(hero_l.data.uv_layers) < 2:
        hero_l.data.uv_layers.new(name="Lightmap")
    hero_l.data.uv_layers[0].name = "UVMap"
    hero_l.data.uv_layers[1].name = "Lightmap"

    bpy.ops.object.mode_set(mode="EDIT")
    hero_l.data.uv_layers.active_index = 0
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.015, scale_to_bounds=True)
    hero_l.data.uv_layers.active_index = 1
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero_l.data.uv_layers.active_index = 0
    hero_l.data.uv_layers[0].active_render = True

    mp.apply_weighted_normals(hero_l)
    tex_paths = _bake_hover_grip_textures(hero_l, zone_mats)

    # Collapse multi-slot bake materials onto single baked preview material slot M_FF_HoverGrip_1P
    preview_mat = _build_hover_baked_preview_material(tex_paths)
    hero_l.data.materials.clear()
    hero_l.data.materials.append(preview_mat)
    for poly in hero_l.data.polygons:
        poly.material_index = 0

    bpy.context.view_layer.update()
    pts_l = [hero_l.matrix_world @ Vector(c) for c in hero_l.bound_box]
    mn_l = [min(p[i] for p in pts_l) for i in range(3)]
    mx_l = [max(p[i] for p in pts_l) for i in range(3)]
    tris_l = sum(len(p.vertices) - 2 for p in hero_l.data.polygons)
    print(f"[SM_FF_HoverGrip_L] bounds: X=[{mn_l[0]:.3f},{mx_l[0]:.3f}] Y=[{mn_l[1]:.3f},{mx_l[1]:.3f}] Z=[{mn_l[2]:.3f},{mx_l[2]:.3f}] tris={tris_l}", flush=True)
    if mn_l[0] < 0.60 or mx_l[0] > 0.77 or mn_l[1] < -0.26 or mx_l[1] > -0.02 or mn_l[2] < 1.09 or mx_l[2] > 1.24:
        raise RuntimeError(f"SM_FF_HoverGrip_L out of controller_l envelope: X={mn_l[0]:.3f}..{mx_l[0]:.3f} Y={mn_l[1]:.3f}..{mx_l[1]:.3f} Z={mn_l[2]:.3f}..{mx_l[2]:.3f}")
    if tris_l > 3000 or len(hero_l.data.materials) != 1:
        raise RuntimeError(f"SM_FF_HoverGrip_L invalid budget/slots: tris={tris_l}, mats={len(hero_l.data.materials)}")

    ucx_c_l = (0.5 * (mn_l[0] + mx_l[0]), 0.5 * (mn_l[1] + mx_l[1]), 0.5 * (mn_l[2] + mx_l[2]))
    ucx_s_l = (max(mx_l[0] - mn_l[0], 0.05), max(mx_l[1] - mn_l[1], 0.05), max(mx_l[2] - mn_l[2], 0.05))
    ucx_l = mp.create_part("UCX_SM_FF_HoverGrip_L_01", mp.bm_box(ucx_c_l, ucx_s_l), mats["M_FF_WroughtIron"], col, bevel_width=0.0, smooth=False)
    ucx_l.display_type = "WIRE"
    ucx_l.hide_render = True

    cam_loc_l = Vector((0.40, -0.44, 1.32))
    target_l = Vector((0.67, -0.14, 1.16))
    _set_hover_studio_rig(cam_loc_l, target_l, GRIP_LIGHTS)
    blend_l = BLEND_T7_DIR / "SM_FF_HoverGrip_L.blend"
    fbx_l = EQUIP_T7_DIR / "SM_FF_HoverGrip_L.fbx"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_l))
    toolkit.cmd_validate_export(blend_l, fbx_l)
    mp.render_qa_sheet(blend_l, QA_T7_DIR / "QA_SM_FF_HoverGrips.png", cam_loc_l, target_l, cam_lens=48.0)

    # 2. Create SM_FF_HoverGrip_R as exact X-mirror (x -> -x) of finalized SM_FF_HoverGrip_L preserving UV0/UV1
    bpy.ops.wm.open_mainfile(filepath=str(blend_l))
    export_col = bpy.data.collections.get("Export_Model")
    old_ucx = bpy.data.objects.get("UCX_SM_FF_HoverGrip_L_01")
    if old_ucx is not None:
        bpy.data.objects.remove(old_ucx, do_unlink=True)

    hero_r = bpy.data.objects["SM_FF_HoverGrip_L"]
    hero_r.name = "SM_FF_HoverGrip_R"
    hero_r.data.name = "SM_FF_HoverGrip_R"
    bpy.ops.object.select_all(action="DESELECT")
    hero_r.select_set(True)
    bpy.context.view_layer.objects.active = hero_r
    if hero_r.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()

    bm_r = bmesh.new()
    bm_r.from_mesh(hero_r.data)
    for v in bm_r.verts:
        v.co.x = -v.co.x
    bmesh.ops.reverse_faces(bm_r, faces=bm_r.faces)
    bm_r.to_mesh(hero_r.data)
    bm_r.free()
    hero_r.data.update()
    mp.apply_weighted_normals(hero_r)

    bpy.context.view_layer.update()
    pts_r = [hero_r.matrix_world @ Vector(c) for c in hero_r.bound_box]
    mn_r = [min(p[i] for p in pts_r) for i in range(3)]
    mx_r = [max(p[i] for p in pts_r) for i in range(3)]
    tris_r = sum(len(p.vertices) - 2 for p in hero_r.data.polygons)
    print(f"[SM_FF_HoverGrip_R] bounds: X=[{mn_r[0]:.3f},{mx_r[0]:.3f}] Y=[{mn_r[1]:.3f},{mx_r[1]:.3f}] Z=[{mn_r[2]:.3f},{mx_r[2]:.3f}] tris={tris_r}", flush=True)
    if mn_r[0] < -0.77 or mx_r[0] > -0.60 or mn_r[1] < -0.26 or mx_r[1] > -0.02 or mn_r[2] < 1.09 or mx_r[2] > 1.24:
        raise RuntimeError(f"SM_FF_HoverGrip_R out of controller_r envelope: X={mn_r[0]:.3f}..{mx_r[0]:.3f} Y={mn_r[1]:.3f}..{mx_r[1]:.3f} Z={mn_r[2]:.3f}..{mx_r[2]:.3f}")
    if tris_r > 3000 or len(hero_r.data.materials) != 1:
        raise RuntimeError(f"SM_FF_HoverGrip_R invalid budget/slots: tris={tris_r}, mats={len(hero_r.data.materials)}")

    ucx_c_r = (0.5 * (mn_r[0] + mx_r[0]), 0.5 * (mn_r[1] + mx_r[1]), 0.5 * (mn_r[2] + mx_r[2]))
    ucx_s_r = (max(mx_r[0] - mn_r[0], 0.05), max(mx_r[1] - mn_r[1], 0.05), max(mx_r[2] - mn_r[2], 0.05))
    iron_r = bpy.data.materials.get("M_FF_WroughtIron") or hero_r.data.materials[0]
    ucx_r = mp.create_part("UCX_SM_FF_HoverGrip_R_01", mp.bm_box(ucx_c_r, ucx_s_r), iron_r, export_col, bevel_width=0.0, smooth=False)
    ucx_r.display_type = "WIRE"
    ucx_r.hide_render = True

    lights_r = [(n, Vector((-loc.x, loc.y, loc.z)), e, s_sz) for n, loc, e, s_sz in GRIP_LIGHTS]
    _set_hover_studio_rig(Vector((-0.40, -0.44, 1.32)), Vector((-0.67, -0.14, 1.16)), lights_r)
    blend_r = BLEND_T7_DIR / "SM_FF_HoverGrip_R.blend"
    fbx_r = EQUIP_T7_DIR / "SM_FF_HoverGrip_R.fbx"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_r))
    toolkit.cmd_validate_export(blend_r, fbx_r)


# ---------------------------------------------------------------------------
# 2. Steam-Driven Timber Saw (SM_FF_SteamTimberSaw & SM_FF_SteamTimberSaw_Item)
# ---------------------------------------------------------------------------

def _create_steam_timber_saw_parts(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    """
    Build Steampunk Boiler-Powered Timber Saw in exact SK_Chainsaw_01 component space:
      RightHandle = (0.0, 0.0, 0.0)
      Body_r/l    = X[-0.17..+0.12], Y[-0.49..-0.12], Z[-0.12..+0.10]
      LeftHandle  = X[-0.00..+0.23], Y[-0.41..-0.21], Z[+0.09..+0.20] (center +0.126,-0.237,+0.174)
      Saw Blade   = X[-0.105..-0.058], Y[-1.53..-0.48], Z[-0.12..+0.055]
    """
    mahog = mats["M_FF_Mahogany"]
    oak = mats["M_FF_WarmOak"]
    leather = mats["M_FF_Leather"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_PatinaCopper"]
    brass = mats["M_FF_Brass"]
    gold = mats["M_FF_SunGold"]
    steel = mats["M_FF_MithrilSteel"]
    ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = []

    # 1. Rear Trigger Grip & Stock at RightHandle=(0,0,0)
    parts.append(_p("TS_RearStockBase", mp.bm_box((-0.025, -0.055, -0.065), (0.095, 0.255, 0.075)), mahog, col, 0.004))
    parts.append(_p("TS_RearGripBar", mp.bm_beam((0.0, 0.065, -0.015), (0.0, -0.105, -0.005), 0.036, 0.044), leather, col, 0.003))
    parts.append(_p("TS_TopSpineBridge", mp.bm_beam((-0.015, -0.015, 0.032), (-0.045, -0.140, 0.038), 0.042, 0.030), iron, col, 0.003))
    # Forged iron lower knuckle guard loop & brass trigger
    parts.append(_p("TS_GuardPostRear", mp.bm_beam((0.0, 0.065, -0.025), (0.0, 0.048, -0.138), 0.018, 0.020), iron, col, 0.002))
    parts.append(_p("TS_GuardBottom", mp.bm_beam((0.0, 0.048, -0.138), (-0.015, -0.125, -0.128), 0.020, 0.020), iron, col, 0.002))
    parts.append(_p("TS_GuardPostFront", mp.bm_beam((-0.015, -0.125, -0.128), (-0.025, -0.135, -0.045), 0.022, 0.022), iron, col, 0.002))
    parts.append(_p("TS_BrassTrigger", mp.bm_beam((0.0, -0.055, -0.018), (0.0, -0.042, -0.062), 0.012, 0.018), brass, col, 0.0015))

    # 2. Horizontal Riveted Copper & Brass Steam Boiler Engine Body (X=-0.16..+0.11, Y=-0.48..-0.12)
    parts.append(_p("TS_ChassisPlate", mp.bm_box((-0.030, -0.305, -0.048), (0.240, 0.355, 0.095)), iron, col, 0.005))
    parts.append(_p("TS_BoilerDrum", mp.bm_cylinder((-0.025, -0.305, 0.002), 0.092, 0.320, 14, "Y"), copper, col, 0.003))
    parts.append(_p("TS_BoilerCapF", mp.bm_cylinder((-0.025, -0.468, 0.002), 0.095, 0.028, 14, "Y", radius2=0.072), brass, col, 0.002))
    parts.append(_p("TS_BoilerCapB", mp.bm_cylinder((-0.025, -0.142, 0.002), 0.095, 0.028, 14, "Y", radius2=0.076), iron, col, 0.002))
    for by in (-0.395, -0.305, -0.215):
        parts.append(_p(f"TS_BoilerStrap_{by:.3f}", mp.bm_cylinder((-0.025, by, 0.002), 0.097, 0.018, 14, "Y"), brass, col, 0.001))

    # Undercut firebox grate housing with proud M_FF_EmberGlow louvers along left/right belly (proud >= 6mm!)
    parts.append(_p("TS_FireboxBelly", mp.bm_box((-0.030, -0.305, -0.088), (0.195, 0.275, 0.056)), iron, col, 0.004))
    for lx in (-0.132, 0.072):
        for ly in (-0.37, -0.30, -0.23):
            parts.append(_p(f"TS_EmberSlot_{lx:.2f}_{ly:.2f}", mp.bm_box((lx, ly, -0.086), (0.014, 0.044, 0.028)), ember, col, 0.0, smooth=False))
    parts.append(_p("TS_SightEmberCore", mp.bm_cylinder((-0.025, -0.132, 0.002), 0.032, 0.016, 10, "Y"), ember, col, 0.0, smooth=False))
    parts.append(_p("TS_SightBezel", mp.bm_tube_ring((-0.025, -0.128, 0.002), 0.040, 0.026, 0.014, 12, "Y"), gold, col, 0.0))

    # Left engine side (+X): Brass flywheel housing & twin angled steam chimney stacks + pressure gauge
    parts.append(_p("TS_SideCheekL", mp.bm_box((0.088, -0.305, -0.010), (0.038, 0.240, 0.145)), oak, col, 0.004))
    parts.append(_p("TS_PressureGaugeBody", mp.bm_cylinder((0.112, -0.210, 0.015), 0.034, 0.024, 12, "X"), brass, col, 0.0015))
    parts.append(_p("TS_PressureGaugeFace", mp.bm_cylinder((0.126, -0.210, 0.015), 0.024, 0.006, 12, "X"), gold, col, 0.001))
    # Twin compact copper-brass exhaust pipes venting upward-left behind LeftHandle
    for ey, tz in ((-0.395, 0.148), (-0.340, 0.135)):
        parts.append(_p(f"TS_ExhaustPipe_{ey:.3f}", mp.bm_beam((0.028, ey, 0.055), (0.055, ey + 0.015, tz), 0.024, 0.024), brass, col, 0.0015))
        parts.append(_p(f"TS_ExhaustRim_{ey:.3f}", mp.bm_cylinder((0.055, ey + 0.015, tz), 0.019, 0.016, 10, "Z"), iron, col, 0.001))

    # Right engine side (-X = X~-0.145): Heavy drive sprocket housing aligning into the saw bar at X=-0.082!
    parts.append(_p("TS_DriveHousing", mp.bm_cylinder((-0.118, -0.415, -0.022), 0.078, 0.072, 12, "X"), iron, col, 0.003))
    parts.append(_p("TS_FlywheelGear", mp.bm_spur_gear((-0.156, -0.415, -0.022), 0.068, 0.048, 0.018, 0.016, 10, "X"), brass, col, 0.0))
    parts.append(_p("TS_AxleBoss", mp.bm_cylinder((-0.165, -0.415, -0.022), 0.024, 0.022, 10, "X"), gold, col, 0.0015))

    # 3. Top LeftHandle Overhand Bail passing cleanly through LeftHandle=(+0.126, -0.237, +0.174)!
    parts.append(_p("TS_BailMountTop", mp.bm_beam((-0.078, -0.265, 0.080), (-0.012, -0.250, 0.168), 0.026, 0.026), iron, col, 0.002))
    parts.append(_p("TS_BailTopBar", mp.bm_beam((-0.012, -0.250, 0.168), (0.145, -0.237, 0.174), 0.032, 0.032), leather, col, 0.003))
    parts.append(_p("TS_BailCollarL", mp.bm_cylinder((0.145, -0.237, 0.174), 0.022, 0.024, 10, "Z"), brass, col, 0.0015))
    parts.append(_p("TS_BailSideLeg", mp.bm_beam((0.145, -0.237, 0.174), (0.105, -0.345, -0.025), 0.024, 0.024), iron, col, 0.002))

    # 4. Forward Forged Bucking Dogs & Long Mithril-Steel Guide Bar (X = -0.082, Y = -0.48..-1.51)
    bx = -0.082
    bz = -0.028
    # Heavy bucking spikes biting into tree trunks
    for sz in (-0.082, -0.048, -0.012, 0.024):
        parts.append(_p(f"TS_BuckDog_{sz:.3f}", mp.bm_beam((bx, -0.475, sz), (bx, -0.535, sz + 0.008), 0.014, 0.016), iron, col, 0.0015))

    # Central steel guide bar slab (with full-length milled fuller rib + brass sprocket nose pulley)
    parts.append(_p("TS_GuideBar", mp.bm_box((bx, -0.975, bz), (0.016, 1.00, 0.118)), steel, col, 0.002))
    parts.append(_p("TS_BarFullerRib", mp.bm_box((bx, -0.955, bz), (0.022, 0.88, 0.038)), brass, col, 0.0015))
    parts.append(_p("TS_BarClampPlate", mp.bm_box((bx, -0.545, bz), (0.028, 0.145, 0.128)), iron, col, 0.002))
    parts.append(_p("TS_NoseWheel", mp.bm_cylinder((bx, -1.475, bz), 0.059, 0.020, 14, "X"), steel, col, 0.0015))
    parts.append(_p("TS_NoseRivet", mp.bm_cylinder((bx, -1.475, bz), 0.024, 0.026, 10, "X"), brass, col, 0.001))

    # Sharp Toothed Chain Links along top (Z=+0.036), bottom (Z=-0.092), and rounded nose (-1.535)
    n_teeth = 13
    for i in range(n_teeth):
        ty = -0.525 - i * 0.076
        parts.append(_p(f"TS_ToothTop_{i:02d}", mp.bm_beam((bx, ty + 0.012, bz + 0.060), (bx, ty - 0.018, bz + 0.088), 0.014, 0.018), steel, col, 0.0, smooth=False))
        parts.append(_p(f"TS_ToothBot_{i:02d}", mp.bm_beam((bx, ty - 0.012, bz - 0.060), (bx, ty + 0.018, bz - 0.088), 0.014, 0.018), steel, col, 0.0, smooth=False))
    # Nose tip radial saw teeth around Y=-1.475 semicircle
    for deg in (-60.0, -25.0, 10.0, 45.0):
        rad = math.radians(deg)
        p0 = (bx, -1.475 - 0.056 * math.cos(rad), bz + 0.056 * math.sin(rad))
        p1 = (bx, -1.475 - 0.084 * math.cos(rad + 0.15), bz + 0.084 * math.sin(rad + 0.15))
        parts.append(_p(f"TS_ToothNose_{deg:.0f}", mp.bm_beam(p0, p1, 0.014, 0.016), steel, col, 0.0, smooth=False))

    return parts


def build_steam_timber_saw() -> None:
    # 1. Held/1P/3P Equipment Mesh (RightHandle component space — NEVER grounded!)
    col, mats = _setup_scene(REF_CHAINSAW)
    parts = _create_steam_timber_saw_parts(col, mats)
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    print(f"[SM_FF_SteamTimberSaw] component bounds: X=[{mn[0]:.3f},{mx[0]:.3f}] Y=[{mn[1]:.3f},{mx[1]:.3f}] Z=[{mn[2]:.3f},{mx[2]:.3f}]", flush=True)
    if mx[1] < 0.02 or mn[1] > -1.35:
        raise RuntimeError(f"SM_FF_SteamTimberSaw Y alignment mismatch: Y=[{mn[1]:.3f},{mx[1]:.3f}]")

    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in parts)
    if tris > 4500:
        raise RuntimeError(f"SM_FF_SteamTimberSaw tris {tris} exceeds 4500 budget!")

    ucx_boxes = [
        ("UCX_SM_FF_SteamTimberSaw_01", (-0.02, -0.24, 0.01), (0.32, 0.56, 0.34)),
        ("UCX_SM_FF_SteamTimberSaw_02", (-0.08, -1.00, -0.03), (0.08, 1.06, 0.18)),
    ]
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SteamTimberSaw",
        parts=parts,
        ucx_boxes=ucx_boxes,
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((1.32, -1.55, 0.42)),
        target=Vector((-0.02, -0.72, -0.02)),
        lights=SAW_LIGHTS,
        blend_out=BLEND_T3_DIR / "SM_FF_SteamTimberSaw.blend",
        fbx_out=EQUIP_T3_DIR / "SM_FF_SteamTimberSaw.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=50.0,
        texels_per_meter=2.0,
        qa_out=QA_T3_DIR / "QA_SM_FF_SteamTimberSaw.png",
    )

    # 2. Grounded Conveyor / Pickup Item Mesh + Auto-Framed Diagonal Icons
    col, mats = _setup_scene(None)
    item_parts = _create_steam_timber_saw_parts(col, mats)
    # Rotate flat slightly diagonally & ground Z=0 for crisp belt silhouette & icon readability
    bpy.ops.object.select_all(action="DESELECT")
    for obj in item_parts:
        obj.rotation_euler = Euler((0.0, math.radians(-8.0), math.radians(-42.0)), "XYZ")
        obj.select_set(True)
    bpy.context.view_layer.objects.active = item_parts[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    mp.center_xy_and_ground_z0(item_parts)

    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for obj in item_parts for c in obj.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    ucx_c = (0.5 * (mn[0] + mx[0]), 0.5 * (mn[1] + mx[1]), 0.5 * (mn[2] + mx[2]))
    ucx_s = (max(mx[0] - mn[0], 0.12), max(mx[1] - mn[1], 0.12), max(mx[2] - mn[2], 0.10))

    item_blend = BLEND_T3_DIR / "SM_FF_SteamTimberSaw_Item.blend"
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_SteamTimberSaw_Item",
        parts=item_parts,
        ucx_boxes=[("UCX_SM_FF_SteamTimberSaw_Item_01", ucx_c, ucx_s)],
        export_col=col,
        mat_ucx=mats["M_FF_WroughtIron"],
        cam_loc=Vector((1.08, -1.22, 0.86)),
        target=Vector((0.0, 0.0, 0.14)),
        lights=SAW_LIGHTS,
        blend_out=item_blend,
        fbx_out=ITEM_T3_DIR / "SM_FF_SteamTimberSaw_Item.fbx",
        icon_256=None,
        icon_512=None,
        cam_lens=48.0,
        texels_per_meter=2.0,
        qa_out=None,
    )

    # Render crisp 3/4 diagonal studio icon matching other FantisFactory tools
    bpy.ops.wm.open_mainfile(filepath=str(item_blend))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = Vector((1.35, -1.10, 0.72))
        cam.data.lens = 50.0
        toolkit._point_at(cam, Vector((0.0, 0.0, 0.05)))
        roll_mat = cam.matrix_world.to_3x3() @ Euler((0.0, 0.0, math.radians(-22.0)), "XYZ").to_matrix()
        cam.rotation_euler = roll_mat.to_euler()
    bpy.ops.wm.save_as_mainfile(filepath=str(item_blend))
    toolkit.cmd_render_icon(
        item_blend,
        ICON_T3_DIR / "T_Icon_SteamTimberSaw_256.png",
        ICON_T3_DIR / "T_Icon_SteamTimberSaw_512.png",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Phase 2 equipment (HoverGrips & SteamTimberSaw)")
    parser.add_argument("--only-hovergrips", action="store_true")
    parser.add_argument("--only-timbersaw", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)

    run_all = not (args.only_hovergrips or args.only_timbersaw)
    if run_all or args.only_hovergrips:
        build_hover_grips()
    if run_all or args.only_timbersaw:
        build_steam_timber_saw()
    print("[PHASE 2 EQUIPMENT COMPLETE]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
