#!/usr/bin/env python3
"""
High-Poly Blender Cycles Baker, Assembler, FBX Exporter, Icon Renderer & UE5 Manifest
Generator for the 5 new FantisFactory Guild Shop Item Packs (25 High-Poly props).

Pipeline per prop:
  1. Cycles High-to-Low Bake (via bake_direct3d_pbr_maps.py):
       - Input:  pipeline/ai_refinement/temp/<slug>_comfy_outputs.json
       - Output: pipeline/ai_refinement/clean_retopo/<slug>_baked.blend
                 assets/textures/custom/shop_packs/T_FF_<Name>_{BaseColor,NormalDX,ORM}.png
       - Hero centerpieces use 2048px PBR maps; compact/medium props use 1024px PBR maps
         so the total .smod stays safely below ficsit.app's 1.00 GB limit.
  2. Blender Assembly & Export (in-process when run under /usr/bin/blender, or spawned):
       - Scales proportionally to realistic Satisfactory dimensions.
       - Floor props: centered XY at (0, 0), grounded at min_z = 0.0.
       - Wall props: back flush at min_x = 0.0 extending outward into +X, centered Y/Z at 0.0
         (matching AFFWallTorchHologram +X outward snap).
       - Creates UV1 Lightmap, applies WeightedNormal, white BYTE_COLOR Col, convex UCX hull.
       - Saves assets/blender/shop/SM_FF_<Name>.blend
       - Exports assets/exports/shop/SM_FF_<Name>.fbx
       - Renders auto-framed 512px & 256px icons into assets/exports/shop/icons/
       - Renders 3-angle QA strip into assets/exports/shop/qa/QA_SM_FF_<Name>.png
  3. UE5 Manifest Update (--update-manifest):
       - Merges all built meshes, materials (5-ShaderMapHash compliant M_FF_MasterPBR with
         MacroColorStrength=0.0 & Distance*=0.0), and icons into ue_import_manifest.json
         and writes a scoped manifest to /tmp/shop_decor_packs_manifest.json.

Usage (host Python driver):
  .venv/bin/python tools/models/build_shop_decor_packs.py --all
  .venv/bin/python tools/models/build_shop_decor_packs.py --only prop_stone_well
  .venv/bin/python tools/models/build_shop_decor_packs.py --update-manifest
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMP_DIR = REPO_ROOT / "pipeline" / "ai_refinement" / "temp"
RETOPO_DIR = REPO_ROOT / "pipeline" / "ai_refinement" / "clean_retopo"
TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "shop_packs"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "shop"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "shop"
ICON_DIR = EXPORT_DIR / "icons"
QA_DIR = EXPORT_DIR / "qa"
MANIFEST_PATH = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest.json"
SCOPED_MANIFEST_PATH = Path("/tmp/shop_decor_packs_manifest.json")
BAKER_SCRIPT = (
    REPO_ROOT
    / ".agents"
    / "skills"
    / "fantisfactory-machine-from-concept"
    / "scripts"
    / "bake_direct3d_pbr_maps.py"
)
BLENDER_BIN = "/usr/bin/blender"


@dataclass(frozen=True)
class PropSpec:
    slug: str
    asset_suffix: str  # e.g. Prop_StoneWell -> SM_FF_Prop_StoneWell, M_FF_Prop_StoneWell, T_Icon_Prop_StoneWell_512
    target_height_m: float
    max_width_m: float
    mount: str  # "floor" or "wall"
    target_tris: int
    tex_res: int
    yaw_deg: float = 0.0
    lod_group: str = "SmallProp"
    flip_wall_front: bool = False
    voxel_div: float = 220.0


PROP_SPECS: list[PropSpec] = [
    # Pack 1 — Guild Square & Town Commons
    PropSpec("prop_stone_well", "Prop_StoneWell", 2.85, 2.20, "floor", 24000, 2048, lod_group="LargeProp"),
    PropSpec("prop_guild_notice_board", "Prop_GuildNoticeBoard", 2.45, 2.05, "floor", 20000, 1024, lod_group="LargeProp"),
    PropSpec("prop_market_stall", "Prop_MarketStall", 2.85, 3.30, "floor", 26000, 2048, lod_group="LargeProp"),
    PropSpec("prop_courtyard_bench", "Prop_CourtyardBench", 1.05, 2.15, "floor", 15000, 1024),
    PropSpec("prop_guild_signpost", "Prop_GuildSignpost", 2.85, 1.50, "floor", 15000, 1024),
    # Pack 2 — Quarry, Mine & Smithy Yard
    PropSpec("prop_ore_stone_cart", "Prop_OreStoneCart", 1.25, 2.40, "floor", 22000, 1024, lod_group="LargeProp"),
    PropSpec("prop_anvil_quench", "Prop_AnvilQuench", 1.15, 1.85, "floor", 20000, 1024),
    PropSpec("prop_firewood_rack", "Prop_FirewoodRack", 1.85, 2.30, "floor", 18000, 1024, lod_group="LargeProp"),
    PropSpec("prop_quarry_winch", "Prop_QuarryWinch", 2.85, 2.50, "floor", 24000, 1024, lod_group="LargeProp"),
    PropSpec("prop_coal_bunker", "Prop_CoalBunker", 1.55, 2.15, "floor", 20000, 1024, lod_group="LargeProp", voxel_div=420.0),
    # Pack 3 — Guild Garrison & Training Yard
    PropSpec("prop_training_dummy", "Prop_TrainingDummy", 2.05, 1.65, "floor", 24000, 1024),
    PropSpec("prop_archery_target", "Prop_ArcheryTarget", 1.95, 1.45, "floor", 20000, 1024),
    PropSpec("prop_weapon_rack", "Prop_WeaponRack", 2.05, 2.20, "floor", 22000, 1024, lod_group="LargeProp"),
    PropSpec("prop_sentry_bell", "Prop_SentryBell", 2.80, 1.40, "floor", 20000, 1024, lod_group="LargeProp"),
    PropSpec("prop_wall_shield", "Prop_WallShield", 1.65, 1.45, "wall", 22000, 1024, flip_wall_front=True),
    # Pack 4 — Dragon Trophies & Sky-Hunter Relics
    PropSpec("prop_dragon_head_trophy", "Prop_DragonHeadTrophy", 1.95, 1.65, "wall", 34000, 2048, lod_group="LargeProp"),
    PropSpec("prop_dragon_skull_pedestal", "Prop_DragonSkullPedestal", 2.40, 2.30, "floor", 32000, 2048, lod_group="LargeProp"),
    PropSpec("prop_dragon_claw_urn", "Prop_DragonClawUrn", 1.75, 1.35, "floor", 24000, 1024, voxel_div=420.0),
    PropSpec("prop_sky_spyglass", "Prop_SkySpyglass", 1.95, 1.65, "floor", 22000, 1024),
    PropSpec("prop_dragon_tapestry", "Prop_DragonTapestry", 3.10, 1.85, "wall", 20000, 1024, lod_group="LargeProp", flip_wall_front=True),
    # Pack 5 — Alchemist's Sanctum & Arcane Study
    PropSpec("prop_potion_cabinet", "Prop_PotionCabinet", 2.55, 1.75, "floor", 28000, 2048, lod_group="LargeProp"),
    PropSpec("prop_grimoire_lectern", "Prop_GrimoireLectern", 1.55, 1.25, "floor", 22000, 1024),
    PropSpec("prop_celestial_orrery", "Prop_CelestialOrrery", 2.25, 1.65, "floor", 32000, 2048, lod_group="LargeProp"),
    PropSpec("prop_arcane_crystal_plinth", "Prop_ArcaneCrystalPlinth", 2.45, 1.25, "floor", 24000, 1024),
    PropSpec("prop_alchemical_cauldron", "Prop_AlchemicalCauldron", 2.05, 2.15, "floor", 26000, 1024, lod_group="LargeProp"),
]

SPEC_BY_SLUG = {s.slug: s for s in PROP_SPECS}


def _comfy_meta(slug: str) -> dict | None:
    p = TEMP_DIR / f"{slug}_comfy_outputs.json"
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        for k in ("highpoly_glb", "textured_glb", "basecolor_png", "roughness_png", "metallic_png"):
            if not data.get(k) or not Path(data[k]).is_file():
                return None
        return data
    except Exception:
        return None


def _bake_outputs(spec: PropSpec) -> tuple[Path, Path, Path, Path]:
    baked_blend = RETOPO_DIR / f"{spec.slug}_baked.blend"
    prefix = f"T_FF_{spec.asset_suffix}"
    return (
        baked_blend,
        TEX_DIR / f"{prefix}_BaseColor.png",
        TEX_DIR / f"{prefix}_NormalDX.png",
        TEX_DIR / f"{prefix}_ORM.png",
    )


def _assemble_outputs(spec: PropSpec) -> tuple[Path, Path, Path, Path, Path]:
    mesh_name = f"SM_FF_{spec.asset_suffix}"
    return (
        BLEND_DIR / f"{mesh_name}.blend",
        EXPORT_DIR / f"{mesh_name}.fbx",
        ICON_DIR / f"T_Icon_{spec.asset_suffix}_512.png",
        ICON_DIR / f"T_Icon_{spec.asset_suffix}_256.png",
        QA_DIR / f"QA_{mesh_name}.png",
    )


def _run_bake_for_spec(spec: PropSpec, force: bool, force_cpu: bool) -> bool:
    meta = _comfy_meta(spec.slug)
    if meta is None:
        print(f"[SKIP-BAKE] {spec.slug}: ComfyUI outputs not ready yet.", flush=True)
        return False

    baked_blend, bc, nx, orm = _bake_outputs(spec)
    if not force and baked_blend.is_file() and bc.is_file() and nx.is_file() and orm.is_file():
        print(f"[OK-BAKE] {spec.slug}: already baked ({baked_blend.name}).", flush=True)
        return True

    RETOPO_DIR.mkdir(parents=True, exist_ok=True)
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [
        BLENDER_BIN,
        "--background",
        "--python-exit-code", "1",
        "--python", str(BAKER_SCRIPT),
        "--",
        "--high", meta["highpoly_glb"],
        "--textured", meta["textured_glb"],
        "--basecolor", meta["basecolor_png"],
        "--roughness", meta["roughness_png"],
        "--metallic", meta["metallic_png"],
        "--target-faces", str(spec.target_tris),
        "--voxel-div", str(spec.voxel_div),
        "--res", str(spec.tex_res),
        "--samples", "32",
        "--out-tex-dir", str(TEX_DIR),
        "--tex-prefix", f"T_FF_{spec.asset_suffix}",
        "--mat-name", f"M_FF_{spec.asset_suffix}",
        "--out-blend", str(baked_blend),
    ]
    if force_cpu:
        cmd.append("--cpu")
    print(f"\n=== [BAKE] {spec.slug} ({spec.target_tris} tris, {spec.tex_res}px) ===", flush=True)
    rc = subprocess.run(cmd, cwd=str(REPO_ROOT)).returncode
    if rc != 0 or not baked_blend.is_file():
        print(f"[FAIL-BAKE] {spec.slug} (rc={rc})", flush=True)
        return False
    return True


def _assemble_in_blender(spec: PropSpec) -> int:
    import bpy
    from mathutils import Matrix, Vector

    sys.path.insert(0, str(REPO_ROOT / "tools" / "models"))
    sys.path.insert(0, str(REPO_ROOT / "tools"))
    import blender_ue_toolkit as toolkit  # noqa: E402
    import mesh_primitives as mp  # noqa: E402

    baked_blend, bc_tex, nx_tex, orm_tex = _bake_outputs(spec)
    blend_out, fbx_out, icon512_out, icon256_out, qa_out = _assemble_outputs(spec)

    if not baked_blend.is_file():
        raise FileNotFoundError(f"Missing baked blend: {baked_blend}")

    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for obj in list(export_col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    with bpy.data.libraries.load(str(baked_blend), link=False) as (data_from, data_to):
        if "LowMesh" not in data_from.objects:
            raise RuntimeError(f"LowMesh not found in {baked_blend}")
        data_to.objects = ["LowMesh"]
    lo = bpy.data.objects.get("LowMesh") or data_to.objects[0]
    toolkit._link_exclusively(lo, export_col)

    # Keep only UVMap before assigning material & transforms
    if len(lo.data.uv_layers) == 0:
        lo.data.uv_layers.new(name="UVMap")
    else:
        if "UVMap" not in lo.data.uv_layers:
            lo.data.uv_layers[0].name = "UVMap"
        for uv in list(lo.data.uv_layers):
            if uv.name != "UVMap":
                lo.data.uv_layers.remove(uv)
    lo.data.uv_layers.active = lo.data.uv_layers["UVMap"]
    lo.data.uv_layers["UVMap"].active_render = True

    mat_name = f"M_FF_{spec.asset_suffix}"
    mat = toolkit._build_pbr_material_from_paths(mat_name, bc_tex, nx_tex, orm_tex)
    lo.data.materials.clear()
    lo.data.materials.append(mat)

    bpy.ops.object.select_all(action="DESELECT")
    lo.select_set(True)
    bpy.context.view_layer.objects.active = lo
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    if abs(spec.yaw_deg) > 1e-4:
        lo.rotation_euler = (0.0, 0.0, math.radians(spec.yaw_deg))
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Wall props: auto-orient thin depth axis along X, wide face along Y, sculpted relief pointing +X
    if spec.mount == "wall":
        pts0 = [lo.matrix_world @ Vector(c) for c in lo.bound_box]
        sx0 = max(p.x for p in pts0) - min(p.x for p in pts0)
        sy0 = max(p.y for p in pts0) - min(p.y for p in pts0)
        if sx0 > sy0:
            lo.rotation_euler = (0.0, 0.0, math.radians(90.0))
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        # Check whether the flat back is on -X or +X: the flat plaque back concentrates vertices near its extreme
        xs = sorted(v.co.x for v in lo.data.vertices)
        if xs:
            span = max(xs[-1] - xs[0], 1e-4)
            band = span * 0.14
            n_lo = sum(1 for x in xs if x <= xs[0] + band)
            n_hi = sum(1 for x in xs if x >= xs[-1] - band)
            if n_hi > n_lo * 1.15:
                lo.rotation_euler = (0.0, 0.0, math.radians(180.0))
                bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if spec.flip_wall_front:
            lo.rotation_euler = (0.0, 0.0, math.radians(180.0))
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Proportional scaling preserving sculpt aspect ratio while staying within height & width targets
    pts0 = [lo.matrix_world @ Vector(c) for c in lo.bound_box]
    mn0 = [min(p[i] for p in pts0) for i in range(3)]
    mx0 = [max(p[i] for p in pts0) for i in range(3)]
    sz0 = [max(mx0[i] - mn0[i], 1e-4) for i in range(3)]

    scale_h = spec.target_height_m / sz0[2]
    horiz_max = max(sz0[0], sz0[1])
    scale_w = spec.max_width_m / horiz_max
    s = min(scale_h, scale_w)
    lo.matrix_world = Matrix.Diagonal((s, s, s, 1.0)) @ lo.matrix_world
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    verts_co = [lo.matrix_world @ v.co for v in lo.data.vertices]
    min_x, max_x = min(v.x for v in verts_co), max(v.x for v in verts_co)
    min_y, max_y = min(v.y for v in verts_co), max(v.y for v in verts_co)
    min_z, max_z = min(v.z for v in verts_co), max(v.z for v in verts_co)

    if spec.mount == "wall":
        # Flush back at X=0 extending outward into +X, centered Y and Z at 0
        shift = Vector((-min_x, -(min_y + max_y) * 0.5, -(min_z + max_z) * 0.5))
    else:
        # Centered XY at (0,0), grounded cleanly at Z=0
        shift = Vector((-(min_x + max_x) * 0.5, -(min_y + max_y) * 0.5, -min_z))
    lo.location += shift
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    mesh_name = f"SM_FF_{spec.asset_suffix}"
    lo.name = mesh_name
    lo.data.name = f"{mesh_name}_Mesh"

    # If direct-baked LowMesh slightly exceeds High-Poly Hero ceiling (50k), weld tiny split seams & decimate cleanly preserving UV0
    cur_tris = sum(max(1, len(p.vertices) - 2) for p in lo.data.polygons)
    if cur_tris > 48000:
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0002)
        bpy.ops.object.mode_set(mode="OBJECT")
        dec = lo.modifiers.new(name="HeroCapDecimate", type="DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = 44000.0 / float(max(cur_tris, 1))
        dec.delimit = {"UV"}
        bpy.ops.object.modifier_apply(modifier=dec.name)
        new_tris = sum(max(1, len(p.vertices) - 2) for p in lo.data.polygons)
        if new_tris > 49500:
            dec2 = lo.modifiers.new(name="HeroCapDecimate2", type="DECIMATE")
            dec2.decimate_type = "COLLAPSE"
            dec2.ratio = 44000.0 / float(max(new_tris, 1))
            bpy.ops.object.modifier_apply(modifier=dec2.name)
            new_tris = sum(max(1, len(p.vertices) - 2) for p in lo.data.polygons)
        print(f"[DECIMATE-CAP] {mesh_name}: {cur_tris:,} -> {new_tris:,} tris", flush=True)

    # UV1 Lightmap
    uv1 = lo.data.uv_layers.new(name="Lightmap")
    lo.data.uv_layers.active = uv1
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    lo.data.uv_layers.active = lo.data.uv_layers["UVMap"]
    lo.data.uv_layers["UVMap"].active_render = True

    mp.apply_weighted_normals(lo)

    # White BYTE_COLOR vertex color attribute
    attr = lo.data.color_attributes.get("Col")
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            lo.data.color_attributes.remove(attr)
        attr = lo.data.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
    n_loops = len(lo.data.loops)
    if n_loops > 0:
        attr.data.foreach_set("color", [1.0] * (n_loops * 4))

    # Final bounds & convex UCX box
    pts = [lo.matrix_world @ Vector(c) for c in lo.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    center = [(mn[i] + mx[i]) * 0.5 for i in range(3)]
    tris = sum(max(1, len(p.vertices) - 2) for p in lo.data.polygons)

    mat_iron = mp.ensure_t0_materials()["M_FF_WroughtIron"]
    ucx = mp.create_part(
        f"UCX_{mesh_name}_Body",
        mp.bm_box(tuple(center), (max(sz[0], 0.12), max(sz[1], 0.12), max(sz[2], 0.12))),
        mat_iron,
        export_col,
        bevel_width=0.0,
        smooth=False,
    )
    ucx.display_type = "WIRE"
    ucx.hide_render = True

    # Auto-frame Studio_Icon_Camera & studio lights
    diag = math.sqrt(sz[0] ** 2 + sz[1] ** 2 + sz[2] ** 2)
    dist = max(diag * 1.48, 1.8)
    target = Vector(center)
    if spec.mount == "wall":
        # View from +X front-3/4 angle so wall plaque relief faces camera
        cam_dir = Vector((0.84, -0.46, 0.28)).normalized()
    else:
        cam_dir = Vector((0.68, -0.64, 0.36)).normalized()
    cam_loc = target + cam_dir * dist

    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 48.0
        toolkit._point_at(cam, target)
    for lname, offset_dir, energy in (
        ("Studio_Key_Light", Vector((0.75, -0.75, 0.90)), 220.0 * (dist / 3.5) ** 2),
        ("Studio_Fill_Light", Vector((-0.65, -0.60, 0.55)), 110.0 * (dist / 3.5) ** 2),
        ("Studio_Rim_Light", Vector((-0.55, 0.80, 0.85)), 140.0 * (dist / 3.5) ** 2),
    ):
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = target + offset_dir.normalized() * (dist * 1.35)
            lobj.data.energy = max(energy, 90.0)
            lobj.data.size = max(diag * 0.9, 1.5)
            toolkit._point_at(lobj, target)

    print(
        f"[OK-ASM] {mesh_name}: size=({sz[0]:.3f} x {sz[1]:.3f} x {sz[2]:.3f}) m, "
        f"min=({mn[0]:.3f},{mn[1]:.3f},{mn[2]:.3f}), max=({mx[0]:.3f},{mx[1]:.3f},{mx[2]:.3f}), "
        f"tris={tris:,}",
        flush=True,
    )
    if tris > 50000:
        raise RuntimeError(f"High-Poly Hero budget exceeded for {mesh_name}: {tris} > 50000")

    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    QA_DIR.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))
    rc = toolkit.cmd_validate_export(blend_out, fbx_out)
    if rc != 0:
        return rc

    # Render 256px & 512px normalized auto-framed icons via toolkit
    rc = toolkit.cmd_render_icon(blend_out, icon256_out, icon512_out)
    if rc != 0:
        return rc

    # Render 3-angle QA strip
    mp.render_qa_sheet(blend_out, qa_out, cam_loc, target, cam_lens=48.0, samples=24)
    return 0


def _run_assemble_for_spec(spec: PropSpec, force: bool) -> bool:
    baked_blend, _, _, _ = _bake_outputs(spec)
    if not baked_blend.is_file():
        print(f"[SKIP-ASM] {spec.slug}: baked blend not ready yet.", flush=True)
        return False

    blend_out, fbx_out, icon512_out, icon256_out, qa_out = _assemble_outputs(spec)
    if not force and blend_out.is_file() and fbx_out.is_file() and icon512_out.is_file() and icon256_out.is_file() and qa_out.is_file():
        print(f"[OK-ASM] {spec.slug}: already assembled & exported.", flush=True)
        return True

    cmd = [
        BLENDER_BIN,
        "--background",
        "--python-exit-code", "1",
        "--python", str(Path(__file__).resolve()),
        "--",
        "--blender-assemble-slug", spec.slug,
    ]
    print(f"\n=== [ASSEMBLE] {spec.slug} -> SM_FF_{spec.asset_suffix} ===", flush=True)
    rc = subprocess.run(cmd, cwd=str(REPO_ROOT)).returncode
    return rc == 0


def _update_manifests(slugs: list[str]) -> int:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    materials = data.setdefault("materials", [])
    icons = data.setdefault("icons", [])
    meshes = data.setdefault("meshes", [])

    mat_idx = {m["name"]: i for i, m in enumerate(materials)}
    icon_idx = {ic["name"]: i for i, ic in enumerate(icons)}
    mesh_idx = {ms["name"]: i for i, ms in enumerate(meshes)}

    scoped_mats = []
    scoped_icons = []
    scoped_meshes = []

    SHARED_MAT_OVERRIDES = {
        "prop_coal_bunker": {
            "M_FF_WarmOak": "/FantisFactory/Materials/M_FF_WarmOak",
            "M_FF_TimberPlanks": "/FantisFactory/Materials/M_FF_TimberPlanks",
            "M_FF_WroughtIron": "/FantisFactory/Materials/M_FF_WroughtIron",
            "M_FF_RoughStone": "/FantisFactory/Materials/M_FF_RoughStone",
            "M_FF_Brass": "/FantisFactory/Materials/M_FF_Brass",
            "M_FF_PortVoid": "/FantisFactory/Materials/M_FF_PortVoid",
        },
        "prop_dragon_claw_urn": {
            "M_FF_RoughStone": "/FantisFactory/Materials/M_FF_RoughStone",
            "M_FF_WroughtIron": "/FantisFactory/Materials/M_FF_WroughtIron",
            "M_FF_Brass": "/FantisFactory/Materials/M_FF_Brass",
            "M_FF_EmberGlow": "/FantisFactory/Materials/M_FF_EmberGlow",
        },
    }

    for slug in slugs:
        spec = SPEC_BY_SLUG[slug]
        _, bc, nx, orm = _bake_outputs(spec)
        _, fbx_out, icon512, icon256, _ = _assemble_outputs(spec)
        use_shared_mats = slug in SHARED_MAT_OVERRIDES
        if not (fbx_out.is_file() and icon512.is_file() and icon256.is_file()):
            print(f"[WARN-MANIFEST] Skipping incomplete prop {slug}", flush=True)
            continue
        if not use_shared_mats and not (bc.is_file() and nx.is_file() and orm.is_file()):
            print(f"[WARN-MANIFEST] Skipping incomplete textures for {slug}", flush=True)
            continue

        mat_name = f"M_FF_{spec.asset_suffix}"
        mesh_name = f"SM_FF_{spec.asset_suffix}"

        if not use_shared_mats:
            mat_entry = {
                "name": mat_name,
                "dest_folder": "/FantisFactory/Shop/Materials",
                "texture_folder": "/FantisFactory/Shop/Materials/Textures",
                "base_color": str(bc.relative_to(REPO_ROOT)),
                "normal_dx": str(nx.relative_to(REPO_ROOT)),
                "orm": str(orm.relative_to(REPO_ROOT)),
                "anti_tiling": {
                    "MacroScaleA": 0.001,
                    "MacroScaleB": 0.003,
                    "MacroColorStrength": 0.0,
                    "MacroRoughnessStrength": 0.0,
                    "RoughnessMin": 0.25,
                    "RoughnessMax": 0.95,
                    "FarRoughness": 0.55,
                    "DistanceBlendStart": 5000.0,
                    "DistanceBlendRange": 8000.0,
                    "DistanceRoughnessBlend": 0.0,
                    "DistanceNormalFade": 0.0,
                },
            }
            if mat_name in mat_idx:
                materials[mat_idx[mat_name]] = mat_entry
            else:
                mat_idx[mat_name] = len(materials)
                materials.append(mat_entry)
            scoped_mats.append(mat_entry)

        mesh_entry = {
            "name": mesh_name,
            "dest_folder": "/FantisFactory/Shop/Meshes",
            "fbx": str(fbx_out.relative_to(REPO_ROOT)),
            "scale": 1.0,
            "lod_group": spec.lod_group,
            "lightmap_res": 128,
            "materials": SHARED_MAT_OVERRIDES[slug] if use_shared_mats else {
                mat_name: f"/FantisFactory/Shop/Materials/{mat_name}"
            },
        }
        if mesh_name in mesh_idx:
            meshes[mesh_idx[mesh_name]] = mesh_entry
        else:
            mesh_idx[mesh_name] = len(meshes)
            meshes.append(mesh_entry)
        scoped_meshes.append(mesh_entry)

        # Standard 256/512 + optional HC/Mono twins if generated
        icon_candidates = [
            (f"T_Icon_{spec.asset_suffix}_256", "/FantisFactoryIcons/Shop/Icons", icon256),
            (f"T_Icon_{spec.asset_suffix}_512", "/FantisFactoryIcons/Shop/Icons", icon512),
            (f"T_Icon_{spec.asset_suffix}_HC_256", "/FantisFactoryIcons/Shop/Icons/HC", ICON_DIR / "hc" / f"T_Icon_{spec.asset_suffix}_HC_256.png"),
            (f"T_Icon_{spec.asset_suffix}_HC_512", "/FantisFactoryIcons/Shop/Icons/HC", ICON_DIR / "hc" / f"T_Icon_{spec.asset_suffix}_HC_512.png"),
            (f"T_Icon_{spec.asset_suffix}_Mono_256", "/FantisFactoryIcons/Shop/Icons/Mono", ICON_DIR / "mono" / f"T_Icon_{spec.asset_suffix}_Mono_256.png"),
            (f"T_Icon_{spec.asset_suffix}_Mono_512", "/FantisFactoryIcons/Shop/Icons/Mono", ICON_DIR / "mono" / f"T_Icon_{spec.asset_suffix}_Mono_512.png"),
        ]
        for ic_name, ic_dest, ic_path in icon_candidates:
            if not ic_path.is_file():
                continue
            ic_entry = {
                "name": ic_name,
                "dest_folder": ic_dest,
                "file": str(ic_path.relative_to(REPO_ROOT)),
            }
            if ic_name in icon_idx:
                icons[icon_idx[ic_name]] = ic_entry
            else:
                icon_idx[ic_name] = len(icons)
                icons.append(ic_entry)
            scoped_icons.append(ic_entry)

    MANIFEST_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    scoped = {
        "shared": data.get("shared", {}),
        "materials": scoped_mats,
        "icons": scoped_icons,
        "meshes": scoped_meshes,
    }
    SCOPED_MANIFEST_PATH.write_text(json.dumps(scoped, indent=2) + "\n", encoding="utf-8")
    print(
        f"[OK-MANIFEST] Updated {MANIFEST_PATH.name} and {SCOPED_MANIFEST_PATH}: "
        f"{len(scoped_meshes)} meshes, {len(scoped_mats)} materials, {len(scoped_icons)} icons.",
        flush=True,
    )
    return 0


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender-assemble-slug", default=None, help="Internal: run inside Blender for one slug.")
    ap.add_argument("--only", nargs="*", help="Subset of slugs to process.")
    ap.add_argument("--bake-only", action="store_true")
    ap.add_argument("--assemble-only", action="store_true")
    ap.add_argument("--update-manifest", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--cpu", action="store_true")
    args = ap.parse_args(argv)

    if args.blender_assemble_slug:
        return _assemble_in_blender(SPEC_BY_SLUG[args.blender_assemble_slug])

    slugs = args.only if args.only else [s.slug for s in PROP_SPECS]
    if args.update_manifest and not args.bake_only and not args.assemble_only:
        return _update_manifests(slugs)

    failures = []
    for slug in slugs:
        spec = SPEC_BY_SLUG[slug]
        if not args.assemble_only:
            if not _run_bake_for_spec(spec, args.force, args.cpu):
                failures.append(f"bake:{slug}")
                continue
        if not args.bake_only:
            if not _run_assemble_for_spec(spec, args.force):
                failures.append(f"asm:{slug}")
                continue

    if args.update_manifest:
        _update_manifests(slugs)

    print(f"\n[SUMMARY] Processed {len(slugs)} props | failures={failures}", flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
