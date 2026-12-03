#!/usr/bin/env python3
"""
Baked 2048x2048 PBR texture reskin for vanilla Satisfactory Object Scanner
(`SK_ObjectScanner_01` / `Equip_ObjectScanner_C` / `CrystalScanner`).

Keeps the vanilla skeletal mesh, bones (`Root`, `handle`, `meter`, `wheel`),
clear meter window (`Slot 1: GlassMat`), and dynamic canvas screen (`Slot 2: ScreenMat`)
100% intact, while reskinning ONLY `Slot 0: ObjectScanner` via:
  - T_FF_ObjectScanner_BC.png      (sRGB Albedo)
  - T_FF_ObjectScanner_N.png       (DirectX Tangent-Space Normal, G = -Y)
  - T_FF_ObjectScanner_AOMasks.png (R = AO, G = 0 PrimaryPaintMask, B = 0 SecondaryPaintMask)
  - T_FF_ObjectScanner_Refl.png    (R = Metallic, G = Roughness, B = EmissiveMask)

Also saves a preview `.blend`, renders a 3-angle QA strip (`QA_ObjectScanner_Reskin.png`),
and updates `T_Icon_DowsingCompass_{256,512}.png` from the reskinned scanner.

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_object_scanner_reskin.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from PIL import Image

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

REF_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Equipment"
    / "ObjectScanner"
    / "Mesh"
    / "SK_ObjectScanner_01.glb"
)
TEX_OUT_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "mam" / "object_scanner"
BLEND_OUT = REPO_ROOT / "assets" / "blender" / "mam" / "equipment" / "SK_FF_ObjectScanner_Reskin.blend"
QA_OUT = REPO_ROOT / "assets" / "exports" / "mam" / "qa" / "QA_ObjectScanner_Reskin.png"
ICON_256 = REPO_ROOT / "assets" / "exports" / "mam" / "icons" / "T_Icon_DowsingCompass_256.png"
ICON_512 = REPO_ROOT / "assets" / "exports" / "mam" / "icons" / "T_Icon_DowsingCompass_512.png"

BAKE_RES = 2048
BAKE_MARGIN = 12

TEX_OUT_DIR.mkdir(parents=True, exist_ok=True)
BLEND_OUT.parent.mkdir(parents=True, exist_ok=True)
QA_OUT.parent.mkdir(parents=True, exist_ok=True)
ICON_256.parent.mkdir(parents=True, exist_ok=True)

PBR_SOURCES = {
    "mahogany": REPO_ROOT / "assets" / "textures" / "custom" / "mahogany" / "T_FF_Mahogany_BaseColor.png",
    "brass": REPO_ROOT / "assets" / "textures" / "custom" / "brass" / "T_FF_Brass_BaseColor.png",
    "iron": REPO_ROOT / "assets" / "textures" / "custom" / "wrought_iron" / "T_FF_WroughtIron_BaseColor.png",
    "leather": REPO_ROOT / "assets" / "textures" / "ue_ready" / "brown_leather" / "T_brown_leather_BaseColor.png",
    "copper": REPO_ROOT / "assets" / "textures" / "ue_ready" / "Metal047B" / "T_Metal047B_BaseColor.png",
    "sungold": REPO_ROOT / "assets" / "textures" / "custom" / "sungold" / "T_FF_SunGold_BaseColor.png",
}

SCANNER_LIGHTS = [
    ("Studio_Key_Light", Vector((0.95, 1.25, 1.40)), 145.0, 1.0),
    ("Studio_Fill_Light", Vector((-1.10, 0.90, 0.85)), 78.0, 1.4),
    ("Studio_Rim_Light", Vector((-0.65, -1.20, 1.25)), 110.0, 1.1),
]


def _classify_part(
    dom_bone: str,
    xb: tuple[float, float],
    yb: tuple[float, float],
    zb: tuple[float, float],
    ub: tuple[float, float],
    vb: tuple[float, float],
) -> str:
    """Assign a MAT[0] connected island on SK_ObjectScanner_01 to a semantic material zone."""
    x0, x1 = xb
    y0, y1 = yb
    z0, z1 = zb
    u0, u1 = ub
    v0, v1 = vb
    xc = 0.5 * (x0 + x1)
    yc = 0.5 * (y0 + y1)
    zc = 0.5 * (z0 + z1)

    if dom_bone == "meter":
        return "Zone_Needle"
    if dom_bone == "wheel":
        return "Zone_Brass"

    # Front-left indicator lamp jewel dome & its bezel
    if 0.815 <= u0 and u1 <= 0.870 and 0.600 <= v0 and v1 <= 0.660:
        return "Zone_AmberJewel"
    if 0.240 <= u0 and u1 <= 0.310 and 0.600 <= v0 and v1 <= 0.675:
        return "Zone_Brass"

    # Analog meter parchment dial backing face (strictly Y=0.0153, U=0.079..0.237, V=0.597..0.663)
    if 0.075 <= u0 and u1 <= 0.242 and 0.590 <= v0 and v1 <= 0.668 and -0.025 <= z0 and z1 <= -0.002:
        return "Zone_DialFace"
    # Analog meter interior bezel rim strips
    if -0.022 <= x0 and x1 <= 0.028 and 0.014 <= y0 and y1 <= 0.019 and -0.024 <= z0 and z1 <= -0.002:
        return "Zone_Brass"

    # Antenna tip caps (sun-gold)
    u_mod = u0 % 1.0
    if 0.850 <= u_mod <= 0.895 and 0.648 <= v0 and v1 <= 0.688 and z0 >= 0.110:
        return "Zone_SunGold"

    # Twin angled V-antennae + vertical top dowsing rod
    if (x0 < -0.060 and x1 < -0.055 and z0 >= 0.060) or (x0 > 0.055 and z0 >= 0.060):
        # Collars around X ~ +-0.060..0.069 are brass; long rods extending to |X|=0.157 are copper
        if abs(x1 - x0) > 0.045:
            return "Zone_Copper"
        return "Zone_Brass"
    if 0.025 <= x0 and x1 <= 0.042 and z1 >= 0.115:
        # Vertical top rod
        return "Zone_Copper"

    # Stud / rivet bosses (must precede leather panel so bottom rivets & side screen buttons are brass!)
    if 0.070 <= (u0 % 1.0) <= 0.120 and 0.180 <= v0 and v1 <= 0.230 and (x1 - x0) < 0.012 and (z1 - z0) < 0.012:
        return "Zone_Brass"

    # Recessed lower front saddle-leather grip panel & recess borders
    if -0.058 <= x0 and x1 <= 0.058 and 0.012 <= y0 and y1 <= 0.020 and -0.082 <= z0 and z1 <= -0.032:
        return "Zone_Leather"

    # Screen sun-hood / visor, inner bezel, top brow slot, top knobs & antenna collars
    if zc >= 0.088:
        return "Zone_Brass"
    if 0.013 <= y0 and y1 <= 0.036 and (0.050 <= abs(xc) <= 0.060) and -0.028 <= z0 and z1 <= 0.088:
        return "Zone_Brass"
    if 0.975 <= u0 and u1 <= 1.000 and 0.005 <= v0 and v1 <= 0.925:
        return "Zone_Brass"
    if -0.042 <= x0 and x1 <= 0.042 and 0.014 <= y0 and y1 <= 0.019 and z0 >= 0.078:
        return "Zone_Brass"
    if -0.053 <= x0 and x1 <= -0.022 and 0.012 <= y0 and y1 <= 0.020 and -0.015 <= z0 and z1 <= -0.001:
        # Thumbwheel recess
        return "Zone_Brass"
    if abs(xc) >= 0.043 and z0 >= 0.038 and y0 >= -0.018 and y1 <= 0.012 and (x1 - x0) < 0.028:
        return "Zone_Brass"

    # Dark forged wrought iron armor rails & lower chassis plates
    if z1 <= -0.027 and -0.088 <= z0 and not (-0.056 <= x0 and x1 <= 0.056 and -0.022 <= y0 and y1 <= 0.018 and -0.030 <= z0):
        return "Zone_Iron"
    if abs(xc) >= 0.054 and -0.030 <= z0 and z1 <= 0.092 and y0 <= -0.010:
        return "Zone_Iron"
    if x0 >= 0.054 and y0 >= -0.020 and z1 <= -0.029:
        return "Zone_Iron"

    # Main upper shell, rear housing block, mid seam pieces -> oiled dark mahogany
    return "Zone_Mahogany"


def _add_box_tex_chain(
    nt: bpy.types.NodeTree,
    img_path: Path,
    scale: float,
    x_pos: float,
    y_pos: float,
    colorspace: str = "sRGB",
) -> bpy.types.Node:
    tex_coord = nt.nodes.get("FF_TexCoord") or nt.nodes.new("ShaderNodeTexCoord")
    tex_coord.name = "FF_TexCoord"
    tex_coord.location = (-1250, 0)

    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (x_pos - 260, y_pos)
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tex_coord.outputs["Object"], mapping.inputs["Vector"])

    img = bpy.data.images.load(str(img_path), check_existing=True)
    img.colorspace_settings.name = colorspace

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (x_pos, y_pos)
    tex.image = img
    tex.projection = "BOX"
    tex.projection_blend = 0.25
    nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    return tex


def _build_pbr_zone_material(
    name: str,
    bc_path: Path | None,
    box_scale: float,
    tint_rgba: tuple[float, float, float, float],
    metallic: float,
    rough_range: tuple[float, float],
    bump_strength: float = 0.14,
    bump_scale: float = 120.0,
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

    # Custom data channel outputs for separate Emit bake passes
    a_metal = nt.nodes.new("ShaderNodeValue")
    a_metal.name = "FF_BakeMetallic"
    a_metal.outputs[0].default_value = metallic
    a_metal.location = (-200, -520)

    a_emit = nt.nodes.new("ShaderNodeValue")
    a_emit.name = "FF_BakeEmissive"
    a_emit.outputs[0].default_value = emissive
    a_emit.location = (-200, -640)

    if bc_path is not None:
        tex_bc = _add_box_tex_chain(nt, bc_path, box_scale, -740, 260, "sRGB")
        vm_tint = nt.nodes.new("ShaderNodeVectorMath")
        vm_tint.operation = "MULTIPLY"
        vm_tint.inputs[1].default_value = tint_rgba[:3]
        vm_tint.location = (-360, 260)
        nt.links.new(tex_bc.outputs["Color"], vm_tint.inputs[0])
        nt.links.new(vm_tint.outputs["Vector"], bsdf.inputs["Base Color"])

        # Drive subtle roughness variation & micro-bump from luminance + procedural fine grain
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
        bump.inputs["Distance"].default_value = 0.0012
        nt.links.new(mix_h.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = solid_color or tint_rgba
        bsdf.inputs["Roughness"].default_value = 0.5 * (rough_range[0] + rough_range[1])

    return mat


def _build_dial_face_material() -> bpy.types.Material:
    """Aged ivory parchment with dark sepia compass arc & radial ticks centered on `meter` pivot (0.0026, -0.0183)."""
    mat = bpy.data.materials.get("Zone_DialFace") or bpy.data.materials.new("Zone_DialFace")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (960, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (660, 0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.78
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    a_metal = nt.nodes.new("ShaderNodeValue")
    a_metal.name = "FF_BakeMetallic"
    a_metal.outputs[0].default_value = 0.0
    a_emit = nt.nodes.new("ShaderNodeValue")
    a_emit.name = "FF_BakeEmissive"
    a_emit.outputs[0].default_value = 0.0

    # Object coordinates relative to `meter` bone head (0.0026, 0.0168, -0.0183)
    geom = nt.nodes.new("ShaderNodeTexCoord")
    geom.location = (-1100, 100)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-900, 100)
    nt.links.new(geom.outputs["Object"], sep.inputs["Vector"])

    # dx = (X - 0.0026) -> negated so player-view +X is negative angle / -X is positive
    dx = nt.nodes.new("ShaderNodeMath")
    dx.operation = "SUBTRACT"
    dx.inputs[1].default_value = 0.0026
    dx.location = (-700, 180)
    nt.links.new(sep.outputs["X"], dx.inputs[0])

    dz = nt.nodes.new("ShaderNodeMath")
    dz.operation = "SUBTRACT"
    dz.inputs[1].default_value = -0.0183
    dz.location = (-700, 20)
    nt.links.new(sep.outputs["Z"], dz.inputs[0])

    # r = sqrt(dx^2 + dz^2)
    dx2 = nt.nodes.new("ShaderNodeMath")
    dx2.operation = "MULTIPLY"
    nt.links.new(dx.outputs["Value"], dx2.inputs[0])
    nt.links.new(dx.outputs["Value"], dx2.inputs[1])
    dz2 = nt.nodes.new("ShaderNodeMath")
    dz2.operation = "MULTIPLY"
    nt.links.new(dz.outputs["Value"], dz2.inputs[0])
    nt.links.new(dz.outputs["Value"], dz2.inputs[1])
    r2 = nt.nodes.new("ShaderNodeMath")
    r2.operation = "ADD"
    nt.links.new(dx2.outputs["Value"], r2.inputs[0])
    nt.links.new(dz2.outputs["Value"], r2.inputs[1])
    r_node = nt.nodes.new("ShaderNodeMath")
    r_node.operation = "SQRT"
    nt.links.new(r2.outputs["Value"], r_node.inputs[0])

    # theta = atan2(dx, dz) (0 = straight up along +Z)
    ang = nt.nodes.new("ShaderNodeMath")
    ang.operation = "ARCTAN2"
    nt.links.new(dx.outputs["Value"], ang.inputs[0])
    nt.links.new(dz.outputs["Value"], ang.inputs[1])

    abs_ang = nt.nodes.new("ShaderNodeMath")
    abs_ang.operation = "ABSOLUTE"
    nt.links.new(ang.outputs["Value"], abs_ang.inputs[0])

    # Angular sector mask: |theta| < 1.18 rad (~67.6 deg)
    in_sector = nt.nodes.new("ShaderNodeMath")
    in_sector.operation = "LESS_THAN"
    in_sector.inputs[1].default_value = 1.18
    nt.links.new(abs_ang.outputs["Value"], in_sector.inputs[0])

    # Outer arc band: |r - 0.0132| < 0.00042
    arc_d = nt.nodes.new("ShaderNodeMath")
    arc_d.operation = "SUBTRACT"
    arc_d.inputs[1].default_value = 0.0132
    nt.links.new(r_node.outputs["Value"], arc_d.inputs[0])
    arc_abs = nt.nodes.new("ShaderNodeMath")
    arc_abs.operation = "ABSOLUTE"
    nt.links.new(arc_d.outputs["Value"], arc_abs.inputs[0])
    arc_mask = nt.nodes.new("ShaderNodeMath")
    arc_mask.operation = "LESS_THAN"
    arc_mask.inputs[1].default_value = 0.00042
    nt.links.new(arc_abs.outputs["Value"], arc_mask.inputs[0])

    # Inner subtle reference arc: |r - 0.0086| < 0.00028
    in_d = nt.nodes.new("ShaderNodeMath")
    in_d.operation = "SUBTRACT"
    in_d.inputs[1].default_value = 0.0086
    nt.links.new(r_node.outputs["Value"], in_d.inputs[0])
    in_abs = nt.nodes.new("ShaderNodeMath")
    in_abs.operation = "ABSOLUTE"
    nt.links.new(in_d.outputs["Value"], in_abs.inputs[0])
    in_arc_mask = nt.nodes.new("ShaderNodeMath")
    in_arc_mask.operation = "LESS_THAN"
    in_arc_mask.inputs[1].default_value = 0.00028
    nt.links.new(in_abs.outputs["Value"], in_arc_mask.inputs[0])

    # Major radial ticks every 0.275 rad (~15.75 deg) for r in [0.0098, 0.0134]
    tick_freq = nt.nodes.new("ShaderNodeMath")
    tick_freq.operation = "MULTIPLY"
    tick_freq.inputs[1].default_value = 22.848  # 2*pi / 0.275
    nt.links.new(ang.outputs["Value"], tick_freq.inputs[0])
    tick_cos = nt.nodes.new("ShaderNodeMath")
    tick_cos.operation = "COSINE"
    nt.links.new(tick_freq.outputs["Value"], tick_cos.inputs[0])
    tick_ang_ok = nt.nodes.new("ShaderNodeMath")
    tick_ang_ok.operation = "GREATER_THAN"
    tick_ang_ok.inputs[1].default_value = 0.965
    nt.links.new(tick_cos.outputs["Value"], tick_ang_ok.inputs[0])

    r_ge = nt.nodes.new("ShaderNodeMath")
    r_ge.operation = "GREATER_THAN"
    r_ge.inputs[1].default_value = 0.0098
    nt.links.new(r_node.outputs["Value"], r_ge.inputs[0])
    r_le = nt.nodes.new("ShaderNodeMath")
    r_le.operation = "LESS_THAN"
    r_le.inputs[1].default_value = 0.0134
    nt.links.new(r_node.outputs["Value"], r_le.inputs[0])
    r_tick_band = nt.nodes.new("ShaderNodeMath")
    r_tick_band.operation = "MULTIPLY"
    nt.links.new(r_ge.outputs["Value"], r_tick_band.inputs[0])
    nt.links.new(r_le.outputs["Value"], r_tick_band.inputs[1])

    tick_mask = nt.nodes.new("ShaderNodeMath")
    tick_mask.operation = "MULTIPLY"
    nt.links.new(tick_ang_ok.outputs["Value"], tick_mask.inputs[0])
    nt.links.new(r_tick_band.outputs["Value"], tick_mask.inputs[1])

    # Pivot dot at r < 0.0022
    pivot_mask = nt.nodes.new("ShaderNodeMath")
    pivot_mask.operation = "LESS_THAN"
    pivot_mask.inputs[1].default_value = 0.0022
    nt.links.new(r_node.outputs["Value"], pivot_mask.inputs[0])

    comb1 = nt.nodes.new("ShaderNodeMath")
    comb1.operation = "MAXIMUM"
    nt.links.new(arc_mask.outputs["Value"], comb1.inputs[0])
    nt.links.new(in_arc_mask.outputs["Value"], comb1.inputs[1])
    comb2 = nt.nodes.new("ShaderNodeMath")
    comb2.operation = "MAXIMUM"
    nt.links.new(comb1.outputs["Value"], comb2.inputs[0])
    nt.links.new(tick_mask.outputs["Value"], comb2.inputs[1])
    sec_mask = nt.nodes.new("ShaderNodeMath")
    sec_mask.operation = "MULTIPLY"
    nt.links.new(comb2.outputs["Value"], sec_mask.inputs[0])
    nt.links.new(in_sector.outputs["Value"], sec_mask.inputs[1])

    ink_mask = nt.nodes.new("ShaderNodeMath")
    ink_mask.operation = "MAXIMUM"
    nt.links.new(sec_mask.outputs["Value"], ink_mask.inputs[0])
    nt.links.new(pivot_mask.outputs["Value"], ink_mask.inputs[1])

    # Subtle parchment fiber variation
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 260.0
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(geom.outputs["Object"], noise.inputs["Vector"])

    parch = nt.nodes.new("ShaderNodeMix")
    parch.data_type = "RGBA"
    parch.inputs["A"].default_value = (0.64, 0.56, 0.40, 1.0)
    parch.inputs["B"].default_value = (0.76, 0.68, 0.50, 1.0)
    nt.links.new(noise.outputs["Fac"], parch.inputs["Factor"])

    ink_mix = nt.nodes.new("ShaderNodeMix")
    ink_mix.data_type = "RGBA"
    ink_mix.inputs["B"].default_value = (0.09, 0.06, 0.035, 1.0)  # Dark sepia compass ink
    nt.links.new(ink_mask.outputs["Value"], ink_mix.inputs["Factor"])
    nt.links.new(parch.outputs["Result"], ink_mix.inputs["A"])
    nt.links.new(ink_mix.outputs["Result"], bsdf.inputs["Base Color"])

    return mat


def _build_bake_zone_materials() -> dict[str, bpy.types.Material]:
    return {
        "Zone_Mahogany": _build_pbr_zone_material(
            "Zone_Mahogany",
            PBR_SOURCES["mahogany"],
            box_scale=4.5,
            tint_rgba=(0.86, 0.78, 0.74, 1.0),
            metallic=0.0,
            rough_range=(0.56, 0.74),
            bump_strength=0.22,
            bump_scale=110.0,
        ),
        "Zone_Brass": _build_pbr_zone_material(
            "Zone_Brass",
            PBR_SOURCES["brass"],
            box_scale=5.5,
            tint_rgba=(1.08, 1.02, 0.85, 1.0),
            metallic=0.94,
            rough_range=(0.24, 0.36),
            bump_strength=0.14,
            bump_scale=150.0,
        ),
        "Zone_Iron": _build_pbr_zone_material(
            "Zone_Iron",
            PBR_SOURCES["iron"],
            box_scale=5.5,
            tint_rgba=(1.35, 1.40, 1.50, 1.0),
            metallic=0.88,
            rough_range=(0.48, 0.62),
            bump_strength=0.26,
            bump_scale=140.0,
        ),
        "Zone_Leather": _build_pbr_zone_material(
            "Zone_Leather",
            PBR_SOURCES["leather"],
            box_scale=7.0,
            tint_rgba=(0.95, 0.86, 0.80, 1.0),
            metallic=0.0,
            rough_range=(0.66, 0.80),
            bump_strength=0.30,
            bump_scale=180.0,
        ),
        "Zone_Copper": _build_pbr_zone_material(
            "Zone_Copper",
            PBR_SOURCES["copper"],
            box_scale=6.0,
            tint_rgba=(2.30, 1.08, 0.72, 1.0),
            metallic=0.94,
            rough_range=(0.26, 0.38),
            bump_strength=0.14,
            bump_scale=150.0,
        ),
        "Zone_SunGold": _build_pbr_zone_material(
            "Zone_SunGold",
            PBR_SOURCES["sungold"],
            box_scale=6.0,
            tint_rgba=(1.04, 1.02, 0.94, 1.0),
            metallic=0.96,
            rough_range=(0.22, 0.32),
            bump_strength=0.12,
            bump_scale=150.0,
        ),
        "Zone_AmberJewel": _build_pbr_zone_material(
            "Zone_AmberJewel",
            None,
            box_scale=1.0,
            tint_rgba=(0.94, 0.66, 0.19, 1.0),
            metallic=0.0,
            rough_range=(0.20, 0.22),
            emissive=1.0,
            solid_color=(0.94, 0.66, 0.19, 1.0),
        ),
        "Zone_DialFace": _build_dial_face_material(),
        "Zone_Needle": _build_pbr_zone_material(
            "Zone_Needle",
            None,
            box_scale=1.0,
            tint_rgba=(0.73, 0.12, 0.09, 1.0),
            metallic=0.20,
            rough_range=(0.32, 0.36),
            solid_color=(0.73, 0.12, 0.09, 1.0),
        ),
    }


def _prepare_bake_target_and_occluder(
    src_obj: bpy.types.Object, zone_mats: dict[str, bpy.types.Material]
) -> tuple[bpy.types.Object, bpy.types.Object]:
    """
    Split `SK_ObjectScanner_01` into:
      - `BakeTarget`: ONLY MAT[0] components with max(U) <= 1.005 (0 UV overlaps)
      - `AO_ExtraOccluder`: MAT[0] U>1.005 twins + MAT[1]/MAT[2] panels so Cycles AO sees the
        complete 3D hull with ZERO coplanar duplicate faces on `BakeTarget`.
    """
    me = src_obj.data
    vgroups = {vg.index: vg.name for vg in src_obj.vertex_groups}
    v_bone = {}
    for v in me.vertices:
        best = ("handle", 0.0)
        for g in v.groups:
            if g.weight > best[1]:
                best = (vgroups[g.group], g.weight)
        v_bone[v.index] = best[0]

    # Build BakeTarget: populate bm from src_obj.data BEFORE clearing target_obj.data.materials,
    # and assign target_obj.data.materials BEFORE calling bm.to_mesh(target_obj.data) so indices 0..8 stick!
    target_obj = src_obj.copy()
    target_obj.data = src_obj.data.copy()
    target_obj.name = "BakeTarget"
    target_obj.modifiers.clear()
    bpy.context.scene.collection.objects.link(target_obj)

    zone_names = list(zone_mats.keys())
    zone_idx_map = {zname: i for i, zname in enumerate(zone_names)}
    target_obj.data.materials.clear()
    for zname in zone_names:
        target_obj.data.materials.append(zone_mats[zname])

    bm = bmesh.new()
    bm.from_mesh(src_obj.data)
    uv_layer = bm.loops.layers.uv.active
    visited: set[int] = set()
    keep_faces: set[int] = set()
    zone_counts: dict[str, int] = {}

    for f in bm.faces:
        if f.material_index != 0 or f.index in visited:
            continue
        stack = [f]
        comp = []
        visited.add(f.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.material_index == 0 and nf.index not in visited:
                        visited.add(nf.index)
                        stack.append(nf)
        xs = [l.vert.co.x for cf in comp for l in cf.loops]
        ys = [l.vert.co.y for cf in comp for l in cf.loops]
        zs = [l.vert.co.z for cf in comp for l in cf.loops]
        us = [l[uv_layer].uv.x for cf in comp for l in cf.loops]
        vs = [l[uv_layer].uv.y for cf in comp for l in cf.loops]
        bones: dict[str, int] = {}
        for cf in comp:
            for l in cf.loops:
                bn = v_bone[l.vert.index]
                bones[bn] = bones.get(bn, 0) + 1
        dom_bone = max(bones.items(), key=lambda kv: kv[1])[0]

        if max(us) <= 1.005:
            zname = _classify_part(
                dom_bone,
                (min(xs), max(xs)),
                (min(ys), max(ys)),
                (min(zs), max(zs)),
                (min(us), max(us)),
                (min(vs), max(vs)),
            )
            zidx = zone_idx_map[zname]
            zone_counts[zname] = zone_counts.get(zname, 0) + len(comp)
            for cf in comp:
                cf.material_index = zidx
                keep_faces.add(cf.index)

    drop_faces = [f for f in bm.faces if f.index not in keep_faces]
    bmesh.ops.delete(bm, geom=drop_faces, context="FACES")
    bm.to_mesh(target_obj.data)
    bm.free()

    # Keep ONLY UVMap on BakeTarget so BakeTarget bakes cleanly to UV0
    while len(target_obj.data.uv_layers) > 1:
        target_obj.data.uv_layers.remove(target_obj.data.uv_layers[-1])
    target_obj.data.uv_layers[0].active = True
    target_obj.data.uv_layers[0].active_render = True

    print("[ObjectScanner Bake] Zone face counts:", zone_counts)

    # Build AO_ExtraOccluder (complement of keep_faces in original SK_ObjectScanner_01)
    occ_obj = src_obj.copy()
    occ_obj.data = src_obj.data.copy()
    occ_obj.name = "AO_ExtraOccluder"
    occ_obj.modifiers.clear()
    bpy.context.scene.collection.objects.link(occ_obj)

    bm_occ = bmesh.new()
    bm_occ.from_mesh(occ_obj.data)
    uv_occ = bm_occ.loops.layers.uv.active
    vis_occ: set[int] = set()
    rem_faces = []
    for f in bm_occ.faces:
        if f.material_index != 0 or f.index in vis_occ:
            continue
        stack = [f]
        comp = []
        vis_occ.add(f.index)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.material_index == 0 and nf.index not in vis_occ:
                        vis_occ.add(nf.index)
                        stack.append(nf)
        us = [l[uv_occ].uv.x for cf in comp for l in cf.loops]
        if max(us) <= 1.005:
            rem_faces.extend(comp)
    bmesh.ops.delete(bm_occ, geom=rem_faces, context="FACES")
    bm_occ.to_mesh(occ_obj.data)
    bm_occ.free()

    return target_obj, occ_obj


def _make_bake_image(name: str, colorspace: str) -> bpy.types.Image:
    img = bpy.data.images.new(name, width=BAKE_RES, height=BAKE_RES, alpha=True, float_buffer=False)
    img.colorspace_settings.name = colorspace
    return img


def _set_all_bake_targets(zone_mats: dict[str, bpy.types.Material], img: bpy.types.Image) -> None:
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


def _wire_scalar_to_emit(zone_mats: dict[str, bpy.types.Material], val_node_name: str) -> None:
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


def _restore_bsdf_surface(zone_mats: dict[str, bpy.types.Material]) -> None:
    for mat in zone_mats.values():
        nt = mat.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        for lk in list(out.inputs["Surface"].links):
            nt.links.remove(lk)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def _image_to_u8(img: bpy.types.Image) -> np.ndarray:
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((BAKE_RES, BAKE_RES, 4))
    arr = np.clip(arr[::-1, :, :] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    return arr


def _bake_scanner_textures() -> dict[str, Path]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not REF_GLB.exists():
        raise FileNotFoundError(f"Missing reference GLB: {REF_GLB}")
    bpy.ops.import_scene.gltf(filepath=str(REF_GLB))
    for o in list(bpy.data.objects):
        if o.name == "Icosphere":
            bpy.data.objects.remove(o, do_unlink=True)

    src_obj = bpy.data.objects["SK_ObjectScanner_01"]
    zone_mats = _build_bake_zone_materials()
    target_obj, occ_obj = _prepare_bake_target_and_occluder(src_obj, zone_mats)

    src_obj.hide_render = True
    src_obj.hide_viewport = True

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.bake_type = "DIFFUSE"
    scene.render.bake.margin = BAKE_MARGIN
    scene.render.bake.use_clear = True
    scene.render.bake.use_selected_to_active = False

    bpy.ops.object.select_all(action="DESELECT")
    target_obj.select_set(True)
    bpy.context.view_layer.objects.active = target_obj

    # 1. Albedo (sRGB): temporarily zero Metallic so Cycles DIFFUSE bake does NOT darken metals by (1 - Metallic)
    for mat in zone_mats.values():
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Metallic"].default_value = 0.0
    occ_obj.hide_render = True
    img_bc = _make_bake_image("Bake_BC", "sRGB")
    _set_all_bake_targets(zone_mats, img_bc)
    scene.cycles.samples = 16
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bpy.ops.object.bake(type="DIFFUSE")
    for mat in zone_mats.values():
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Metallic"].default_value = mat.node_tree.nodes["FF_BakeMetallic"].outputs[0].default_value
    bc_arr = _image_to_u8(img_bc)
    # Fill transparent unbaked border cleanly with dark mahogany tone
    bg_mask = bc_arr[..., 3] < 128
    bc_rgb = bc_arr[..., :3].copy()
    bc_rgb[bg_mask] = (46, 28, 18)
    bc_path = TEX_OUT_DIR / "T_FF_ObjectScanner_BC.png"
    Image.fromarray(bc_rgb, mode="RGB").save(bc_path)

    # 2. DirectX Tangent-Space Normal (G = -Y)
    img_n = _make_bake_image("Bake_N", "Non-Color")
    _set_all_bake_targets(zone_mats, img_n)
    scene.cycles.samples = 8
    scene.render.bake.normal_space = "TANGENT"
    scene.render.bake.normal_r = "POS_X"
    scene.render.bake.normal_g = "NEG_Y"
    scene.render.bake.normal_b = "POS_Z"
    bpy.ops.object.bake(type="NORMAL")
    n_arr = _image_to_u8(img_n)
    n_rgb = n_arr[..., :3].copy()
    n_rgb[n_arr[..., 3] < 128] = (128, 128, 255)
    n_path = TEX_OUT_DIR / "T_FF_ObjectScanner_N.png"
    Image.fromarray(n_rgb, mode="RGB").save(n_path)

    # 3. Ambient Occlusion (with AO_ExtraOccluder visible so full hull occludes without coplanar overlaps)
    occ_obj.hide_render = False
    img_ao = _make_bake_image("Bake_AO", "Non-Color")
    _set_all_bake_targets(zone_mats, img_ao)
    scene.cycles.samples = 64
    bpy.ops.object.bake(type="AO")
    ao_arr = _image_to_u8(img_ao)
    ao_r = ao_arr[..., 0].astype(np.float32) / 255.0
    ao_r = np.clip(82.0 + (255.0 - 82.0) * ao_r + 0.5, 82.0, 255.0).astype(np.uint8)
    ao_r[ao_arr[..., 3] < 128] = 255
    zero_u8 = np.zeros_like(ao_r)
    ao_path = TEX_OUT_DIR / "T_FF_ObjectScanner_AOMasks.png"
    Image.fromarray(np.dstack([ao_r, zero_u8, zero_u8]), mode="RGB").save(ao_path)

    # 4. Roughness (G channel of ReflectionMap, clamped [56, 224])
    occ_obj.hide_render = True
    img_rough = _make_bake_image("Bake_Rough", "Non-Color")
    _set_all_bake_targets(zone_mats, img_rough)
    scene.cycles.samples = 8
    bpy.ops.object.bake(type="ROUGHNESS")
    rough_arr = _image_to_u8(img_rough)
    rough_g = np.clip(rough_arr[..., 0], 56, 224).astype(np.uint8)
    rough_g[rough_arr[..., 3] < 128] = 140

    # 5. Metallic (R channel of ReflectionMap)
    _wire_scalar_to_emit(zone_mats, "FF_BakeMetallic")
    img_metal = _make_bake_image("Bake_Metal", "Non-Color")
    _set_all_bake_targets(zone_mats, img_metal)
    scene.cycles.samples = 4
    bpy.ops.object.bake(type="EMIT")
    metal_arr = _image_to_u8(img_metal)
    metal_r = metal_arr[..., 0].copy()
    metal_r[metal_arr[..., 3] < 128] = 0

    # 6. EmissiveMask (B channel of ReflectionMap - strictly 255 only on P10 amber jewel)
    _wire_scalar_to_emit(zone_mats, "FF_BakeEmissive")
    img_em = _make_bake_image("Bake_Emissive", "Non-Color")
    _set_all_bake_targets(zone_mats, img_em)
    scene.cycles.samples = 4
    bpy.ops.object.bake(type="EMIT")
    em_arr = _image_to_u8(img_em)
    em_b = np.where((em_arr[..., 3] >= 128) & (em_arr[..., 0] >= 128), np.uint8(255), np.uint8(0))

    _restore_bsdf_surface(zone_mats)

    refl_path = TEX_OUT_DIR / "T_FF_ObjectScanner_Refl.png"
    Image.fromarray(np.dstack([metal_r, rough_g, em_b]), mode="RGB").save(refl_path)

    print(f"[OK] Baked 2048x2048 reskin textures into {TEX_OUT_DIR}")
    return {"bc": bc_path, "n": n_path, "aomasks": ao_path, "refl": refl_path}


def _wire_preview_materials(obj: bpy.types.Object, tex_paths: dict[str, Path]) -> None:
    """Wire the freshly baked UE textures onto SK_ObjectScanner_01's MAT[0], plus preview shaders on MAT[1]/MAT[2]."""
    mats = obj.data.materials

    # MAT[0]: Reskinned ObjectScanner body using exact baked textures
    mat0 = mats[0]
    mat0.name = "MI_FF_ObjectScanner_Preview"
    mat0.use_nodes = True
    nt = mat0.node_tree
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
    mix_ao.inputs["Factor"].default_value = 0.85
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
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.56, 0.10, 1.0)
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

    # MAT[1]: Clear analog meter glass for QA/icon preview
    if len(mats) > 1:
        mat1 = mats[1]
        mat1.name = "GlassMat_Preview"
        mat1.use_nodes = True
        nt1 = mat1.node_tree
        nt1.nodes.clear()
        out1 = nt1.nodes.new("ShaderNodeOutputMaterial")
        bsdf1 = nt1.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf1.inputs["Base Color"].default_value = (0.90, 0.96, 1.0, 1.0)
        bsdf1.inputs["Roughness"].default_value = 0.06
        if "Transmission Weight" in bsdf1.inputs:
            bsdf1.inputs["Transmission Weight"].default_value = 0.90
        bsdf1.inputs["Alpha"].default_value = 0.22
        bsdf1.inputs["IOR"].default_value = 1.48
        nt1.links.new(bsdf1.outputs["BSDF"], out1.inputs["Surface"])

    # MAT[2]: Classic emerald radar screen preview (vanilla-matching screen readout for icon/QA only)
    if len(mats) > 2:
        mat2 = mats[2]
        mat2.name = "ScreenMat_Preview"
        mat2.use_nodes = True
        nt2 = mat2.node_tree
        nt2.nodes.clear()
        out2 = nt2.nodes.new("ShaderNodeOutputMaterial")
        bsdf2 = nt2.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf2.inputs["Base Color"].default_value = (0.02, 0.09, 0.04, 1.0)
        bsdf2.inputs["Roughness"].default_value = 0.42
        if "Specular IOR Level" in bsdf2.inputs:
            bsdf2.inputs["Specular IOR Level"].default_value = 0.15

        tc2 = nt2.nodes.new("ShaderNodeTexCoord")
        sep2 = nt2.nodes.new("ShaderNodeSeparateXYZ")
        nt2.links.new(tc2.outputs["Object"], sep2.inputs["Vector"])

        # Center of ScreenMat is ~(0.004, 0.016, 0.039)
        sx = nt2.nodes.new("ShaderNodeMath")
        sx.operation = "SUBTRACT"
        sx.inputs[1].default_value = 0.004
        nt2.links.new(sep2.outputs["X"], sx.inputs[0])
        sz = nt2.nodes.new("ShaderNodeMath")
        sz.operation = "SUBTRACT"
        sz.inputs[1].default_value = 0.0395
        nt2.links.new(sep2.outputs["Z"], sz.inputs[0])
        sx2 = nt2.nodes.new("ShaderNodeMath")
        sx2.operation = "MULTIPLY"
        nt2.links.new(sx.outputs["Value"], sx2.inputs[0])
        nt2.links.new(sx.outputs["Value"], sx2.inputs[1])
        sz2 = nt2.nodes.new("ShaderNodeMath")
        sz2.operation = "MULTIPLY"
        nt2.links.new(sz.outputs["Value"], sz2.inputs[0])
        nt2.links.new(sz.outputs["Value"], sz2.inputs[1])
        sr2 = nt2.nodes.new("ShaderNodeMath")
        sr2.operation = "ADD"
        nt2.links.new(sx2.outputs["Value"], sr2.inputs[0])
        nt2.links.new(sz2.outputs["Value"], sr2.inputs[1])
        sr = nt2.nodes.new("ShaderNodeMath")
        sr.operation = "SQRT"
        nt2.links.new(sr2.outputs["Value"], sr.inputs[0])

        # Concentric radar rings
        ring_mul = nt2.nodes.new("ShaderNodeMath")
        ring_mul.operation = "MULTIPLY"
        ring_mul.inputs[1].default_value = 720.0
        nt2.links.new(sr.outputs["Value"], ring_mul.inputs[0])
        ring_cos = nt2.nodes.new("ShaderNodeMath")
        ring_cos.operation = "COSINE"
        nt2.links.new(ring_mul.outputs["Value"], ring_cos.inputs[0])
        ring_on = nt2.nodes.new("ShaderNodeMath")
        ring_on.operation = "GREATER_THAN"
        ring_on.inputs[1].default_value = 0.86
        nt2.links.new(ring_cos.outputs["Value"], ring_on.inputs[0])

        em_col = nt2.nodes.new("ShaderNodeMix")
        em_col.data_type = "RGBA"
        em_col.inputs["A"].default_value = (0.04, 0.22, 0.08, 1.0)
        em_col.inputs["B"].default_value = (0.28, 0.95, 0.42, 1.0)
        nt2.links.new(ring_on.outputs["Value"], em_col.inputs["Factor"])

        if "Emission Color" in bsdf2.inputs:
            nt2.links.new(em_col.outputs["Result"], bsdf2.inputs["Emission Color"])
        if "Emission Strength" in bsdf2.inputs:
            bsdf2.inputs["Emission Strength"].default_value = 1.8
        nt2.links.new(bsdf2.outputs["BSDF"], out2.inputs["Surface"])


def _build_preview_and_render(tex_paths: dict[str, Path]) -> None:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    existing = {o.as_pointer() for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=str(REF_GLB))
    new_objs = [o for o in bpy.data.objects if o.as_pointer() not in existing]
    for o in list(new_objs):
        if o.name == "Icosphere":
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        toolkit._link_exclusively(o, export_col)
        if o.type == "ARMATURE":
            o.hide_render = True

    scanner_obj = bpy.data.objects["SK_ObjectScanner_01"]
    _wire_preview_materials(scanner_obj, tex_paths)

    cam_loc = Vector((0.21, 0.38, 0.13))
    target = Vector((0.0, 0.0, 0.02))
    cam_lens = 52.0

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = cam_lens
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in SCANNER_LIGHTS:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
    print(f"[OK] Saved preview blend -> {BLEND_OUT}")

    toolkit.cmd_render_icon(BLEND_OUT, ICON_256, ICON_512)
    mp.render_qa_sheet(BLEND_OUT, QA_OUT, cam_loc, target, cam_lens=cam_lens, samples=48)


def main() -> int:
    tex_paths = _bake_scanner_textures()
    _build_preview_and_render(tex_paths)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
