#!/usr/bin/env python3
"""
Reusable TRELLIS.2 Watertight GPU Solidification, FA-QEM Decimation & 2K Cycles PBR Re-Baker.

Fixes torn UV seams (44-65% open boundary edges) and thin hollow-shell backface poke-through across
HUB and Tier 6 TRELLIS.2 img2mesh assets without creating any extra UE5 materials (preserving
strictly 5 ShaderMapHashes across all 4 cooked Windows shader formats).

Two standalone CLI entrypoints:
  1. GPU Solidification + FA-QEM (ComfyUI CUDA venv):
       /mnt/Workspace/Comfy-Desktop/ComfyUI-Installs/Test/.venv/bin/python \
           tools/models/trellis_clean_retopo.py --gpu-retopo
  2. 2K Cycles PBR Bake + Clean .blend Cache + Backface QA (Blender 5.3.0):
       /usr/bin/blender --background --python-exit-code 1 --python \
           tools/models/trellis_clean_retopo.py -- --bake-all

Also importable inside Blender builder scripts via:
  - load_clean_retopo_mesh(stem, name, col)
  - find_dark_iron_uv(bc_path, orm_path)
  - audit_opaque_boundary_edges(obj, ignore_materials=None)
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
HUB_RAW_DIR = REPO_ROOT / "assets" / "packs" / "hub_img2mesh" / "raw"
HUB_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "hub_img2mesh"
T6_RAW_DIR = REPO_ROOT / "pipeline" / "ai_refinement" / "temp" / "tier06_railways" / "pilot"
T6_TEX_DIR = REPO_ROOT / "assets" / "textures" / "custom" / "tier06_railways"
CLEAN_CACHE_DIR = REPO_ROOT / "pipeline" / "ai_refinement" / "clean_retopo"
COMFY_ROOT = Path("/mnt/Workspace/Comfy-Desktop/ComfyUI-Installs/Test/ComfyUI")
QA_ALL16_PATH = Path("/tmp/qa_all16_clean_retopo.png")


@dataclass(frozen=True)
class TrellisAssetSpec:
    stem: str
    raw_dir: Path
    tex_out_dir: Path
    tex_prefix: str
    target_faces: int
    pre_filter: Optional[str] = None
    resolution: int = 256
    band: float = 1.5
    fill: float = 5.0
    project_back: float = 0.5
    smooth_iters: int = 2

    @property
    def glb_path(self) -> Path:
        return self.raw_dir / f"{self.stem}.glb"

    @property
    def npz_path(self) -> Path:
        return CLEAN_CACHE_DIR / f"{self.stem}_clean.npz"

    @property
    def blend_path(self) -> Path:
        return CLEAN_CACHE_DIR / f"{self.stem}_clean.blend"

    @property
    def tex_paths(self) -> tuple[Path, Path, Path]:
        return (
            self.tex_out_dir / f"{self.tex_prefix}_BaseColor.png",
            self.tex_out_dir / f"{self.tex_prefix}_NormalDX.png",
            self.tex_out_dir / f"{self.tex_prefix}_ORM.png",
        )


ALL_TRELLIS_SPECS: tuple[TrellisAssetSpec, ...] = (
    # HUB (8 raw TRELLIS.2 assets -> assets/textures/custom/hub_img2mesh)
    TrellisAssetSpec("02_hub_workbench_trellis2", HUB_RAW_DIR, HUB_TEX_DIR, "T_FF_HubWorkbench", 4200, None),
    TrellisAssetSpec("03_hub_brazier_trellis2", HUB_RAW_DIR, HUB_TEX_DIR, "T_FF_HubBrazier", 2700, None),
    TrellisAssetSpec("04_hub_lantern_post_trellis2", HUB_RAW_DIR, HUB_TEX_DIR, "T_FF_HubLantern", 1100, None, resolution=320, fill=1.0),
    TrellisAssetSpec("05_hub_terminal_trellis2", HUB_RAW_DIR, HUB_TEX_DIR, "T_FF_HubTerminal", 4200, None, resolution=320, fill=1.0),
    TrellisAssetSpec("06_hub_hearth_burner_trellis2", HUB_RAW_DIR, HUB_TEX_DIR, "T_FF_HubHearth", 6500, "hearth_strip_flywheel"),
    TrellisAssetSpec("07_hub_stone_portal_trellis2", HUB_RAW_DIR, HUB_TEX_DIR, "T_FF_HubPortal", 2900, None),
    TrellisAssetSpec("08_hub_arcane_toilet_trellis2", HUB_RAW_DIR, HUB_TEX_DIR, "T_FF_HubToilet", 1700, None),
    TrellisAssetSpec("09_hub_wardrobe_trellis2", HUB_RAW_DIR, HUB_TEX_DIR, "T_FF_HubWardrobe", 2000, None),
    # Tier 6 Railways & Stations (8 raw TRELLIS.2 assets -> assets/textures/custom/tier06_railways)
    TrellisAssetSpec("01_locomotive_trellis2", T6_RAW_DIR, T6_TEX_DIR, "T_FF_RailLoco", 11300, None),
    TrellisAssetSpec("02_freight_car_trellis2", T6_RAW_DIR, T6_TEX_DIR, "T_FF_RailFreight", 11200, None),
    TrellisAssetSpec("03_fluid_car_trellis2", T6_RAW_DIR, T6_TEX_DIR, "T_FF_RailFluidTank", 9400, None),
    TrellisAssetSpec("04_signal_trellis2", T6_RAW_DIR, T6_TEX_DIR, "T_FF_RailSignal", 4100, "signal_hollow_crystal"),
    TrellisAssetSpec("05_kit_gantry_crane_trellis2", T6_RAW_DIR, T6_TEX_DIR, "T_FF_RailKitCrane", 1300, None),
    TrellisAssetSpec("06_kit_control_console_trellis2", T6_RAW_DIR, T6_TEX_DIR, "T_FF_RailKitConsole", 600, None),
    TrellisAssetSpec("07_kit_station_archway_trellis2", T6_RAW_DIR, T6_TEX_DIR, "T_FF_RailKitArch", 1400, None),
    TrellisAssetSpec("08_kit_fluted_pillar_trellis2", T6_RAW_DIR, T6_TEX_DIR, "T_FF_RailKitPillar", 400, None),
)
SPEC_BY_STEM: dict[str, TrellisAssetSpec] = {s.stem: s for s in ALL_TRELLIS_SPECS}


# ---------------------------------------------------------------------------
# Pure-Python GLB Loader + GPU Solid DC Remesh & QEM (--gpu-retopo)
# ---------------------------------------------------------------------------

def _load_glb_blender_zup(glb_path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Read raw glTF binary geometry in pure NumPy, convert Y-up -> Blender Z-up, and weld seams."""
    raw = glb_path.read_bytes()
    magic, _ver, _length = struct.unpack_from("<III", raw, 0)
    if magic != 0x46546C67:
        raise ValueError(f"Invalid GLB magic in {glb_path}: 0x{magic:08x}")

    off = 12
    jlen, jtype = struct.unpack_from("<II", raw, off)
    off += 8
    if jtype != 0x4E4F534A:
        raise ValueError(f"Expected JSON chunk in {glb_path}")
    gltf = json.loads(raw[off : off + jlen].decode("utf-8"))
    off += jlen

    blen, btype = struct.unpack_from("<II", raw, off)
    off += 8
    if btype != 0x004E4942:
        raise ValueError(f"Expected BIN chunk in {glb_path}")
    buf = raw[off : off + blen]

    comp_map = {
        5120: np.int8,
        5121: np.uint8,
        5122: np.int16,
        5123: np.uint16,
        5125: np.uint32,
        5126: np.float32,
    }
    cnt_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def read_acc(idx: int) -> np.ndarray:
        acc = gltf["accessors"][idx]
        bv = gltf["bufferViews"][acc["bufferView"]]
        bo = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = bv.get("byteStride")
        dt = np.dtype(comp_map[acc["componentType"]])
        nc = cnt_map[acc["type"]]
        elem_bytes = dt.itemsize * nc
        count = acc["count"]
        if stride and stride != elem_bytes:
            arr = np.empty((count, nc), dtype=dt)
            for i in range(count):
                arr[i] = np.frombuffer(buf, dtype=dt, count=nc, offset=bo + i * stride)
            return arr if nc > 1 else arr[:, 0]
        arr = np.frombuffer(buf, dtype=dt, count=count * nc, offset=bo)
        return arr.reshape((count, nc)) if nc > 1 else arr.copy()

    def node_local_matrix(node: dict) -> np.ndarray:
        if "matrix" in node:
            # glTF matrix is column-major
            return np.asarray(node["matrix"], dtype=np.float64).reshape((4, 4)).T
        t = np.asarray(node.get("translation", [0.0, 0.0, 0.0]), dtype=np.float64)
        q = np.asarray(node.get("rotation", [0.0, 0.0, 0.0, 1.0]), dtype=np.float64)
        s = np.asarray(node.get("scale", [1.0, 1.0, 1.0]), dtype=np.float64)
        qx, qy, qz, qw = q
        R = np.array([
            [1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw), 0.0],
            [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw), 0.0],
            [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy), 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ], dtype=np.float64)
        M = R @ np.diag([s[0], s[1], s[2], 1.0])
        M[:3, 3] = t
        return M

    nodes = gltf.get("nodes", [])
    meshes = gltf.get("meshes", [])
    vs: list[np.ndarray] = []
    fs: list[np.ndarray] = []
    v_off = 0

    def visit_node(nidx: int, parent_xform: np.ndarray) -> None:
        nonlocal v_off
        node = nodes[nidx]
        world_xform = parent_xform @ node_local_matrix(node)
        if "mesh" in node:
            for prim in meshes[node["mesh"]]["primitives"]:
                vp = read_acc(prim["attributes"]["POSITION"]).astype(np.float64)
                vp_h = np.concatenate([vp, np.ones((len(vp), 1), dtype=np.float64)], axis=1)
                vp_w = (vp_h @ world_xform.T)[:, :3].astype(np.float32)
                if "indices" in prim:
                    idx = read_acc(prim["indices"]).astype(np.int64).reshape(-1, 3) + v_off
                else:
                    idx = np.arange(len(vp_w), dtype=np.int64).reshape(-1, 3) + v_off
                vs.append(vp_w)
                fs.append(idx)
                v_off += len(vp_w)
        for ch in node.get("children", []):
            visit_node(ch, world_xform)

    if gltf.get("scenes"):
        sc_idx = gltf.get("scene", 0)
        for root_n in gltf["scenes"][sc_idx].get("nodes", []):
            visit_node(root_n, np.eye(4, dtype=np.float64))
    else:
        for mesh in meshes:
            for prim in mesh["primitives"]:
                vp = read_acc(prim["attributes"]["POSITION"]).astype(np.float32)
                idx = read_acc(prim["indices"]).astype(np.int64).reshape(-1, 3) + v_off
                vs.append(vp)
                fs.append(idx)
                v_off += len(vp)

    V_gltf = np.concatenate(vs, axis=0)
    F = np.concatenate(fs, axis=0)

    # Convert glTF Y-up (x, y, z) -> Blender Z-up (x, -z, y) before seam welding/prefiltering
    V = np.stack([V_gltf[:, 0], -V_gltf[:, 2], V_gltf[:, 1]], axis=-1).astype(np.float32)

    q = np.round(V * 1e4).astype(np.int64)
    _, uniq_idx, inv = np.unique(q, axis=0, return_index=True, return_inverse=True)
    V = V[uniq_idx]
    F = inv[F]
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    return V, F


def _apply_pre_filter(V: np.ndarray, F: np.ndarray, mode: Optional[str]) -> tuple[np.ndarray, np.ndarray]:
    if not mode:
        return V, F

    centroids = V[F].mean(axis=1)
    if mode == "hearth_strip_flywheel":
        bmin = V.min(axis=0)
        bmax = V.max(axis=0)
        ext = np.maximum(bmax - bmin, 1e-6)
        fx = (centroids[:, 0] - bmin[0]) / ext[0]
        fz = (centroids[:, 2] - bmin[2]) / ext[2]
        drop_mask = (fx < 0.16) & (fz >= 0.20) & (fz <= 0.57)
    elif mode == "signal_hollow_crystal":
        r_xy = np.hypot(centroids[:, 0], centroids[:, 1])
        drop_mask = (centroids[:, 2] >= 0.255) & (centroids[:, 2] <= 0.398) & (r_xy < 0.078)
    else:
        raise ValueError(f"Unknown pre_filter mode: {mode}")

    removed = int(np.sum(drop_mask))
    if removed <= 50:
        raise RuntimeError(f"Expected >50 removed faces for pre_filter '{mode}', got {removed}")

    F_kept = F[~drop_mask]
    used_verts, inv = np.unique(F_kept.ravel(), return_inverse=True)
    V_kept = V[used_verts]
    F_reindexed = inv.reshape((-1, 3))
    print(f"  [pre_filter:{mode}] removed {removed} faces -> {len(F_reindexed)} remain", flush=True)
    return V_kept, F_reindexed


def _mesh_topology_stats(V: np.ndarray, F: np.ndarray) -> tuple[float, int, int]:
    v0, v1, v2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    signed_vol = float(np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2))) / 6.0)
    edges = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=0)
    _, ec = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    be = int(np.sum(ec == 1))
    nm = int(np.sum(ec > 2))
    return signed_vol, be, nm


def run_gpu_retopo(stems: Optional[set[str]] = None) -> None:
    """Run ComfyUI GPU solid dual-contouring + normal-flip-gated QEM on raw TRELLIS.2 GLBs."""
    import torch

    if not COMFY_ROOT.exists():
        raise FileNotFoundError(f"ComfyUI checkout missing at {COMFY_ROOT}")
    sys.path.insert(0, str(COMFY_ROOT))
    from comfy_extras.mesh3d.postprocess.qem_decimate import qem_simplify  # noqa: E402
    from comfy_extras.mesh3d.postprocess.remesh import remesh_narrow_band_dc  # noqa: E402

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU required for remesh_narrow_band_dc / qem_simplify")
    device = torch.device("cuda")
    CLEAN_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    specs = [s for s in ALL_TRELLIS_SPECS if not stems or s.stem in stems]
    print(f"[GPU-RETOPO] Running solid DC + FA-QEM on {len(specs)} TRELLIS.2 assets...", flush=True)
    for spec in specs:
        if not spec.glb_path.exists():
            raise FileNotFoundError(f"Missing raw GLB: {spec.glb_path}")
        t0 = time.time()
        V, F = _load_glb_blender_zup(spec.glb_path)
        V, F = _apply_pre_filter(V, F, spec.pre_filter)

        v_t = torch.from_numpy(V).to(device)
        f_t = torch.from_numpy(F).to(device)
        v_dc, f_dc, _ = remesh_narrow_band_dc(
            v_t,
            f_t,
            resolution=spec.resolution,
            band=spec.band,
            sign_mode="solid",
            fill=spec.fill,
            qef=True,
            project_back=spec.project_back,
            smooth_iters=spec.smooth_iters,
            drop_inverted_components=True,
            drop_enclosed_components=True,
        )
        v_q, f_q, _ = qem_simplify(v_dc, f_dc, target_faces=spec.target_faces)
        vn = v_q.cpu().numpy().astype(np.float32)
        fn = f_q.cpu().numpy().astype(np.int32)
        del v_t, f_t, v_dc, f_dc, v_q, f_q
        torch.cuda.empty_cache()

        vol, be, nm = _mesh_topology_stats(vn, fn)
        if be != 0 or nm != 0 or vol <= 0.0:
            raise RuntimeError(
                f"{spec.stem} failed watertightness gate: be={be}, nm={nm}, signed_vol={vol:.5f}"
            )
        np.savez(spec.npz_path, v=vn, f=fn)
        print(
            f"  [OK] {spec.stem:32s} raw={len(F):6d}f -> qem={len(fn):5d}f "
            f"vol={vol:.4f} be={be} nm={nm} ({time.time() - t0:.2f}s) -> {spec.npz_path.name}",
            flush=True,
        )


# ---------------------------------------------------------------------------
# Blender 5.3.0 Cycles PBR Baker + Backface QA (--bake-all)
# ---------------------------------------------------------------------------

def _extract_blender_image_rgba(img) -> np.ndarray:
    w, h = img.size[0], img.size[1]
    px = np.asarray(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    # Flip Blender bottom-up rows to standard top-down PNG image coordinates
    return px[::-1, :, :].copy()


def _save_baked_png(rgba: np.ndarray, out_path: Path, fallback_rgb: tuple[float, float, float] | None) -> None:
    """Save Blender image pixels (already in target colorspace: sRGB for sRGB bake targets, linear for Non-Color)."""
    from PIL import Image

    rgb = rgba[:, :, :3].copy()
    alpha = rgba[:, :, 3]
    unbaked = alpha < 0.5
    if np.any(unbaked):
        if fallback_rgb is None:
            valid = rgb[~unbaked]
            fill_val = valid.mean(axis=0) if len(valid) > 0 else np.array([0.35, 0.35, 0.35], dtype=np.float32)
        else:
            fill_val = np.asarray(fallback_rgb, dtype=np.float32)
        rgb[unbaked] = fill_val

    rgb_u8 = np.clip(np.round(rgb * 255.0), 0, 255).astype(np.uint8)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb_u8, mode="RGB").save(out_path, format="PNG")


def _count_raycast_back_hits(lo) -> tuple[int, int]:
    import bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    bm = bmesh.new()
    bm.from_mesh(lo.data)
    bm.normal_update()
    bvh = BVHTree.FromBMesh(bm)
    vs = np.array([v.co for v in bm.verts], dtype=np.float64)
    center = Vector(0.5 * (vs.min(axis=0) + vs.max(axis=0)))
    rad = float(np.linalg.norm(vs.max(axis=0) - vs.min(axis=0))) * 1.5

    front_hits = 0
    back_hits = 0
    grid_vals = np.linspace(-0.45, 0.45, 9)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx == 0 and dy == 0 and dz == 0:
                    continue
                dirv = Vector((dx, dy, dz)).normalized()
                u = dirv.orthogonal().normalized()
                w = dirv.cross(u).normalized()
                for a in grid_vals:
                    for b in grid_vals:
                        orig = center + dirv * rad + (u * float(a) + w * float(b)) * (rad * 0.7)
                        hit, nrm, _idx, _dist = bvh.ray_cast(orig, -dirv)
                        if hit is not None:
                            if nrm.dot(-dirv) > 0.0:
                                back_hits += 1
                            else:
                                front_hits += 1
    bm.free()
    return front_hits, back_hits


def _count_bvh_self_intersections(lo) -> int:
    """Count non-adjacent intersecting face pairs on the baked CleanMesh."""
    import bmesh
    from mathutils.bvhtree import BVHTree

    bm = bmesh.new()
    bm.from_mesh(lo.data)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    self_int = 0
    for i, j in bvh.overlap(bvh):
        if i >= j:
            continue
        vi = {v.index for v in bm.faces[i].verts}
        vj = {v.index for v in bm.faces[j].verts}
        if not (vi & vj):
            self_int += 1
    bm.free()
    return self_int


def _configure_blender_gpu_cycles(scene) -> None:
    import bpy

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        any_gpu = False
        for d in prefs.devices:
            d.use = d.type != "CPU"
            any_gpu = any_gpu or d.use
        if not any_gpu:
            scene.cycles.device = "CPU"
    except Exception:
        scene.cycles.device = "CPU"


def run_blender_bake_all(stems: Optional[set[str]] = None) -> None:
    """Bake 2048x2048 NormalDX/BaseColor/ORM maps, cache CleanMesh .blends, and render 4x4 QA."""
    import bmesh
    import bpy
    from mathutils import Vector
    from PIL import Image, ImageDraw, ImageFont

    sys.path.insert(0, str(REPO_ROOT / "tools"))
    import blender_ue_toolkit as toolkit  # noqa: E402

    specs = [s for s in ALL_TRELLIS_SPECS if not stems or s.stem in stems]
    print(f"[BAKE-ALL] Baking 2K DX PBR maps & clean .blends for {len(specs)} assets...", flush=True)

    qa_panels: list[tuple[str, Image.Image]] = []
    res = 2048

    for spec in specs:
        if not spec.glb_path.exists():
            raise FileNotFoundError(f"Missing raw GLB: {spec.glb_path}")
        if not spec.npz_path.exists():
            raise FileNotFoundError(f"Missing GPU retopo cache {spec.npz_path}. Run --gpu-retopo first.")

        raw_bc_path = spec.raw_dir / f"{spec.stem}_BaseColor.png"
        raw_ao_path = spec.raw_dir / f"{spec.stem}_AO.png"
        raw_rg_path = spec.raw_dir / f"{spec.stem}_Roughness.png"
        raw_mt_path = spec.raw_dir / f"{spec.stem}_Metallic.png"
        for p in (raw_bc_path, raw_ao_path, raw_rg_path, raw_mt_path):
            if not p.exists():
                raise FileNotFoundError(f"Missing raw extracted TRELLIS.2 texture: {p}")

        t0 = time.time()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        _configure_blender_gpu_cycles(sc)
        # Critical: Standard view_transform during bake so color management never skews data
        sc.view_settings.view_transform = "Standard"

        # 1. Load raw hi-res GLB (preserving embedded glTF OpenGL +Y normal map materials for Pass 1)
        bpy.ops.import_scene.gltf(filepath=str(spec.glb_path))
        not_exp = bpy.data.collections.get("glTF_not_exported")
        not_exp_objs = set(not_exp.objects) if not_exp else set()
        hi_objs = [
            o for o in bpy.data.objects
            if o.type == "MESH" and o not in not_exp_objs and not o.name.startswith("Icosphere")
        ]
        if not hi_objs:
            raise RuntimeError(f"No mesh objects in {spec.glb_path}")

        bpy.ops.object.select_all(action="DESELECT")
        for o in hi_objs:
            o.hide_set(False)
            o.hide_viewport = False
            o.select_set(True)
        bpy.context.view_layer.objects.active = hi_objs[0]
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        bpy.ops.object.convert(target="MESH")
        if len(hi_objs) > 1:
            bpy.ops.object.select_all(action="DESELECT")
            for o in hi_objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = hi_objs[0]
            bpy.ops.object.join()
        hi = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

        # 2. Load watertight solidified + FA-QEM CleanMesh (already in Blender Z-up)
        npz = np.load(spec.npz_path)
        V = npz["v"].astype(np.float32)
        F = npz["f"].astype(np.int32)
        me = bpy.data.meshes.new("CleanMesh")
        me.from_pydata(V.tolist(), [], F.tolist())
        me.update()
        lo = bpy.data.objects.new("CleanMesh", me)
        sc.collection.objects.link(lo)

        bm_chk = bmesh.new()
        bm_chk.from_mesh(lo.data)
        be = sum(1 for e in bm_chk.edges if e.is_boundary)
        nm = sum(1 for e in bm_chk.edges if not e.is_manifold)
        bm_chk.free()
        if be != 0 or nm != 0:
            raise RuntimeError(f"{spec.stem} loaded .npz non-watertight: be={be}, nm={nm}")

        bpy.ops.object.select_all(action="DESELECT")
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        bpy.ops.object.shade_smooth()
        while len(lo.data.uv_layers) > 0:
            lo.data.uv_layers.remove(lo.data.uv_layers[0])
        uv0 = lo.data.uv_layers.new(name="UVMap")
        uv0.active = True
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.008)
        bpy.ops.object.mode_set(mode="OBJECT")

        # 3. Configure Cycles GPU bake (dedicated unlinked BakeTargetMat avoids circular dependency!)
        sc.render.bake.use_selected_to_active = True
        sc.render.bake.cage_extrusion = 0.03
        sc.render.bake.max_ray_distance = 0.07
        sc.render.bake.margin = 16
        sc.render.bake.use_clear = True
        sc.cycles.use_denoising = False

        bake_mat = bpy.data.materials.new("BakeTargetMat")
        bake_mat.use_nodes = True
        bt_node = bake_mat.node_tree.nodes.new("ShaderNodeTexImage")
        bake_mat.node_tree.nodes.active = bt_node
        lo.data.materials.clear()
        lo.data.materials.append(bake_mat)

        def _run_bake(btype: str, target_img, samples: int, **kw) -> np.ndarray:
            sc.cycles.samples = samples
            bt_node.image = target_img
            bpy.ops.object.select_all(action="DESELECT")
            hi.select_set(True)
            lo.select_set(True)
            bpy.context.view_layer.objects.active = lo
            bpy.ops.object.bake(type=btype, **kw)
            return _extract_blender_image_rgba(target_img)

        bc_out, nx_out, orm_out = spec.tex_paths

        # Pass 1: DirectX Tangent-Space Normal (R=+X, G=-Y, B=+Z)
        img_nx = bpy.data.images.new("BakedNX", res, res, alpha=True)
        img_nx.colorspace_settings.name = "Non-Color"
        rgba_nx = _run_bake(
            "NORMAL",
            img_nx,
            samples=4,
            normal_space="TANGENT",
            normal_r="POS_X",
            normal_g="NEG_Y",
            normal_b="POS_Z",
        )
        _save_baked_png(rgba_nx, nx_out, fallback_rgb=(0.5, 0.5, 1.0))

        # Pass 2: BaseColor via Emission(Strength=1.0) bypass so metals never darken!
        bc_raw = bpy.data.images.load(str(raw_bc_path), check_existing=False)
        bc_raw.colorspace_settings.name = "sRGB"
        emit_mat = bpy.data.materials.new("HiEmitMat")
        emit_mat.use_nodes = True
        ent = emit_mat.node_tree
        ent.nodes.clear()
        e_out = ent.nodes.new("ShaderNodeOutputMaterial")
        e_em = ent.nodes.new("ShaderNodeEmission")
        e_em.inputs["Strength"].default_value = 1.0
        e_tex = ent.nodes.new("ShaderNodeTexImage")
        e_tex.image = bc_raw
        ent.links.new(e_tex.outputs["Color"], e_em.inputs["Color"])
        ent.links.new(e_em.outputs["Emission"], e_out.inputs["Surface"])
        hi.data.materials.clear()
        hi.data.materials.append(emit_mat)

        img_bc = bpy.data.images.new("BakedBC", res, res, alpha=True)
        img_bc.colorspace_settings.name = "sRGB"
        rgba_bc = _run_bake("EMIT", img_bc, samples=1)
        _save_baked_png(rgba_bc, bc_out, fallback_rgb=None)

        # Pass 3: Packed ORM (R=AO, G=Roughness, B=Metallic) via Emission bypass
        with (
            Image.open(raw_ao_path) as ia,
            Image.open(raw_rg_path) as ir,
            Image.open(raw_mt_path) as im,
        ):
            w_r, h_r = ir.size
            orm_arr = np.stack([
                np.asarray(ia.convert("L").resize((w_r, h_r), Image.Resampling.LANCZOS), dtype=np.uint8),
                np.asarray(ir.convert("L").resize((w_r, h_r), Image.Resampling.LANCZOS), dtype=np.uint8),
                np.asarray(im.convert("L").resize((w_r, h_r), Image.Resampling.LANCZOS), dtype=np.uint8),
            ], axis=-1)
        tmp_orm = CLEAN_CACHE_DIR / "_tmp_raw_orm.png"
        tmp_orm.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(orm_arr, mode="RGB").save(tmp_orm, format="PNG")
        orm_raw = bpy.data.images.load(str(tmp_orm), check_existing=False)
        orm_raw.colorspace_settings.name = "Non-Color"
        e_tex.image = orm_raw

        img_orm = bpy.data.images.new("BakedORM", res, res, alpha=True)
        img_orm.colorspace_settings.name = "Non-Color"
        rgba_orm = _run_bake("EMIT", img_orm, samples=1)
        _save_baked_png(rgba_orm, orm_out, fallback_rgb=(1.0, 0.72, 0.0))
        if tmp_orm.exists():
            tmp_orm.unlink()

        # 4. Write clean single-mesh .blend cache (0 material slots, zero stray scene datablocks)
        lo.data.materials.clear()
        spec.blend_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.data.libraries.write(filepath=str(spec.blend_path), datablocks={lo}, fake_user=False)

        # 5. Backface Raycast Audit + BVH Self-Intersection Check + Full-PBR Hot-Pink Backface QA Panel
        front_hits, back_hits = _count_raycast_back_hits(lo)
        self_int = _count_bvh_self_intersections(lo)
        if back_hits != 0:
            raise RuntimeError(f"{spec.stem} failed 26-dir backface raycast: back_hits={back_hits}")

        hi.hide_render = True
        qa_mat = toolkit._build_pbr_material_from_paths(f"QA_{spec.stem}", bc_out, nx_out, orm_out)
        # Overlay Backfacing -> hot pink on QA material
        qnt = qa_mat.node_tree
        qout = next(n for n in qnt.nodes if n.type == "OUTPUT_MATERIAL")
        qbsdf = next(n for n in qnt.nodes if n.type == "BSDF_PRINCIPLED")
        qgeo = qnt.nodes.new("ShaderNodeNewGeometry")
        qmix = qnt.nodes.new("ShaderNodeMixShader")
        qpink = qnt.nodes.new("ShaderNodeEmission")
        qpink.inputs["Color"].default_value = (1.0, 0.0, 0.65, 1.0)
        qpink.inputs["Strength"].default_value = 4.0
        for lk in list(qout.inputs["Surface"].links):
            qnt.links.remove(lk)
        qnt.links.new(qgeo.outputs["Backfacing"], qmix.inputs["Fac"])
        qnt.links.new(qbsdf.outputs["BSDF"], qmix.inputs[1])
        qnt.links.new(qpink.outputs["Emission"], qmix.inputs[2])
        qnt.links.new(qmix.outputs["Shader"], qout.inputs["Surface"])
        lo.data.materials.append(qa_mat)

        sc.view_settings.view_transform = "AgX"
        world = bpy.data.worlds.new("QAWorld")
        sc.world = world
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.16, 0.18, 0.21, 1.0)
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0

        bmin = V.min(axis=0)
        bmax = V.max(axis=0)
        center = Vector(0.5 * (bmin + bmax))
        diag = float(np.linalg.norm(bmax - bmin))
        for ln, off, en in (
            ("QA_Key", (-1.4, -1.8, 1.9), 220.0),
            ("QA_Fill", (1.6, -1.1, 1.0), 95.0),
            ("QA_Rim", (1.1, 1.8, 1.5), 130.0),
        ):
            ld = bpy.data.lights.new(ln, "AREA")
            ld.energy = en
            ld.size = max(diag * 1.4, 1.2)
            lobj = bpy.data.objects.new(ln, ld)
            lobj.location = center + Vector(off) * diag
            toolkit._point_at(lobj, center)
            sc.collection.objects.link(lobj)

        cd = bpy.data.cameras.new("QACam")
        cd.lens = 45.0
        cam = bpy.data.objects.new("QACam", cd)
        cam.location = center + Vector((-1.15, -1.55, 0.72)).normalized() * (diag * 1.95)
        toolkit._point_at(cam, center)
        sc.collection.objects.link(cam)
        sc.camera = cam

        panel_tmp = Path(f"/tmp/_qa_clean_{spec.stem}.png")
        sc.render.resolution_x = 512
        sc.render.resolution_y = 512
        sc.cycles.samples = 20
        sc.cycles.use_denoising = True
        sc.render.filepath = str(panel_tmp)
        bpy.ops.render.render(write_still=True)

        with Image.open(panel_tmp) as pim:
            panel_im = pim.convert("RGB")
        panel_tmp.unlink()
        arr = np.asarray(panel_im)
        pink_px = int(np.sum((arr[:, :, 0] > 210) & (arr[:, :, 1] < 50) & (arr[:, :, 2] > 120)))
        if pink_px != 0:
            raise RuntimeError(f"{spec.stem} failed hot-pink backface render check: pink_px={pink_px}")

        qa_panels.append((f"{spec.tex_prefix} ({len(F)}t)", panel_im))
        print(
            f"  [OK] {spec.stem:32s} tris={len(F):5d} front={front_hits:4d} "
            f"back_hits=0 self_int={self_int} pink_px=0 -> {spec.tex_prefix} ({time.time() - t0:.2f}s)",
            flush=True,
        )

    if len(qa_panels) > 0:
        cols = 4
        rows = (len(qa_panels) + cols - 1) // cols
        pw, ph = 512, 512
        pad = 10
        cap_h = 28
        grid = Image.new("RGB", (cols * pw + (cols + 1) * pad, rows * (ph + cap_h) + (rows + 1) * pad), (32, 35, 40))
        draw = ImageDraw.Draw(grid)
        try:
            font = ImageFont.truetype("/usr/share/fonts/noto/NotoSans-Bold.ttf", 15)
        except Exception:
            font = ImageFont.load_default()
        for idx, (label, pim) in enumerate(qa_panels):
            r, c = divmod(idx, cols)
            x0 = pad + c * (pw + pad)
            y0 = pad + r * (ph + cap_h + pad)
            grid.paste(pim, (x0, y0))
            draw.rectangle((x0, y0 + ph, x0 + pw, y0 + ph + cap_h), fill=(22, 24, 28))
            draw.text((x0 + 8, y0 + ph + 5), label, font=font, fill=(235, 232, 224))
        grid.save(QA_ALL16_PATH, format="PNG")
        print(f"[OK] Saved {cols}x{rows} clean retopo PBR QA sheet -> {QA_ALL16_PATH}", flush=True)


# ---------------------------------------------------------------------------
# Importable Helpers for Blender Model Builders
# ---------------------------------------------------------------------------

def load_clean_retopo_mesh(stem: str, name: str, col) -> object:
    """Append watertight CleanMesh + UVMap from clean_retopo/<stem>_clean.blend and verify be==0."""
    import bmesh
    import bpy
    from mathutils import Matrix

    sys.path.insert(0, str(REPO_ROOT / "tools"))
    import blender_ue_toolkit as toolkit  # noqa: E402

    spec = SPEC_BY_STEM.get(stem)
    blend_path = spec.blend_path if spec else (CLEAN_CACHE_DIR / f"{stem}_clean.blend")
    if not blend_path.exists():
        raise FileNotFoundError(
            f"Missing clean retopo cache {blend_path}. Run trellis_clean_retopo.py --gpu-retopo and --bake-all first."
        )

    with bpy.data.libraries.load(str(blend_path), link=False) as (_df, dt):
        dt.objects = ["CleanMesh"]
    obj = dt.objects[0]
    toolkit._link_exclusively(obj, col)
    obj.name = name
    obj.data.name = f"{name}_Mesh"
    obj.data.transform(obj.matrix_world)
    obj.matrix_world = Matrix.Identity(4)
    if len(obj.data.uv_layers) > 0:
        obj.data.uv_layers[0].name = "UVMap"
    obj.data.update()

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    be = sum(1 for e in bm.edges if e.is_boundary)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bm.free()
    if be != 0 or nm != 0:
        raise RuntimeError(f"Loaded {blend_path.name} ({name}) is not watertight: be={be}, nm={nm}")
    return obj


def find_dark_iron_uv(bc_path: Path, orm_path: Path) -> tuple[float, float]:
    """Select a clean dark-iron UV coordinate from baked BaseColor + ORM for bisected interior caps."""
    from PIL import Image

    with Image.open(bc_path) as ibc, Image.open(orm_path) as iorm:
        bc = np.asarray(ibc.convert("RGB"), dtype=np.float32) / 255.0
        orm = np.asarray(iorm.convert("RGB"), dtype=np.float32) / 255.0
    h, w, _ = bc.shape
    luma = 0.2126 * bc[:, :, 0] + 0.7152 * bc[:, :, 1] + 0.0722 * bc[:, :, 2]
    metal = orm[:, :, 2]
    # Prefer interior metallic dark iron pixels away from UV tile borders
    margin = max(min(h, w) // 32, 8)
    mask = np.zeros((h, w), dtype=bool)
    mask[margin : h - margin, margin : w - margin] = True
    cand = mask & (metal > 0.6) & (luma > 0.04) & (luma < 0.28)
    if np.any(cand):
        ys, xs = np.where(cand)
        best = int(np.argmin(np.abs(luma[ys, xs] - 0.14)))
        y_px, x_px = int(ys[best]), int(xs[best])
    else:
        ys, xs = np.where(mask)
        best = int(np.argmin(luma[ys, xs]))
        y_px, x_px = int(ys[best]), int(xs[best])
    u = (x_px + 0.5) / float(w)
    v = 1.0 - (y_px + 0.5) / float(h)
    return (float(u), float(v))


def audit_opaque_boundary_edges(obj, ignore_materials: Optional[set[str]] = None) -> int:
    """Count open boundary edges on opaque/TRELLIS faces (excluding intentional open glass sheets)."""
    import bmesh

    ignored_indices: set[int] = set()
    if ignore_materials:
        for idx, mat in enumerate(obj.data.materials):
            if mat is not None and mat.name in ignore_materials:
                ignored_indices.add(idx)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    open_opaque = 0
    for e in bm.edges:
        if e.is_boundary:
            if len(e.link_faces) == 1 and e.link_faces[0].material_index in ignored_indices:
                continue
            open_opaque += 1
    bm.free()
    return open_opaque


def _parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description="TRELLIS.2 watertight GPU retopo & Cycles PBR baker")
    p.add_argument("--gpu-retopo", action="store_true", help="Run ComfyUI GPU solid DC + FA-QEM (CUDA venv)")
    p.add_argument("--bake-all", action="store_true", help="Bake 2K NormalDX/BaseColor/ORM & QA (Blender)")
    p.add_argument("--stem", action="append", default=[], help="Optional asset stem filter (repeatable)")
    return p.parse_args(argv)


def main() -> int:
    args = _parse_args()
    stems = set(args.stem) if args.stem else None
    if args.gpu_retopo:
        run_gpu_retopo(stems=stems)
        return 0
    if args.bake_all:
        run_blender_bake_all(stems=stems)
        return 0
    raise SystemExit("Specify --gpu-retopo (CUDA venv) or --bake-all (Blender)")


if __name__ == "__main__":
    raise SystemExit(main())
