#!/usr/bin/env python3
"""
Blender 5.3.0 Modular AAA Builder for the FantisFactory Keep Milestone Freighter:
  "Guild Courier Dirigible Airship" (V2 Modular Split)

Splits the 14.0m airship into high-detail modular StaticMeshes so every close-up angle
reads crisp and architectural (zero melted deck clutter, zero metallic bleed on canvas/oak):

  1. SM_FF_KeepDirigible (~32k tris):
       - Dedicated 1536^3 Direct3D-V3 + UltraTex 2K PBR Gasbag Envelope (M_FF_Dirigible_Envelope,
         strictly matte parchment canvas rough=0.72..0.90 & zero metallic bleed on cloth)
       - 4x Razor-sharp procedural oak-framed cruciform canvas Tail Stabilizer Fins
       - 4x Heavy oak A-frame suspension struts + riveted iron collars + 8 taut diagonal rigging cables
       - Centered 12-bar forged wrought-iron Coal-Burner Furnace Cage + brass collector hood + recessed embers
  2. SM_FF_KeepDirigible_Gondola (~18k tris):
       - Multi-station lofted clinker-built dark oak boat hull + riveted iron strakes + bow scroll prow + rudder
       - 6 recessed round brass portholes with clear glass & dark backing
       - Open planked midship deck + recessed wrought-iron cargo hatch grate + fore helm deck + aft poop deck
       - Twin oak companionway staircases flanking an arched oak stern cabin door with iron hinges & brass ring
       - Turned-oak 8-spoke Ship's Helm Wheel on carved oak stanchion + brass compass binnacle dome
       - Curved turned-timber & brass guard railings around fore & aft decks
       - Clear-glass (M_FF_ClearCisternGlass) Bow & Stern Brass Ship Lanterns with glowing ember candle cores
       - Twin precision-machined cylindrical Brass & Oak-Stave Thruster Nacelles with 12 internal brass intake
         stator fan blades, matte dark throat (M_FF_PortVoid), forged iron twin outrigger arms & rear drive axles
       - Heavy oak & iron Keel Cargo Cradle Rails, Brass Winch Fairlead & Brass Mooring Cleats
  3. Reuses crisp existing SM_FF_KeepDirigible_Propeller, SM_FF_KeepDirigible_CargoSling, SM_FF_KeepDirigible_Rope.
  4. Renders a 6-panel Cycles PBR look-dev QA sheet (Hero, Rear/Fins, Helm & Deck Close-Up,
     Machined Nacelle & Prop Close-Up, Coal-Burner Cage Close-Up, and Bow Lantern & Hull Close-Up).

Coordinate Contract (Blender m -> UE Mesh Local cm = (+100*bx, -100*by, +100*bz)):
  - Forward (Nose) = +X, Tail = -X, Port = +Y, Starboard = -Y, Keel bottom = Z = 0.00m
  - Port / Starboard Propeller Mounts (Blender):  (-3.00, +2.20, +1.44) & (-3.00, -2.20, +1.44)
  - Coal Burner Flame & Light Center (Blender):   ( 0.00,  0.00, +3.02) (strictly inside 0.42m iron cage!)
  - Keel Winch Anchor (Blender):                  ( 0.00,  0.00, +0.25)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_t0_keep_dirigible_v2.py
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
ENV_GLB = RAW_DIR / "dirigible_envelope.glb"
TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "keep_dirigible"
ENV_BC = TEX_DIR / "T_FF_Dirigible_Envelope_BaseColor.png"
ENV_NX = TEX_DIR / "T_FF_Dirigible_Envelope_NormalDX.png"
ENV_ORM = TEX_DIR / "T_FF_Dirigible_Envelope_ORM.png"

ARCH_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "hub_arch"
BLEND_DIR = REPO_ROOT / "assets" / "blender" / "tier00"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "tier00"
QA_DIR = EXPORT_DIR / "qa"
QA_OUT = QA_DIR / "QA_SM_FF_KeepDirigible_V2.png"

ENV_CENTER_Z = 5.85
ENV_LENGTH_M = 13.60
PROP_PORT_LOC = Vector((-3.00, +2.20, 1.44))
PROP_STBD_LOC = Vector((-3.00, -2.20, 1.44))
BURNER_LOC = Vector((0.00, 0.00, 3.02))
WINCH_LOC = Vector((0.00, 0.00, 0.25))


# ---------------------------------------------------------------------------
# PBR Map Calibration & Material Helpers
# ---------------------------------------------------------------------------

def _pack_calibrated_envelope_pbr() -> None:
    """Pack 2K DX PBR maps for M_FF_Dirigible_Envelope with strictly matte canvas & zero metallic bleed."""
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    bc_im = Image.open(RAW_DIR / "dirigible_envelope_BaseColor.png").convert("RGB")
    nx_im = Image.open(RAW_DIR / "dirigible_envelope_Normal.png").convert("RGB")
    ao_im = Image.open(RAW_DIR / "dirigible_envelope_AO.png").convert("L").resize(bc_im.size, Image.Resampling.BILINEAR)
    rg_im = Image.open(RAW_DIR / "dirigible_envelope_Roughness.png").convert("L").resize(bc_im.size, Image.Resampling.BILINEAR)
    mt_im = Image.open(RAW_DIR / "dirigible_envelope_Metallic.png").convert("L").resize(bc_im.size, Image.Resampling.BILINEAR)

    bc_f = np.array(bc_im, dtype=np.float32) / 255.0
    ao_f = np.clip(np.array(ao_im, dtype=np.float32) / 255.0, 0.32, 1.0)
    rg_raw = np.array(rg_im, dtype=np.float32) / 255.0
    mt_raw = np.array(mt_im, dtype=np.float32) / 255.0

    # Strict cloth/rope metallic mask gate: bright parchment canvas (luma > 0.44) must NEVER carry metallic bleed!
    luma = 0.299 * bc_f[..., 0] + 0.587 * bc_f[..., 1] + 0.114 * bc_f[..., 2]
    # Only dark wrought-iron/brass bands & nose cap (luma < 0.40 AND raw metallic > 0.32) stay metallic
    cloth_mask = np.clip((luma - 0.36) / 0.10, 0.0, 1.0)
    mt_clean = mt_raw * (1.0 - cloth_mask)
    mt_clean = np.where(mt_clean < 0.28, 0.0, np.clip((mt_clean - 0.28) / 0.42, 0.0, 0.88))

    # Calibrate roughness: woven sailcloth & hemp rope strictly matte [0.72..0.92], metal bands [0.30..0.48]
    t = np.clip((rg_raw - 0.10) / 0.35, 0.0, 1.0)
    rg_cloth = 0.72 + t * 0.20
    rg_metal = 0.30 + t * 0.18
    m_blend = np.clip(mt_clean / 0.50, 0.0, 1.0)
    rg_cal = rg_cloth * (1.0 - m_blend) + rg_metal * m_blend

    orm = np.stack(
        [
            (ao_f * 255.0).round().astype(np.uint8),
            (rg_cal * 255.0).round().astype(np.uint8),
            (mt_clean * 255.0).round().astype(np.uint8),
        ],
        axis=-1,
    )
    bc_im.save(ENV_BC, "PNG")
    nx_im.save(ENV_NX, "PNG")
    Image.fromarray(orm, "RGB").save(ENV_ORM, "PNG")
    print(
        f"[PBR] Envelope ORM calibrated: cloth_rough={rg_cal[mt_clean < 0.1].mean():.3f}, "
        f"metal_frac={(mt_clean >= 0.25).mean()*100:.1f}%, AO={ao_f.mean():.3f}"
    )


def _ensure_dirigible_shared_mats() -> dict[str, bpy.types.Material]:
    mats = dict(mp.ensure_t0_materials())
    # Warm matte sailcloth canvas (M_FF_LimePlaster)
    lp_bc = ARCH_TEX_DIR / "T_FF_LimePlaster_BaseColor.png"
    lp_nx = ARCH_TEX_DIR / "T_FF_LimePlaster_NormalDX.png"
    lp_orm = ARCH_TEX_DIR / "T_FF_LimePlaster_ORM.png"
    if lp_bc.exists() and lp_nx.exists() and lp_orm.exists():
        mats["M_FF_LimePlaster"] = toolkit._build_pbr_material_from_paths("M_FF_LimePlaster", lp_bc, lp_nx, lp_orm)
    else:
        m = bpy.data.materials.new("M_FF_LimePlaster")
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.76, 0.70, 0.58, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.85
        mats["M_FF_LimePlaster"] = m

    # Crystal-clear single-walled lantern & porthole glass (M_FF_ClearCisternGlass)
    mg = bpy.data.materials.get("M_FF_ClearCisternGlass")
    if mg is None:
        mg = bpy.data.materials.new("M_FF_ClearCisternGlass")
        mg.use_nodes = True
        bsdf = mg.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.88, 0.94, 0.96, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.08
            if "Alpha" in bsdf.inputs:
                bsdf.inputs["Alpha"].default_value = 0.28
    mats["M_FF_ClearCisternGlass"] = mg

    # Matte black interior void (M_FF_PortVoid)
    mv = bpy.data.materials.get("M_FF_PortVoid")
    if mv is None:
        mv = bpy.data.materials.new("M_FF_PortVoid")
        mv.use_nodes = True
        bsdf = mv.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.012, 0.012, 0.014, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.95
    mats["M_FF_PortVoid"] = mv
    return mats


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


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.012,
    smooth: bool = True,
    segs: int = 1,
) -> bpy.types.Object:
    return mp.create_part(name, bm, mat, col, bevel_width=bevel, smooth=smooth, bevel_segments=segs)


def _export_modular_mesh(
    mesh_name: str,
    objs: list[bpy.types.Object],
    ucx_boxes: list[tuple[str, tuple[float, float, float], tuple[float, float, float]]],
    export_col: bpy.types.Collection,
    mat_ucx: bpy.types.Material,
    blend_out: Path,
    fbx_out: Path,
    preserve_first_uv: bool = False,
) -> Path:
    for idx, o in enumerate(objs):
        _keep_only_uvmap(o.data)
        if not (preserve_first_uv and idx == 0):
            mp.apply_box_uv(o.data, texels_per_meter=0.52)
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

    for uname, ucenter, usize in ucx_boxes:
        u_obj = mp.create_part(uname, mp.bm_box(ucenter, usize), mat_ucx, export_col, bevel_width=0.0, smooth=False)
        u_obj.display_type = "WIRE"

    tri_count = sum(max(1, len(p.vertices) - 2) for p in main.data.polygons)
    blend_out.parent.mkdir(parents=True, exist_ok=True)
    fbx_out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_out))

    rc = toolkit.cmd_validate_export(blend_out, fbx_out)
    if rc != 0:
        raise RuntimeError(f"validate-export failed for {mesh_name} (rc={rc})")
    print(f"[EXPORT] {mesh_name}: {tri_count:,} tris -> {fbx_out}")
    return blend_out


# ---------------------------------------------------------------------------
# PART 1: SM_FF_KeepDirigible (Dedicated 2K Envelope + Crisp Tail Fins + Struts + Coal Burner)
# ---------------------------------------------------------------------------

def _add_cruciform_tail_fins(
    parts: list[bpy.types.Object],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Build 4 razor-sharp oak-framed taut parchment-canvas cruciform tail stabilizer fins."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    canvas = mats["M_FF_LimePlaster"]

    # Build one fin profile in local XZ (X in [-6.55 .. -3.95], radial R in [0.75 .. 2.72]), then rotate 4x around X axis
    fin_angles = [("Dorsal", 0.0), ("Port", 90.0), ("Ventral", 180.0), ("Stbd", 270.0)]
    for label, deg in fin_angles:
        rot_m = Matrix.Translation((0.0, 0.0, ENV_CENTER_Z)) @ Matrix.Rotation(math.radians(deg), 4, "X")

        def _tx(bm: bmesh.types.BMesh) -> bmesh.types.BMesh:
            bmesh.ops.transform(bm, matrix=rot_m, verts=bm.verts)
            return bm

        # Swept trapezoidal taut sailcloth fin panel (strictly recessed inside oak spar frame!)
        bm_c = bmesh.new()
        t = 0.032
        pts_2d = [(-4.15, 0.78), (-5.35, 2.55), (-6.38, 2.48), (-6.38, 0.42)]
        front_v = [bm_c.verts.new((px, +t, pz)) for px, pz in pts_2d]
        back_v = [bm_c.verts.new((px, -t, pz)) for px, pz in pts_2d]
        bm_c.faces.new(front_v)
        bm_c.faces.new(list(reversed(back_v)))
        for k in range(4):
            kn = (k + 1) % 4
            bm_c.faces.new((front_v[k], back_v[k], back_v[kn], front_v[kn]))
        bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
        parts.append(_p(f"FinCanvas_{label}", _tx(bm_c), canvas, col, bevel=0.004, smooth=False))

        # Crisp beveled oak perimeter spars (leading angled spar, outer tip spar, trailing post, 2 mid battens)
        parts.append(_p(f"FinLeadSpar_{label}", _tx(mp.bm_beam((-4.08, 0.0, 0.70), (-5.35, 0.0, 2.60), 0.11, 0.13)), oak, col, 0.012))
        parts.append(_p(f"FinTipSpar_{label}", _tx(mp.bm_beam((-5.32, 0.0, 2.58), (-6.44, 0.0, 2.50), 0.10, 0.11)), oak, col, 0.01))
        parts.append(_p(f"FinTrailSpar_{label}", _tx(mp.bm_beam((-6.40, 0.0, 0.36), (-6.40, 0.0, 2.54), 0.11, 0.12)), oak, col, 0.012))
        # Mid structural batten ribs (proud of canvas by 2.5cm -> zero Z-fighting!)
        parts.append(_p(f"FinBatten1_{label}", _tx(mp.bm_beam((-4.85, 0.0, 1.56), (-6.40, 0.0, 1.56), 0.09, 0.09)), oak, col, 0.008))
        parts.append(_p(f"FinBatten2_{label}", _tx(mp.bm_beam((-5.68, 0.0, 0.56), (-5.68, 0.0, 2.52), 0.085, 0.09)), oak, col, 0.008))

        # Wrought-iron corner gusset straps & brass rivets
        for jname, jpos in (("TipF", (-5.35, 0.0, 2.56)), ("TipR", (-6.40, 0.0, 2.50)), ("MidR", (-6.40, 0.0, 1.56)), ("RootR", (-6.40, 0.0, 0.50))):
            parts.append(_p(f"FinIron_{label}_{jname}", _tx(mp.bm_box(jpos, (0.18, 0.14, 0.16))), iron, col, 0.006))

    # Stern brass tailcone finial boss capping rear envelope apex cleanly
    parts.append(_p("EnvelopeSternCap", mp.bm_cylinder((-6.60, 0.0, ENV_CENTER_Z), 0.42, 0.56, 24, "X", radius2=0.06), copper, col, 0.012))
    parts.append(_p("EnvelopeSternRing", mp.bm_cylinder((-6.34, 0.0, ENV_CENTER_Z), 0.48, 0.14, 24, "X"), iron, col, 0.008))

    # Crisp Riveted Burnished Brass & Wrought-Iron Nose Cap Cone at forward apex (+X) matching concept art!
    parts.append(_p("EnvelopeNoseBaseRing", mp.bm_cylinder((+5.96, 0.0, ENV_CENTER_Z), 1.24, 0.16, 28, "X"), iron, col, 0.01))
    parts.append(_p("EnvelopeNoseDome", mp.bm_cylinder((+6.32, 0.0, ENV_CENTER_Z), 1.20, 0.56, 28, "X", radius2=0.66), iron, col, 0.015))
    parts.append(_p("EnvelopeNoseBrassMid", mp.bm_cylinder((+6.66, 0.0, ENV_CENTER_Z), 0.68, 0.24, 24, "X", radius2=0.40), copper, col, 0.012))
    parts.append(_p("EnvelopeNoseBrassTip", mp.bm_cylinder((+6.92, 0.0, ENV_CENTER_Z), 0.40, 0.34, 24, "X", radius2=0.05), copper, col, 0.01))
    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        p0 = (5.98, 1.20 * math.cos(th), ENV_CENTER_Z + 1.20 * math.sin(th))
        p1 = (6.68, 0.58 * math.cos(th), ENV_CENTER_Z + 0.58 * math.sin(th))
        parts.append(_p(f"EnvelopeNoseRib_{k}", mp.bm_beam(p0, p1, 0.075, 0.065), copper, col, 0.006))


def _add_suspension_struts_and_burner(
    parts: list[bpy.types.Object],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Build 4 heavy oak A-frame struts, diagonal rigging cables, and a crisp 12-bar iron coal-burner furnace cage."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    ember = mats["M_FF_EmberGlow"]

    # 1. Four Heavy Oak A-Frame Struts linking Gondola gunwales up to Envelope meridian bands
    strut_specs = [
        ("ForePort", (+1.58, +1.14, 1.62), (+1.78, +1.86, 4.78)),
        ("ForeStbd", (+1.58, -1.14, 1.62), (+1.78, -1.86, 4.78)),
        ("AftPort",  (-1.62, +1.14, 1.62), (-1.82, +1.86, 4.78)),
        ("AftStbd",  (-1.62, -1.14, 1.62), (-1.82, -1.86, 4.78)),
    ]
    for sname, p0, p1 in strut_specs:
        parts.append(_p(f"SuspStrut_{sname}", mp.bm_beam(p0, p1, 0.17, 0.17), oak, col, 0.015))
        # Wrought-iron top & bottom bolted mounting collars
        for t_col, clbl in ((0.06, "Bot"), (0.52, "Mid"), (0.93, "Top")):
            cp = tuple(p0[k] + (p1[k] - p0[k]) * t_col for k in range(3))
            parts.append(_p(f"SuspCollar_{sname}_{clbl}", mp.bm_box(cp, (0.24, 0.24, 0.22)), iron, col, 0.008))

    # Transverse arched timber cross-beams tying Port & Starboard struts at Z=3.48m + knee braces
    for sx_lbl, bx in (("Fore", +1.70), ("Aft", -1.74)):
        parts.append(_p(f"SuspCrossBeam_{sx_lbl}", mp.bm_beam((bx, -1.60, 3.48), (bx, +1.60, 3.48), 0.15, 0.18), oak, col, 0.012))
        for sy in (-1.0, 1.0):
            parts.append(_p(f"SuspKnee_{sx_lbl}_{sy:.0f}", mp.bm_beam((bx, sy * 1.48, 3.05), (bx, sy * 0.95, 3.48), 0.12, 0.12), oak, col, 0.01))
    # Longitudinal upper tie-beams flanking the burner bay
    for sy in (-1.0, 1.0):
        parts.append(_p(f"SuspLongTie_{sy:.0f}", mp.bm_beam((-1.74, sy * 1.56, 3.48), (+1.70, sy * 1.56, 3.48), 0.13, 0.15), oak, col, 0.01))

    # 2. Taut Diagonal Rigging Cables anchored strictly inside the curved Envelope meridian belly (zero poking tips!)
    cable_specs = [
        ("BowPortOut",  (+3.55, +0.46, 1.98), (+3.85, +0.92, 4.92)),
        ("BowStbdOut",  (+3.55, -0.46, 1.98), (+3.85, -0.92, 4.92)),
        ("BowPortIn",   (+2.65, +0.88, 1.92), (+3.15, +1.36, 4.68)),
        ("BowStbdIn",   (+2.65, -0.88, 1.92), (+3.15, -1.36, 4.68)),
        ("SternPortOut",(-3.45, +0.52, 2.08), (-3.80, +0.86, 4.98)),
        ("SternStbdOut",(-3.45, -0.52, 2.08), (-3.80, -0.86, 4.98)),
        ("SternPortIn", (-2.55, +0.92, 2.02), (-3.05, +1.34, 4.74)),
        ("SternStbdIn", (-2.55, -0.92, 2.02), (-3.05, -1.34, 4.74)),
    ]
    for cname, c0, c1 in cable_specs:
        parts.append(_p(f"RigCable_{cname}", mp.bm_beam(c0, c1, 0.042, 0.042), oak, col, 0.004))
        parts.append(_p(f"RigCleat_{cname}", mp.bm_box(c1, (0.14, 0.14, 0.14)), iron, col, 0.006))

    # 3. Crisp Forged-Iron Coal-Burner Furnace Cage centered at BURNER_LOC (0.00, 0.00, 3.02)
    bx, by = BURNER_LOC.x, BURNER_LOC.y
    # Heavy riveted wrought-iron lower ash firebowl (Z in [2.42 .. 2.74])
    parts.append(_p("BurnerAshBowl", mp.bm_cylinder((bx, by, 2.58), 0.44, 0.32, 24, "Z", radius2=0.34), iron, col, 0.015))
    parts.append(_p("BurnerLowerRim", mp.bm_tube_ring((bx, by, 2.74), 0.49, 0.39, 0.09, 24, "Z"), iron, col, 0.008))
    parts.append(_p("BurnerMidRim", mp.bm_tube_ring((bx, by, 3.06), 0.48, 0.41, 0.07, 24, "Z"), copper, col, 0.006))
    parts.append(_p("BurnerUpperRim", mp.bm_tube_ring((bx, by, 3.36), 0.50, 0.40, 0.09, 24, "Z"), iron, col, 0.008))
    # 12 crisp vertical wrought-iron cage bars
    for k in range(12):
        th = 2.0 * math.pi * k / 12.0
        px = bx + 0.44 * math.cos(th)
        py = by + 0.44 * math.sin(th)
        parts.append(_p(f"BurnerCageBar_{k}", mp.bm_cylinder((px, py, 3.05), 0.024, 0.66, 8, "Z"), iron, col, 0.0))
    # Flared burnished brass heat-collector throat hood rising cleanly into Envelope belly (Z=3.36..3.76)
    parts.append(_p("BurnerBrassHood", mp.bm_cylinder((bx, by, 3.56), 0.56, 0.40, 24, "Z", radius2=0.46), copper, col, 0.012))
    # Glowing Ember Coal Mound strictly tucked INSIDE the iron cage (r=0.30m < 0.41m inner cage!)
    parts.append(_p("BurnerCoalBed", mp.bm_cylinder((bx, by, 2.83), 0.30, 0.22, 18, "Z", radius2=0.22), ember, col, 0.015))
    # 4 crisp wrought-iron suspension arms linking burner collar to the 4 A-frame struts
    for aname, target in (("FP", (+1.68, +1.54, 3.45)), ("FS", (+1.68, -1.54, 3.45)), ("AP", (-1.72, +1.54, 3.45)), ("AS", (-1.72, -1.54, 3.45))):
        ax = 0.42 if target[0] > 0 else -0.42
        ay = 0.26 if target[1] > 0 else -0.26
        parts.append(_p(f"BurnerArm_{aname}", mp.bm_beam((bx + ax, by + ay, 2.74), target, 0.085, 0.10), iron, col, 0.008))


def build_envelope_mesh(mats: dict[str, bpy.types.Material]) -> Path:
    """Build SM_FF_KeepDirigible.blend/.fbx: dedicated 2K PBR Envelope + crisp Tail Fins + Struts + Burner Cage."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.import_scene.gltf(filepath=str(ENV_GLB))
    raw_meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not raw_meshes:
        raise RuntimeError(f"No mesh imported from {ENV_GLB}")
    env = raw_meshes[0]
    toolkit._link_exclusively(env, export_col)
    for extra in list(bpy.context.scene.objects):
        if extra != env and extra.type in ("MESH", "EMPTY"):
            bpy.data.objects.remove(extra, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    env.select_set(True)
    bpy.context.view_layer.objects.active = env
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Detect longest horizontal axis & nose orientation automatically:
    pts = [v.co for v in env.data.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    sz = [mx[i] - mn[i] for i in range(3)]
    if sz[1] > sz[0]:
        env.matrix_world = Matrix.Rotation(math.pi * 0.5, 4, "Z") @ env.matrix_world
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        pts = [v.co for v in env.data.vertices]
        mn = [min(p[i] for p in pts) for i in range(3)]
        mx = [max(p[i] for p in pts) for i in range(3)]

    # Verify fuller forward half sits on +X (teardrop profile: peak radius at +X > 0); flip 180 if reversed
    pos_x_r = [math.hypot(p.y, p.z) for p in pts if (mn[0] + 0.60 * (mx[0] - mn[0])) <= p.x <= (mn[0] + 0.80 * (mx[0] - mn[0]))]
    neg_x_r = [math.hypot(p.y, p.z) for p in pts if (mn[0] + 0.20 * (mx[0] - mn[0])) <= p.x <= (mn[0] + 0.40 * (mx[0] - mn[0]))]
    if neg_x_r and pos_x_r and (sum(neg_x_r) / len(neg_x_r)) > (sum(pos_x_r) / len(pos_x_r)):
        env.matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ env.matrix_world
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        pts = [v.co for v in env.data.vertices]
        mn = [min(p[i] for p in pts) for i in range(3)]
        mx = [max(p[i] for p in pts) for i in range(3)]

    # Uniform scale to exact 13.60m envelope length & position centered at (0, 0, ENV_CENTER_Z)
    scale = ENV_LENGTH_M / max(mx[0] - mn[0], 1e-4)
    env.matrix_world = Matrix.Scale(scale, 4) @ env.matrix_world
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    pts = [v.co for v in env.data.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    env.location = Vector((
        -(mn[0] + mx[0]) * 0.5,
        -(mn[1] + mx[1]) * 0.5,
        ENV_CENTER_Z - (mn[2] + mx[2]) * 0.5,
    ))
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Assign calibrated 2K PBR Envelope material
    mat_env = toolkit._build_pbr_material_from_paths("M_FF_Dirigible_Envelope", ENV_BC, ENV_NX, ENV_ORM)
    env.data.materials.clear()
    env.data.materials.append(mat_env)
    _keep_only_uvmap(env.data)

    # Re-create shared mats in this blend context
    local_mats = _ensure_dirigible_shared_mats()
    parts: list[bpy.types.Object] = [env]
    _add_cruciform_tail_fins(parts, local_mats, export_col)
    _add_suspension_struts_and_burner(parts, local_mats, export_col)

    ucx_boxes = [
        ("UCX_SM_FF_KeepDirigible_Envelope", (0.0, 0.0, ENV_CENTER_Z), (13.0, 4.4, 4.4)),
    ]
    return _export_modular_mesh(
        mesh_name="SM_FF_KeepDirigible",
        objs=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=local_mats["M_FF_WroughtIron"],
        blend_out=BLEND_DIR / "SM_FF_KeepDirigible.blend",
        fbx_out=EXPORT_DIR / "SM_FF_KeepDirigible.fbx",
        preserve_first_uv=True,
    )


# ---------------------------------------------------------------------------
# PART 2: SM_FF_KeepDirigible_Gondola (Precision AAA Shipwright Gondola & Machined Nacelles)
# ---------------------------------------------------------------------------

def _hull_half_width(x: float) -> float:
    """Smooth ship hull half-beam Y(x) for X in [-3.75 .. +4.05]."""
    u = (x + 3.75) / 7.80
    u = max(0.0, min(1.0, u))
    if u < 0.25:
        t = u / 0.25
        return 0.42 + 0.80 * math.sin(t * math.pi * 0.5)
    if u <= 0.72:
        return 1.22
    t = (u - 0.72) / 0.28
    return 1.22 * math.cos(t * math.pi * 0.5) ** 0.85 + 0.06


def _hull_gunwale_z(x: float) -> float:
    """Graceful sweeping ship sheer line: midship waist dip (1.72m), raised fore (2.06m) & stern poop (2.22m)."""
    if x < -1.85:
        t = min(1.0, (-1.85 - x) / 1.90)
        return 1.72 + 0.48 * (0.5 - 0.5 * math.cos(math.pi * t))
    if x > 1.75:
        t = min(1.0, (x - 1.75) / 2.30)
        return 1.72 + 0.34 * (0.5 - 0.5 * math.cos(math.pi * t))
    return 1.72


def _hull_keel_z(x: float) -> float:
    """Curved wooden keel bottom line Z(x) rising gracefully toward pointed bow stem & stern transom."""
    if x < -2.20:
        t = min(1.0, (-2.20 - x) / 1.55)
        return 0.46 + 0.62 * (t ** 1.8)
    if x > 1.85:
        t = min(1.0, (x - 1.85) / 2.20)
        return 0.46 + 1.25 * (t ** 1.9)
    return 0.46


def _build_curved_boat_hull(
    parts: list[bpy.types.Object],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Build thick-walled lofted oak clinker boat hull with iron keel band, gunwale rub-rail, ribs & portholes."""
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    glass = mats["M_FF_ClearCisternGlass"]
    void = mats["M_FF_PortVoid"]

    # 1. Thick-Walled Hollow Ship Hull Loft (17 longitudinal stations x 9 cross-section profile stations)
    xs = [-3.65, -3.30, -2.85, -2.35, -1.85, -1.30, -0.65, 0.0, 0.65, 1.30, 1.80, 2.35, 2.90, 3.40, 3.80, 4.02]
    wall_t = 0.13

    def _section_pts(x: float, inner: bool = False) -> list[tuple[float, float, float]]:
        hw = max(0.08, _hull_half_width(x) - (wall_t if inner else 0.0))
        gz = _hull_gunwale_z(x)
        kz = _hull_keel_z(x) + (0.14 if inner else 0.0)
        h = max(0.22, gz - kz)
        # Cross section from Port gunwale -> Port bilge -> Keel -> Stbd bilge -> Stbd gunwale
        profile = [
            (+1.00, 1.00),
            (+0.98, 0.72),
            (+0.86, 0.40),
            (+0.56, 0.14),
            ( 0.00, 0.00),
            (-0.56, 0.14),
            (-0.86, 0.40),
            (-0.98, 0.72),
            (-1.00, 1.00),
        ]
        return [(x, hw * fy, kz + h * fz) for fy, fz in profile]

    bm = bmesh.new()
    outer_rings = []
    inner_rings = []
    for x in xs:
        outer_rings.append([bm.verts.new(pt) for pt in _section_pts(x, inner=False)])
        inner_rings.append([bm.verts.new(pt) for pt in _section_pts(x, inner=True)])

    n_st = len(xs)
    n_p = len(outer_rings[0])
    # Outer hull skin
    for i in range(n_st - 1):
        for j in range(n_p - 1):
            bm.faces.new((outer_rings[i][j], outer_rings[i + 1][j], outer_rings[i + 1][j + 1], outer_rings[i][j + 1]))
    # Inner hull skin (reversed winding)
    for i in range(n_st - 1):
        for j in range(n_p - 1):
            bm.faces.new((inner_rings[i][j + 1], inner_rings[i + 1][j + 1], inner_rings[i + 1][j], inner_rings[i][j]))
    # Top gunwale rim cap (Port j=0 and Stbd j=n_p-1)
    for i in range(n_st - 1):
        bm.faces.new((outer_rings[i][0], inner_rings[i][0], inner_rings[i + 1][0], outer_rings[i + 1][0]))
        bm.faces.new((outer_rings[i + 1][-1], inner_rings[i + 1][-1], inner_rings[i][-1], outer_rings[i][-1]))
    # Close Stern Transom (i=0) & Bow Stem (i=-1) rim strips cleanly
    for j in range(n_p - 1):
        bm.faces.new((outer_rings[0][j + 1], inner_rings[0][j + 1], inner_rings[0][j], outer_rings[0][j]))
        bm.faces.new((outer_rings[-1][j], inner_rings[-1][j], inner_rings[-1][j + 1], outer_rings[-1][j + 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts.append(_p("GondolaBoatHull", bm, planks, col, bevel=0.0, smooth=True))

    # Solid Sealed Oak Stern Transom Wall (triangulated quad strips matching exact hull profile at X=-3.65, zero open n-gon!)
    bm_tr = bmesh.new()
    tr_x_out, tr_x_in = -3.66, -3.52
    hw0 = _hull_half_width(-3.65)
    gz0 = _hull_gunwale_z(-3.65)
    kz0 = _hull_keel_z(-3.65)
    h0 = gz0 - kz0
    # 4 vertical slices from keel (fz=0) to gunwale (fz=1)
    tr_levels = [
        (0.00, 0.08),
        (0.14, 0.56),
        (0.40, 0.86),
        (0.72, 0.98),
        (1.00, 1.00),
    ]
    out_l, out_r, in_l, in_r = [], [], [], []
    for fz, fy in tr_levels:
        z_v = kz0 + h0 * fz
        y_v = hw0 * fy
        out_l.append(bm_tr.verts.new((tr_x_out, +y_v, z_v)))
        out_r.append(bm_tr.verts.new((tr_x_out, -y_v, z_v)))
        in_l.append(bm_tr.verts.new((tr_x_in, +y_v, z_v)))
        in_r.append(bm_tr.verts.new((tr_x_in, -y_v, z_v)))
    for k in range(len(tr_levels) - 1):
        # Outer aft face (-X normal)
        bm_tr.faces.new((out_l[k], out_r[k], out_r[k + 1], out_l[k + 1]))
        # Inner forward face (+X normal)
        bm_tr.faces.new((in_r[k], in_l[k], in_l[k + 1], in_r[k + 1]))
        # Port & Starboard side edges
        bm_tr.faces.new((out_l[k], out_l[k + 1], in_l[k + 1], in_l[k]))
        bm_tr.faces.new((out_r[k + 1], out_r[k], in_r[k], in_r[k + 1]))
    # Top transom cap & bottom keel edge
    bm_tr.faces.new((out_l[-1], out_r[-1], in_r[-1], in_l[-1]))
    bm_tr.faces.new((out_r[0], out_l[0], in_l[0], in_r[0]))
    bmesh.ops.recalc_face_normals(bm_tr, faces=bm_tr.faces)
    parts.append(_p("SternTransomWall", bm_tr, planks, col, bevel=0.008, smooth=False))
    # Proud Oak Transom Cap Timber, Iron Corner Strakes & Carved Brass Guild Stern Medallion
    parts.append(_p("SternTransomCapBeam", mp.bm_box((-3.59, 0.0, gz0 + 0.04), (0.20, hw0 * 2.04, 0.12)), oak, col, 0.01))
    parts.append(_p("SternTransomIronBand", mp.bm_box((-3.67, 0.0, kz0 + h0 * 0.56), (0.06, hw0 * 1.88, 0.10)), iron, col, 0.006))
    parts.append(_p("SternGuildCrest", mp.bm_cylinder((-3.68, 0.0, kz0 + h0 * 0.78), 0.18, 0.05, 16, "X"), copper, col, 0.008))

    # 2. Heavy Wrought-Iron Gunwale Cap Rail, Proud Hull Rub-Strake, & Curved Iron Keel Spine
    for i in range(n_st - 1):
        x0, x1 = xs[i], xs[i + 1]
        for sy in (-1.0, 1.0):
            p0 = (x0, sy * (_hull_half_width(x0) - 0.04), _hull_gunwale_z(x0) + 0.03)
            p1 = (x1, sy * (_hull_half_width(x1) - 0.04), _hull_gunwale_z(x1) + 0.03)
            parts.append(_p(f"GunwaleIron_{i}_{sy:.0f}", mp.bm_beam(p0, p1, 0.16, 0.09), iron, col, 0.008))
            # Lower proud horizontal iron sheer strake
            s0 = (x0, sy * (_hull_half_width(x0) * 0.96 + 0.03), _hull_keel_z(x0) + (_hull_gunwale_z(x0) - _hull_keel_z(x0)) * 0.62)
            s1 = (x1, sy * (_hull_half_width(x1) * 0.96 + 0.03), _hull_keel_z(x1) + (_hull_gunwale_z(x1) - _hull_keel_z(x1)) * 0.62)
            parts.append(_p(f"HullStrake_{i}_{sy:.0f}", mp.bm_beam(s0, s1, 0.07, 0.10), iron, col, 0.006))
        # Iron keel spine
        k0 = (x0, 0.0, _hull_keel_z(x0) - 0.02)
        k1 = (x1, 0.0, _hull_keel_z(x1) - 0.02)
        parts.append(_p(f"KeelSpine_{i}", mp.bm_beam(k0, k1, 0.14, 0.14), iron, col, 0.008))

    # 3. Four Vertical Proud Riveted Wrought-Iron Structural Hull Ribs (strictly proud of hull!)
    for rx in (-2.50, -1.62, +1.58, +2.55):
        hw = _hull_half_width(rx)
        gz = _hull_gunwale_z(rx)
        kz = _hull_keel_z(rx)
        h = gz - kz
        for sy in (-1.0, 1.0):
            pts_r = [
                (rx, sy * (hw * 0.08), kz),
                (rx, sy * (hw * 0.58 + 0.04), kz + h * 0.15),
                (rx, sy * (hw * 0.90 + 0.04), kz + h * 0.42),
                (rx, sy * (hw * 1.00 + 0.04), kz + h * 0.72),
                (rx, sy * (hw * 1.02 + 0.03), gz + 0.02),
            ]
            for k in range(len(pts_r) - 1):
                parts.append(_p(f"HullRib_{rx:.1f}_{sy:.0f}_{k}", mp.bm_beam(pts_r[k], pts_r[k + 1], 0.10, 0.07), iron, col, 0.006))

    # 4. Carved Oak Bow Scroll Figurehead Platform (+X prow) & Stern Wooden Rudder Fin (-X)
    parts.append(_p("BowProwPlatform", mp.bm_box((+4.02, 0.0, 2.08), (0.62, 0.52, 0.12)), oak, col, 0.012))
    parts.append(_p("BowProwKnee", mp.bm_beam((+3.65, 0.0, 1.56), (+4.20, 0.0, 2.04), 0.18, 0.22), oak, col, 0.012))
    parts.append(_p("BowProwIronCap", mp.bm_box((+4.32, 0.0, 2.08), (0.08, 0.54, 0.14)), iron, col, 0.006))
    # Stern rudder blade & iron pintle straps
    parts.append(_p("SternRudderBlade", mp.bm_box((-3.86, 0.0, 0.88), (0.52, 0.11, 0.92)), oak, col, 0.01))
    for rz in (0.64, 1.12):
        parts.append(_p(f"RudderStrap_{rz:.2f}", mp.bm_box((-3.72, 0.0, rz), (0.48, 0.15, 0.09)), iron, col, 0.006))

    # 5. Six Recessed Round Brass Portholes (3 Port, 3 Starboard)
    for px in (-2.05, 0.0, +2.05):
        hw = _hull_half_width(px)
        pz = 1.24 if abs(px) < 1.0 else 1.38
        for sy in (-1.0, 1.0):
            py = sy * (hw * 0.96 + 0.02)
            parts.append(_p(f"PortholeRim_{px:.1f}_{sy:.0f}", mp.bm_tube_ring((px, py, pz), 0.19, 0.13, 0.08, 16, "Y"), copper, col, 0.008))
            parts.append(_p(f"PortholeVoid_{px:.1f}_{sy:.0f}", mp.bm_cylinder((px, py - sy * 0.02, pz), 0.13, 0.03, 16, "Y"), void, col, 0.0, False))
            parts.append(_p(f"PortholeGlass_{px:.1f}_{sy:.0f}", mp.bm_cylinder((px, py + sy * 0.01, pz), 0.13, 0.012, 16, "Y"), glass, col, 0.0, True))


def _build_deck_helm_railings_and_lanterns(
    parts: list[bpy.types.Object],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Build crisp walkable planked decks, stairs, cabin door, 8-spoke Helm Wheel, railings & clear-glass lanterns."""
    oak = mats["M_FF_WarmOak"]
    planks = mats["M_FF_TimberPlanks"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    glass = mats["M_FF_ClearCisternGlass"]
    ember = mats["M_FF_EmberGlow"]
    void = mats["M_FF_PortVoid"]

    # 1. Open Planked Midship Deck (Z = 1.06m), Tapered Fore Helm Deck (Z = 1.48m), Tapered Aft Poop Deck (Z = 1.72m)
    def _tapered_deck_slab(x_stations: list[float], z_top: float, thickness: float = 0.12, inset: float = 0.15) -> bmesh.types.BMesh:
        bm_d = bmesh.new()
        top_p, top_s, bot_p, bot_s = [], [], [], []
        for x in x_stations:
            hw = max(0.10, _hull_half_width(x) * 0.90 - inset)
            top_p.append(bm_d.verts.new((x, +hw, z_top)))
            top_s.append(bm_d.verts.new((x, -hw, z_top)))
            bot_p.append(bm_d.verts.new((x, +hw, z_top - thickness)))
            bot_s.append(bm_d.verts.new((x, -hw, z_top - thickness)))
        for k in range(len(x_stations) - 1):
            bm_d.faces.new((top_p[k], top_p[k + 1], top_s[k + 1], top_s[k]))
            bm_d.faces.new((bot_s[k], bot_s[k + 1], bot_p[k + 1], bot_p[k]))
            bm_d.faces.new((top_p[k], bot_p[k], bot_p[k + 1], top_p[k + 1]))
            bm_d.faces.new((top_s[k + 1], bot_s[k + 1], bot_s[k], top_s[k]))
        bm_d.faces.new((top_p[0], top_s[0], bot_s[0], bot_p[0]))
        bm_d.faces.new((top_s[-1], top_p[-1], bot_p[-1], bot_s[-1]))
        bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
        return bm_d

    parts.append(_p("DeckMidship", _tapered_deck_slab([-1.85, -0.90, 0.0, +0.90, +1.85], 1.06, 0.12, 0.16), planks, col, 0.008))
    parts.append(_p("DeckFore", _tapered_deck_slab([+1.82, +2.35, +2.90, +3.40, +3.72], 1.48, 0.12, 0.14), planks, col, 0.008))
    parts.append(_p("DeckForeBulkhead", mp.bm_box((+1.82, 0.0, 1.24), (0.12, 1.94, 0.44)), oak, col, 0.01))
    # 2 oak steps up to fore helm deck
    parts.append(_p("ForeStep1", mp.bm_box((+1.66, 0.0, 1.15), (0.28, 0.90, 0.16)), oak, col, 0.008))
    parts.append(_p("ForeStep2", mp.bm_box((+1.78, 0.0, 1.30), (0.26, 0.90, 0.16)), oak, col, 0.008))

    # Aft Poop Deck + Bulkhead Wall + Recessed Arched Oak Cabin Door + Twin Flanking Companionway Staircases
    parts.append(_p("DeckAft", _tapered_deck_slab([-3.55, -3.15, -2.65, -2.20, -1.86], 1.72, 0.12, 0.14), planks, col, 0.008))
    parts.append(_p("DeckAftBulkhead", mp.bm_box((-1.88, 0.0, 1.36), (0.14, 2.04, 0.68)), oak, col, 0.01))
    # Centered Arched Cabin Door on Aft Bulkhead (facing +X into midship well)
    parts.append(_p("CabinDoorFrame", mp.bm_box((-1.80, 0.0, 1.34), (0.08, 0.66, 0.58)), oak, col, 0.008))
    parts.append(_p("CabinDoorLeaf", mp.bm_box((-1.78, 0.0, 1.33), (0.06, 0.54, 0.50)), planks, col, 0.006))
    for hz in (1.20, 1.46):
        parts.append(_p(f"CabinDoorHinge_{hz:.2f}", mp.bm_box((-1.74, -0.14, hz), (0.04, 0.24, 0.05)), iron, col, 0.0))
    parts.append(_p("CabinDoorKnob", mp.bm_cylinder((-1.72, +0.18, 1.34), 0.045, 0.05, 10, "X"), copper, col, 0.006))
    # Twin 4-step Companionway Staircases flanking Cabin Door (Y = +-0.68m)
    for sy in (-1.0, 1.0):
        for st in range(4):
            sx = -1.36 - st * 0.15
            sz = 1.14 + st * 0.15
            parts.append(_p(f"AftStair_{sy:.0f}_{st}", mp.bm_box((sx, sy * 0.68, sz), (0.18, 0.44, 0.06)), oak, col, 0.006))
        parts.append(_p(f"AftStairStringer_{sy:.0f}", mp.bm_beam((-1.28, sy * 0.44, 1.08), (-1.86, sy * 0.44, 1.68), 0.07, 0.10), oak, col, 0.006))

    # Recessed Wrought-Iron Cargo Winch Hatch Grating dead-center on Midship Deck (X in [-0.55..+0.55])
    parts.append(_p("HatchFrameN", mp.bm_box((0.0, +0.44, 1.09), (1.16, 0.10, 0.08)), iron, col, 0.006))
    parts.append(_p("HatchFrameS", mp.bm_box((0.0, -0.44, 1.09), (1.16, 0.10, 0.08)), iron, col, 0.006))
    parts.append(_p("HatchFrameE", mp.bm_box((+0.54, 0.0, 1.09), (0.10, 0.96, 0.08)), iron, col, 0.006))
    parts.append(_p("HatchFrameW", mp.bm_box((-0.54, 0.0, 1.09), (0.10, 0.96, 0.08)), iron, col, 0.006))
    parts.append(_p("HatchVoidBack", mp.bm_box((0.0, 0.0, 1.065), (1.00, 0.80, 0.02)), void, col, 0.0, False))
    for k in range(5):
        gx = -0.38 + k * 0.19
        parts.append(_p(f"HatchBarX_{k}", mp.bm_box((gx, 0.0, 1.10), (0.04, 0.82, 0.04)), iron, col, 0.0))
    for k in range(4):
        gy = -0.27 + k * 0.18
        parts.append(_p(f"HatchBarY_{k}", mp.bm_box((0.0, gy, 1.10), (1.02, 0.04, 0.04)), iron, col, 0.0))

    # 2. Razor-Sharp Turned-Oak 8-Spoke Ship's Helm Wheel + Compass Binnacle (Fore Deck at X=+2.42, Z=1.48)
    hx, hz_base = +2.42, 1.48
    wheel_z = hz_base + 0.72
    parts.append(_p("HelmPedestal", mp.bm_frustum(hz_base, hz_base + 0.78, 0.20, 0.24, 0.13, 0.16, cx=hx + 0.14, cy=0.0), oak, col, 0.01))
    parts.append(_p("HelmBinnacleBowl", mp.bm_cylinder((hx + 0.14, 0.0, hz_base + 0.86), 0.14, 0.16, 16, "Z", radius2=0.11), copper, col, 0.01))
    parts.append(_p("HelmBinnacleCap", mp.bm_cylinder((hx + 0.14, 0.0, hz_base + 0.96), 0.12, 0.08, 16, "Z", radius2=0.05), copper, col, 0.008))
    parts.append(_p("HelmAxleShaft", mp.bm_cylinder((hx, 0.0, wheel_z), 0.045, 0.36, 12, "X"), iron, col, 0.006))
    parts.append(_p("HelmBrassHub", mp.bm_cylinder((hx - 0.10, 0.0, wheel_z), 0.10, 0.11, 16, "X"), copper, col, 0.008))
    parts.append(_p("HelmOakRim", mp.bm_tube_ring((hx - 0.10, 0.0, wheel_z), 0.44, 0.37, 0.065, 24, "X"), oak, col, 0.008))
    parts.append(_p("HelmBrassRimRing", mp.bm_tube_ring((hx - 0.10, 0.0, wheel_z), 0.415, 0.395, 0.072, 24, "X"), copper, col, 0.0))
    for k in range(8):
        th = 2.0 * math.pi * k / 8.0
        p0 = (hx - 0.10, 0.07 * math.cos(th), wheel_z + 0.07 * math.sin(th))
        p1 = (hx - 0.10, 0.56 * math.cos(th), wheel_z + 0.56 * math.sin(th))
        parts.append(_p(f"HelmSpoke_{k}", mp.bm_beam(p0, p1, 0.034, 0.034), oak, col, 0.005))
        # Brass tip knob on each wheel handle
        parts.append(_p(f"HelmHandleTip_{k}", mp.bm_cylinder(p1, 0.024, 0.04, 8, "Z"), copper, col, 0.0))

    # 3. Crisp Turned-Timber & Brass Deck Guard Railings around Fore & Aft Decks (zero warped posts!)
    fore_xs = [1.82, 2.22, 2.62, 3.02, 3.42, 3.74]
    for sy in (-1.0, 1.0):
        pts_top = []
        for idx, rx in enumerate(fore_xs):
            ry = sy * max(0.28, _hull_half_width(rx) - 0.12)
            gz = _hull_gunwale_z(rx)
            h_post = 0.50
            parts.append(_p(f"ForePost_{sy:.0f}_{idx}", mp.bm_cylinder((rx, ry, gz + h_post * 0.5), 0.036, h_post, 8, "Z"), oak, col, 0.0))
            pts_top.append((rx, ry, gz + h_post))
        for k in range(len(pts_top) - 1):
            parts.append(_p(f"ForeRailTop_{sy:.0f}_{k}", mp.bm_beam(pts_top[k], pts_top[k + 1], 0.065, 0.055), copper, col, 0.006))
    # Close bow front rail across prow
    p_bow_l = (3.74, +0.28, _hull_gunwale_z(3.74) + 0.50)
    p_bow_r = (3.74, -0.28, _hull_gunwale_z(3.74) + 0.50)
    parts.append(_p("ForeRailBowCap", mp.bm_beam(p_bow_l, p_bow_r, 0.065, 0.055), copper, col, 0.006))

    aft_xs = [-1.88, -2.26, -2.64, -3.02, -3.38, -3.60]
    for sy in (-1.0, 1.0):
        pts_top = []
        for idx, rx in enumerate(aft_xs):
            ry = sy * max(0.40, _hull_half_width(rx) - 0.12)
            gz = _hull_gunwale_z(rx)
            h_post = 0.52
            parts.append(_p(f"AftPost_{sy:.0f}_{idx}", mp.bm_cylinder((rx, ry, gz + h_post * 0.5), 0.038, h_post, 8, "Z"), oak, col, 0.0))
            pts_top.append((rx, ry, gz + h_post))
        for k in range(len(pts_top) - 1):
            parts.append(_p(f"AftRailTop_{sy:.0f}_{k}", mp.bm_beam(pts_top[k], pts_top[k + 1], 0.07, 0.055), oak, col, 0.006))
    # Stern transom rear rail, centered lantern stanchion post & inner poop deck balcony safety rail
    stern_rail_z = _hull_gunwale_z(-3.60) + 0.52
    parts.append(_p("AftRailSternCap", mp.bm_beam((-3.60, -0.44, stern_rail_z), (-3.60, +0.44, stern_rail_z), 0.075, 0.06), oak, col, 0.006))
    # Centered sturdy oak & iron lantern pedestal post rising from sealed SternTransomCapBeam up to Stern Lantern base
    parts.append(_p("SternLanternPost", mp.bm_box((-3.59, 0.0, _hull_gunwale_z(-3.60) + 0.27), (0.14, 0.14, 0.56)), oak, col, 0.008))
    parts.append(_p("SternLanternPlinth", mp.bm_box((-3.59, 0.0, stern_rail_z + 0.04), (0.24, 0.24, 0.08)), iron, col, 0.006))
    for sy in (-1.0, 1.0):
        parts.append(_p(f"AftBalconyRail_{sy:.0f}", mp.bm_beam((-1.88, sy * 0.96, 2.24), (-1.88, sy * 0.44, 2.24), 0.06, 0.055), oak, col, 0.006))
        parts.append(_p(f"AftBalconyPost_{sy:.0f}", mp.bm_cylinder((-1.88, sy * 0.44, 1.98), 0.036, 0.52, 8, "Z"), oak, col, 0.0))

    # 4. Crisp Clear-Glass Bow & Stern Brass Ship Lanterns (Bow grounded on BowProwPlatform; Stern grounded on SternLanternPlinth!)
    for lbl, lx, lz_base in (("Bow", +4.04, 2.14), ("Stern", -3.59, stern_rail_z + 0.07)):
        parts.append(_p(f"LanternBase_{lbl}", mp.bm_cylinder((lx, 0.0, lz_base + 0.07), 0.14, 0.14, 12, "Z", radius2=0.10), copper, col, 0.008))
        # Single-walled crystal-clear glass lantern chimney (recalc_normals=False on create_part per skill!)
        bm_gl = mp.bm_open_cylinder((lx, 0.0, lz_base + 0.34), 0.125, 0.38, 8, "Z")
        parts.append(mp.create_part(f"LanternGlass_{lbl}", bm_gl, glass, col, bevel_width=0.0, smooth=True, recalc_normals=False))
        # Warm glowing amber candle wick strictly inside glass
        parts.append(_p(f"LanternWick_{lbl}", mp.bm_cylinder((lx, 0.0, lz_base + 0.28), 0.048, 0.16, 10, "Z", radius2=0.018), ember, col, 0.006))
        # 4 slender brass corner mullions around glass
        for k in range(4):
            th = math.radians(45.0 + k * 90.0)
            p0 = (lx + 0.115 * math.cos(th), 0.115 * math.sin(th), lz_base + 0.14)
            p1 = (lx + 0.145 * math.cos(th), 0.145 * math.sin(th), lz_base + 0.53)
            parts.append(_p(f"LanternRib_{lbl}_{k}", mp.bm_beam(p0, p1, 0.022, 0.022), copper, col, 0.0))
        # Pagoda brass hood & finial
        parts.append(_p(f"LanternHood_{lbl}", mp.bm_cylinder((lx, 0.0, lz_base + 0.61), 0.20, 0.18, 8, "Z", radius2=0.05), copper, col, 0.008))
        parts.append(_p(f"LanternFinial_{lbl}", mp.bm_cylinder((lx, 0.0, lz_base + 0.74), 0.045, 0.10, 8, "Z", radius2=0.012), iron, col, 0.0))


def _build_machined_nacelles_and_keel_cradle(
    parts: list[bpy.types.Object],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Build twin precision-machined cylindrical brass/oak thruster nacelles + keel cargo cradle & mooring cleats."""
    oak = mats["M_FF_WarmOak"]
    iron = mats["M_FF_WroughtIron"]
    copper = mats["M_FF_Copper"]
    void = mats["M_FF_PortVoid"]

    # 1. Twin Precision Cylindrical Brass & Oak-Stave Thruster Nacelles at exact PROP_{PORT,STBD}_LOC
    for side, loc in (("Port", PROP_PORT_LOC), ("Stbd", PROP_STBD_LOC)):
        sy = 1.0 if loc.y > 0 else -1.0
        ny, nz = loc.y, loc.z

        # Heavy twin forged wrought-iron outrigger struts from Gondola hull out to Nacelle housing
        parts.append(_p(f"NacelleMountPlate_{side}", mp.bm_box((-2.15, sy * 1.18, nz), (0.86, 0.12, 0.58)), iron, col, 0.01))
        for ox, oz_off in ((-1.85, +0.16), (-2.42, +0.16), (-1.85, -0.16), (-2.42, -0.16)):
            parts.append(_p(f"NacelleStrut_{side}_{ox:.2f}_{oz_off:.2f}", mp.bm_beam((ox, sy * 1.16, nz + oz_off), (ox, sy * 1.84, nz + oz_off * 0.65), 0.09, 0.09), iron, col, 0.008))

        # Cylindrical oak-stave nacelle barrel (X in [-2.68 .. -1.62], r=0.45m)
        parts.append(_p(f"NacelleBarrel_{side}", mp.bm_cylinder((-2.15, ny, nz), 0.45, 1.06, 24, "X"), oak, col, 0.012))
        # 3 proud riveted wrought-iron barrel hoops
        for hx in (-2.60, -2.15, -1.70):
            parts.append(_p(f"NacelleHoop_{side}_{hx:.2f}", mp.bm_cylinder((hx, ny, nz), 0.485, 0.09, 24, "X"), iron, col, 0.008))

        # Flared Burnished Brass Front Intake Cowling (X in [-1.62 .. -1.30]) + Dark Throat + 12 Brass Stator Blades!
        parts.append(_p(f"NacelleIntakeLip_{side}", mp.bm_tube_ring((-1.46, ny, nz), 0.49, 0.39, 0.32, 24, "X"), copper, col, 0.012))
        parts.append(_p(f"NacelleIntakeVoid_{side}", mp.bm_cylinder((-1.58, ny, nz), 0.39, 0.06, 20, "X"), void, col, 0.0, False))
        parts.append(_p(f"NacelleIntakeSpinner_{side}", mp.bm_cylinder((-1.42, ny, nz), 0.14, 0.24, 16, "X", radius2=0.03), copper, col, 0.008))
        for k in range(12):
            th = 2.0 * math.pi * k / 12.0
            bm_v = bmesh.new()
            bmesh.ops.create_cube(bm_v, size=1.0)
            bmesh.ops.scale(bm_v, vec=(0.14, 0.025, 0.26), verts=bm_v.verts)
            bmesh.ops.translate(bm_v, vec=(0.0, 0.0, 0.25), verts=bm_v.verts)
            rot_v = Matrix.Translation((-1.48, ny, nz)) @ Euler((th, 0.0, math.radians(28.0)), "XYZ").to_matrix().to_4x4()
            bmesh.ops.transform(bm_v, matrix=rot_v, verts=bm_v.verts)
            parts.append(_p(f"NacelleStator_{side}_{k}", bm_v, copper, col, 0.004))

        # Rear Tapered Brass Gear Cap + Iron Trim Ring + Drive Axle Stub meeting live SM_FF_KeepDirigible_Propeller at X=-3.00
        parts.append(_p(f"NacelleRearCap_{side}", mp.bm_cylinder((-2.80, ny, nz), 0.44, 0.28, 24, "X", radius2=0.28), copper, col, 0.012))
        parts.append(_p(f"NacelleDriveShaft_{side}", mp.bm_cylinder((-2.96, ny, nz), 0.085, 0.24, 12, "X"), iron, col, 0.006))

    # 2. Heavy Oak & Wrought-Iron Keel Cargo Cradle Skids (Z in [0.00 .. 0.56]) + Brass Winch Fairlead
    for sy in (-0.58, +0.58):
        parts.append(_p(f"KeelSkid_{sy:.2f}", mp.bm_box((-0.05, sy, 0.10), (4.40, 0.18, 0.18)), oak, col, 0.012))
    for kx in (-1.95, -0.68, +0.62, +1.88):
        parts.append(_p(f"KeelCrossBearer_{kx:.2f}", mp.bm_box((kx, 0.0, 0.24), (0.18, 1.44, 0.16)), oak, col, 0.01))
        for sy in (-0.58, +0.58):
            parts.append(_p(f"KeelStrut_{kx:.2f}_{sy:.2f}", mp.bm_box((kx, sy, 0.44), (0.16, 0.16, 0.42)), iron, col, 0.008))
            parts.append(_p(f"KeelIronCap_{kx:.2f}_{sy:.2f}", mp.bm_box((kx, sy, 0.10), (0.22, 0.22, 0.20)), iron, col, 0.006))

    # Centered Keel Winch Housing & Brass Fairlead Ring at WINCH_LOC (0.00, 0.00, 0.25)
    parts.append(_p("KeelWinchBox", mp.bm_box((WINCH_LOC.x, WINCH_LOC.y, WINCH_LOC.z + 0.12), (0.56, 0.44, 0.26)), iron, col, 0.01))
    parts.append(_p("KeelWinchRing", mp.bm_tube_ring((WINCH_LOC.x, WINCH_LOC.y, WINCH_LOC.z - 0.03), 0.14, 0.08, 0.08, 16, "Z"), copper, col, 0.006))

    # Fore & Aft Brass Mooring Cleats at exact C++ rope tie-off points (+-2.40, 0.0, 0.55)
    for clbl, cx in (("Bow", +2.40), ("Stern", -2.40)):
        parts.append(_p(f"MooringCleat_{clbl}", mp.bm_cylinder((cx, 0.0, 0.52), 0.12, 0.18, 12, "Z"), copper, col, 0.008))


def build_gondola_mesh(mats: dict[str, bpy.types.Material]) -> Path:
    """Build SM_FF_KeepDirigible_Gondola.blend/.fbx: crisp procedural oak boat hull, helm, railings, lanterns & nacelles."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    export_col = toolkit._get_or_create_collection("Export_Model")
    for o in list(export_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    local_mats = _ensure_dirigible_shared_mats()
    parts: list[bpy.types.Object] = []
    _build_curved_boat_hull(parts, local_mats, export_col)
    _build_deck_helm_railings_and_lanterns(parts, local_mats, export_col)
    _build_machined_nacelles_and_keel_cradle(parts, local_mats, export_col)

    ucx_boxes = [
        ("UCX_SM_FF_KeepDirigible_Gondola_Hull", (0.10, 0.0, 1.10), (7.6, 2.5, 2.1)),
    ]
    return _export_modular_mesh(
        mesh_name="SM_FF_KeepDirigible_Gondola",
        objs=parts,
        ucx_boxes=ucx_boxes,
        export_col=export_col,
        mat_ucx=local_mats["M_FF_WroughtIron"],
        blend_out=BLEND_DIR / "SM_FF_KeepDirigible_Gondola.blend",
        fbx_out=EXPORT_DIR / "SM_FF_KeepDirigible_Gondola.fbx",
        preserve_first_uv=False,
    )


# ---------------------------------------------------------------------------
# 6-Panel Cycles Close-Up & Wide Look-Dev QA Contact Sheet
# ---------------------------------------------------------------------------

def render_v2_qa_sheet(env_blend: Path, gond_blend: Path) -> None:
    """Assemble Envelope + Gondola + Propellers + Cargo Sling + Winch Rope and render 6-panel close-up QA sheet."""
    bpy.ops.wm.open_mainfile(filepath=str(env_blend))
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

    _append_obj(gond_blend, "SM_FF_KeepDirigible_Gondola")

    prop_port = _append_obj(BLEND_DIR / "SM_FF_KeepDirigible_Propeller.blend", "SM_FF_KeepDirigible_Propeller")
    prop_port.location = PROP_PORT_LOC
    prop_stbd = prop_port.copy()
    prop_stbd.data = prop_port.data
    prop_stbd.location = PROP_STBD_LOC
    prop_stbd.rotation_euler = Euler((math.radians(45.0), 0.0, 0.0), "XYZ")
    bpy.context.scene.collection.objects.link(prop_stbd)

    cargo = _append_obj(BLEND_DIR / "SM_FF_KeepDirigible_CargoSling.blend", "SM_FF_KeepDirigible_CargoSling")
    cargo.location = Vector((0.0, 0.0, -2.05))
    winch = _append_obj(BLEND_DIR / "SM_FF_KeepDirigible_Rope.blend", "SM_FF_KeepDirigible_Rope")
    winch.location = Vector((0.0, 0.0, -2.05))
    winch.scale = Vector((1.0, 1.0, 2.30))

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 900
    scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"

    world = scene.world or bpy.data.worlds.new("QA_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    bg_lit = nt.nodes.new("ShaderNodeBackground")
    bg_lit.inputs["Color"].default_value = (0.44, 0.48, 0.54, 1.0)
    bg_lit.inputs["Strength"].default_value = 0.95
    bg_cam = nt.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (0.065, 0.072, 0.085, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg_lit.outputs["Background"], mix.inputs[1])
    nt.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    for lname, loc, energy, size, col in (
        ("Key", Vector((16.0, -18.0, 16.0)), 14000.0, 12.0, (1.0, 0.96, 0.90)),
        ("Fill", Vector((-14.0, -16.0, 9.0)), 7500.0, 14.0, (0.88, 0.94, 1.0)),
        ("Rim", Vector((-16.0, 18.0, 14.0)), 9500.0, 12.0, (1.0, 0.95, 0.88)),
    ):
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(lname, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0.0, 0.0, 3.2)) - loc).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)

    pl_d = bpy.data.lights.new("BurnerLight", type="POINT")
    pl_d.energy = 320.0
    pl_d.color = (1.0, 0.56, 0.20)
    pl_o = bpy.data.objects.new("BurnerLight", pl_d)
    pl_o.location = BURNER_LOC
    scene.collection.objects.link(pl_o)

    cam_d = bpy.data.cameras.new("QACam")
    cam_o = bpy.data.objects.new("QACam", cam_d)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    views = [
        ("1. Full Hero 3/4 (Modular Envelope + Gondola)", Vector((16.5, -16.5, 6.2)), Vector((0.0, 0.0, 3.2)), 45.0),
        ("2. Rear 3/4 (Crisp Cruciform Fins & Nacelles)", Vector((-15.5, 14.5, 6.0)), Vector((-1.0, 0.0, 3.8)), 45.0),
        ("3. Close-Up: 8-Spoke Helm Wheel, Deck & Railings", Vector((0.4, -2.5, 3.1)), Vector((2.5, 0.0, 2.0)), 44.0),
        ("4. Close-Up: Machined Brass Nacelle & Intake Blades", Vector((1.2, -5.2, 2.2)), Vector((-2.1, -2.1, 1.44)), 52.0),
        ("5. Close-Up: 12-Bar Iron Coal Burner & Aft Stairs", Vector((0.6, -4.4, 2.8)), Vector((-0.6, 0.0, 2.55)), 46.0),
        ("6. Close-Up: Bow Clear-Glass Lantern & Clinker Hull", Vector((6.8, -3.6, 2.8)), Vector((3.2, 0.0, 1.85)), 48.0),
    ]

    QA_DIR.mkdir(parents=True, exist_ok=True)
    panels: list[tuple[str, Image.Image]] = []
    for idx, (label, cloc, target, lens) in enumerate(views):
        cam_d.lens = lens
        cam_o.location = cloc
        cam_o.rotation_euler = (target - cloc).to_track_quat("-Z", "Y").to_euler()
        tmp = QA_DIR / f"_tmp_v2_panel_{idx}.png"
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        panels.append((label, Image.open(tmp).convert("RGB")))
        tmp.unlink(missing_ok=True)

    pw, ph = panels[0][1].size
    sheet = Image.new("RGB", (pw * 3, ph * 2), (24, 26, 30))
    draw = ImageDraw.Draw(sheet)
    for idx, (label, img) in enumerate(panels):
        gx = (idx % 3) * pw
        gy = (idx // 3) * ph
        sheet.paste(img, (gx, gy))
        draw.rectangle([gx + 8, gy + 8, gx + 540, gy + 36], fill=(18, 20, 24))
        draw.text((gx + 16, gy + 15), label, fill=(242, 234, 210))

    sheet.save(QA_OUT, "PNG")
    print(f"[QA] Saved 6-panel V2 Cycles contact sheet -> {QA_OUT}")


def main() -> int:
    _pack_calibrated_envelope_pbr()
    env_blend = build_envelope_mesh({})
    gond_blend = build_gondola_mesh({})
    render_v2_qa_sheet(env_blend, gond_blend)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
