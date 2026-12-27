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

MODELS_DIR = Path(__file__).resolve().parent
REPO_ROOT = MODELS_DIR.parents[1]
sys.path.insert(0, str(MODELS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tools"))
import blender_ue_toolkit as toolkit  # noqa: E402
import mesh_primitives as mp  # noqa: E402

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
ICON_256 = REPO_ROOT / "assets" / "exports" / "tier00" / "icons" / "T_Icon_StoneBloomery_256.png"
ICON_512 = REPO_ROOT / "assets" / "exports" / "tier00" / "icons" / "T_Icon_StoneBloomery_512.png"
PREVIEW_PNG = REPO_ROOT / "build" / "preview_SM_FF_StoneBloomery.png"


def _actor_cm_to_blender(ax: float, ay: float, az: float) -> tuple[float, float, float]:
    """Convert Build_SmelterMk1_C Actor-space cm into SM_FF_StoneBloomery Blender meters."""
    return (-ax / 100.0, (ay + 30.0) / 100.0, az / 100.0)


def _ensure_extra_materials() -> dict[str, bpy.types.Material]:
    """Delegate cleanly to mesh_primitives custom material loader."""
    return mp.ensure_t0_materials()


def _import_vanilla_ref(glb_path: Path, ref_col: bpy.types.Collection, prefix: str) -> None:
    mp.import_vanilla_ref(glb_path, ref_col, prefix=prefix)


def _add_box_uv(mesh: bpy.types.Mesh, texels_per_meter: float = 0.55) -> None:
    """Assign deterministic world-aligned cubic box UV0 while preserving beam-aligned grain UVs."""
    mp.apply_box_uv(mesh, texels_per_meter=texels_per_meter, strip_tag=True)


def _create_part(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel_width: float = 0.025,
    smooth: bool = True,
    bevel_segments: int = 1,
) -> bpy.types.Object:
    return mp.create_part(name, bm, mat, col, bevel_width=bevel_width, smooth=smooth, bevel_segments=bevel_segments)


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
    if (Vector(p1) - Vector(p0)).length < 1e-4:
        return
    parts.append(mp.create_part(name, mp.bm_beam(p0, p1, thickness, thickness), mat, col, bevel_width=bevel, bevel_segments=1))


def _build_port_hood(
    parts: list[bpy.types.Object],
    prefix: str,
    y_outer: float,
    y_inner: float,
    y_throat: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    is_output: bool = False,
) -> None:
    """Build standardized 188cm-wide medieval conveyor port collar at z = 1.00 m (Input=Iron, Output=Brass)."""
    ym = (y_outer + y_inner) * 0.5
    depth = abs(y_outer - y_inner)
    frame_mat = mats["M_FF_Brass"] if is_output else mats["M_FF_WroughtIron"]
    # Continuous solid stone plinth sill down to Z=0 (eliminating dark ground gap below hood!)
    # while leaving interior [-0.94..+0.94, z=0.80..1.68] clear for 180.8cm belt and avoiding coplanar side Z-fighting.
    parts.append(_create_part(f"{prefix}_Sill", _bm_box((0.0, ym, 0.42), (2.52, depth + 0.08, 0.76)), mats["M_FF_RoughStone"], col, 0.02))
    parts.append(_create_part(f"{prefix}_SideL", _bm_box((-1.06, ym, 1.24), (0.24, depth, 0.88)), frame_mat, col, 0.018))
    parts.append(_create_part(f"{prefix}_SideR", _bm_box((1.06, ym, 1.24), (0.24, depth, 0.88)), frame_mat, col, 0.018))
    parts.append(_create_part(f"{prefix}_Top", _bm_box((0.0, ym, 1.80), (2.44, depth + 0.08, 0.24)), frame_mat, col, 0.02))
    parts.append(_create_part(f"{prefix}_IronPlateSill", _bm_box((0.0, ym, 0.83), (1.80, depth + 0.02, 0.06)), frame_mat, col, 0.008))
    # Furnace throat backing positioned cleanly inside collar behind belt endpoint
    mp.add_port_void_plane(
        parts,
        f"{prefix}_Throat",
        (0.0, y_throat, 1.24),
        1.86,
        0.82,
        "+Y" if y_outer > y_inner else "-Y",
        col,
        thickness=0.06,
        mat_void=mats["M_FF_PortVoid"],
    )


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

    # Low stone paving slabs under conveyor inlet/outlet & power mast (clear of Plinth_Lower and Port_Sill!)
    parts.append(_create_part("Apron_Input", _bm_box((0.0, -2.70, 0.10), (2.60, 0.52, 0.20)), mats["M_FF_RoughStone"], export_col, 0.02))
    parts.append(_create_part("Apron_Output", _bm_box((0.0, 2.30, 0.10), (2.60, 0.52, 0.20)), mats["M_FF_RoughStone"], export_col, 0.02))

    # ------------------------------------------------------------------
    # 2. Tapered Clay-Brick Bloomery Shaft & Corner Stone Quoins (Z = 0.66 .. 5.55 m)
    # ------------------------------------------------------------------
    parts.append(_create_part("Shaft_Brick_Lower", _bm_tapered_frustum(0.66, 2.85, 1.61, 2.04, 1.33, 1.68, 0.0, cy), mats["M_FF_CastleBrick"], export_col, 0.02))
    parts.append(_create_part("Shaft_Brick_Upper", _bm_tapered_frustum(2.85, 5.15, 1.31, 1.66, 0.98, 1.24, 0.0, cy), mats["M_FF_CastleBrick"], export_col, 0.02))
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

    # Riveted wrought-iron horizontal strapping bands around brick shaft (>=3cm proud of quoins)
    bands = [
        (1.62, 1.63, 1.99, 0.22),
        (2.85, 1.44, 1.74, 0.24),
        (4.02, 1.22, 1.47, 0.22),
        (5.12, 1.13, 1.35, 0.20),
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
        (-0.72, cy, 0.26, 1.36),
        (0.72, cy, 0.26, 1.36),
    ]:
        parts.append(_create_part("Chimney_Parapet", _bm_box((mx, my, 8.18), (sw, sd, 0.28)), mats["M_FF_RoughStone"], export_col, 0.02))
    parts.append(_create_part("Chimney_FlueVoid", _bm_box((0.0, cy, 8.07), (1.16, 1.36, 0.14)), mats["M_FF_EmberGlow"], export_col, 0.0))

    # ------------------------------------------------------------------
    # 4. Arched Glowing Forge Hearth & Iron Grate (-X side facing player)
    # ------------------------------------------------------------------
    parts.append(_create_part("Hearth_ApronStone", _bm_box((-1.92, cy, 0.43), (0.65, 1.85, 0.82)), mats["M_FF_RoughStone"], export_col, 0.03))
    parts.append(_create_part("Hearth_ArchPillarN", _bm_box((-1.78, 0.50, 1.45), (0.42, 0.40, 1.25)), mats["M_FF_RoughStone"], export_col, 0.025))
    parts.append(_create_part("Hearth_ArchPillarS", _bm_box((-1.78, -0.90, 1.45), (0.42, 0.40, 1.25)), mats["M_FF_RoughStone"], export_col, 0.025))
    parts.append(_create_part("Hearth_ArchLintel", _bm_box((-1.78, cy, 2.22), (0.46, 1.82, 0.38)), mats["M_FF_RoughStone"], export_col, 0.03))
    parts.append(_create_part("Hearth_EmberCore", _bm_box((-1.67, cy, 1.42), (0.06, 1.02, 1.15)), mats["M_FF_EmberGlow"], export_col, 0.0))
    # Iron vertical grate bars across glowing hearth opening
    for gi in range(5):
        gy = -0.67 + gi * 0.235
        parts.append(_create_part(f"Hearth_GrateBar_{gi}", _bm_box((-1.76, gy, 1.42), (0.06, 0.07, 1.18)), mats["M_FF_WroughtIron"], export_col, 0.008))
    parts.append(_create_part("Hearth_GrateCross", _bm_box((-1.82, cy, 1.42), (0.06, 1.10, 0.08)), mats["M_FF_WroughtIron"], export_col, 0.008))

    # ------------------------------------------------------------------
    # 5. Twin Leather Bellows Bases & Tuyeres (+X side; moving upper lids/pleats split to SM_FF_StoneBloomery_Bellows!)
    parts.append(_create_part("Bellows_StonePad", _bm_box((1.72, cy, 0.36), (0.95, 1.90, 0.68)), mats["M_FF_RoughStone"], export_col, 0.025))
    for bi, by in enumerate((-0.70, 0.30)):
        parts.append(_create_part(f"Bellows_Bot_{bi}", _bm_box((1.76, by, 0.80), (0.86, 0.74, 0.10)), mats["M_FF_TimberPlanks"], col=export_col, bevel_width=0.015))
        parts.append(_create_part(f"Bellows_Pleat0_{bi}", _bm_box((1.76, by, 0.92), (0.76, 0.64, 0.13)), mats["M_FF_Leather"], export_col, 0.02))
        parts.append(
            _create_part(
                f"Bellows_Tuyere_{bi}",
                _bm_cylinder((1.28, by, 1.02), 0.11, 0.13, 0.72, segments=12, rot_euler=(0.0, math.radians(90.0), 0.0)),
                mats["M_FF_WroughtIron"],
                export_col,
                0.008,
            )
        )
    _add_beam(parts, "Bellows_FramePostA", (2.10, -1.10, 0.70), (2.10, -1.10, 2.25), 0.14, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Bellows_FramePostB", (2.10, 0.70, 0.70), (2.10, 0.70, 2.25), 0.14, mats["M_FF_TimberPlanks"], export_col)
    _add_beam(parts, "Bellows_CrossShaft", (2.10, -1.20, 2.15), (2.10, 0.80, 2.15), 0.08, mats["M_FF_WroughtIron"], export_col, 0.01)

    # ------------------------------------------------------------------
    # 6. Standardized Conveyor Port Hoods (Exact Input0 & Output2 Alignment)
    # ------------------------------------------------------------------
    # Input0 @ Actor (0, -300, 100) -> Blender (0, -2.70, 1.00); hood overlaps by 14 cm to -2.84
    _build_port_hood(parts, "Port_Input0", y_outer=-2.84, y_inner=-1.80, y_throat=-2.46, mats=mats, col=export_col, is_output=False)
    # Output2 @ Actor (0, +200, 100) -> Blender (0, +2.30, 1.00); hood overlaps by 14 cm to +2.44
    _build_port_hood(parts, "Port_Output2", y_outer=2.44, y_inner=1.40, y_throat=2.06, mats=mats, col=export_col, is_output=True)

    # ------------------------------------------------------------------
    # 7. Timber Work-Shed Overhang & Roofed Awning Over Hearth (-X)
    # ------------------------------------------------------------------
    # Twin heavy warm-oak awning frame over -X hearth (harmonized with walnut awning planks)
    _add_beam(parts, "Frame_ColNW", (-1.92, 1.70, 0.10), (-1.92, 1.70, 2.85), 0.22, mats["M_FF_WarmOak"], export_col)
    _add_beam(parts, "Frame_ColSW", (-1.92, -2.10, 0.10), (-1.92, -2.10, 2.85), 0.22, mats["M_FF_WarmOak"], export_col)
    _add_beam(parts, "Frame_BeamW", (-1.92, -2.25, 2.82), (-1.92, 1.85, 2.82), 0.16, mats["M_FF_WarmOak"], export_col)
    _add_beam(parts, "Frame_TieWN", (-1.92, 1.70, 2.73), (-1.20, 1.70, 3.16), 0.16, mats["M_FF_WarmOak"], export_col)
    _add_beam(parts, "Frame_TieWS", (-1.92, -2.10, 2.73), (-1.20, -2.10, 3.16), 0.16, mats["M_FF_WarmOak"], export_col)
    _add_beam(parts, "Frame_TieWM", (-1.92, cy, 2.73), (-1.20, cy, 3.16), 0.16, mats["M_FF_WarmOak"], export_col)
    _add_beam(parts, "Brace_WN", (-1.92, 1.70, 2.05), (-1.92, 1.00, 2.82), 0.12, mats["M_FF_WarmOak"], export_col)
    _add_beam(parts, "Brace_WS", (-1.92, -2.10, 2.05), (-1.92, -1.40, 2.82), 0.12, mats["M_FF_WarmOak"], export_col)

    # Sloped plank shed awning over the -X forge hearth
    roof_bm = _bm_box((-1.62, cy, 3.22), (1.18, 4.30, 0.11))
    bmesh.ops.rotate(roof_bm, cent=Vector((-1.62, cy, 3.22)), matrix=Matrix.Rotation(math.radians(-30.0), 3, "Y"))
    parts.append(_create_part("Hearth_AwningRoof", roof_bm, mats["M_FF_TimberPlanks"], export_col, 0.015))
    _add_beam(parts, "Hearth_AwningEaveBeam", (-2.12, -2.35, 2.94), (-2.12, 1.95, 2.94), 0.10, mats["M_FF_WarmOak"], export_col, 0.01)

    for px_s, py_s in [(-1.92, 1.70), (-1.92, -2.10)]:
        parts.append(_create_part("Post_IronShoe", _bm_box((px_s, py_s, 0.20), (0.28, 0.28, 0.36)), mats["M_FF_WroughtIron"], export_col, 0.012))

    # Output & Input belt-hood upper timber header beams resting flush atop the iron port lintels (Z=1.90)
    _add_beam(parts, "Hood_BeamN", (-1.22, 1.92, 1.99), (1.22, 1.92, 1.99), 0.18, mats["M_FF_WarmOak"], export_col)
    _add_beam(parts, "Hood_BeamS", (-1.22, -2.32, 1.99), (1.22, -2.32, 1.99), 0.18, mats["M_FF_WarmOak"], export_col)

    # ------------------------------------------------------------------
    # 8. Exact Power Connection Mast (-2.20, -2.80, +4.80 m)
    # Matches Actor (+220, -310, +480) = UE Local (-220, +280, +480) cm
    # ------------------------------------------------------------------
    px, py, pz = -2.20, -2.80, 4.80
    parts.append(_create_part("PowerMast_Footing", _bm_box((px, py, 0.22), (0.56, 0.56, 0.44)), mats["M_FF_RoughStone"], export_col, 0.02))
    _add_beam(parts, "PowerMast_Post", (px, py, 0.40), (px, py, pz - 0.06), 0.20, mats["M_FF_WarmOak"], export_col)
    _add_beam(parts, "PowerMast_Brace", (-1.92, -2.10, 2.82), (px, py, 3.85), 0.14, mats["M_FF_WarmOak"], export_col)
    _add_beam(parts, "PowerMast_Tie", (-1.15, -1.55, 4.35), (px, py, 4.65), 0.12, mats["M_FF_WroughtIron"], export_col, 0.01)
    # Wrought-iron insulator cap & caged warm lantern beneath power wire anchor (pz = 4.80 m)
    parts.append(_create_part("PowerMast_IronCap", _bm_box((px, py, pz - 0.12), (0.36, 0.36, 0.22)), mats["M_FF_WroughtIron"], export_col, 0.015))
    parts.append(_create_part("PowerMast_Ring", _bm_cylinder((px, py, pz + 0.02), 0.10, 0.10, 0.10, segments=20), mats["M_FF_WroughtIron"], export_col, 0.005))
    parts.append(_create_part("PowerMast_LanternCore", _bm_box((px + 0.28, py, pz - 0.44), (0.16, 0.16, 0.22)), mats["M_FF_EmberGlow"], export_col, 0.0))
    parts.append(_create_part("PowerMast_LanternTop", _bm_box((px + 0.28, py, pz - 0.30), (0.24, 0.24, 0.06)), mats["M_FF_WroughtIron"], export_col, 0.01))
    parts.append(_create_part("PowerMast_LanternBot", _bm_box((px + 0.28, py, pz - 0.58), (0.22, 0.22, 0.06)), mats["M_FF_WroughtIron"], export_col, 0.01))
    parts.append(_create_part("PowerMast_LanternArm", _bm_box((px + 0.16, py, pz - 0.24), (0.36, 0.08, 0.08)), mats["M_FF_WroughtIron"], export_col, 0.01))

    # ------------------------------------------------------------------
    # 9. Wrought-Iron Mounting Bracket for BP_ProductionIndicatorInstanced
    # Indicator Actor (-125, -238, 245) -> Blender (+1.25, -2.08, 2.45)
    # ------------------------------------------------------------------
    ix, iy, iz = _actor_cm_to_blender(-125.0, -238.0, 245.0)
    parts.append(_create_part("Indicator_BackPlate", _bm_box((ix, iy + 0.14, iz + 0.34), (0.54, 0.26, 0.60)), mats["M_FF_WroughtIron"], export_col, 0.015))
    parts.append(_create_part("Indicator_Corbel", _bm_box((ix, iy + 0.25, iz - 0.05), (0.60, 0.52, 0.18)), mats["M_FF_WroughtIron"], export_col, 0.015))
    _add_beam(parts, "Indicator_Strut", (ix, iy + 0.44, iz - 0.48), (ix, iy + 0.14, iz - 0.08), 0.10, mats["M_FF_WroughtIron"], export_col, 0.01)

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
    mp.apply_weighted_normals(hero)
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
        ("UCX_SM_FF_StoneBloomery_03", (0.0, +0.05, 1.15), (4.40, 4.50, 2.30)),
        ("UCX_SM_FF_StoneBloomery_04", (-2.20, -2.80, 2.45), (0.55, 0.55, 4.90)),
    ]
    for ucx_name, center, size in ucx_boxes:
        ucx = _create_part(ucx_name, _bm_box(center, size), mats["M_FF_WroughtIron"], export_col, bevel_width=0.0, smooth=False)
        ucx.display_type = "WIRE"
        ucx.hide_render = True
    _add_socket_empties(export_col, z_shift=0.0, include_feet=True)

    # ------------------------------------------------------------------
    # 12. Frame Studio_Icon_Camera & Studio Lights for full 8.4m Silhouette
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

    if toolkit.cmd_validate_export(OUT_BLEND, HERO_FBX) != 0:
        return 1

    toolkit.cmd_render_icon(OUT_BLEND, ICON_256, ICON_512)
    mp.render_qa_sheet(OUT_BLEND, mp.QA_DIR / "QA_SM_FF_StoneBloomery.png", Vector((-10.5, -11.2, 8.6)), target, cam_lens=45.0)

    # Export animated twin blacksmith bellows lids (pivot=(1.42, -0.20, 1.38), pumps around Y!)
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col_b = toolkit._get_or_create_collection("Export_Model")
    mb = mp.ensure_t0_materials()
    px, py, pz = 1.42, -0.20, 1.38
    bparts = []
    for bi, by in enumerate((-0.70, 0.30)):
        ly = by - py
        for ri, rz in enumerate((1.06, 1.20), start=1):
            scl = 1.0 - ri * 0.07
            bparts.append(mp.create_part(f"SBB_Pleat_{bi}_{ri}", mp.bm_box((1.76 - px, ly, rz - pz), (0.76 * scl, 0.64 * scl, 0.14)), mb["M_FF_Leather"], col_b, 0.015))
        bparts.append(mp.create_part(f"SBB_Lid_{bi}", mp.bm_box((1.78 - px, ly, 0.0), (0.90, 0.76, 0.11), rot_deg=(0.0, -12.0, 0.0)), mb["M_FF_TimberPlanks"], col_b, 0.012))
    mp.finalize_and_export_hero(
        mesh_name="SM_FF_StoneBloomery_Bellows",
        parts=bparts,
        ucx_boxes=[],
        export_col=col_b,
        mat_ucx=mb["M_FF_WroughtIron"],
        cam_loc=Vector((2.5, -2.8, 1.6)),
        target=Vector((0.3, 0.0, -0.1)),
        lights=[
            ("Studio_Key_Light", Vector((-4.5, -4.5, 5.5)), 1500.0, 4.0),
            ("Studio_Fill_Light", Vector((4.5, -3.5, 3.5)), 800.0, 5.0),
            ("Studio_Rim_Light", Vector((3.5, 4.5, 4.5)), 900.0, 4.0),
        ],
        blend_out=OUT_BLEND.parent / "SM_FF_StoneBloomery_Bellows.blend",
        fbx_out=HERO_FBX.parent / "SM_FF_StoneBloomery_Bellows.fbx",
        cam_lens=45.0,
        texels_per_meter=0.60,
        qa_out=mp.QA_DIR / "QA_SM_FF_StoneBloomery_Bellows.png",
    )
    return build_vfx_socket_proxy()


if __name__ == "__main__":
    raise SystemExit(build_stone_bloomery())
