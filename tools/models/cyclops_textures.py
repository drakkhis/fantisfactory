#!/usr/bin/env python3
"""Cyclops (Heroic Fantasy Creatures Full Pack Vol 1) -> UE5 MM_Creature PBR texture set.

Inputs  : Unity textures in /mnt/Work/Unity Projects/My project/Assets/HeroicFantasyCreaturesFullPackVol1/
          Must Have Fantasy Villains Pack/Cyclops/Textures/
Outputs : build/unity_cyclops/out/ (git-ignored: derived from licensed third-party art)
  T_FF_Cyclops_BaseColor.png  2048 sRGB, original Cyclops colors preserved
  T_FF_Cyclops_NormalDX.png   2048, Green channel inverted (Unity OpenGL -> UE DirectX)
  T_FF_Cyclops_AOMasks.png    2048 RGBA, R=AO G=0 B=0 A=255 (vanilla MM_Creature layout)
  T_FF_Cyclops_Refl.png       2048 RGBA, R=Metallic G=Roughness B=0 A=255 (vanilla MM_Creature layout)
  T_FF_Cyclops_ORM.png        2048 RGB, R=AO G=Roughness B=Metallic (for Blender QA preview)
"""
import os
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

SRC = (
    "/mnt/Work/Unity Projects/My project/Assets/"
    "HeroicFantasyCreaturesFullPackVol1/Must Have Fantasy Villains Pack/Cyclops/Textures"
)
OUT = "/mnt/Workspace/Antigravity/fantisfactory/build/unity_cyclops/out"
os.makedirs(OUT, exist_ok=True)
SIZE = 2048


def load_resized(filename: str, mode: str) -> Image.Image:
    im = Image.open(os.path.join(SRC, filename)).convert(mode)
    if im.size != (SIZE, SIZE):
        im = im.resize((SIZE, SIZE), Image.LANCZOS)
    return im


def main() -> None:
    # 1. BaseColor: preserve original Cyclops colors verbatim
    bc = load_resized("T_Cyclops_BaseColor.png", "RGB")
    bc.save(os.path.join(OUT, "T_FF_Cyclops_BaseColor.png"))

    # 2. Normal: Unity OpenGL (+Y up) -> UE5 DirectX (+Y down): flip Green channel
    normal = np.asarray(load_resized("T_Cyclops_Normal.png", "RGB")).copy()
    normal[..., 1] = 255 - normal[..., 1]
    Image.fromarray(normal).save(os.path.join(OUT, "T_FF_Cyclops_NormalDX.png"))

    # 3. Occlusion + MetallicSmoothness -> Roughness & MM_Creature packed maps
    ao = np.asarray(load_resized("T_Cyclops_Occlusion.png", "L"))
    ms = np.asarray(load_resized("T_Cyclops_MetallicSmoothness.tga", "RGBA"))
    metal = ms[..., 0]
    smooth = ms[..., 3]
    # Keep roughness inside [0.16, 0.92] so skin/cloth never looks wet-mirror or flat-chalk
    rough = np.clip(255 - smooth.astype(np.int32), 40, 235).astype(np.uint8)
    print(
        f"Cyclops PBR stats | metal mean={metal.mean():.1f} max={metal.max()} | "
        f"smooth mean={smooth.mean():.1f} -> rough mean={rough.mean():.1f} [{rough.min()}..{rough.max()}] | "
        f"ao mean={ao.mean():.1f}"
    )

    Image.fromarray(np.dstack([ao, rough, metal])).save(os.path.join(OUT, "T_FF_Cyclops_ORM.png"))

    zero = np.zeros_like(ao)
    alpha = np.full_like(ao, 255)
    Image.fromarray(np.dstack([ao, zero, zero, alpha])).save(os.path.join(OUT, "T_FF_Cyclops_AOMasks.png"))
    Image.fromarray(np.dstack([metal, rough, zero, alpha])).save(os.path.join(OUT, "T_FF_Cyclops_Refl.png"))

    print("Wrote Cyclops textures to", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
