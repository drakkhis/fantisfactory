#!/usr/bin/env python3
"""
Procedural Blender 5.3.0 generator for the FantisFactory Somersloop Arcane
Armillary Sphere surrounding each slooped machine's Gothic Flame Cage
(SM_FF_IndicatorLantern / UFGProductionIndicatorInstanceComponent):

  - Exact alignment with SM_FF_IndicatorLantern:
      * Flame Cage centerline in Blender = (0.0, +0.28, Z), UE local = (0.0, -28.0, Z*100) cm
      * Cage spans Z = 1.72 m (dish) .. 3.29 m (finial tip), centered at Z = 2.50 m
        (max corner radius from (0, 0.28, 2.50) is 0.79 m at finial tip & 0.764 m at dish)
      * Lamp post shaft runs vertically below dish at r = 0.068 m (Z = 0.04 .. 1.72 m)
      * Both armillary meshes are centered at (0, 0, 0) and attached at UE local (0, -28, 250) cm.

  - Assets generated:
      1. assets/blender/shared/SM_FF_SloopArmillaryOuter.blend
         assets/exports/shared/meshes/SM_FF_SloopArmillaryOuter.fbx
         (R_mid = 0.98 m, ~2.04 m outer diameter: wide beveled brass equatorial band,
          4 open meridian arches terminating at a hollow south brass polar collar
          [r_inner = 0.110 m > 0.068 m post shaft] and north arcane crown ring,
          proud violet arcane equatorial track, 4 cardinal amethyst prisms & iron clasps.
          Spins purely in Yaw so the south collar orbits the lamp post with zero clipping.)
      2. assets/blender/shared/SM_FF_SloopArmillaryInner.blend
         assets/exports/shared/meshes/SM_FF_SloopArmillaryInner.fbx
         (R_mid = 0.88 m, inner radius 0.855 m > 0.79 m cage finial/dish: completely open
          hollow center surrounding the Gothic Flame Cage + swirling center Niagara VFX;
          2 crossed inclined counter-rotating brass gimbal rings at 28 deg & 56 deg,
          proud violet arcane ecliptic torus, 4 orbiting amethyst shards & iron clasps.)
      3. assets/qa/shared/QA_SM_FF_SloopArmillary.png
         (3-angle Hero / Rear / Close-Up Cycles look-dev strip showing both armillary
          meshes assembled around the actual reference SM_FF_IndicatorLantern Flame Cage.)

Materials reused strictly from FantisFactory's existing 5-ShaderMapHash set (0 new shaders):
  - MI_FF_LanternBrass_Unpainted (parent: M_FF_Brass, PaintChannel=0)
  - MI_FF_LanternIron_Unpainted  (parent: M_FF_WroughtIron, PaintChannel=0)
  - MI_FF_AstralVioletGlow       (parent: M_FF_EmberGlow)

Run:
  /usr/bin/blender --background --python-exit-code 1 --python tools/models/build_shared_sloop_armillary.py
"""

from __future__ import annotations

import math
import sys
import tempfile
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

BLEND_OUTER = REPO_ROOT / "assets" / "blender" / "shared" / "SM_FF_SloopArmillaryOuter.blend"
FBX_OUTER = REPO_ROOT / "assets" / "exports" / "shared" / "meshes" / "SM_FF_SloopArmillaryOuter.fbx"
BLEND_INNER = REPO_ROOT / "assets" / "blender" / "shared" / "SM_FF_SloopArmillaryInner.blend"
FBX_INNER = REPO_ROOT / "assets" / "exports" / "shared" / "meshes" / "SM_FF_SloopArmillaryInner.fbx"
LANTERN_BLEND = REPO_ROOT / "assets" / "blender" / "shared" / "SM_FF_IndicatorLantern.blend"
QA_OUT = REPO_ROOT / "assets" / "qa" / "shared" / "QA_SM_FF_SloopArmillary.png"

STUDIO_LIGHTS = [
    ("Studio_Key_Light", Vector((4.2, -3.8, 4.4)), 480.0, 2.4),
    ("Studio_Fill_Light", Vector((-4.0, -2.6, 2.2)), 210.0, 3.2),
    ("Studio_Rim_Light", Vector((-2.8, 4.2, 3.6)), 340.0, 2.4),
]


def _ensure_armillary_materials() -> dict[str, bpy.types.Material]:
    base_mats = mp.ensure_t2_materials()

    # Copy base PBR previews under the exact unpainted MI names used in ue_import_manifest.json
    brass_src = base_mats["M_FF_Brass"]
    iron_src = base_mats["M_FF_WroughtIron"]

    brass = bpy.data.materials.get("MI_FF_LanternBrass_Unpainted")
    if brass is None:
        brass = brass_src.copy()
        brass.name = "MI_FF_LanternBrass_Unpainted"

    iron = bpy.data.materials.get("MI_FF_LanternIron_Unpainted")
    if iron is None:
        iron = iron_src.copy()
        iron.name = "MI_FF_LanternIron_Unpainted"

    violet = mp._ensure_emissive_material(
        "MI_FF_AstralVioletGlow",
        (0.32, 0.06, 0.48, 1.0),
        0.22,
        (0.76, 0.12, 1.0, 1.0),
        strength=9.5,
    )
    return {
        "MI_FF_LanternBrass_Unpainted": brass,
        "MI_FF_LanternIron_Unpainted": iron,
        "MI_FF_AstralVioletGlow": violet,
    }


def _bm_tilted_band(
    r_outer: float,
    r_inner: float,
    depth: float,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    segments: int = 24,
) -> bmesh.types.BMesh:
    bm = mp.bm_tube_ring((0.0, 0.0, 0.0), r_outer, r_inner, depth, segments=segments, axis="Z")
    if any(abs(a) > 1e-4 for a in rot_deg):
        rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=rot_m, verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_meridian_rib(
    r_inner: float,
    r_outer: float,
    half_width: float,
    azimuth_deg: float,
    theta_start_deg: float = 8.5,
    theta_end_deg: float = 171.5,
    steps: int = 12,
) -> bmesh.types.BMesh:
    """
    Watertight curved brass meridian rib sweeping from north crown ring (theta_start_deg)
    to south polar collar (theta_end_deg) along a constant azimuth, keeping the central
    polar bore (r_xy >= r_inner * sin(8.5 deg) ~= 0.14 m) 100% open for the lamp post.
    """
    bm = bmesh.new()
    az = math.radians(azimuth_deg)
    rad_dir = Vector((math.cos(az), math.sin(az), 0.0))
    side_dir = Vector((-math.sin(az), math.cos(az), 0.0))
    up_dir = Vector((0.0, 0.0, 1.0))

    rings: list[list[bmesh.types.BMVert]] = []
    for i in range(steps + 1):
        t = i / float(steps)
        th = math.radians(theta_start_deg + (theta_end_deg - theta_start_deg) * t)
        n_radial = rad_dir * math.sin(th) + up_dir * math.cos(th)
        p_in = n_radial * r_inner
        p_out = n_radial * r_outer
        corners = [
            p_in - side_dir * half_width,
            p_out - side_dir * half_width,
            p_out + side_dir * half_width,
            p_in + side_dir * half_width,
        ]
        rings.append([bm.verts.new(c) for c in corners])

    for i in range(steps):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((a[k], a[nk], b[nk], b[k]))

    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _build_outer_parts(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    brass = mats["MI_FF_LanternBrass_Unpainted"]
    iron = mats["MI_FF_LanternIron_Unpainted"]
    violet = mats["MI_FF_AstralVioletGlow"]
    parts: list[bpy.types.Object] = []

    # 1. Wide beveled brass equatorial ring (R_mid = 0.98 m, inner 0.955 m, height 8.0 cm)
    parts.append(
        mp.create_part(
            "Outer_EqBand",
            _bm_tilted_band(1.005, 0.955, 0.080, (0.0, 0.0, 0.0), segments=20),
            brass,
            col,
            bevel_width=0.005,
            bevel_segments=1,
            smooth=True,
            sharp_angle_deg=42.0,
        )
    )

    # 2. Four open meridian ribs (0, 90, 180, 270 deg) arching cleanly over the Gothic roof & finial
    #    and terminating at the north crown ring & south polar collar (zero bore obstruction!)
    for idx, az in enumerate((0.0, 90.0, 180.0, 270.0)):
        parts.append(
            mp.create_part(
                f"Outer_MeridianRib_{idx}",
                _bm_meridian_rib(
                    r_inner=0.942,
                    r_outer=0.992,
                    half_width=0.028,
                    azimuth_deg=az,
                    theta_start_deg=8.5,
                    theta_end_deg=171.5,
                    steps=12,
                ),
                brass,
                col,
                bevel_width=0.0,
                smooth=True,
                sharp_angle_deg=42.0,
            )
        )

    # 3. South hollow brass polar collar (z = -0.96 m -> Z_lantern = 1.54 m; r_inner = 0.110 m > 0.068 m post!)
    parts.append(
        mp.create_part(
            "Outer_SouthPolarCollar",
            mp.bm_tube_ring((0.0, 0.0, -0.960), r_outer=0.165, r_inner=0.110, depth=0.070, segments=14, axis="Z"),
            brass,
            col,
            bevel_width=0.0,
            smooth=True,
            sharp_angle_deg=42.0,
        )
    )

    # 4. North ornate arcane crown ring (z = +0.97 m -> Z_lantern = 3.47 m, +18 cm above finial tip!)
    parts.append(
        mp.create_part(
            "Outer_NorthCrownRing",
            mp.bm_tube_ring((0.0, 0.0, 0.970), r_outer=0.175, r_inner=0.110, depth=0.065, segments=14, axis="Z"),
            brass,
            col,
            bevel_width=0.0,
            smooth=True,
            sharp_angle_deg=42.0,
        )
    )
    parts.append(
        mp.create_part(
            "Outer_ZenithPrism",
            mp.bm_octa_crystal((0.0, 0.0, 1.035), radius=0.055, height=0.155),
            violet,
            col,
            bevel_width=0.0,
            smooth=False,
        )
    )

    # 5. Four dark wrought-iron cardinal clasp brackets + proud glowing amethyst cardinal prisms
    for k in range(4):
        th = math.radians(k * 90.0)
        cx, cy = 0.985 * math.cos(th), 0.985 * math.sin(th)
        bm_clasp = mp.bm_box((0.0, 0.0, 0.0), (0.095, 0.098, 0.125))
        rot_z = Matrix.Rotation(th, 4, "Z")
        bmesh.ops.transform(bm_clasp, matrix=Matrix.Translation((cx, cy, 0.0)) @ rot_z, verts=bm_clasp.verts)
        parts.append(
            mp.create_part(
                f"Outer_Clasp_{k}",
                bm_clasp,
                iron,
                col,
                bevel_width=0.0,
                smooth=False,
            )
        )
        px, py = 1.045 * math.cos(th), 1.045 * math.sin(th)
        bm_gem = mp.bm_octa_crystal((px, py, 0.0), radius=0.056, height=0.180)
        parts.append(
            mp.create_part(
                f"Outer_Prism_{k}",
                bm_gem,
                violet,
                col,
                bevel_width=0.0,
                smooth=False,
            )
        )

    # 6. Proud glowing violet arcane equatorial torus track (outside equatorial brass lip, zero Z-fighting)
    parts.append(
        mp.create_part(
            "Outer_VioletTrack",
            mp.bm_torus_tilted((0.0, 0.0, 0.0), major_r=1.022, minor_r=0.022, rot_deg=(0.0, 0.0, 0.0), major_seg=20, minor_seg=6),
            violet,
            col,
            bevel_width=0.0,
            smooth=True,
            sharp_angle_deg=180.0,
        )
    )

    return parts


def _build_inner_parts(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> list[bpy.types.Object]:
    brass = mats["MI_FF_LanternBrass_Unpainted"]
    iron = mats["MI_FF_LanternIron_Unpainted"]
    violet = mats["MI_FF_AstralVioletGlow"]
    parts: list[bpy.types.Object] = []

    # Completely hollow interior (r_inner = 0.855 m > 0.79 m cage finial/dish) so the Gothic Flame Cage,
    # its live status flame (Green / Yellow / Red / White), and center Niagara particles sit unobstructed inside!

    # 1. Inner tilted brass ecliptic ring (28 deg tilt around X)
    ecl_rot = (28.0, 0.0, 0.0)
    parts.append(
        mp.create_part(
            "Inner_EclipticBand",
            _bm_tilted_band(0.900, 0.855, 0.052, ecl_rot, segments=24),
            brass,
            col,
            bevel_width=0.004,
            bevel_segments=1,
            smooth=True,
            sharp_angle_deg=42.0,
        )
    )

    # 2. Second crossed inclined brass gimbal ring (56 deg tilt, rotated 45 deg in Z),
    #    nested cleanly inside Inner_EclipticBand (r_outer=0.848 < 0.855, r_inner=0.812 > 0.79 finial)
    #    for zero Z-fighting at ring crossings!
    gim_rot = (56.0, 0.0, 45.0)
    parts.append(
        mp.create_part(
            "Inner_GimbalBand",
            _bm_tilted_band(0.848, 0.812, 0.046, gim_rot, segments=22),
            brass,
            col,
            bevel_width=0.004,
            bevel_segments=1,
            smooth=True,
            sharp_angle_deg=42.0,
        )
    )

    # 3. Four dark wrought-iron clasps + four orbiting amethyst shard nodes along the inner ecliptic
    ecl_mat = Euler([math.radians(a) for a in ecl_rot], "XYZ").to_matrix().to_4x4()
    for k in range(4):
        th = math.radians(k * 90.0 + 45.0)
        p_clasp = ecl_mat @ Vector((0.880 * math.cos(th), 0.880 * math.sin(th), 0.0))
        bm_clasp = mp.bm_box((0.0, 0.0, 0.0), (0.078, 0.078, 0.088))
        bmesh.ops.transform(
            bm_clasp,
            matrix=Matrix.Translation(p_clasp) @ ecl_mat @ Matrix.Rotation(th, 4, "Z"),
            verts=bm_clasp.verts,
        )
        parts.append(
            mp.create_part(
                f"Inner_Clasp_{k}",
                bm_clasp,
                iron,
                col,
                bevel_width=0.0,
                smooth=False,
            )
        )
        p_node = ecl_mat @ Vector((0.935 * math.cos(th), 0.935 * math.sin(th), 0.0))
        bm_shard = mp.bm_octa_crystal((p_node.x, p_node.y, p_node.z), radius=0.056, height=0.165)
        parts.append(
            mp.create_part(
                f"Inner_VioletShard_{k}",
                bm_shard,
                violet,
                col,
                bevel_width=0.0,
                smooth=False,
            )
        )

    # 4. Proud glowing violet arcane ecliptic torus outside the 28 deg inner brass ring
    parts.append(
        mp.create_part(
            "Inner_VioletHalo",
            mp.bm_torus_tilted((0.0, 0.0, 0.0), major_r=0.912, minor_r=0.018, rot_deg=ecl_rot, major_seg=22, minor_seg=6),
            violet,
            col,
            bevel_width=0.0,
            smooth=True,
            sharp_angle_deg=180.0,
        )
    )

    return parts


def _export_armillary_mesh(
    mesh_name: str,
    builder_fn,
    blend_out: Path,
    fbx_out: Path,
) -> int:
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("Export_Model")
    mats = _ensure_armillary_materials()
    parts = builder_fn(col, mats)

    cam_loc = Vector((2.85, -2.85, 1.35))
    target = Vector((0.0, 0.0, 0.0))
    mp.finalize_and_export_hero(
        mesh_name=mesh_name,
        parts=parts,
        ucx_boxes=[],
        export_col=col,
        mat_ucx=mats["MI_FF_LanternIron_Unpainted"],
        cam_loc=cam_loc,
        target=target,
        lights=STUDIO_LIGHTS,
        blend_out=blend_out,
        fbx_out=fbx_out,
        cam_lens=45.0,
        texels_per_meter=0.55,
    )
    hero = bpy.data.objects[mesh_name]
    tris = sum(len(p.vertices) - 2 for p in hero.data.polygons)
    return tris


def _append_reference_lantern(ref_col: bpy.types.Collection) -> None:
    """Append the real SM_FF_IndicatorLantern mesh into Reference_NonExport, aligned to Flame Cage center (0,0,0)."""
    if not LANTERN_BLEND.is_file():
        return
    with bpy.data.libraries.load(str(LANTERN_BLEND), link=False) as (data_from, data_to):
        if "SM_FF_IndicatorLantern" in data_from.objects:
            data_to.objects = ["SM_FF_IndicatorLantern"]
    for obj in data_to.objects:
        if obj is None:
            continue
        ref_col.objects.link(obj)
        # Lantern Flame Cage center is Blender (0.0, +0.28, +2.50); shift so cage sits at (0, 0, 0)
        obj.location = Vector((0.0, -0.28, -2.50))
        obj.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        obj.scale = Vector((1.0, 1.0, 1.0))


def _render_assembled_qa_strip() -> None:
    """Render both outer & inner meshes assembled around the real reference Gothic Flame Cage."""
    bpy.ops.wm.open_mainfile(filepath=str(toolkit.TEMPLATE_PATH))
    col = toolkit._get_or_create_collection("QA_Assembled_Preview")
    ref_col = toolkit._get_or_create_collection("Reference_NonExport")
    mats = _ensure_armillary_materials()

    _build_outer_parts(col, mats)
    _build_inner_parts(col, mats)
    _append_reference_lantern(ref_col)

    cam_loc = Vector((3.20, -3.10, 0.85))
    target = Vector((0.0, 0.0, -0.15))
    cam = bpy.data.objects.get("Studio_Icon_Camera")
    if cam is not None:
        cam.location = cam_loc
        cam.data.lens = 42.0
        toolkit._point_at(cam, target)
    for lname, loc, energy, lsize in STUDIO_LIGHTS:
        lobj = bpy.data.objects.get(lname)
        if lobj is not None:
            lobj.location = loc
            lobj.data.energy = energy
            lobj.data.size = lsize
            toolkit._point_at(lobj, target)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_blend = Path(tmpdir) / "assembled_qa.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_blend))
        mp.render_qa_sheet(tmp_blend, QA_OUT, cam_loc, target, cam_lens=42.0, samples=32)


def main() -> int:
    outer_tris = _export_armillary_mesh(
        "SM_FF_SloopArmillaryOuter",
        _build_outer_parts,
        BLEND_OUTER,
        FBX_OUTER,
    )
    inner_tris = _export_armillary_mesh(
        "SM_FF_SloopArmillaryInner",
        _build_inner_parts,
        BLEND_INNER,
        FBX_INNER,
    )
    total_tris = outer_tris + inner_tris
    print(f"[SloopArmillary] Outer={outer_tris} tris, Inner={inner_tris} tris, Combined={total_tris} tris (budget <= 5000)")
    if outer_tris > 2600:
        raise RuntimeError(f"Outer Armillary Sphere tri count {outer_tris} exceeds 2600 budget!")
    if inner_tris > 2200:
        raise RuntimeError(f"Inner Armillary Sphere tri count {inner_tris} exceeds 2200 budget!")
    if total_tris > 4800:
        raise RuntimeError(f"Combined Armillary Sphere tri count {total_tris} exceeds 4800 budget!")

    _render_assembled_qa_strip()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
