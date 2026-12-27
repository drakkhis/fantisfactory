#!/usr/bin/env python3
"""
Resumable sequential High-Poly ComfyUI batch runner for all 25 Guild Shop decor props.
Runs Clay (Qwen Image 2.1) -> /free -> TRELLIS.2 + Direct3D-V3 (2M) -> 50k QEM + UltraTex PBR -> /free
for every concept image found under assets/concepts/shop/prop_*_concept.{jpg,png},
skipping any slug whose output JSON & GLB/PBR files already exist.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CONCEPT_DIR = REPO_ROOT / "assets" / "concepts" / "shop"
TEMP_DIR = REPO_ROOT / "pipeline" / "ai_refinement" / "temp"
RUNNER = REPO_ROOT / ".agents" / "skills" / "fantisfactory-machine-from-concept" / "scripts" / "run_comfy_machine_pipeline.py"
PYTHON = REPO_ROOT / ".venv" / "bin" / "python"

# Ordered list of all 25 Guild Shop props across Packs 1-5
ALL_SLUGS = [
    # Pack 1 — Guild Square & Town Commons
    "prop_stone_well",
    "prop_guild_notice_board",
    "prop_market_stall",
    "prop_courtyard_bench",
    "prop_guild_signpost",
    # Pack 2 — Quarry, Mine & Smithy Yard
    "prop_ore_stone_cart",
    "prop_anvil_quench",
    "prop_firewood_rack",
    "prop_quarry_winch",
    "prop_coal_bunker",
    # Pack 3 — Guild Garrison & Training Yard
    "prop_training_dummy",
    "prop_archery_target",
    "prop_weapon_rack",
    "prop_sentry_bell",
    "prop_wall_shield",
    # Pack 4 — Dragon Trophies & Sky-Hunter Relics
    "prop_dragon_head_trophy",
    "prop_dragon_skull_pedestal",
    "prop_dragon_claw_urn",
    "prop_sky_spyglass",
    "prop_dragon_tapestry",
    # Pack 5 — Alchemist's Sanctum & Arcane Study
    "prop_potion_cabinet",
    "prop_grimoire_lectern",
    "prop_celestial_orrery",
    "prop_arcane_crystal_plinth",
    "prop_alchemical_cauldron",
]


def _is_done(slug: str) -> bool:
    meta_path = TEMP_DIR / f"{slug}_comfy_outputs.json"
    if not meta_path.is_file():
        return False
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        for key in ("highpoly_glb", "textured_glb", "basecolor_png", "roughness_png", "metallic_png"):
            p = data.get(key)
            if not p or not Path(p).is_file():
                return False
        return True
    except Exception:
        return False


def _find_concept(slug: str) -> Path | None:
    for ext in (".png", ".jpg", ".jpeg"):
        p = CONCEPT_DIR / f"{slug}_concept{ext}"
        if p.is_file():
            return p
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="Optional subset of slugs to run")
    ap.add_argument("--tex-faces", type=int, default=50000)
    ap.add_argument("--watch-rounds", type=int, default=3, help="Re-scan concept dir up to N passes for newly added concepts")
    args = ap.parse_args()

    slugs = args.only if args.only else ALL_SLUGS
    t0 = time.time()
    failures: list[str] = []

    for rnd in range(1, args.watch_rounds + 1):
        ran_any = False
        for slug in slugs:
            if _is_done(slug):
                continue
            concept = _find_concept(slug)
            if concept is None:
                continue
            ran_any = True
            print(f"\n==================== [{slug}] (round {rnd}) ====================", flush=True)
            t_item = time.time()
            cmd = [
                str(PYTHON),
                str(RUNNER),
                "--slug", slug,
                "--concept", str(concept),
                "--coarse", "trellis2",
                "--tex-faces", str(args.tex_faces),
            ]
            rc = subprocess.run(cmd, cwd=str(REPO_ROOT)).returncode
            dt = time.time() - t_item
            if rc != 0 or not _is_done(slug):
                print(f"[FAIL] {slug} failed (rc={rc}) after {dt:.1f}s", flush=True)
                failures.append(slug)
            else:
                print(f"[OK] {slug} completed in {dt:.1f}s", flush=True)
        if not ran_any:
            break

    done_cnt = sum(1 for s in slugs if _is_done(s))
    missing_concepts = [s for s in slugs if _find_concept(s) is None]
    print(f"\n[SUMMARY] Done={done_cnt}/{len(slugs)} in {(time.time()-t0)/60.0:.1f} min | missing_concepts={len(missing_concepts)} | failures={failures}", flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
