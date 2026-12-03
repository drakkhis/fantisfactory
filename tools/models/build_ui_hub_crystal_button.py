#!/usr/bin/env python3
"""
Render custom 3D Arcane Aether Crystal UI textures replacing the vanilla HUB
"Big Red Button" and Tier 0 tutorial upgrade mini-buttons:
  - assets/exports/tier00/ui/T_UI_HubCrystal_Inactive.png          (510x560)
  - assets/exports/tier00/ui/T_UI_HubCrystal_Active.png            (510x560)
  - assets/exports/tier00/ui/T_UI_HubCrystal_Hover.png             (510x560)
  - assets/exports/tier00/ui/T_UI_HubTutorialCrystal_Off.png       (134x144)
  - assets/exports/tier00/ui/T_UI_HubTutorialCrystal_Inactive.png  (134x144)
  - assets/exports/tier00/ui/T_UI_HubTutorialCrystal_Active.png    (134x144)
  - assets/exports/tier00/ui/T_UI_HubTutorialCrystal_Hover.png     (134x144)
  - Artifact QA strip: QA_HubCrystalButton.png

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_ui_hub_crystal_button.py
"""

from __future__ import annotations

import math
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

OUT_DIR = REPO_ROOT / "assets" / "exports" / "tier00" / "ui"
QA_ARTIFACT = Path(
    "/home/drakkhis/.gemini/antigravity/brain/40c41280-b826-4364-a142-2be8f5aa94f5/QA_HubCrystalButton.png"
)


# ---------------------------------------------------------------------------
# Procedural Shaders (Brass, Wrought Iron, Obsidian, Faceted Crystal, Runes)
# ---------------------------------------------------------------------------

def _build_metal_shader(
    name: str,
    base_a: tuple[float, float, float, float],
    base_b: tuple[float, float, float, float],
    rough_min: float,
    rough_max: float,
    noise_scale: float,
    bump_strength: float,
    coat_weight: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (540, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)
    bsdf.inputs["Metallic"].default_value = 1.0
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
        bsdf.inputs["Coat Roughness"].default_value = 0.22
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-740, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-500, 100)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.location = (-180, 220)
    mix_col.inputs["A"].default_value = base_a
    mix_col.inputs["B"].default_value = base_b
    nt.links.new(noise.outputs["Fac"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.location = (-180, 0)
    map_r.inputs["To Min"].default_value = rough_min
    map_r.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump_noise = nt.nodes.new("ShaderNodeTexNoise")
    bump_noise.location = (-500, -180)
    bump_noise.inputs["Scale"].default_value = noise_scale * 2.6
    bump_noise.inputs["Detail"].default_value = 10.0
    nt.links.new(tc.outputs["Object"], bump_noise.inputs["Vector"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-140, -180)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.008
    nt.links.new(bump_noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_obsidian_shader() -> bpy.types.Material:
    mat = bpy.data.materials.get("M_UI_ObsidianBed") or bpy.data.materials.new("M_UI_ObsidianBed")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (440, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (160, 0)
    bsdf.inputs["Base Color"].default_value = (0.014, 0.018, 0.028, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.14
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.65

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-620, 0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-380, 0)
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.location = (-120, 0)
    map_r.inputs["To Min"].default_value = 0.18
    map_r.inputs["To Max"].default_value = 0.36
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-120, -180)
    bump.inputs["Strength"].default_value = 0.03
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_crystal_shell_shader() -> bpy.types.Material:
    mat = bpy.data.materials.get("M_UI_ArcaneCrystalShell") or bpy.data.materials.new("M_UI_ArcaneCrystalShell")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (240, 0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["IOR"].default_value = 1.60
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.78
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.92
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
        bsdf.inputs["Coat Roughness"].default_value = 0.035
        bsdf.inputs["Coat IOR"].default_value = 1.68

    # Subtle internal gemstone veining / depth gradient via Object Z + Noise
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-860, 0)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, -40)
    noise.inputs["Scale"].default_value = 7.5
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.58
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Two editable value nodes for state-driven shell tint & emission without losing internal texture
    val_tint_deep = nt.nodes.new("ShaderNodeRGB")
    val_tint_deep.name = "ShellTintDeep"
    val_tint_deep.location = (-560, 260)
    val_tint_deep.outputs["Color"].default_value = (0.04, 0.34, 0.72, 1.0)

    val_tint_bright = nt.nodes.new("ShaderNodeRGB")
    val_tint_bright.name = "ShellTintBright"
    val_tint_bright.location = (-560, 120)
    val_tint_bright.outputs["Color"].default_value = (0.16, 0.78, 0.98, 1.0)

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.location = (-160, 220)
    nt.links.new(noise.outputs["Fac"], mix_col.inputs["Factor"])
    nt.links.new(val_tint_deep.outputs["Color"], mix_col.inputs["A"])
    nt.links.new(val_tint_bright.outputs["Color"], mix_col.inputs["B"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.location = (-160, 20)
    map_r.inputs["To Min"].default_value = 0.035
    map_r.inputs["To Max"].default_value = 0.135
    nt.links.new(noise.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-160, -180)
    bump.inputs["Strength"].default_value = 0.022
    bump.inputs["Distance"].default_value = 0.005
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _build_emissive_core_shader(name: str) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (540, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    bsdf.inputs["Base Color"].default_value = (0.02, 0.10, 0.20, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.25

    # Internal spatial gradient so center of core burns hottest while tips stay rich sapphire
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-720, -100)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-460, -100)
    noise.inputs["Scale"].default_value = 5.0
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    em_deep = nt.nodes.new("ShaderNodeRGB")
    em_deep.name = "EmDeep"
    em_deep.location = (-460, 220)
    em_deep.outputs["Color"].default_value = (0.00, 0.36, 0.92, 1.0)

    em_hot = nt.nodes.new("ShaderNodeRGB")
    em_hot.name = "EmHot"
    em_hot.location = (-460, 70)
    em_hot.outputs["Color"].default_value = (0.04, 0.85, 1.0, 1.0)

    mix_em = nt.nodes.new("ShaderNodeMix")
    mix_em.data_type = "RGBA"
    mix_em.location = (-120, 140)
    nt.links.new(noise.outputs["Fac"], mix_em.inputs["Factor"])
    nt.links.new(em_deep.outputs["Color"], mix_em.inputs["A"])
    nt.links.new(em_hot.outputs["Color"], mix_em.inputs["B"])

    if "Emission Color" in bsdf.inputs:
        nt.links.new(mix_em.outputs["Result"], bsdf.inputs["Emission Color"])
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 3.0

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# Procedural Faceted Crystal & Ornate Talon Geometry Builders
# ---------------------------------------------------------------------------

def _create_crystal_button_dome_bm(
    radius: float = 0.57,
    girdle_z0: float = 0.13,
    girdle_z1: float = 0.20,
    shoulder_z: float = 0.32,
    table_z: float = 0.40,
    apex_z: float = 0.425,
) -> bmesh.types.BMesh:
    """
    Build a wide brilliant-cut octagonal jewel dome sized for an overhead tactile push-button:
    16-facet girdle -> 16 alternating crown star facets -> 8-sided pressable convex table.
    """
    bm = bmesh.new()
    n = 16
    bot_verts = []
    girdle_verts = []
    mid_verts = []
    table_verts = []

    for i in range(n):
        ang = (2.0 * math.pi * i) / n + math.pi / n
        ca, sa = math.cos(ang), math.sin(ang)
        is_main = (i % 2) == 0
        r_b = radius * 0.99
        r_g = radius * (1.0 if is_main else 0.985)
        r_m = radius * (0.76 if is_main else 0.70)
        z_m = shoulder_z + (0.012 if is_main else -0.012)
        bot_verts.append(bm.verts.new((r_b * ca, r_b * sa, girdle_z0)))
        girdle_verts.append(bm.verts.new((r_g * ca, r_g * sa, girdle_z1)))
        mid_verts.append(bm.verts.new((r_m * ca, r_m * sa, z_m)))

    for k in range(8):
        ang = (2.0 * math.pi * (k * 2)) / n + math.pi / n
        r_t = radius * 0.46
        table_verts.append(bm.verts.new((r_t * math.cos(ang), r_t * math.sin(ang), table_z)))

    v_bot_center = bm.verts.new((0.0, 0.0, girdle_z0))
    v_apex = bm.verts.new((0.0, 0.0, apex_z))

    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot_verts[i], bot_verts[j], girdle_verts[j], girdle_verts[i]))
        bm.faces.new((girdle_verts[i], girdle_verts[j], mid_verts[j], mid_verts[i]))
        bm.faces.new((bot_verts[j], bot_verts[i], v_bot_center))

    for k in range(8):
        i0 = k * 2
        i1 = (k * 2 + 1) % n
        i2 = (k * 2 + 2) % n
        t0 = table_verts[k]
        t1 = table_verts[(k + 1) % 8]
        # Crisp brilliant crown star & bezel triangles
        bm.faces.new((mid_verts[i0], mid_verts[i1], t0))
        bm.faces.new((mid_verts[i1], mid_verts[i2], t1))
        bm.faces.new((mid_verts[i1], t1, t0))
        bm.faces.new((t0, t1, v_apex))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _create_arcane_star_bm(
    r_outer: float = 0.34,
    r_inner: float = 0.125,
    z_bot: float = 0.14,
    z_ridge: float = 0.265,
    z_edge: float = 0.175,
    points: int = 8,
) -> bmesh.types.BMesh:
    """Build a sculpted 8-point faceted compass star glyph recessed beneath the crystal button dome."""
    bm = bmesh.new()
    rim_bot = []
    rim_top = []
    for i in range(points * 2):
        ang = (2.0 * math.pi * i) / (points * 2)
        r = r_outer if (i % 2 == 0) else r_inner
        z_t = z_edge if (i % 2 == 0) else (z_edge + 0.025)
        ca, sa = math.cos(ang), math.sin(ang)
        rim_bot.append(bm.verts.new((r * ca, r * sa, z_bot)))
        rim_top.append(bm.verts.new((r * ca, r * sa, z_t)))
    v_bot = bm.verts.new((0.0, 0.0, z_bot))
    v_top = bm.verts.new((0.0, 0.0, z_ridge))
    n = len(rim_bot)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((rim_bot[i], rim_bot[j], rim_top[j], rim_top[i]))
        bm.faces.new((rim_top[i], rim_top[j], v_top))
        bm.faces.new((rim_bot[j], rim_bot[i], v_bot))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _create_low_bezel_prong_bm(angle_rad: float) -> bmesh.types.BMesh:
    """Create a low-profile gothic brass bezel claw hugging the crystal button rim cleanly."""
    ux, uy = math.cos(angle_rad), math.sin(angle_rad)
    tx, ty = -uy, ux

    # Low sculpted bezel bracket gripping the circular crystal cap without vertical spikes
    stations = [
        (0.655, 0.10, 0.055, 0.064),  # Flush seat on inner brass collar
        (0.635, 0.18, 0.048, 0.056),  # Step up outside obsidian travel channel
        (0.585, 0.24, 0.036, 0.046),  # Shoulder over bezel groove
        (0.515, 0.275, 0.024, 0.032), # Tight faceted bezel clasp on crystal crown
    ]

    bm = bmesh.new()
    rings = []
    for rc, zc, hr, ht in stations:
        r_vec = Vector((ux, uy, 0.0))
        t_vec = Vector((tx, ty, 0.0))
        c = Vector((rc * ux, rc * uy, zc))
        pts = [
            c - r_vec * hr - t_vec * ht,
            c + r_vec * hr - t_vec * ht,
            c + r_vec * hr + t_vec * ht,
            c - r_vec * hr + t_vec * ht,
        ]
        rings.append([bm.verts.new(p) for p in pts])

    for k in range(len(rings) - 1):
        r0 = rings[k]
        r1 = rings[k + 1]
        for s in range(4):
            sn = (s + 1) % 4
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ---------------------------------------------------------------------------
# Ornate Brass & Wrought-Iron Socket Assembly
# ---------------------------------------------------------------------------

def _build_crystal_socket_scene() -> dict[str, object]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"

    toolkit._setup_world_hdri(scene)
    if scene.world and scene.world.use_nodes:
        bg = scene.world.node_tree.nodes.get("Background")
        if bg is not None:
            bg.inputs["Strength"].default_value = 0.52

    col_model = toolkit._get_or_create_collection("Crystal_UI_Model")
    col_rig = toolkit._get_or_create_collection("Studio_Rig")

    mat_iron = _build_metal_shader(
        "M_UI_WroughtIron",
        (0.060, 0.066, 0.078, 1.0),
        (0.110, 0.120, 0.138, 1.0),
        0.38,
        0.62,
        11.0,
        0.06,
    )
    mat_brass = _build_metal_shader(
        "M_UI_AntiqueBrass",
        (0.45, 0.29, 0.09, 1.0),
        (0.75, 0.53, 0.20, 1.0),
        0.22,
        0.40,
        9.0,
        0.04,
        coat_weight=0.16,
    )
    mat_obsidian = _build_obsidian_shader()
    mat_shell = _build_crystal_shell_shader()
    mat_core = _build_emissive_core_shader("M_UI_CrystalCore")
    mat_runes = _build_emissive_core_shader("M_UI_CollarRunes")

    # 1. Stepped Wrought-Iron Outer Socket Housing
    bm_flange = mp.bm_cylinder((0.0, 0.0, -0.06), 0.96, 0.18, segments=48, radius2=0.90)
    mp.create_part("Socket_IronFlange", bm_flange, mat_iron, col_model, bevel_width=0.020, bevel_segments=2)

    bm_outer_rim = mp.bm_tube_ring((0.0, 0.0, 0.04), 0.91, 0.77, 0.10, segments=48)
    mp.create_part("Socket_IronCollar", bm_outer_rim, mat_iron, col_model, bevel_width=0.014, bevel_segments=2)

    # 2. Antique Brass Carved Outer Collar Ring & Stepped Inner Lip
    bm_brass_ring = mp.bm_tube_ring((0.0, 0.0, 0.105), 0.82, 0.65, 0.11, segments=48)
    mp.create_part("Socket_BrassRing", bm_brass_ring, mat_brass, col_model, bevel_width=0.016, bevel_segments=2)

    bm_brass_lip = mp.bm_tube_ring((0.0, 0.0, 0.165), 0.68, 0.61, 0.055, segments=48)
    mp.create_part("Socket_BrassInnerLip", bm_brass_lip, mat_brass, col_model, bevel_width=0.010, bevel_segments=2)

    # 3. Dark Obsidian Recessed Button-Travel Groove & Housing Bed
    bm_bed = mp.bm_cylinder((0.0, 0.0, 0.03), 0.63, 0.14, segments=48, radius2=0.615)
    mp.create_part("Socket_ObsidianBed", bm_bed, mat_obsidian, col_model, bevel_width=0.012, bevel_segments=2)

    bm_groove_wall = mp.bm_tube_ring((0.0, 0.0, 0.125), 0.625, 0.585, 0.09, segments=48)
    mp.create_part("Socket_ObsidianGrooveWall", bm_groove_wall, mat_obsidian, col_model, bevel_width=0.008, bevel_segments=1)

    # Tactile Brass Plunger Bezel Seat & Thin Obsidian Recess Ring inside Plunger
    bm_plunger_ring = mp.bm_tube_ring((0.0, 0.0, 0.15), 0.580, 0.520, 0.075, segments=48)
    mp.create_part("Button_PlungerRing", bm_plunger_ring, mat_brass, col_model, bevel_width=0.010, bevel_segments=2)

    # 4. 8 Low-Profile Brass Grip Prongs, 8 Inlaid Glowing Rune Studs & 8 Flange Bolts
    n_claws = 8
    for i in range(n_claws):
        ang = (2.0 * math.pi * i) / n_claws + math.radians(22.5)
        bm_claw = _create_low_bezel_prong_bm(ang)
        obj_claw = mp.create_part(f"Socket_Claw_{i}", bm_claw, mat_brass, col_model, bevel_width=0.008, bevel_segments=2)
        mp.apply_weighted_normals(obj_claw)

        ang_stud = ang + math.pi / n_claws
        sx, sy = math.cos(ang_stud), math.sin(ang_stud)

        bm_rune_bezel = mp.bm_box((0.735 * sx, 0.735 * sy, 0.155), (0.105, 0.105, 0.048), (0.0, 0.0, math.degrees(ang_stud) + 45.0))
        mp.create_part(f"Socket_RuneBezel_{i}", bm_rune_bezel, mat_iron, col_model, bevel_width=0.008, bevel_segments=1)

        bm_rune = mp.bm_box((0.735 * sx, 0.735 * sy, 0.180), (0.068, 0.068, 0.030), (0.0, 0.0, math.degrees(ang_stud) + 45.0))
        mp.create_part(f"Socket_CollarRune_{i}", bm_rune, mat_runes, col_model, bevel_width=0.006, bevel_segments=1)

        bm_bolt = mp.bm_cylinder((0.88 * sx, 0.88 * sy, 0.092), 0.042, 0.036, segments=6)
        mp.create_part(f"Socket_FlangeBolt_{i}", bm_bolt, mat_brass, col_model, bevel_width=0.006, bevel_segments=1)

    # 5. Recessed Arcane Heart Core + Star Compass Glyph + Faceted Jewel Push-Button Cap
    bm_inner_core = _create_crystal_button_dome_bm(
        radius=0.41,
        girdle_z0=0.10,
        girdle_z1=0.15,
        shoulder_z=0.22,
        table_z=0.26,
        apex_z=0.275,
    )
    obj_inner = mp.create_part("Button_CrystalCore", bm_inner_core, mat_core, col_model, bevel_width=0.005, smooth=True, bevel_segments=1, sharp_angle_deg=25.0)
    mp.apply_weighted_normals(obj_inner)

    bm_rune_ring = mp.bm_tube_ring((0.0, 0.0, 0.185), 0.455, 0.405, 0.028, segments=32)
    mp.create_part("Button_CoreHaloRing", bm_rune_ring, mat_runes, col_model, bevel_width=0.004, bevel_segments=1)

    bm_star = _create_arcane_star_bm()
    obj_star = mp.create_part("Button_CoreStarGlyph", bm_star, mat_runes, col_model, bevel_width=0.004, smooth=True, bevel_segments=1, sharp_angle_deg=22.0)
    mp.apply_weighted_normals(obj_star)

    bm_cap = _create_crystal_button_dome_bm(
        radius=0.568,
        girdle_z0=0.13,
        girdle_z1=0.20,
        shoulder_z=0.32,
        table_z=0.40,
        apex_z=0.425,
    )
    obj_cap = mp.create_part("Button_CrystalCap", bm_cap, mat_shell, col_model, bevel_width=0.007, smooth=True, bevel_segments=1, sharp_angle_deg=16.0)
    mp.apply_weighted_normals(obj_cap)

    # 6. Locked Overhead Button Camera (~10 deg tilt) & Three-Point + Interior Glow Lights
    cam_data = bpy.data.cameras.new("Crystal_UI_Camera")
    cam_data.lens = 64.0
    cam_obj = bpy.data.objects.new("Crystal_UI_Camera", cam_data)
    toolkit._link_exclusively(cam_obj, col_rig)
    cam_obj.location = Vector((0.0, -0.78, 4.35))
    toolkit._point_at(cam_obj, Vector((0.0, 0.0, 0.10)))
    scene.camera = cam_obj

    def _add_area_light(name: str, loc: tuple[float, float, float], target: tuple[float, float, float], energy: float, color: tuple[float, float, float], size: float) -> bpy.types.Object:
        ldata = bpy.data.lights.new(name, type="AREA")
        ldata.energy = energy
        ldata.color = color
        ldata.size = size
        lobj = bpy.data.objects.new(name, ldata)
        toolkit._link_exclusively(lobj, col_rig)
        lobj.location = Vector(loc)
        toolkit._point_at(lobj, Vector(target))
        return lobj

    def _add_point_light(name: str, loc: tuple[float, float, float], energy: float, color: tuple[float, float, float], radius: float) -> bpy.types.Object:
        ldata = bpy.data.lights.new(name, type="POINT")
        ldata.energy = energy
        ldata.color = color
        ldata.shadow_soft_size = radius
        lobj = bpy.data.objects.new(name, ldata)
        toolkit._link_exclusively(lobj, col_rig)
        lobj.location = Vector(loc)
        lobj.visible_transmission = False
        lobj.visible_glossy = False
        return lobj

    key_light = _add_area_light("Light_Key", (2.2, -2.6, 4.2), (0.0, 0.0, 0.20), 240.0, (0.94, 0.97, 1.0), 2.0)
    fill_light = _add_area_light("Light_Fill", (-2.8, -1.2, 3.0), (0.0, 0.0, 0.20), 80.0, (0.70, 0.84, 1.0), 2.8)
    rim_light = _add_area_light("Light_Rim", (-1.2, 2.8, 3.8), (0.0, 0.0, 0.20), 185.0, (0.85, 0.95, 1.0), 1.8)
    _add_area_light("Light_BrassWarm", (2.4, 2.0, 2.8), (0.0, 0.0, 0.15), 95.0, (1.0, 0.86, 0.66), 2.2)
    core_pt = _add_point_light("Light_ArcaneCore", (0.0, 0.0, 0.30), 24.0, (0.02, 0.76, 1.0), 0.22)
    collar_pt = _add_point_light("Light_CollarBounce", (0.0, -0.25, 0.55), 14.0, (0.04, 0.76, 1.0), 0.20)

    # 7. Cycles GPU setup
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 12
    scene.cycles.transmission_bounces = 12
    scene.cycles.glossy_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    if hasattr(scene.cycles, "film_transparent_glass"):
        scene.cycles.film_transparent_glass = False

    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    for look_name in ("AgX - Medium High Contrast", "Medium High Contrast", "None"):
        try:
            scene.view_settings.look = look_name
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.05

    return {
        "scene": scene,
        "cam": cam_obj,
        "mat_shell": mat_shell,
        "mat_core": mat_core,
        "mat_runes": mat_runes,
        "key_light": key_light,
        "fill_light": fill_light,
        "rim_light": rim_light,
        "core_pt": core_pt,
        "collar_pt": collar_pt,
    }


def _configure_crystal_state(ctx: dict[str, object], state_cfg: dict[str, object]) -> None:
    mat_shell: bpy.types.Material = ctx["mat_shell"]  # type: ignore[assignment]
    mat_core: bpy.types.Material = ctx["mat_core"]  # type: ignore[assignment]
    mat_runes: bpy.types.Material = ctx["mat_runes"]  # type: ignore[assignment]

    nt_s = mat_shell.node_tree
    bsdf_shell = nt_s.nodes.get("Principled BSDF")
    nt_s.nodes["ShellTintDeep"].outputs["Color"].default_value = state_cfg["shell_deep"]
    nt_s.nodes["ShellTintBright"].outputs["Color"].default_value = state_cfg["shell_bright"]
    bsdf_shell.inputs["Transmission Weight"].default_value = state_cfg["shell_trans"]
    bsdf_shell.inputs["Emission Color"].default_value = state_cfg["shell_em_col"]
    bsdf_shell.inputs["Emission Strength"].default_value = state_cfg["shell_em_str"]

    nt_c = mat_core.node_tree
    bsdf_core = nt_c.nodes.get("Principled BSDF")
    bsdf_core.inputs["Base Color"].default_value = state_cfg["core_base"]
    nt_c.nodes["EmDeep"].outputs["Color"].default_value = state_cfg["core_em_deep"]
    nt_c.nodes["EmHot"].outputs["Color"].default_value = state_cfg["core_em_hot"]
    bsdf_core.inputs["Emission Strength"].default_value = state_cfg["core_em_str"]

    nt_r = mat_runes.node_tree
    bsdf_runes = nt_r.nodes.get("Principled BSDF")
    bsdf_runes.inputs["Base Color"].default_value = state_cfg["rune_base"]
    nt_r.nodes["EmDeep"].outputs["Color"].default_value = state_cfg["rune_em_col"]
    nt_r.nodes["EmHot"].outputs["Color"].default_value = state_cfg["rune_em_col"]
    bsdf_runes.inputs["Emission Strength"].default_value = state_cfg["rune_em_str"]

    ctx["core_pt"].data.energy = state_cfg["core_pt_energy"]  # type: ignore[index, attr-defined]
    ctx["core_pt"].data.color = state_cfg["core_pt_color"]  # type: ignore[index, attr-defined]
    ctx["collar_pt"].data.energy = state_cfg["collar_pt_energy"]  # type: ignore[index, attr-defined]
    ctx["collar_pt"].data.color = state_cfg["collar_pt_color"]  # type: ignore[index, attr-defined]
    ctx["key_light"].data.energy = state_cfg["key_energy"]  # type: ignore[index, attr-defined]
    ctx["rim_light"].data.energy = state_cfg["rim_energy"]  # type: ignore[index, attr-defined]
    ctx["scene"].view_settings.exposure = state_cfg["exposure"]  # type: ignore[index, attr-defined]


# ---------------------------------------------------------------------------
# Post-Processing: Soft Additive Arcane Bloom (Zero Edge Clipping)
# ---------------------------------------------------------------------------

def _apply_safe_crystal_bloom(
    png_path: Path,
    out_path: Path,
    out_size: tuple[int, int],
    bloom_rgba: tuple[float, float, float, float] | None,
    bloom_radius_frac: float = 0.085,
    bloom_intensity: float = 0.0,
) -> tuple[float, float, float, float, bool]:
    """
    Composite a crisp, non-blowing-out arcane outer halo around glowing crystal
    pixels with an elliptical border fade so alpha=0 on all edges.
    Returns (min_x_norm, max_x_norm, min_y_norm, max_y_norm, edge_clipped).
    """
    with Image.open(png_path) as im:
        rgba = im.convert("RGBA")

    if rgba.size != out_size:
        arr = np.asarray(rgba, dtype=np.float32)
        a = arr[:, :, 3:4] / 255.0
        rgb_pm = arr[:, :, :3] * a
        ch_r = Image.fromarray(np.clip(rgb_pm[:, :, 0], 0, 255).astype(np.uint8), mode="L")
        ch_g = Image.fromarray(np.clip(rgb_pm[:, :, 1], 0, 255).astype(np.uint8), mode="L")
        ch_b = Image.fromarray(np.clip(rgb_pm[:, :, 2], 0, 255).astype(np.uint8), mode="L")
        ch_a = Image.fromarray(np.clip(arr[:, :, 3], 0, 255).astype(np.uint8), mode="L")
        r_res = np.asarray(ch_r.resize(out_size, Image.Resampling.LANCZOS), dtype=np.float32)
        g_res = np.asarray(ch_g.resize(out_size, Image.Resampling.LANCZOS), dtype=np.float32)
        b_res = np.asarray(ch_b.resize(out_size, Image.Resampling.LANCZOS), dtype=np.float32)
        a_res = np.asarray(ch_a.resize(out_size, Image.Resampling.LANCZOS), dtype=np.float32)
        pm = np.stack([r_res, g_res, b_res], axis=2)
        mask = a_res > 0.5
        rgb_out = np.zeros((out_size[1], out_size[0], 3), dtype=np.float32)
        rgb_out[mask] = np.clip((pm[mask] * 255.0) / a_res[mask, None], 0.0, 255.0)
        rgba = Image.fromarray(np.dstack([rgb_out.astype(np.uint8), np.clip(a_res, 0, 255).astype(np.uint8)]), mode="RGBA")

    w, h = rgba.size
    arr = np.asarray(rgba, dtype=np.float32) / 255.0

    edge_mask = np.ones((h, w), dtype=np.float32)
    edge_mask[:3, :] = 0.0
    edge_mask[-3:, :] = 0.0
    edge_mask[:, :3] = 0.0
    edge_mask[:, -3:] = 0.0
    arr[:, :, 3] *= edge_mask

    if bloom_rgba is not None and bloom_intensity > 0.0:
        # Bias strictly toward blue-cyan glowing crystal regions (exclude warm brass socket highlights)
        cyan_score = np.clip(arr[:, :, 2] * 0.70 + arr[:, :, 1] * 0.40 - arr[:, :, 0] * 0.45, 0.0, 1.0)
        emissive_mask = np.clip((cyan_score - 0.25) / 0.55, 0.0, 1.0) * arr[:, :, 3]

        blur_px = max(2.0, min(w, h) * bloom_radius_frac)
        glow_img = Image.fromarray(np.clip(emissive_mask * 255.0, 0, 255).astype(np.uint8), mode="L")
        glow_tight = np.asarray(glow_img.filter(ImageFilter.GaussianBlur(radius=blur_px * 0.42)), dtype=np.float32) / 255.0
        glow_wide = np.asarray(glow_img.filter(ImageFilter.GaussianBlur(radius=blur_px)), dtype=np.float32) / 255.0
        glow = np.clip(glow_tight * 0.72 + glow_wide * 0.50, 0.0, 1.0) * bloom_intensity

        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = np.abs((xx + 0.5) / w - 0.5) * 2.0
        ny = np.abs((yy + 0.5) / h - 0.5) * 2.0
        fade_x = np.clip((0.92 - nx) / 0.20, 0.0, 1.0)
        fade_y = np.clip((0.92 - ny) / 0.20, 0.0, 1.0)
        glow *= (fade_x * fade_y) ** 1.6

        br, bg_c, bb, ba = bloom_rgba
        bloom_col = np.array([br, bg_c, bb], dtype=np.float32)
        bloom_a = np.clip(glow * ba, 0.0, 0.78)

        out_a = np.clip(arr[:, :, 3] + bloom_a * (1.0 - arr[:, :, 3]), 0.0, 1.0)
        trans_bg = (1.0 - arr[:, :, 3])[:, :, None]
        out_rgb = np.clip(
            arr[:, :, :3] * arr[:, :, 3:4] + bloom_col[None, None, :] * bloom_a[:, :, None] * trans_bg,
            0.0,
            1.0,
        )
        nonzero = out_a > 1e-4
        unpremul = np.zeros_like(out_rgb)
        unpremul[nonzero] = np.clip(out_rgb[nonzero] / out_a[nonzero, None], 0.0, 1.0)
        opaque = arr[:, :, 3] > 0.96
        unpremul[opaque] = arr[:, :, :3][opaque]
        out_arr = np.dstack([unpremul, out_a])
    else:
        out_arr = arr

    out_u8 = np.clip(np.rint(out_arr * 255.0), 0, 255).astype(np.uint8)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out_u8, mode="RGBA").save(out_path, format="PNG")

    a_u8 = out_u8[:, :, 3]
    ys, xs = np.where(a_u8 > 12)
    clipped = bool(
        (a_u8[0, :] > 12).any()
        or (a_u8[-1, :] > 12).any()
        or (a_u8[:, 0] > 12).any()
        or (a_u8[:, -1] > 12).any()
    )
    if len(xs) == 0:
        return (0.0, 0.0, 0.0, 0.0, clipped)
    return (
        float(xs.min()) / w,
        float(xs.max() + 1) / w,
        float(ys.min()) / h,
        float(ys.max() + 1) / h,
        clipped,
    )


# ---------------------------------------------------------------------------
# QA Contact Sheet Generator
# ---------------------------------------------------------------------------

def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        "/usr/share/fonts/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ):
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def _make_radial_glow(size: tuple[int, int], rgba: tuple[int, int, int, int]) -> Image.Image:
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - w * 0.5) / (w * 0.5)
    dy = (yy - h * 0.5) / (h * 0.5)
    r = np.sqrt(dx * dx + dy * dy)
    falloff = np.clip(1.0 - r, 0.0, 1.0) ** 2.2
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[:, :, 0] = rgba[0]
    arr[:, :, 1] = rgba[1]
    arr[:, :, 2] = rgba[2]
    arr[:, :, 3] = np.clip(falloff * rgba[3], 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


def _build_qa_contact_sheet(rendered_big: dict[str, Path], rendered_tut: dict[str, Path]) -> None:
    QA_ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    bg_col = (43, 46, 52, 255)
    card_col = (34, 37, 43, 255)
    border_col = (84, 90, 102, 255)

    card_w, card_h = 310, 340
    pad = 22
    cols = 4
    top_title_h = 54
    mini_row_h = 180
    w = cols * card_w + (cols + 1) * pad
    h = top_title_h + card_h + 44 + mini_row_h + pad

    sheet = Image.new("RGBA", (w, h), bg_col)
    d = ImageDraw.Draw(sheet)
    font_title = _load_font(22)
    font_label = _load_font(16)
    font_small = _load_font(13)

    d.text((pad, 16), "HUB Arcane Aether Crystal Launch Button - Visual QA (States + HUB Socket Composite)", font=font_title, fill=(238, 234, 224, 255))

    big_cards = [
        ("Dormant (Inactive)", rendered_big["Inactive"], False),
        ("Charged (Active)", rendered_big["Active"], False),
        ("Overcharged (Hover)", rendered_big["Hover"], False),
        ("In-UI Socket Mockup (Active + Glow)", rendered_big["Active"], True),
    ]

    for idx, (label, path, is_mockup) in enumerate(big_cards):
        x0 = pad + idx * (card_w + pad)
        y0 = top_title_h
        if is_mockup:
            d.rounded_rectangle((x0, y0, x0 + card_w, y0 + card_h), radius=12, fill=(38, 41, 46, 255), outline=(228, 134, 42, 255), width=2)
            cx, cy = x0 + card_w // 2, y0 + card_h // 2 - 4
            d.ellipse((cx - 122, cy - 114, cx + 122, cy + 114), fill=(52, 56, 62, 255), outline=(92, 98, 108, 255), width=3)
            d.ellipse((cx - 108, cy - 100, cx + 108, cy + 100), fill=(24, 27, 32, 255), outline=(222, 132, 42, 180), width=2)
            glow = _make_radial_glow((250, 250), (24, 188, 255, 175))
            sheet.alpha_composite(glow, (x0 + (card_w - 250) // 2, y0 + 28))
        else:
            d.rounded_rectangle((x0, y0, x0 + card_w, y0 + card_h), radius=12, fill=card_col, outline=border_col, width=2)

        with Image.open(path) as im:
            c_im = im.convert("RGBA").resize((255, 280), Image.Resampling.LANCZOS)
        sheet.alpha_composite(c_im, (x0 + (card_w - 255) // 2, y0 + 26))
        d.text((x0 + 14, y0 + card_h + 10), label, font=font_label, fill=(234, 230, 220, 255))

    y_mini = top_title_h + card_h + 46
    d.text((pad, y_mini), "Tier 0 Tutorial Upgrade Mini-Crystals (2x 134x144 + 1x 67x72 actual UI size):", font=font_label, fill=(215, 220, 230, 255))

    tut_keys = ("Off", "Inactive", "Active", "Hover")
    sub_w = card_w
    for idx, short_lbl in enumerate(tut_keys):
        x0 = pad + idx * (sub_w + pad)
        y0 = y_mini + 28
        d.rounded_rectangle((x0, y0, x0 + sub_w, y0 + 136), radius=10, fill=card_col, outline=border_col, width=2)
        with Image.open(rendered_tut[short_lbl]) as im:
            im2x = im.convert("RGBA")
            im1x = im2x.resize((67, 72), Image.Resampling.LANCZOS)
        sheet.alpha_composite(im2x.resize((112, 120), Image.Resampling.LANCZOS), (x0 + 18, y0 + 8))
        sheet.alpha_composite(im1x, (x0 + 150, y0 + 32))
        d.text((x0 + 225, y0 + 48), short_lbl, font=font_label, fill=(234, 230, 220, 255))
        d.text((x0 + 225, y0 + 70), "67x72 px", font=font_small, fill=(165, 175, 190, 255))

    sheet.save(QA_ARTIFACT, format="PNG")
    print(f"[OK] Saved QA contact sheet -> {QA_ARTIFACT}")


# ---------------------------------------------------------------------------
# Main Render Pipeline
# ---------------------------------------------------------------------------

def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ctx = _build_crystal_socket_scene()
    scene: bpy.types.Scene = ctx["scene"]  # type: ignore[assignment]
    cam: bpy.types.Object = ctx["cam"]  # type: ignore[assignment]

    states: dict[str, dict[str, object]] = {
        "Off": {
            "shell_deep": (0.06, 0.08, 0.12, 1.0),
            "shell_bright": (0.14, 0.18, 0.25, 1.0),
            "shell_trans": 0.42,
            "shell_em_col": (0.01, 0.02, 0.04, 1.0),
            "shell_em_str": 0.0,
            "core_base": (0.02, 0.03, 0.05, 1.0),
            "core_em_deep": (0.01, 0.02, 0.04, 1.0),
            "core_em_hot": (0.01, 0.02, 0.04, 1.0),
            "core_em_str": 0.0,
            "rune_base": (0.06, 0.07, 0.09, 1.0),
            "rune_em_col": (0.01, 0.02, 0.03, 1.0),
            "rune_em_str": 0.0,
            "core_pt_energy": 0.0,
            "core_pt_color": (0.2, 0.5, 0.8),
            "collar_pt_energy": 0.0,
            "collar_pt_color": (0.2, 0.5, 0.8),
            "key_energy": 185.0,
            "rim_energy": 145.0,
            "exposure": -0.05,
            "bloom_rgba": None,
            "bloom_intensity": 0.0,
        },
        "Inactive": {
            "shell_deep": (0.08, 0.16, 0.30, 1.0),
            "shell_bright": (0.20, 0.34, 0.52, 1.0),
            "shell_trans": 0.65,
            "shell_em_col": (0.02, 0.10, 0.22, 1.0),
            "shell_em_str": 0.02,
            "core_base": (0.03, 0.08, 0.16, 1.0),
            "core_em_deep": (0.02, 0.16, 0.42, 1.0),
            "core_em_hot": (0.05, 0.28, 0.58, 1.0),
            "core_em_str": 0.24,
            "rune_base": (0.08, 0.16, 0.26, 1.0),
            "rune_em_col": (0.04, 0.20, 0.44, 1.0),
            "rune_em_str": 0.15,
            "core_pt_energy": 5.0,
            "core_pt_color": (0.18, 0.52, 0.88),
            "collar_pt_energy": 3.5,
            "collar_pt_color": (0.18, 0.52, 0.88),
            "key_energy": 235.0,
            "rim_energy": 185.0,
            "exposure": 0.04,
            "bloom_rgba": None,
            "bloom_intensity": 0.0,
        },
        "Active": {
            # Deep rich cerulean-sapphire outer crystal with vibrant cyan-turquoise faceted heart
            "shell_deep": (0.02, 0.24, 0.64, 1.0),
            "shell_bright": (0.08, 0.68, 0.96, 1.0),
            "shell_trans": 0.78,
            "shell_em_col": (0.00, 0.34, 0.72, 1.0),
            "shell_em_str": 0.08,
            "core_base": (0.01, 0.36, 0.80, 1.0),
            "core_em_deep": (0.00, 0.38, 0.92, 1.0),
            "core_em_hot": (0.02, 0.86, 1.0, 1.0),
            "core_em_str": 2.6,
            "rune_base": (0.02, 0.45, 0.88, 1.0),
            "rune_em_col": (0.02, 0.78, 1.0, 1.0),
            "rune_em_str": 2.6,
            "core_pt_energy": 28.0,
            "core_pt_color": (0.02, 0.78, 1.0),
            "collar_pt_energy": 18.0,
            "collar_pt_color": (0.04, 0.76, 1.0),
            "key_energy": 230.0,
            "rim_energy": 185.0,
            "exposure": 0.00,
            "bloom_rgba": (0.04, 0.78, 1.0, 0.65),
            "bloom_intensity": 0.44,
        },
        "Hover": {
            # Overcharged brilliant aqua-cyan glow while keeping top jewel facets & compass star sharp
            "shell_deep": (0.04, 0.44, 0.88, 1.0),
            "shell_bright": (0.20, 0.88, 1.0, 1.0),
            "shell_trans": 0.80,
            "shell_em_col": (0.03, 0.58, 0.98, 1.0),
            "shell_em_str": 0.14,
            "core_base": (0.04, 0.64, 0.98, 1.0),
            "core_em_deep": (0.00, 0.56, 1.0, 1.0),
            "core_em_hot": (0.18, 0.92, 1.0, 1.0),
            "core_em_str": 3.4,
            "rune_base": (0.10, 0.76, 1.0, 1.0),
            "rune_em_col": (0.18, 0.92, 1.0, 1.0),
            "rune_em_str": 4.4,
            "core_pt_energy": 34.0,
            "core_pt_color": (0.12, 0.86, 1.0),
            "collar_pt_energy": 26.0,
            "collar_pt_color": (0.12, 0.86, 1.0),
            "key_energy": 260.0,
            "rim_energy": 220.0,
            "exposure": 0.02,
            "bloom_rgba": (0.22, 0.90, 1.0, 0.82),
            "bloom_intensity": 0.68,
        },
    }

    rendered_big: dict[str, Path] = {}
    rendered_tut: dict[str, Path] = {}

    with tempfile.TemporaryDirectory(prefix="ff_crystal_ui_") as tmpdir_str:
        tmpdir = Path(tmpdir_str)

        # 1. Big Launch Crystal Button States (510x560, top-down button camera with >= 6% margins)
        cam.location = Vector((0.0, -0.78, 4.35))
        toolkit._point_at(cam, Vector((0.0, 0.0, 0.10)))
        cam.data.lens = 64.0
        scene.render.resolution_x = 510
        scene.render.resolution_y = 560
        scene.render.resolution_percentage = 100

        for state_name in ("Inactive", "Active", "Hover"):
            cfg = states[state_name]
            _configure_crystal_state(ctx, cfg)
            raw_path = tmpdir / f"big_{state_name}.png"
            out_path = OUT_DIR / f"T_UI_HubCrystal_{state_name}.png"
            scene.render.filepath = str(raw_path)
            bpy.ops.render.render(write_still=True)
            bounds = _apply_safe_crystal_bloom(
                raw_path,
                out_path,
                (510, 560),
                cfg["bloom_rgba"],  # type: ignore[arg-type]
                bloom_radius_frac=0.075,
                bloom_intensity=float(cfg["bloom_intensity"]),  # type: ignore[arg-type]
            )
            rendered_big[state_name] = out_path
            print(f"[OK] Big {state_name} -> {out_path.name} bounds={tuple(round(v, 3) for v in bounds[:4])} clipped={bounds[4]}")

        # 2. Tier 0 Tutorial Upgrade Mini-Button States (render 2x = 268x288, downsample -> 134x144)
        cam.location = Vector((0.0, -0.72, 4.10))
        toolkit._point_at(cam, Vector((0.0, 0.0, 0.10)))
        cam.data.lens = 64.0
        scene.render.resolution_x = 268
        scene.render.resolution_y = 288

        for state_name in ("Off", "Inactive", "Active", "Hover"):
            cfg = states[state_name]
            _configure_crystal_state(ctx, cfg)
            if state_name == "Active":
                nt_r = ctx["mat_runes"].node_tree  # type: ignore[attr-defined]
                bsdf_runes = nt_r.nodes.get("Principled BSDF")
                nt_r.nodes["EmDeep"].outputs["Color"].default_value = (1.0, 0.65, 0.14, 1.0)
                nt_r.nodes["EmHot"].outputs["Color"].default_value = (1.0, 0.72, 0.18, 1.0)
                bsdf_runes.inputs["Emission Strength"].default_value = 3.2
            raw_path = tmpdir / f"tut_{state_name}.png"
            out_path = OUT_DIR / f"T_UI_HubTutorialCrystal_{state_name}.png"
            scene.render.filepath = str(raw_path)
            bpy.ops.render.render(write_still=True)
            bounds = _apply_safe_crystal_bloom(
                raw_path,
                out_path,
                (134, 144),
                cfg["bloom_rgba"],  # type: ignore[arg-type]
                bloom_radius_frac=0.085,
                bloom_intensity=float(cfg["bloom_intensity"]) * 0.85,  # type: ignore[arg-type]
            )
            rendered_tut[state_name] = out_path
            print(f"[OK] Tut {state_name} -> {out_path.name} bounds={tuple(round(v, 3) for v in bounds[:4])} clipped={bounds[4]}")

    _build_qa_contact_sheet(rendered_big, rendered_tut)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
