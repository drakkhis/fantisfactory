#!/usr/bin/env python3
"""
Blender 5.3.0 Assembler & Exporter for the FantisFactory Keep Milestone Freighter:
  "Guild Courier Dirigible Airship"

Outputs (assets/exports/tier00/ & assets/blender/tier00/):
  1. SM_FF_KeepDirigible            (14.0m Direct3D-V3 + UltraTex 2K PBR hull & gasbag,
                                     static rear prop blades cleanly trimmed & capped with brass drive hubs,
                                     glowing lantern/coal cores, <= 50k tris, UV0 + UV1 Lightmap + white Col)
  2. SM_FF_KeepDirigible_Propeller  (Procedural 4-blade laminated oak & brass-tipped propeller, spin axis X)
  3. SM_FF_KeepDirigible_CargoSling (Procedural Guild Milestone cargo crate bundle + hoist ring at origin)
  4. SM_FF_KeepDirigible_Rope       (1.0m vertical cable unit cylinder Z in [0, 1] for winch & mooring lines)
  5. QA_SM_FF_KeepDirigible.png     (4-panel Cycles PBR look-dev contact sheet with assembled sub-parts)

Coordinate Contract (Blender meters -> UE Mesh Local cm = (+100*bx, -100*by, +100*bz)):
  - Forward (Nose) = +X (+7.00m), Tail = -X (-7.00m)
  - Port = +Y, Starboard = -Y
  - Keel bottom = Z = 0.00m, Envelope crown = Z ~ 8.14m
  - Port / Starboard Propeller Mounts (Blender):  (-3.02, +2.20, +1.44) & (-3.02, -2.20, +1.44)
  - Coal Burner Flame & Light Center (Blender):   (-0.08,  0.00, +3.02)
  - Bow / Stern Lantern Lights (Blender):         (+4.18,  0.00, +2.85) & (-3.45,  0.00, +3.10)
  - Keel Winch Anchor (Blender):                  ( 0.00,  0.00, +0.25)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t0_keep_dirigible.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageDraw

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))

import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

RAW_DIR = REPO_ROOT / "assets" / "packs" / "keep_dirigible_d3d"
RAW_GLB = RAW_DIR / "keep_dirigible.glb"
TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "keep_dirigible"
BC_TEX = TEX_DIR / "T_FF_KeepDirigible_BaseColor.png"
NX_TEX = TEX_DIR / "T_FF_KeepDirigible_NormalDX.png"
ORM_TEX = TEX_DIR / "T_FF_KeepDirigible_ORM.png"

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
QA_DIR = EXPORT_DIR / "qa"
QA_OUT = QA_DIR / "QA_SM_FF_KeepDirigible.png"

TARGET_LENGTH_M = 14.0

# Exact sub-part anchor coordinates in Blender meters (synced with FantisVisualPatcher.cpp)
PROP_PORT_LOC = Vector((-3.00, +2.20, 1.44))
PROP_STBD_LOC = Vector((-3.00, -2.20, 1.44))
BURNER_LOC = Vector((-0.08, 0.00, 3.02))
WINCH_LOC = Vector((0.00, 0.00, 0.25))


def _pack_calibrated_pbr_maps() -> None:
    """Repack ORM with physically grounded roughness (matte canvas/oak vs satin brass/iron)."""
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    bc = Image.open(RAW_DIR / "keep_dirigible_BaseColor.png").convert("RGB")
    nx = Image.open(RAW_DIR / "keep_dirigible_Normal.png").convert("RGB")
    ao = Image.open(RAW_DIR / "keep_dirigible_AO.png").convert("L").resize(bc.size, Image.Resampling.BILINEAR)
    rg = Image.open(RAW_DIR / "keep_dirigible_Roughness.png").convert("L").resize(bc.size, Image.Resampling.BILINEAR)
    mt = Image.open(RAW_DIR / "keep_dirigible_Metallic.png").convert("L").resize(bc.size, Image.Resampling.BILINEAR)

    ao_f = np.clip(np.array(ao, dtype=np.float32) / 255.0, 0.28, 1.0)
    rg_raw = np.array(rg, dtype=np.float32) / 255.0
    mt_f = np.array(mt, dtype=np.float32) / 255.0

    # Normalize raw roughness variation inside [0..1]
    t = np.clip((rg_raw - 0.08) / 0.34, 0.0, 1.0)
    # Non-metal (parchment canvas, hemp rope, oak timber): rich matte-to-satin [0.54..0.88]
    rg_nonmetal = 0.54 + t * 0.34
    # Metal (burnished antique brass, forged wrought iron): crisp [0.24..0.48]
    rg_metal = 0.24 + t * 0.24
    # Smooth blend across metallic transition [0.15..0.45]
    m_blend = np.clip((mt_f - 0.15) / 0.30, 0.0, 1.0)
    rg_cal = rg_nonmetal * (1.0 - m_blend) + rg_metal * m_blend

    orm = np.stack(
        [
            (ao_f * 255.0).round().astype(np.uint8),
            (rg_cal * 255.0).round().astype(np.uint8),
            (mt_f * 255.0).round().astype(np.uint8),
        ],
        axis=-1,
    )
    bc.save(BC_TEX, "PNG")
    nx.save(NX_TEX, "PNG")
    Image.fromarray(orm, "RGB").save(ORM_TEX, "PNG")
    print(
        f"[PBR] Calibrated ORM saved: non-metal rough={rg_cal[mt_f < 0.25].mean():.3f}, "
        f"metal rough={rg_cal[mt_f >= 0.25].mean():.3f}, AO={ao_f.mean():.3f}"
    )


def _set_white_byte_color(mesh: bpy.types.Mesh, name: str = "Col") -> None:
    attr = mesh.color_attributes.get(name)
    if attr is None or attr.domain != "CORNER" or attr.data_type != "BYTE_COLOR":
        if attr is not None:
            mesh.color_attributes.remove(attr)
        attr = mesh.color_attributes.new(name=name, type="BYTE_COLOR", domain="CORNER")
    n_loops = len(mesh.loops)
    if n_loops > 0:
        attr.data.foreach_set("color", [1.0] * (n_loops * 4))


def _keep_only_uvmap(mesh: bpy.types.Mesh) -> None:
    if len(mesh.uv_layers) == 0:
        mesh.uv_layers.new(name="UVMap")
    else:
        if "UVMap" not in mesh.uv_layers:
            mesh.uv_layers[0].name = "UVMap"
        for uv in list(mesh.uv_layers):
            if uv.name != "UVMap":
                mesh.uv_layers.remove(uv)
    uv0 = mesh.uv_layers["UVMap"]
    mesh.uv_layers.active = uv0
    uv0.active_render = True


def _add_lightmap_uv(obj: bpy.types.Object) -> None:
    mesh = obj.data
    if "Lightmap" in mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers["Lightmap"])
    uv1 = mesh.uv_layers.new(name="Lightmap")
    mesh.uv_layers.active = uv1
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    uv0 = mesh.uv_layers["UVMap"]
    mesh.uv_layers.active = uv0
    uv0.active_render = True


def _trim_static_prop_blades(obj: bpy.types.Object) -> int:
    """Remove static AI propeller blades behind the twin rear engine pods so live spinning props mount cleanly."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Delete any face whose centroid lies in the rear blade zone of either engine pod:
    # Pod barrels sit at Y=+-2.20, Z=1.44, X in [-2.85..-1.50]; static blades flare out at X < -2.86
    to_del_faces = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.x < -2.86 and abs(c.y) > 1.25 and 0.20 <= c.z <= 2.75:
            to_del_faces.append(f)

    removed = len(to_del_faces)
    if to_del_faces:
        bmesh.ops.delete(bm, geom=to_del_faces, context="FACES")
        # Clean stray loose verts/edges left by the cut
        loose_verts = [v for v in bm.verts if len(v.link_faces) == 0]
        if loose_verts:
            bmesh.ops.delete(bm, geom=loose_verts, context="VERTS")

    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    print(f"[TRIM] Removed {removed} static rear propeller faces; remaining tris={len(obj.data.polygons)}")
    return removed


def _box_uv_part(obj: bpy.types.Object, texels_per_meter: float = 0.50) -> None:
    _keep_only_uvmap(obj.data)
    mp.apply_box_uv(obj.data, texels_per_meter=texels_per_meter)
    _set_white_byte_color(obj.data, "Col")


def _export_single_mesh(
    mesh_name: str,
    objs: list[bpy.types.Object],
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    export_col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    blend_out: Path,
    fbx_out: Path,
    preserve_first_uv: bool = False,
) -> bpy.types.Object:
    """Join parts into mesh_name, add UV1 Lightmap + white Col + UCX hulls, save .blend & export FBX."""
    for idx, o in enumerate(objs):
        _keep_only_uvmap(o.data)
        if not (preserve_first_uv and idx == 0):
            mp.apply_box_uv(o.data, texels_per_meter=0.55)
        _set_white_byte_color(o.data, "Col")

    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()

    main = bpy.context.view_layer.objects.active
    main.name = mesh_name
    main.data.name = mesh_name
    toolkit._link_exclusively(main, export_col)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    _set_white_byte_color(main.data, "Col")
    _add_lightmap_uv(main)

    # Create UCX hulls
    for uname, ucenter, usize in ucx_boxes:
        bm = mp.bm_box(ucenter, usize)
        u_obj = mp.create_part(uname, bm, mat_ucx, export_col, bevel_width=0.0, smooth=False)
        u_obj.display_type = "WIRE"

    tri_count = sum(max(1, len(p.vertices) - 2) for p in main.data.polygons)
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    fbx_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))

    # Validate & Export FBX (reloads blend_out)
    rc = toolkit.cmd_validate_export(blend_out, fbx_out)
    if rc != 0:
        raise RuntimeError(f"validate-export failed for {mesh_name} (rc={rc})")
    print(f"[EXPORT] {mesh_name}: {tri_count:,} tris -> {fbx_out}")
    return bpy.data.objects.get(mesh_name)


def build_dirigible_hull() -> Path:
    """Build SM_FF_KeepDirigible.blend/.fbx from Direct3D-V3 sculpt + brass rear hub caps + lantern cores."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.import_scene.gltf(filepath=str(RAW_GLB))
    raw_meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not raw_meshes:
        raise RuntimeError(f"No mesh imported from {RAW_GLB}")
    hull = raw_meshes[0]
    toolkit._link_exclusively(hull, export_col)
    for extra in list(bpy.context.scene.objects):
        if extra != hull and extra.type in ("MESH", "EMPTY"):
            bpy.data.objects.remove(extra, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    hull.select_set(True)
    bpy.context.view_layer.objects.active = hull
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Rotate +90 deg Z so nose (-Y) points cleanly along +X forward (tail = -X)
    hull.matrix_world = Matrix.Rotation(math.pi * 0.5, 4, "Z") @ hull.matrix_world
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    pts = [v.co for v in hull.data.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    scale = TARGET_LENGTH_M / max(mx[0] - mn[0], 1e-4)
    hull.matrix_world = Matrix.Scale(scale, 4) @ hull.matrix_world
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    pts = [v.co for v in hull.data.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    hull.location = Vector((-(mn[0] + mx[0]) * 0.5, -(mn[1] + mx[1]) * 0.5, -mn[2]))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Cleanly remove static AI propeller blades behind twin engine nacelles
    _trim_static_prop_blades(hull)

    # Gentle UV-preserving Collapse Decimate (0.92) so total assembled hull stays strictly <= 50k tris
    dec = hull.modifiers.new(name="BudgetTrim", type="DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = 0.92
    bpy.ops.object.select_all(action="DESELECT")
    hull.select_set(True)
    bpy.context.view_layer.objects.active = hull
    bpy.ops.object.modifier_apply(modifier=dec.name)

    # Assign calibrated 2K PBR material
    mat_dirigible = toolkit._build_pbr_material_from_paths("M_FF_KeepDirigible", BC_TEX, NX_TEX, ORM_TEX)
    hull.data.materials.clear()
    hull.data.materials.append(mat_dirigible)
    _keep_only_uvmap(hull.data)

    mats = mp.ensure_t0_materials()
    mat_copper = mats["M_FF_Copper"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_ember = mats["M_FF_EmberGlow"]

    parts: list[bpy.types.Object] = [hull]

    # 1. Twin Brass Rear Nacelle End-Caps + Drive Shaft Stubs (covering trimmed static prop backs cleanly)
    for side, loc in (("Port", PROP_PORT_LOC), ("Stbd", PROP_STBD_LOC)):
        cap_loc = (loc.x + 0.24, loc.y, loc.z)
        parts.append(
            mp.create_part(
                f"NacelleRearCap_{side}",
                mp.bm_cylinder(cap_loc, 0.44, 0.30, 20, "X", radius2=0.30),
                mat_copper,
                export_col,
                bevel_width=0.015,
                smooth=True,
                bevel_segments=1,
            )
        )
        ring_loc = (loc.x + 0.34, loc.y, loc.z)
        parts.append(
            mp.create_part(
                f"NacelleTrimRing_{side}",
                mp.bm_cylinder(ring_loc, 0.48, 0.08, 20, "X"),
                mat_iron,
                export_col,
                bevel_width=0.01,
                smooth=True,
                bevel_segments=1,
            )
        )
        shaft_loc = (loc.x + 0.06, loc.y, loc.z)
        parts.append(
            mp.create_part(
                f"NacelleDriveShaft_{side}",
                mp.bm_cylinder(shaft_loc, 0.085, 0.26, 12, "X"),
                mat_iron,
                export_col,
                bevel_width=0.008,
                smooth=True,
                bevel_segments=1,
            )
        )

    # 2. Subtle Warm Glowing Emissive Core tucked inside the Coal Burner Basket & Bow/Stern Lanterns
    parts.append(
        mp.create_part(
            "BurnerCoalCore",
            mp.bm_cylinder((BURNER_LOC.x, BURNER_LOC.y, BURNER_LOC.z), 0.34, 0.42, 16, "Z", radius2=0.28),
            mat_ember,
            export_col,
            bevel_width=0.02,
            smooth=True,
        )
    )
    # Keel Winch Brass Pulley Fairlead beneath gondola
    parts.append(
        mp.create_part(
            "KeelWinchHousing",
            mp.bm_box((WINCH_LOC.x, WINCH_LOC.y, WINCH_LOC.z + 0.05), (0.58, 0.44, 0.24)),
            mat_iron,
            export_col,
            bevel_width=0.012,
            smooth=True,
        )
    )
    parts.append(
        mp.create_part(
            "KeelWinchRing",
            mp.bm_cylinder((WINCH_LOC.x, WINCH_LOC.y, WINCH_LOC.z - 0.08), 0.14, 0.14, 16, "Z"),
            mat_copper,
            export_col,
            bevel_width=0.01,
            smooth=True,
        )
    )

    ucx_boxes = [
        ("UCX_SM_FF_KeepDirigible_Envelope", (0.0, 0.0, 5.75), (12.6, 4.4, 4.4)),
        ("UCX_SM_FF_KeepDirigible_Gondola", (0.1, 0.0, 1.45), (7.6, 2.8, 2.6)),
    ]

    blend_out = BLEND_DIR / "SM_FF_KeepDirigible.blend"
    fbx_out = EXPORT_DIR / "SM_FF_KeepDirigible.fbx"
    _export_single_mesh(
        mesh_name="SM_FF_KeepDirigible",
        objs=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=mat_iron,
        blend_out=blend_out,
        fbx_out=fbx_out,
        preserve_first_uv=True,
    )
    return blend_out


def build_propeller() -> Path:
    """Build SM_FF_KeepDirigible_Propeller (4-blade oak & brass airship propeller, spin axis X)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_copper = mats["M_FF_Copper"]
    mat_iron = mats["M_FF_WroughtIron"]

    parts: list[bpy.types.Object] = []

    # Brass conical spinner pointing aft (-X) + wrought iron hub collar
    parts.append(
        mp.create_part(
            "PropHubCollar",
            mp.bm_cylinder((0.02, 0.0, 0.0), 0.22, 0.18, 20, "X"),
            mat_iron,
            export_col,
            bevel_width=0.012,
            smooth=True,
        )
    )
    parts.append(
        mp.create_part(
            "PropSpinnerCone",
            mp.bm_cylinder((-0.18, 0.0, 0.0), 0.21, 0.26, 20, "X", radius2=0.05),
            mat_copper,
            export_col,
            bevel_width=0.01,
            smooth=True,
        )
    )

    # 4 pitched paddle blades radiating in the YZ plane (radius ~1.05m)
    for k in range(4):
        ang = k * (math.pi * 0.5)
        rot_blade = Euler((ang, 0.0, 0.0), "XYZ").to_matrix().to_4x4()
        pitch_m = Euler((0.0, 0.0, math.radians(24.0)), "XYZ").to_matrix().to_4x4()

        # Root brass ferrule
        bm_f = bmesh.new()
        bmesh.ops.create_cube(bm_f, size=1.0)
        bmesh.ops.scale(bm_f, vec=(0.08, 0.14, 0.24), verts=bm_f.verts)
        bmesh.ops.translate(bm_f, vec=(0.0, 0.0, 0.28), verts=bm_f.verts)
        bmesh.ops.transform(bm_f, matrix=rot_blade @ pitch_m, verts=bm_f.verts)
        parts.append(mp.create_part(f"BladeFerrule_{k}", bm_f, mat_iron, export_col, bevel_width=0.008, smooth=True))

        # Tapered sculpted oak paddle blade
        bm_b = bmesh.new()
        bmesh.ops.create_cube(bm_b, size=1.0)
        for v in bm_b.verts:
            if v.co.z > 0:
                v.co.y *= 1.55
                v.co.x *= 0.65
            else:
                v.co.y *= 0.72
        bmesh.ops.scale(bm_b, vec=(0.055, 0.22, 0.68), verts=bm_b.verts)
        bmesh.ops.translate(bm_b, vec=(0.0, 0.0, 0.68), verts=bm_b.verts)
        bmesh.ops.transform(bm_b, matrix=rot_blade @ pitch_m, verts=bm_b.verts)
        parts.append(mp.create_part(f"BladeOak_{k}", bm_b, mat_oak, export_col, bevel_width=0.012, smooth=True))

        # Brass tip guard cap
        bm_t = bmesh.new()
        bmesh.ops.create_cube(bm_t, size=1.0)
        bmesh.ops.scale(bm_t, vec=(0.062, 0.31, 0.12), verts=bm_t.verts)
        bmesh.ops.translate(bm_t, vec=(0.0, 0.0, 1.03), verts=bm_t.verts)
        bmesh.ops.transform(bm_t, matrix=rot_blade @ pitch_m, verts=bm_t.verts)
        parts.append(mp.create_part(f"BladeTip_{k}", bm_t, mat_copper, export_col, bevel_width=0.01, smooth=True))

    blend_out = BLEND_DIR / "SM_FF_KeepDirigible_Propeller.blend"
    fbx_out = EXPORT_DIR / "SM_FF_KeepDirigible_Propeller.fbx"
    _export_single_mesh(
        mesh_name="SM_FF_KeepDirigible_Propeller",
        objs=parts,
        ucx_boxes=[],
        export_col=export_col,
        mat_ucx=mat_iron,
        blend_out=blend_out,
        fbx_out=fbx_out,
        preserve_first_uv=False,
    )
    return blend_out


def build_cargo_sling() -> Path:
    """Build SM_FF_KeepDirigible_CargoSling (Milestone cargo crate + strapped casks, hoist ring at origin Z=0)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_planks = mats["M_FF_TimberPlanks"]
    mat_iron = mats["M_FF_WroughtIron"]
    mat_copper = mats["M_FF_Copper"]

    parts: list[bpy.types.Object] = []

    # 1. Forged Iron Hoist Shackle Ring at (0, 0, 0) + 4 Diagonal Sling Bridle Straps down to Crate Corners
    parts.append(
        mp.create_part(
            "HoistRing",
            mp.bm_tube_ring((0.0, 0.0, -0.06), 0.14, 0.08, 0.06, 16, "Y"),
            mat_iron,
            export_col,
            bevel_width=0.008,
            smooth=True,
        )
    )
    parts.append(
        mp.create_part(
            "HoistCollar",
            mp.bm_cylinder((0.0, 0.0, -0.18), 0.09, 0.14, 12, "Z"),
            mat_copper,
            export_col,
            bevel_width=0.008,
            smooth=True,
        )
    )
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(
                mp.create_part(
                    f"SlingRope_{sx:.0f}_{sy:.0f}",
                    mp.bm_beam((0.0, 0.0, -0.22), (sx * 0.88, sy * 0.62, -0.82), 0.045, 0.045),
                    mat_oak,
                    export_col,
                    bevel_width=0.006,
                    smooth=True,
                )
            )

    # 2. Heavy Oak Pallet Skid & Main Milestone Supply Crate (Z in [-1.95 .. -0.80])
    parts.append(
        mp.create_part(
            "CratePlankBody",
            mp.bm_box((0.0, 0.0, -1.36), (1.76, 1.24, 1.06)),
            mat_planks,
            export_col,
            bevel_width=0.015,
            smooth=True,
            bevel_segments=1,
        )
    )
    # Framing timbers around all 4 vertical corners + top/bottom rims + diagonal X-braces
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            parts.append(
                mp.create_part(
                    f"CrateCornerPost_{sx:.0f}_{sy:.0f}",
                    mp.bm_box((sx * 0.86, sy * 0.60, -1.36), (0.14, 0.14, 1.14)),
                    mat_oak,
                    export_col,
                    bevel_width=0.01,
                    smooth=True,
                    bevel_segments=1,
                )
            )
            # Wrought-iron corner brackets top & bottom
            for sz in (-0.84, -1.88):
                parts.append(
                    mp.create_part(
                        f"CrateCornerIron_{sx:.0f}_{sy:.0f}_{sz:.2f}",
                        mp.bm_box((sx * 0.88, sy * 0.62, sz), (0.20, 0.20, 0.12)),
                        mat_iron,
                        export_col,
                        bevel_width=0.006,
                        smooth=True,
                        bevel_segments=1,
                    )
                )
    for sz in (-0.84, -1.88):
        parts.append(mp.create_part(f"CrateFrameX_N_{sz:.2f}", mp.bm_box((0.0, 0.61, sz), (1.84, 0.12, 0.12)), mat_oak, export_col, 0.01, True, 1))
        parts.append(mp.create_part(f"CrateFrameX_S_{sz:.2f}", mp.bm_box((0.0, -0.61, sz), (1.84, 0.12, 0.12)), mat_oak, export_col, 0.01, True, 1))
        parts.append(mp.create_part(f"CrateFrameY_E_{sz:.2f}", mp.bm_box((0.87, 0.0, sz), (0.12, 1.32, 0.12)), mat_oak, export_col, 0.01, True, 1))
        parts.append(mp.create_part(f"CrateFrameY_W_{sz:.2f}", mp.bm_box((-0.87, 0.0, sz), (0.12, 1.32, 0.12)), mat_oak, export_col, 0.01, True, 1))

    # Iron strapping bands & Guild Brass Seal Crest on both broadsides
    for bx in (-0.42, 0.42):
        parts.append(
            mp.create_part(
                f"CrateIronBand_{bx:.2f}",
                mp.bm_box((bx, 0.0, -1.36), (0.09, 1.32, 1.16)),
                mat_iron,
                export_col,
                bevel_width=0.006,
                smooth=True,
                bevel_segments=1,
            )
        )
    for sy in (-1.0, 1.0):
        parts.append(
            mp.create_part(
                f"GuildBrassCrest_{sy:.0f}",
                mp.bm_cylinder((0.0, sy * 0.64, -1.36), 0.24, 0.06, 16, "Y"),
                mat_copper,
                export_col,
                bevel_width=0.01,
                smooth=True,
                bevel_segments=1,
            )
        )
        parts.append(
            mp.create_part(
                f"CrateDiagBrace_{sy:.0f}",
                mp.bm_beam((-0.78, sy * 0.62, -1.82), (0.78, sy * 0.62, -0.90), 0.08, 0.07),
                mat_oak,
                export_col,
                bevel_width=0.008,
                smooth=True,
                bevel_segments=1,
            )
        )

    # Bottom heavy timber pallet skids
    for sy in (-0.46, 0.46):
        parts.append(
            mp.create_part(
                f"PalletSkid_{sy:.2f}",
                mp.bm_box((0.0, sy, -2.00), (1.96, 0.18, 0.14)),
                mat_oak,
                export_col,
                bevel_width=0.01,
                smooth=True,
                bevel_segments=1,
            )
        )

    blend_out = BLEND_DIR / "SM_FF_KeepDirigible_CargoSling.blend"
    fbx_out = EXPORT_DIR / "SM_FF_KeepDirigible_CargoSling.fbx"
    _export_single_mesh(
        mesh_name="SM_FF_KeepDirigible_CargoSling",
        objs=parts,
        ucx_boxes=[],
        export_col=export_col,
        mat_ucx=mat_iron,
        blend_out=blend_out,
        fbx_out=fbx_out,
        preserve_first_uv=False,
    )
    return blend_out


def build_rope_unit() -> Path:
    """Build SM_FF_KeepDirigible_Rope (1.0m unit cylinder along +Z from Z=0 to Z=1, radius 0.034m)."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    mats = mp.ensure_t0_materials()
    mat_oak = mats["M_FF_WarmOak"]
    mat_iron = mats["M_FF_WroughtIron"]

    rope = mp.create_part(
        "MooringRopeUnit",
        mp.bm_cylinder((0.0, 0.0, 0.50), 0.036, 1.00, 10, "Z"),
        mat_oak,
        export_col,
        bevel_width=0.0,
        smooth=True,
    )

    blend_out = BLEND_DIR / "SM_FF_KeepDirigible_Rope.blend"
    fbx_out = EXPORT_DIR / "SM_FF_KeepDirigible_Rope.fbx"
    _export_single_mesh(
        mesh_name="SM_FF_KeepDirigible_Rope",
        objs=[rope],
        ucx_boxes=[],
        export_col=export_col,
        mat_ucx=mat_iron,
        blend_out=blend_out,
        fbx_out=fbx_out,
        preserve_first_uv=False,
    )
    return blend_out


def render_assembled_qa_sheet(hull_blend: Path, prop_blend: Path, cargo_blend: Path, rope_blend: Path) -> None:
    """Assemble all 4 meshes in a clean neutral studio Cycles scene and render a 4-panel QA contact sheet."""
    bpy.ops.wm.open_mainfile(filepath=str(hull_blend))
    # Hide UCX wireframes from QA render
    for o in bpy.data.objects:
        if o.name.startswith("UCX_"):
            o.hide_render = True
            o.hide_viewport = True

    def _append_obj(blend_path: Path, obj_name: str) -> bpy.types.Object:
        with bpy.data.libraries.load(str(blend_path), link=False) as (df, dt):
            dt.objects = [obj_name]
        ob = dt.objects[0]
        bpy.context.scene.collection.objects.link(ob)
        return ob

    prop_port = _append_obj(prop_blend, "SM_FF_KeepDirigible_Propeller")
    prop_port.location = PROP_PORT_LOC

    prop_stbd = prop_port.copy()
    prop_stbd.data = prop_port.data
    prop_stbd.location = PROP_STBD_LOC
    prop_stbd.rotation_euler = Euler((math.radians(45.0), 0.0, 0.0), "XYZ")
    bpy.context.scene.collection.objects.link(prop_stbd)

    cargo = _append_obj(cargo_blend, "SM_FF_KeepDirigible_CargoSling")
    cargo.location = Vector((0.0, 0.0, -2.00))

    winch_rope = _append_obj(rope_blend, "SM_FF_KeepDirigible_Rope")
    winch_rope.location = Vector((0.0, 0.0, -2.00))
    winch_rope.scale = Vector((1.0, 1.0, 2.25))

    # Studio Lights & Neutral #2B2E34 World Backdrop
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 960
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"

    world = scene.world or bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg_lit = nt.nodes.new("ShaderNodeBackground")
    bg_lit.inputs["Color"].default_value = (0.38, 0.41, 0.46, 1.0)
    bg_lit.inputs["Strength"].default_value = 0.85
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.065, 0.072, 0.085, 1.0)  # ~#2B2E34 sRGB under AgX
    bg_cam.inputs["Strength"].default_value = 1.0
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    # 3-Point Studio Area Lights
    for lname, loc, energy, size, col in (
        ("Key", Vector((16.0, -18.0, 16.0)), 14000.0, 12.0, (1.0, 0.96, 0.90)),
        ("Fill", Vector((-14.0, -16.0, 8.0)), 6500.0, 14.0, (0.88, 0.93, 1.0)),
        ("Rim", Vector((-16.0, 18.0, 14.0)), 9000.0, 12.0, (1.0, 0.95, 0.88)),
    ):
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        direction = Vector((0.0, 0.0, 3.2)) - loc
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)

    # Warm Burner & Lantern Point Lights for Look-Dev
    pl_d = bpy.data.lights.new("BurnerLight", type="POINT")
    pl_d.energy = 600.0
    pl_d.color = (1.0, 0.52, 0.16)
    pl_o = bpy.data.objects.new("BurnerLight", pl_d)
    pl_o.location = BURNER_LOC
    scene.collection.objects.link(pl_o)

    cam_d = bpy.data.cameras.new("QACam")
    cam_d.lens = 45.0
    cam_o = bpy.data.objects.new("QACam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    views = [
        ("1. Hero 3/4 (Assembled + Cargo Sling)", Vector((16.5, -16.5, 6.2)), Vector((0.0, 0.0, 3.1)), 45.0),
        ("2. Rear 3/4 (Twin Spinning Props & Tail Fins)", Vector((-15.0, 14.5, 5.4)), Vector((-0.5, 0.0, 3.3)), 45.0),
        ("3. Close-Up: Gondola, Thruster Hub & Burner", Vector((-8.2, -7.8, 2.8)), Vector((-1.4, -0.6, 1.8)), 52.0),
        ("4. Close-Up: Winch Cargo Crate Bundle", Vector((4.8, -5.2, -1.5)), Vector((0.0, 0.0, -2.9)), 50.0),
    ]

    QA_DIR.mkdir(parents=True, exist_ok=True)
    panel_imgs: list[tuple[str, Image.Image]] = []
    for idx, (label, cloc, target, lens) in enumerate(views):
        cam_d.lens = lens
        cam_o.location = cloc
        cam_o.rotation_euler = (target - cloc).to_track_quat("-Z", "Y").to_euler()
        tmp_png = QA_DIR / f"_tmp_dirigible_panel_{idx}.png"
        scene.render.filepath = str(tmp_png)
        bpy.ops.render.render(write_still=True)
        panel_imgs.append((label, Image.open(tmp_png).convert("RGB")))
        tmp_png.unlink(missing_ok=True)

    # Compose 2x2 contact sheet
    pw, ph = panel_imgs[0][1].size
    sheet = Image.new("RGB", (pw * 2, ph * 2), (24, 26, 30))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, img) in enumerate(panel_imgs):
        gx = (idx % 2) * pw
        gy = (idx // 2) * ph
        sheet.paste(img, (gx, gy))
        draw.rectangle([gx + 10, gy + 10, gx + 480, gy + 40], fill=(18, 20, 24))
        draw.text((gx + 18, gy + 18), label, fill=(242, 234, 210))

    sheet.save(QA_OUT, "PNG")
    print(f"[QA] Saved 4-panel Cycles contact sheet -> {QA_OUT}")


def main() -> int:
    _pack_calibrated_pbr_maps()
    hull_blend = build_dirigible_hull()
    prop_blend = build_propeller()
    cargo_blend = build_cargo_sling()
    rope_blend = build_rope_unit()
    render_assembled_qa_sheet(hull_blend, prop_blend, cargo_blend, rope_blend)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
