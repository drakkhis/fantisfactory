#!/usr/bin/env python3
"""
Procedural AAA Fantasy Generator for Satisfactory Doors, Doorways, All 9 Window Variants & Icons.

Generates:
  1. SM_FF_InsetDoorway_01          (replaces SM_InsetDoorway_01; open-passage UCX & deep slide pockets)
  2. SM_FF_Door_Basic_01            (replaces SM_Door_Basic_01; MM_VtxAnim_Door LINEAR vertex colors + 1024px baked PBR textures)
  3. SM_FF_InsetWindow_01..04       (replaces SM_InsetWindow_8x4_01..04 across Timber, Stone, Steel walls)
  4. SM_FF_WindowFrame_Angled       (replaces SM_Wall_Window_8x4_05)
  5. SM_FF_WindowFrame_Honeycomb    (replaces SM_Wall_Window_8x4_06)
  6. SM_FF_WindowFrame_Triple       (replaces SM_Wall_Window_8x4_07)
  7. SM_FF_WindowFrame_Full         (replaces SM_Wall_Window_Thin_8x4_02 via Build_Wall_Window_Thin_8x4_01)
  8. SM_FF_WindowFrame_Hex          (replaces SM_Wall_Window_Thin_8x4_01 via Build_Wall_Window_Thin_8x4_02)
  9. 23 icon pairs (_256 & _512): 6 Door Wall icons + 12 Inset Window icons + 5 Frame Window icons
  10. Multi-angle QA_*.png contact sheets for visual inspection prior to UE5 import.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_doors_windows.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
if str(MODELS_DIR) not in sys.path:
    sys.path.insert(0, str(MODELS_DIR))
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
import shop_common as sc  # noqa: E402

WAVE = "doors_windows"
DOOR_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "fantasy_door"


# ---------------------------------------------------------------------------
# Shared geometry helpers (symmetric X=0 architectural moldings & arches)
# ---------------------------------------------------------------------------

def _add_chamfered_arch_rib(
    parts: list[bpy.types.Object],
    prefix: str,
    y0: float,
    z0: float,
    y_apex: float,
    z_apex: float,
    y1: float,
    z1: float,
    width_x: float,
    thick: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    segs_per_half: int = 4,
    curve_lift: float = 0.24,
) -> None:
    """Build a pointed Gothic arch curve from (y0,z0) -> (y_apex,z_apex) -> (y1,z1) using continuous beveled beams."""
    def _sample_half(ya: float, za: float, yb: float, zb: float) -> list[tuple[float, float, float]]:
        pts: list[tuple[float, float, float]] = []
        ym = 0.5 * (ya + yb)
        zm = 0.5 * (za + zb) + curve_lift
        for i in range(segs_per_half + 1):
            t = i / float(segs_per_half)
            u = 1.0 - t
            py = u * u * ya + 2.0 * u * t * ym + t * t * yb
            pz = u * u * za + 2.0 * u * t * zm + t * t * zb
            pts.append((0.0, py, pz))
        return pts

    left_pts = _sample_half(y0, z0, y_apex, z_apex)
    right_pts = _sample_half(y_apex, z_apex, y1, z1)
    for half_tag, pts in (("L", left_pts), ("R", right_pts)):
        for i in range(len(pts) - 1):
            parts.append(sc.part(f"{prefix}_{half_tag}{i}", mp.bm_beam(pts[i], pts[i + 1], width_x, thick), mat, col, bevel=0.005))


def _add_hex_cell(
    parts: list[bpy.types.Object],
    prefix: str,
    cy: float,
    cz: float,
    rx: float,
    rz: float,
    width_x: float,
    bar_w: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Create a 6-sided flat-top hexagon ring centered at (0, cy, cz) via clean beveled beams."""
    corners = []
    for k in range(6):
        ang = math.radians(60.0 * k)
        corners.append((0.0, cy + rx * math.cos(ang), cz + rz * math.sin(ang)))
    for k in range(6):
        parts.append(
            sc.part(
                f"{prefix}_Side{k}",
                mp.bm_beam(corners[k], corners[(k + 1) % 6], width_x, bar_w),
                mat,
                col,
                bevel=0.005,
            )
        )


def _add_inset_outer_frame(
    parts: list[bpy.types.Object],
    prefix: str,
    mat_stone: bpy.types.Material,
    mat_iron: bpy.types.Material,
    mat_brass: bpy.types.Material,
    col: bpy.types.Collection,
    *,
    y_half: float = 3.90,
    z_bot: float = 0.22,
    z_top: float = 3.84,
    depth_x: float = 0.56,
    jamb_w: float = 0.16,
    sill_h: float = 0.14,
    head_h: float = 0.14,
) -> None:
    """Create symmetric X=0 fantasy stone-and-iron perimeter casing for wall-inset windows."""
    zc = 0.5 * (z_bot + z_top)
    zh = z_top - z_bot - sill_h - head_h + 0.02
    # Dressed stone projecting sill & sculpted lintel cornice
    parts.append(sc.part(f"{prefix}_Sill", mp.bm_box((0.0, 0.0, z_bot + sill_h * 0.5), (depth_x + 0.08, y_half * 2.0 + 0.04, sill_h)), mat_stone, col, 0.012))
    parts.append(sc.part(f"{prefix}_Lintel", mp.bm_box((0.0, 0.0, z_top - head_h * 0.5), (depth_x + 0.06, y_half * 2.0 + 0.02, head_h)), mat_stone, col, 0.012))
    # Iron sill/head drip aprons proud by 2 cm for crisp layered shadow lines
    parts.append(sc.part(f"{prefix}_SillIron", mp.bm_box((0.0, 0.0, z_bot + sill_h + 0.02), (depth_x - 0.04, y_half * 2.0 - 0.18, 0.045)), mat_iron, col, 0.006))
    parts.append(sc.part(f"{prefix}_HeadIron", mp.bm_box((0.0, 0.0, z_top - head_h - 0.02), (depth_x - 0.04, y_half * 2.0 - 0.18, 0.045)), mat_iron, col, 0.006))
    for sy in (-1.0, 1.0):
        jy = sy * (y_half - jamb_w * 0.5)
        parts.append(sc.part(f"{prefix}_Jamb_{sy:+.0f}", mp.bm_box((0.0, jy, zc), (depth_x, jamb_w, zh)), mat_stone, col, 0.01))
        parts.append(sc.part(f"{prefix}_JambTrim_{sy:+.0f}", mp.bm_box((0.0, jy - sy * (jamb_w * 0.36), zc), (depth_x - 0.14, 0.06, zh - 0.04)), mat_iron, col, 0.006))
        for bz in (z_bot + sill_h + 0.14, z_top - head_h - 0.14):
            parts.append(sc.part(f"{prefix}_CornerGusset_{sy:+.0f}_{bz:.2f}", mp.bm_box((0.0, jy - sy * 0.06, bz), (depth_x + 0.01, 0.12, 0.10)), mat_brass, col, 0.005))


def _add_standalone_perimeter_frame(
    parts: list[bpy.types.Object],
    prefix: str,
    mat_iron: bpy.types.Material,
    mat_copper: bpy.types.Material,
    mat_brass: bpy.types.Material,
    col: bpy.types.Collection,
    *,
    depth_x: float = 0.46,
    frame_w: float = 0.16,
    dado_h: float = 0.18,
) -> None:
    """Create symmetric 8m x 4m full-width perimeter glazing frame in iron + patina copper + brass corner plates."""
    # Bottom plinth / curb (Z = 0.00..dado_h)
    parts.append(sc.part(f"{prefix}_Plinth", mp.bm_box((0.0, 0.0, dado_h * 0.5), (depth_x + 0.04, 7.98, dado_h)), mat_iron, col, 0.010))
    parts.append(sc.part(f"{prefix}_PlinthTrim", mp.bm_box((0.0, 0.0, dado_h + 0.025), (depth_x - 0.06, 7.74, 0.05)), mat_copper, col, 0.006))
    # Top cornice beam (Z = 4.00 - frame_w .. 4.00)
    parts.append(sc.part(f"{prefix}_TopBeam", mp.bm_box((0.0, 0.0, 4.00 - frame_w * 0.5), (depth_x + 0.04, 7.98, frame_w)), mat_iron, col, 0.010))
    parts.append(sc.part(f"{prefix}_TopTrim", mp.bm_box((0.0, 0.0, 4.00 - frame_w - 0.025), (depth_x - 0.06, 7.74, 0.05)), mat_copper, col, 0.006))
    # Vertical side stiles (Y = ±(4.00 - frame_w*0.5))
    stile_h = 4.00 - dado_h - frame_w + 0.02
    stile_zc = 0.5 * (dado_h + 4.00 - frame_w)
    for sy in (-1.0, 1.0):
        py = sy * (4.00 - frame_w * 0.5)
        parts.append(sc.part(f"{prefix}_Stile_{sy:+.0f}", mp.bm_box((0.0, py, stile_zc), (depth_x + 0.02, frame_w, stile_h)), mat_iron, col, 0.010))
        parts.append(sc.part(f"{prefix}_StileInlay_{sy:+.0f}", mp.bm_box((0.0, py - sy * frame_w * 0.44, stile_zc), (depth_x - 0.12, 0.05, stile_h - 0.10)), mat_copper, col, 0.006))
        for cz in (dado_h + 0.06, 4.00 - frame_w - 0.06):
            parts.append(sc.part(f"{prefix}_BrassCorner_{sy:+.0f}_{cz:.2f}", mp.bm_box((0.0, py - sy * 0.04, cz), (depth_x + 0.06, 0.22, 0.18)), mat_brass, col, 0.006))


# ---------------------------------------------------------------------------
# 1. Fantasy Doorway Surround (SM_FF_InsetDoorway_01)
# ---------------------------------------------------------------------------

def _build_inset_doorway(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_InsetDoorway_01 (SM_InsetDoorway_01): symmetric X=0 carved stone & iron portal with 15cm door pocket slot."""
    stone = mats["M_FF_DressedStone"]
    basalt = mats["M_FF_DarkBasalt"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    # Ground threshold sill (Z = 0.00..0.096, sits just beneath door base at Z=0.10)
    parts.append(sc.part("DW_ThresholdStone", mp.bm_box((0.0, 0.0, 0.048), (0.58, 2.50, 0.096)), basalt, col, 0.010))
    for sx in (-0.265, 0.265):
        parts.append(sc.part(f"DW_ThresholdStrip_{sx:+.2f}", mp.bm_box((sx, 0.0, 0.048), (0.05, 2.18, 0.088)), iron, col, 0.005))

    # Jamb pilasters split strictly outside |X| >= 0.078 -> leaves open 15.6 cm central pocket slot for sliding leaves!
    for sy in (-1.0, 1.0):
        for sx_sgn in (-1.0, 1.0):
            # Side outer wall face casing covering Y in [1.005, 1.265] (wraps 5.5cm over wall cutout Y=1.21)
            jx = sx_sgn * 0.188
            jy = sy * 1.138
            parts.append(sc.part(f"DW_JambPlinth_{sy:+.0f}_{sx_sgn:+.0f}", mp.bm_box((jx, jy, 0.23), (0.242, 0.30, 0.29)), basalt, col, 0.010))
            parts.append(sc.part(f"DW_JambShaft_{sy:+.0f}_{sx_sgn:+.0f}", mp.bm_box((jx, jy, 1.46), (0.214, 0.255, 2.18)), stone, col, 0.010))
            # Proud inner chamfered iron reveal framing door edge cleanly without entering X in [-0.075, +0.075]
            parts.append(sc.part(f"DW_JambIronReveal_{sy:+.0f}_{sx_sgn:+.0f}", mp.bm_box((sx_sgn * 0.194, sy * 1.018, 1.45), (0.228, 0.044, 2.16)), iron, col, 0.006))
            parts.append(sc.part(f"DW_JambCapital_{sy:+.0f}_{sx_sgn:+.0f}", mp.bm_box((jx, jy, 2.55), (0.248, 0.31, 0.12)), basalt, col, 0.008))
            for bz in (0.62, 1.54, 2.24):
                parts.append(sc.part(f"DW_JambStrap_{sy:+.0f}_{sx_sgn:+.0f}_{bz:.2f}", mp.bm_box((sx_sgn * 0.198, jy, bz), (0.238, 0.278, 0.065)), iron, col, 0.005))
                parts.append(sc.part(f"DW_JambRivet_{sy:+.0f}_{sx_sgn:+.0f}_{bz:.2f}", mp.bm_cylinder((sx_sgn * 0.320, jy, bz), 0.018, 0.016, 6, "X", radius2=0.013), brass, col, 0.0))

        # Recessed stone backstop closing outer pocket wall cleanly behind wall cutout (no coplanar outer face)
        parts.append(sc.part(f"DW_BackStop_{sy:+.0f}", mp.bm_box((0.0, sy * 1.195, 1.45), (0.54, 0.10, 2.66)), stone, col, 0.008))

    # Solid overhead lintel strictly above door top (Z >= 2.605; door top is 10cm + 2.48m = 2.58m!)
    parts.append(sc.part("DW_LintelMain", mp.bm_box((0.0, 0.0, 2.740), (0.60, 2.56, 0.25)), basalt, col, 0.012))
    parts.append(sc.part("DW_LintelCrown", mp.bm_box((0.0, 0.0, 2.875), (0.66, 2.68, 0.085)), stone, col, 0.010))
    # Front/back projecting lintel fascia apron dropping to Z=2.50 ONLY outside |X| >= 0.078 so door glides free behind it
    for sx_sgn in (-1.0, 1.0):
        lx = sx_sgn * 0.194
        parts.append(sc.part(f"DW_LintelApron_{sx_sgn:+.0f}", mp.bm_box((lx, 0.0, 2.585), (0.228, 2.10, 0.14)), stone, col, 0.008))
        parts.append(sc.part(f"DW_LintelKeystone_{sx_sgn:+.0f}", mp.bm_box((sx_sgn * 0.210, 0.0, 2.70), (0.242, 0.28, 0.37)), basalt, col, 0.010))
        parts.append(sc.part(f"DW_KeystonePlaque_{sx_sgn:+.0f}", mp.bm_box((sx_sgn * 0.335, 0.0, 2.70), (0.025, 0.14, 0.20)), brass, col, 0.004))
        # Forged iron arch-shoulder corner corbels strictly outside |X| >= 0.078
        for sy in (-1.0, 1.0):
            parts.append(
                sc.part(
                    f"DW_ShoulderBrace_{sx_sgn:+.0f}_{sy:+.0f}",
                    mp.bm_beam((sx_sgn * 0.206, sy * 1.01, 2.28), (sx_sgn * 0.206, sy * 0.68, 2.54), 0.175, 0.065),
                    iron,
                    col,
                    0.005,
                )
            )
    return parts


# ---------------------------------------------------------------------------
# 2. Animated Fantasy Double Door (SM_FF_Door_Basic_01 + 1024px Baked PBR Textures)
# ---------------------------------------------------------------------------

def _save_numpy_png_rgba(path: Path, arr_u8: np.ndarray, is_srgb: bool = False) -> None:
    """Write an (H, W, 4) uint8 image cleanly using Blender's built-in PNG writer (avoids external PIL dependency)."""
    h, w, c = arr_u8.shape
    assert c == 4
    img = bpy.data.images.new("__ff_tmp_save", width=w, height=h, alpha=True, float_buffer=False)
    try:
        # Blender pixel buffer is bottom-to-top float RGBA in [0, 1]
        img.colorspace_settings.name = "sRGB" if is_srgb else "Non-Color"
        img.pixels.foreach_set((arr_u8.astype(np.float32) / 255.0).ravel())
        img.filepath_raw = str(path)
        img.file_format = "PNG"
        img.save()
    finally:
        bpy.data.images.remove(img)


def _wire_emit_from_source(mat: bpy.types.Material, channel_mode: str) -> None:
    """Temporarily route BaseColor / Metallic / Roughness / EmissiveMask to Output Emission for noise-free Cycles baking."""
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if out is None or bsdf is None:
        return

    # Save original Surface link if not yet saved
    emit = nt.nodes.get("__ff_bake_emit")
    if emit is None:
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.name = "__ff_bake_emit"
        emit.location = (600, 300)

    if channel_mode == "restore":
        for lk in list(out.inputs["Surface"].links):
            nt.links.remove(lk)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return

    for lk in list(emit.inputs["Color"].links):
        nt.links.remove(lk)

    is_rune_mat = mat.name == "MI_FF_DoorRuneMask"
    if channel_mode == "albedo":
        if bsdf.inputs["Base Color"].links:
            src_sock = bsdf.inputs["Base Color"].links[0].from_socket
            nt.links.new(src_sock, emit.inputs["Color"])
        else:
            emit.inputs["Color"].default_value = bsdf.inputs["Base Color"].default_value
    elif channel_mode == "metallic":
        if bsdf.inputs["Metallic"].links:
            src_sock = bsdf.inputs["Metallic"].links[0].from_socket
            nt.links.new(src_sock, emit.inputs["Color"])
        else:
            v = float(bsdf.inputs["Metallic"].default_value)
            emit.inputs["Color"].default_value = (v, v, v, 1.0)
    elif channel_mode == "roughness":
        if bsdf.inputs["Roughness"].links:
            src_sock = bsdf.inputs["Roughness"].links[0].from_socket
            nt.links.new(src_sock, emit.inputs["Color"])
        else:
            v = float(bsdf.inputs["Roughness"].default_value)
            emit.inputs["Color"].default_value = (v, v, v, 1.0)
    elif channel_mode == "emissive_mask":
        v = 1.0 if is_rune_mat else 0.0
        emit.inputs["Color"].default_value = (v, v, v, 1.0)

    for lk in list(out.inputs["Surface"].links):
        nt.links.remove(lk)
    nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])


def _redirect_pbr_uv_source(mat: bpy.types.Material, uv_map_name: str) -> None:
    """Point PBR TexCoord/NormalMap nodes at an explicit world-box UV layer (`UVSrc`) while baking to `UVBake`."""
    nt = mat.node_tree
    uv_node = nt.nodes.get("__ff_uv_src")
    if uv_node is None:
        uv_node = nt.nodes.new("ShaderNodeUVMap")
        uv_node.name = "__ff_uv_src"
        uv_node.location = (-860, -180)
    uv_node.uv_map = uv_map_name

    for node in nt.nodes:
        if node.type == "TEX_IMAGE":
            for lk in list(node.inputs["Vector"].links):
                nt.links.remove(lk)
            nt.links.new(uv_node.outputs["UV"], node.inputs["Vector"])
        elif node.type == "NORMAL_MAP":
            node.uv_map = uv_map_name


def _build_fantasy_door_preview_material(
    albedo_path: Path,
    normal_dx_path: Path,
    relf_path: Path,
    param_path: Path,
) -> bpy.types.Material:
    """Create local Cycles preview shader matching UE5 /Game/FactoryGame/MasterMaterials/MM_VtxAnim_Door."""
    mat = bpy.data.materials.get("MI_FF_FantasyDoor_01") or bpy.data.materials.new("MI_FF_FantasyDoor_01")
    mat.use_nodes = True
    mat.use_fake_user = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    tex_alb = nt.nodes.new("ShaderNodeTexImage")
    tex_alb.location = (-520, 320)
    tex_alb.image = toolkit._load_image(albedo_path, "sRGB")
    nt.links.new(tc.outputs["UV"], tex_alb.inputs["Vector"])
    nt.links.new(tex_alb.outputs["Color"], bsdf.inputs["Base Color"])

    tex_relf = nt.nodes.new("ShaderNodeTexImage")
    tex_relf.location = (-520, 40)
    tex_relf.image = toolkit._load_image(relf_path, "Non-Color")
    nt.links.new(tc.outputs["UV"], tex_relf.inputs["Vector"])
    sep_relf = nt.nodes.new("ShaderNodeSeparateColor")
    sep_relf.location = (-220, 40)
    nt.links.new(tex_relf.outputs["Color"], sep_relf.inputs["Color"])
    nt.links.new(sep_relf.outputs["Red"], bsdf.inputs["Metallic"])
    nt.links.new(sep_relf.outputs["Green"], bsdf.inputs["Roughness"])

    # Warm amber rune emissive mask preview (Relf.B * AutoColour * 3.5)
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.56, 0.14, 1.0)
    if "Emission Strength" in bsdf.inputs:
        mul_em = nt.nodes.new("ShaderNodeMath")
        mul_em.operation = "MULTIPLY"
        mul_em.location = (40, -140)
        mul_em.inputs[1].default_value = 3.5
        nt.links.new(sep_relf.outputs["Blue"], mul_em.inputs[0])
        nt.links.new(mul_em.outputs["Value"], bsdf.inputs["Emission Strength"])

    # DirectX -> OpenGL green flip for Blender Cycles preview
    tex_nx = nt.nodes.new("ShaderNodeTexImage")
    tex_nx.location = (-520, -280)
    tex_nx.image = toolkit._load_image(normal_dx_path, "Non-Color")
    nt.links.new(tc.outputs["UV"], tex_nx.inputs["Vector"])
    sep_n = nt.nodes.new("ShaderNodeSeparateColor")
    sep_n.location = (-240, -280)
    nt.links.new(tex_nx.outputs["Color"], sep_n.inputs["Color"])
    inv_g = nt.nodes.new("ShaderNodeMath")
    inv_g.operation = "SUBTRACT"
    inv_g.location = (-60, -300)
    inv_g.inputs[0].default_value = 1.0
    nt.links.new(sep_n.outputs["Green"], inv_g.inputs[1])
    comb_n = nt.nodes.new("ShaderNodeCombineColor")
    comb_n.location = (100, -280)
    nt.links.new(sep_n.outputs["Red"], comb_n.inputs["Red"])
    nt.links.new(inv_g.outputs["Value"], comb_n.inputs["Green"])
    nt.links.new(sep_n.outputs["Blue"], comb_n.inputs["Blue"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (120, -140)
    nt.links.new(comb_n.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    # Keep Param loaded in file metadata for cleanliness
    toolkit._load_image(param_path, "Non-Color")
    return mat


def _build_door_leaf_parts(mats: dict[str, bpy.types.Material], col: bpy.types.Collection, rune_mat: bpy.types.Material) -> list[bpy.types.Object]:
    """Construct high-craft oak & wrought-iron pocket door leaves (Left Y<0, Right Y>0, Z in [0, 2.48])."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    brass = mats["M_FF_Brass"]
    parts: list[bpy.types.Object] = []

    for leaf_sgn in (-1.0, 1.0):
        tag = "L" if leaf_sgn < 0 else "R"
        yc = leaf_sgn * 0.5025
        # Leave strictly >= 5mm center gap at Y=0 so leaves never merge or ambiguous-classify vertex colors!
        # 3 vertical chamfered oak planks per leaf across Y in [0.085..0.905]
        plank_spans = (
            (leaf_sgn * 0.215, 0.252),
            (leaf_sgn * 0.495, 0.296),
            (leaf_sgn * 0.775, 0.252),
        )
        for pi, (py, pw) in enumerate(plank_spans):
            parts.append(sc.part(f"Door_{tag}_Plank{pi}", mp.bm_box((0.0, py, 1.24), (0.068, pw, 2.38)), oak, col, 0.004))

        # Forged wrought-iron stiles & rails framing each oak door leaf
        parts.append(sc.part(f"Door_{tag}_MeetStile", mp.bm_box((0.0, leaf_sgn * 0.048, 1.24), (0.086, 0.084, 2.48)), iron, col, 0.004))
        parts.append(sc.part(f"Door_{tag}_OuterStile", mp.bm_box((0.0, leaf_sgn * 0.942, 1.24), (0.086, 0.112, 2.48)), iron, col, 0.004))
        parts.append(sc.part(f"Door_{tag}_BotRail", mp.bm_box((0.0, yc, 0.12), (0.090, 0.990, 0.24)), iron, col, 0.005))
        parts.append(sc.part(f"Door_{tag}_MidRail", mp.bm_box((0.0, yc, 1.14), (0.090, 0.990, 0.15)), iron, col, 0.005))
        parts.append(sc.part(f"Door_{tag}_TopRail", mp.bm_box((0.0, yc, 2.39), (0.090, 0.990, 0.18)), iron, col, 0.005))

        # Diagonal forged-iron brace inside lower bay
        parts.append(
            sc.part(
                f"Door_{tag}_DiagBrace",
                mp.bm_beam((0.0, leaf_sgn * 0.89, 0.24), (0.0, leaf_sgn * 0.10, 1.07), 0.076, 0.065),
                iron,
                col,
                0.004,
            )
        )

        # Horizontal riveted wrought-iron hinge straps (3 tiers)
        for sz in (0.46, 1.46, 2.10):
            parts.append(sc.part(f"Door_{tag}_Strap_{sz:.2f}", mp.bm_box((0.0, leaf_sgn * 0.565, sz), (0.102, 0.84, 0.082)), iron, col, 0.004))
            parts.append(sc.part(f"Door_{tag}_StrapTip_{sz:.2f}", mp.bm_box((0.0, leaf_sgn * 0.135, sz), (0.100, 0.08, 0.115), (45.0, 0.0, 0.0)), iron, col, 0.003))
            for ry in (0.24, 0.52, 0.80):
                for sx_r in (-1.0, 1.0):
                    parts.append(
                        sc.part(
                            f"Door_{tag}_Rivet_{sz:.2f}_{ry:.2f}_{sx_r:+.0f}",
                            mp.bm_cylinder((sx_r * 0.052, leaf_sgn * ry, sz), 0.015, 0.012, 6, "X", radius2=0.010),
                            brass,
                            col,
                            0.0,
                        )
                    )

        # Cast brass handle escutcheons & forged grab pulls on both +X and -X faces (total |X| <= 0.062)
        parts.append(sc.part(f"Door_{tag}_HandlePlate", mp.bm_box((0.0, leaf_sgn * 0.125, 1.14), (0.104, 0.064, 0.34)), brass, col, 0.003))
        for sx_h in (-1.0, 1.0):
            parts.append(sc.part(f"Door_{tag}_PullBar_{sx_h:+.0f}", mp.bm_box((sx_h * 0.055, leaf_sgn * 0.125, 1.14), (0.014, 0.022, 0.22)), brass, col, 0.0))

        # Split gothic rune status shield centered along meeting edge (glows Amber=Auto / Ruby=Locked!)
        parts.append(sc.part(f"Door_{tag}_RuneBezel", mp.bm_box((0.0, leaf_sgn * 0.048, 1.66), (0.106, 0.072, 0.26)), brass, col, 0.003))
        parts.append(sc.part(f"Door_{tag}_RuneCore", mp.bm_box((0.0, leaf_sgn * 0.042, 1.66), (0.112, 0.044, 0.19)), rune_mat, col, 0.0))
    return parts


def _build_and_export_animated_door(bake_textures: bool = True) -> None:
    """Build SM_FF_Door_Basic_01, self-bake 1024px MM_VtxAnim_Door textures, assign linear VC slide vectors & export."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = sc.ensure_shop_materials()

    # Temporary mask material purely to drive Relf.B emissive mask on rune facets
    rune_mat = bpy.data.materials.new("MI_FF_DoorRuneMask")
    rune_mat.use_nodes = True
    nt_r = rune_mat.node_tree
    bsdf_r = next(n for n in nt_r.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf_r.inputs["Base Color"].default_value = (1.0, 0.62, 0.18, 1.0)
    bsdf_r.inputs["Metallic"].default_value = 0.05
    bsdf_r.inputs["Roughness"].default_value = 0.20

    parts = _build_door_leaf_parts(mats, col, rune_mat)
    tris = sc.count_tris(parts)
    if tris > 4500:
        raise RuntimeError(f"SM_FF_Door_Basic_01: {tris} tris exceeds budget 4500")

    # Join parts while preserving all 4 bake materials
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    hero = bpy.context.active_object
    hero.name = "SM_FF_Door_Basic_01"
    hero.data.name = "SM_FF_Door_Basic_01"
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Create world-box UVs on UVSrc, then non-overlapping packed UVs on UVBake
    mp.apply_box_uv(hero.data, texels_per_meter=0.55, strip_tag=True)
    hero.data.uv_layers[0].name = "UVSrc"
    uv_bake = hero.data.uv_layers.new(name="UVBake")
    hero.data.uv_layers.active = uv_bake
    uv_bake.active_render = True

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.012, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")

    DOOR_TEX_DIR.mkdir(parents=True, exist_ok=True)
    alb_path = DOOR_TEX_DIR / "T_FF_FantasyDoor_Albedo.png"
    nx_path = DOOR_TEX_DIR / "T_FF_FantasyDoor_NormalDX.png"
    relf_path = DOOR_TEX_DIR / "T_FF_FantasyDoor_Relf.png"
    param_path = DOOR_TEX_DIR / "T_FF_FantasyDoor_Param.png"

    if bake_textures or not all(p.exists() for p in (alb_path, nx_path, relf_path, param_path)):
        scene = bpy.context.scene
        toolkit.configure_fast_cycles_device(scene)
        scene.cycles.bake_type = "NORMAL"
        scene.render.bake.margin = 10
        scene.render.bake.use_selected_to_active = False

        bake_mats = [m for m in hero.data.materials if m is not None]
        for m in bake_mats:
            _redirect_pbr_uv_source(m, "UVSrc")

        def _bake_to_array(pass_name: str, samples: int, is_srgb: bool) -> np.ndarray:
            scene.cycles.samples = samples
            img = bpy.data.images.new("__ff_door_bake", width=1024, height=1024, alpha=True, float_buffer=False)
            img.colorspace_settings.name = "sRGB" if is_srgb else "Non-Color"
            try:
                for m in bake_mats:
                    nt = m.node_tree
                    t_node = nt.nodes.get("__ff_bake_target") or nt.nodes.new("ShaderNodeTexImage")
                    t_node.name = "__ff_bake_target"
                    t_node.image = img
                    t_node.select = True
                    nt.nodes.active = t_node

                bpy.ops.object.select_all(action="DESELECT")
                hero.select_set(True)
                bpy.context.view_layer.objects.active = hero
                if pass_name == "NORMAL":
                    bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", normal_r="POS_X", normal_g="NEG_Y", normal_b="POS_Z")
                elif pass_name == "AO":
                    bpy.ops.object.bake(type="AO")
                else:
                    bpy.ops.object.bake(type="EMIT")

                buf = np.empty(1024 * 1024 * 4, dtype=np.float32)
                img.pixels.foreach_get(buf)
                return np.clip(buf.reshape((1024, 1024, 4)) * 255.0 + 0.5, 0, 255).astype(np.uint8)
            finally:
                for m in bake_mats:
                    tn = m.node_tree.nodes.get("__ff_bake_target")
                    if tn is not None:
                        tn.image = None
                bpy.data.images.remove(img)

        # 1. Albedo
        for m in bake_mats:
            _wire_emit_from_source(m, "albedo")
        alb_u8 = _bake_to_array("EMIT", 1, True)
        alb_u8[:, :, 3] = 255
        _save_numpy_png_rgba(alb_path, alb_u8, is_srgb=True)

        # 2. NormalDX directly baked with NEG_Y
        for m in bake_mats:
            _wire_emit_from_source(m, "restore")
        nx_u8 = _bake_to_array("NORMAL", 4, False)
        nx_u8[:, :, 3] = 255
        _save_numpy_png_rgba(nx_path, nx_u8, is_srgb=False)

        # 3. Relf (R=Metallic, G=Roughness, B=EmissiveMask, A=255)
        for m in bake_mats:
            _wire_emit_from_source(m, "metallic")
        met_u8 = _bake_to_array("EMIT", 1, False)
        for m in bake_mats:
            _wire_emit_from_source(m, "roughness")
        rgh_u8 = _bake_to_array("EMIT", 1, False)
        for m in bake_mats:
            _wire_emit_from_source(m, "emissive_mask")
        em_u8 = _bake_to_array("EMIT", 1, False)
        relf_u8 = np.empty((1024, 1024, 4), dtype=np.uint8)
        relf_u8[:, :, 0] = met_u8[:, :, 0]
        relf_u8[:, :, 1] = rgh_u8[:, :, 0]
        relf_u8[:, :, 2] = em_u8[:, :, 0]
        relf_u8[:, :, 3] = 255
        _save_numpy_png_rgba(relf_path, relf_u8, is_srgb=False)

        # 4. Param (R=0 PrimaryPaint OFF, G=0 SecondaryPaint OFF, B=Baked AO, A=255)
        for m in bake_mats:
            _wire_emit_from_source(m, "restore")
        ao_u8 = _bake_to_array("AO", 24, False)
        param_u8 = np.zeros((1024, 1024, 4), dtype=np.uint8)
        param_u8[:, :, 2] = np.clip(155.0 + (ao_u8[:, :, 0].astype(np.float32) / 255.0) * 100.0 + 0.5, 155, 255).astype(np.uint8)
        param_u8[:, :, 3] = 255
        _save_numpy_png_rgba(param_path, param_u8, is_srgb=False)
        print(f"[DOOR BAKE] Saved 4x 1024px MM_VtxAnim_Door PBR textures -> {DOOR_TEX_DIR}")

    # Replace UV0 with clean packed non-overlapping UVs, drop UVSrc, build Lightmap UV1
    hero.data.uv_layers.remove(hero.data.uv_layers["UVSrc"])
    hero.data.uv_layers[0].name = "UVMap"
    hero.data.uv_layers[0].active = True
    hero.data.uv_layers[0].active_render = True

    lm = hero.data.uv_layers.new(name="Lightmap")
    hero.data.uv_layers.active = lm
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero.data.uv_layers.active_index = 0

    # Replace all slots with the single MI_FF_FantasyDoor_01 material
    door_mat = _build_fantasy_door_preview_material(alb_path, nx_path, relf_path, param_path)
    hero.data.materials.clear()
    hero.data.materials.append(door_mat)
    for poly in hero.data.polygons:
        poly.material_index = 0

    mp.apply_weighted_normals(hero)

    # Encode exact LINEAR Vertex Color slide vectors on final post-modifier mesh:
    #   Blender Y < 0 (UE +Y leaf): RGBA = (0.5, 1.0, 0.5, 1.0) -> slides +100cm outward in UE +Y
    #   Blender Y > 0 (UE -Y leaf): RGBA = (0.5, 0.0, 0.5, 1.0) -> slides -100cm outward in UE -Y
    me = hero.data
    for ca in list(me.color_attributes):
        me.color_attributes.remove(ca)
    ca = me.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="CORNER")
    me.color_attributes.active_color = ca

    n_left, n_right = 0, 0
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            vy = me.vertices[vi].co.y
            if abs(vy) < 0.002:
                raise RuntimeError(f"Door vertex at Y={vy:.5f} sits in center gap (ambiguous leaf side!)")
            if vy < 0.0:
                ca.data[li].color = (0.5, 1.0, 0.5, 1.0)
                n_left += 1
            else:
                ca.data[li].color = (0.5, 0.0, 0.5, 1.0)
                n_right += 1
    assert n_left > 0 and n_right > 0, "Expected non-empty Left & Right door leaves"

    # Single UCX blocking hull matching vanilla SM_Door_Basic_01 bounds
    ucx = mp.create_part("UCX_SM_FF_Door_Basic_01_01", mp.bm_box((0.0, 0.0, 1.24), (0.14, 1.98, 2.48)), mats["M_FF_WroughtIron"], col, bevel_width=0.0, smooth=False)
    ucx.display_type = "WIRE"
    ucx.hide_render = True

    cam_loc, target = sc.auto_camera_for_parts([hero], az_deg=-28.0, el_deg=12.0, fov_lens=45.0, pad=1.24)
    lights = sc.scaled_lights_for(cam_loc, target)
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 45.0
        toolkit._point_at(cam, target)
    for lname, lpos, energy, lsize in lights:
        lo = bpy.data.objects.get(lname)
        if lo is not None:
            lo.location = lpos
            lo.data.energy = energy
            lo.data.size = lsize
            toolkit._point_at(lo, target)

    bdir = sc.wave_blend_dir(WAVE)
    bdir.mkdir(parents=True, exist_ok=True)
    sc.EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    sc.QA_DIR.mkdir(parents=True, exist_ok=True)
    blend_out = bdir / "SM_FF_Door_Basic_01.blend"
    fbx_out = sc.EXPORT_DIR / "SM_FF_Door_Basic_01.fbx"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    toolkit.cmd_validate_export(blend_out, fbx_out)
    mp.render_qa_sheet(blend_out, sc.QA_DIR / "QA_SM_FF_Door_Basic_01.png", cam_loc, target, cam_lens=45.0)
    print(f"[SHOP OK] SM_FF_Door_Basic_01: {tris}/4500 tris, VC corners L={n_left}, R={n_right}")


# ---------------------------------------------------------------------------
# 3. All 4 Wall-Inset Windows (SM_FF_InsetWindow_01..04)
# ---------------------------------------------------------------------------

def _build_inset_window_01(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_InsetWindow_01 (Single Window): broad noble manor panorama with slender upper transom rail."""
    stone, iron, brass, glass = mats["M_FF_DressedStone"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []
    _add_inset_outer_frame(parts, "IW1", stone, iron, brass, col)
    # Single full-height slender upper transom bar + brass corner brackets
    parts.append(sc.part("IW1_Transom", mp.bm_box((0.0, 0.0, 3.16), (0.14, 7.56, 0.075)), iron, col, 0.006))
    for sy in (-1.0, 1.0):
        parts.append(sc.part(f"IW1_TransomBracket_{sy:+.0f}", mp.bm_beam((0.0, sy * 3.74, 2.74), (0.0, sy * 3.32, 3.16), 0.10, 0.055), brass, col, 0.004))
    parts.append(sc.part("IW1_Glass", sc.bm_glass_sheet((0.0, 0.0, 2.03), 7.56, 3.44, "X", (2.0, 1.0)), glass, col, bevel=0.0, smooth=False))
    return parts


def _build_inset_window_02(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_InsetWindow_02 (Frame Window): 4-bay Tudor mullioned casement with oak & iron piers."""
    stone, iron, oak, brass, glass = mats["M_FF_DressedStone"], mats["M_FF_WroughtIron"], mats["M_FF_WarmOak"], mats["M_FF_Brass"], mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []
    _add_inset_outer_frame(parts, "IW2", stone, iron, brass, col)
    # 3 vertical timber-and-iron mullions dividing width into 4 equal bays
    for my in (-1.90, 0.0, 1.90):
        parts.append(sc.part(f"IW2_MulOak_{my:.2f}", mp.bm_box((0.0, my, 2.03), (0.28, 0.14, 3.42)), oak, col, 0.008))
        parts.append(sc.part(f"IW2_MulIron_{my:.2f}", mp.bm_box((0.0, my, 2.03), (0.34, 0.06, 3.38)), iron, col, 0.005))
        parts.append(sc.part(f"IW2_MulCollar_{my:.2f}", mp.bm_box((0.0, my, 2.52), (0.38, 0.18, 0.09)), brass, col, 0.005))
    parts.append(sc.part("IW2_TransomBar", mp.bm_box((0.0, 0.0, 2.52), (0.22, 7.56, 0.085)), iron, col, 0.006))
    # Subtle top corner iron knee braces inside all 4 bays
    for bay_c in (-2.85, -0.95, 0.95, 2.85):
        for sy in (-1.0, 1.0):
            parts.append(
                sc.part(
                    f"IW2_Knee_{bay_c:.2f}_{sy:+.0f}",
                    mp.bm_beam((0.0, bay_c + sy * 0.86, 3.24), (0.0, bay_c + sy * 0.50, 3.64), 0.11, 0.05),
                    iron,
                    col,
                    0.004,
                )
            )
    parts.append(sc.part("IW2_Glass", sc.bm_glass_sheet((0.0, 0.0, 2.03), 7.56, 3.44, "X", (2.0, 1.0)), glass, col, bevel=0.0, smooth=False))
    return parts


def _build_inset_window_03(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_InsetWindow_03 (Panel Window): 6-bay Guildhall leaded gallery with brass diamond transom lattice."""
    stone, iron, oak, brass, glass = mats["M_FF_DressedStone"], mats["M_FF_WroughtIron"], mats["M_FF_WarmOak"], mats["M_FF_Brass"], mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []
    _add_inset_outer_frame(parts, "IW3", stone, iron, brass, col)
    # 5 slender wrought-iron vertical mullions (6 bays of width ~1.26m each)
    for my in (-2.52, -1.26, 0.0, 1.26, 2.52):
        parts.append(sc.part(f"IW3_Mul_{my:.2f}", mp.bm_box((0.0, my, 2.03), (0.20, 0.08, 3.40)), iron, col, 0.006))
    # Dual horizontal transom & dado glazing rails
    parts.append(sc.part("IW3_LowRail", mp.bm_box((0.0, 0.0, 1.22), (0.24, 7.56, 0.075)), oak, col, 0.006))
    parts.append(sc.part("IW3_HighRail", mp.bm_box((0.0, 0.0, 2.74), (0.24, 7.56, 0.085)), iron, col, 0.006))
    # Brass diamond-lattice X muntins across all 6 upper transom panels (Z in [2.74..3.64])
    bay_centers = (-3.15, -1.89, -0.63, 0.63, 1.89, 3.15)
    for idx, bc in enumerate(bay_centers):
        hw = 0.56
        parts.append(sc.part(f"IW3_DiaA_{idx}", mp.bm_beam((0.0, bc - hw, 2.78), (0.0, bc + hw, 3.60), 0.06, 0.04), brass, col, 0.003))
        parts.append(sc.part(f"IW3_DiaB_{idx}", mp.bm_beam((0.0, bc + hw, 2.78), (0.0, bc - hw, 3.60), 0.06, 0.04), brass, col, 0.003))
        parts.append(sc.part(f"IW3_DiaHub_{idx}", mp.bm_box((0.0, bc, 3.19), (0.09, 0.10, 0.10)), brass, col, 0.003))
    parts.append(sc.part("IW3_Glass", sc.bm_glass_sheet((0.0, 0.0, 2.03), 7.56, 3.44, "X", (3.0, 1.0)), glass, col, bevel=0.0, smooth=False))
    return parts


def _build_inset_window_04(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_InsetWindow_04 (Reinforced Window): heavy fortress embrasure with solid masonry dado & riveted iron bars."""
    stone, basalt, iron, brass, glass = mats["M_FF_DressedStone"], mats["M_FF_DarkBasalt"], mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []
    # Thick armored profile (X in [-0.34, +0.34]) matching vanilla SM_InsetWindow_8x4_04
    _add_inset_outer_frame(parts, "IW4", basalt, iron, brass, col, z_bot=0.22, z_top=3.84, depth_x=0.66, jamb_w=0.20, sill_h=0.14, head_h=0.14)
    # Solid dressed-stone lower parapet dado (Z=0.36..0.96) + heavy upper basalt brow (Z=3.04..3.70)
    parts.append(sc.part("IW4_DadoStone", mp.bm_box((0.0, 0.0, 0.66), (0.58, 7.54, 0.60)), stone, col, 0.010))
    parts.append(sc.part("IW4_DadoCap", mp.bm_box((0.0, 0.0, 0.96), (0.64, 7.60, 0.09)), iron, col, 0.006))
    parts.append(sc.part("IW4_BrowStone", mp.bm_box((0.0, 0.0, 3.37), (0.58, 7.54, 0.66)), basalt, col, 0.010))
    parts.append(sc.part("IW4_BrowLip", mp.bm_box((0.0, 0.0, 3.04), (0.64, 7.60, 0.09)), iron, col, 0.006))
    # 4 heavy vertical armored iron stanchions across the viewport slit (Z=0.96..3.04) with brass bolted collars
    for sy in (-2.40, -0.80, 0.80, 2.40):
        parts.append(sc.part(f"IW4_Stanchion_{sy:.2f}", mp.bm_box((0.0, sy, 2.00), (0.48, 0.16, 2.06)), iron, col, 0.008))
        for cz in (1.12, 2.88):
            parts.append(sc.part(f"IW4_Clamp_{sy:.2f}_{cz:.2f}", mp.bm_box((0.0, sy, cz), (0.54, 0.22, 0.10)), brass, col, 0.005))
    parts.append(sc.part("IW4_Glass", sc.bm_glass_sheet((0.0, 0.0, 2.00), 7.52, 2.12, "X", (2.0, 0.75)), glass, col, bevel=0.0, smooth=False))
    return parts


# ---------------------------------------------------------------------------
# 4. All 5 Standalone Shop Frame Windows (SM_FF_WindowFrame_*)
# ---------------------------------------------------------------------------

def _build_window_frame_angled(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_WindowFrame_Angled (SM_Wall_Window_8x4_05): 3 pointed gothic chevron arches with brass collar keystones."""
    iron, copper, brass, glass = mats["M_FF_WroughtIron"], mats["M_FF_PatinaCopper"], mats["M_FF_Brass"], mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []
    _add_standalone_perimeter_frame(parts, "WFA", iron, copper, brass, col, depth_x=0.46, frame_w=0.18, dado_h=0.22)
    # Mid structural transom rail + vertical dividing mullions + 3 swept gothic pointed-chevron bays
    parts.append(sc.part("WFA_Transom", mp.bm_box((0.0, 0.0, 2.12), (0.34, 7.68, 0.10)), iron, col, 0.006))
    for py in (-1.30, 1.30):
        parts.append(sc.part(f"WFA_Pier_{py:+.2f}", mp.bm_box((0.0, py, 2.02), (0.38, 0.15, 3.66)), iron, col, 0.008))
        parts.append(sc.part(f"WFA_PierCollar_{py:+.2f}", mp.bm_box((0.0, py, 2.12), (0.42, 0.20, 0.14)), brass, col, 0.005))
    bays = ((-3.82, -2.56, -1.30), (-1.30, 0.0, 1.30), (1.30, 2.56, 3.82))
    for i, (y0, ya, y1) in enumerate(bays):
        # Steep architectural angled ribs echoing vanilla angled motif in gothic ironwork
        parts.append(sc.part(f"WFA_AngL_{i}", mp.bm_beam((0.0, y0 + 0.08, 0.24), (0.0, ya - 0.10, 3.78), 0.34, 0.12), iron, col, 0.006))
        parts.append(sc.part(f"WFA_AngR_{i}", mp.bm_beam((0.0, y1 - 0.08, 0.24), (0.0, ya + 0.10, 3.78), 0.34, 0.12), iron, col, 0.006))
        parts.append(sc.part(f"WFA_ApexKey_{i}", mp.bm_box((0.0, ya, 3.70), (0.38, 0.22, 0.22)), brass, col, 0.005))
    parts.append(sc.part("WFA_Glass", sc.bm_glass_sheet((0.0, 0.0, 2.02), 7.72, 3.64, "X", (2.5, 1.2)), glass, col, bevel=0.0, smooth=False))
    return parts


def _build_window_frame_honeycomb(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_WindowFrame_Honeycomb (SM_Wall_Window_8x4_06): interlocking gothic diamond trellis with brass bosses."""
    iron, copper, brass, glass = mats["M_FF_WroughtIron"], mats["M_FF_PatinaCopper"], mats["M_FF_Brass"], mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []
    _add_standalone_perimeter_frame(parts, "WFH", iron, copper, brass, col, depth_x=0.46, frame_w=0.16, dado_h=0.18)
    # 6 crisp interlocking X-diamond lattice bays across Y in [-3.84..+3.84], Z in [0.20..3.82]
    edges_y = [-3.84 + i * (7.68 / 6.0) for i in range(7)]
    z_bot, z_mid, z_top = 0.20, 2.01, 3.82
    parts.append(sc.part("WFH_MidRail", mp.bm_box((0.0, 0.0, z_mid), (0.28, 7.68, 0.08)), iron, col, 0.005))
    for i in range(6):
        yl, yr = edges_y[i], edges_y[i + 1]
        ym = 0.5 * (yl + yr)
        # Full diamond web inside each bay (bottom -> mid corners -> top center)
        for p0, p1 in (
            ((0.0, ym, z_bot), (0.0, yr, z_mid)),
            ((0.0, yr, z_mid), (0.0, ym, z_top)),
            ((0.0, ym, z_top), (0.0, yl, z_mid)),
            ((0.0, yl, z_mid), (0.0, ym, z_bot)),
        ):
            parts.append(sc.part(f"WFH_Dia_{i}_{p0[1]:.2f}_{p0[2]:.2f}", mp.bm_beam(p0, p1, 0.30, 0.085), iron, col, 0.005))
        for nz in (z_bot + 0.04, z_top - 0.04):
            parts.append(sc.part(f"WFH_Boss_{i}_{nz:.2f}", mp.bm_box((0.0, ym, nz), (0.34, 0.14, 0.14)), brass, col, 0.004))
    for yi, ynode in enumerate(edges_y[1:-1]):
        parts.append(sc.part(f"WFH_MidNode_{yi}", mp.bm_box((0.0, ynode, z_mid), (0.36, 0.16, 0.16)), brass, col, 0.004))
    parts.append(sc.part("WFH_Glass", sc.bm_glass_sheet((0.0, 0.0, 2.01), 7.72, 3.68, "X", (2.5, 1.2)), glass, col, bevel=0.0, smooth=False))
    return parts


def _build_window_frame_triple(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_WindowFrame_Triple (SM_Wall_Window_8x4_07): triple cathedral lancet clerestory with stone dado & medallions."""
    iron, copper, brass, basalt, glass = mats["M_FF_WroughtIron"], mats["M_FF_PatinaCopper"], mats["M_FF_Brass"], mats["M_FF_DarkBasalt"], mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []
    _add_standalone_perimeter_frame(parts, "WFT", iron, copper, brass, col, depth_x=0.46, frame_w=0.18, dado_h=0.34)
    # Basalt dado inlay panel (Z = 0.04..0.32)
    parts.append(sc.part("WFT_DadoStone", mp.bm_box((0.0, 0.0, 0.18), (0.42, 7.66, 0.24)), basalt, col, 0.008))
    # 2 sturdy clustered iron piers separating 3 tall lancet bays
    for py in (-1.30, 1.30):
        parts.append(sc.part(f"WFT_Pier_{py:+.2f}", mp.bm_box((0.0, py, 2.08), (0.42, 0.18, 3.48)), iron, col, 0.008))
        for cz in (0.46, 2.74, 3.70):
            parts.append(sc.part(f"WFT_PierBand_{py:+.2f}_{cz:.2f}", mp.bm_box((0.0, py, cz), (0.46, 0.23, 0.09)), brass, col, 0.005))
    parts.append(sc.part("WFT_TransomBar", mp.bm_box((0.0, 0.0, 2.74), (0.34, 7.66, 0.09)), iron, col, 0.006))
    for i, yc in enumerate((-2.56, 0.0, 2.56)):
        hw = 1.18
        _add_chamfered_arch_rib(parts, f"WFT_Arch{i}", yc - hw, 2.74, yc, 3.76, yc + hw, 2.74, 0.28, 0.09, iron, col, segs_per_half=4, curve_lift=0.22)
        parts.append(sc.part(f"WFT_RoseRing_{i}", mp.bm_cylinder((0.0, yc, 3.22), 0.28, 0.14, 12, "X", radius2=0.28), brass, col, 0.004))
        parts.append(sc.part(f"WFT_RoseHub_{i}", mp.bm_box((0.0, yc, 3.22), (0.18, 0.12, 0.12)), copper, col, 0.004))
    parts.append(sc.part("WFT_Glass", sc.bm_glass_sheet((0.0, 0.0, 2.08), 7.68, 3.50, "X", (2.5, 1.2)), glass, col, bevel=0.0, smooth=False))
    return parts


def _build_window_frame_full(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_WindowFrame_Full (replaces SM_Wall_Window_Thin_8x4_02): ultra-clean slender iron conservatory glass wall."""
    iron, copper, brass, glass = mats["M_FF_WroughtIron"], mats["M_FF_PatinaCopper"], mats["M_FF_Brass"], mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []
    _add_standalone_perimeter_frame(parts, "WFF", iron, copper, brass, col, depth_x=0.24, frame_w=0.13, dado_h=0.14)
    # Delicate wrought-iron corner scroll brackets leaving center view crystal clear & uninterrupted
    for sy in (-1.0, 1.0):
        parts.append(sc.part(f"WFF_LowGusset_{sy:+.0f}", mp.bm_beam((0.0, sy * 3.85, 0.48), (0.0, sy * 3.48, 0.14), 0.16, 0.055), brass, col, 0.004))
        parts.append(sc.part(f"WFF_TopGusset_{sy:+.0f}", mp.bm_beam((0.0, sy * 3.85, 3.52), (0.0, sy * 3.48, 3.86), 0.16, 0.055), brass, col, 0.004))
    parts.append(sc.part("WFF_Glass", sc.bm_glass_sheet((0.0, 0.0, 2.01), 7.78, 3.74, "X", (2.5, 1.2)), glass, col, bevel=0.0, smooth=False))
    return parts


def _build_window_frame_hex(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
    """SM_FF_WindowFrame_Hex (replaces SM_Wall_Window_Thin_8x4_01): alchemical 3-hex filigree tracery & rose ring."""
    iron, copper, brass, glass = mats["M_FF_WroughtIron"], mats["M_FF_PatinaCopper"], mats["M_FF_Brass"], mats["MI_GlassBuilding"]
    parts: list[bpy.types.Object] = []
    _add_standalone_perimeter_frame(parts, "WFX", iron, copper, brass, col, depth_x=0.26, frame_w=0.15, dado_h=0.15)
    # Continuous horizontal wrought-iron equator tie bar
    parts.append(sc.part("WFX_MidRail", mp.bm_box((0.0, 0.0, 2.00), (0.24, 7.72, 0.085)), iron, col, 0.005))
    # Three interlocking kiss-to-kiss hex tracery medallions echoing the signature 3-hex silhouette
    for idx, hy in enumerate((-2.44, 0.0, 2.44)):
        _add_hex_cell(parts, f"WFX_Hex{idx}", hy, 2.00, 1.22, 1.48, 0.22, 0.085, iron, col)
        # Diagonal connecting struts to outer frame above/below & between hexes
        for sz_dir in (-1.0, 1.0):
            z_end = 0.16 if sz_dir < 0 else 3.84
            z_hex = 2.00 + sz_dir * 1.28
            parts.append(sc.part(f"WFX_Tie_{idx}_{sz_dir:+.0f}", mp.bm_beam((0.0, hy - 0.61, z_hex), (0.0, hy - 1.05, z_end), 0.18, 0.065), iron, col, 0.004))
            parts.append(sc.part(f"WFX_TieR_{idx}_{sz_dir:+.0f}", mp.bm_beam((0.0, hy + 0.61, z_hex), (0.0, hy + 1.05, z_end), 0.18, 0.065), iron, col, 0.004))
    # Ornate forged-brass central rose ring + vertical/horizontal spokes inside middle hex
    parts.append(sc.part("WFX_CenterRing", mp.bm_tube_ring((0.0, 0.0, 2.00), 0.68, 0.56, 0.16, 16, "X"), brass, col, bevel=0.0, smooth=True))
    parts.append(sc.part("WFX_CenterPost", mp.bm_box((0.0, 0.0, 2.00), (0.14, 0.06, 1.26)), brass, col, 0.004))
    parts.append(sc.part("WFX_CenterHub", mp.bm_cylinder((0.0, 0.0, 2.00), 0.14, 0.20, 8, "X", radius2=0.14), copper, col, 0.004))
    parts.append(sc.part("WFX_Glass", sc.bm_glass_sheet((0.0, 0.0, 2.00), 7.74, 3.72, "X", (2.5, 1.2)), glass, col, bevel=0.0, smooth=False))
    return parts


# ---------------------------------------------------------------------------
# 5. Wall Surround Builders for Composite Icons (Door Walls & Inset Windows)
# ---------------------------------------------------------------------------

def _make_door_wall_surround_builder(wall_mat_key: str, door_cy: float):
    def _builder(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
        mat = mats[wall_mat_key]
        parts: list[bpy.types.Object] = []
        y_dl = door_cy - 1.21
        y_dr = door_cy + 1.21
        # Left wing (-4.00 .. y_dl)
        lw = y_dl - (-4.00)
        if lw > 0.05:
            parts.append(sc.part("Wall_L", mp.bm_box((0.0, -4.00 + lw * 0.5, 2.00), (0.50, lw, 4.00)), mat, col, 0.010))
        # Right wing (y_dr .. +4.00)
        rw = 4.00 - y_dr
        if rw > 0.05:
            parts.append(sc.part("Wall_R", mp.bm_box((0.0, y_dr + rw * 0.5, 2.00), (0.50, rw, 4.00)), mat, col, 0.010))
        # Header over doorway (Z = 2.75 .. 4.00)
        parts.append(sc.part("Wall_Top", mp.bm_box((0.0, door_cy, 3.375), (0.50, 2.42, 1.25)), mat, col, 0.010))
        return parts
    return _builder


def _make_window_wall_surround_builder(wall_mat_key: str):
    def _builder(mats: dict[str, bpy.types.Material], col: bpy.types.Collection) -> list[bpy.types.Object]:
        mat = mats[wall_mat_key]
        return [
            sc.part("Wall_Sill", mp.bm_box((0.0, 0.0, 0.18), (0.50, 8.00, 0.36)), mat, col, 0.010),
            sc.part("Wall_Header", mp.bm_box((0.0, 0.0, 3.855), (0.50, 8.00, 0.29)), mat, col, 0.010),
            sc.part("Wall_PierL", mp.bm_box((0.0, -3.90, 2.035), (0.50, 0.20, 3.35)), mat, col, 0.010),
            sc.part("Wall_PierR", mp.bm_box((0.0, +3.90, 2.035), (0.50, 0.20, 3.35)), mat, col, 0.010),
        ]
    return _builder


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    only = ""
    if "--only" in argv:
        idx = argv.index("--only")
        if idx + 1 < len(argv):
            only = argv[idx + 1].strip().lower()

    if not only or only == "doors":
        # 1. Carved Fantasy Doorway Surround (3 open-passage UCX hulls)
        doorway_ucx = [
            ("UCX_SM_FF_InsetDoorway_01_01", (0.0, -1.14, 1.44), (0.60, 0.26, 2.88)),
            ("UCX_SM_FF_InsetDoorway_01_02", (0.0, +1.14, 1.44), (0.60, 0.26, 2.88)),
            ("UCX_SM_FF_InsetDoorway_01_03", (0.0, 0.0, 2.75), (0.64, 2.60, 0.30)),
        ]
        sc.export_shop_mesh(
            WAVE,
            "SM_FF_InsetDoorway_01",
            _build_inset_doorway,
            doorway_ucx,
            icon_name=None,
            qa_name="SM_FF_InsetDoorway_01",
            az_deg=-28.0,
            el_deg=14.0,
            cam_lens=45.0,
            tri_budget=4000,
        )

        # 2. Animated Double Door (SM_FF_Door_Basic_01) with 1024px PBR bake & linear Vertex Colors
        _build_and_export_animated_door(bake_textures=True)

        # 3. Combined Doorway+Door QA showcase strip + 6 Composite Door Wall Icons
        for wall_label, wall_mat_key in (
            ("Timber", "M_FF_TimberWall"),
            ("Stone", "M_FF_DressedStoneWall"),
            ("Iron", "M_FF_WroughtIron"),
        ):
            for variant_label, door_cy in (("Center", 0.0), ("Side", 2.0)):
                # Note UE Side Door offset is Y=-200 cm == Blender Y=+2.0 m
                pieces = [
                    (_make_door_wall_surround_builder(wall_mat_key, door_cy), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
                    (_build_inset_doorway, (0.0, door_cy, 0.0), (0.0, 0.0, 0.0)),
                    (lambda m, c: _build_door_leaf_parts(m, c, m["MI_FF_SunGoldGlow"]), (0.0, door_cy, 0.10), (0.0, 0.0, 0.0)),
                ]
                sc.render_composite_shop_icon(
                    f"T_Icon_DoorWall_{wall_label}_{variant_label}",
                    f"DoorWall_{wall_label}_{variant_label}",
                    pieces,
                    az_deg=-26.0,
                    el_deg=14.0,
                    cam_lens=45.0,
                    pad=1.22,
                )

    if not only or only == "windows":
        # 4. 4 Wall-Inset Windows (no direct icon; composite wall icons below match Timber/Stone/Iron wall sets!)
        inset_ucx = [("UCX_WIN_01", (0.0, 0.0, 2.03), (0.50, 7.80, 3.62))]
        inset_builders = (
            ("SM_FF_InsetWindow_01", "01", _build_inset_window_01),
            ("SM_FF_InsetWindow_02", "02", _build_inset_window_02),
            ("SM_FF_InsetWindow_03", "03", _build_inset_window_03),
            ("SM_FF_InsetWindow_04", "04", _build_inset_window_04),
        )
        for mesh_name, code, builder_fn in inset_builders:
            ucx = [(f"UCX_{mesh_name}_01", inset_ucx[0][1], inset_ucx[0][2])]
            sc.export_shop_mesh(
                WAVE,
                mesh_name,
                builder_fn,
                ucx,
                icon_name=None,
                qa_name=mesh_name,
                az_deg=-28.0,
                el_deg=14.0,
                cam_lens=45.0,
                tri_budget=4500,
            )
            for wall_label, wall_mat_key in (
                ("Timber", "M_FF_TimberWall"),
                ("Stone", "M_FF_DressedStoneWall"),
                ("Iron", "M_FF_WroughtIron"),
            ):
                pieces = [
                    (_make_window_wall_surround_builder(wall_mat_key), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
                    (builder_fn, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)),
                ]
                sc.render_composite_shop_icon(
                    f"T_Icon_Window_{wall_label}_{code}",
                    f"Window_{wall_label}_{code}",
                    pieces,
                    az_deg=-26.0,
                    el_deg=14.0,
                    cam_lens=45.0,
                    pad=1.22,
                )

        # 5. 5 Standalone Full-Width Shop Frame Windows (+ 5 matching icons)
        standalone_specs = (
            ("SM_FF_WindowFrame_Angled",    "T_Icon_WindowFrame_Angled",    _build_window_frame_angled),
            ("SM_FF_WindowFrame_Honeycomb", "T_Icon_WindowFrame_Honeycomb", _build_window_frame_honeycomb),
            ("SM_FF_WindowFrame_Triple",    "T_Icon_WindowFrame_Triple",    _build_window_frame_triple),
            ("SM_FF_WindowFrame_Full",      "T_Icon_WindowFrame_Full",      _build_window_frame_full),
            ("SM_FF_WindowFrame_Hex",       "T_Icon_WindowFrame_Hex",       _build_window_frame_hex),
        )
        for mesh_name, icon_name, builder_fn in standalone_specs:
            ucx = [(f"UCX_{mesh_name}_01", (0.0, 0.0, 2.00), (0.48, 7.98, 4.00))]
            sc.export_shop_mesh(
                WAVE,
                mesh_name,
                builder_fn,
                ucx,
                icon_name=icon_name,
                qa_name=mesh_name,
                az_deg=-26.0,
                el_deg=14.0,
                cam_lens=45.0,
                pad=1.22,
                tri_budget=4500,
            )

    print("[DOORS & WINDOWS COMPLETE] Meshes, baked door textures, icons, and QA strips generated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
