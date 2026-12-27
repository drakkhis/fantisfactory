# Concept Prompting, Blockout vs. Concept & ComfyUI CLI Guide

Choose the cleanest input strategy and run Phase 1–2 hands-free via [`../scripts/run_comfy_machine_pipeline.py`](../scripts/run_comfy_machine_pipeline.py).

> **Shared ComfyUI Directories on This System:**
> - **Inputs:** `/mnt/Workspace/Comfy-Desktop/ComfyUI-Shared/input/`
> - **Outputs:** `/mnt/Workspace/Comfy-Desktop/ComfyUI-Shared/output/`
> - **Interactive UI Workflows (optional fallback):** `/mnt/Workspace/Comfy-Desktop/ComfyUI-Installs/Test/ComfyUI/user/default/workflows/PixelArtistry/Direct3D-V3-Linux/`

---

## 1. Choosing Your ComfyUI Input Strategy

| Strategy | CLI Mode / Workflow | Input Requirements | Best For | Dimension & Port Accuracy |
| :--- | :--- | :--- | :--- | :--- |
| **Path A: Concept-First** | `--coarse trellis2` (default) or `--coarse vecshape` (`07` -> `08_FantisFactory_PBR.json`) | Single clean 3/4 concept PNG | Most machines: industrial brass/iron (`trellis2` raw) or organic carved stone/wood (`vecshape`), with port hoods added in Phase 4 | Approximated; rescaled to target `X × Y × Z` in Phase 4 |
| **Path B: Blockout-First (Strict Ports)** | `--coarse blockout --blockout <glb>` (`07` -> `09_FantisFactory_Blockout_PBR.json`) | Exact-dimension Blender blockout `.glb`/`.obj` (`Z=0` grounded, ports framed) + clean concept PNG | Multi-port machines (`Assembler`, `Manufacturer`, `Refinery`, `Foundry`) where belt/pipe/power bays must stay exact | **Locked:** Direct3D-V3 refines directly around your blockout voxel hull |
| **Path C: Orthographic Turnaround** | `03_Multiview.json` -> decimate + UltraTex | Clean `front`, `back`, `left`, `right`, `top` PNGs with **zero** ruler lines/text | Custom concept turnaround sheets without perspective distortion | High relative `X:Y:Z` fidelity; rescale to exact meters in Phase 4 |

---

## 2. Phase 1A — Concept Art Prompt Template (`image-generator`)

When generating concept art for a machine before 3D conversion, keep the prompt strictly optimized for 3D reconstruction:

```text
3D game asset concept render of a single <Tier aesthetic, e.g. "Tier 1 hammered wrought-iron and fired clay-brick"> fantasy-industrial <Machine Name & Role, e.g. "Stone Bloomery ore smelter">, matching <FantisFactory Tier material palette: weathered oak timber frame, dark riveted wrought iron, masonry brick chimney flues, oxidized copper pipes, warm glowing furnace embers>.
Composition: isolated single complete machine centered with generous margin against a flat pure white #FFFFFF studio background, elevated 3/4 isometric-perspective studio view showing front, side, and roof clearly. Include <e.g. one recessed conveyor intake arch on the front, tall stone chimney stack, sturdy corner plinths>.
Lighting & Finish: soft even studio lighting, crisp surface separation between stone, metal, and wood, subtle ambient occlusion, stylized-realistic Satisfactory PBR game asset quality.
Strict negatives: NO text, NO labels, NO numbers, NO measurement arrows, NO blueprint grids, NO people, NO terrain/floor environment, NO vignette shadows, NO FICSIT orange sci-fi plastic.
```

Save output to `assets/concepts/<tier>/<machine_slug>_concept.png`, inspect via `read_file`, and confirm:
- No cropped chimneys/roofs/feet.
- Pure uniform background so `BiRefNet` cuts cleanly.
- Zero text, ruler marks, or dimension lines.

---

## 3. Headless ComfyUI API CLI Recipes (`run_comfy_machine_pipeline.py`)

### A. Dry-Run Schema & Model Check (Zero GPU)
```bash
.venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/run_comfy_machine_pipeline.py \
  --validate-only
```

### B. Standard Hard-Surface Machine (Clay -> TRELLIS.2 -> Direct3D-V3 -> 50k UltraTex PBR)
```bash
.venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/run_comfy_machine_pipeline.py \
  --slug <machine_slug> \
  --concept assets/concepts/<tier>/<machine_slug>_concept.png \
  --coarse trellis2 \
  --tex-faces 50000
```

### C. Organic / Carved Stone / Arcane Prop (Clay -> VecShape -> Direct3D-V3 -> 50k UltraTex PBR)
```bash
.venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/run_comfy_machine_pipeline.py \
  --slug <prop_slug> \
  --concept assets/concepts/<tier>/<prop_slug>_concept.png \
  --coarse vecshape \
  --tex-faces 50000
```

### D. Exact-Dimension Blender Blockout Machine (Clay -> Blockout GLB -> Direct3D-V3 -> 50k UltraTex PBR)
*(Export the blockout from Blender with `bpy.ops.export_scene.gltf(..., export_format="GLB")` — Blender's default glTF Y-up export aligns directly with Direct3D-V3.)*
```bash
.venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/run_comfy_machine_pipeline.py \
  --slug <machine_slug> \
  --concept assets/concepts/<tier>/<machine_slug>_concept.png \
  --coarse blockout \
  --blockout pipeline/ai_refinement/blockouts/<machine_slug>_blockout.glb \
  --tex-faces 50000
```

### E. Re-Running Only Mesh/PBR with an Existing Clay Image (or Skipping Clay)
```bash
# Reuse existing clay render:
.venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/run_comfy_machine_pipeline.py \
  --slug <machine_slug> \
  --concept assets/concepts/<tier>/<machine_slug>_concept.png \
  --clay /mnt/Workspace/Comfy-Desktop/ComfyUI-Shared/output/clay/<machine_slug>_clay_00001_.png \
  --stage mesh --coarse trellis2 --tex-faces 50000

# Skip Clay when studio concept art already sculpts sharply without softness:
.venv/bin/python .agents/skills/fantisfactory-machine-from-concept/scripts/run_comfy_machine_pipeline.py \
  --slug <machine_slug> \
  --concept assets/concepts/<tier>/<machine_slug>_concept.png \
  --skip-clay --coarse trellis2 --tex-faces 50000
```

---

## 4. Poly Budget & Memory Discipline (RTX 5060 Ti 16 GB / 32 GB RAM)

1. **Keep ComfyUI at `50,000` (`--tex-faces`), decimate final LOD0 in Blender:** Crushing `2M -> 10k` inside ComfyUI before UltraTex destroys gear teeth, pipes, and open cages before UV/texture baking. Let UltraTex paint the crisp `50,000`-face mesh once, then tune your exact LOD0 face count in Blender's `bake_direct3d_pbr_maps.py --target-faces`:
   - **`40,000–50,000`** (High-Poly Hero Tier): hero vehicles, landmarks, and centerpiece Direct3D-V3 sculpts with UE5 auto-LODs.
   - **`25,000`** (`<= 28k` w/ ports): intricate open-frame hero machines (gears, cages, exposed piping — vanilla Satisfactory machines run `21.8k–44.5k` tris with UE5 auto-LODs).
   - **`10,000–12,000`**: standard enclosed boxy buildings / Keep / Spire tiers.
   - **`3,500–5,000`**: small spammable props, chests, and logistics.
2. **Roughness floor (`--roughness-min 64` = `0.25`):** Dark wrought-iron/brass metallic passes from UltraTex can dip near `0.05–0.12` roughness, making un-HDRI'd areas look mirror-black; clamping to `[64, 245]` keeps rich metallic highlights readable outdoors and in UE5.
3. **Sequential `/free` flushes:** `run_comfy_machine_pipeline.py` automatically calls `POST http://127.0.0.1:8188/free` before Clay, after Clay (~25 GB Qwen Image 2.1), and after Direct3D-V3/UltraTex so `systemd-oomd` never kills ComfyUI and RTX 5060 Ti VRAM is 100% clean before Phase 3 Cycles baking.
