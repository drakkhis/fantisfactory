#!/usr/bin/env python3
"""
Blender 5.3.0 generator for the Clockwork Automaton Waystation articulated courier arm:
  1. SM_FF_WaystationArm_Boom    — Telescoping wrought-iron & brass rack-and-pinion boom + elbow cog gearbox
                                   (X = [-1.12 .. +0.06] m, elbow pivot cleanly at (0, 0, 0))
  2. SM_FF_WaystationArm_Forearm — Articulated brass & iron forearm + wrist collar + twin curved pincer claws
                                   (pivoted at elbow (0, 0, 0), claw grip center at (+0.54, 0, -0.06) m)
  3. SM_FF_WaystationArm_Parcel  — Riveted oak-and-brass guild parcel crate with red wax seal & leather strap
                                   (centered cleanly at (0, 0, 0), 0.36 x 0.30 x 0.28 m)

Mounted in UE5 Actor space at (0, +126, +166) cm with Yaw = +90 deg so local +X reaches straight out
of the recessed Waystation dispatch window directly over the docked Clockwork Automaton at Y = +300 cm!
All meshes reuse shared FantisFactory PBR materials (0 new shaders — strictly 5 ShaderMapHashes).

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shop_waystation_arm.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))
sys.path.insert(0, str(REPO_ROOT / "tools" / "models"))

import blender_ue_toolkit as toolkit
import mesh_primitives as mp

BLEND_DIR = REPO_ROOT / "assets" / "blender" / "shop" / "buildings"
EXPORT_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "meshes"
QA_DIR = REPO_ROOT / "assets" / "exports" / "shop" / "qa"


def _p(
    name: str,
    bm: bmesh.types.BMesh,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    bevel: float = 0.004,
    smooth: bool = True,
) -> bpy.types.Object:
    return mp.create_part(
        name,
        bm,
        mat,
        col,
        bevel_width=bevel,
        bevel_segments=1,
        smooth=smooth,
        sharp_angle_deg=38.0,
    )


def _setup_scene() -> tuple[bpy.types.Collection, dict[str, bpy.types.Material]]:
    toolkit.cmd_init_template()
    col = toolkit._get_or_create_collection("Export_Model")
    mats = mp.ensure_t2_materials()
    mats.update(mp.ensure_t4_materials())
    return col, mats


def _finalize_submesh(
    name: str,
    parts: list[bpy.types.Object],
    col: bpy.types.Collection,
) -> Path:
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    joined.data.name = name
    toolkit._link_exclusively(joined, col)
    mp.apply_box_uv(joined.data, texels_per_meter=1.2)
    if len(joined.data.uv_layers) < 2:
        joined.data.uv_layers.new(name="LightMapUV")
        joined.data.uv_layers.active_index = 1
        bpy.ops.object.select_all(action="DESELECT")
        joined.select_set(True)
        bpy.context.view_layer.objects.active = joined
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.lightmap_pack(PREF_CONTEXT="ALL_FACES", PREF_PACK_IN_ONE=True, PREF_MARGIN_DIV=0.05)
        bpy.ops.object.mode_set(mode="OBJECT")
        joined.data.uv_layers.active_index = 0
    mp.apply_weighted_normals(joined)
    tris = sum(len(poly.vertices) - 2 for poly in joined.data.polygons)
    assert tris <= 2500, f"{name} tri count {tris} exceeds 2500 budget!"

    BLEND_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    bpath = BLEND_DIR / f"{name}.blend"
    fpath = EXPORT_DIR / f"{name}.fbx"
    bpy.ops.wm.save_as_mainfile(filepath=str(bpath))
    if toolkit.cmd_validate_export(bpath, fpath) != 0:
        raise RuntimeError(f"validate-export failed for {name}")
    print(f"[OK] {name}: {tris} tris -> {fpath.name}")
    return bpath


def build_boom() -> Path:
    """SM_FF_WaystationArm_Boom: Telescoping wrought-iron + brass rack boom, elbow pivot at (0,0,0)."""
    col, m = _setup_scene()
    iron, brass, gold, copper = m["M_FF_WroughtIron"], m["M_FF_Brass"], m["M_FF_SunGold"], m["M_FF_Copper"]
    parts: list[bpy.types.Object] = []

    # Main upper & lower twin wrought-iron box slide rails (X = -1.12 .. -0.04)
    for sz in (-0.055, +0.055):
        parts.append(_p(f"Boom_Rail_{sz:+.2f}", mp.bm_box((-0.58, 0.0, sz), (1.08, 0.085, 0.042)), iron, col, 0.004))
    # Central brass webbing spine + decorative lightening collars
    parts.append(_p("Boom_Spine", mp.bm_box((-0.58, 0.0, 0.0), (1.06, 0.052, 0.085)), brass, col, 0.003))
    for rx in (-1.04, -0.78, -0.52, -0.26):
        parts.append(_p(f"Boom_Collar_{rx:.2f}", mp.bm_box((rx, 0.0, 0.0), (0.045, 0.115, 0.168)), brass, col, 0.004))
        for sy in (-0.060, +0.060):
            parts.append(_p(f"Boom_Rivet_{rx:.2f}_{sy:+.2f}", mp.bm_cylinder((rx, sy, 0.0), 0.012, 0.014, 8, "Y"), gold, col, 0.0))

    # Underside brass rack-and-pinion teeth (gives unmistakable clockwork linear-actuator read!)
    for i in range(13):
        tx = -1.00 + i * 0.075
        parts.append(_p(f"Boom_Tooth_{i}", mp.bm_box((tx, 0.0, -0.092), (0.032, 0.056, 0.032)), gold, col, 0.002))

    # Copper pneumatic helper cylinder nestled along top of boom
    parts.append(_p("Boom_TopCyl", mp.bm_cylinder((-0.52, 0.0, +0.108), 0.028, 0.84, 12, "X"), copper, col, 0.0))
    for cx in (-0.94, -0.10):
        parts.append(_p(f"Boom_CylCap_{cx:.2f}", mp.bm_cylinder((cx, 0.0, +0.108), 0.036, 0.035, 12, "X"), brass, col, 0.0))

    # Heavy forged elbow clevis & twin visible brass clockwork gears centered cleanly at (0, 0, 0)
    parts.append(_p("Boom_ElbowCore", mp.bm_cylinder((0.0, 0.0, 0.0), 0.092, 0.140, 14, "Y"), iron, col, 0.0))
    parts.append(_p("Boom_ElbowAxle", mp.bm_cylinder((0.0, 0.0, 0.0), 0.034, 0.235, 12, "Y"), gold, col, 0.0))
    for sy in (-0.092, +0.092):
        parts.append(_p(f"Boom_Gear_{sy:+.2f}", mp.bm_spur_gear((0.0, sy, 0.0), 0.108, 0.088, 0.028, 0.024, 10, "Y"), brass, col, 0.0))
        parts.append(_p(f"Boom_GearHub_{sy:+.2f}", mp.bm_cylinder((0.0, sy + (0.016 if sy > 0 else -0.016), 0.0), 0.042, 0.018, 10, "Y"), gold, col, 0.0))

    return _finalize_submesh("SM_FF_WaystationArm_Boom", parts, col)


def build_forearm() -> Path:
    """SM_FF_WaystationArm_Forearm: Articulated forearm + brass wrist + twin curved pincer claws (pivot=(0,0,0))."""
    col, m = _setup_scene()
    iron, brass, gold, copper = m["M_FF_WroughtIron"], m["M_FF_Brass"], m["M_FF_SunGold"], m["M_FF_Copper"]
    parts: list[bpy.types.Object] = []

    # Twin forged iron forearm struts from elbow (0,0,0) to wrist (+0.34, 0, -0.03)
    for sy in (-0.056, +0.056):
        parts.append(_p(f"FA_Strut_{sy:+.2f}", mp.bm_beam((0.0, sy, 0.0), (0.34, sy * 0.72, -0.02), 0.036, 0.068), iron, col, 0.004))
    # Central brass linkage rod + decorative brass mid-band
    parts.append(_p("FA_PistonRod", mp.bm_cylinder((0.17, 0.0, +0.045), 0.018, 0.30, 10, "X"), copper, col, 0.0))
    parts.append(_p("FA_MidBand", mp.bm_box((0.17, 0.0, -0.01), (0.048, 0.124, 0.095)), brass, col, 0.004))

    # Ornate cylindrical brass wrist turret at X = +0.35
    parts.append(_p("FA_WristBody", mp.bm_cylinder((0.35, 0.0, -0.02), 0.062, 0.088, 14, "X"), brass, col, 0.0))
    parts.append(_p("FA_WristRing", mp.bm_tube_ring((0.39, 0.0, -0.02), 0.072, 0.048, 0.028, 14, "X"), gold, col, 0.0))
    # Crossbar yoke supporting twin opposing pincer claws (spans Y = [-0.21 .. +0.21] to embrace 0.30m parcel!)
    parts.append(_p("FA_ClawYoke", mp.bm_box((0.415, 0.0, -0.02), (0.048, 0.395, 0.056)), iron, col, 0.004))

    # Twin articulated pincer jaws on -Y and +Y hugging parcel center (+0.54, 0, -0.06)
    for sy in (-1.0, +1.0):
        # Upper knuckle boss
        parts.append(_p(f"FA_Knuckle_{sy:+.0f}", mp.bm_cylinder((0.425, sy * 0.185, -0.02), 0.030, 0.064, 10, "Z"), gold, col, 0.0))
        # Outer curved jaw arm reaching forward to X = +0.55
        parts.append(_p(f"FA_JawBack_{sy:+.0f}", mp.bm_beam((0.425, sy * 0.185, -0.02), (0.555, sy * 0.195, -0.055), 0.036, 0.048), brass, col, 0.003))
        # Lower grip pad hugging parcel side cleanly (Y = +/-0.165, X = +0.55, Z = -0.06)
        parts.append(_p(f"FA_JawTip_{sy:+.0f}", mp.bm_beam((0.555, sy * 0.195, -0.055), (0.635, sy * 0.158, -0.075), 0.030, 0.042), iron, col, 0.003))
        parts.append(_p(f"FA_GripPad_{sy:+.0f}", mp.bm_box((0.560, sy * 0.162, -0.065), (0.145, 0.022, 0.095)), iron, col, 0.003))
        parts.append(_p(f"FA_GripTrim_{sy:+.0f}", mp.bm_box((0.560, sy * 0.175, -0.065), (0.120, 0.014, 0.036)), gold, col, 0.002))

    return _finalize_submesh("SM_FF_WaystationArm_Forearm", parts, col)


def build_parcel() -> Path:
    """SM_FF_WaystationArm_Parcel: Compact guild oak-and-brass courier crate (0.34 x 0.30 x 0.26 m) at (0,0,0)."""
    col, m = _setup_scene()
    oak, iron, brass, gold, leather = (
        m["M_FF_WarmOak"],
        m["M_FF_WroughtIron"],
        m["M_FF_Brass"],
        m["M_FF_SunGold"],
        m["M_FF_Leather"],
    )
    parts: list[bpy.types.Object] = []

    # Main oak parcel box + slightly overhanging wooden lid
    parts.append(_p("Prc_Box", mp.bm_box((0.0, 0.0, -0.015), (0.32, 0.29, 0.22)), oak, col, 0.006))
    parts.append(_p("Prc_Lid", mp.bm_box((0.0, 0.0, +0.105), (0.34, 0.31, 0.045)), oak, col, 0.005))

    # Iron corner reinforcement brackets
    for sx in (-0.155, +0.155):
        for sy in (-0.140, +0.140):
            parts.append(_p(f"Prc_Corner_{sx:+.2f}_{sy:+.2f}", mp.bm_box((sx, sy, -0.015), (0.030, 0.030, 0.226)), iron, col, 0.003))

    # Twin cross-strapped forged-brass parcel bands + front guild clasp
    for sx in (-0.090, +0.090):
        parts.append(_p(f"Prc_BandX_{sx:+.2f}", mp.bm_box((sx, 0.0, 0.005), (0.026, 0.318, 0.258)), brass, col, 0.003))
    parts.append(_p("Prc_BandY", mp.bm_box((0.0, 0.0, 0.005), (0.346, 0.028, 0.258)), brass, col, 0.003))
    # Sun-gold guild seal medallion on top & front clasp
    parts.append(_p("Prc_TopSeal", mp.bm_cylinder((0.0, 0.0, +0.138), 0.045, 0.016, 12, "Z"), gold, col, 0.0))
    parts.append(_p("Prc_FrontClasp", mp.bm_box((+0.172, 0.0, +0.072), (0.018, 0.056, 0.062)), gold, col, 0.003))
    # Leather courier handle strap on top
    parts.append(_p("Prc_Handle", mp.bm_box((0.0, 0.0, +0.150), (0.032, 0.140, 0.018)), leather, col, 0.003))

    return _finalize_submesh("SM_FF_WaystationArm_Parcel", parts, col)


def render_assembly_qa(boom_b: Path, forearm_b: Path, parcel_b: Path) -> None:
    """Render a 3-view Cycles QA contact sheet showing the fully assembled extended arm holding the parcel!"""
    toolkit.cmd_init_template()
    col = toolkit._get_or_create_collection("Export_Model")

    def _append_mesh(bpath: Path, obj_name: str, loc: tuple[float, float, float], rot_y_deg: float = 0.0) -> None:
        with bpy.data.libraries.load(str(bpath), link=False) as (src, dst):
            dst.objects = [obj_name]
        for o in dst.objects:
            if o:
                toolkit._link_exclusively(o, col)
                o.location = loc
                o.rotation_euler = (0.0, math.radians(rot_y_deg), 0.0)

    _append_mesh(boom_b, "SM_FF_WaystationArm_Boom", (0.0, 0.0, 0.0), 0.0)
    _append_mesh(forearm_b, "SM_FF_WaystationArm_Forearm", (0.0, 0.0, 0.0), 18.0)
    # Parcel offset rotated by +18 deg around Y (tilted down toward Automaton)
    ang = math.radians(18.0)
    px, pz = 0.54, -0.065
    rx = px * math.cos(ang) + pz * math.sin(ang)
    rz = -px * math.sin(ang) + pz * math.cos(ang)
    _append_mesh(parcel_b, "SM_FF_WaystationArm_Parcel", (rx, 0.0, rz), 18.0)

    asm_blend = BLEND_DIR / "SM_FF_WaystationArm_AssemblyPreview.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(asm_blend))
    QA_DIR.mkdir(parents=True, exist_ok=True)
    mp.render_qa_sheet(
        asm_blend,
        QA_DIR / "QA_SM_FF_WaystationArm.png",
        cam_loc=Vector((1.65, -2.15, 0.95)),
        target=Vector((-0.15, 0.0, -0.05)),
        cam_lens=48.0,
        samples=24,
    )
    print(f"[OK] Rendered QA sheet -> {QA_DIR / 'QA_SM_FF_WaystationArm.png'}")


def main() -> int:
    boom_b = build_boom()
    forearm_b = build_forearm()
    parcel_b = build_parcel()
    render_assembly_qa(boom_b, forearm_b, parcel_b)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
