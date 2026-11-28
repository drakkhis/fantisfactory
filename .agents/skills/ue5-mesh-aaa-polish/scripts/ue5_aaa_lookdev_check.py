#!/usr/bin/env python3
"""Headless Blender 5.3+ 4-panel Cycles PBR look-dev renderer for FantisFactory UE5 meshes.

Cleanly isolates Export_Model SM_* meshes, disables template studio lights to avoid
double exposure, scales ground plane and inverse-square lighting to any object
footprint (0.3m items up to 16m+ buildings), and writes a labeled 2x2 contact sheet.

Usage:
  /usr/bin/blender --background --python \
    .agents/skills/ue5-mesh-aaa-polish/scripts/ue5_aaa_lookdev_check.py -- \
    --input assets/blender/tier00/SM_FF_StoneBloomery.blend \
    --out-dir build/aaa_audit/lookdev --samples 20 --res 512
"""

from __future__ import annotations

import argparse
import math
import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

try:
    from PIL import Image, ImageDraw
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Render 4-panel Cycles PBR look-dev sheet for UE5 .blend.")
    parser.add_argument("--input", required=True, help="Input .blend path")
    parser.add_argument("--out-dir", required=True, help="Output directory for PNG")
    parser.add_argument("--samples", type=int, default=20, help="Cycles samples per panel")
    parser.add_argument("--res", type=int, default=512, help="Panel width in px")
    return parser.parse_args(argv)


def _isolate_export_subjects() -> list[bpy.types.Object]:
    export_col = bpy.data.collections.get("Export_Model")
    subject_set = set(export_col.objects) if export_col is not None else set(bpy.data.objects)

    subjects: list[bpy.types.Object] = []
    for obj in list(bpy.data.objects):
        if obj.type in ("LIGHT", "CAMERA"):
            obj.hide_render = True
            continue
        if obj.type != "MESH":
            continue
        in_subject = (obj in subject_set) and obj.name.startswith("SM_") and not obj.name.startswith(("UCX_", "_"))
        if in_subject:
            obj.hide_render = False
            obj.hide_viewport = False
            subjects.append(obj)
        else:
            obj.hide_render = True
    return subjects


def _subject_bounds(meshes: list[bpy.types.Object]) -> tuple[Vector, Vector]:
    bpy.context.view_layer.update()
    mins = Vector((float("inf"), float("inf"), float("inf")))
    maxs = Vector((float("-inf"), float("-inf"), float("-inf")))
    for obj in meshes:
        mw = obj.matrix_world
        for c in obj.bound_box:
            wc = mw @ Vector(c)
            mins.x, mins.y, mins.z = min(mins.x, wc.x), min(mins.y, wc.y), min(mins.z, wc.z)
            maxs.x, maxs.y, maxs.z = max(maxs.x, wc.x), max(maxs.y, wc.y), max(maxs.z, wc.z)
    if mins.x == float("inf"):
        return Vector((-0.5, -0.5, 0.0)), Vector((0.5, 0.5, 1.0))
    return mins, maxs


def _setup_world_dome():
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("_UE5LookDev_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")

    elems = ramp.color_ramp.elements
    elems[0].position = 0.0
    elems[0].color = (0.04, 0.045, 0.055, 1.0)
    elems[1].position = 1.0
    elems[1].color = (0.72, 0.82, 0.98, 1.0)
    e_hor = ramp.color_ramp.elements.new(0.49)
    e_hor.color = (0.14, 0.16, 0.20, 1.0)
    e_strip = ramp.color_ramp.elements.new(0.56)
    e_strip.color = (0.94, 0.95, 1.0, 1.0)
    e_sky = ramp.color_ramp.elements.new(0.66)
    e_sky.color = (0.28, 0.34, 0.45, 1.0)

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["From Min"].default_value = -1.0
    map_r.inputs["From Max"].default_value = 1.0

    nt.links.new(tex.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    bg.inputs["Strength"].default_value = 0.85
    return bg


def _configure_cycles(samples: int, w: int, h: int) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for compute in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = compute
                prefs.get_devices()
                if any(d.type == compute for d in prefs.devices):
                    for d in prefs.devices:
                        d.use = (d.type == compute)
                    scene.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        pass

    scene.cycles.samples = samples
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transparent_max_bounces = 4
    try:
        scene.cycles.use_denoising = True
    except Exception:
        pass

    for vt, look in (("AgX", "AgX - Medium Contrast"), ("AgX", "None"), ("Filmic", "None"), ("Standard", "None")):
        try:
            scene.view_settings.view_transform = vt
            scene.view_settings.look = look
            break
        except Exception:
            continue
    scene.view_settings.exposure = 0.0

    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"


def _aim_at(obj: bpy.types.Object, target: Vector) -> None:
    d = target - obj.location
    if d.length > 1e-6:
        obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def _create_rig(min_v: Vector, max_v: Vector, dist: float):
    scene = bpy.context.scene
    center = 0.5 * (min_v + max_v)
    span = max(max_v.x - min_v.x, max_v.y - min_v.y, max_v.z - min_v.z, 0.35)

    bpy.ops.mesh.primitive_plane_add(
        size=max(span * 5.5, 2.5),
        location=(center.x, center.y, min_v.z - max(span * 0.002, 0.002)),
    )
    gnd = bpy.context.active_object
    gnd.name = "_LookDev_Ground"
    gmat = bpy.data.materials.new("_LookDev_GroundMat")
    gmat.use_nodes = True
    bsdf = gmat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.11, 0.12, 0.14, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.88
    gnd.data.materials.append(gmat)

    scale_r = dist / 3.5

    def _add_light(name: str, ltype: str, loc: Vector, base_energy: float, color=(1.0, 1.0, 1.0), base_size: float = 2.0):
        ld = bpy.data.lights.new(name, type=ltype)
        ld.color = color
        if ltype == "SUN":
            ld.energy = base_energy
            ld.angle = math.radians(2.5)
        else:
            ld.energy = base_energy * (scale_r * scale_r)
            ld.size = max(base_size * scale_r, 0.25)
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = loc
        _aim_at(lo, center)
        return lo

    sun = _add_light("_LD_Sun", "SUN", center + Vector((1.0, -1.0, 1.4)) * dist, 3.0, (1.0, 0.97, 0.92))
    fill = _add_light("_LD_Fill", "AREA", center + Vector((-0.8, -0.9, 0.55)) * dist, 120.0, (0.72, 0.85, 1.0), 3.2)
    torch = _add_light("_LD_Torch", "AREA", center + Vector((0.75, 0.70, 0.35)) * dist, 0.0, (1.0, 0.62, 0.26), 1.6)
    rim = _add_light("_LD_Rim", "AREA", center + Vector((-0.85, 0.75, 0.70)) * dist, 200.0, (0.62, 0.80, 1.0), 2.4)

    cam_data = bpy.data.cameras.new("_LD_Cam")
    cam_data.lens = 48.0
    cam_data.clip_start = max(dist * 0.01, 0.01)
    cam_data.clip_end = max(dist * 20.0, 500.0)
    cam = bpy.data.objects.new("_LD_Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    return cam, {"sun": sun, "fill": fill, "torch": torch, "rim": rim}, scale_r


def _composite_grid(panel_paths: list[tuple[str, str]], out_png: Path) -> None:
    if HAS_PIL:
        imgs = [Image.open(p).convert("RGB") for _, p in panel_paths]
        pw, ph = imgs[0].size
        canvas = Image.new("RGB", (pw * 2, ph * 2), (18, 20, 24))
        draw = ImageDraw.Draw(canvas)
        for idx, (label, _) in enumerate(panel_paths):
            gx, gy = (idx % 2) * pw, (idx // 2) * ph
            canvas.paste(imgs[idx], (gx, gy))
            draw.rectangle([gx + 8, gy + 8, gx + 16 + 7 * len(label), gy + 28], fill=(14, 16, 20))
            draw.text((gx + 12, gy + 12), label, fill=(242, 245, 248))
        canvas.save(out_png, optimize=True)
    else:
        import shutil
        shutil.copyfile(panel_paths[0][1], out_png)


def main() -> int:
    args = _parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(args.input).stem

    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(args.input))
    meshes = _isolate_export_subjects()
    min_v, max_v = _subject_bounds(meshes)
    center = 0.5 * (min_v + max_v)
    height = max(max_v.z - min_v.z, 0.25)
    span_xy = max(max_v.x - min_v.x, max_v.y - min_v.y, 0.25)
    radius = 0.5 * math.sqrt(span_xy * span_xy + height * height)
    dist = max(radius * 2.55, height * 1.95, 0.65)

    bg = _setup_world_dome()
    pw = args.res
    ph = max(256, int(round(args.res * 0.82)))
    _configure_cycles(args.samples, pw, ph)
    cam, lights, scale_r = _create_rig(min_v, max_v, dist)

    r2 = scale_r * scale_r
    hero_target = Vector((center.x, center.y, center.z + 0.08 * height))
    views = [
        (
            "Daylight 3/4 (+Front)",
            center + Vector((0.82 * dist, -0.78 * dist, 0.42 * dist)),
            center,
            {"bg": 0.90, "sun": 3.0, "fill": 120.0 * r2, "torch": 0.0, "rim": 180.0 * r2},
        ),
        (
            "Torch / Rim (PBR Stress)",
            center + Vector((0.78 * dist, 0.80 * dist, 0.36 * dist)),
            center,
            {"bg": 0.24, "sun": 0.35, "fill": 45.0 * r2, "torch": 230.0 * r2, "rim": 290.0 * r2},
        ),
        (
            "Rear 3/4 (Back / Ports)",
            center + Vector((-0.84 * dist, 0.76 * dist, 0.44 * dist)),
            center,
            {"bg": 0.85, "sun": 2.4, "fill": 140.0 * r2, "torch": 60.0 * r2, "rim": 220.0 * r2},
        ),
        (
            "Hero Detail Close-Up",
            hero_target + Vector((0.52 * dist, -0.48 * dist, 0.24 * dist)),
            hero_target,
            {"bg": 0.88, "sun": 2.8, "fill": 115.0 * r2, "torch": 90.0 * r2, "rim": 200.0 * r2},
        ),
    ]

    panel_paths: list[tuple[str, str]] = []
    for idx, (label, cam_pos, tgt, lcfg) in enumerate(views):
        bg.inputs["Strength"].default_value = lcfg["bg"]
        lights["sun"].data.energy = lcfg["sun"]
        lights["fill"].data.energy = lcfg["fill"]
        lights["torch"].data.energy = lcfg["torch"]
        lights["rim"].data.energy = lcfg["rim"]
        cam.location = cam_pos
        _aim_at(cam, tgt)
        tmp_png = str(out_dir / f"_tmp_{stem}_p{idx}.png")
        bpy.context.scene.render.filepath = tmp_png
        bpy.ops.render.render(write_still=True)
        panel_paths.append((label, tmp_png))

    out_png = out_dir / f"{stem}_ue5_lookdev.png"
    _composite_grid(panel_paths, out_png)
    for _, tp in panel_paths:
        if os.path.isfile(tp):
            os.remove(tp)

    print(f"UE5_LOOKDEV_OK: png={out_png} engine={bpy.context.scene.render.engine} device={bpy.context.scene.cycles.device} dist={dist:.2f}m")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
