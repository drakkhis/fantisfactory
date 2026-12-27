#!/usr/bin/env python3
"""Render & QA the 6 new Phase 3 Customizer Architectural Material icons (256px & 512px)."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TOOLS_DIR = REPO_ROOT / "tools"
MODELS_DIR = Path(__file__).resolve().parent
for p in (str(TOOLS_DIR), str(MODELS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402
from normalize_icons import measure_icon  # noqa: E402

OUT_ICONS = REPO_ROOT / "assets" / "exports" / "shop" / "icons"
OUT_QA = REPO_ROOT / "assets" / "exports" / "shop" / "qa"
SCENES_DIR = REPO_ROOT / "build" / "icon_scenes" / "phase3"
TEX_CUSTOM = REPO_ROOT / "assets" / "textures" / "custom"


def _ensure_phase3_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}
    for name in ("M_FF_StoneCobble", "M_FF_WroughtIron", "M_FF_Brass", "M_FF_WarmOak", "M_FF_TimberPlanks"):
        mat = bpy.data.materials.get(name)
        if mat is not None:
            mats[name] = mat

    p3_specs = {
        "M_FF_PolishedMarble": (
            TEX_CUSTOM / "polished_marble" / "T_FF_PolishedMarble_BaseColor.png",
            TEX_CUSTOM / "polished_marble" / "T_FF_PolishedMarble_NormalDX.png",
            TEX_CUSTOM / "polished_marble" / "T_FF_PolishedMarble_ORM.png",
        ),
        "M_FF_RivetedIronDeck": (
            TEX_CUSTOM / "riveted_iron_deck" / "T_FF_RivetedIronDeck_BaseColor.png",
            TEX_CUSTOM / "riveted_iron_deck" / "T_FF_RivetedIronDeck_NormalDX.png",
            TEX_CUSTOM / "riveted_iron_deck" / "T_FF_RivetedIronDeck_ORM.png",
        ),
        "M_FF_IronBastionWall": (
            TEX_CUSTOM / "iron_bastion_wall" / "T_FF_IronBastionWall_BaseColor.png",
            TEX_CUSTOM / "iron_bastion_wall" / "T_FF_IronBastionWall_NormalDX.png",
            TEX_CUSTOM / "iron_bastion_wall" / "T_FF_IronBastionWall_ORM.png",
        ),
        "M_FF_PatinaCopperRoof": (
            TEX_CUSTOM / "patina_copper_roof" / "T_FF_PatinaCopperRoof_BaseColor.png",
            TEX_CUSTOM / "patina_copper_roof" / "T_FF_PatinaCopperRoof_NormalDX.png",
            TEX_CUSTOM / "patina_copper_roof" / "T_FF_PatinaCopperRoof_ORM.png",
        ),
    }
    for mname, (bc, nx, orm) in p3_specs.items():
        mats[mname] = toolkit._build_pbr_material_from_paths(mname, bc, nx, orm)

    # Leaded crystal conservatory skylight glass tuned for crisp Cycles studio reflections on alpha background
    glass_name = "M_FF_ConservatoryGlass"
    glass = bpy.data.materials.get(glass_name) or bpy.data.materials.new(name=glass_name)
    glass.use_nodes = True
    glass.use_fake_user = True
    nt = glass.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (320, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (40, 0)
    bsdf.inputs["Base Color"].default_value = (0.66, 0.86, 0.94, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["IOR"].default_value = 1.48
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.35
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.03
    bsdf.inputs["Alpha"].default_value = 0.44
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats[glass_name] = glass
    return mats


def _open_clean_scene(cam_loc: Vector, cam_target: Vector, lens: float = 45.0) -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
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

    # Scale studio 3-point lights outward cleanly for 8m architectural blocks/roofs
    light_specs = [
        ("Studio_Key_Light", Vector((11.5, -10.5, 11.5)), 2200.0, 4.5),
        ("Studio_Fill_Light", Vector((-12.0, -7.5, 7.5)), 900.0, 5.5),
        ("Studio_Rim_Light", Vector((-9.0, 12.0, 10.0)), 1450.0, 3.8),
    ]
    for lname, loc, energy, size in light_specs:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None and lobj.type == "LIGHT":
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = size
            toolkit._point_at(lobj, cam_target)

    return export_col, _ensure_phase3_materials()


def _finalize_parts(parts: list[bpy.types.Object], texels_per_meter: float = 0.25) -> None:
    for obj in parts:
        mp.apply_box_uv(obj.data, texels_per_meter=texels_per_meter)
        mp.apply_weighted_normals(obj)


def _build_foundation_block(
    stem: str,
    body_mat_name: str,
    trim_mat_name: str,
    dado_mat_name: str | None = None,
) -> tuple[Path, Vector, Vector]:
    cam_loc = Vector((12.4, -12.4, 9.2))
    cam_target = Vector((0.0, 0.0, 1.0))
    col, mats = _open_clean_scene(cam_loc, cam_target, lens=45.0)
    body_mat = mats[body_mat_name]
    trim_mat = mats[trim_mat_name]
    dado_mat = mats[dado_mat_name] if dado_mat_name else trim_mat

    parts: list[bpy.types.Object] = []
    # Main 8x8x2m chamfered foundation slab
    parts.append(mp.create_part(f"{stem}_Core", mp.bm_box((0.0, 0.0, 1.0), (7.86, 7.86, 1.88)), body_mat, col, bevel_width=0.05))
    # Stepped base plinth & upper deck coping rim (clean proud step -> zero Z-fighting)
    parts.append(mp.create_part(f"{stem}_BasePlinth", mp.bm_box((0.0, 0.0, 0.14), (8.00, 8.00, 0.28)), trim_mat, col, bevel_width=0.03))
    parts.append(mp.create_part(f"{stem}_TopCopingRim", mp.bm_box((0.0, 0.0, 1.88), (8.02, 8.02, 0.16)), body_mat, col, bevel_width=0.035))
    # Mid dado trim band
    parts.append(mp.create_part(f"{stem}_DadoBand", mp.bm_box((0.0, 0.0, 1.02), (7.94, 7.94, 0.14)), dado_mat, col, bevel_width=0.02))

    # Corner forged piers / brackets tying sides together cleanly
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * 3.84, sy * 3.84
            parts.append(mp.create_part(f"{stem}_CornerPier_{int(sx)}_{int(sy)}", mp.bm_box((cx, cy, 1.02), (0.42, 0.42, 1.98)), trim_mat, col, bevel_width=0.025))
            # Rivet / tie plate bosses on outer faces
            parts.append(mp.create_part(f"{stem}_StrapX_{int(sx)}_{int(sy)}", mp.bm_box((cx, sy * 2.1, 1.02), (0.34, 0.30, 1.72)), trim_mat, col, bevel_width=0.015))
            parts.append(mp.create_part(f"{stem}_StrapY_{int(sx)}_{int(sy)}", mp.bm_box((sx * 2.1, cy, 1.02), (0.30, 0.34, 1.72)), trim_mat, col, bevel_width=0.015))

    _finalize_parts(parts, texels_per_meter=0.25)
    blend_path = SCENES_DIR / f"{stem}.blend"
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    return blend_path, cam_loc, cam_target


def _build_iron_bastion_wall(stem: str) -> tuple[Path, Vector, Vector]:
    cam_loc = Vector((10.5, -12.0, 4.8))
    cam_target = Vector((0.0, 0.0, 2.0))
    col, mats = _open_clean_scene(cam_loc, cam_target, lens=45.0)
    wall_mat = mats["M_FF_IronBastionWall"]
    iron_mat = mats["M_FF_WroughtIron"]

    parts: list[bpy.types.Object] = []
    # Main 8x4x0.42m bastion wall panel
    parts.append(mp.create_part(f"{stem}_WallCore", mp.bm_box((0.0, 0.0, 2.0), (7.86, 0.42, 3.88)), wall_mat, col, bevel_width=0.03))
    # Heavy forged base sill and top crenellated coping cap
    parts.append(mp.create_part(f"{stem}_BaseSill", mp.bm_box((0.0, 0.0, 0.16), (8.02, 0.56, 0.32)), iron_mat, col, bevel_width=0.025))
    parts.append(mp.create_part(f"{stem}_TopCoping", mp.bm_box((0.0, 0.0, 3.86), (8.04, 0.58, 0.28)), iron_mat, col, bevel_width=0.03))
    # Mid horizontal tie belt
    parts.append(mp.create_part(f"{stem}_MidBelt", mp.bm_box((0.0, 0.0, 2.0), (7.94, 0.48, 0.16)), iron_mat, col, bevel_width=0.018))

    # Forged end pilasters & central buttress ribs
    for px in (-3.76, -1.25, 1.25, 3.76):
        w = 0.46 if abs(px) > 3.0 else 0.30
        d = 0.54 if abs(px) > 3.0 else 0.50
        parts.append(mp.create_part(f"{stem}_Pilaster_{px:+.2f}", mp.bm_box((px, 0.0, 2.0), (w, d, 3.96)), iron_mat, col, bevel_width=0.02))

    # Upper riveted bastion corbel lugs on front face
    for px in (-2.5, 0.0, 2.5):
        parts.append(mp.create_part(f"{stem}_Lug_{px:+.1f}", mp.bm_box((px, -0.26, 3.50), (0.36, 0.12, 0.28)), iron_mat, col, bevel_width=0.015))

    _finalize_parts(parts, texels_per_meter=0.25)
    blend_path = SCENES_DIR / f"{stem}.blend"
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    return blend_path, cam_loc, cam_target


def _tilt_mesh_for_roof(obj: bpy.types.Object, angle_rad: float, z_shift: float) -> None:
    """Apply slope rotation in object data after UVs so standing seams align cleanly down-slope."""
    rot = Matrix.Translation(Vector((0.0, 0.0, z_shift))) @ Matrix.Rotation(-angle_rad, 4, "Y")
    obj.data.transform(rot)
    obj.data.update()


def _build_copper_roof(stem: str) -> tuple[Path, Vector, Vector]:
    cam_loc = Vector((12.4, -12.4, 9.0))
    cam_target = Vector((0.0, 0.0, 1.15))
    col, mats = _open_clean_scene(cam_loc, cam_target, lens=45.0)
    copper_mat = mats["M_FF_PatinaCopperRoof"]
    oak_mat = mats["M_FF_WarmOak"]
    brass_mat = mats["M_FF_Brass"]

    slope_angle = math.atan2(2.0, 8.0)  # 2m rise across 8m span
    slope_len = math.hypot(8.0, 2.0)

    parts_pre_tilt: list[bpy.types.Object] = []
    # Main sloped standing-seam copper roof slab (box-UV'd flat first so U aligns with slope!)
    parts_pre_tilt.append(mp.create_part(f"{stem}_CopperDeck", mp.bm_box((0.0, 0.0, 0.12), (slope_len, 7.92, 0.16)), copper_mat, col, bevel_width=0.025))
    # Lower oak timber roof sheathing & rafters underneath
    parts_pre_tilt.append(mp.create_part(f"{stem}_OakDeck", mp.bm_box((0.0, 0.0, -0.04), (slope_len - 0.10, 7.80, 0.14)), oak_mat, col, bevel_width=0.02))
    for ry in (-3.6, -1.8, 0.0, 1.8, 3.6):
        parts_pre_tilt.append(mp.create_part(f"{stem}_Rafter_{ry:+.1f}", mp.bm_box((0.0, ry, -0.18), (slope_len - 0.08, 0.24, 0.22)), oak_mat, col, bevel_width=0.015))
    # Upper brass ridge flashing & lower eave gutter trim
    parts_pre_tilt.append(mp.create_part(f"{stem}_RidgeFlashing", mp.bm_box((slope_len * 0.5 - 0.10, 0.0, 0.16), (0.28, 8.02, 0.22)), brass_mat, col, bevel_width=0.02))
    parts_pre_tilt.append(mp.create_part(f"{stem}_EaveTrim", mp.bm_box((-slope_len * 0.5 + 0.08, 0.0, 0.06), (0.24, 8.02, 0.22)), brass_mat, col, bevel_width=0.02))
    # Bargeboard rake beams along Y = +/-3.96
    for sy in (-1.0, 1.0):
        parts_pre_tilt.append(mp.create_part(f"{stem}_RakeBeam_{int(sy)}", mp.bm_box((0.0, sy * 3.92, 0.04), (slope_len + 0.04, 0.22, 0.34)), oak_mat, col, bevel_width=0.02))

    _finalize_parts(parts_pre_tilt, texels_per_meter=0.25)
    for obj in parts_pre_tilt:
        _tilt_mesh_for_roof(obj, slope_angle, z_shift=1.15)
        mp.apply_weighted_normals(obj)

    blend_path = SCENES_DIR / f"{stem}.blend"
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    return blend_path, cam_loc, cam_target


def _build_conservatory_roof(stem: str) -> tuple[Path, Vector, Vector]:
    cam_loc = Vector((12.4, -12.4, 9.0))
    cam_target = Vector((0.0, 0.0, 1.15))
    col, mats = _open_clean_scene(cam_loc, cam_target, lens=45.0)
    iron_mat = mats["M_FF_WroughtIron"]
    oak_mat = mats["M_FF_WarmOak"]
    brass_mat = mats["M_FF_Brass"]
    glass_mat = mats["M_FF_ConservatoryGlass"]

    slope_angle = math.atan2(2.0, 8.0)
    slope_len = math.hypot(8.0, 2.0)

    parts_pre_tilt: list[bpy.types.Object] = []
    # Main crystal glass roof skylight pane
    parts_pre_tilt.append(mp.create_part(f"{stem}_GlassPane", mp.bm_box((0.0, 0.0, 0.06), (slope_len - 0.24, 7.64, 0.06)), glass_mat, col, bevel_width=0.008))

    # Wrought-iron perimeter frame + ridge/eave sill
    parts_pre_tilt.append(mp.create_part(f"{stem}_TopRidgeFrame", mp.bm_box((slope_len * 0.5 - 0.14, 0.0, 0.08), (0.32, 8.02, 0.28)), iron_mat, col, bevel_width=0.02))
    parts_pre_tilt.append(mp.create_part(f"{stem}_BottomEaveFrame", mp.bm_box((-slope_len * 0.5 + 0.14, 0.0, 0.04), (0.32, 8.02, 0.28)), oak_mat, col, bevel_width=0.02))
    for sy in (-1.0, 1.0):
        parts_pre_tilt.append(mp.create_part(f"{stem}_SideFrame_{int(sy)}", mp.bm_box((0.0, sy * 3.86, 0.04), (slope_len, 0.30, 0.30)), iron_mat, col, bevel_width=0.02))

    # Interior leaded skylight grid (3 sloped mullions along X + 2 transverse purlins along Y)
    for my in (-1.92, 0.0, 1.92):
        parts_pre_tilt.append(mp.create_part(f"{stem}_Mullion_{my:+.2f}", mp.bm_box((0.0, my, 0.06), (slope_len - 0.24, 0.16, 0.18)), iron_mat, col, bevel_width=0.015))
    for px in (-slope_len / 6.0, slope_len / 6.0):
        parts_pre_tilt.append(mp.create_part(f"{stem}_Transom_{px:+.2f}", mp.bm_box((px, 0.0, 0.04), (0.14, 7.68, 0.16)), iron_mat, col, bevel_width=0.012))

    # Brass corner bosses at perimeter intersections
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts_pre_tilt.append(mp.create_part(f"{stem}_CornerBoss_{int(sx)}_{int(sy)}", mp.bm_box((sx * (slope_len * 0.5 - 0.16), sy * 3.86, 0.12), (0.36, 0.36, 0.24)), brass_mat, col, bevel_width=0.02))

    _finalize_parts(parts_pre_tilt, texels_per_meter=0.25)
    for obj in parts_pre_tilt:
        _tilt_mesh_for_roof(obj, slope_angle, z_shift=1.15)
        mp.apply_weighted_normals(obj)

    blend_path = SCENES_DIR / f"{stem}.blend"
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    return blend_path, cam_loc, cam_target


def main() -> int:
    jobs = [
        ("T_Icon_CobbleFoundation", lambda: _build_foundation_block("T_Icon_CobbleFoundation", "M_FF_StoneCobble", "M_FF_WroughtIron")),
        ("T_Icon_IronDeckFoundation", lambda: _build_foundation_block("T_Icon_IronDeckFoundation", "M_FF_RivetedIronDeck", "M_FF_WroughtIron", "M_FF_Brass")),
        ("T_Icon_MarbleFoundation", lambda: _build_foundation_block("T_Icon_MarbleFoundation", "M_FF_PolishedMarble", "M_FF_Brass")),
        ("T_Icon_IronBastionWall", lambda: _build_iron_bastion_wall("T_Icon_IronBastionWall")),
        ("T_Icon_CopperRoof", lambda: _build_copper_roof("T_Icon_CopperRoof")),
        ("T_Icon_ConservatoryRoof", lambda: _build_conservatory_roof("T_Icon_ConservatoryRoof")),
    ]

    OUT_ICONS.mkdir(parents=True, exist_ok=True)
    OUT_QA.mkdir(parents=True, exist_ok=True)

    failed_audit: list[str] = []
    for icon_stem, builder in jobs:
        blend_path, cam_loc, cam_target = builder()
        out_256 = OUT_ICONS / f"{icon_stem}_256.png"
        out_512 = OUT_ICONS / f"{icon_stem}_512.png"
        qa_path = OUT_QA / f"QA_{icon_stem}.png"

        toolkit.cmd_render_icon(blend_path, out_256, out_512)
        mp.render_qa_sheet(blend_path, qa_path, cam_loc, cam_target, cam_lens=45.0, samples=28)

        for png in (out_512, out_256):
            mf, fw, fh, cy, clipped, w, h = measure_icon(png)
            print(f"[AUDIT] {png.name}: fill={mf:.3f} ({fw:.3f}x{fh:.3f}) cy={cy:.3f} clipped={clipped} dim={w}x{h}")
            if mf < 0.89 or mf > 0.95 or cy > 0.51 or clipped:
                failed_audit.append(f"{png.name} (fill={mf:.3f}, cy={cy:.3f}, clipped={clipped})")

    if failed_audit:
        print(f"[ERROR] Icon framing audit failed for: {failed_audit}", file=sys.stderr)
        return 1

    print("[OK] All 6 Phase 3 Customizer icon pairs rendered, QA'd, and passed framing audit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
