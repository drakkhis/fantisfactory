#!/usr/bin/env python3
"""Render & QA the 6 Phase 4 Customizer Paint Finish icons (256px & 512px)."""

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

OUT_ICONS = REPO_ROOT / "assets" / "exports" / "shop" / "icons"
OUT_QA = REPO_ROOT / "assets" / "exports" / "shop" / "qa"
SCENES_DIR = REPO_ROOT / "build" / "icon_scenes" / "phase4"


def _make_metal_finish_mat(
    name: str,
    base_rgba: tuple[float, float, float, 1.0] | tuple[float, float, float, float],
    metallic: float,
    roughness: float,
    bump_scale: float = 18.0,
    bump_strength: float = 0.08,
    coat_weight: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_fake_user = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.06

    if bump_strength > 0.0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-520, -180)
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.location = (-300, -180)
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.55
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.location = (-100, -60)
        ramp.inputs["To Min"].default_value = max(0.04, roughness - 0.06)
        ramp.inputs["To Max"].default_value = min(0.95, roughness + 0.07)
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
        nt.links.new(ramp.outputs["Result"], bsdf.inputs["Roughness"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (0, -220)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _ensure_finish_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}
    for base_name in ("M_FF_WarmOak", "M_FF_WroughtIron", "M_FF_Brass", "M_FF_Copper", "M_FF_MithrilSteel"):
        if base_name in toolkit.CUSTOM_STARTER_MATERIALS:
            bc, nx, orm = toolkit.CUSTOM_STARTER_MATERIALS[base_name]
            mats[base_name] = toolkit._build_pbr_material_from_paths(base_name, bc, nx, orm)
        elif base_name in bpy.data.materials:
            mats[base_name] = bpy.data.materials[base_name]

    mats["M_FF_Finish_Copper"] = _make_metal_finish_mat(
        "M_FF_Finish_Copper", (0.86, 0.34, 0.18, 1.0), metallic=1.0, roughness=0.27, bump_scale=22.0, bump_strength=0.10
    )
    mats["M_FF_Finish_CopperRim"] = _make_metal_finish_mat(
        "M_FF_Finish_CopperRim", (0.58, 0.22, 0.12, 1.0), metallic=1.0, roughness=0.34, bump_scale=26.0, bump_strength=0.06
    )
    mats["M_FF_Finish_SunGold"] = _make_metal_finish_mat(
        "M_FF_Finish_SunGold", (0.95, 0.72, 0.20, 1.0), metallic=1.0, roughness=0.18, bump_scale=18.0, bump_strength=0.06, coat_weight=0.25
    )
    mats["M_FF_Finish_SunGoldRim"] = _make_metal_finish_mat(
        "M_FF_Finish_SunGoldRim", (0.68, 0.48, 0.12, 1.0), metallic=1.0, roughness=0.28, bump_scale=24.0, bump_strength=0.08
    )
    mats["M_FF_Finish_Mithril"] = _make_metal_finish_mat(
        "M_FF_Finish_Mithril", (0.66, 0.78, 0.90, 1.0), metallic=1.0, roughness=0.11, bump_scale=16.0, bump_strength=0.03, coat_weight=0.40
    )
    mats["M_FF_Finish_MithrilRim"] = _make_metal_finish_mat(
        "M_FF_Finish_MithrilRim", (0.42, 0.54, 0.68, 1.0), metallic=1.0, roughness=0.22, bump_scale=24.0, bump_strength=0.05
    )
    mats["M_FF_Finish_WroughtIron"] = _make_metal_finish_mat(
        "M_FF_Finish_WroughtIron", (0.12, 0.125, 0.14, 1.0), metallic=0.94, roughness=0.35, bump_scale=28.0, bump_strength=0.12
    )
    mats["M_FF_Finish_WroughtIronRim"] = _make_metal_finish_mat(
        "M_FF_Finish_WroughtIronRim", (0.28, 0.29, 0.32, 1.0), metallic=0.92, roughness=0.28, bump_scale=20.0, bump_strength=0.06
    )
    mats["M_FF_Finish_RawForged"] = _make_metal_finish_mat(
        "M_FF_Finish_RawForged", (0.50, 0.48, 0.46, 1.0), metallic=0.88, roughness=0.48, bump_scale=34.0, bump_strength=0.15
    )
    mats["M_FF_Finish_RawForgedRim"] = _make_metal_finish_mat(
        "M_FF_Finish_RawForgedRim", (0.24, 0.23, 0.22, 1.0), metallic=0.90, roughness=0.38, bump_scale=26.0, bump_strength=0.08
    )
    return mats


def _bm_uv_sphere(radius: float, segments: int = 48, rings: int = 24) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _open_clean_scene(cam_loc: Vector, cam_target: Vector, lens: float = 52.0) -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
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

    light_specs = [
        ("Studio_Key_Light", Vector((3.4, -3.2, 3.6)), 380.0, 2.2),
        ("Studio_Fill_Light", Vector((-3.8, -2.0, 2.0)), 170.0, 2.8),
        ("Studio_Rim_Light", Vector((-2.6, 3.6, 3.4)), 340.0, 1.8),
    ]
    for lname, loc, energy, size in light_specs:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None and lobj.type == "LIGHT":
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = size
            toolkit._point_at(lobj, cam_target)

    return export_col, _ensure_finish_materials()


def _build_finish_medallion(
    stem: str,
    core_mat_name: str,
    belt_mat_name: str,
    rivet_mat_name: str,
) -> tuple[Path, Vector, Vector]:
    cam_loc = Vector((2.6, -2.8, 1.35))
    cam_target = Vector((0.0, 0.0, 0.06))
    col, mats = _open_clean_scene(cam_loc, cam_target, lens=52.0)

    core_mat = mats[core_mat_name]
    belt_mat = mats[belt_mat_name]
    rivet_mat = mats[rivet_mat_name]

    tilt_euler = Euler((math.radians(16.0), math.radians(-12.0), math.radians(18.0)), "XYZ")
    tilt_mat = tilt_euler.to_matrix().to_4x4()

    parts: list[bpy.types.Object] = []
    # Main finish orb
    orb_bm = _bm_uv_sphere(0.86, segments=48, rings=24)
    orb_obj = mp.create_part(f"{stem}_CoreOrb", orb_bm, core_mat, col, bevel_width=0.0)
    parts.append(orb_obj)

    # Tilted equatorial guild filigree band
    belt_bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_outer=0.96, r_inner=0.80, depth=0.19, segments=40, axis="Z")
    bmesh.ops.transform(belt_bm, matrix=tilt_mat, verts=belt_bm.verts)
    belt_obj = mp.create_part(f"{stem}_FiligreeBelt", belt_bm, belt_mat, col, bevel_width=0.014)
    parts.append(belt_obj)

    # Twin upper/lower bezel trim rings framing the equatorial collar
    for z_off in (-0.115, 0.115):
        ring_bm = mp.bm_torus_tilted((0.0, 0.0, z_off), major_r=0.91, minor_r=0.028, rot_deg=(0.0, 0.0, 0.0), major_seg=40, minor_seg=10)
        bmesh.ops.transform(ring_bm, matrix=tilt_mat, verts=ring_bm.verts)
        parts.append(mp.create_part(f"{stem}_Bezel_{z_off:+.3f}", ring_bm, rivet_mat, col, bevel_width=0.0))

    # 8 forged rivet bosses around the tilted collar
    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        bx, by = 0.965 * math.cos(th), 0.965 * math.sin(th)
        riv_bm = mp.bm_cylinder((0.0, 0.0, 0.0), radius1=0.044, depth=0.06, segments=12, axis="Z")
        rot_out = Matrix.Rotation(math.radians(90.0), 4, "Y") @ Matrix.Rotation(-th, 4, "X")
        local_xf = tilt_mat @ Matrix.Translation(Vector((bx, by, 0.0))) @ rot_out
        bmesh.ops.transform(riv_bm, matrix=local_xf, verts=riv_bm.verts)
        parts.append(mp.create_part(f"{stem}_Rivet_{k}", riv_bm, rivet_mat, col, bevel_width=0.006))

    # Crest boss + hanging ring at top pole
    boss_bm = mp.bm_cylinder((0.0, 0.0, 0.89), radius1=0.16, depth=0.11, segments=20, axis="Z")
    parts.append(mp.create_part(f"{stem}_CrestBoss", boss_bm, belt_mat, col, bevel_width=0.012))
    eye_bm = mp.bm_torus_tilted((0.0, 0.0, 1.07), major_r=0.145, minor_r=0.036, rot_deg=(90.0, 0.0, 32.0), major_seg=28, minor_seg=10)
    parts.append(mp.create_part(f"{stem}_CrestRing", eye_bm, rivet_mat, col, bevel_width=0.0))

    for obj in parts:
        mp.apply_box_uv(obj.data, texels_per_meter=0.5)
        mp.apply_weighted_normals(obj)

    blend_path = SCENES_DIR / f"{stem}.blend"
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    return blend_path, cam_loc, cam_target


def _build_contact_sheet(icon_items: list[tuple[str, str, Path]], out_path: Path) -> None:
    cols, rows = 3, 2
    cell_w, cell_h = 340, 380
    sheet = Image.new("RGBA", (cols * cell_w, rows * cell_h), (43, 46, 52, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except Exception:
        font = ImageFont.load_default()

    for idx, (_stem, label, icon_path) in enumerate(icon_items):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, r * cell_h
        tile = Image.open(icon_path).convert("RGBA").resize((300, 300), Image.Resampling.LANCZOS)
        sheet.alpha_composite(tile, (x0 + 20, y0 + 16))
        draw.text((x0 + 20, y0 + 328), label, fill=(235, 228, 210, 255), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(out_path, format="PNG")
    print(f"[QA] Saved Paint Finish contact sheet -> {out_path}")


def main() -> int:
    specs = [
        ("T_Icon_Finish_Natural", "Natural Artisan Finish", "M_FF_WarmOak", "M_FF_WroughtIron", "M_FF_Brass"),
        ("T_Icon_Finish_Copper", "Burnished Copper", "M_FF_Finish_Copper", "M_FF_Finish_CopperRim", "M_FF_Finish_Copper"),
        ("T_Icon_Finish_SunGold", "Gilded Sun-Gold", "M_FF_Finish_SunGold", "M_FF_Finish_SunGoldRim", "M_FF_Finish_SunGold"),
        ("T_Icon_Finish_Mithril", "Polished Mithril", "M_FF_Finish_Mithril", "M_FF_Finish_MithrilRim", "M_FF_Finish_Mithril"),
        ("T_Icon_Finish_WroughtIron", "Dark Wrought Iron", "M_FF_Finish_WroughtIron", "M_FF_Finish_WroughtIronRim", "M_FF_Finish_WroughtIronRim"),
        ("T_Icon_Finish_RawForged", "Raw Forged Finish", "M_FF_Finish_RawForged", "M_FF_Finish_RawForgedRim", "M_FF_Finish_RawForged"),
    ]

    OUT_ICONS.mkdir(parents=True, exist_ok=True)
    OUT_QA.mkdir(parents=True, exist_ok=True)

    failed_audit: list[str] = []
    sheet_items: list[tuple[str, str, Path]] = []
    for stem, label, core_m, belt_m, rivet_m in specs:
        blend_path, _cam_loc, _cam_target = _build_finish_medallion(stem, core_m, belt_m, rivet_m)
        out_256 = OUT_ICONS / f"{stem}_256.png"
        out_512 = OUT_ICONS / f"{stem}_512.png"
        toolkit.cmd_render_icon(blend_path, out_256, out_512)
        sheet_items.append((stem, label, out_512))

        for png in (out_512, out_256):
            mf, fw, fh, cy, clipped, w, h = measure_icon(png)
            print(f"[AUDIT] {png.name}: fill={mf:.3f} ({fw:.3f}x{fh:.3f}) cy={cy:.3f} clipped={clipped} dim={w}x{h}")
            if mf < 0.89 or mf > 0.95 or cy > 0.51 or clipped:
                failed_audit.append(f"{png.name} (fill={mf:.3f}, cy={cy:.3f}, clipped={clipped})")

    _build_contact_sheet(sheet_items, OUT_QA / "QA_Phase4_PaintFinishIcons.png")

    if failed_audit:
        print(f"[ERROR] Paint Finish icon framing audit failed: {failed_audit}", file=sys.stderr)
        return 1

    print("[OK] All 6 Phase 4 Paint Finish icon pairs rendered and passed framing audit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
