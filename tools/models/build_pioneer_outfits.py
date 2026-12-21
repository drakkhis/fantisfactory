#!/usr/bin/env python3
"""
Phase 3: Four Selectable Modular 3D Fantasy Outfits skinned directly to
Satisfactory's SK_Pioneer_01 skeleton (Character_Skeleton) for UE5
SetLeaderPoseComponent(Player->Get3PMesh()) animation parity.

Outfits (each split into clean modular skeletal slots for smart equipment hiding):
  1. GuildApprentice    -> Body (pauldrons, mantle, utility belt, pouches, scroll, lantern) + Cloak
  2. SteampunkArtificer -> Body (brass/copper gear pauldrons, bandolier, vials, tool belt, cuffs) + Cloak + Greaves
  3. IroncladKnight     -> Body (forged plate pauldrons, gorget, breastplate, vambraces, tasset belt) + Cloak + Greaves
  4. ArcaneArchmage     -> Body (sapphire & Sun-Gold winged pauldrons, high collar, rune cuffs, grimoire belt) + Cloak

Exports:
  - FBX:   assets/exports/pioneer/outfits/SK_FF_Outfit_<Style>_<Slot>.fbx
  - Blend: assets/blender/pioneer/outfits/SK_FF_Outfit_<Style>.blend
  - QA:    assets/exports/pioneer/qa/QA_Outfits_All4.png (full Pioneer + matching Phase 2 helmets!)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_pioneer_outfits.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

PIONEER_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Character"
    / "Player"
    / "Mesh"
    / "SK_Pioneer_01.glb"
)
PIONEER_TEX_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "pioneer"
GLOVE_TEX_DIR = REPO_ROOT / "assets" / "textures" / "ue_ready" / "equipment" / "artificer_gloves"
HELMET_BLEND_DIR = REPO_ROOT / "assets" / "blender" / "pioneer" / "helmets"

EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "outfits"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "pioneer" / "outfits"
QA_DIR = REPO_ROOT / "assets" / "exports" / "pioneer" / "qa"

for _d in (EXPORT_DIR, BLEND_DIR, QA_DIR):
    _d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Material & Scene Setup (5-ShaderMapHash compliant!)
# ---------------------------------------------------------------------------
def _load_outfit_materials() -> dict[str, bpy.types.Material]:
    mats = mp.ensure_t9_materials()
    custom_dir = REPO_ROOT / "assets" / "textures" / "custom"
    cloth_specs = {
        "M_FF_Cloth_CrimsonVelvet": ("cloth_crimson_velvet", "T_FF_Cloth_CrimsonVelvet"),
        "M_FF_Cloth_ArcaneIndigo": ("cloth_arcane_indigo", "T_FF_Cloth_ArcaneIndigo"),
        "M_FF_Cloth_CharcoalWool": ("cloth_charcoal_wool", "T_FF_Cloth_CharcoalWool"),
        "M_FF_Cloth_ForestWool": ("cloth_forest_wool", "T_FF_Cloth_ForestWool"),
        "M_FF_Cloth_CreamFur": ("cloth_cream_fur", "T_FF_Cloth_CreamFur"),
    }
    for mname, (folder, prefix) in cloth_specs.items():
        if mname not in mats:
            d = custom_dir / folder
            mats[mname] = toolkit._build_pbr_material_from_paths(
                mname,
                d / f"{prefix}_BaseColor.png",
                d / f"{prefix}_NormalDX.png",
                d / f"{prefix}_ORM.png",
            )
    return mats


def _setup_pioneer_scene() -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Collection, dict[str, bpy.types.Material]]:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = bpy.data.collections.get("Export_Model")
    if col is None:
        col = bpy.data.collections.new("Export_Model")
        bpy.context.scene.collection.children.link(col)
    for o in list(col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    mats = _load_outfit_materials()

    # Import SK_Pioneer_01.glb to get the EXACT 75-bone Character_Skeleton armature & body ref
    bpy.ops.import_scene.gltf(filepath=str(PIONEER_GLB))
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    # CRITICAL for UE5 FBX importer: naming the Armature object "Armature" strips the wrapper
    # so UE5's top bone is "root" -> exact 1:1 bone-name match with SK_Pioneer_01!
    arm.name = "Armature"
    pioneer = bpy.data.objects["SK_Pioneer_01"]
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o != pioneer and o.name == "Icosphere":
            bpy.data.objects.remove(o, do_unlink=True)

    # Wire Phase 1 baked textures onto SK_Pioneer_01 for full-body QA strips!
    _wire_pioneer_preview(pioneer)
    return arm, pioneer, col, mats


def _wire_pioneer_preview(pioneer: bpy.types.Object) -> None:
    def _slot(mat, bc, n, mrea, em_col=(1.0, 0.72, 0.25, 1.0), em_str=0.0):
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        t_bc = nt.nodes.new("ShaderNodeTexImage")
        t_bc.image = bpy.data.images.load(str(bc), check_existing=True)
        t_bc.image.colorspace_settings.name = "sRGB"
        t_mrea = nt.nodes.new("ShaderNodeTexImage")
        t_mrea.image = bpy.data.images.load(str(mrea), check_existing=True)
        t_mrea.image.colorspace_settings.name = "Non-Color"
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(t_mrea.outputs["Color"], sep.inputs["Color"])
        ao_mix = nt.nodes.new("ShaderNodeMix")
        ao_mix.data_type = "RGBA"
        ao_mix.blend_type = "MULTIPLY"
        ao_mix.inputs[0].default_value = 0.65
        nt.links.new(t_bc.outputs["Color"], ao_mix.inputs[6])
        nt.links.new(t_mrea.outputs["Alpha"], ao_mix.inputs[7])
        nt.links.new(ao_mix.outputs[2], bsdf.inputs["Base Color"])
        nt.links.new(sep.outputs["Red"], bsdf.inputs["Metallic"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        if em_str > 0.0:
            bsdf.inputs["Emission Color"].default_value = em_col
            em_mul = nt.nodes.new("ShaderNodeMath")
            em_mul.operation = "MULTIPLY"
            em_mul.inputs[1].default_value = em_str
            nt.links.new(sep.outputs["Blue"], em_mul.inputs[0])
            nt.links.new(em_mul.outputs["Value"], bsdf.inputs["Emission Strength"])

    ms = pioneer.data.materials
    _slot(ms[0], PIONEER_TEX_DIR / "T_FF_PioneerBoots_BC.png", PIONEER_TEX_DIR / "T_FF_PioneerBoots_N.png", PIONEER_TEX_DIR / "T_FF_PioneerBoots_MREA.png")
    _slot(ms[1], GLOVE_TEX_DIR / "T_FF_ArtificerGlove_BC.png", GLOVE_TEX_DIR / "T_FF_ArtificerGlove_N.png", GLOVE_TEX_DIR / "T_FF_ArtificerGlove_MREA.png", (0.15, 0.85, 1.15, 1.0), 1.6)
    _slot(ms[2], PIONEER_TEX_DIR / "T_FF_PioneerBackpack_BC.png", PIONEER_TEX_DIR / "T_FF_PioneerBackpack_N.png", PIONEER_TEX_DIR / "T_FF_PioneerBackpack_MREA.png", (1.0, 0.72, 0.25, 1.0), 2.6)
    _slot(ms[3], PIONEER_TEX_DIR / "T_FF_PioneerTorso_BC.png", PIONEER_TEX_DIR / "T_FF_PioneerTorso_N.png", PIONEER_TEX_DIR / "T_FF_PioneerTorso_MREA.png")
    _slot(ms[4], PIONEER_TEX_DIR / "T_FF_PioneerLegs_BC.png", PIONEER_TEX_DIR / "T_FF_PioneerLegs_N.png", PIONEER_TEX_DIR / "T_FF_PioneerLegs_MREA.png")


# ---------------------------------------------------------------------------
# Sculpted Armor / Cloak / Belt Geometry Helpers + Bone Weight Tagging
# ---------------------------------------------------------------------------
def _tag_rigid(obj: bpy.types.Object, bone_name: str) -> bpy.types.Object:
    obj["ff_bone"] = bone_name
    return obj


def _bm_elliptical_ring(
    center: tuple[float, float, float],
    rx_out: float,
    ry_out: float,
    thickness: float,
    height: float,
    segments: int = 28,
    tilt_x_deg: float = 0.0,
) -> bmesh.types.BMesh:
    """Closed elliptical ring band (waist belts, collars, gorgets)."""
    bm = bmesh.new()
    rx_in = max(0.01, rx_out - thickness)
    ry_in = max(0.01, ry_out - thickness)
    rot = Matrix.Rotation(math.radians(tilt_x_deg), 4, "X")
    c = Vector(center)
    rings = []
    for dz, rxi, ryi in [(-height * 0.5, rx_in, ry_in), (-height * 0.5, rx_out, ry_out), (height * 0.5, rx_out, ry_out), (height * 0.5, rx_in, ry_in)]:
        ring = []
        for i in range(segments):
            th = (2.0 * math.pi * i) / segments
            p = c + (rot @ Vector((rxi * math.cos(th), ryi * math.sin(th), dz)))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for k in range(4):
        a, b = rings[k], rings[(k + 1) % 4]
        for i in range(segments):
            ni = (i + 1) % segments
            bm.faces.new((a[i], a[ni], b[ni], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_curved_shell(
    center: tuple[float, float, float],
    rx: float,
    ry: float,
    rz: float,
    thick: float,
    u_min_deg: float,
    u_max_deg: float,
    v_min_deg: float,
    v_max_deg: float,
    u_seg: int = 12,
    v_seg: int = 8,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    """Thickened double-sided curved ellipsoid armor plate (pauldrons, breastplates, shin greaves)."""
    bm = bmesh.new()
    c = Vector(center)
    rot = Euler(rot_euler, "XYZ").to_matrix().to_4x4()

    def _grid(rad_off: float):
        grid = []
        for iv in range(v_seg + 1):
            v = math.radians(v_min_deg + (v_max_deg - v_min_deg) * (iv / v_seg))
            row = []
            for iu in range(u_seg + 1):
                u = math.radians(u_min_deg + (u_max_deg - u_min_deg) * (iu / u_seg))
                p = Vector((
                    (rx + rad_off) * math.cos(v) * math.cos(u),
                    (ry + rad_off) * math.cos(v) * math.sin(u),
                    (rz + rad_off) * math.sin(v),
                ))
                row.append(bm.verts.new(c + (rot @ p)))
            grid.append(row)
        return grid

    outer = _grid(thick * 0.5)
    inner = _grid(-thick * 0.5)

    for iv in range(v_seg):
        for iu in range(u_seg):
            bm.faces.new((outer[iv][iu], outer[iv][iu + 1], outer[iv + 1][iu + 1], outer[iv + 1][iu]))
            bm.faces.new((inner[iv][iu], inner[iv + 1][iu], inner[iv + 1][iu + 1], inner[iv][iu + 1]))
    # Stitch all 4 rim edges cleanly (watertight solid!)
    for iu in range(u_seg):
        bm.faces.new((outer[0][iu], inner[0][iu], inner[0][iu + 1], outer[0][iu + 1]))
        bm.faces.new((outer[v_seg][iu], outer[v_seg][iu + 1], inner[v_seg][iu + 1], inner[v_seg][iu]))
    for iv in range(v_seg):
        bm.faces.new((outer[iv][0], outer[iv + 1][0], inner[iv + 1][0], inner[iv][0]))
        bm.faces.new((outer[iv][u_seg], inner[iv][u_seg], inner[iv + 1][u_seg], outer[iv + 1][u_seg]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_draped_cloak(
    top_z: float = 1.50,
    bot_z: float = 0.48,
    top_half_w: float = 0.195,
    bot_half_w: float = 0.340,
    top_y: float = 0.175,
    mid_y: float = 0.220,
    bot_y: float = 0.265,
    thick: float = 0.012,
    pleats: int = 5,
    pleat_amp: float = 0.016,
    u_seg: int = 20,
    v_seg: int = 16,
    hem_rows: int = 2,
    rune_row: int = 0,
) -> bmesh.types.BMesh:
    """Thickened solid pleated fantasy cape/cloak with zero-Z-fighting material-slotted hem trim!
    Material slot 0 = main cloth, slot 1 = bottom hem trim, slot 2 = optional rune stripe."""
    bm = bmesh.new()

    def _grid(y_off: float):
        grid = []
        for iv in range(v_seg + 1):
            t = iv / float(v_seg)
            z = top_z + (bot_z - top_z) * t
            hw = top_half_w + (bot_half_w - top_half_w) * (t ** 0.85)
            base_y = (1 - t) * (1 - t) * top_y + 2 * (1 - t) * t * mid_y + t * t * bot_y
            row = []
            for iu in range(u_seg + 1):
                s = -1.0 + 2.0 * (iu / float(u_seg))
                x = hw * s
                wrap = -0.068 * (1.0 - t) * (s * s) - 0.028 * t * (s * s)
                pleat = pleat_amp * (0.25 + 0.75 * t) * math.cos(pleats * math.pi * s)
                hem_scallop = -0.014 * (t ** 3) * (1.0 - s * s)
                row.append(bm.verts.new(Vector((x, base_y + wrap + pleat + y_off, z + hem_scallop))))
            grid.append(row)
        return grid

    outer = _grid(thick * 0.5)
    inner = _grid(-thick * 0.5)

    def _slot_for_row(iv: int) -> int:
        if hem_rows > 0 and iv >= v_seg - hem_rows:
            return 1
        if rune_row > 0 and iv == v_seg - hem_rows - rune_row:
            return 2
        return 0

    for iv in range(v_seg):
        sidx = _slot_for_row(iv)
        for iu in range(u_seg):
            f1 = bm.faces.new((outer[iv][iu], outer[iv][iu + 1], outer[iv + 1][iu + 1], outer[iv + 1][iu]))
            f2 = bm.faces.new((inner[iv][iu], inner[iv + 1][iu], inner[iv + 1][iu + 1], inner[iv][iu + 1]))
            f1.material_index = sidx
            f2.material_index = sidx
    for iu in range(u_seg):
        f_top = bm.faces.new((outer[0][iu], inner[0][iu], inner[0][iu + 1], outer[0][iu + 1]))
        f_bot = bm.faces.new((outer[v_seg][iu], outer[v_seg][iu + 1], inner[v_seg][iu + 1], inner[v_seg][iu]))
        f_top.material_index = 0
        f_bot.material_index = 1 if hem_rows > 0 else 0
    for iv in range(v_seg):
        sidx = _slot_for_row(iv)
        f_l = bm.faces.new((outer[iv][0], outer[iv + 1][0], inner[iv + 1][0], inner[iv][0]))
        f_r = bm.faces.new((outer[iv][u_seg], inner[iv][u_seg], inner[iv + 1][u_seg], outer[iv + 1][u_seg]))
        f_l.material_index = sidx
        f_r.material_index = sidx
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _make_cloak_part(
    name: str,
    bm: bmesh.types.BMesh,
    mats_list: list[bpy.types.Material],
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Create a multi-material stitched cloak object (zero overlapping shells, zero Z-fighting!)."""
    obj = mp.create_part(name, bm, mats_list[0], col, 0.0, sharp_angle_deg=55.0)
    for m in mats_list[1:]:
        obj.data.materials.append(m)
    return obj


def _bm_forearm_cuff(sign: float, r_outer: float = 0.058, thick: float = 0.011, length: float = 0.105) -> bmesh.types.BMesh:
    """Armored vambrace / brass cuff aligned along SK_Pioneer_01's lowerarm_l/r axis."""
    # lowerarm_l: (0.4025, 0.0077, 1.3435) -> wrist (0.525, -0.010, 1.270)
    p0 = Vector((sign * 0.408, 0.006, 1.339))
    p1 = Vector((sign * 0.505, -0.008, 1.281))
    d = (p1 - p0).normalized()
    center = p0.lerp(p1, 0.48)
    q = Vector((0.0, 0.0, 1.0)).rotation_difference(d)
    bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_outer, r_outer - thick, length, 18, "Z")
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ q.to_matrix().to_4x4(), verts=bm.verts)
    return bm


def _bm_shin_greave(sign: float, r_outer: float = 0.082, thick: float = 0.012) -> bmesh.types.BMesh:
    """Fluted curved shin greave hugging calf_l/r front & sides cleanly above the boot."""
    # calf_l: (0.127, -0.037, 0.512) -> ankle (0.125, -0.010, 0.145)
    cx = sign * 0.126
    return _bm_curved_shell(
        (cx, -0.022, 0.340),
        rx=r_outer * 0.94, ry=r_outer * 1.04, rz=0.165, thick=thick,
        u_min_deg=-165.0, u_max_deg=-15.0,  # wraps front (-Y) and both sides!
        v_min_deg=-72.0, v_max_deg=68.0,
        u_seg=14, v_seg=8,
    )


def _add_pauldron_pair(
    col, mat_main, mat_trim, prefix: str,
    rx: float = 0.095, ry: float = 0.102, rz: float = 0.082,
    layers: int = 2,
    flare_z: float = 0.0,
) -> list[bpy.types.Object]:
    """Layered medieval shoulder pauldrons weighted 100% to upperarm_l / upperarm_r."""
    parts = []
    for sign, bname in ((1.0, "upperarm_l"), (-1.0, "upperarm_r")):
        # Center slightly outward & above deltoid bone head (±0.183, 0.025, 1.480)
        for li in range(layers):
            s = 1.0 - li * 0.12
            dx = sign * (0.192 + li * 0.046)
            dz = 1.498 - li * 0.045 + flare_z * (1 - li)
            # Tilt outward along arm slope (~-30 deg around Y for +X left arm)
            roll_y = sign * math.radians(28.0 + li * 6.0)
            bm = _bm_curved_shell(
                (dx, 0.008, dz),
                rx=rx * s, ry=ry * s, rz=rz * s, thick=0.013,
                u_min_deg=(-90.0 if sign > 0 else 90.0),
                u_max_deg=(90.0 if sign > 0 else 270.0),
                v_min_deg=-10.0, v_max_deg=85.0,
                u_seg=12, v_seg=7,
                rot_euler=(0.0, roll_y, 0.0),
            )
            parts.append(_tag_rigid(mp.create_part(f"{prefix}_Pauld_{bname}_{li}", bm, mat_main, col, 0.0, sharp_angle_deg=45.0), bname))
            # Raised outer trim flange lip on main upper pauldron
            if li == 0:
                bm_t = _bm_curved_shell(
                    (dx, 0.008, dz + 0.004),
                    rx=(rx + 0.007), ry=(ry + 0.007), rz=(rz + 0.007), thick=0.010,
                    u_min_deg=(-88.0 if sign > 0 else 92.0),
                    u_max_deg=(88.0 if sign > 0 else 268.0),
                    v_min_deg=-12.0, v_max_deg=12.0,
                    u_seg=12, v_seg=3,
                    rot_euler=(0.0, roll_y, 0.0),
                )
                parts.append(_tag_rigid(mp.create_part(f"{prefix}_PTrim_{bname}", bm_t, mat_trim, col, 0.0, sharp_angle_deg=45.0), bname))
    return parts


# ---------------------------------------------------------------------------
# All 4 Modular Fantasy Outfits
# ---------------------------------------------------------------------------
def build_outfit_apprentice(col, mats) -> dict[str, list[bpy.types.Object]]:
    """Style 0 (Default): Guild Apprentice — layered leather pauldrons, collar mantle, adventurer belt & traveler cloak."""
    leather, brass, charcoal, crimson, oak, gold_glow = (
        mats["M_FF_Leather"], mats["M_FF_Brass"], mats["M_FF_Cloth_CharcoalWool"],
        mats["M_FF_Cloth_CrimsonVelvet"], mats["M_FF_WarmOak"], mats["MI_FF_SunGoldGlow"],
    )
    body = []
    body += _add_pauldron_pair(col, leather, brass, "App", rx=0.094, ry=0.100, rz=0.078, layers=2)
    body.append(_tag_rigid(mp.create_part("App_Collar", _bm_elliptical_ring((0.0, -0.004, 1.505), 0.172, 0.152, 0.026, 0.056, 28, -8.0), crimson, col, 0.0), "spine_03"))
    body.append(_tag_rigid(mp.create_part("App_Brooch", mp.bm_cylinder((0.0, -0.156, 1.488), 0.028, 0.016, 12, "Y"), brass, col, 0.002), "spine_03"))
    body.append(_tag_rigid(mp.create_part("App_BroochGem", mp.bm_octa_crystal((0.0, -0.166, 1.488), 0.012, 0.026), gold_glow, col, 0.0), "spine_03"))
    # Proud adventurer utility belt (pelvis) clearing Pioneer waist & hips cleanly!
    body.append(_tag_rigid(mp.create_part("App_Belt", _bm_elliptical_ring((0.0, -0.012, 1.048), 0.214, 0.172, 0.024, 0.068, 32), leather, col, 0.0), "pelvis"))
    body.append(_tag_rigid(mp.create_part("App_Buckle", mp.bm_box((0.0, -0.184, 1.048), (0.072, 0.024, 0.066)), brass, col, 0.004), "pelvis"))
    for sx in (-0.232, 0.232):
        body.append(_tag_rigid(mp.create_part(f"App_Pouch_{sx:+.2f}", mp.bm_box((sx, -0.015, 0.985), (0.052, 0.094, 0.098)), leather, col, 0.008), "pelvis"))
        body.append(_tag_rigid(mp.create_part(f"App_PouchClasp_{sx:+.2f}", mp.bm_box((sx + (0.026 if sx > 0 else -0.026), -0.015, 1.002), (0.012, 0.028, 0.024)), brass, col, 0.002), "pelvis"))
    body.append(_tag_rigid(mp.create_part("App_ScrollCase", mp.bm_cylinder((-0.155, 0.165, 1.005), 0.028, 0.175, 14, "X"), oak, col, 0.002), "pelvis"))
    for dx in (-0.235, -0.075):
        body.append(_tag_rigid(mp.create_part(f"App_ScrollCap_{dx:.2f}", mp.bm_cylinder((dx, 0.165, 1.005), 0.032, 0.020, 14, "X"), brass, col, 0.002), "pelvis"))
    body.append(_tag_rigid(mp.create_part("App_HipLanternCore", mp.bm_cylinder((0.182, -0.148, 0.955), 0.025, 0.058, 12, "Z"), gold_glow, col, 0.0), "pelvis"))
    body.append(_tag_rigid(mp.create_part("App_HipLanternCap", mp.bm_cylinder((0.182, -0.148, 0.990), 0.032, 0.016, 12, "Z"), brass, col, 0.002), "pelvis"))
    body.append(_tag_rigid(mp.create_part("App_HipLanternBot", mp.bm_cylinder((0.182, -0.148, 0.920), 0.030, 0.014, 12, "Z"), brass, col, 0.002), "pelvis"))

    cloak = [
        _make_cloak_part(
            "App_CloakMain",
            _bm_draped_cloak(top_z=1.50, bot_z=0.68, top_half_w=0.195, bot_half_w=0.310, top_y=0.185, mid_y=0.225, bot_y=0.260, hem_rows=2),
            [charcoal, crimson], col,
        ),
    ]
    return {"Body": body, "Cloak": cloak}


def build_outfit_artificer(col, mats) -> dict[str, list[bpy.types.Object]]:
    """Style 1: Steampunk Artificer — copper/brass gear pauldrons, alchemical bandolier, tool belt, cuffs & shin guards."""
    copper, brass, leather, forest, emerald, cyan = (
        mats["M_FF_Copper"], mats["M_FF_Brass"], mats["M_FF_Leather"],
        mats["M_FF_Cloth_ForestWool"], mats["MI_FF_EmeraldRuneGlow"], mats["MI_FF_ArcaneCyanGlow"],
    )
    body = []
    body += _add_pauldron_pair(col, copper, brass, "Art", rx=0.098, ry=0.104, rz=0.080, layers=2)
    for sign, bname in ((1.0, "upperarm_l"), (-1.0, "upperarm_r")):
        bm_g = mp.bm_spur_gear((0.0, 0.0, 0.0), 0.038, 0.030, 0.011, 0.014, 10, "Z")
        rot = Matrix.Rotation(math.radians(sign * 78.0), 4, "Y")
        bmesh.ops.transform(bm_g, matrix=Matrix.Translation((sign * 0.275, 0.008, 1.482)) @ rot, verts=bm_g.verts)
        body.append(_tag_rigid(mp.create_part(f"Art_Gear_{bname}", bm_g, brass, col, 0.001), bname))
    # Proud cross-chest leather artificer bandolier + 3 glowing alchemical vials!
    body.append(_tag_rigid(mp.create_part("Art_Bandolier", mp.bm_beam((-0.140, -0.166, 1.475), (0.145, -0.168, 1.075), 0.044, 0.018), leather, col, 0.003), "spine_03"))
    for idx, t in enumerate((0.26, 0.50, 0.74)):
        vx = -0.140 + 0.285 * t
        vz = 1.475 - 0.400 * t
        body.append(_tag_rigid(mp.create_part(f"Art_Vial_{idx}", mp.bm_cylinder((vx, -0.184, vz), 0.015, 0.052, 12, "Z"), emerald if idx != 1 else cyan, col, 0.0), "spine_03"))
        body.append(_tag_rigid(mp.create_part(f"Art_VialCap_{idx}", mp.bm_cylinder((vx, -0.184, vz + 0.028), 0.017, 0.012, 12, "Z"), brass, col, 0.0015), "spine_03"))
    for sign, bname in ((1.0, "lowerarm_l"), (-1.0, "lowerarm_r")):
        body.append(_tag_rigid(mp.create_part(f"Art_Cuff_{bname}", _bm_forearm_cuff(sign, 0.056, 0.011, 0.095), brass, col, 0.0015), bname))
    # Proud riveted engineer tool belt with coiled copper spool & glowing hip flask!
    body.append(_tag_rigid(mp.create_part("Art_Belt", _bm_elliptical_ring((0.0, -0.012, 1.048), 0.216, 0.174, 0.024, 0.072, 32), leather, col, 0.0), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Art_Buckle", mp.bm_cylinder((0.0, -0.186, 1.048), 0.042, 0.020, 16, "Y"), brass, col, 0.002), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Art_Spool", mp.bm_torus_tilted((-0.232, -0.020, 0.968), 0.044, 0.015, (0.0, math.pi * 0.5, 0.0), 18, 10), copper, col, 0.0), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Art_HipFlask", mp.bm_cylinder((0.232, -0.022, 0.962), 0.034, 0.098, 14, "Z"), emerald, col, 0.0), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Art_HipFlaskCap", mp.bm_cylinder((0.232, -0.022, 1.016), 0.025, 0.024, 12, "Z"), brass, col, 0.002), "pelvis"))

    cloak = [
        _make_cloak_part(
            "Art_Capelet",
            _bm_draped_cloak(top_z=1.50, bot_z=0.90, top_half_w=0.205, bot_half_w=0.295, top_y=0.185, mid_y=0.220, bot_y=0.245, hem_rows=2),
            [forest, brass], col,
        ),
    ]
    greaves = [
        _tag_rigid(mp.create_part("Art_Greave_L", _bm_shin_greave(1.0, 0.080, 0.011), leather, col, 0.0, sharp_angle_deg=48.0), "calf_l"),
        _tag_rigid(mp.create_part("Art_Greave_R", _bm_shin_greave(-1.0, 0.080, 0.011), leather, col, 0.0, sharp_angle_deg=48.0), "calf_r"),
        _tag_rigid(mp.create_part("Art_GreaveKnee_L", _bm_curved_shell((0.126, -0.036, 0.478), 0.078, 0.082, 0.044, 0.012, -155, -25, -45, 45, 12, 6), copper, col, 0.0), "calf_l"),
        _tag_rigid(mp.create_part("Art_GreaveKnee_R", _bm_curved_shell((-0.126, -0.036, 0.478), 0.078, 0.082, 0.044, 0.012, -155, -25, -45, 45, 12, 6), copper, col, 0.0), "calf_r"),
    ]
    return {"Body": body, "Cloak": cloak, "Greaves": greaves}


def build_outfit_knight(col, mats) -> dict[str, list[bpy.types.Object]]:
    """Style 2: Ironclad Guild Knight — forged plate pauldrons, gorget, breastplate, vambraces, tasset belt, fur-trimmed crimson cape & iron greaves."""
    iron, brass, gold, crimson, fur = (
        mats["M_FF_WroughtIron"], mats["M_FF_Brass"], mats["M_FF_SunGold"],
        mats["M_FF_Cloth_CrimsonVelvet"], mats["M_FF_Cloth_CreamFur"],
    )
    body = []
    body += _add_pauldron_pair(col, iron, brass, "Knt", rx=0.108, ry=0.114, rz=0.090, layers=3, flare_z=0.012)
    body.append(_tag_rigid(mp.create_part("Knt_Gorget", _bm_elliptical_ring((0.0, -0.004, 1.508), 0.176, 0.156, 0.026, 0.062, 28, -8.0), iron, col, 0.0), "spine_03"))
    body.append(_tag_rigid(mp.create_part("Knt_GorgetTrim", _bm_elliptical_ring((0.0, -0.004, 1.538), 0.180, 0.160, 0.016, 0.016, 28, -8.0), brass, col, 0.0), "spine_03"))
    # Bold gleaming forged-iron cuirass breastplate proudly clearing chest harness!
    body.append(_tag_rigid(mp.create_part(
        "Knt_Breastplate",
        _bm_curved_shell((0.0, -0.044, 1.312), 0.186, 0.148, 0.195, 0.018, -155.0, -25.0, -56.0, 56.0, 18, 10),
        iron, col, 0.0, sharp_angle_deg=42.0,
    ), "spine_03"))
    body.append(_tag_rigid(mp.create_part("Knt_ChestCrest", mp.bm_frustum(1.270, 1.400, 0.056, 0.014, 0.020, 0.014, cx=0.0, cy=-0.196), gold, col, 0.003), "spine_03"))
    for sign, bname in ((1.0, "lowerarm_l"), (-1.0, "lowerarm_r")):
        body.append(_tag_rigid(mp.create_part(f"Knt_Vambrace_{bname}", _bm_forearm_cuff(sign, 0.062, 0.013, 0.125), iron, col, 0.002), bname))
        body.append(_tag_rigid(mp.create_part(f"Knt_VamTrim_{bname}", _bm_forearm_cuff(sign, 0.065, 0.008, 0.022), brass, col, 0.0015), bname))
    # Proud heavy knight sword-belt + plated hip tassets + heraldic crimson front tabard!
    body.append(_tag_rigid(mp.create_part("Knt_Belt", _bm_elliptical_ring((0.0, -0.012, 1.050), 0.218, 0.178, 0.026, 0.074, 32), iron, col, 0.0), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Knt_Buckle", mp.bm_box((0.0, -0.190, 1.050), (0.084, 0.026, 0.074)), gold, col, 0.004), "pelvis"))
    for sign in (-1.0, 1.0):
        body.append(_tag_rigid(mp.create_part(
            f"Knt_Tasset_{sign:+.0f}",
            _bm_curved_shell((sign * 0.195, -0.015, 0.915), 0.058, 0.122, 0.118, 0.015, (-80 if sign > 0 else 100), (80 if sign > 0 else 260), -55, 55, 10, 6),
            iron, col, 0.0, sharp_angle_deg=42.0,
        ), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Knt_TabardFront", mp.bm_box((0.0, -0.176, 0.860), (0.152, 0.016, 0.295)), crimson, col, 0.004), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Knt_TabardHem", mp.bm_box((0.0, -0.178, 0.720), (0.158, 0.020, 0.026)), gold, col, 0.002), "pelvis"))

    # Stitched zero-Z-fighting crimson knight cape + sculpted curved fur shoulder mantle!
    cloak = [
        _make_cloak_part(
            "Knt_Cape",
            _bm_draped_cloak(top_z=1.51, bot_z=0.38, top_half_w=0.215, bot_half_w=0.385, top_y=0.188, mid_y=0.235, bot_y=0.285, hem_rows=2),
            [crimson, gold], col,
        ),
        mp.create_part(
            "Knt_FurMantle",
            _bm_curved_shell((0.0, 0.030, 1.460), 0.235, 0.195, 0.115, 0.034, 12.0, 168.0, -30.0, 52.0, 18, 8),
            fur, col, 0.0, sharp_angle_deg=60.0,
        ),
    ]
    greaves = [
        _tag_rigid(mp.create_part("Knt_Greave_L", _bm_shin_greave(1.0, 0.084, 0.014), iron, col, 0.0, sharp_angle_deg=42.0), "calf_l"),
        _tag_rigid(mp.create_part("Knt_Greave_R", _bm_shin_greave(-1.0, 0.084, 0.014), iron, col, 0.0, sharp_angle_deg=42.0), "calf_r"),
        _tag_rigid(mp.create_part("Knt_GreaveTrim_L", _bm_curved_shell((0.126, -0.034, 0.476), 0.084, 0.088, 0.048, 0.014, -155, -25, -45, 45, 12, 6), brass, col, 0.0), "calf_l"),
        _tag_rigid(mp.create_part("Knt_GreaveTrim_R", _bm_curved_shell((-0.126, -0.034, 0.476), 0.084, 0.088, 0.048, 0.014, -155, -25, -45, 45, 12, 6), brass, col, 0.0), "calf_r"),
    ]
    return {"Body": body, "Cloak": cloak, "Greaves": greaves}


def build_outfit_archmage(col, mats) -> dict[str, list[bpy.types.Object]]:
    """Style 3: High Arcane Archmage — sapphire & Sun-Gold winged pauldrons, high arcane collar, rune crystals, grimoire belt & flowing runed mantle."""
    indigo, gold, leather, cyan, violet = (
        mats["M_FF_Cloth_ArcaneIndigo"], mats["M_FF_SunGold"], mats["M_FF_Leather"],
        mats["MI_FF_ArcaneCyanGlow"], mats["MI_FF_AstralVioletGlow"],
    )
    body = []
    body += _add_pauldron_pair(col, indigo, gold, "Arc", rx=0.106, ry=0.110, rz=0.084, layers=2, flare_z=0.018)
    for sign, bname in ((1.0, "upperarm_l"), (-1.0, "upperarm_r")):
        body.append(_tag_rigid(mp.create_part(f"Arc_Crystal_{bname}", mp.bm_octa_crystal((sign * 0.245, 0.008, 1.595), 0.022, 0.082), cyan, col, 0.0), bname))
        body.append(_tag_rigid(mp.create_part(f"Arc_WingFin_{bname}", mp.bm_frustum(1.520, 1.605, 0.042, 0.008, 0.075, 0.012, cx=sign * 0.240, cy=0.015), gold, col, 0.002), bname))
    body.append(_tag_rigid(mp.create_part(
        "Arc_HighCollar",
        _bm_curved_shell((0.0, 0.010, 1.565), 0.172, 0.155, 0.115, 0.016, -25.0, 205.0, -45.0, 62.0, 18, 8),
        indigo, col, 0.0, sharp_angle_deg=55.0,
    ), "spine_03"))
    body.append(_tag_rigid(mp.create_part(
        "Arc_CollarGold",
        _bm_curved_shell((0.0, 0.010, 1.608), 0.178, 0.160, 0.040, 0.014, -25.0, 205.0, 10.0, 65.0, 18, 4),
        gold, col, 0.0, sharp_angle_deg=55.0,
    ), "spine_03"))
    body.append(_tag_rigid(mp.create_part("Arc_SternumFrame", mp.bm_cylinder((0.0, -0.166, 1.405), 0.044, 0.016, 12, "Y"), gold, col, 0.002), "spine_03"))
    body.append(_tag_rigid(mp.create_part("Arc_SternumCore", mp.bm_octa_crystal((0.0, -0.176, 1.405), 0.022, 0.050), cyan, col, 0.0), "spine_03"))
    for sign, bname in ((1.0, "lowerarm_l"), (-1.0, "lowerarm_r")):
        body.append(_tag_rigid(mp.create_part(f"Arc_Cuff_{bname}", _bm_forearm_cuff(sign, 0.058, 0.011, 0.100), gold, col, 0.0015), bname))
    # Proud sorcerer's sash belt + Spell Grimoire + twin glowing elixir orbs + front arcane stole!
    body.append(_tag_rigid(mp.create_part("Arc_Belt", _bm_elliptical_ring((0.0, -0.012, 1.048), 0.216, 0.176, 0.024, 0.072, 32), indigo, col, 0.0), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Arc_BeltGold", _bm_elliptical_ring((0.0, -0.012, 1.048), 0.220, 0.180, 0.010, 0.022, 32), gold, col, 0.0), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Arc_Buckle", mp.bm_octa_crystal((0.0, -0.192, 1.048), 0.024, 0.054), cyan, col, 0.0), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Arc_GrimoireCover", mp.bm_box((-0.238, -0.015, 0.935), (0.046, 0.128, 0.158)), leather, col, 0.006), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Arc_GrimoireTrim", mp.bm_box((-0.262, -0.015, 0.935), (0.010, 0.098, 0.128)), gold, col, 0.002), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Arc_GrimoireGem", mp.bm_octa_crystal((-0.270, -0.015, 0.935), 0.015, 0.038), violet, col, 0.0), "pelvis"))
    for dy, gmat in ((-0.044, cyan), (0.034, violet)):
        bm_o = bmesh.new()
        bmesh.ops.create_uvsphere(bm_o, u_segments=14, v_segments=10, radius=0.033)
        bmesh.ops.transform(bm_o, matrix=Matrix.Translation((0.236, dy, 0.962)), verts=bm_o.verts)
        body.append(_tag_rigid(mp.create_part(f"Arc_Orb_{dy:+.2f}", bm_o, gmat, col, 0.0), "pelvis"))
        body.append(_tag_rigid(mp.create_part(f"Arc_OrbCap_{dy:+.2f}", mp.bm_cylinder((0.236, dy, 0.998), 0.017, 0.018, 10, "Z"), gold, col, 0.0015), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Arc_Stole", mp.bm_box((0.0, -0.176, 0.835), (0.132, 0.016, 0.355)), indigo, col, 0.004), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Arc_StoleTrim", mp.bm_box((0.0, -0.178, 0.668), (0.140, 0.020, 0.028)), gold, col, 0.002), "pelvis"))
    body.append(_tag_rigid(mp.create_part("Arc_StoleRune", mp.bm_octa_crystal((0.0, -0.190, 0.768), 0.017, 0.046), cyan, col, 0.0), "pelvis"))

    cloak = [
        _make_cloak_part(
            "Arc_Mantle",
            _bm_draped_cloak(top_z=1.52, bot_z=0.35, top_half_w=0.220, bot_half_w=0.400, top_y=0.188, mid_y=0.238, bot_y=0.295, hem_rows=2, rune_row=1),
            [indigo, gold, cyan], col,
        ),
    ]
    return {"Body": body, "Cloak": cloak}


OUTFIT_REGISTRY = [
    ("Apprentice", "ApprenticeHood",  build_outfit_apprentice),
    ("Artificer",  "WayfarerGoggles", build_outfit_artificer),
    ("Knight",     "KnightGreathelm", build_outfit_knight),
    ("Archmage",   "ArchmageHat",     build_outfit_archmage),
]


# ---------------------------------------------------------------------------
# Skinning + Armature Binding + FBX Export + Full-Body QA Rendering
# ---------------------------------------------------------------------------
def _apply_weights_and_join(
    parts: list[bpy.types.Object],
    arm: bpy.types.Object,
    mesh_name: str,
    is_cloak: bool,
) -> bpy.types.Object:
    # Apply UVs + WeightedNormal + create bone vertex groups BEFORE joining!
    for obj in parts:
        mp.apply_box_uv(obj.data, texels_per_meter=1.50)
        mp.apply_weighted_normals(obj)
        if not is_cloak:
            bname = obj.get("ff_bone", "spine_03")
            vg = obj.vertex_groups.new(name=bname)
            vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")

    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = mesh_name
    joined.data.name = mesh_name

    # Smooth height-blended weights for flexible cloaks across spine_03 -> spine_02 -> spine_01 -> pelvis
    if is_cloak:
        vg_s3 = joined.vertex_groups.new(name="spine_03")
        vg_s2 = joined.vertex_groups.new(name="spine_02")
        vg_s1 = joined.vertex_groups.new(name="spine_01")
        vg_pv = joined.vertex_groups.new(name="pelvis")
        for v in joined.data.vertices:
            z = v.co.z
            if z >= 1.34:
                vg_s3.add([v.index], 1.0, "REPLACE")
            elif z >= 1.16:
                t = (1.34 - z) / 0.18
                vg_s3.add([v.index], 1.0 - t, "REPLACE")
                vg_s2.add([v.index], t, "REPLACE")
            elif z >= 0.98:
                t = (1.16 - z) / 0.18
                vg_s2.add([v.index], 1.0 - t, "REPLACE")
                vg_s1.add([v.index], t, "REPLACE")
            else:
                t = min(1.0, (0.98 - z) / 0.30) * 0.65
                vg_s1.add([v.index], 1.0 - t, "REPLACE")
                vg_pv.add([v.index], t, "REPLACE")

    # Parent to exact SK_Pioneer_01 Armature & attach Armature modifier
    joined.parent = arm
    mod = joined.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm
    return joined


def _export_skinned_fbx(arm: bpy.types.Object, mesh_obj: bpy.types.Object, fbx_path: Path) -> int:
    tris = sum(max(1, len(p.vertices) - 2) for p in mesh_obj.data.polygons)
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        apply_unit_scale=True,
        global_scale=1.0,
        mesh_smooth_type="FACE",
        use_mesh_modifiers=False,
        add_leaf_bones=False,
        use_armature_deform_only=False,
        bake_anim=False,
        colors_type="LINEAR",
        axis_forward="X",
        axis_up="Z",
    )
    mat_names = [m.name for m in mesh_obj.data.materials if m]
    print(f"  [OK] {mesh_obj.name:28s} tris={tris:5d} mats={mat_names}")
    return tris


def _append_matching_helmet(helmet_key: str) -> bpy.types.Object | None:
    blend_p = HELMET_BLEND_DIR / f"SM_FF_Helmet_{helmet_key}.blend"
    if not blend_p.exists():
        return None
    obj_name = f"SM_FF_Helmet_{helmet_key}"
    with bpy.data.libraries.load(str(blend_p), link=False) as (data_from, data_to):
        if obj_name in data_from.objects:
            data_to.objects = [obj_name]
    h_obj = bpy.data.objects.get(obj_name)
    if h_obj:
        bpy.context.scene.collection.objects.link(h_obj)
        # Mount cleanly on exact helmetSocket head = (0.0, -0.0201, 1.641)
        h_obj.location = Vector((0.0, -0.0201, 1.641))
    return h_obj


def _render_outfit_pair(tag: str) -> tuple[Image.Image, Image.Image]:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    toolkit.configure_fast_cycles_device(scene)
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 512
    scene.render.resolution_y = 640
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.get("Outfit_World") or bpy.data.worlds.new("Outfit_World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.050, 0.062, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    for name, loc, energy, size in [
        ("O_Key", Vector((1.8, -2.8, 2.6)), 420.0, 1.4),
        ("O_Fill", Vector((-2.2, -1.9, 1.7)), 180.0, 2.0),
        ("O_Rim", Vector((0.4, 2.6, 2.5)), 290.0, 1.4),
    ]:
        l_obj = bpy.data.objects.get(name)
        if not l_obj:
            ld = bpy.data.lights.new(name, type="AREA")
            l_obj = bpy.data.objects.new(name, ld)
            bpy.context.scene.collection.objects.link(l_obj)
        l_obj.data.energy = energy
        l_obj.data.size = size
        l_obj.location = loc
        l_obj.rotation_euler = (Vector((0.0, 0.0, 0.98)) - loc).to_track_quat("-Z", "Y").to_euler()

    cam_obj = bpy.data.objects.get("O_Cam")
    if not cam_obj:
        cd = bpy.data.cameras.new("O_Cam")
        cam_obj = bpy.data.objects.new("O_Cam", cd)
        bpy.context.scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    cam_obj.data.lens = 52.0

    imgs = []
    for side, loc, tgt in [
        ("f", Vector((0.68, -2.85, 1.16)), Vector((0.0, 0.0, 0.98))),
        ("r", Vector((-0.72, 2.85, 1.18)), Vector((0.0, 0.0, 0.98))),
    ]:
        cam_obj.location = loc
        cam_obj.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        tmp = Path(f"/tmp/qa_outfit_{tag}_{side}.png")
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        imgs.append(Image.open(tmp).convert("RGB"))
    return imgs[0], imgs[1]


def main() -> None:
    qa_panels = []
    for style, helm_key, builder_fn in OUTFIT_REGISTRY:
        print(f"\n=== Building Outfit: {style} ===")
        arm, pioneer, col, mats = _setup_pioneer_scene()
        slots = builder_fn(col, mats)

        exported_objs = []
        for slot_name, parts in slots.items():
            mesh_name = f"SK_FF_Outfit_{style}_{slot_name}"
            sk_obj = _apply_weights_and_join(parts, arm, mesh_name, is_cloak=(slot_name == "Cloak"))
            _export_skinned_fbx(arm, sk_obj, EXPORT_DIR / f"{mesh_name}.fbx")
            exported_objs.append(sk_obj)

        # Save .blend with Pioneer + Outfit
        bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_DIR / f"SK_FF_Outfit_{style}.blend"))

        # Append matching Phase 2 Helmet for cohesive full-body QA sheet!
        _append_matching_helmet(helm_key)
        im_f, im_r = _render_outfit_pair(style)
        qa_panels.append((f"{style} + {helm_key}", im_f, im_r))

    # Assemble 2x2 meta-grid (4 outfits x Front+Rear = 2048 x 1280)
    pw, ph = 512, 640
    sheet = Image.new("RGB", (pw * 4, ph * 2), (28, 31, 38))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, im_f, im_r) in enumerate(qa_panels):
        row = idx // 2
        col_i = (idx % 2) * 2
        x0, y0 = col_i * pw, row * ph
        sheet.paste(im_f, (x0, y0))
        sheet.paste(im_r, (x0 + pw, y0))
        draw.rectangle([x0 + 8, y0 + 8, x0 + 340, y0 + 34], fill=(16, 18, 24))
        draw.text((x0 + 16, y0 + 14), label, fill=(245, 228, 190))
    out_qa = QA_DIR / "QA_Outfits_All4.png"
    sheet.save(out_qa, optimize=True)
    print(f"\n[DONE] Saved full-body 4-outfit QA sheet -> {out_qa}")


if __name__ == "__main__":
    main()
