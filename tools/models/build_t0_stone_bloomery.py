#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for the Tier 0/1 Stone Bloomery (SM_FF_StoneBloomery),
replacing vanilla Smelter Mk.1 (Build_SmelterMk1_C) for Stage 0 proof of concept.

Verified Coordinate Transform (Blender -> UE StaticMesh Local -> Build_SmelterMk1_C Actor):
  - tools/blender_ue_toolkit.py (axis_forward="X", axis_up="Z"):
      UE Local (ux, uy, uz) cm = (+100*bx, -100*by, +100*bz)
  - Build_SmelterMk1_C FGColoredInstanceMeshProxy:
      RelativeLocation = (0, -30, 0) cm, RelativeRotation = (0, -180 deg, 0)
  - Combined Actor-space transform:
      Actor (ax, ay, az) cm    = (-100*bx, +100*by - 30, +100*bz)
      Inverse Blender (m)      = (-ax/100, (ay + 30)/100, az/100)

Verified Ports & Key Anchors:
  - Bloomery Center / Flue:  Actor (0, -50, z)      -> UE Local (0, +20, z)       -> Blender (0.00, -0.20, z/100)
  - Input0:                  Actor (0, -300, 100)   -> UE Local (0, +270, 100)    -> Blender (0.00, -2.70, 1.00)
  - Output2:                 Actor (0, +200, 100)   -> UE Local (0, -230, 100)    -> Blender (0.00, +2.30, 1.00)
  - PowerConnection:         Actor (+220, -310, 480)-> UE Local (-220, +280, 480) -> Blender (-2.20, -2.80, 4.80)
  - ProductionIndicator:     Actor (-125, -238, 245)-> UE Local (+125, +208, 245) -> Blender (+1.25, -2.08, 2.45)

Also exports SM_FF_StoneBloomery_VfxSockets.fbx (tiny 2 cm cube buried inside solid stone)
to carry relocated burner/exhaust/audio sockets on FGVertexAnimatedMesh without leaving
any visible vanilla geometry or triggering "Missing mesh in Build_SmelterMk1_C!".

Run:
  blender --background --python-exit-code 1 --python tools/models/build_t0_stone_bloomery.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))
import blender_ue_toolkit as toolkit  # noqa: E402

REF_STATIC_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "SmelterMk1"
    / "Mesh"
    / "SmelterMk1_static.glb"
)
REF_VAT_GLB = (
    REPO_ROOT
    / "assets"
    / "reference_models"
    / "raw_glbs"
    / "FactoryGame"
    / "Content"
    / "FactoryGame"
    / "Buildable"
    / "Factory"
    / "SmelterMk1"
    / "Mesh"
    / "SM_VAT_Smelter_01.glb"
)
OUT_BLEND = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_StoneBloomery.blend"
HERO_FBX = REPO_ROOT / "assets" / "exports" / "tier00" / "SM_FF_StoneBloomery.fbx"
VFX_BLEND = REPO_ROOT / "assets" / "blender" / "tier00" / "SM_FF_StoneBloomery_VfxSockets.blend"
VFX_FBX = REPO_ROOT / "assets" / "exports" / "tier00" / "SM_FF_StoneBloomery_VfxSockets.fbx"
PREVIEW_PNG = REPO_ROOT / "build" / "preview_SM_FF_StoneBloomery.png"


def _actor_cm_to_blender(ax: float, ay: float, az: float) -> tuple[float, float, float]:
    """Convert Build_SmelterMk1_C Actor-space cm into SM_FF_StoneBloomery Blender meters."""
    return (-ax / 100.0, (ay + 30.0) / 100.0, az / 100.0)


def _ensure_extra_materials() -> dict[str, bpy.types.Material]:
    """Ensure all required starter materials + Leather + EmberGlow exist."""
    mats: dict[str, bpy.types.Material] = {}
    for name in ("M_FF_RoughStone", "M_FF_CastleBrick", "M_FF_TimberPlanks", "M_FF_WroughtIron", "M_FF_Copper"):
        mat = bpy.data.materials.get(name)
        if mat is None:
            raise RuntimeError(f"Missing material '{name}' in starter template.")
        mats[name] = mat

    if "M_FF_Leather" not in bpy.data.materials:
        mats["M_FF_Leather"] = toolkit._build_pbr_material("M_FF_Leather", "brown_leather")
    else:
        mats["M_FF_Leather"] = bpy.data.materials["M_FF_Leather"]

    ember = bpy.data.materials.get("M_FF_EmberGlow") or bpy.data.materials.new("M_FF_EmberGlow")
    ember.use_nodes = True
    ember.use_fake_user = True
    nt = ember.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (340, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (60, 0)
    bsdf.inputs["Base Color"].default_value = (0.08, 0.025, 0.008, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.28, 0.03, 1.0)
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 6.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mats["M_FF_EmberGlow"] = ember
    return mats


def _import_vanilla_ref(glb_path: Path, ref_col: bpy.types.Collection, prefix: str) -> None:
    if not glb_path.exists():
        return
    existing = {o.as_pointer() for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    for obj in list(bpy.data.objects):
        if obj.as_pointer() not in existing:
            obj.name = f"{prefix}{obj.name}"
            toolkit._link_exclusively(obj, ref_col)
            obj.display_type = "WIRE"
            obj.hide_render = True


def _add_box_uv(mesh: bpy.types.Mesh, texels_per_meter: float = 0.55) -> None:
    """Assign deterministic world-aligned cubic box UV0 across every face."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * texels_per_meter, co.y * texels_per_meter
            elif ax >= ay and ax >= az:
                u, v = co.y * texels_per_meter, co.z * texels_per_meter
            else:
                u, v = co.x * texels_per_meter, co.z * texels_per_meter
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()


def _create_part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel_width: float = 0.025,
) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_width > 0.0 and len(bm.edges) > 0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel_width,
            segments=1,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    toolkit._link_exclusively(obj, col)
    return obj


def _bm_box(center: tuple[float, float, float], size: tuple[float, float, float]) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    scale_mat = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    trans_mat = Matrix.Translation(Vector(center))
    bmesh.ops.transform(bm, matrix=trans_mat @ scale_mat, verts=bm.verts)
    return bm


def _bm_tapered_frustum(
    z0: float,
    z1: float,
    hx0: float,
    hy0: float,
    hx1: float,
    hy1: float,
    cx: float = 0.0,
    cy: float = 0.0,
) -> bmesh.types.BMesh:
    """8-corner chamfered octagonal frustum for stone/brick furnace tiers."""
    bm = bmesh.new()

    def ring(z: float, hx: float, hy: float, ch: float) -> list[bmesh.types.BMVert]:
        pts = [
            (hx - ch, -hy),
            (hx, -hy + ch),
            (hx, hy - ch),
            (hx - ch, hy),
            (-hx + ch, hy),
            (-hx, hy - ch),
            (-hx, -hy + ch),
            (-hx + ch, -hy),
        ]
        return [bm.verts.new((cx + px, cy + py, z)) for px, py in pts]

    ch0 = min(hx0, hy0) * 0.24
    ch1 = min(hx1, hy1) * 0.24
    bot = ring(z0, hx0, hy0, ch0)
    top = ring(z1, hx1, hy1, ch1)
    n = len(bot)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    return bm


def _bm_cylinder(
    center: tuple[float, float, float],
    radius1: float,
    radius2: float,
    depth: float,
    segments: int = 16,
    rot_euler: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
    )
    rot_mat = Euler(rot_euler, "XYZ").to_matrix().to_4x4()
    trans_mat = Matrix.Translation(Vector(center))
    bmesh.ops.transform(bm, matrix=trans_mat @ rot_mat, verts=bm.verts)
    return bm


def _add_beam(
    parts: list[bpy.types.Object],
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    thickness: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.015,
) -> None:
    v0 = Vector(p0)
    v1 = Vector(p1)
    delta = v1 - v0
    length = delta.length
    if length < 1e-4:
        return
    mid = (v0 + v1) * 0.5
    quat = delta.normalized().to_track_quat("Z", "X")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((thickness, thickness, length, 1.0)), verts=bm.verts)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ quat.to_matrix().to_4x4(), verts=bm.verts)
    parts.append(_create_part(name, bm, mat, col, bevel_width=bevel))


def _build_port_hood(
    parts: list[bpy.types.Object],
    prefix: str,
    y_outer: float,
    y_inner: float,
    y_throat: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Build standardized 188cm-wide medieval iron/stone conveyor port collar at z = 1.00 m."""
    ym = (y_outer + y_inner) * 0.5
    depth = abs(y_outer - y_inner)
    # Side jambs (iron) & top lintel leaving interior [-0.94..+0.94, z=0.80..1.68] clear for 180.8cm belt
    parts.append(_create_part(f"{prefix}_SideL", _bm_box((-1.06, ym, 1.06), (0.24, depth, 1.24)), mats["M_FF_WroughtIron"], col, 0.018))
    parts.append(_create_part(f"{prefix}_SideR", _bm_box((1.06, ym, 1.06), (0.24, depth, 1.24)), mats["M_FF_WroughtIron"], col, 0.018))
    parts.append(_create_part(f"{prefix}_Top", _bm_box((0.0, ym, 1.78), (2.36, depth + 0.08, 0.24)), mats["M_FF_WroughtIron"], col, 0.02))
    parts.append(_create_part(f"{prefix}_Sill", _bm_box((0.0, ym, 0.61), (2.36, depth + 0.08, 0.38)), mats["M_FF_RoughStone"], col, 0.02))
    # Furnace throat backing positioned cleanly inside collar behind belt endpoint
    parts.append(
        _create_part(
            f"{prefix}_Throat",
            _bm_box((0.0, y_throat, 1.12), (1.84, 0.16, 1.12)),
            mats["M_FF_EmberGlow" if "Output" in prefix else "M_FF_WroughtIron"],
            col,
            0.0,
        )
    )
    # Timber support legs down to ground outside belt clear zone
    parts.append(_create_part(f"{prefix}_PostL", _bm_box((-1.06, ym, 0.22), (0.22, 0.24, 0.44)), mats["M_FF_TimberPlanks"], col, 0.015))
    parts.append(_create_part(f"{prefix}_PostR", _bm_box((1.06, ym, 0.22), (0.22, 0.24, 0.44)), mats["M_FF_TimberPlanks"], col, 0.015))


def _add_socket_empties(col: bpy.types.Collection, z_shift: float = 0.0, include_feet: bool = False) -> None:
    """Create SOCKET_* Empty nodes exported via FBX -> UE Interchange UStaticMeshSockets."""
    sockets = [
        ("burnerVfxSocket", (0.0, -0.20, 8.25 + z_shift)),
        ("pressVfxSocket", (0.0, -0.20, 8.20 + z_shift)),
        ("barrelVfxSocket_01", (0.0, -0.20, 8.20 + z_shift)),
        ("AudioSocket_Rotator", (0.0, -0.20, 1.80 + z_shift)),
        ("AudioSocket_SmeltingPlate", (0.0, -0.20, 2.20 + z_shift)),
        ("AudioSocket_Tubes", (0.0, -0.20, 4.20 + z_shift)),
    ]
    if include_feet:
        sockets.extend([
            ("foot_01", (1.75, -2.05, 1.00)),
            ("foot_02", (-1.75, -2.05, 1.00)),
            ("foot_03", (-1.75, 1.65, 1.00)),
            ("foot_04", (1.75, 1.65, 1.00)),
        ])
    for sname, sloc in sockets:
        empty = bpy.data.objects.new(f"SOCKET_{sname}", None)
        empty.empty_display_type = "PLAIN_AXES"
        empty.empty_display_size = 0.25
        empty.location = Vector(sloc)
        empty.hide_render = True
        toolkit._link_exclusively(empty, col)


def build_vfx_socket_proxy() -> int:
    """Build & export tiny 2cm cube buried inside solid stone to carry VAT/VFX sockets cleanly."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    iron_mat = bpy.data.materials.get("M_FF_WroughtIron")
    if iron_mat is None:
        raise RuntimeError("Missing M_FF_WroughtIron in starter template.")

    bm = _bm_box((0.0, -0.20, 0.50), (0.02, 0.02, 0.02))
    proxy = _create_part("SM_FF_StoneBloomery_VfxSockets", bm, iron_mat, export_col, bevel_width=0.0)
    _add_box_uv(proxy.data, texels_per_meter=1.0)
    while len(proxy.data.uv_layers) < 2:
        proxy.data.uv_layers.new(name="Lightmap")
    proxy.data.uv_layers[0].name = "UVMap"
    proxy.data.uv_layers[1].name = "Lightmap"
    proxy.data.uv_layers.active_index = 1
    bpy.context.view_layer.objects.active = proxy
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    proxy.data.uv_layers.active_index = 0
    _add_socket_empties(export_col, z_shift=-0.05)

    VFX_BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(VFX_BLEND))
    return toolkit.cmd_validate_export(VFX_BLEND, VFX_FBX)


def build_stone_bloomery() -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    scene = bpy.context.scene

    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    export_col = toolkit._get_or_create_collection("Export_Model")

    _import_vanilla_ref(REF_STATIC_GLB, ref_col, "REF_Vanilla_")
    _import_vanilla_ref(REF_VAT_GLB, ref_col, "REF_VanillaVAT_")

    mats = _ensure_extra_materials()
    parts: list[bpy.types.Object] = []

    cy = -0.20  # Actor Y = -50 cm (exact midpoint between Input0=-300 and Output2=+200)

    # ------------------------------------------------------------------
    # 1. Stepped Rough-Stone Foundation Plinth (Z = 0.00 .. 0.90 m)
    # Spans Blender Y in [-2.38, +1.98] = Actor Y in [-268, +168] cm (clear of belt ends)
    # ------------------------------------------------------------------
    parts.append(_create_part("Plinth_Lower", _bm_tapered_frustum(0.00, 0.42, 2.08, 2.18, 2.02, 2.12, 0.0, cy), mats["M_FF_RoughStone"], export_col, 0.03))
    parts.append(_create_part("Plinth_Upper", _bm_tapered_frustum(0.42, 0.90, 1.92, 2.02, 1.80, 1.90, 0.0, cy), mats["M_FF_RoughStone"], export_col, 0.03))

    # Low stone paving slabs under conveyor inlet/outlet & power mast (Z <= 0.22 m)
    parts.append(_create_part("Apron_Input", _bm_box((0.0, -2.40, 0.11), (2.60, 1.25, 0.22)), mats["M_FF_RoughStone"], export_col, 0.02))
    parts.append(_create_part("Apron_Output", _bm_box((0.0, 2.00, 0.11), (2.60, 1.25, 0.22)), mats["M_FF_RoughStone"], export_col, 0.02))

    # ------------------------------------------------------------------
    # 2. Tapered Clay-Brick Bloomery Shaft & Corner Stone Quoins (Z = 0.90 .. 5.55 m)
    # ------------------------------------------------------------------
    parts.append(_create_part("Shaft_Brick_Lower", _bm_tapered_frustum(0.90, 2.85, 1.66, 2.04, 1.38, 1.68, 0.0, cy), mats["M_FF_CastleBrick"], export_col, 0.02))
    parts.append(_create_part("Shaft_Brick_Upper", _bm_tapered_frustum(2.85, 5.15, 1.36, 1.66, 1.02, 1.24, 0.0, cy), mats["M_FF_CastleBrick"], export_col, 0.02))
    parts.append(_create_part("Shoulder_Cap", _bm_tapered_frustum(5.15, 5.55, 1.12, 1.34, 0.96, 1.14, 0.0, cy), mats["M_FF_RoughStone"], export_col, 0.03))

    # Corner dressed stone quoins up the tapered furnace edges
    quoin_tiers = [
        (0.95, 1.60, 1.56, 1.90),
        (1.65, 2.30, 1.46, 1.78),
        (2.35, 3.00, 1.36, 1.66),
        (3.05, 3.70, 1.24, 1.50),
        (3.75, 4.40, 1.12, 1.36),
        (4.45, 5.10, 1.00, 1.22),
    ]
    for idx, (qz0, qz1, qx, qy) in enumerate(quoin_tiers):
        qz = (qz0 + qz1) * 0.5
        qh = qz1 - qz0
        for sx in (-1, 1):
            for sy in (-1, 1):
                parts.append(
                    _create_part(
                        f"Quoin_{idx}_{sx}_{sy}",
                        _bm_box((sx * (qx - 0.14), cy + sy * (qy - 0.14), qz), (0.42, 0.42, qh)),
                        mats["M_FF_RoughStone"],
                        export_col,
                        0.025,
                    )
                )

    # Riveted wrought-iron horizontal strapping bands around brick shaft
    bands = [
        (1.62, 1.58, 1.94, 0.22),
        (2.85, 1.41, 1.71, 0.24),
        (4.02, 1.22, 1.47, 0.22),
        (5.12, 1.06, 1.28, 0.20),
    ]
    for b_idx, (bz, bx, by, bh) in enumerate(bands):
        parts.append(
            _create_part(
                f"IronBand_{b_idx}",
                _bm_tapered_frustum(bz - bh * 0.5, bz + bh * 0.5, bx + 0.04, by + 0.04, bx + 0.03, by + 0.03, 0.0, cy),
                mats["M_FF_WroughtIron"],
                export_col,
                0.012,
            )
        )

    # ------------------------------------------------------------------
    # 3. Upper Stone Chimney Stack & Crenellated Crown (Z = 5.55 .. 8.35 m)
    # ------------------------------------------------------------------
    parts.append(_create_part("Chimney_BaseBrick", _bm_tapered_frustum(5.55, 7.25, 0.86, 1.00, 0.78, 0.90, 0.0, cy), mats["M_FF_CastleBrick"], export_col, 0.02))
    parts.append(_create_part("Chimney_StoneStack", _bm_tapered_frustum(7.25, 8.05, 0.82, 0.94, 0.88, 1.00, 0.0, cy), mats["M_FF_RoughStone"], export_col, 0.025))
    parts.append(_create_part("Chimney_IronCollar", _bm_box((0.0, cy, 7.25), (1.72, 1.96, 0.16)), mats["M_FF_WroughtIron"], export_col, 0.012))
    # Crown parapet rim + recessed soot cap
    for mx, my, sw, sd in [
        (0.0, cy - 0.82, 1.68, 0.26),
        (0.0, cy + 0.82, 1.68, 0.26),
        (-0.72, cy, 0.26, 1.48),
        (0.72, cy, 0.26, 1.48),
    ]:
        parts.append(_create_part("Chimney_Parapet", _bm_box((mx, my, 8.18), (sw, sd, 0.28)), mats["M_FF_RoughStone"], export_col, 0.02))
    parts.append(_create_part("Chimney_FlueVoid", _bm_box((0.0, cy, 7.98), (1.16, 1.36, 0.12)), mats["M_FF_EmberGlow"], export_col, 0.0))

    # ------------------------------------------------------------------
    # 4. Arched Glowing Forge Hearth & Iron Grate (-X side facing player)
    # ------------------------------------------------------------------
    parts.append(_create_part("Hearth_ApronStone", _bm_box((-1.92, cy, 0.45), (0.65, 1.85, 0.90)), mats["M_FF_RoughStone"], export_col, 0.03))
    parts.append(_create_part("Hearth_ArchPillarN", _bm_box((-1.78, 0.50, 1.45), (0.42, 0.40, 1.25)), mats["M_FF_RoughStone"], export_col, 0.025))
    parts.append(_create_part("Hearth_ArchPillarS", _bm_box((-1.78, -0.90, 1.45), (0.42, 0.40, 1.25)), mats["M_FF_RoughStone"], export_col, 0.025))
    parts.append(_create_part("Hearth_ArchLintel", _bm_box((-1.78, cy, 2.22), (0.46, 1.82, 0.38)), mats["M_FF_RoughStone"], export_col, 0.03))
    parts.append(_create_part("Hearth_EmberCore", _bm_box((-1.56, cy, 1.42), (0.28, 1.02, 1.15)), mats["M_FF_EmberGlow"], export_col, 0.0))
    # Iron vertical grate bars across glowing hearth opening
    for gi in range(5):
        gy = -0.67 + gi * 0.235
        parts.append(_create_part(f"Hearth_GrateBar_{gi}", _bm_box((-1.74, gy, 1.42), (0.07, 0.07, 1.18)), mats["M_FF_WroughtIron"], export_col, 0.008))
    parts.append(_create_part("Hearth_GrateCross", _bm_box((-1.74, cy, 1.42), (0.08, 1.10, 0.08)), mats["M_FF_WroughtIron"], export_col, 0.008))

    # ------------------------------------------------------------------
    # 5. Twin Leather Bellows & Iron Tuyere Assembly (+X side)
    # ------------------------------------------------------------------
    parts.append(_create_part("Bellows_StonePad", _bm_box((1.72, cy, 0.35), (0.95, 1.90, 0.70)), mats["M_FF_RoughStone"], export_col, 0.025))
    for bi, by in enumerate((-0.70, 0.30)):
        parts.append(_create_part(f"Bellows_Bot_{bi}", _bm_box((1.76, by, 0.80), (0.86, 0.74, 0.10)), mats["M_FF_TimberPlanks"], col=export_col, bevel_width=0.015))
        for ri, rz in enumerate((0.92, 1.06, 1.20)):
            scl = 1.0 - ri * 0.07
            parts.append(_create_part(f"Bellows_Pleat_{bi}_{ri}", _bm_box((1.76, by, rz), (0.76 * scl, 0.64 * scl, 0.13)), mats["M_FF_Leather"], export_col, 0.02))
        top_bm = _bm_box((1.78, by, 1.38), (0.90, 0.76, 0.11))
        bmesh.ops.rotate(top_bm, cent=Vector((1.42, by, 1.38)), matrix=Matrix.Rotation(math.radians(-12.0), 3, "Y"))
        parts.append(_create_part(f"Bellows_Top_{bi}", top_bm, mats["M_FF_TimberPlanks"], export_col, 0.015))
        parts.append(
            _create_part(
                f"Bellows_Tuyere_{bi}",
                _bm_cylinder((1.22, by, 1.02), 0.11, 0.13, 0.65, segments=12, rot_euler=(0.0, math.radians(90.0), 0.0)),
                mats["M_FF_WroughtIron"],
                export_col,
                0.008,
            )
        )
    _add_beam(parts, "Bellows_FramePostA", (2.10, -1.10, 0.70), (2.10, -1.10, 2.25), 0.14, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Bellows_FramePostB", (2.10, 0.70, 0.70), (2.10, 0.70, 2.25), 0.14, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Bellows_CrossShaft", (2.10, -1.20, 2.15), (2.10, 0.80, 2.15), 0.12, mats["M_FF_WroughtIron"], export_col, 0.01)

    # ------------------------------------------------------------------
    # 6. Standardized Conveyor Port Hoods (Exact Input0 & Output2 Alignment)
    # ------------------------------------------------------------------
    # Input0 @ Actor (0, -300, 100) -> Blender (0, -2.70, 1.00); hood overlaps by 14 cm to -2.84
    _build_port_hood(parts, "Port_Input0", y_outer=-2.84, y_inner=-1.80, y_throat=-2.52, mats=mats, col=export_col)
    # Output2 @ Actor (0, +200, 100) -> Blender (0, +2.30, 1.00); hood overlaps by 14 cm to +2.44
    _build_port_hood(parts, "Port_Output2", y_outer=2.44, y_inner=1.40, y_throat=2.12, mats=mats, col=export_col)

    # ------------------------------------------------------------------
    # 7. Timber Work-Shed Overhang & Roofed Awning Over Hearth (-X)
    # ------------------------------------------------------------------
    _add_beam(parts, "Frame_ColNW", (-1.92, 1.70, 0.10), (-1.92, 1.70, 2.85), 0.22, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Frame_ColSW", (-1.92, -2.10, 0.10), (-1.92, -2.10, 2.85), 0.22, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Frame_BeamW", (-1.92, -2.25, 2.82), (-1.92, 1.85, 2.82), 0.20, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Frame_TieWN", (-1.92, 1.70, 2.85), (-1.20, 1.70, 3.28), 0.16, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Frame_TieWS", (-1.92, -2.10, 2.85), (-1.20, -2.10, 3.28), 0.16, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Frame_TieWM", (-1.92, cy, 2.85), (-1.20, cy, 3.28), 0.16, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Brace_WN", (-1.92, 1.70, 2.05), (-1.92, 1.00, 2.82), 0.12, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Brace_WS", (-1.92, -2.10, 2.05), (-1.92, -1.40, 2.82), 0.12, mats["M_FF_TimberPlanks"], export_col)

    # Sloped plank shed awning over the -X forge hearth
    roof_bm = _bm_box((-1.62, cy, 3.22), (1.18, 4.30, 0.11))
    bmesh.ops.rotate(roof_bm, cent=Vector((-1.62, cy, 3.22)), matrix=Matrix.Rotation(math.radians(-30.0), 3, "Y"))
    parts.append(_create_part("Hearth_AwningRoof", roof_bm, mats["M_FF_TimberPlanks"], export_col, 0.015))

    for px_s, py_s in [(-1.92, 1.70), (-1.92, -2.10)]:
        parts.append(_create_part("Post_IronShoe", _bm_box((px_s, py_s, 0.20), (0.28, 0.28, 0.36)), mats["M_FF_WroughtIron"], export_col, 0.012))

    # Output & Input belt-hood upper timber header beams resting flush atop the iron port lintels (Z=1.90)
    _add_beam(parts, "Hood_BeamN", (-1.22, 1.92, 1.99), (1.22, 1.92, 1.99), 0.18, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Hood_BeamS", (-1.22, -2.32, 1.99), (1.22, -2.32, 1.99), 0.18, mats["M_FF_TimberPlanks"], export_col)

    # ------------------------------------------------------------------
    # 8. Exact Power Connection Mast (-2.20, -2.80, +4.80 m)
    # Matches Actor (+220, -310, +480) = UE Local (-220, +280, +480) cm
    # ------------------------------------------------------------------
    px, py, pz = -2.20, -2.80, 4.80
    parts.append(_create_part("PowerMast_Footing", _bm_box((px, py, 0.22), (0.56, 0.56, 0.44)), mats["M_FF_RoughStone"], export_col, 0.02))
    _add_beam(parts, "PowerMast_Post", (px, py, 0.40), (px, py, pz), 0.20, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "PowerMast_Brace", (-1.92, -2.10, 2.82), (px, py, 3.85), 0.14, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "PowerMast_Tie", (-1.15, -1.55, 4.35), (px, py, 4.65), 0.12, mats["M_FF_WroughtIron"], export_col, 0.01)
    # Wrought-iron insulator cap & caged warm lantern beneath power wire anchor (pz = 4.80 m)
    parts.append(_create_part("PowerMast_IronCap", _bm_box((px, py, pz - 0.12), (0.36, 0.36, 0.22)), mats["M_FF_WroughtIron"], export_col, 0.015))
    parts.append(_create_part("PowerMast_Ring", _bm_cylinder((px, py, pz + 0.02), 0.10, 0.10, 0.10, segments=12), mats["M_FF_WroughtIron"], export_col, 0.005))
    parts.append(_create_part("PowerMast_LanternCore", _bm_box((px + 0.28, py, pz - 0.44), (0.16, 0.16, 0.22)), mats["M_FF_EmberGlow"], export_col, 0.0))
    parts.append(_create_part("PowerMast_LanternTop", _bm_box((px + 0.28, py, pz - 0.30), (0.24, 0.24, 0.06)), mats["M_FF_WroughtIron"], export_col, 0.01))
    parts.append(_create_part("PowerMast_LanternBot", _bm_box((px + 0.28, py, pz - 0.58), (0.22, 0.22, 0.06)), mats["M_FF_WroughtIron"], export_col, 0.01))
    parts.append(_create_part("PowerMast_LanternArm", _bm_box((px + 0.16, py, pz - 0.24), (0.36, 0.08, 0.08)), mats["M_FF_WroughtIron"], export_col, 0.01))

    # ------------------------------------------------------------------
    # 9. Wrought-Iron Mounting Bracket for BP_ProductionIndicatorInstanced
    # Indicator Actor (-125, -238, 245) -> Blender (+1.25, -2.08, 2.45)
    # ------------------------------------------------------------------
    ix, iy, iz = _actor_cm_to_blender(-125.0, -238.0, 245.0)
    parts.append(_create_part("Indicator_BackPlate", _bm_box((ix, iy + 0.12, iz + 0.27), (0.48, 0.26, 0.72)), mats["M_FF_WroughtIron"], export_col, 0.015))
    parts.append(_create_part("Indicator_Corbel", _bm_box((ix, iy + 0.30, iz - 0.05), (0.44, 0.56, 0.16)), mats["M_FF_WroughtIron"], export_col, 0.015))
    _add_beam(parts, "Indicator_Strut", (ix, iy + 0.50, iz - 0.47), (ix, iy + 0.04, iz - 0.03), 0.10, mats["M_FF_WroughtIron"], export_col, 0.01)

    # ------------------------------------------------------------------
    # 10. Join Visual Parts -> SM_FF_StoneBloomery, Apply Box UV0 + Packed UV1 Lightmap
    # ------------------------------------------------------------------
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()

    hero = bpy.context.active_object
    hero.name = "SM_FF_StoneBloomery"
    hero.data.name = "SM_FF_StoneBloomery"
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    _add_box_uv(hero.data, texels_per_meter=0.40)
    while len(hero.data.uv_layers) < 2:
        hero.data.uv_layers.new(name="Lightmap")
    hero.data.uv_layers[0].name = "UVMap"
    hero.data.uv_layers[1].name = "Lightmap"
    hero.data.uv_layers.active_index = 1

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    hero.data.uv_layers.active_index = 0

    # ------------------------------------------------------------------
    # 11. Create 4 Convex Collision Hulls (UCX_SM_FF_StoneBloomery_01..04)
    # ------------------------------------------------------------------
    ucx_boxes = [
        ("UCX_SM_FF_StoneBloomery_01", (0.0, cy, 2.55), (4.20, 4.40, 5.10)),
        ("UCX_SM_FF_StoneBloomery_02", (0.0, cy, 6.95), (2.10, 2.30, 2.85)),
        ("UCX_SM_FF_StoneBloomery_03", (0.0, cy, 1.15), (4.60, 5.10, 2.30)),
        ("UCX_SM_FF_StoneBloomery_04", (-2.20, -2.80, 2.45), (0.55, 0.55, 4.90)),
    ]
    for ucx_name, center, size in ucx_boxes:
        ucx = _create_part(ucx_name, _bm_box(center, size), mats["M_FF_WroughtIron"], export_col, bevel_width=0.0)
        ucx.display_type = "WIRE"
        ucx.hide_render = True
    _add_socket_empties(export_col, z_shift=0.0, include_feet=True)

    # ------------------------------------------------------------------
    # 12. Frame Studio_Icon_Camera & Studio Lights for full 8.4m Silhouette
    # Frame -X/-Y view so glowing hearth, power mast, and port bracket are all crisp
    # ------------------------------------------------------------------
    target = Vector((-0.2, -0.20, 3.85))
    cam_obj = bpy.data.objects.get("Studio_Icon_Camera")
    if cam_obj is not None:
        cam_obj.location = Vector((-10.5, -11.2, 8.6))
        cam_obj.data.lens = 45.0
        toolkit._point_at(cam_obj, target)

    light_specs = {
        "Studio_Key_Light": (Vector((-9.5, -9.0, 12.0)), 2200.0, 6.0),
        "Studio_Fill_Light": (Vector((9.5, -7.0, 8.0)), 950.0, 7.5),
        "Studio_Rim_Light": (Vector((7.0, 10.5, 11.0)), 1200.0, 5.0),
    }
    for lname, (loc, energy, lsize) in light_specs.items():
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    # Report bounds & tri count
    bpy.context.view_layer.update()
    pts = [hero.matrix_world @ Vector(c) for c in hero.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    print(
        f"[OK] Built SM_FF_StoneBloomery: size=({sz[0]:.2f} x {sz[1]:.2f} x {sz[2]:.2f}) m, "
        f"min=({mn[0]:.2f}, {mn[1]:.2f}, {mn[2]:.2f}), max=({mx[0]:.2f}, {mx[1]:.2f}, {mx[2]:.2f}), "
        f"tris~={tris}, mats={len(hero.data.materials)}, uvs={len(hero.data.uv_layers)}"
    )

    OUT_BLEND.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
    print(f"[OK] Saved -> {OUT_BLEND}")

    # Render crisp beauty preview before exporting proxy
    PREVIEW_PNG.parent.mkdir(parents=True, exist_ok=True)
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.cycles.samples = 48
    scene.render.film_transparent = True
    scene.render.filepath = str(PREVIEW_PNG)
    bpy.ops.render.render(write_still=True)
    print(f"[OK] Rendered beauty preview -> {PREVIEW_PNG}")

    if toolkit.cmd_validate_export(OUT_BLEND, HERO_FBX) != 0:
        return 1

    return build_vfx_socket_proxy()


if __name__ == "__main__":
    raise SystemExit(build_stone_bloomery())
