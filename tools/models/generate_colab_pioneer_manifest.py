#!/usr/bin/env python3
"""
Generate the UE5 import manifest (assets/packs/manifests/ue_import_manifest_pioneer_colab.json)
for the 4 Colab Direct3D-V3 + UltraTex Full-Body Outfits, 14 Hero Helmets, 18 shared-graph
opaque PBR materials (strictly maintaining the 5-ShaderMapHash invariant with
bUsedWithSkeletalMesh=True!), and 28 updated Keep Wardrobe helmet icons.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_OUT = REPO_ROOT / "assets" / "packs" / "manifests" / "ue_import_manifest_pioneer_colab.json"

OUTFITS = [
    ("Apprentice", "SK_FF_Outfit_Apprentice_Body", "M_FF_Outfit_Apprentice", "T_FF_Outfit_Apprentice"),
    ("Artificer", "SK_FF_Outfit_Artificer_Body", "M_FF_Outfit_Artificer", "T_FF_Outfit_Artificer"),
    ("Knight", "SK_FF_Outfit_Knight_Body", "M_FF_Outfit_Knight", "T_FF_Outfit_Knight"),
    ("Archmage", "SK_FF_Outfit_Archmage_Body", "M_FF_Outfit_Archmage", "T_FF_Outfit_Archmage"),
]

HELMETS = [
    "ApprenticeHood",
    "WayfarerGoggles",
    "FoundryVisor",
    "GuildmasterCrown",
    "KnightGreathelm",
    "ArchmageHat",
    "DragonHornHelm",
    "TankardCap",
    "HoundHood",
    "FamiliarCatHood",
    "SolsticeHood",
    "EnvoyScarf",
    "FounderCrest",
    "ScholarCirclet",
]

# Unique-UV hero sculpts still use the exact same shared 5-sampler opaque ShaderMapHash
# (macro variation strength set to 0.0 so baked UltraTex maps stay crisp & un-tinted).
HERO_SCULPT_ANTI_TILING = {
    "MacroScaleA": 0.0015,
    "MacroScaleB": 0.0038,
    "MacroColorStrength": 0.0,
    "MacroRoughnessStrength": 0.0,
    "RoughnessMin": 0.04,
    "RoughnessMax": 1.0,
    "FarRoughness": 0.65,
    "DistanceBlendStart": 25000.0,
    "DistanceBlendRange": 25000.0,
    "DistanceRoughnessBlend": 0.0,
    "DistanceNormalFade": 0.0,
}


def main() -> None:
    materials = []
    material_instances = []
    skeletal_meshes = []
    meshes = []
    icons = []

    for style, sk_name, slot_mat_name, tex_prefix in OUTFITS:
        mi_name = f"MI_FF_Outfit_{style}"
        # Use Satisfactory's native SkeletalMesh PBR Master Material (/Game/FactoryGame/MasterMaterials/MM_Creature)
        # so GPUSkinVertexFactory renders full PBR lighting/shadows with 0 extra ShaderMapHashes!
        # (Our custom static-mesh 5-sampler anti-tiling material uses PerInstanceCustomData + 10 VertexInterpolators,
        #  which renders black on GPUSkin skeletal meshes.)
        material_instances.append(
            {
                "name": mi_name,
                "dest_folder": "/FantisFactory/Character/Outfits/Materials",
                "texture_folder": f"/FantisFactory/Character/Outfits/Textures/{style}",
                "parent": "/Game/FactoryGame/MasterMaterials/MM_Creature",
                "textures": {
                    "TX_BaseColour": {
                        "file": f"assets/textures/pioneer_colab/{tex_prefix}_BaseColor.png",
                        "kind": "srgb",
                    },
                    "TX_Normal": {
                        "file": f"assets/textures/pioneer_colab/{tex_prefix}_NormalDX.png",
                        "kind": "normal",
                    },
                    "TX_AOMasks": {
                        "file": f"assets/textures/pioneer_colab/{tex_prefix}_AOMasks.png",
                        "kind": "orm",
                    },
                    "TX_Relf": {
                        "file": f"assets/textures/pioneer_colab/{tex_prefix}_Refl.png",
                        "kind": "orm",
                    },
                },
                "scalars": {
                    "EmissiveIntensity": 0.0,
                    "GlowIntensity": 0.0,
                    "PassiveGlowAmount": 0.0,
                },
            }
        )
        skeletal_meshes.append(
            {
                "name": sk_name,
                "dest_folder": "/FantisFactory/Character/Outfits",
                "fbx": f"assets/exports/pioneer/outfits_colab/{sk_name}.fbx",
                "scale": 1.0,
                "import_animations": False,
                "create_physics_asset": False,
                "materials": {slot_mat_name: f"/FantisFactory/Character/Outfits/Materials/{mi_name}"},
            }
        )

    for key in HELMETS:
        mat_name = f"M_FF_Helmet_{key}"
        tex_prefix = f"T_FF_Helmet_{key}"
        materials.append(
            {
                "name": mat_name,
                "dest_folder": "/FantisFactory/Materials",
                "texture_folder": f"/FantisFactory/Character/Helmets/Textures/{key}",
                "base_color": f"assets/textures/pioneer_colab/{tex_prefix}_BaseColor.png",
                "normal_dx": f"assets/textures/pioneer_colab/{tex_prefix}_NormalDX.png",
                "orm": f"assets/textures/pioneer_colab/{tex_prefix}_ORM.png",
                "anti_tiling": dict(HERO_SCULPT_ANTI_TILING),
            }
        )
        meshes.append(
            {
                "name": f"SM_FF_Helmet_{key}",
                "dest_folder": "/FantisFactory/Character/Helmets",
                "fbx": f"assets/exports/pioneer/helmets/SM_FF_Helmet_{key}.fbx",
                "scale": 1.0,
                "lod_group": "SmallProp",
                "lightmap_res": 64,
                "materials": {mat_name: f"/FantisFactory/Materials/{mat_name}"},
            }
        )
        for sz in (256, 512):
            icons.append(
                {
                    "name": f"T_Icon_Helmet_{key}_{sz}",
                    "dest_folder": "/FantisFactoryIcons/Shop/Icons/Helmets",
                    "file": f"assets/exports/pioneer/icons/T_Icon_Helmet_{key}_{sz}.png",
                    "kind": "icon",
                }
            )

    manifest = {
        "shared_macro_texture": "assets/textures/custom/shared/T_FF_MacroVariation_Linear.png",
        "materials": materials,
        "material_instances": material_instances,
        "meshes": meshes,
        "skeletal_meshes": skeletal_meshes,
        "icons": icons,
    }
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    outfits_only_path = MANIFEST_OUT.parent / "ue_import_manifest_pioneer_outfits_mi.json"
    outfits_only_path.write_text(
        json.dumps(
            {
                "material_instances": material_instances,
                "meshes": [],
                "skeletal_meshes": skeletal_meshes,
                "skip_full_save": True,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(
        f"[OK] Wrote {MANIFEST_OUT} and {outfits_only_path} "
        f"(materials={len(materials)}, MIs={len(material_instances)}, skel={len(skeletal_meshes)}, meshes={len(meshes)}, icons={len(icons)})"
    )


if __name__ == "__main__":
    main()
