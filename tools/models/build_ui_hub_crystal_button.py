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

def _create_faceted_crystal_bm(
    radius: float,
    height: float,
    sides: int = 6,
    taper: float = 0.78,
    crown_frac: float = 0.34,
    skew: tuple[float, float] = (0.04, 0.03),
    asymmetry_seed: int = 0,
) -> bmesh.types.BMesh:
    """Build a crisp faceted hexagonal crystal spire with pyramidal point and beveled ridges."""
    bm = bmesh.new()
    base_z = 0.0
    shoulder_z = height * (1.0 - crown_frac)
    apex_z = height

    rng_offsets = []
    for i in range(sides):
        angle_jit = 0.08 * math.sin(i * 2.3 + asymmetry_seed * 1.7)
        rad_jit = 1.0 + 0.10 * math.cos(i * 1.9 + asymmetry_seed * 2.1)
        sh_jit = shoulder_z + height * 0.045 * math.sin(i * 1.7 + asymmetry_seed * 3.1)
        rng_offsets.append((angle_jit, rad_jit, sh_jit))

    bottom_verts = []
    shoulder_verts = []
    for i in range(sides):
        aj, rj, shz = rng_offsets[i]
        ang = (2.0 * math.pi * i) / sides + aj
        rb = radius * rj
        rs = radius * taper * rj
        vb = bm.verts.new((rb * math.cos(ang), rb * math.sin(ang), base_z))
        vs = bm.verts.new((
            rs * math.cos(ang) + skew[0] * 0.45,
            rs * math.sin(ang) + skew[1] * 0.45,
            shz,
        ))
        bottom_verts.append(vb)
        shoulder_verts.append(vs)

    v_base_center = bm.verts.new((0.0, 0.0, base_z))
    v_apex = bm.verts.new((skew[0], skew[1], apex_z))

    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((bottom_verts[i], bottom_verts[j], shoulder_verts[j], shoulder_verts[i]))
        bm.faces.new((shoulder_verts[i], shoulder_verts[j], v_apex))
        bm.faces.new((bottom_verts[j], bottom_verts[i], v_base_center))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _create_curved_brass_claw_bm(angle_rad: float) -> bmesh.types.BMesh:
    """Create a single continuous lofted gothic brass claw talon gripping the crystal bed."""
    ux, uy = math.cos(angle_rad), math.sin(angle_rad)
    tx, ty = -uy, ux

    # Profile stations: (radial_center, z, radial_half_thick, tang_half_width)
    stations = [
        (0.72, 0.08, 0.075, 0.068),  # Solid plinth seated into brass collar
        (0.69, 0.22, 0.056, 0.055),  # Shoulder step
        (0.58, 0.41, 0.042, 0.044),  # Inward curve knee
        (0.45, 0.56, 0.030, 0.034),  # Clasping blade
        (0.36, 0.65, 0.014, 0.016),  # Chiseled claw tip
    ]

    bm = bmesh.new()
    rings = []
    for rc, zc, hr, ht in stations:
        r_vec = Vector((ux, uy, 0.0))
        t_vec = Vector((tx, ty, 0.0))
        c = Vector((rc * ux, rc * uy, zc))
        # Octagonal-chamfered rectangular section for crisp highlights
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


def _add_crystal_unit(
    name: str,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
    radius: float,
    height: float,
    sides: int,
    taper: float,
    crown_frac: float,
    skew: tuple[float, float],
    seed: int,
    shell_mat: bpy.types.Material,
    core_mat: bpy.types.Material,
    col: bpy.types.Collection,
    include_core: bool = True,
) -> tuple[bpy.types.Object, bpy.types.Object | None]:
    bm_shell = _create_faceted_crystal_bm(radius, height, sides, taper, crown_frac, skew, seed)
    obj_shell = mp.create_part(
        name,
        bm_shell,
        shell_mat,
        col,
        bevel_width=0.010,
        smooth=True,
        bevel_segments=1,
        sharp_angle_deg=22.0,
    )
    obj_shell.location = Vector(loc)
    obj_shell.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    mp.apply_weighted_normals(obj_shell)

    obj_core = None
    if include_core:
        bm_core = _create_faceted_crystal_bm(
            radius * 0.44,
            height * 0.64,
            sides,
            taper,
            crown_frac,
            (skew[0] * 0.55, skew[1] * 0.55),
            seed + 11,
        )
        obj_core = mp.create_part(
            f"{name}_Core",
            bm_core,
            core_mat,
            col,
            bevel_width=0.004,
            smooth=True,
            bevel_segments=1,
            sharp_angle_deg=35.0,
        )
        obj_core.location = Vector(loc) + Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix() @ Vector((0.0, 0.0, height * 0.10))
        obj_core.rotation_euler = obj_shell.rotation_euler.copy()

    return obj_shell, obj_core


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

    # 1. Stepped Wrought-Iron Outer Socket Flange
    bm_flange = mp.bm_cylinder((0.0, 0.0, -0.10), 0.95, 0.18, segments=48, radius2=0.88)
    mp.create_part("Socket_IronFlange", bm_flange, mat_iron, col_model, bevel_width=0.022, bevel_segments=2)

    bm_outer_rim = mp.bm_tube_ring((0.0, 0.0, 0.00), 0.90, 0.77, 0.10, segments=48)
    mp.create_part("Socket_IronCollar", bm_outer_rim, mat_iron, col_model, bevel_width=0.015, bevel_segments=2)

    # 2. Antique Brass Carved Inner Collar Ring
    bm_brass_ring = mp.bm_tube_ring((0.0, 0.0, 0.075), 0.81, 0.60, 0.11, segments=48)
    mp.create_part("Socket_BrassRing", bm_brass_ring, mat_brass, col_model, bevel_width=0.018, bevel_segments=2)

    bm_brass_lip = mp.bm_tube_ring((0.0, 0.0, 0.135), 0.67, 0.56, 0.06, segments=48)
    mp.create_part("Socket_BrassInnerLip", bm_brass_lip, mat_brass, col_model, bevel_width=0.010, bevel_segments=2)

    # 3. Dark Obsidian Crystal Bed inside the Socket
    bm_bed = mp.bm_cylinder((0.0, 0.0, 0.02), 0.61, 0.14, segments=36, radius2=0.58)
    mp.create_part("Socket_ObsidianBed", bm_bed, mat_obsidian, col_model, bevel_width=0.014, bevel_segments=2)

    # 4. 8 Unified Curved Brass Claws & 8 Inlaid Glowing Rune Gems
    n_claws = 8
    for i in range(n_claws):
        ang = (2.0 * math.pi * i) / n_claws + math.radians(15.0)
        bm_claw = _create_curved_brass_claw_bm(ang)
        obj_claw = mp.create_part(f"Socket_Claw_{i}", bm_claw, mat_brass, col_model, bevel_width=0.010, bevel_segments=2)
        mp.apply_weighted_normals(obj_claw)

        ang_stud = ang + math.pi / n_claws
        sx, sy = math.cos(ang_stud), math.sin(ang_stud)

        bm_rune_bezel = mp.bm_box((0.72 * sx, 0.72 * sy, 0.13), (0.105, 0.105, 0.05), (0.0, 0.0, math.degrees(ang_stud) + 45.0))
        mp.create_part(f"Socket_RuneBezel_{i}", bm_rune_bezel, mat_iron, col_model, bevel_width=0.008, bevel_segments=1)

        bm_rune = mp.bm_box((0.72 * sx, 0.72 * sy, 0.155), (0.068, 0.068, 0.032), (0.0, 0.0, math.degrees(ang_stud) + 45.0))
        mp.create_part(f"Socket_CollarRune_{i}", bm_rune, mat_runes, col_model, bevel_width=0.006, bevel_segments=1)

        bm_bolt = mp.bm_cylinder((0.88 * sx, 0.88 * sy, 0.052), 0.042, 0.035, segments=6)
        mp.create_part(f"Socket_FlangeBolt_{i}", bm_bolt, mat_brass, col_model, bevel_width=0.006, bevel_segments=1)

    # 5. Faceted Arcane Crystal Cluster
    _add_crystal_unit(
        "Crystal_MainSpire",
        loc=(0.0, 0.0, 0.04),
        rot_deg=(3.0, -2.5, 14.0),
        radius=0.39,
        height=1.78,
        sides=6,
        taper=0.77,
        crown_frac=0.33,
        skew=(0.035, 0.025),
        seed=1,
        shell_mat=mat_shell,
        core_mat=mat_core,
        col=col_model,
        include_core=True,
    )

    shard_specs = [
        ((-0.27, -0.20), (22.0, -18.0, 32.0), 0.21, 1.06, 6, 3),
        ((0.28, -0.18), (20.0, 21.0, -18.0), 0.19, 0.94, 5, 5),
        ((0.18, 0.27), (-23.0, 17.0, 48.0), 0.20, 1.02, 6, 7),
        ((-0.24, 0.22), (-18.0, -22.0, 12.0), 0.18, 0.86, 5, 9),
        ((0.02, -0.34), (28.0, 2.0, 8.0), 0.16, 0.74, 5, 11),
        ((-0.34, 0.02), (4.0, -29.0, 25.0), 0.15, 0.68, 6, 13),
    ]
    for idx, (xy, rot_d, rad, hgt, sides, seed) in enumerate(shard_specs):
        _add_crystal_unit(
            f"Crystal_Shard_{idx}",
            loc=(xy[0], xy[1], 0.06),
            rot_deg=rot_d,
            radius=rad,
            height=hgt,
            sides=sides,
            taper=0.75,
            crown_frac=0.36,
            skew=(0.015, 0.015),
            seed=seed,
            shell_mat=mat_shell,
            core_mat=mat_core,
            col=col_model,
            include_core=(hgt >= 0.88),
        )

    for idx in range(5):
        ang = (2.0 * math.pi * idx) / 5.0 + 0.42
        _add_crystal_unit(
            f"Crystal_MicroChip_{idx}",
            loc=(0.38 * math.cos(ang), 0.38 * math.sin(ang), 0.08),
            rot_deg=(30.0 * math.sin(ang), -30.0 * math.cos(ang), math.degrees(ang)),
            radius=0.095,
            height=0.44,
            sides=5,
            taper=0.72,
            crown_frac=0.42,
            skew=(0.0, 0.0),
            seed=20 + idx,
            shell_mat=mat_shell,
            core_mat=mat_core,
            col=col_model,
            include_core=False,
        )

    # 6. Locked Studio Camera & Three-Point + Interior Glow Lights
    cam_data = bpy.data.cameras.new("Crystal_UI_Camera")
    cam_data.lens = 64.0
    cam_obj = bpy.data.objects.new("Crystal_UI_Camera", cam_data)
    toolkit._link_exclusively(cam_obj, col_rig)
    cam_obj.location = Vector((0.38, -4.35, 3.65))
    toolkit._point_at(cam_obj, Vector((0.0, 0.0, 0.56)))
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
        # Prevent Cycles from rendering an artificial spherical bulb inside refractive crystal facets;
        # the faceted inner core mesh provides real crystal heart refraction instead.
        lobj.visible_transmission = False
        lobj.visible_glossy = False
        return lobj

    key_light = _add_area_light("Light_Key", (2.6, -2.8, 4.0), (0.0, 0.0, 0.65), 240.0, (0.94, 0.97, 1.0), 2.0)
    fill_light = _add_area_light("Light_Fill", (-3.2, -1.6, 2.2), (0.0, 0.0, 0.55), 80.0, (0.70, 0.84, 1.0), 2.8)
    rim_light = _add_area_light("Light_Rim", (-1.4, 3.2, 3.4), (0.0, 0.0, 0.75), 185.0, (0.85, 0.95, 1.0), 1.8)
    _add_area_light("Light_BrassWarm", (2.5, 2.2, 2.0), (0.0, 0.0, 0.25), 95.0, (1.0, 0.86, 0.66), 2.2)
    core_pt = _add_point_light("Light_ArcaneCore", (0.0, 0.0, 0.76), 24.0, (0.02, 0.76, 1.0), 0.25)
    collar_pt = _add_point_light("Light_CollarBounce", (0.0, -0.35, 0.40), 14.0, (0.04, 0.76, 1.0), 0.20)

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
            cx, cy = x0 + card_w // 2, y0 + int(card_h * 0.62)
            d.ellipse((cx - 118, cy - 72, cx + 118, cy + 72), fill=(52, 56, 62, 255), outline=(92, 98, 108, 255), width=3)
            d.ellipse((cx - 98, cy - 58, cx + 98, cy + 58), fill=(24, 27, 32, 255), outline=(222, 132, 42, 180), width=2)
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
            # Overcharged brilliant aqua-cyan heart while keeping facet ridges and cobalt rim legible
            "shell_deep": (0.06, 0.46, 0.88, 1.0),
            "shell_bright": (0.28, 0.90, 1.0, 1.0),
            "shell_trans": 0.80,
            "shell_em_col": (0.04, 0.62, 0.98, 1.0),
            "shell_em_str": 0.24,
            "core_base": (0.05, 0.68, 0.98, 1.0),
            "core_em_deep": (0.02, 0.68, 1.0, 1.0),
            "core_em_hot": (0.38, 0.96, 1.0, 1.0),
            "core_em_str": 5.4,
            "rune_base": (0.12, 0.78, 1.0, 1.0),
            "rune_em_col": (0.24, 0.94, 1.0, 1.0),
            "rune_em_str": 5.2,
            "core_pt_energy": 56.0,
            "core_pt_color": (0.16, 0.88, 1.0),
            "collar_pt_energy": 32.0,
            "collar_pt_color": (0.16, 0.88, 1.0),
            "key_energy": 270.0,
            "rim_energy": 225.0,
            "exposure": 0.05,
            "bloom_rgba": (0.28, 0.92, 1.0, 0.85),
            "bloom_intensity": 0.78,
        },
    }

    rendered_big: dict[str, Path] = {}
    rendered_tut: dict[str, Path] = {}

    with tempfile.TemporaryDirectory(prefix="ff_crystal_ui_") as tmpdir_str:
        tmpdir = Path(tmpdir_str)

        # 1. Big Launch Crystal States (510x560, pixel-locked camera with >= 5% margins)
        cam.location = Vector((0.38, -4.35, 3.65))
        toolkit._point_at(cam, Vector((0.0, 0.0, 0.56)))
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

        # 2. Tier 0 Tutorial Upgrade Mini-Crystal States (render 2x = 268x288, downsample -> 134x144)
        cam.location = Vector((0.36, -3.95, 3.30))
        toolkit._point_at(cam, Vector((0.0, 0.0, 0.56)))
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
