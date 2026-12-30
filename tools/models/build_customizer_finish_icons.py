#!/usr/bin/env python3
"""
Render & QA all 4-Channel Customizer Material Finish icons (256px & 512px):
  - 32 Material Finish medallions (9 Woods, 12 Stones, 11 Metals)
  - 5 Reset medallions (ResetAll, ResetWood, ResetStone, ResetPrimaryMetal, ResetAccentMetal)
  - 6 Guild Shop pack showcase icons (Timber1, Timber2, Stone1, Stone2, Metal1, Metal2)
  - 4 Customizer subcategory icons (Wood, Stone, PrimaryMetal, AccentMetal)

Outputs:
  assets/exports/shop/icons/finishes/T_Icon_*_{256,512}.png
  assets/exports/shop/qa/QA_CustomizerFinishIcons.png

Run via Blender:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_customizer_finish_icons.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
MODELS_DIR = Path(__file__).resolve().parent
for p in (str(TOOLS_DIR), str(MODELS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
from normalize_icons import measure_icon  # noqa: E402

OUT_ICONS = REPO_ROOT / "assets" / "exports" / "shop" / "icons" / "finishes"
OUT_QA = REPO_ROOT / "assets" / "exports" / "shop" / "qa"
SCENES_DIR = REPO_ROOT / "build" / "icon_scenes" / "customizer_finishes"
CUST_TEX_ROOT = REPO_ROOT / "assets" / "textures" / "customizer_finishes"

# Existing material texture triplets in repo (BaseColor, NormalDX, ORM)
EXISTING_TEX: dict[str, tuple[str, str, str]] = {
    "Wood_WarmOak": (
        "assets/textures/ue_ready/brown_planks_03/T_brown_planks_03_BaseColor.png",
        "assets/textures/ue_ready/brown_planks_03/T_brown_planks_03_NormalDX.png",
        "assets/textures/ue_ready/brown_planks_03/T_brown_planks_03_ORM.png",
    ),
    "Wood_TimberPlanks": (
        "assets/textures/custom/timber_planks/T_FF_TimberPlanks_BaseColor.png",
        "assets/textures/custom/timber_planks/T_FF_TimberPlanks_NormalDX.png",
        "assets/textures/custom/timber_planks/T_FF_TimberPlanks_ORM.png",
    ),
    "Wood_Mahogany": (
        "assets/textures/custom/mahogany/T_FF_Mahogany_BaseColor.png",
        "assets/textures/custom/mahogany/T_FF_Mahogany_NormalDX.png",
        "assets/textures/custom/mahogany/T_FF_Mahogany_ORM.png",
    ),
    "Stone_DressedLimestone": (
        "assets/textures/ue_ready/old_stone_wall/T_old_stone_wall_BaseColor.png",
        "assets/textures/ue_ready/old_stone_wall/T_old_stone_wall_NormalDX.png",
        "assets/textures/ue_ready/old_stone_wall/T_old_stone_wall_ORM.png",
    ),
    "Stone_DarkBasalt": (
        "assets/textures/custom/dark_basalt/T_FF_DarkBasalt_BaseColor.png",
        "assets/textures/custom/dark_basalt/T_FF_DarkBasalt_NormalDX.png",
        "assets/textures/custom/dark_basalt/T_FF_DarkBasalt_ORM.png",
    ),
    "Stone_RoughFieldstone": (
        "assets/textures/ue_ready/Rock064/T_Rock064_BaseColor.png",
        "assets/textures/ue_ready/Rock064/T_Rock064_NormalDX.png",
        "assets/textures/ue_ready/Rock064/T_Rock064_ORM.png",
    ),
    "Stone_CastleBrick": (
        "assets/textures/ue_ready/castle_brick_01/T_castle_brick_01_BaseColor.png",
        "assets/textures/ue_ready/castle_brick_01/T_castle_brick_01_NormalDX.png",
        "assets/textures/ue_ready/castle_brick_01/T_castle_brick_01_ORM.png",
    ),
    "Stone_Cobblestone": (
        "assets/textures/ue_ready/cobblestone_01/T_cobblestone_01_BaseColor.png",
        "assets/textures/ue_ready/cobblestone_01/T_cobblestone_01_NormalDX.png",
        "assets/textures/ue_ready/cobblestone_01/T_cobblestone_01_ORM.png",
    ),
    "Stone_SlateShingles": (
        "assets/textures/ue_ready/clay_roof_tiles/T_clay_roof_tiles_BaseColor.png",
        "assets/textures/ue_ready/clay_roof_tiles/T_clay_roof_tiles_NormalDX.png",
        "assets/textures/ue_ready/clay_roof_tiles/T_clay_roof_tiles_ORM.png",
    ),
    "Stone_BurnishedMarble": (
        "assets/textures/custom/polished_marble/T_FF_PolishedMarble_BaseColor.png",
        "assets/textures/custom/polished_marble/T_FF_PolishedMarble_NormalDX.png",
        "assets/textures/custom/polished_marble/T_FF_PolishedMarble_ORM.png",
    ),
    "Metal_WroughtIron": (
        "assets/textures/custom/wrought_iron/T_FF_WroughtIron_BaseColor.png",
        "assets/textures/custom/wrought_iron/T_FF_WroughtIron_NormalDX.png",
        "assets/textures/custom/wrought_iron/T_FF_WroughtIron_ORM.png",
    ),
    "Metal_AntiqueBrass": (
        "assets/textures/custom/brass/T_FF_Brass_BaseColor.png",
        "assets/textures/custom/brass/T_FF_Brass_NormalDX.png",
        "assets/textures/custom/brass/T_FF_Brass_ORM.png",
    ),
    "Metal_HammeredCopper": (
        "assets/textures/ue_ready/Metal035/T_Metal035_BaseColor.png",
        "assets/textures/ue_ready/Metal035/T_Metal035_NormalDX.png",
        "assets/textures/ue_ready/Metal035/T_Metal035_ORM.png",
    ),
    "Metal_VerdigrisPatina": (
        "assets/textures/custom/patina_copper/T_FF_PatinaCopper_BaseColor.png",
        "assets/textures/custom/patina_copper/T_FF_PatinaCopper_NormalDX.png",
        "assets/textures/custom/patina_copper/T_FF_PatinaCopper_ORM.png",
    ),
    "Metal_MithrilSteel": (
        "assets/textures/ue_ready/Metal055A/T_Metal055A_BaseColor.png",
        "assets/textures/ue_ready/Metal055A/T_Metal055A_NormalDX.png",
        "assets/textures/ue_ready/Metal055A/T_Metal055A_ORM.png",
    ),
    "Metal_SunGold": (
        "assets/textures/custom/sungold/T_FF_SunGold_BaseColor.png",
        "assets/textures/custom/sungold/T_FF_SunGold_NormalDX.png",
        "assets/textures/custom/sungold/T_FF_SunGold_ORM.png",
    ),
}

NEW_SLUGS = [
    "Wood_GoldenPine",
    "Wood_SilverMaple",
    "Wood_Redwood",
    "Wood_PaleBirch",
    "Wood_SmokedEbony",
    "Wood_Driftwood",
    "Stone_Sandstone",
    "Stone_RedGranite",
    "Stone_BlueSlate",
    "Stone_MossyStone",
    "Stone_ObsidianAshlar",
    "Metal_ForgedBronze",
    "Metal_AgedPewter",
    "Metal_BluedSteel",
    "Metal_Damascus",
    "Metal_Orichalcum",
]

ALL_FINISH_SPECS: list[tuple[str, str, str]] = [
    # (slug, shape_kind, display_label)
    ("Wood_WarmOak", "wood", "Warm Oak"),
    ("Wood_TimberPlanks", "wood", "Timber Planks"),
    ("Wood_Mahogany", "wood", "Deep Mahogany"),
    ("Wood_GoldenPine", "wood", "Golden Pine"),
    ("Wood_SilverMaple", "wood", "Silver Maple"),
    ("Wood_Redwood", "wood", "Rich Redwood"),
    ("Wood_PaleBirch", "wood", "Pale Birch"),
    ("Wood_SmokedEbony", "wood", "Smoked Ebony"),
    ("Wood_Driftwood", "wood", "Weathered Driftwood"),
    ("Stone_DressedLimestone", "stone", "Dressed Limestone"),
    ("Stone_DarkBasalt", "stone", "Dark Basalt"),
    ("Stone_RoughFieldstone", "stone", "Rough Fieldstone"),
    ("Stone_CastleBrick", "stone", "Castle Brick"),
    ("Stone_Cobblestone", "stone", "River Cobblestone"),
    ("Stone_SlateShingles", "stone", "Slate Shingles"),
    ("Stone_BurnishedMarble", "stone", "Burnished Marble"),
    ("Stone_Sandstone", "stone", "Warm Sandstone"),
    ("Stone_RedGranite", "stone", "Red Granite"),
    ("Stone_BlueSlate", "stone", "Blue-Grey Slate"),
    ("Stone_MossyStone", "stone", "Mossy Stone"),
    ("Stone_ObsidianAshlar", "stone", "Obsidian Ashlar"),
    ("Metal_WroughtIron", "metal", "Wrought Iron"),
    ("Metal_AntiqueBrass", "metal", "Antique Brass"),
    ("Metal_HammeredCopper", "metal", "Hammered Copper"),
    ("Metal_VerdigrisPatina", "metal", "Verdigris Patina"),
    ("Metal_MithrilSteel", "metal", "Mithril Steel"),
    ("Metal_SunGold", "metal", "Burnished Sun-Gold"),
    ("Metal_ForgedBronze", "metal", "Forged Bronze"),
    ("Metal_AgedPewter", "metal", "Aged Pewter"),
    ("Metal_BluedSteel", "metal", "Blued Steel"),
    ("Metal_Damascus", "metal", "Blackened Damascus"),
    ("Metal_Orichalcum", "metal", "Orichalcum Rose Gold"),
]


def _resolve_tex_paths(slug: str) -> tuple[Path, Path, Path]:
    if slug in EXISTING_TEX:
        bc, nx, orm = EXISTING_TEX[slug]
        return REPO_ROOT / bc, REPO_ROOT / nx, REPO_ROOT / orm
    d = CUST_TEX_ROOT / slug
    stem = f"T_FF_Cust_{slug}"
    return d / f"{stem}_BaseColor.png", d / f"{stem}_NormalDX.png", d / f"{stem}_ORM.png"


def _make_pbr_mat(slug: str) -> bpy.types.Material:
    mat_name = f"M_Icon_{slug}"
    bc, nx, orm = _resolve_tex_paths(slug)
    for p in (bc, nx, orm):
        if not p.is_file():
            raise FileNotFoundError(f"Missing texture for {slug}: {p}")
    return toolkit._build_pbr_material_from_paths(mat_name, bc, nx, orm)


def _make_solid_mat(name: str, rgba: tuple[float, float, float, float], metallic: float, roughness: float) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _open_clean_scene(cam_loc: Vector, cam_target: Vector, lens: float = 52.0) -> bpy.types.Collection:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for obj in list(export_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.data.lens = lens
        cam.location = cam_loc
        toolkit._point_at(cam, cam_target)
        bpy.context.scene.camera = cam

    for lname, loc, energy, size in (
        ("Studio_Key_Light", Vector((3.2, -3.4, 3.8)), 420.0, 2.2),
        ("Studio_Fill_Light", Vector((-3.8, -2.0, 2.2)), 200.0, 2.8),
        ("Studio_Rim_Light", Vector((-2.4, 3.6, 3.4)), 340.0, 1.8),
    ):
        lobj = bpy.data.objects.get(lname)
        if lobj is not None and lobj.type == "LIGHT":
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = size
            toolkit._point_at(lobj, cam_target)
    return export_col


def _build_single_finish_icon(slug: str, shape_kind: str) -> Path:
    cam_loc = Vector((2.35, -2.55, 1.45))
    cam_target = Vector((0.0, 0.0, 0.04))
    col = _open_clean_scene(cam_loc, cam_target, lens=52.0)

    core_mat = _make_pbr_mat(slug)
    iron_mat = _make_pbr_mat("Metal_WroughtIron")
    brass_mat = _make_pbr_mat("Metal_AntiqueBrass")

    parts: list[bpy.types.Object] = []
    if shape_kind == "wood":
        # Thick beveled timber plank swatch tablet bound by forged iron corner straps + brass rivets
        slab_bm = mp.bm_box((0.0, 0.0, 0.0), (1.38, 0.34, 1.56))
        parts.append(mp.create_part(f"{slug}_PlankCore", slab_bm, core_mat, col, bevel_width=0.055, bevel_segments=2))
        for z_band in (-0.56, 0.56):
            band_bm = mp.bm_box((0.0, 0.0, z_band), (1.46, 0.40, 0.14))
            parts.append(mp.create_part(f"{slug}_Band_{z_band:+.2f}", band_bm, iron_mat, col, bevel_width=0.014))
            for x_riv in (-0.52, 0.52):
                riv_bm = mp.bm_cylinder((x_riv, -0.21, z_band), radius1=0.045, depth=0.05, segments=14, axis="Y")
                parts.append(mp.create_part(f"{slug}_Riv_{z_band:+.2f}_{x_riv:+.2f}", riv_bm, brass_mat, col, bevel_width=0.008))
    elif shape_kind == "stone":
        # Chamfered hexagonal/octagonal chiseled stone masonry block tablet with forged bronze collar
        oct_bm = mp.bm_cylinder((0.0, 0.0, 0.0), radius1=0.92, depth=0.42, segments=8, axis="Y")
        bmesh.ops.rotate(oct_bm, matrix=Matrix.Rotation(math.radians(22.5), 3, "Y"), verts=oct_bm.verts)
        parts.append(mp.create_part(f"{slug}_StoneTablet", oct_bm, core_mat, col, bevel_width=0.065, bevel_segments=2))
        ring_bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_outer=0.97, r_inner=0.84, depth=0.18, segments=8, axis="Y")
        bmesh.ops.rotate(ring_bm, matrix=Matrix.Rotation(math.radians(22.5), 3, "Y"), verts=ring_bm.verts)
        parts.append(mp.create_part(f"{slug}_StoneCollar", ring_bm, iron_mat, col, bevel_width=0.012))
    else:
        # Domed forged metallic swatch sphere with tilted guild filigree bezel (matches Phase 4 medallions)
        tilt_mat = Euler((math.radians(16.0), math.radians(-12.0), math.radians(18.0)), "XYZ").to_matrix().to_4x4()
        orb_bm = bmesh.new()
        bmesh.ops.create_uvsphere(orb_bm, u_segments=48, v_segments=24, radius=0.86)
        bmesh.ops.recalc_face_normals(orb_bm, faces=orb_bm.faces)
        parts.append(mp.create_part(f"{slug}_MetalOrb", orb_bm, core_mat, col, bevel_width=0.0))

        belt_bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_outer=0.95, r_inner=0.81, depth=0.17, segments=40, axis="Z")
        bmesh.ops.transform(belt_bm, matrix=tilt_mat, verts=belt_bm.verts)
        parts.append(mp.create_part(f"{slug}_Belt", belt_bm, iron_mat, col, bevel_width=0.012))

        for k in range(8):
            th = 2.0 * math.pi * k / 8.0
            riv_bm = mp.bm_cylinder((0.0, 0.0, 0.0), radius1=0.04, depth=0.055, segments=12, axis="Z")
            rot_out = Matrix.Rotation(math.radians(90.0), 4, "Y") @ Matrix.Rotation(-th, 4, "X")
            xf = tilt_mat @ Matrix.Translation(Vector((0.955 * math.cos(th), 0.955 * math.sin(th), 0.0))) @ rot_out
            bmesh.ops.transform(riv_bm, matrix=xf, verts=riv_bm.verts)
            parts.append(mp.create_part(f"{slug}_Riv_{k}", riv_bm, core_mat, col, bevel_width=0.005))

    for obj in parts:
        mp.apply_box_uv(obj.data, texels_per_meter=0.85)
        mp.apply_weighted_normals(obj)

    blend_path = SCENES_DIR / f"T_Icon_CustFinish_{slug}.blend"
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    return blend_path


def _build_reset_icon(slug: str, accent_rgba: tuple[float, float, float, float]) -> Path:
    cam_loc = Vector((2.2, -2.5, 1.35))
    cam_target = Vector((0.0, 0.0, 0.0))
    col = _open_clean_scene(cam_loc, cam_target, lens=52.0)

    iron_mat = _make_pbr_mat("Metal_WroughtIron")
    accent_mat = _make_solid_mat(f"M_ResetAccent_{slug}", accent_rgba, metallic=0.35, roughness=0.32)
    slash_mat = _make_solid_mat(f"M_ResetSlash_{slug}", (0.86, 0.20, 0.16, 1.0), metallic=0.15, roughness=0.38)

    parts: list[bpy.types.Object] = []
    # Guild medallion ring + neutral stone/ivory center + diagonal crimson reset bar
    disc_bm = mp.bm_cylinder((0.0, 0.0, 0.0), radius1=0.78, depth=0.22, segments=32, axis="Y")
    parts.append(mp.create_part(f"{slug}_Disc", disc_bm, accent_mat, col, bevel_width=0.03))
    ring_bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_outer=0.92, r_inner=0.74, depth=0.28, segments=32, axis="Y")
    parts.append(mp.create_part(f"{slug}_Ring", ring_bm, iron_mat, col, bevel_width=0.018))
    bar_bm = mp.bm_box((0.0, -0.02, 0.0), (1.56, 0.34, 0.18))
    bmesh.ops.rotate(bar_bm, matrix=Matrix.Rotation(math.radians(42.0), 3, "Y"), verts=bar_bm.verts)
    parts.append(mp.create_part(f"{slug}_Slash", bar_bm, slash_mat, col, bevel_width=0.022))

    for obj in parts:
        mp.apply_box_uv(obj.data, texels_per_meter=0.7)
        mp.apply_weighted_normals(obj)

    blend_path = SCENES_DIR / f"T_Icon_CustFinish_{slug}.blend"
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    return blend_path


def _build_pack_showcase_icon(stem: str, trio_slugs: tuple[str, str, str], shape_kind: str) -> Path:
    cam_loc = Vector((2.6, -3.1, 1.55))
    cam_target = Vector((0.0, 0.0, 0.05))
    col = _open_clean_scene(cam_loc, cam_target, lens=50.0)

    iron_mat = _make_pbr_mat("Metal_WroughtIron")
    mats = [_make_pbr_mat(s) for s in trio_slugs]
    offsets = [
        (Vector((-0.62, 0.24, -0.06)), Euler((0.0, math.radians(-14.0), math.radians(-10.0)), "XYZ"), 0.84),
        (Vector((0.0, -0.18, 0.10)), Euler((0.0, 0.0, 0.0), "XYZ"), 0.96),
        (Vector((0.62, 0.22, -0.06)), Euler((0.0, math.radians(14.0), math.radians(10.0)), "XYZ"), 0.84),
    ]
    parts: list[bpy.types.Object] = []
    for idx, ((loc, rot, scl), mat) in enumerate(zip(offsets, mats)):
        xf = Matrix.Translation(loc) @ rot.to_matrix().to_4x4() @ Matrix.Scale(scl, 4)
        if shape_kind == "wood":
            bm = mp.bm_box((0.0, 0.0, 0.0), (0.86, 0.24, 1.38))
            bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
            parts.append(mp.create_part(f"{stem}_P{idx}", bm, mat, col, bevel_width=0.04))
        elif shape_kind == "stone":
            bm = mp.bm_cylinder((0.0, 0.0, 0.0), radius1=0.66, depth=0.30, segments=8, axis="Y")
            bmesh.ops.rotate(bm, matrix=Matrix.Rotation(math.radians(22.5), 3, "Y"), verts=bm.verts)
            bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
            parts.append(mp.create_part(f"{stem}_S{idx}", bm, mat, col, bevel_width=0.04))
        else:
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=0.64)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)
            parts.append(mp.create_part(f"{stem}_M{idx}", bm, mat, col, bevel_width=0.0))

    # Subtle shared forged base plinth binding the trio
    plinth_bm = mp.bm_box((0.0, 0.08, -0.78), (1.85, 0.62, 0.16))
    parts.append(mp.create_part(f"{stem}_Base", plinth_bm, iron_mat, col, bevel_width=0.02))

    for obj in parts:
        mp.apply_box_uv(obj.data, texels_per_meter=0.9)
        mp.apply_weighted_normals(obj)

    blend_path = SCENES_DIR / f"{stem}.blend"
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    return blend_path


def _build_contact_sheet(items: list[tuple[str, Path]], out_path: Path) -> None:
    cols = 8
    rows = math.ceil(len(items) / cols)
    cell_w, cell_h = 200, 232
    sheet = Image.new("RGBA", (cols * cell_w, rows * cell_h), (43, 46, 52, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)
    except Exception:
        font = ImageFont.load_default()

    for idx, (label, path) in enumerate(items):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, r * cell_h
        tile = Image.open(path).convert("RGBA").resize((180, 180), Image.Resampling.LANCZOS)
        sheet.alpha_composite(tile, (x0 + 10, y0 + 10))
        draw.text((x0 + 8, y0 + 198), label[:24], fill=(235, 228, 210, 255), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(out_path, format="PNG")
    print(f"[QA] Saved icon contact sheet -> {out_path} ({len(items)} icons)")


def main() -> int:
    OUT_ICONS.mkdir(parents=True, exist_ok=True)
    OUT_QA.mkdir(parents=True, exist_ok=True)

    rendered: list[tuple[str, Path]] = []
    failed: list[str] = []

    def _render_and_check(stem: str, label: str, blend_path: Path) -> None:
        out_256 = OUT_ICONS / f"{stem}_256.png"
        out_512 = OUT_ICONS / f"{stem}_512.png"
        toolkit.cmd_render_icon(blend_path, out_256, out_512)
        rendered.append((label, out_512))
        for png in (out_512, out_256):
            mf, fw, fh, cy, clipped, w, h = measure_icon(png)
            if mf < 0.89 or mf > 0.95 or cy > 0.51 or clipped:
                failed.append(f"{png.name}(fill={mf:.3f},cy={cy:.3f},clip={clipped})")

    # 1. 32 Material Finishes
    for slug, shape_kind, label in ALL_FINISH_SPECS:
        bp = _build_single_finish_icon(slug, shape_kind)
        _render_and_check(f"T_Icon_CustFinish_{slug}", label, bp)

    # 2. 5 Reset Icons
    reset_specs = [
        ("ResetAll", "Reset All", (0.78, 0.74, 0.66, 1.0)),
        ("ResetWood", "Reset Wood", (0.58, 0.38, 0.20, 1.0)),
        ("ResetStone", "Reset Stone", (0.52, 0.54, 0.56, 1.0)),
        ("ResetPrimaryMetal", "Reset Frame Metal", (0.30, 0.32, 0.36, 1.0)),
        ("ResetAccentMetal", "Reset Accent Trim", (0.78, 0.58, 0.24, 1.0)),
    ]
    for slug, label, rgba in reset_specs:
        bp = _build_reset_icon(slug, rgba)
        _render_and_check(f"T_Icon_CustFinish_{slug}", label, bp)

    # 3. 6 Shop Pack Showcase Icons
    pack_specs = [
        ("T_Icon_Shop_Finishes_Timber1", "Shop: Timber I", ("Wood_TimberPlanks", "Wood_GoldenPine", "Wood_SilverMaple"), "wood"),
        ("T_Icon_Shop_Finishes_Timber2", "Shop: Timber II", ("Wood_Redwood", "Wood_Mahogany", "Wood_SmokedEbony"), "wood"),
        ("T_Icon_Shop_Finishes_Stone1", "Shop: Stone I", ("Stone_DarkBasalt", "Stone_CastleBrick", "Stone_Cobblestone"), "stone"),
        ("T_Icon_Shop_Finishes_Stone2", "Shop: Stone II", ("Stone_BurnishedMarble", "Stone_Sandstone", "Stone_ObsidianAshlar"), "stone"),
        ("T_Icon_Shop_Finishes_Metal1", "Shop: Metal I", ("Metal_AntiqueBrass", "Metal_HammeredCopper", "Metal_ForgedBronze"), "metal"),
        ("T_Icon_Shop_Finishes_Metal2", "Shop: Metal II", ("Metal_MithrilSteel", "Metal_Damascus", "Metal_SunGold"), "metal"),
    ]
    for stem, label, trio, kind in pack_specs:
        bp = _build_pack_showcase_icon(stem, trio, kind)
        _render_and_check(stem, label, bp)

    # 4. 4 Customizer SubCategory Icons
    cat_specs = [
        ("T_Icon_CSC_Finishes_Wood", "Cat: Timber", ("Wood_GoldenPine", "Wood_Redwood", "Wood_WarmOak"), "wood"),
        ("T_Icon_CSC_Finishes_Stone", "Cat: Stonework", ("Stone_DressedLimestone", "Stone_Sandstone", "Stone_BlueSlate"), "stone"),
        ("T_Icon_CSC_Finishes_PrimaryMetal", "Cat: Primary Metal", ("Metal_WroughtIron", "Metal_MithrilSteel", "Metal_Damascus"), "metal"),
        ("T_Icon_CSC_Finishes_AccentMetal", "Cat: Accent Trim", ("Metal_AntiqueBrass", "Metal_HammeredCopper", "Metal_SunGold"), "metal"),
    ]
    for stem, label, trio, kind in cat_specs:
        bp = _build_pack_showcase_icon(stem, trio, kind)
        _render_and_check(stem, label, bp)

    _build_contact_sheet(rendered, OUT_QA / "QA_CustomizerFinishIcons.png")
    if failed:
        print(f"[WARN] Some icons outside tight framing bounds ({len(failed)}): {failed[:8]}")
        return 1
    print(f"[OK] All {len(rendered)} Customizer finish icons rendered and passed framing audit!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
