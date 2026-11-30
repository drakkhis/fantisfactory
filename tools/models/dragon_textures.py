#!/usr/bin/env python3
"""Mountain Dragon (Heroic Fantasy Creatures Vol 1) -> black-dragon UE-ready PBR set.

Inputs  : Unity textures extracted by tools/unity_unpack.py into build/unity_dragons/hfc1/
Outputs : build/unity_dragons/out/  (git-ignored: derived from licensed third-party art, never ship without publisher OK)
  T_FF_Dragon_BaseColor.png  2048 sRGB, black recolour
  T_FF_Dragon_NormalDX.png   2048, green flipped (Unity OpenGL -> UE DirectX)
  T_FF_Dragon_ORM.png        2048, R=AO G=Roughness B=Metallic
  T_FF_Dragon_Emissive.png   1024
"""
import glob, os, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
ROOT = '/mnt/Workspace/Antigravity/fantisfactory/build/unity_dragons'
SRC = glob.glob(f'{ROOT}/hfc1/Assets/*/Fantasy Lizards Pack/Mountain Dragon/Textures')[0]
OUT = f'{ROOT}/out'; os.makedirs(OUT, exist_ok=True)
S = 2048
def load(n): return Image.open(f'{SRC}/{n}')
def rs(im, mode=None):
    im = im.convert(mode) if mode else im
    return im.resize((S, S), Image.LANCZOS)

# --- BaseColor: black recolour keeping bone-pale teeth/claws and detail
bc = np.asarray(rs(load('T_MountainDragon_BaseColor.png'), 'RGB')).astype(np.float32) / 255
lum = (bc * [0.299, 0.587, 0.114]).sum(-1, keepdims=True)
mx, mn = bc.max(-1, keepdims=True), bc.min(-1, keepdims=True)
sat = (mx - mn) / np.maximum(mx, 1e-4)
bone = np.clip((lum - 0.42) * 6, 0, 1) * np.clip(1 - sat * 1.5, 0, 1) * 0.0 + np.clip((lum - 0.5) * 5, 0, 1)  # bright areas stay lighter
base = np.clip(lum ** 1.35 * 0.55, 0, 1) * np.array([0.92, 0.95, 1.08])        # dark, cool charcoal-black
base = base * (1 - 0.55 * bone) + bc * 0.75 * bone * 0.55 + base * 0.0
Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).save(f'{OUT}/T_FF_Dragon_BaseColor.png')

# --- Normal: flip green (OpenGL -> DirectX)
n = np.asarray(rs(load('T_MountainDragon_Normal.png'), 'RGB')).copy()
n[..., 1] = 255 - n[..., 1]
Image.fromarray(n).save(f'{OUT}/T_FF_Dragon_NormalDX.png')

# --- ORM: R=AO, G=Roughness(1-smoothness), B=Metallic
ao = np.asarray(rs(load('T_MountainDragon_Occlusion.png'), 'L'))
ms = np.asarray(rs(load('T_MountainDragon_MetallicSmoothness.tga'), 'RGBA'))
metal = ms[..., 0]
smooth = ms[..., 3]
print('metal mean %.1f max %d | smooth mean %.1f min %d max %d' % (metal.mean(), metal.max(), smooth.mean(), smooth.min(), smooth.max()))
rough = np.clip(255 - smooth.astype(np.int32), 40, 235).astype(np.uint8)   # keep inside 0.15-0.92 (no mirror / chalk)
Image.fromarray(np.dstack([ao, rough, metal])).save(f'{OUT}/T_FF_Dragon_ORM.png')

# --- Vanilla MM_Creature layout (matches TX_MantaMain_*): AOMasks R=AO ; Refl R=Metallic G=Roughness B=EmissiveMask, A=255
rgba = lambda r, g, b: np.dstack([r, g, b, np.full_like(r, 255)])
em_small = np.asarray(load('T_MountainDragon_Emissive.tga').convert('RGB').resize((S, S), Image.BILINEAR)).max(-1)
zero = np.zeros_like(ao)
Image.fromarray(rgba(ao, zero, zero)).save(f'{OUT}/T_FF_Dragon_AOMasks.png')
Image.fromarray(rgba(metal, rough, em_small)).save(f'{OUT}/T_FF_Dragon_Refl.png')

# --- Emissive (eyes)
Image.fromarray(np.asarray(load('T_MountainDragon_Emissive.tga').convert('RGB'))).save(f'{OUT}/T_FF_Dragon_Emissive.png')
print('wrote', os.listdir(OUT))
