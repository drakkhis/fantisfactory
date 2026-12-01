#!/usr/bin/env python3
"""
Phase 2: Headless ComfyUI 3D refinement client.

Submits rendered base-mesh view(s) (+ optional depth-locked SDXL stylization pass)
to a local ComfyUI server, downloads the generated high-poly GLB mesh, and triggers
/free immediately afterward so full GPU VRAM is released for Blender Cycles baking.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import signal
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any

import requests
from PIL import Image

COMFY_LAUNCH_SCRIPT = Path("/mnt/Workspace/Comfy-Desktop/launch_comfyui.sh")
COMFY_LOG_PATH = Path("/mnt/Workspace/Comfy-Desktop/ComfyUI-Installs/Test/logs/headless_baker.log")
SCRIPT_DIR = Path(__file__).resolve().parent
GLOBAL_WORKFLOWS_DIR = Path("/mnt/Workspace/AI/mesh-detail-baker/workflows")

ENGINE_WORKFLOWS = {
    "trellis2": "trellis2_single_api.json",
    "pixal3d": "pixal3d_single_api.json",
    "pixal3d-mv": "pixal3d_multiview_api.json",
    "hunyuan3d": "hunyuan3d_v21_api.json",
}


def _find_workflow(name_or_path: str) -> Path:
    p = Path(name_or_path)
    if p.is_file():
        return p.resolve()
    local_wf = SCRIPT_DIR / "workflows" / name_or_path
    if local_wf.is_file():
        return local_wf.resolve()
    if name_or_path == "trellis2_single_api.json" and (SCRIPT_DIR / "comfy_workflow_api.json").is_file():
        return (SCRIPT_DIR / "comfy_workflow_api.json").resolve()
    global_wf = GLOBAL_WORKFLOWS_DIR / name_or_path
    if global_wf.is_file():
        return global_wf.resolve()
    raise FileNotFoundError(f"Could not locate workflow JSON: {name_or_path}")


def is_comfy_alive(base_url: str, timeout: float = 3.0) -> dict[str, Any] | None:
    try:
        r = requests.get(f"{base_url.rstrip('/')}/system_stats", timeout=timeout)
        if r.status_code == 200:
            return r.json()
    except requests.RequestException:
        return None
    return None


def start_comfy_headless(base_url: str, wait_seconds: int = 120) -> subprocess.Popen[bytes]:
    if not COMFY_LAUNCH_SCRIPT.is_file():
        raise RuntimeError(f"ComfyUI launch script not found: {COMFY_LAUNCH_SCRIPT}")
    COMFY_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    log_f = COMFY_LOG_PATH.open("ab")
    print(f"[INFO] Starting ComfyUI headless via {COMFY_LAUNCH_SCRIPT} (log: {COMFY_LOG_PATH})")
    proc = subprocess.Popen(
        [str(COMFY_LAUNCH_SCRIPT)],
        stdout=log_f,
        stderr=subprocess.STDOUT,
        start_new_session=True,
        env=os.environ.copy(),
    )
    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"ComfyUI exited early with code {proc.returncode}. Check {COMFY_LOG_PATH}")
        if is_comfy_alive(base_url, timeout=2.0):
            print("[OK] ComfyUI server is ready.")
            return proc
        time.sleep(1.5)
    raise TimeoutError(f"Timed out waiting {wait_seconds}s for ComfyUI on {base_url}")


def stop_comfy_process(proc: subprocess.Popen[bytes] | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        proc.wait(timeout=15)
        print("[OK] Stopped temporary ComfyUI headless server.")
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            pass


def free_comfy_vram(base_url: str) -> bool:
    url = f"{base_url.rstrip('/')}/free"
    try:
        r = requests.post(url, json={"unload_models": True, "free_memory": True}, timeout=30)
        if r.status_code == 200:
            print("[OK] Released ComfyUI VRAM via /free (unload_models=true, free_memory=true).")
            return True
        print(f"[WARN] ComfyUI /free returned HTTP {r.status_code}: {r.text}", file=sys.stderr)
        return False
    except requests.RequestException as exc:
        print(f"[WARN] Failed to call ComfyUI /free: {exc}", file=sys.stderr)
        return False


def upload_image(base_url: str, image_path: Path, upload_name: str) -> str:
    url = f"{base_url.rstrip('/')}/upload/image"
    with image_path.open("rb") as f:
        files = {"image": (upload_name, f, "image/png")}
        data = {"overwrite": "true", "type": "input"}
        r = requests.post(url, files=files, data=data, timeout=60)
    r.raise_for_status()
    payload = r.json()
    return payload.get("name", upload_name)


def submit_and_wait(base_url: str, prompt_graph: dict[str, Any], timeout: int = 900) -> dict[str, Any]:
    url = base_url.rstrip("/")
    resp = requests.post(f"{url}/prompt", json={"prompt": prompt_graph}, timeout=60)
    if resp.status_code != 200:
        raise RuntimeError(f"ComfyUI /prompt rejected workflow (HTTP {resp.status_code}): {resp.text}")
    body = resp.json()
    if body.get("node_errors"):
        raise RuntimeError(f"ComfyUI node validation errors: {json.dumps(body['node_errors'], indent=2)}")
    prompt_id = body["prompt_id"]
    print(f"[INFO] Submitted ComfyUI prompt_id={prompt_id}")

    deadline = time.monotonic() + timeout
    last_log = 0.0
    while time.monotonic() < deadline:
        hr = requests.get(f"{url}/history/{prompt_id}", timeout=30)
        hr.raise_for_status()
        hist = hr.json()
        if prompt_id in hist:
            entry = hist[prompt_id]
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                msgs = status.get("messages", [])
                raise RuntimeError(f"ComfyUI execution failed:\n{json.dumps(msgs, indent=2)}")
            if status.get("completed", False) or entry.get("outputs"):
                return entry
        now = time.monotonic()
        if now - last_log > 15.0:
            print(f"[INFO] Waiting for ComfyUI prompt_id={prompt_id}...")
            last_log = now
        time.sleep(1.5)

    raise TimeoutError(f"ComfyUI prompt {prompt_id} did not complete within {timeout}s")


def download_output_file(base_url: str, item: dict[str, Any], dest: Path) -> Path:
    params = urllib.parse.urlencode(
        {
            "filename": item["filename"],
            "subfolder": item.get("subfolder", ""),
            "type": item.get("type", "output"),
        }
    )
    r = requests.get(f"{base_url.rstrip('/')}/view?{params}", timeout=120)
    r.raise_for_status()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(r.content)
    return dest


def _extract_first_output(history_entry: dict[str, Any], key: str) -> dict[str, Any]:
    outputs = history_entry.get("outputs", {})
    for node_out in outputs.values():
        items = node_out.get(key)
        if items:
            return items[0]
    raise RuntimeError(f"No '{key}' output found in ComfyUI history: {json.dumps(outputs, indent=2)}")


def _lock_alpha_on_black(orig_path: Path, stylized_path: Path, out_path: Path) -> Path:
    """Composite stylized RGB back through the original Blender render's exact alpha mask onto #000000."""
    orig = Image.open(orig_path).convert("RGBA")
    stylized = Image.open(stylized_path).convert("RGB")
    if stylized.size != orig.size:
        stylized = stylized.resize(orig.size, Image.Resampling.LANCZOS)
    alpha = orig.getchannel("A")
    black = Image.new("RGB", orig.size, (0, 0, 0))
    locked_rgb = Image.composite(stylized, black, alpha)
    locked_rgba = locked_rgb.convert("RGBA")
    locked_rgba.putalpha(alpha)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    locked_rgba.save(out_path)
    return out_path


def _infer_depth_path(beauty_path: Path) -> Path | None:
    stem = beauty_path.stem
    if stem.endswith("_render"):
        cand = beauty_path.with_name(stem[:-7] + "_depth.png")
        return cand if cand.is_file() else None
    if "_view_" in stem:
        cand = beauty_path.with_name(stem.replace("_view_", "_depth_") + ".png")
        return cand if cand.is_file() else None
    return None


def _run_stylize_pass(
    base_url: str,
    beauty_path: Path,
    depth_path: Path,
    out_path: Path,
    prompt_text: str,
    negative_text: str | None,
    seed: int,
    denoise: float,
    depth_strength: float,
    timeout: int,
) -> Path:
    wf_path = _find_workflow("sdxl_depth_stylize_api.json")
    graph = json.loads(wf_path.read_text(encoding="utf-8"))

    b_name = upload_image(base_url, beauty_path, f"ai_ref_b_{beauty_path.name}")
    d_name = upload_image(base_url, depth_path, f"ai_ref_d_{depth_path.name}")

    graph["3"]["inputs"]["image"] = b_name
    graph["4"]["inputs"]["image"] = d_name
    graph["5"]["inputs"]["text"] = prompt_text
    if negative_text:
        graph["6"]["inputs"]["text"] = negative_text
    graph["8"]["inputs"]["strength"] = float(depth_strength)
    graph["9"]["inputs"]["seed"] = int(seed)
    graph["9"]["inputs"]["denoise"] = float(denoise)
    graph["11"]["inputs"]["filename_prefix"] = f"ai_refinement/stylized_{beauty_path.stem}"

    hist = submit_and_wait(base_url, graph, timeout=timeout)
    item = _extract_first_output(hist, "images")
    raw_stylized = out_path.with_name(out_path.stem + "_raw" + out_path.suffix)
    download_output_file(base_url, item, raw_stylized)
    _lock_alpha_on_black(beauty_path, raw_stylized, out_path)
    raw_stylized.unlink(missing_ok=True)
    print(f"[OK] Stylized + alpha-locked view -> {out_path}")
    return out_path


def _attach_trellis_texture_nodes(graph: dict[str, Any], seed: int) -> None:
    """Optionally wire Trellis2 texture generation + PaintMesh before SaveGLB."""
    g = graph
    g["90"] = {
        "class_type": "VAELoader",
        "inputs": {"vae_name": "trellis_2_texture_vae_bf16.safetensors"},
    }
    g["91"] = {
        "class_type": "Trellis2TextureStage",
        "inputs": {
            "positive": ["19", 0],
            "negative": ["19", 1],
            "shape_latent": ["20", 0],
        },
    }
    g["92"] = {
        "class_type": "KSampler",
        "inputs": {
            "model": ["1", 0],
            "positive": ["91", 0],
            "negative": ["91", 1],
            "latent_image": ["91", 2],
            "seed": int(seed) + 1,
            "steps": 12,
            "cfg": 1.0,
            "sampler_name": "euler",
            "scheduler": "normal",
            "denoise": 1.0,
        },
    }
    g["93"] = {
        "class_type": "VaeDecodeTextureTrellis",
        "inputs": {
            "samples": ["92", 0],
            "vae": ["90", 0],
            "shape_subdivides": ["21", 1],
        },
    }
    g["94"] = {
        "class_type": "PaintMesh",
        "inputs": {
            "mesh": ["22", 0],
            "voxel_colors": ["93", 0],
        },
    }
    g["23"]["inputs"]["mesh"] = ["94", 0]


def _resolve_multiview_paths(args: argparse.Namespace) -> dict[str, Path]:
    if args.front and args.left and args.back and args.right:
        return {
            "front": Path(args.front).resolve(),
            "left": Path(args.left).resolve(),
            "back": Path(args.back).resolve(),
            "right": Path(args.right).resolve(),
        }
    if args.views_dir:
        vdir = Path(args.views_dir).resolve()
        views: dict[str, Path] = {}
        for side in ("front", "left", "back", "right"):
            matches = sorted(vdir.glob(f"*_view_{side}.png"))
            if not matches:
                raise FileNotFoundError(f"Missing *_view_{side}.png in {vdir}")
            views[side] = matches[0]
        return views
    raise ValueError("Multiview mode requires either --views-dir or all of --front --left --back --right")


def main() -> int:
    parser = argparse.ArgumentParser(description="Submit render(s) to local ComfyUI 3D refinement pipeline")
    parser.add_argument("--input", default=None, help="Single input render PNG")
    parser.add_argument("--depth", default=None, help="Depth PNG matching --input (used with --prompt)")
    parser.add_argument("--views-dir", default=None, help="Directory with *_view_{front,left,back,right}.png")
    parser.add_argument("--front", default=None)
    parser.add_argument("--left", default=None)
    parser.add_argument("--back", default=None)
    parser.add_argument("--right", default=None)
    parser.add_argument("--prompt", default=None, help="Optional style prompt for SDXL Depth ControlNet pre-pass")
    parser.add_argument("--negative-prompt", default=None)
    parser.add_argument("--no-stylize", action="store_true", help="Skip SDXL stylization even if --prompt is given")
    parser.add_argument("--denoise", type=float, default=0.62)
    parser.add_argument("--depth-strength", type=float, default=0.85)
    parser.add_argument(
        "--engine",
        choices=("trellis2", "pixal3d", "pixal3d-mv", "hunyuan3d"),
        default="trellis2",
    )
    parser.add_argument("--resolution", type=int, choices=(1024, 1536), default=1024)
    parser.add_argument("--with-textures", action="store_true", help="Also decode TRELLIS/Pixal3D vertex colors")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workflow", default=None, help="Custom ComfyUI API workflow JSON override")
    parser.add_argument("--out", required=True, help="Output high-poly GLB path")
    parser.add_argument("--comfy-url", default="http://127.0.0.1:8188")
    parser.add_argument("--auto-start", action="store_true", help="Launch ComfyUI headless if not running")
    parser.add_argument("--stop-if-started", action="store_true", help="Stop ComfyUI if auto-started")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()

    out_glb = Path(args.out).resolve()
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    started_proc: subprocess.Popen[bytes] | None = None
    stats = is_comfy_alive(args.comfy_url)
    if stats is None:
        if args.auto_start:
            started_proc = start_comfy_headless(args.comfy_url)
        else:
            print(
                f"[ERROR] ComfyUI is not running on {args.comfy_url}.\n"
                f"Start it with:\n  {COMFY_LAUNCH_SCRIPT}\n"
                f"Or re-run with --auto-start.",
                file=sys.stderr,
            )
            return 2

    try:
        is_mv = args.engine == "pixal3d-mv"
        use_stylize = bool(args.prompt) and not args.no_stylize

        if is_mv:
            views = _resolve_multiview_paths(args)
            active_views: dict[str, Path] = {}
            if use_stylize:
                for idx, (side, vpath) in enumerate(views.items()):
                    dpath = _infer_depth_path(vpath)
                    if dpath is None:
                        raise FileNotFoundError(f"Could not find matching depth PNG for {vpath}")
                    styl_out = out_glb.with_name(f"{out_glb.stem}_stylized_{side}.png")
                    active_views[side] = _run_stylize_pass(
                        args.comfy_url,
                        vpath,
                        dpath,
                        styl_out,
                        args.prompt,
                        args.negative_prompt,
                        args.seed + idx,
                        args.denoise,
                        args.depth_strength,
                        args.timeout,
                    )
                free_comfy_vram(args.comfy_url)
            else:
                active_views = views
        else:
            if not args.input:
                raise ValueError("--input <render.png> is required for single-view engines.")
            in_path = Path(args.input).resolve()
            if not in_path.is_file():
                raise FileNotFoundError(f"Input render not found: {in_path}")
            if use_stylize:
                dpath = Path(args.depth).resolve() if args.depth else _infer_depth_path(in_path)
                if dpath is None or not dpath.is_file():
                    print(
                        "[WARN] --prompt supplied without a valid --depth PNG; skipping SDXL stylization.",
                        file=sys.stderr,
                    )
                    active_single = in_path
                else:
                    styl_out = out_glb.with_name(f"{out_glb.stem}_stylized.png")
                    active_single = _run_stylize_pass(
                        args.comfy_url,
                        in_path,
                        dpath,
                        styl_out,
                        args.prompt,
                        args.negative_prompt,
                        args.seed,
                        args.denoise,
                        args.depth_strength,
                        args.timeout,
                    )
                    free_comfy_vram(args.comfy_url)
            else:
                active_single = in_path

        wf_path = _find_workflow(args.workflow or ENGINE_WORKFLOWS[args.engine])
        graph = copy.deepcopy(json.loads(wf_path.read_text(encoding="utf-8")))

        if is_mv:
            slot_nodes = {"front": "50", "left": "60", "back": "70", "right": "80"}
            for side, nid in slot_nodes.items():
                up_name = upload_image(args.comfy_url, active_views[side], f"ai_ref_{out_glb.stem}_{side}.png")
                graph[nid]["inputs"]["image"] = up_name
        else:
            up_name = upload_image(args.comfy_url, active_single, f"ai_ref_{out_glb.stem}_input.png")
            if args.engine == "hunyuan3d":
                graph["2"]["inputs"]["image"] = up_name
            else:
                if "5" in graph and graph["5"].get("class_type") == "LoadImage":
                    graph["5"]["inputs"]["image"] = up_name
                else:
                    for node in graph.values():
                        if node.get("class_type") == "LoadImage":
                            node["inputs"]["image"] = up_name
                            break

        for node in graph.values():
            ctype = node.get("class_type")
            if ctype == "KSampler":
                node["inputs"]["seed"] = int(args.seed)
            elif ctype == "Trellis2UpsampleStage":
                node["inputs"]["target_resolution"] = int(args.resolution)
            elif ctype == "SaveGLB":
                node["inputs"]["filename_prefix"] = f"ai_refinement/{out_glb.stem}"

        if args.with_textures and args.engine in ("trellis2", "pixal3d", "pixal3d-mv"):
            _attach_trellis_texture_nodes(graph, args.seed)

        hist = submit_and_wait(args.comfy_url, graph, timeout=args.timeout)
        glb_item = _extract_first_output(hist, "3d")
        download_output_file(args.comfy_url, glb_item, out_glb)
        print(f"[OK] Saved refined high-poly mesh ({out_glb.stat().st_size / (1024*1024):.2f} MB) -> {out_glb}")
        return 0
    finally:
        free_comfy_vram(args.comfy_url)
        if args.stop_if_started and started_proc is not None:
            stop_comfy_process(started_proc)


if __name__ == "__main__":
    raise SystemExit(main())
