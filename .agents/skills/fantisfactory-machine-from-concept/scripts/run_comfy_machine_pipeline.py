#!/usr/bin/env python3
"""
Headless ComfyUI REST API Runner for FantisFactory Single-Machine Pipeline.

Executes Phase 2 hands-free in two memory-safe stages:
  1. Clay Render (07_Clay_Image / Qwen Image 2.1) -> POST /free
  2. Coarse Mesh (TRELLIS.2 / VecShape / Blender Blockout GLB)
     -> VRAM_Debug -> Direct3D-V3 (1536^3, offload="disk", max_tokens=120k)
     -> Two-Stage QEM Decimation (500k -> target_faces)
     -> UltraTex 2048px UV + Dual-Pass PBR (Albedo + Metallic-Roughness)
     -> POST /free

Also supports `--validate-only` to verify every API prompt graph and installed
model/LoRA filename against live ComfyUI `/object_info` without running inference.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import shutil
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any

DEFAULT_COMFY_URL = "http://127.0.0.1:8188"
DEFAULT_INPUT_DIR = Path("/mnt/Workspace/Comfy-Desktop/ComfyUI-Shared/input")
DEFAULT_OUTPUT_DIR = Path("/mnt/Workspace/Comfy-Desktop/ComfyUI-Shared/output")
DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[4]

CLAY_PROMPT = (
    "Render the same subject in the same view as a sharply struck high-relief "
    "graphite-gray digital master in smooth polished resin, fully isolated against "
    "pure white. Every interlocking piece has strong independent relief. A deeply "
    "recessed narrow channel with a distinctly near-black floor separates adjacent "
    "parts. Sharply defined raised lips catch a bright highlight. Retain the actual "
    "width and path of each seam. Resolve tiny real features as crisp secondary relief. "
    "Keep the base of every fine contact dark, the sloping inner wall legible and the "
    "small crest clean. Separate scales, directional facial folds, engraved motifs and "
    "part edges wherever they appear. Follow the input structure closely. Preserve "
    "interruptions, variations and smooth spaces in the original. Hard raking key, "
    "strong local cavity occlusion, a little reflected light on the shaded sidewalls, "
    "strikingly readable fine detail. Matte monochrome graphite-gray clay, all paint "
    "and printed patterns removed. Keep each valley narrow and preserve its actual "
    "interruption points and corner radii. Preserve the tiniest intentionally shaped "
    "ridges, scales and recessed joins. Flat panel interiors and all unbroken curved "
    "surfaces have perfectly clean continuous shading. Grain-free digital studio render."
)

# Inputs representing user-chosen runtime files rather than fixed model dropdowns
DYNAMIC_COMBO_SKIP = {
    ("LoadImage", "image"),
    ("Direct3DV3LoadMesh", "mesh_file"),
    ("Direct3DV3LoadMesh", "path"),
}


def _http_json(url: str, data: dict[str, Any] | None = None, timeout: float = 30.0) -> Any:
    body = None
    headers = {}
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {err_body}") from exc


def get_system_dirs(base_url: str) -> tuple[Path, Path]:
    stats = _http_json(f"{base_url}/system_stats")
    argv = stats.get("system", {}).get("argv", [])
    in_dir, out_dir = DEFAULT_INPUT_DIR, DEFAULT_OUTPUT_DIR
    for idx, arg in enumerate(argv):
        if arg == "--input-directory" and idx + 1 < len(argv):
            in_dir = Path(argv[idx + 1])
        elif arg == "--output-directory" and idx + 1 < len(argv):
            out_dir = Path(argv[idx + 1])
    return in_dir, out_dir


def free_memory(base_url: str) -> None:
    _http_json(f"{base_url}/free", {"unload_models": True, "free_memory": True}, timeout=30.0)


def upload_image(base_url: str, image_path: Path) -> str:
    if not image_path.is_file():
        raise FileNotFoundError(f"Input image not found: {image_path}")
    boundary = f"----FantisComfy{uuid.uuid4().hex}"
    ctype = mimetypes.guess_type(str(image_path))[0] or "image/png"
    raw = image_path.read_bytes()

    parts = [
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="image"; filename="{image_path.name}"\r\n'
        f"Content-Type: {ctype}\r\n\r\n".encode("utf-8")
        + raw
        + b"\r\n",
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="type"\r\n\r\ninput\r\n'.encode("utf-8"),
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n'.encode("utf-8"),
        f"--{boundary}--\r\n".encode("utf-8"),
    ]
    body = b"".join(parts)
    req = urllib.request.Request(
        f"{base_url}/upload/image",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60.0) as resp:
            res = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Upload failed ({exc.code}): {exc.read().decode('utf-8', errors='replace')}") from exc

    name = res.get("name", image_path.name)
    subfolder = res.get("subfolder", "")
    return f"{subfolder}/{name}" if subfolder else name


def queue_and_wait(base_url: str, prompt_dict: dict[str, Any], poll_sec: float, timeout_sec: float) -> dict[str, Any]:
    client_id = str(uuid.uuid4())
    res = _http_json(f"{base_url}/prompt", {"prompt": prompt_dict, "client_id": client_id}, timeout=30.0)
    if res.get("node_errors"):
        raise RuntimeError(f"ComfyUI node validation error: {json.dumps(res['node_errors'], indent=2)}")
    prompt_id = res.get("prompt_id")
    if not prompt_id:
        raise RuntimeError(f"Missing prompt_id in /prompt response: {res}")

    print(f"  [QUEUE] prompt_id={prompt_id} queued ({len(prompt_dict)} nodes)...", flush=True)
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        try:
            hist = _http_json(f"{base_url}/history/{prompt_id}", timeout=60.0)
        except (TimeoutError, OSError, urllib.error.URLError) as exc:
            print(f"  [POLL-WARN] transient poll hiccup ({exc}); retrying...", flush=True)
            time.sleep(max(poll_sec, 3.0))
            continue
        if prompt_id in hist:
            rec = hist[prompt_id]
            status = rec.get("status", {})
            if status.get("status_str") == "error":
                raise RuntimeError(f"ComfyUI execution failed: {json.dumps(status, indent=2)}")
            if status.get("completed", True):
                print(f"  [DONE]  prompt_id={prompt_id} completed cleanly.", flush=True)
                return rec.get("outputs", {})
        time.sleep(poll_sec)

    raise TimeoutError(f"ComfyUI prompt {prompt_id} timed out after {timeout_sec:.0f}s")


def extract_output_file(outputs: dict[str, Any], node_id: str, output_dir: Path) -> Path:
    node_out = outputs.get(str(node_id), {})
    for bucket_name in ("3d", "images"):
        items = node_out.get(bucket_name)
        if isinstance(items, list) and items:
            item = items[0]
            sub = item.get("subfolder", "")
            fname = item.get("filename", "")
            p = (output_dir / sub / fname) if sub else (output_dir / fname)
            if p.exists():
                return p
    for items in node_out.values():
        if isinstance(items, list) and items and isinstance(items[0], dict) and "filename" in items[0]:
            item = items[0]
            sub = item.get("subfolder", "")
            fname = item.get("filename", "")
            p = (output_dir / sub / fname) if sub else (output_dir / fname)
            if p.exists():
                return p
    raise RuntimeError(f"Could not find saved file for node {node_id} in ComfyUI outputs: {node_out}")


def build_clay_prompt(
    concept_image_name: str,
    slug: str,
    seed: int = 56,
    steps: int = 25,
    resolution: int = 1536,
) -> dict[str, Any]:
    return {
        "1": {
            "class_type": "UNETLoader",
            "inputs": {"unet_name": "qwen_image_2.1_int8_convrot.safetensors", "weight_dtype": "default"},
        },
        "2": {
            "class_type": "CLIPLoader",
            "inputs": {"clip_name": "qwen3vl_8b_int8_convrot.safetensors", "type": "qwen_image", "device": "default"},
        },
        "3": {
            "class_type": "VAELoader",
            "inputs": {"vae_name": "qwen_image_2.1_vae_bf16.safetensors"},
        },
        "4": {
            "class_type": "QwenImage21Cache",
            "inputs": {"model": ["1", 0], "device": "auto", "dtype": "default"},
        },
        "10": {
            "class_type": "LoadImage",
            "inputs": {"image": concept_image_name},
        },
        "11": {
            "class_type": "TextEncodeQwenImage21",
            "inputs": {
                "clip": ["2", 0],
                "images.image_1": ["10", 0],
                "vae": ["3", 0],
                "prompt": CLAY_PROMPT,
                "negative_prompt": "",
                "resolution": int(resolution),
            },
        },
        "12": {
            "class_type": "KSampler",
            "inputs": {
                "model": ["4", 0],
                "positive": ["11", 0],
                "negative": ["11", 1],
                "latent_image": ["11", 2],
                "seed": int(seed),
                "steps": int(steps),
                "cfg": 1.0,
                "sampler_name": "euler",
                "scheduler": "simple",
                "denoise": 1.0,
            },
        },
        "13": {
            "class_type": "VAEDecode",
            "inputs": {"samples": ["12", 0], "vae": ["3", 0]},
        },
        "14": {
            "class_type": "SaveImage",
            "inputs": {"images": ["13", 0], "filename_prefix": f"clay/{slug}_clay"},
        },
    }


def _qem_decimate_inputs(mesh_ref: list[Any], target_faces: int) -> dict[str, Any]:
    return {
        "mesh": mesh_ref,
        "target_face_count": int(target_faces),
        "placement_mode": "qem",
        "placement_mode.line_quadric_weight": 1.0,
        "placement_mode.feature_edge_quadric_weight": 2.0,
        "placement_mode.feature_edge_min_dihedral_deg": 30.0,
        "placement_mode.clamp_v_to_edge": True,
    }


def build_mesh_pbr_prompt(
    concept_image_name: str,
    clay_image_name: str,
    slug: str,
    coarse: str = "trellis2",
    blockout_path: str = "",
    target_faces: int = 50000,
    seed: int = 42,
    steps: int = 16,
    max_tokens: int = 120000,
    start_from: str | None = None,
    albedo_only: bool = False,
    trellis_remesh: bool = False,
) -> dict[str, Any]:
    p: dict[str, Any] = {
        "10": {"class_type": "LoadImage", "inputs": {"image": concept_image_name}},
        "11": {"class_type": "LoadBackgroundRemovalModel", "inputs": {"bg_removal_name": "birefnet.safetensors"}},
        "12": {"class_type": "RemoveBackground", "inputs": {"bg_removal_model": ["11", 0], "image": ["10", 0]}},
        "20": {"class_type": "LoadImage", "inputs": {"image": clay_image_name}},
        "21": {"class_type": "RemoveBackground", "inputs": {"bg_removal_model": ["11", 0], "image": ["20", 0]}},
    }

    if coarse == "blockout":
        p["30"] = {"class_type": "Direct3DV3LoadMesh", "inputs": {"mesh_file": "none", "path": str(blockout_path)}}
        coarse_ref: list[Any] = ["30", 0]
        resolved_start = start_from or "1536"
    elif coarse == "vecshape":
        p["30"] = {"class_type": "VecShapeModelLoader", "inputs": {"model": "wushuang98/VecShape"}}
        p["31"] = {
            "class_type": "VecShapeImageToMesh",
            "inputs": {
                "vecshape_model": ["30", 0],
                "image": ["10", 0],
                "mask": ["12", 0],
                "seed": int(seed),
                "steps": 50,
                "guidance_scale": 5.0,
                "num_latents": 4096,
                "resolution": "512",
                "target_faces": 0,
                "fix_normals": True,
            },
        }
        p["39"] = {
            "class_type": "VRAM_Debug",
            "inputs": {"any_input": ["31", 0], "empty_cache": True, "gc_collect": True, "unload_all_models": True},
        }
        coarse_ref = ["39", 0]
        resolved_start = start_from or "512"
    elif coarse == "trellis2":
        p.update({
            "30": {
                "class_type": "ImageCropToMask",
                "inputs": {
                    "images": ["10", 0],
                    "masks": ["12", 0],
                    "width": 1024,
                    "height": 1024,
                    "pad_factor": 1.1,
                    "grow_mask": 0,
                    "background": "#000000",
                },
            },
            "31": {"class_type": "CLIPVisionLoader", "inputs": {"clip_name": "dino_v3_L_naf_fp32.safetensors"}},
            "32": {"class_type": "Trellis2Conditioning", "inputs": {"clip_vision_model": ["31", 0], "image": ["30", 0]}},
            "33": {"class_type": "UNETLoader", "inputs": {"unet_name": "trellis_2_int8_convrot.safetensors", "weight_dtype": "default"}},
            "34": {"class_type": "VAELoader", "inputs": {"vae_name": "trellis_2_shape_vae_bf16.safetensors"}},
            "35": {"class_type": "EmptyTrellis2LatentStructure", "inputs": {"batch_size": 1}},
            "36": {"class_type": "CFGOverride", "inputs": {"model": ["33", 0], "cfg": 1.0, "start_percent": 0.667, "end_percent": 1.0}},
            "37": {"class_type": "RescaleCFG", "inputs": {"model": ["36", 0], "multiplier": 0.7}},
            "38": {"class_type": "ModelSamplingSD3", "inputs": {"model": ["37", 0], "shift": 5.0}},
            "381": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["38", 0],
                    "positive": ["32", 0],
                    "negative": ["32", 1],
                    "latent_image": ["35", 0],
                    "seed": int(seed) + 14,
                    "steps": 12,
                    "cfg": 6.0,
                    "sampler_name": "euler",
                    "scheduler": "simple",
                    "denoise": 1.0,
                },
            },
            "382": {"class_type": "VaeDecodeStructureTrellis2", "inputs": {"samples": ["381", 0], "vae": ["34", 0], "resolution": "32"}},
            "383": {"class_type": "Trellis2ShapeStage", "inputs": {"positive": ["32", 0], "negative": ["32", 1], "voxel": ["382", 0]}},
            "384": {"class_type": "CFGOverride", "inputs": {"model": ["33", 0], "cfg": 1.0, "start_percent": 0.769, "end_percent": 1.0}},
            "385": {"class_type": "RescaleCFG", "inputs": {"model": ["384", 0], "multiplier": 0.5}},
            "386": {
                "class_type": "KSampler",
                "inputs": {
                    "model": ["385", 0],
                    "positive": ["383", 0],
                    "negative": ["383", 1],
                    "latent_image": ["383", 2],
                    "seed": int(seed),
                    "steps": 6,
                    "cfg": 6.0,
                    "sampler_name": "euler",
                    "scheduler": "simple",
                    "denoise": 1.0,
                },
            },
            "387": {"class_type": "VaeDecodeShapeTrellis", "inputs": {"samples": ["386", 0], "vae": ["34", 0]}},
        })
        last_trellis = ["387", 0]
        if trellis_remesh:
            remesh_params = {
                "resolution": 512,
                "sign_mode": "solid",
                "sign_mode.fill": 20.0,
                "sign_mode.qef": False,
                "band": 1.0,
                "project_back": 0.0,
                "fix_poles": False,
                "smooth_iters": 0,
                "drop_small_components": 0.01,
                "precluster_max_verts": 20000000,
            }
            p["388"] = {"class_type": "RemeshMesh", "inputs": {"mesh": last_trellis, **remesh_params}}
            p["389"] = {"class_type": "RemeshMesh", "inputs": {"mesh": ["388", 0], **remesh_params}}
            last_trellis = ["389", 0]
        p["39"] = {
            "class_type": "VRAM_Debug",
            "inputs": {"any_input": last_trellis, "empty_cache": True, "gc_collect": True, "unload_all_models": True},
        }
        coarse_ref = ["39", 0]
        resolved_start = start_from or "512"
    else:
        raise ValueError(f"Unsupported coarse mode: {coarse}")

    # Direct3D-V3 High-Poly Sculpt + UltraTex 2K Dual-Pass PBR
    p.update({
        "40": {
            "class_type": "Direct3DV3ModelLoader",
            "inputs": {"model": "Direct3D-V3-INT8", "precision": "auto", "offload": "disk", "image_encoder": "auto"},
        },
        "41": {
            "class_type": "Direct3DV3RefineMesh",
            "inputs": {
                "direct3d_model": ["40", 0],
                "image": ["20", 0],
                "coarse_mesh": coarse_ref,
                "mask": ["21", 0],
                "resolution": "1536",
                "start_from": str(resolved_start),
                "seed": int(seed),
                "steps": int(steps),
                "guidance_scale": 4.0,
                "target_faces": 2000000,
                "max_tokens": int(max_tokens),
                "mc_threshold": -1.0,
            },
        },
        "42": {"class_type": "SaveGLB", "inputs": {"mesh": ["41", 0], "filename_prefix": f"FantisFactory/{slug}/highpoly/{slug}_high"}},
        "50": {"class_type": "DecimateMesh", "inputs": _qem_decimate_inputs(["41", 0], 500000)},
        "51": {"class_type": "DecimateMesh", "inputs": _qem_decimate_inputs(["50", 0], target_faces)},
        "52": {"class_type": "UTXUnwrapMeshUVV25", "inputs": {"mesh": ["51", 0], "atlas_size": 2048, "uv_mode": "comfy_gpu", "padding": 8}},
        "53": {
            "class_type": "UTXPrepareTextureV25",
            "inputs": {
                "mesh": ["52", 0],
                "reference": ["10", 0],
                "mask": ["12", 0],
                "alignment": "front",
                "mask_polarity": "foreground",
                "normal_mode": "auto_smooth",
                "normal_view_resolution": 1024,
                "camera_fit": "native_mesh_fit",
                "image_margin_percent": 2,
                "image_padding_pixels": 8,
                "reference_zoom": 1.0,
            },
        },
        "60": {"class_type": "UNETLoader", "inputs": {"unet_name": "flux-2-klein-base-9b-fp8.safetensors", "weight_dtype": "default"}},
        "61": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_8b_fp8mixed.safetensors", "type": "flux2", "device": "default"}},
        "62": {"class_type": "VAELoader", "inputs": {"vae_name": "flux2-vae.safetensors"}},
        "63": {"class_type": "UTXTextEncode", "inputs": {"clip": ["61", 0], "text": ""}},
        "64": {"class_type": "UTXTextEncode", "inputs": {"clip": ["61", 0], "text": ""}},
        "65": {
            "class_type": "UTXGenerateTextureViewsV23",
            "inputs": {
                "source": ["53", 0],
                "model": ["60", 0],
                "vae": ["62", 0],
                "positive": ["63", 0],
                "negative": ["64", 0],
                "lora_name": "ultratex_flux2.safetensors",
                "lora_strength": 1.0,
                "decoder_name": "ultratex_flux2_decoder.pt",
                "task": "albedo",
                "view_resolution": 1024,
                "view_count": 10,
                "seed": 0,
                "steps": 25,
                "guidance": 4.0,
                "denoise": 1.0,
                "sparse_retention": 0.2,
                "extra_angle_mode": "guided",
                "extra_denoise": 0.55,
                "extra_steps": 16,
                "tiled_decode": True,
            },
        },
    })

    baker_inputs: dict[str, Any] = {
        "albedo_setup": ["65", 3],
        "albedo_views": ["65", 0],
        "texture_size": 2048,
        "completion": "surface_fill",
        "upscale_mode": "fast_detail",
        "device": "auto",
    }
    if not albedo_only:
        p["66"] = {
            "class_type": "UTXGenerateTextureViewsV23",
            "inputs": {
                "source": ["53", 0],
                "model": ["60", 0],
                "vae": ["62", 0],
                "positive": ["63", 0],
                "negative": ["64", 0],
                "lora_name": "ultratex_flux2_mr.safetensors",
                "lora_strength": 1.0,
                "decoder_name": "ultratex_flux2_decoder.pt",
                "task": "mr",
                "view_resolution": 1024,
                "view_count": 10,
                "seed": 0,
                "steps": 16,
                "guidance": 4.0,
                "denoise": 1.0,
                "sparse_retention": 0.2,
                "extra_angle_mode": "guided",
                "extra_denoise": 0.55,
                "extra_steps": 12,
                "tiled_decode": True,
            },
        }
        baker_inputs["mr_setup"] = ["66", 3]
        baker_inputs["mr_views"] = ["66", 0]

    p["67"] = {"class_type": "UTXFastSurfaceTextureBaker", "inputs": baker_inputs}
    p["70"] = {"class_type": "SaveGLB", "inputs": {"mesh": ["67", 0], "filename_prefix": f"FantisFactory/{slug}/{slug}_textured_50k"}}
    p["71"] = {"class_type": "SaveImage", "inputs": {"images": ["67", 2], "filename_prefix": f"FantisFactory/{slug}/maps/{slug}_BaseColor"}}
    if not albedo_only:
        p["72"] = {"class_type": "SaveImage", "inputs": {"images": ["67", 3], "filename_prefix": f"FantisFactory/{slug}/maps/{slug}_Roughness"}}
        p["73"] = {"class_type": "SaveImage", "inputs": {"images": ["67", 4], "filename_prefix": f"FantisFactory/{slug}/maps/{slug}_Metallic"}}

    return p


def _combo_options(spec: Any) -> list[Any] | None:
    if not isinstance(spec, list) or not spec:
        return None
    if isinstance(spec[0], list):
        return spec[0]
    if spec[0] == "COMBO" and len(spec) > 1 and isinstance(spec[1], dict) and "options" in spec[1]:
        return spec[1]["options"]
    return None


def validate_graph_against_server(name: str, graph: dict[str, Any], obj_cache: dict[str, Any], base_url: str) -> list[str]:
    errors: list[str] = []
    class_types = {n["class_type"] for n in graph.values()}
    for ct in sorted(class_types - set(obj_cache)):
        try:
            obj_cache.update(_http_json(f"{base_url}/object_info/{ct}", timeout=10.0))
        except Exception as exc:
            errors.append(f"[{name}] Missing class_type {ct!r} on ComfyUI server: {exc}")

    for nid, node in graph.items():
        ct = node["class_type"]
        info = obj_cache.get(ct)
        if not info:
            errors.append(f"[{name}] node {nid}: unknown class_type {ct!r}")
            continue
        inputs = node.get("inputs", {})
        req = info.get("input", {}).get("required", {})
        opt = info.get("input", {}).get("optional", {})

        # Check links first
        for k, v in inputs.items():
            if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str) and isinstance(v[1], int):
                src_id, src_slot = v
                if src_id not in graph:
                    errors.append(f"[{name}] node {nid} ({ct}).{k}: missing source node {src_id!r}")
                    continue
                src_ct = graph[src_id]["class_type"]
                src_info = obj_cache.get(src_ct)
                if src_info and src_slot >= len(src_info.get("output", [])):
                    errors.append(f"[{name}] node {nid} ({ct}).{k}: invalid output slot {src_slot} on {src_id} ({src_ct})")

        # Validate required + V3 DynamicCombo + V3 AutoGrow
        for rkey, rspec in req.items():
            head = rspec[0] if isinstance(rspec, list) and rspec else None
            if head == "COMFY_AUTOGROW_V3":
                if not any(k.startswith(f"{rkey}.") for k in inputs):
                    errors.append(f"[{name}] node {nid} ({ct}): missing AUTOGROW input {rkey}.*")
            elif head == "COMFY_DYNAMICCOMBO_V3":
                if rkey not in inputs:
                    errors.append(f"[{name}] node {nid} ({ct}): missing DynamicCombo key {rkey!r}")
                    continue
                sel = inputs[rkey]
                opts = rspec[1].get("options", []) if len(rspec) > 1 else []
                opt_match = next((o for o in opts if o.get("key") == sel), None)
                if opt_match is None:
                    errors.append(f"[{name}] node {nid} ({ct}).{rkey}: invalid DynamicCombo option {sel!r}")
                else:
                    sub_req = opt_match.get("inputs", {}).get("required", {})
                    for sk, sspec in sub_req.items():
                        full_k = f"{rkey}.{sk}"
                        if full_k not in inputs:
                            errors.append(f"[{name}] node {nid} ({ct}): missing DynamicCombo sub-input {full_k!r}")
                        else:
                            allowed = _combo_options(sspec)
                            val = inputs[full_k]
                            if allowed is not None and not isinstance(val, list) and val not in allowed:
                                errors.append(f"[{name}] node {nid} ({ct}).{full_k}: {val!r} not in {allowed}")
            else:
                if rkey not in inputs:
                    errors.append(f"[{name}] node {nid} ({ct}): missing required input {rkey!r}")
                elif (ct, rkey) not in DYNAMIC_COMBO_SKIP:
                    allowed = _combo_options(rspec)
                    val = inputs[rkey]
                    if allowed is not None and not isinstance(val, list) and val not in allowed:
                        errors.append(f"[{name}] node {nid} ({ct}).{rkey}: {val!r} not in installed options ({len(allowed)} entries)")

        for okey, ospec in opt.items():
            if okey in inputs and (ct, okey) not in DYNAMIC_COMBO_SKIP:
                allowed = _combo_options(ospec)
                val = inputs[okey]
                if allowed is not None and not isinstance(val, list) and val not in allowed:
                    errors.append(f"[{name}] node {nid} ({ct}).{okey}: {val!r} not in installed options")

    return errors


def run_validate_only(base_url: str) -> int:
    stats = _http_json(f"{base_url}/system_stats", timeout=10.0)
    print(f"[INFO] Connected to ComfyUI v{stats.get('system', {}).get('comfyui_version', '?')} at {base_url}")
    variants = {
        "clay": build_clay_prompt("example.png", "smoke"),
        "trellis2_raw": build_mesh_pbr_prompt("example.png", "clay.png", "smoke", coarse="trellis2", trellis_remesh=False),
        "trellis2_remesh": build_mesh_pbr_prompt("example.png", "clay.png", "smoke", coarse="trellis2", trellis_remesh=True),
        "vecshape": build_mesh_pbr_prompt("example.png", "clay.png", "smoke", coarse="vecshape"),
        "blockout": build_mesh_pbr_prompt("example.png", "clay.png", "smoke", coarse="blockout", blockout_path="/tmp/blockout.glb"),
    }
    obj_cache: dict[str, Any] = {}
    all_errors = 0
    for vname, graph in variants.items():
        errs = validate_graph_against_server(vname, graph, obj_cache, base_url)
        if errs:
            all_errors += len(errs)
            for e in errs:
                print(f"[FAIL] {e}", file=sys.stderr)
        else:
            print(f"[PASS] {vname:18s}: {len(graph)} nodes verified against live /object_info & installed models")
    return 0 if all_errors == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Headless ComfyUI API pipeline for FantisFactory machines.")
    parser.add_argument("--validate-only", action="store_true", help="Validate API graphs and model dropdowns against live ComfyUI without running GPU inference.")
    parser.add_argument("--url", default=DEFAULT_COMFY_URL, help=f"ComfyUI base URL (default: {DEFAULT_COMFY_URL}).")
    parser.add_argument("--slug", default=None, help="Machine slug, e.g. arcane_smelter.")
    parser.add_argument("--concept", type=Path, default=None, help="Full-color concept art PNG path.")
    parser.add_argument("--clay", type=Path, default=None, help="Existing clay PNG (used when --stage mesh).")
    parser.add_argument("--skip-clay", action="store_true", help="Skip Clay render and feed --concept directly to Direct3D-V3.")
    parser.add_argument("--coarse", choices=("trellis2", "vecshape", "blockout"), default="trellis2", help="Coarse 3D generator or blockout mesh (default: trellis2).")
    parser.add_argument("--trellis-remesh", action="store_true", help="Run dual solid RemeshMesh after TRELLIS.2 before Direct3D-V3.")
    parser.add_argument("--blockout", type=Path, default=None, help="Blender blockout GLB/OBJ path (required for --coarse blockout).")
    parser.add_argument("--stage", choices=("clay", "mesh", "all"), default="all", help="Which ComfyUI stage(s) to execute (default: all).")
    parser.add_argument(
        "--tex-faces",
        "--target-faces",
        dest="tex_faces",
        type=int,
        default=50000,
        help="Clean mesh face count sent into UltraTex UV + painting (default: 50000; preserves gears/cages).",
    )
    parser.add_argument("--max-tokens", type=int, default=120000, help="Direct3D-V3 max_tokens (default: 120000).")
    parser.add_argument("--steps", type=int, default=16, help="Direct3D-V3 sampling steps (default: 16).")
    parser.add_argument("--seed", type=int, default=42, help="Coarse/Direct3D-V3 random seed (default: 42).")
    parser.add_argument("--clay-seed", type=int, default=56, help="Qwen Image 2.1 clay seed (default: 56).")
    parser.add_argument("--clay-steps", type=int, default=25, help="Qwen Image 2.1 clay steps (default: 25).")
    parser.add_argument("--clay-res", type=int, default=1536, help="Qwen Image 2.1 resolution (default: 1536).")
    parser.add_argument("--start-from", default=None, choices=("512", "1024", "1536"), help="Direct3D-V3 start_from stage override.")
    parser.add_argument("--albedo-only", action="store_true", help="Skip Metallic-Roughness UltraTex pass.")
    parser.add_argument("--out-manifest", type=Path, default=None, help="JSON output summary path.")
    parser.add_argument("--poll-sec", type=float, default=3.0, help="History poll interval in seconds.")
    parser.add_argument("--timeout-sec", type=float, default=2400.0, help="Per-stage timeout in seconds.")
    args = parser.parse_args()

    if args.validate_only:
        return run_validate_only(args.url.rstrip("/"))

    if not args.slug or not args.concept:
        parser.error("--slug and --concept are required unless --validate-only is specified.")
    if args.coarse == "blockout" and not args.blockout:
        parser.error("--blockout <path> is required when --coarse blockout is selected.")
    if args.blockout and not args.blockout.is_file():
        raise FileNotFoundError(f"Blockout mesh not found: {args.blockout}")

    base_url = args.url.rstrip("/")
    _in_dir, out_dir = get_system_dirs(base_url)

    print(f"=== FantisFactory ComfyUI Pipeline :: {args.slug} (stage={args.stage}, coarse={args.coarse}) ===")
    free_memory(base_url)

    concept_name = upload_image(base_url, args.concept)
    print(f"[UPLOAD] Concept image -> ComfyUI input/{concept_name}")

    result: dict[str, Any] = {
        "slug": args.slug,
        "coarse": args.coarse,
        "concept_input": str(args.concept.resolve()),
    }

    clay_local_path: Path | None = args.clay
    if args.stage in ("clay", "all") and not args.skip_clay:
        print("\n=== [Stage 1/2] Generating Clay Relief Image (Qwen Image 2.1) ===")
        clay_prompt = build_clay_prompt(concept_name, args.slug, seed=args.clay_seed, steps=args.clay_steps, resolution=args.clay_res)
        clay_outs = queue_and_wait(base_url, clay_prompt, args.poll_sec, args.timeout_sec)
        clay_local_path = extract_output_file(clay_outs, "14", out_dir)
        result["clay_png"] = str(clay_local_path)
        print(f"[OUT] Clay PNG -> {clay_local_path}")
        print("[FREE] Unloading Qwen Image 2.1 before 3D generation...")
        free_memory(base_url)

    if args.stage in ("mesh", "all"):
        print(f"\n=== [Stage 2/2] Running {args.coarse} -> Direct3D-V3 -> UltraTex PBR ===")
        if args.skip_clay:
            clay_name = concept_name
        elif clay_local_path is not None:
            clay_name = upload_image(base_url, clay_local_path)
            result["clay_png"] = str(clay_local_path)
        else:
            raise ValueError("Pass --clay <png>, run --stage all, or pass --skip-clay.")

        mesh_prompt = build_mesh_pbr_prompt(
            concept_image_name=concept_name,
            clay_image_name=clay_name,
            slug=args.slug,
            coarse=args.coarse,
            blockout_path=str(args.blockout.resolve()) if args.blockout else "",
            target_faces=args.tex_faces,
            seed=args.seed,
            steps=args.steps,
            max_tokens=args.max_tokens,
            start_from=args.start_from,
            albedo_only=args.albedo_only,
            trellis_remesh=args.trellis_remesh,
        )
        mesh_outs = queue_and_wait(base_url, mesh_prompt, args.poll_sec, args.timeout_sec)
        textured_glb = str(extract_output_file(mesh_outs, "70", out_dir))
        result["highpoly_glb"] = str(extract_output_file(mesh_outs, "42", out_dir))
        result["textured_glb"] = textured_glb
        result["lowpoly_glb"] = textured_glb
        result["basecolor_png"] = str(extract_output_file(mesh_outs, "71", out_dir))
        if not args.albedo_only:
            result["roughness_png"] = str(extract_output_file(mesh_outs, "72", out_dir))
            result["metallic_png"] = str(extract_output_file(mesh_outs, "73", out_dir))

        print("[FREE] Unloading Direct3D-V3 & UltraTex models cleanly...")
        free_memory(base_url)
        utx_cache = out_dir / ".ultratex_cache"
        if utx_cache.is_dir():
            for child in utx_cache.iterdir():
                try:
                    if child.is_dir():
                        shutil.rmtree(child, ignore_errors=True)
                    else:
                        child.unlink(missing_ok=True)
                except OSError:
                    pass
            print(f"[FREE] Cleared UltraTex spill cache ({utx_cache}).")

    manifest_path = args.out_manifest or (
        DEFAULT_REPO_ROOT / "pipeline" / "ai_refinement" / "temp" / f"{args.slug}_comfy_outputs.json"
    )
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"\n[OK] Saved ComfyUI output manifest -> {manifest_path}")
    print(json.dumps(result, indent=2))

    if "textured_glb" in result:
        camel = "".join(part.capitalize() for part in args.slug.split("_"))
        print("\n=== Next Step: Phase 3 Blender Decimate + Cycles High->Low Bake ===")
        print("# Note: use --target-faces 50000 for High-Poly Hero vehicles/Direct3D heroes, 25000 for intricate hero machines, 12000 for simple boxy machines, 5000 for spammable props.")
        mr_flags = (
            f"--roughness {result['roughness_png']} --metallic {result['metallic_png']}"
            if "roughness_png" in result
            else ""
        )
        print(
            "/usr/bin/blender --background --python-exit-code 1 --python \\\n"
            "  .agents/skills/fantisfactory-machine-from-concept/scripts/bake_direct3d_pbr_maps.py -- \\\n"
            f"  --high {result['highpoly_glb']} \\\n"
            f"  --textured {result['textured_glb']} \\\n"
            f"  --basecolor {result['basecolor_png']} {mr_flags} \\\n"
            "  --target-faces 50000 \\\n"
            f"  --out-tex-dir assets/textures/custom/{args.slug} \\\n"
            f"  --tex-prefix T_FF_{camel} --mat-name M_FF_{camel} \\\n"
            f"  --out-blend pipeline/ai_refinement/clean_retopo/{args.slug}_baked.blend \\\n"
            f"  --qa-render assets/qa_renders/QA_{args.slug}_baked.png"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
