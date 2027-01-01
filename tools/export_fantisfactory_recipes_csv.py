#!/usr/bin/env python3
"""Export FantisFactory recipes CSV matching the 16-column Vanilla / SF+ format with [Vanilla] references."""

from __future__ import annotations

import csv
import json
import re
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
CPP_PROG_PATH = REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "FantisProgressionContent.cpp"
H_PROG_PATH = REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Public" / "FantisProgressionContent.h"
CORE_H_PATH = REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Public" / "FantisFactoryProgressionCore.h"
FOUNDATIONS_INL_PATH = REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "FantisFoundationCostsGenerated.inl"
BUILDABLES_DIR = REPO_ROOT / "FantisFactory" / "Source" / "FantisFactory" / "Private" / "Buildables"

EN_US_PATH = Path("/mnt/Games/SteamLibrary/steamapps/common/Satisfactory/CommunityResources/Docs/en-US.json")
OUT_CSV_PATH = REPO_ROOT / "docs" / "FANTISFACTORY_RECIPES.csv"

CSV_HEADERS = [
    "RecipeName",
    "ClassName",
    "IsAlternate",
    "RecipeCategory",
    "SourceMod",
    "ProducedIn",
    "CraftTimeSeconds",
    "Ingredients",
    "IngredientsPerMin",
    "Products",
    "ProductsPerMin",
    "UnlockedBy",
    "TechTier",
    "VariablePowerMinMW",
    "VariablePowerMaxMW",
    "AssetPath",
]

CATEGORY_ORDER = {"Standard": 0, "Alternate": 1, "FICSMAS": 2, "Building": 3}

VARIABLE_POWER_MACHINES = {
    "Build_HadronCollider_C",
    "Build_Converter_C",
    "Build_QuantumEncoder_C",
}

BUILD_GUN_CLASSES = {"BP_BuildGun_C", "FGBuildGun"}

PRODUCER_VANILLA_LABELS: dict[str, tuple[str, str]] = {
    "Build_SmelterMk1_C": ("Build_SmelterMk1_C", "Smelter"),
    "Build_ConstructorMk1_C": ("Build_ConstructorMk1_C", "Constructor"),
    "Build_AssemblerMk1_C": ("Build_AssemblerMk1_C", "Assembler"),
    "Build_ManufacturerMk1_C": ("Build_ManufacturerMk1_C", "Manufacturer"),
    "Build_FoundryMk1_C": ("Build_FoundryMk1_C", "Foundry"),
    "Build_OilRefinery_C": ("Build_OilRefinery_C", "Refinery"),
    "Build_Blender_C": ("Build_Blender_C", "Blender"),
    "Build_Packager_C": ("Build_Packager_C", "Packager"),
    "Build_HadronCollider_C": ("Build_HadronCollider_C", "Particle Accelerator"),
    "Build_Converter_C": ("Build_Converter_C", "Converter"),
    "Build_QuantumEncoder_C": ("Build_QuantumEncoder_C", "Quantum Encoder"),
    "BP_WorkBenchComponent_C": ("Build_WorkBench_C", "Craft Bench"),
    "FGBuildableWorkBench": ("Build_WorkBench_C", "Craft Bench"),
    "Build_WorkBench_C": ("Build_WorkBench_C", "Craft Bench"),
    "BP_WorkshopComponent_C": ("Build_Workshop_C", "Equipment Workshop"),
    "Build_Workshop_C": ("Build_Workshop_C", "Equipment Workshop"),
    "FGBuildableAutomatedWorkBench": ("FGBuildableAutomatedWorkBench", "Automated Workshop"),
    "Build_AutomatedWorkBench_C": ("FGBuildableAutomatedWorkBench", "Automated Workshop"),
    "BP_BuildGun_C": ("BP_BuildGun_C", "Build Gun"),
    "FGBuildGun": ("BP_BuildGun_C", "Build Gun"),
    "AFFBuildableSteamBoiler": ("AFFBuildableSteamBoiler", ""),
    "AFFBuildableMithrilBoiler": ("AFFBuildableMithrilBoiler", ""),
    "AFFBuildableArcaneBoiler": ("AFFBuildableArcaneBoiler", ""),
    "AFFBuildableSteamSuperheater": ("AFFBuildableSteamSuperheater", ""),
    "AFFBuildableDesuperheater": ("AFFBuildableDesuperheater", ""),
    "AFFBuildableAetherBoiler": ("AFFBuildableAetherBoiler", ""),
    "AFFBuildableCoolingTower": ("AFFBuildableCoolingTower", ""),
}

# Explicit class aliases where Desc_* / Build_* / BP_* names do not match by a single prefix swap.
BUILD_TO_DESC_ALIASES: dict[str, list[str]] = {
    "Build_CatwalkCorner_C": ["Desc_CatwalkTurn_C"],
    "Build_XmassLightsLine_C": ["Desc_xmassLights_C"],
    "Build_WalkwayTrun_C": ["Desc_WalkwayTurn_C"],
    "Build_PowerPoleWall_Mk2_C": ["Desc_PowerPoleWallMk2_C"],
    "Build_PowerPoleWall_Mk3_C": ["Desc_PowerPoleWallMk3_C"],
    "Build_PowerPoleWallDouble_Mk2_C": ["Desc_PowerPoleWallDoubleMk2_C"],
    "Build_PowerPoleWallDouble_Mk3_C": ["Desc_PowerPoleWallDoubleMk3_C"],
    "Build_Foundation_ConcretePolished_8x2_2_C": ["Foundation_ConcretePolished_8x2_C", "Desc_Foundation_ConcretePolished_8x2_C"],
    "Build_Foundation_ConcretePolished_8x4_C": ["Foundation_ConcretePolished_8x4_C", "Desc_Foundation_ConcretePolished_8x4_C"],
    "BP_Tractor_C": ["Desc_Tractor_C"],
    "BP_Explorer_C": ["Desc_Explorer_C"],
    "BP_Locomotive_C": ["Desc_Locomotive_C"],
    "BP_FreightWagon_C": ["Desc_FreightWagon_C"],
}

DESC_ALIAS_PAIRS: list[tuple[str, str]] = [
    ("Desc_Chainsaw_C", "BP_EquipmentDescriptorChainsaw_C"),
    ("BP_ItemDescriptorPortableMiner_C", "Desc_PortableMiner_C"),
]

FF_SHORTHAND_DESCRIPTORS: dict[str, str] = {
    "FF_TimberPlanks": "UDesc_FF_TimberPlanks",
    "FF_Steam": "UDesc_FF_Steam",
    "FF_SuperheatedSteam": "UDesc_FF_SuperheatedSteam",
    "FF_BrassIngot": "UDesc_FF_BrassIngot",
    "FF_BoilerPlate": "UDesc_FF_BoilerPlate",
}


def norm_text(s: str | None) -> str:
    """Normalize Unreal narrow/non-breaking spaces to regular ASCII spaces and trim."""
    if not s:
        return ""
    return " ".join(s.replace("\u202f", " ").replace("\xa0", " ").split())


def fmt_num(val: float) -> str:
    """Format numbers to match Vanilla CSV: strip .0, max 4 decimal places."""
    rounded = round(val, 4)
    if abs(rounded - round(rounded)) < 1e-9:
        return str(int(round(rounded)))
    return f"{rounded:.4f}".rstrip("0").rstrip(".")


def fmt_with_vanilla(ff_name: str, vanilla_name: str | None) -> str:
    """Append `[Vanilla Name]` only when a vanilla name exists and differs case-insensitively."""
    ff = norm_text(ff_name)
    van = norm_text(vanilla_name)
    if van and ff.casefold() != van.casefold():
        return f"{ff} [{van}]"
    return ff


def cls_from_path(raw: str | None) -> str:
    if not raw:
        return ""
    if raw in FF_SHORTHAND_DESCRIPTORS:
        return FF_SHORTHAND_DESCRIPTORS[raw]
    if "/" in raw:
        return raw.rsplit("/", 1)[-1].split(".")[-1]
    return raw


def clean_asset_path(full_name: str | None) -> str:
    if not full_name:
        return ""
    if " " in full_name:
        return full_name.split(" ", 1)[1]
    return full_name


def strip_cpp_comments(text: str) -> str:
    """Remove C/C++ line and block comments while keeping string literals intact."""
    out: list[str] = []
    i = 0
    n = len(text)
    in_str = False
    while i < n:
        ch = text[i]
        if in_str:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            out.append(ch)
            i += 1
            continue
        if text.startswith("//", i):
            nl = text.find("\n", i)
            i = n if nl == -1 else nl
            continue
        if text.startswith("/*", i):
            endc = text.find("*/", i + 2)
            i = n if endc == -1 else endc + 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def unescape_cpp_str(s: str) -> str:
    return (
        s.replace('\\"', '"')
        .replace("\\n", "\n")
        .replace("\\r", "")
        .replace("\\t", " ")
        .replace("\\\\", "\\")
    )


def split_top_level(block: str, sep: str = ",") -> list[str]:
    """Split C++ argument/initializer text on top-level separator outside strings and brackets."""
    parts: list[str] = []
    depth = 0
    in_str = False
    start = 0
    i = 0
    n = len(block)
    while i < n:
        ch = block[i]
        if in_str:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
        elif ch in "({[":
            depth += 1
        elif ch in ")}]":
            depth = max(0, depth - 1)
        elif ch == sep and depth == 0:
            parts.append(block[start:i].strip())
            start = i + 1
        i += 1
    tail = block[start:].strip()
    if tail or parts:
        parts.append(tail)
    return parts


def find_matching_delim(text: str, open_pos: int, open_ch: str, close_ch: str) -> int:
    """Return index of matching closing delimiter given open_pos points right at open_ch."""
    depth = 1
    i = open_pos + 1
    n = len(text)
    in_str = False
    while i < n and depth > 0:
        ch = text[i]
        if in_str:
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    raise RuntimeError(f"Unclosed {open_ch} at offset {open_pos}")


def resolve_cpp_expr(
    expr: str,
    str_vars: dict[str, str],
    core_consts: dict[str, float],
) -> Any:
    """Resolve a C++ literal, string variable, Core constant, or StaticClass reference."""
    expr = expr.strip()
    if not expr or expr == "nullptr":
        return None
    if expr.startswith('TEXT("') and expr.endswith('")'):
        return unescape_cpp_str(expr[6:-2])
    if expr.startswith('"') and expr.endswith('"'):
        return unescape_cpp_str(expr[1:-1])
    if m := re.fullmatch(r"NSLOCTEXT\([^,]+,\s*[^,]+,\s*\"((?:\\.|[^\"\\])*)\"\s*\)", expr, re.S):
        return unescape_cpp_str(m.group(1))
    if m := re.fullmatch(r"FantisFactoryCore::([A-Za-z0-9_]+)", expr):
        name = m.group(1)
        if name not in core_consts:
            raise KeyError(f"Unknown FantisFactoryCore constant: {name}")
        return core_consts[name]
    if m := re.fullmatch(r"([UA]\w+)::StaticClass\(\)", expr):
        return m.group(1)
    if m := re.fullmatch(r"GetMutableDefault<([UA]\w+)>\(\)", expr):
        return m.group(1)
    if m := re.fullmatch(r"TSubclassOf<\w+>\(([A-Za-z0-9_]+)\)", expr):
        return str_vars.get(m.group(1), m.group(1))
    if expr in str_vars:
        return str_vars[expr]
    if expr in core_consts:
        return core_consts[expr]
    if m := re.fullmatch(r"-?\d+(?:\.\d+)?[fFdD]?", expr):
        raw_num = expr.rstrip("fFdD")
        return float(raw_num) if "." in raw_num else int(raw_num)
    return expr


def parse_ingredient_list(
    expr: str,
    str_vars: dict[str, str],
    core_consts: dict[str, float],
) -> list[tuple[str, int]]:
    """Parse `{ { DescPath, Label, Amount }, ... }` into `[(desc_class, amount)]`."""
    expr = expr.strip()
    if not expr or expr == "{}":
        return []
    assert expr.startswith("{") and expr.endswith("}"), f"Expected brace list, got: {expr}"
    inner = expr[1:-1].strip()
    if not inner:
        return []
    entries: list[tuple[str, int]] = []
    for item_str in split_top_level(inner):
        item_str = item_str.strip()
        if not item_str:
            continue
        assert item_str.startswith("{") and item_str.endswith("}"), f"Expected tuple, got: {item_str}"
        fields = split_top_level(item_str[1:-1])
        raw_path = resolve_cpp_expr(fields[0], str_vars, core_consts)
        amt = resolve_cpp_expr(fields[2], str_vars, core_consts)
        desc_cls = cls_from_path(str(raw_path))
        entries.append((desc_cls, int(amt)))
    return entries


def extract_brace_structs(cpp_clean: str, var_name: str) -> list[list[str]]:
    """Extract top-level `{ ... }` items from a C++ array initialization."""
    m = re.search(rf"\b{re.escape(var_name)}(?:\[\])?\s*=\s*\{{", cpp_clean)
    if not m:
        raise RuntimeError(f"Could not find array {var_name}")
    arr_open = m.end() - 1
    arr_close = find_matching_delim(cpp_clean, arr_open, "{", "}")
    body = cpp_clean[arr_open + 1 : arr_close]
    rows: list[list[str]] = []
    for elem in split_top_level(body):
        elem = elem.strip()
        if not elem:
            continue
        if elem.startswith("{") and elem.endswith("}"):
            rows.append(split_top_level(elem[1:-1]))
        else:
            rows.append([elem])
    return rows


def extract_call_args(cpp_clean: str, fn_name: str) -> list[list[str]]:
    """Extract argument lists for all invocations (not declarations) of `fn_name(...)`."""
    calls: list[list[str]] = []
    for m in re.finditer(rf"\b{re.escape(fn_name)}\s*\(", cpp_clean):
        paren_open = m.end() - 1
        paren_close = find_matching_delim(cpp_clean, paren_open, "(", ")")
        block = cpp_clean[paren_open + 1 : paren_close]
        if any(tok in block for tok in ("const TCHAR*", "UClass*", "UFGSchematic*", "std::initializer_list", "TArrayView")):
            continue
        calls.append(split_top_level(block))
    return calls


@dataclass
class DescriptorInfo:
    class_name: str
    vanilla_name: str
    ff_name: str | None = None
    is_fluid: bool = False
    is_native: bool = False


@dataclass
class SchematicInfo:
    class_name: str
    vanilla_name: str
    ff_name: str | None = None
    schem_type: str = "EST_Custom"
    tech_tier: int = 0
    relevant_events: str = ""
    recipe_classes: list[str] = field(default_factory=list)
    is_native: bool = False


@dataclass
class RecipeRecord:
    class_name: str
    vanilla_name: str
    ff_explicit_name: str | None = None
    display_name_override: bool | None = None
    asset_path: str = ""
    produced_in: list[str] = field(default_factory=list)
    duration: float = 1.0
    ingredients: list[tuple[str, float]] = field(default_factory=list)
    products: list[tuple[str, float]] = field(default_factory=list)
    var_power_const: float = 0.0
    var_power_factor: float = 0.0
    is_native: bool = False
    is_patched: bool = False
    has_override_false: bool = False


def parse_ue_tuple_items(raw: str) -> list[tuple[str, float]]:
    """Parse UE serialized `((ItemClass="...Foo.Foo_C'",Amount=2), ...)` into `[(cls, amount)]`."""
    items: list[tuple[str, float]] = []
    for m in re.finditer(r"ItemClass=\"[^\"]*\.([A-Za-z0-9_]+)'?\"\s*,\s*Amount=([0-9.]+)", raw or ""):
        amt_f = float(m.group(2))
        amt = int(amt_f) if amt_f.is_integer() else amt_f
        items.append((m.group(1), amt))
    return items


def parse_ue_class_list(raw: str) -> list[str]:
    if not raw:
        return []
    out: list[str] = []
    for part in re.findall(r'"([^"]+)"', raw):
        out.append(cls_from_path(part))
    return out


def build_build_to_desc_links(
    descriptors: dict[str, DescriptorInfo],
    en_us_all: dict[str, tuple[str, dict[str, Any]]],
) -> dict[str, list[str]]:
    """Build mapping from `Build_*` / vehicle class -> matching `Desc_*` descriptor class(es)."""
    desc_lower = {k.lower(): k for k in descriptors}
    links: dict[str, list[str]] = {}

    for bcls in list(en_us_all.keys()):
        if not (bcls.startswith("Build_") or bcls.startswith("BP_")):
            continue
        targets: list[str] = []
        if bcls in BUILD_TO_DESC_ALIASES:
            for alias in BUILD_TO_DESC_ALIASES[bcls]:
                if alias.lower() in desc_lower:
                    targets.append(desc_lower[alias.lower()])
        cand = re.sub(r"^Build_", "Desc_", bcls)
        if cand.lower() in desc_lower and desc_lower[cand.lower()] not in targets:
            targets.append(desc_lower[cand.lower()])
        # Wall Tris/FlipTris reorder: Build_Wall_<Set>_(FlipTris|Tris)_8xN_C <-> Desc_Wall_<Set>_8xN_(FlipTris|Tris)_C
        if m := re.match(r"^Build_(Wall_[A-Za-z]+)_(FlipTris|Tris)_(\dx\d)_C$", bcls):
            swapped = f"Desc_{m.group(1)}_{m.group(3)}_{m.group(2)}_C"
            if swapped.lower() in desc_lower and desc_lower[swapped.lower()] not in targets:
                targets.append(desc_lower[swapped.lower()])
        if targets:
            links[bcls] = targets
    return links


def load_vanilla_docs() -> tuple[
    dict[str, DescriptorInfo],
    dict[str, tuple[str, dict[str, Any]]],
    dict[str, SchematicInfo],
    dict[str, RecipeRecord],
]:
    docs = json.loads(EN_US_PATH.read_text(encoding="utf-16"))
    en_us_all: dict[str, tuple[str, dict[str, Any]]] = {}
    descriptors: dict[str, DescriptorInfo] = {}
    schematics: dict[str, SchematicInfo] = {}
    recipes: dict[str, RecipeRecord] = {}
    build_names: dict[str, str] = {}

    for group in docs:
        nc = group.get("NativeClass", "")
        nc_short = nc.split("'")[0].split(".")[-1]
        for obj in group.get("Classes", []):
            cn = obj.get("ClassName") or ""
            if cn:
                en_us_all[cn] = (nc_short, obj)

    # Pass 1: collect buildable / vehicle names to populate BuildingDescriptor vanilla names
    for cn, (nc_short, obj) in en_us_all.items():
        if cn.startswith(("Build_", "BP_")):
            dn = norm_text(obj.get("mDisplayName"))
            if dn and dn != "N/A":
                build_names[cn] = dn

    # Pass 2: collect descriptors & fluids
    for cn, (nc_short, obj) in en_us_all.items():
        if "Descriptor" in nc_short or cn.startswith(("Desc_", "Foundation_", "BP_Equipment", "BP_Item")):
            dn = norm_text(obj.get("mDisplayName"))
            form = obj.get("mForm") or "RF_SOLID"
            is_fluid = form in ("RF_LIQUID", "RF_GAS")
            descriptors[cn] = DescriptorInfo(
                class_name=cn,
                vanilla_name="" if dn == "N/A" else dn,
                is_fluid=is_fluid,
            )

    # Pass 3: recipes & buildable descriptor name backfill
    for group in docs:
        if group.get("NativeClass", "").endswith("FGRecipe'"):
            for obj in group.get("Classes", []):
                cn = obj["ClassName"]
                vn = norm_text(obj.get("mDisplayName"))
                prods = parse_ue_tuple_items(obj.get("mProduct", ""))
                ings = parse_ue_tuple_items(obj.get("mIngredients", ""))
                prod_in = parse_ue_class_list(obj.get("mProducedIn", ""))
                dur = float(obj.get("mManufactoringDuration") or 1.0)
                vp_const = float(obj.get("mVariablePowerConsumptionConstant") or 0.0)
                vp_fac = float(obj.get("mVariablePowerConsumptionFactor") or 0.0)

                for p_cls, _ in prods:
                    if p_cls not in descriptors:
                        descriptors[p_cls] = DescriptorInfo(class_name=p_cls, vanilla_name=vn)
                    elif not descriptors[p_cls].vanilla_name:
                        # Prefer matching Build_ name if available, else recipe mDisplayName
                        b_cand = re.sub(r"^Desc_", "Build_", p_cls)
                        descriptors[p_cls].vanilla_name = build_names.get(b_cand, vn)

                recipes[cn] = RecipeRecord(
                    class_name=cn,
                    vanilla_name=vn,
                    display_name_override=(vn != descriptors[prods[0][0]].vanilla_name) if prods else True,
                    asset_path=clean_asset_path(obj.get("FullName")),
                    produced_in=prod_in,
                    duration=dur,
                    ingredients=ings,
                    products=prods,
                    var_power_const=vp_const,
                    var_power_factor=vp_fac,
                )

    # Pass 4: schematics & their recipe unlock lists
    for group in docs:
        if group.get("NativeClass", "").endswith("FGSchematic'"):
            for obj in group.get("Classes", []):
                cn = obj["ClassName"]
                vn = norm_text(obj.get("mDisplayName"))
                unlocked_recipes: list[str] = []
                for unl in obj.get("mUnlocks", []):
                    for rref in re.findall(r'"/[^"]*\.([A-Za-z0-9_]+)"?', str(unl.get("mRecipes", ""))):
                        if rref not in unlocked_recipes:
                            unlocked_recipes.append(rref)
                    # en-US stores mRecipes as UE tuple string "(...Recipe_X.Recipe_X_C,...)"
                    if isinstance(unl.get("mRecipes"), str):
                        for rref in re.findall(r"\.([A-Za-z0-9_]+)'?\"?", unl["mRecipes"]):
                            if rref.endswith("_C") and rref not in unlocked_recipes:
                                unlocked_recipes.append(rref)
                schematics[cn] = SchematicInfo(
                    class_name=cn,
                    vanilla_name="" if vn == "N/A" else vn,
                    schem_type=obj.get("mType") or "EST_Custom",
                    tech_tier=int(float(obj.get("mTechTier") or 0)),
                    relevant_events=obj.get("mRelevantEvents") or "",
                    recipe_classes=unlocked_recipes,
                )

    return descriptors, en_us_all, schematics, recipes


def parse_core_constants() -> dict[str, float]:
    """Parse all numeric `inline constexpr` constants from FantisFactoryProgressionCore.h."""
    consts: dict[str, float] = {}
    core_text = strip_cpp_comments(CORE_H_PATH.read_text(encoding="utf-8"))
    for m in re.finditer(
        r"inline\s+constexpr\s+(?:int32_t|uint8_t|float|double|std::size_t)\s+(\w+)\s*=\s*([^;]+);",
        core_text,
    ):
        name, val_str = m.group(1), m.group(2).strip()
        if m_num := re.fullmatch(r"-?\d+(?:\.\d+)?[fFdDuUlL]*", val_str):
            raw = val_str.rstrip("fFdDuUlL")
            consts[name] = float(raw) if "." in raw else int(raw)
        elif m_mul := re.fullmatch(r"(\w+)\s*\*\s*(\w+)", val_str):
            a, b = m_mul.group(1), m_mul.group(2)
            if a in consts and b in consts:
                consts[name] = consts[a] * consts[b]
    return consts


def parse_custom_cpp_buildable_names() -> dict[str, str]:
    """Extract `AFFBuildable*` mDisplayName from `Buildables/*.cpp`."""
    names: dict[str, str] = {}
    ctor_pat = re.compile(r"^\s*(AFFBuildable\w+)::\1\(\)\s*$", re.M)
    for cpp_path in sorted(BUILDABLES_DIR.glob("*.cpp")):
        text = cpp_path.read_text(encoding="utf-8")
        matches = list(ctor_pat.finditer(text))
        for idx, m in enumerate(matches):
            cls = m.group(1)
            start = m.end()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else min(len(text), start + 1200)
            body = text[start:end]
            if m_dn := re.search(r'mDisplayName\s*=\s*NSLOCTEXT\(\s*"[^"]+"\s*,\s*"[^"]+"\s*,\s*"([^"]+)"\s*\)', body):
                names[cls] = norm_text(m_dn.group(1))
    return names


def parse_native_descriptors(descriptors: dict[str, DescriptorInfo], cpp_prog_clean: str, buildable_names: dict[str, str]) -> None:
    """Register native `UDesc_FF_*` classes from FantisProgressionContent.cpp."""
    ctor_pat = re.compile(r"^\s*(UDesc_FF_\w+)::\1\(\)\s*\{", re.M)
    for m in ctor_pat.finditer(cpp_prog_clean):
        cls = m.group(1)
        end = find_matching_delim(cpp_prog_clean, m.end() - 1, "{", "}")
        body = cpp_prog_clean[m.end() : end]
        dn = ""
        if m_bc := re.search(r"mBuildableClass\s*=\s*(AFFBuildable\w+)::StaticClass\(\)", body):
            dn = buildable_names.get(m_bc.group(1), m_bc.group(1))
        elif m_dn := re.search(r'mDisplayName\s*=\s*NSLOCTEXT\(\s*"[^"]+"\s*,\s*"[^"]+"\s*,\s*"((?:\\.|[^"\\])*)"\s*\)', body):
            dn = norm_text(unescape_cpp_str(m_dn.group(1)))
        is_fluid = bool(re.search(r"EResourceForm::RF_(?:GAS|LIQUID)", body))
        descriptors[cls] = DescriptorInfo(
            class_name=cls,
            vanilla_name="",
            ff_name=dn,
            is_fluid=is_fluid,
            is_native=True,
        )

    # Macro-generated decor descriptors: DEFINE_FF_DECOR_DESC_RECIPE(ClassSuffix, BuildableCls, Priority)
    for m in re.finditer(r"DEFINE_FF_DECOR_DESC_RECIPE\(\s*(\w+)\s*,\s*(AFFBuildable\w+)\s*,", cpp_prog_clean):
        suffix, bcls = m.group(1), m.group(2)
        dcls = f"UDesc_FF_{suffix}"
        descriptors[dcls] = DescriptorInfo(
            class_name=dcls,
            vanilla_name="",
            ff_name=buildable_names[bcls],
            is_fluid=False,
            is_native=True,
        )


def apply_fantis_overrides_and_collect_native(
    descriptors: dict[str, DescriptorInfo],
    en_us_all: dict[str, tuple[str, dict[str, Any]]],
    schematics: dict[str, SchematicInfo],
    recipes: dict[str, RecipeRecord],
) -> tuple[dict[str, tuple[str, str]], list[str]]:
    raw_cpp = CPP_PROG_PATH.read_text(encoding="utf-8")
    cpp_clean = strip_cpp_comments(raw_cpp)
    core_consts = parse_core_constants()

    str_vars: dict[str, str] = {}
    for m in re.finditer(r'static\s+const\s+TCHAR\*\s+(k\w+)\s*=\s*TEXT\("([^"]+)"\)', cpp_clean):
        str_vars[m.group(1)] = m.group(2)

    custom_buildable_names = parse_custom_cpp_buildable_names()
    parse_native_descriptors(descriptors, cpp_clean, custom_buildable_names)
    build_links = build_build_to_desc_links(descriptors, en_us_all)

    # Map Build_* -> ff_name so both ProducedIn and Desc_* descriptors receive updates.
    build_ff_names: dict[str, str] = dict(custom_buildable_names)
    schem_lower = {k.lower(): k for k in schematics}
    recipe_lower = {k.lower(): k for k in recipes}
    desc_lower = {k.lower(): k for k in descriptors}

    def canon_schem(k: str) -> str:
        return k if k in schematics else schem_lower.get(k.lower(), k)

    def canon_recipe(k: str) -> str:
        return k if k in recipes else recipe_lower.get(k.lower(), k)

    def canon_desc(k: str) -> str:
        return k if k in descriptors else desc_lower.get(k.lower(), k)

    def set_desc_ff_name(cls_name: str, ff_name: str) -> None:
        if not ff_name:
            return
        targets = [cls_name]
        for a, b in DESC_ALIAS_PAIRS:
            if cls_name == a:
                targets.append(b)
            elif cls_name == b:
                targets.append(a)
        for t in targets:
            if t in descriptors:
                descriptors[t].ff_name = ff_name

    def set_build_ff_name(bcls: str, ff_name: str) -> None:
        if not bcls or not ff_name:
            return
        build_ff_names[bcls] = ff_name
        for dcls in build_links.get(bcls, []):
            if dcls in descriptors:
                descriptors[dcls].ff_name = ff_name

    # 1. Descriptor renames from kItemOverrides + direct ApplyItemDescriptorMetadata calls
    for row in extract_brace_structs(cpp_clean, "kItemOverrides"):
        if len(row) >= 2:
            raw_path = resolve_cpp_expr(row[0], str_vars, core_consts)
            ff_name = resolve_cpp_expr(row[1], str_vars, core_consts)
            if raw_path and ff_name:
                set_desc_ff_name(cls_from_path(str(raw_path)), norm_text(str(ff_name)))
    for args in extract_call_args(cpp_clean, "ApplyItemDescriptorMetadata"):
        if len(args) >= 2:
            raw_path = resolve_cpp_expr(args[0], str_vars, core_consts)
            ff_name = resolve_cpp_expr(args[1], str_vars, core_consts)
            if raw_path and ff_name and "<" not in str(raw_path) and "." not in str(ff_name):
                set_desc_ff_name(cls_from_path(str(raw_path)), norm_text(str(ff_name)))

    # 2. Buildable & Vehicle renames from kBuildableOverrides + ApplyVehicleMetadata + VisualPatcher Drone rename
    for row in extract_brace_structs(cpp_clean, "kBuildableOverrides"):
        if len(row) >= 2:
            raw_path = resolve_cpp_expr(row[0], str_vars, core_consts)
            ff_name = resolve_cpp_expr(row[1], str_vars, core_consts)
            if raw_path and ff_name:
                set_build_ff_name(cls_from_path(str(raw_path)), norm_text(str(ff_name)))
    for args in extract_call_args(cpp_clean, "ApplyVehicleMetadata"):
        if len(args) >= 2:
            raw_path = resolve_cpp_expr(args[0], str_vars, core_consts)
            ff_name = resolve_cpp_expr(args[1], str_vars, core_consts)
            if raw_path and ff_name:
                set_build_ff_name(cls_from_path(str(raw_path)), norm_text(str(ff_name)))

    # Equipment & BuildGun overrides synced cleanly into producer metadata
    build_ff_names["BP_BuildGun_C"] = descriptors.get("BP_EquipmentDescriptorBuildGun_C", DescriptorInfo("", "")).ff_name or "Architect's Staff"
    build_ff_names["FGBuildGun"] = build_ff_names["BP_BuildGun_C"]
    if "Build_WorkBench_C" in build_ff_names:
        build_ff_names["BP_WorkBenchComponent_C"] = build_ff_names["Build_WorkBench_C"]
        build_ff_names["FGBuildableWorkBench"] = build_ff_names["Build_WorkBench_C"]
    if "Build_Workshop_C" in build_ff_names:
        build_ff_names["BP_WorkshopComponent_C"] = build_ff_names["Build_Workshop_C"]
    build_ff_names["FGBuildableAutomatedWorkBench"] = "Automated Workshop"

    producer_display_map: dict[str, tuple[str, str]] = {}
    for raw_cls, (ff_key, van_override) in PRODUCER_VANILLA_LABELS.items():
        if raw_cls.startswith("AFFBuildable"):
            producer_display_map[raw_cls] = (custom_buildable_names[raw_cls], "")
        else:
            van_name = van_override
            if not van_name and raw_cls in en_us_all:
                van_name = norm_text(en_us_all[raw_cls][1].get("mDisplayName"))
            ff_name = build_ff_names.get(ff_key) or build_ff_names.get(raw_cls) or van_name
            producer_display_map[raw_cls] = (ff_name, van_name)

    # 3. Schematic renames (Milestones, MAM nodes, Alternates, Shop Packs, Shop Novelty)
    for args in extract_call_args(cpp_clean, "ApplyMilestone"):
        if len(args) >= 2:
            raw_path = resolve_cpp_expr(args[0], str_vars, core_consts)
            ff_name = resolve_cpp_expr(args[1], str_vars, core_consts)
            scn = canon_schem(cls_from_path(str(raw_path)))
            if scn in schematics and ff_name:
                schematics[scn].ff_name = norm_text(str(ff_name))

    for arr_name in ("kMamNodes", "kShopPacks", "kShopNoveltyTexts"):
        for row in extract_brace_structs(cpp_clean, arr_name):
            if len(row) >= 2:
                raw_path = resolve_cpp_expr(row[0], str_vars, core_consts)
                ff_name = resolve_cpp_expr(row[1], str_vars, core_consts)
                scn = canon_schem(cls_from_path(str(raw_path)))
                if scn in schematics and ff_name:
                    schematics[scn].ff_name = norm_text(str(ff_name))

    # Schematic_2-2 ("Charcoal & Fuel Refining") direct CDO assignment
    if m_22 := re.search(r'Schematic_CharcoalFuelRefining_Name"\s*,\s*"([^"]+)"', cpp_clean):
        if "Schematic_2-2_C" in schematics:
            schematics["Schematic_2-2_C"].ff_name = norm_text(m_22.group(1))
    # ResourceSink_Boombox ("Bardic Soundbox") direct CDO assignment
    if m_bb := re.search(r'Shop_Boombox_Name"\s*,\s*"([^"]+)"', cpp_clean):
        if "ResourceSink_Boombox_C" in schematics:
            schematics["ResourceSink_Boombox_C"].ff_name = norm_text(m_bb.group(1))

    # Promote Schematic_Alternate_CircuitBoard1 from Tier 5 -> Tier 4
    if m_cb := re.search(r"Schematic_Alternate_CircuitBoard1_C.*?mTechTier\s*=\s*(\d+)\s*;", cpp_clean, re.S):
        if "Schematic_Alternate_CircuitBoard1_C" in schematics:
            schematics["Schematic_Alternate_CircuitBoard1_C"].tech_tier = int(m_cb.group(1))

    # 4. Vanilla Recipe Formula & Cost Overrides
    # 4a. FantisFoundationCostsGenerated.inl (kFoundationCosts[])
    inl_clean = strip_cpp_comments(FOUNDATIONS_INL_PATH.read_text(encoding="utf-8"))
    for entry in split_top_level(inl_clean):
        entry = entry.strip()
        if not (entry.startswith("{") and entry.endswith("}")):
            continue
        flds = split_top_level(entry[1:-1])
        rpath = resolve_cpp_expr(flds[0], str_vars, core_consts)
        fset = flds[2].strip()
        stone_base = int(resolve_cpp_expr(flds[3], str_vars, core_consts))
        extra_primary = int(resolve_cpp_expr(flds[4], str_vars, core_consts))
        rcn = cls_from_path(str(rpath))
        if rcn in recipes:
            new_ing: list[tuple[str, float]] = [("Desc_Cement_C", stone_base)]
            if extra_primary > 0:
                if fset.endswith("Ficsit"):
                    new_ing.append(("UDesc_FF_TimberPlanks", extra_primary))
                elif fset.endswith("GripMetal"):
                    new_ing.append(("Desc_SteelPlate_C", extra_primary))
                elif fset.endswith("PolishedConcrete"):
                    new_ing.append(("Desc_Plastic_C", extra_primary))
            recipes[rcn].ingredients = new_ing
            recipes[rcn].has_override_false = True
            recipes[rcn].is_patched = True

    # 4b. Copper & Conservatory roofs ApplyBuildingCost loops
    for arr_name, costs in [
        ("kCopperRoofBuildRecipes", [("Desc_CopperSheet_C", 3), ("UDesc_FF_TimberPlanks", 2)]),
        ("kConservatoryRoofBuildRecipes", [("Desc_Silica_C", 3), ("Desc_IronRod_C", 2)]),
    ]:
        for row in extract_brace_structs(cpp_clean, arr_name):
            rpath = resolve_cpp_expr(row[0], str_vars, core_consts)
            rcn = cls_from_path(str(rpath))
            if rcn in recipes:
                recipes[rcn].ingredients = list(costs)
                recipes[rcn].has_override_false = True
                recipes[rcn].is_patched = True

    # 4c. Standalone ApplyBuildingCost(...) calls
    skipped_non_fgrecipe: list[str] = []
    for args in extract_call_args(cpp_clean, "ApplyBuildingCost"):
        if len(args) < 2:
            continue
        first_tok = args[0].strip()
        if first_tok.startswith("Spec.") or first_tok == "RecipePath":
            continue
        rpath = resolve_cpp_expr(first_tok, str_vars, core_consts)
        rcn = cls_from_path(str(rpath))
        ing_list = parse_ingredient_list(args[1], str_vars, core_consts)
        if rcn in recipes:
            recipes[rcn].ingredients = [(d, float(a) if isinstance(a, float) and not a.is_integer() else int(a)) for d, a in ing_list]
            recipes[rcn].has_override_false = True
            recipes[rcn].is_patched = True
        elif rcn.startswith("Recipe_Material_"):
            pass  # FGCustomizationRecipe, excluded from CSV by spec
        else:
            skipped_non_fgrecipe.append(rcn)

    # 4d. ApplyPartRecipe(...) calls
    for args in extract_call_args(cpp_clean, "ApplyPartRecipe"):
        if len(args) < 4:
            continue
        rpath = resolve_cpp_expr(args[0], str_vars, core_consts)
        rcn = cls_from_path(str(rpath))
        if rcn not in recipes:
            raise RuntimeError(f"ApplyPartRecipe target not found in en-US.json: {rcn}")
        recipes[rcn].ingredients = parse_ingredient_list(args[1], str_vars, core_consts)
        recipes[rcn].products = parse_ingredient_list(args[2], str_vars, core_consts)
        dur = float(resolve_cpp_expr(args[3], str_vars, core_consts))
        if dur > 0:
            recipes[rcn].duration = dur
        recipes[rcn].has_override_false = True
        recipes[rcn].is_patched = True

    # 4e. kMamInheritRecipePaths & kFrosttideRecipePaths
    for arr_name in ("kMamInheritRecipePaths", "kFrosttideRecipePaths"):
        for row in extract_brace_structs(cpp_clean, arr_name):
            rpath = resolve_cpp_expr(row[0], str_vars, core_consts)
            rcn = cls_from_path(str(rpath))
            if rcn in recipes:
                recipes[rcn].has_override_false = True
                recipes[rcn].is_patched = True

    # 4f. kMamNamedRecipes & kAlternateOverrides (explicit mDisplayNameOverride = true)
    for row in extract_brace_structs(cpp_clean, "kMamNamedRecipes"):
        rpath = resolve_cpp_expr(row[0], str_vars, core_consts)
        rname = resolve_cpp_expr(row[1], str_vars, core_consts)
        rcn = cls_from_path(str(rpath))
        if rcn in recipes and rname:
            recipes[rcn].ff_explicit_name = norm_text(str(rname))
            recipes[rcn].display_name_override = True
            recipes[rcn].is_patched = True

    for row in extract_brace_structs(cpp_clean, "kAlternateOverrides"):
        if len(row) < 5:
            continue
        spath = resolve_cpp_expr(row[0], str_vars, core_consts)
        rpath = resolve_cpp_expr(row[1], str_vars, core_consts)
        rname = resolve_cpp_expr(row[2], str_vars, core_consts)
        scn = cls_from_path(str(spath)) if spath else ""
        if scn in schematics and rname:
            schematics[scn].ff_name = norm_text(str(rname))
        if rpath:
            rcn = cls_from_path(str(rpath))
            if rcn in recipes and rname:
                recipes[rcn].ff_explicit_name = norm_text(str(rname))
                recipes[rcn].display_name_override = True
                recipes[rcn].is_patched = True

    # 5. Parse all 50 native URecipe_FF_* & all 17 USchematic_FF_* C++ classes
    h_text = strip_cpp_comments(H_PROG_PATH.read_text(encoding="utf-8"))
    native_recipe_classes = re.findall(r"class\s+\w*\s*(URecipe_FF_\w+)\s*:", h_text)
    native_schem_classes = re.findall(r"class\s+\w*\s*(USchematic_FF_\w+)\s*:", h_text)

    for sc in native_schem_classes:
        m = re.search(rf"{sc}::{sc}\(\)\s*\{{", cpp_clean)
        body = ""
        if m:
            b_close = find_matching_delim(cpp_clean, m.end() - 1, "{", "}")
            body = cpp_clean[m.end() : b_close]
        st = "EST_Milestone"
        tier = 0
        dn = ""
        if m_call := re.search(r"FFantisProgressionPatcher::InitCustomAlternateSchematicCDO\((.*?)\);", body, re.S):
            st = "EST_Alternate"
            c_args = split_top_level(m_call.group(1))
            dn = norm_text(str(resolve_cpp_expr(c_args[1], str_vars, core_consts)))
            tier = int(resolve_cpp_expr(c_args[3], str_vars, core_consts))
        elif "InitShopTapeSchematicCDO" in body:
            st = "EST_ResourceSink"
            m_tape = re.search(r'Shop_MedievalMixtape_Name"\s*,\s*"([^"]+)"', cpp_clean)
            dn = norm_text(m_tape.group(1)) if m_tape else sc
        else:
            if m_ty := re.search(r"mType\s*=\s*ESchematicType::(\w+)", body):
                st = m_ty.group(1)
            if m_tr := re.search(r"mTechTier\s*=\s*(\d+)", body):
                tier = int(m_tr.group(1))
            if m_dn := re.search(r'mDisplayName\s*=\s*NSLOCTEXT\([^,]+,\s*[^,]+,\s*"((?:\\.|[^"\\])*)"\s*\)', body):
                dn = norm_text(unescape_cpp_str(m_dn.group(1)))
        schematics[sc] = SchematicInfo(
            class_name=sc,
            vanilla_name="",
            ff_name=dn,
            schem_type=st,
            tech_tier=tier,
            recipe_classes=[],
            is_native=True,
        )

    # Create native RecipeRecord entries from constructors + macro
    for rc in native_recipe_classes:
        dur = 1.0
        dn: str | None = None
        dno = False
        m = re.search(rf"{rc}::{rc}\(\)\s*\{{", cpp_clean)
        if m:
            b_close = find_matching_delim(cpp_clean, m.end() - 1, "{", "}")
            body = cpp_clean[m.end() : b_close]
            if m_st := re.search(r"FFantisProgressionPatcher::InitCustomSteamRecipeCDO\((.*?)\);", body, re.S):
                c_args = split_top_level(m_st.group(1))
                dn = norm_text(str(resolve_cpp_expr(c_args[1], str_vars, core_consts)))
                dur = float(resolve_cpp_expr(c_args[2], str_vars, core_consts))
                dno = True
            else:
                if m_dno := re.search(r"mDisplayNameOverride\s*=\s*(true|false)", body):
                    dno = m_dno.group(1) == "true"
                if m_dn := re.search(r'mDisplayName\s*=\s*NSLOCTEXT\([^,]+,\s*[^,]+,\s*"((?:\\.|[^"\\])*)"\s*\)', body):
                    dn = norm_text(unescape_cpp_str(m_dn.group(1)))
                if m_dur := re.search(r"mManufactoringDuration\s*=\s*([^;]+);", body):
                    dur = float(resolve_cpp_expr(m_dur.group(1), str_vars, core_consts))
        recipes[rc] = RecipeRecord(
            class_name=rc[1:],  # UE runtime C++ UClass strips leading 'U': Recipe_FF_*
            vanilla_name="",
            ff_explicit_name=dn,
            display_name_override=dno,
            asset_path=f"/Script/FantisFactory.{rc[1:]}",
            duration=dur,
            is_native=True,
        )

    # Map C++ local UClass* variable names to canonical producer keys for native recipe parsing
    cpp_machine_var_map = {
        "ConstructorClass": "Build_ConstructorMk1_C",
        "WorkBenchCompClass": "BP_WorkBenchComponent_C",
        "WorkshopClass": "BP_WorkshopComponent_C",
        "SmelterClass": "Build_SmelterMk1_C",
        "FoundryClass": "Build_FoundryMk1_C",
        "AssemblerClass": "Build_AssemblerMk1_C",
        "OilRefineryClass": "Build_OilRefinery_C",
        "BlenderClass": "Build_Blender_C",
        "BuildGunClass": "BP_BuildGun_C",
    }

    # 5a. Parse direct CDO recipe setup blocks (`GetMutableDefault<URecipe_FF_*>`)
    for rc in (
        "URecipe_FF_WoodcuttersAxe",
        "URecipe_FF_TimberPlanks",
        "URecipe_FF_KilnCharcoal",
        "URecipe_FF_TimberWindmill",
        "URecipe_FF_BrassIngot",
        "URecipe_FF_BoilerPlate",
        "URecipe_FF_RefinedBrassIngot",
        "URecipe_FF_ConjuredTimber",
    ):
        m_blk = re.search(rf"if\s*\(\s*{rc}\*\s+(\w+)\s*=\s*GetMutableDefault<{rc}>\(\)\s*\)\s*\{{", cpp_clean)
        assert m_blk, f"Missing CDO config block for {rc}"
        blk_close = find_matching_delim(cpp_clean, m_blk.end() - 1, "{", "}")
        body = cpp_clean[m_blk.end() : blk_close]
        rec = recipes[rc]

        for m_app in re.finditer(r"AppendCostEntry\(\s*\w+->(mIngredients|mProduct)\s*,\s*(.*?)\);", body, re.S):
            target, args_raw = m_app.group(1), split_top_level(m_app.group(2))
            desc_cls = cls_from_path(str(resolve_cpp_expr(args_raw[0], str_vars, core_consts)))
            amt = resolve_cpp_expr(args_raw[2], str_vars, core_consts)
            dest = rec.ingredients if target == "mIngredients" else rec.products
            dest.append((desc_cls, amt))

        for m_emp in re.finditer(r"->mProduct\.Emplace\(\s*(?:TSubclassOf<UFGItemDescriptor>\(\s*)?(UDesc_FF_\w+)::StaticClass\(\)\s*\)?\s*,\s*([^)]+)\)", body):
            dcls = m_emp.group(1)
            amt = resolve_cpp_expr(m_emp.group(2), str_vars, core_consts)
            rec.products.append((dcls, amt))

        for m_prod in re.finditer(r"->mProducedIn\.Add\((.*?)\);", body, re.S):
            arg = m_prod.group(1).strip()
            if "FSoftObjectPath" in arg:
                m_path = re.search(r'TEXT\("([^"]+)"\)', arg)
                if m_path:
                    rec.produced_in.append(cls_from_path(m_path.group(1)))
            elif m_var := re.search(r"TSoftClassPtr<UObject>\((\w+)\)", arg):
                vname = m_var.group(1)
                if vname in cpp_machine_var_map:
                    rec.produced_in.append(cpp_machine_var_map[vname])

    # 5b. Parse kPowerBuildings[]
    for row in extract_brace_structs(cpp_clean, "kPowerBuildings"):
        desc_cls = str(resolve_cpp_expr(row[0], str_vars, core_consts))
        rec_key = str(resolve_cpp_expr(row[1], str_vars, core_consts))
        costs = parse_ingredient_list(row[5], str_vars, core_consts)
        rec = recipes[rec_key]
        rec.ingredients = costs
        rec.products = [(desc_cls, 1)]
        rec.produced_in = ["BP_BuildGun_C"]

    # 5c. Parse kBoilerRecipes[] & kSuperSteamRecipes[]
    for row in extract_brace_structs(cpp_clean, "kBoilerRecipes"):
        rec_key = str(resolve_cpp_expr(row[0], str_vars, core_consts))
        fuel_cls = cls_from_path(str(resolve_cpp_expr(row[1], str_vars, core_consts)))
        fuel_amt = resolve_cpp_expr(row[3], str_vars, core_consts)
        water_liters = resolve_cpp_expr(row[4], str_vars, core_consts)
        steam_liters = resolve_cpp_expr(row[5], str_vars, core_consts)
        rec = recipes[rec_key]
        rec.ingredients = [(fuel_cls, fuel_amt), ("Desc_Water_C", water_liters)]
        rec.products = [("UDesc_FF_Steam", steam_liters)]
        rec.produced_in = ["AFFBuildableSteamBoiler"]

    for row in extract_brace_structs(cpp_clean, "kSuperSteamRecipes"):
        rec_key = str(resolve_cpp_expr(row[0], str_vars, core_consts))
        machine_cls = str(resolve_cpp_expr(row[1], str_vars, core_consts))
        fuel_cls = cls_from_path(str(resolve_cpp_expr(row[2], str_vars, core_consts)))
        fuel_amt = resolve_cpp_expr(row[4], str_vars, core_consts)
        water_liters = resolve_cpp_expr(row[5], str_vars, core_consts)
        steam_liters = resolve_cpp_expr(row[6], str_vars, core_consts)
        rec = recipes[rec_key]
        rec.ingredients = [(fuel_cls, fuel_amt), ("Desc_Water_C", water_liters)]
        rec.products = [("UDesc_FF_SuperheatedSteam", steam_liters)]
        rec.produced_in = [machine_cls]

    # 5d. Parse ConfigureFluidRecipe(...) calls
    for args in extract_call_args(cpp_clean, "ConfigureFluidRecipe"):
        if len(args) < 4 or args[0].strip() == "UFGRecipe*":
            continue
        rec_key = str(resolve_cpp_expr(args[0], str_vars, core_consts))
        machine_var = args[1].strip()
        rec = recipes[rec_key]
        rec.ingredients = parse_ingredient_list(args[2], str_vars, core_consts)
        rec.products = parse_ingredient_list(args[3], str_vars, core_consts)
        rec.produced_in = [cpp_machine_var_map[machine_var]]

    # 5e. Parse ConfigureDecorDescAndRecipe(...) calls
    for args in extract_call_args(cpp_clean, "ConfigureDecorDescAndRecipe"):
        if len(args) < 8 or args[0].strip() == "UClass*":
            continue
        desc_cls = str(resolve_cpp_expr(args[0], str_vars, core_consts))
        rec_key = str(resolve_cpp_expr(args[1], str_vars, core_consts))
        rec = recipes[rec_key]
        rec.ingredients = parse_ingredient_list(args[7], str_vars, core_consts)
        rec.products = [(desc_cls, 1)]
        rec.produced_in = ["BP_BuildGun_C"]

    # 6. Apply Schematic Unlock Mutations (Additions, Removals, Single Unlocks, Shop Packs)
    schem_lower = {k.lower(): k for k in schematics}
    recipe_lower = {k.lower(): k for k in recipes}

    def unlink_recipe_from_schematic(scn: str, rcn: str) -> None:
        scn = schem_lower.get(scn.lower(), scn)
        rcn = recipe_lower.get(rcn.lower(), rcn)
        if scn in schematics and rcn in schematics[scn].recipe_classes:
            schematics[scn].recipe_classes.remove(rcn)

    def link_recipe_to_schematic(scn: str, rcn: str) -> None:
        scn = schem_lower.get(scn.lower(), scn)
        rcn = recipe_lower.get(rcn.lower(), rcn)
        if scn in schematics and rcn not in schematics[scn].recipe_classes:
            schematics[scn].recipe_classes.append(rcn)

    # Inline Chainsaw removal from Schematic_2-2
    unlink_recipe_from_schematic("Schematic_2-2_C", "Recipe_Chainsaw_C")

    # RemoveRecipeUnlockFromSchematic(...) calls
    for args in extract_call_args(cpp_clean, "RemoveRecipeUnlockFromSchematic"):
        if len(args) >= 2:
            scn = cls_from_path(str(resolve_cpp_expr(args[0], str_vars, core_consts)))
            rcn = cls_from_path(str(resolve_cpp_expr(args[1], str_vars, core_consts)))
            unlink_recipe_from_schematic(scn, rcn)
            if rcn in recipes:
                recipes[rcn].is_patched = True

    # Resolved C++ local recipe arrays / SetSingleRecipeUnlock / AppendRecipeUnlockToSchematic
    for args in extract_call_args(cpp_clean, "SetSingleRecipeUnlock"):
        if len(args) >= 3:
            cdo_var = args[0].strip()
            rec_expr = args[2].strip()
            if cdo_var in ("AxeSchemCDO", "ChainsawSchemCDO", "WindSchemCDO", "RefinedBrassSchemCDO"):
                schem_map = {
                    "AxeSchemCDO": "USchematic_FF_WoodcuttersAxe",
                    "ChainsawSchemCDO": "USchematic_FF_MechanizedLogging",
                    "WindSchemCDO": "USchematic_FF_WindPower",
                    "RefinedBrassSchemCDO": "USchematic_FF_Alternate_RefinedBrassIngot",
                }
                if "RecipeChainsawClass" in rec_expr:
                    rcn = "Recipe_Chainsaw_C"
                else:
                    rcn = str(resolve_cpp_expr(rec_expr, str_vars, core_consts))
                link_recipe_to_schematic(schem_map[cdo_var], rcn)
                if rcn in recipes:
                    recipes[rcn].is_patched = True

    # Loop-added schematic arrays (3-1, 4-1, 6-5, 7-5) + direct AppendRecipeUnlockToSchematic calls
    unlock_array_vars: dict[str, list[str]] = {
        "Schematic_3-1_C": [
            "Recipe_Valve_C",
            "URecipe_FF_SteamBoiler",
            "URecipe_FF_SteamTurbine",
            "URecipe_FF_MasonryWindmill",
            "URecipe_FF_Steam_Coal",
            "URecipe_FF_Steam_Kindling",
            "URecipe_FF_Steam_Logs",
        ],
        "Schematic_4-1_C": [
            "URecipe_FF_ConjuredTimber",
            "Recipe_ManufacturerMk1_C",
            "Recipe_CircuitBoard_C",
        ],
    }
    for scn, rlist in unlock_array_vars.items():
        for rcn in rlist:
            link_recipe_to_schematic(scn, rcn)
            if rcn in recipes:
                recipes[rcn].is_patched = True

    # Schematic_6-5 & Schematic_7-5 initializer-list loops + kCustomSteamAlts
    for m_loop in re.finditer(r"for\s*\(\s*UClass\*\s+RecipeCls\s*:\s*\{(.*?)\}\s*\)\s*\{\s*AppendRecipeUnlockToSchematic\(\s*(\w+),", cpp_clean, re.S):
        scn = cls_from_path(str(resolve_cpp_expr(m_loop.group(2), str_vars, core_consts)))
        for rtok in split_top_level(m_loop.group(1)):
            rkey = str(resolve_cpp_expr(rtok, str_vars, core_consts))
            link_recipe_to_schematic(scn, rkey)

    for row in extract_brace_structs(cpp_clean, "kCustomSteamAlts"):
        scn = str(resolve_cpp_expr(row[0], str_vars, core_consts))
        rkey = str(resolve_cpp_expr(row[1], str_vars, core_consts))
        link_recipe_to_schematic(scn, rkey)

    for args in extract_call_args(cpp_clean, "AppendRecipeUnlockToSchematic"):
        if len(args) >= 3 and args[2].strip() not in ("UnlockCls",) and "RecipeCls" not in args[2]:
            scn = cls_from_path(str(resolve_cpp_expr(args[0], str_vars, core_consts)))
            rkey = str(resolve_cpp_expr(args[2], str_vars, core_consts))
            link_recipe_to_schematic(scn, rkey)

    for args in extract_call_args(cpp_clean, "ConfigureShopRecipePack"):
        if len(args) >= 8 and args[0].strip() != "UFGSchematic*":
            scn = str(resolve_cpp_expr(args[0], str_vars, core_consts))
            rec_brace = args[7].strip()
            for rtok in split_top_level(rec_brace[1:-1]):
                rkey = str(resolve_cpp_expr(rtok, str_vars, core_consts))
                link_recipe_to_schematic(scn, rkey)

    # Also mark Recipe_Alternate_CircuitBoard_1_C as patched because Schematic_Alternate_CircuitBoard1_C moved T5->T4
    if "Recipe_Alternate_CircuitBoard_1_C" in recipes:
        recipes["Recipe_Alternate_CircuitBoard_1_C"].is_patched = True

    return producer_display_map, skipped_non_fgrecipe


def resolve_descriptor_pair(desc_cls: str, descriptors: dict[str, DescriptorInfo]) -> tuple[str, bool]:
    """Return formatted item/fluid name with `[Vanilla]` reference and `is_fluid` flag."""
    info = descriptors.get(desc_cls)
    if not info:
        return desc_cls, False
    ff = info.ff_name or info.vanilla_name or desc_cls
    return fmt_with_vanilla(ff, info.vanilla_name if not info.is_native else None), info.is_fluid


def format_schematic_entry(s: SchematicInfo) -> tuple[str, int | None]:
    """Format schematic entry as `<Prefix>: <FF Name> [<Vanilla Name>]` and return integer tier (or None)."""
    ff = s.ff_name or s.vanilla_name or s.class_name
    van = s.vanilla_name if not s.is_native else None
    label_name = fmt_with_vanilla(ff, van)

    if s.class_name == "Schematic_StartingRecipes_C" or s.schem_type == "EST_Tutorial":
        return f"Starter: {label_name}", 0
    if s.schem_type == "EST_Milestone":
        return f"Tier {s.tech_tier}: {label_name}", s.tech_tier
    if s.schem_type == "EST_MAM":
        return f"MAM: {label_name}", (s.tech_tier if s.tech_tier > 0 else None)
    if s.schem_type == "EST_ResourceSink":
        return f"AWESOME Shop: {label_name}", None
    if s.schem_type == "EST_Alternate":
        return f"Alternate (Hard Drive): {label_name}", (s.tech_tier if s.tech_tier > 0 else None)
    if s.schem_type == "EST_Custom" and "EV_Christmas" in (s.relevant_events or ""):
        return f"FICSMAS: {label_name}", (s.tech_tier if s.tech_tier > 0 else None)
    return label_name, (s.tech_tier if s.tech_tier > 0 else None)


def determine_category_and_alternate(
    rec: RecipeRecord,
    unlock_schems: list[SchematicInfo],
) -> tuple[str, str]:
    """Match Vanilla CSV classification for `(IsAlternate, RecipeCategory)`."""
    if not rec.produced_in or any(p in BUILD_GUN_CLASSES for p in rec.produced_in):
        return "False", "Building"

    is_holiday = (
        "/Events/Christmas/" in rec.asset_path
        or "/Holiday/" in rec.asset_path
        or rec.class_name == "Recipe_CandyCaneBasher_C"
    )
    if is_holiday:
        return "False", "FICSMAS"

    has_alt = any(
        s.schem_type == "EST_Alternate" or s.class_name.startswith("Schematic_Alternate_Silica_Distilled")
        for s in unlock_schems
    )
    has_non_alt_progress = any(
        s.schem_type in ("EST_MAM", "EST_Milestone", "EST_Tutorial")
        or (s.class_name == "Schematic_Alternate_TurboFuel_C" and rec.class_name == "Recipe_UnpackageTurboFuel_C")
        for s in unlock_schems
    )
    if has_alt and not has_non_alt_progress:
        return "True", "Alternate"
    return "False", "Standard"


def build_csv_rows() -> tuple[list[dict[str, str]], dict[str, Any]]:
    descriptors, en_us_all, schematics, recipes = load_vanilla_docs()
    producer_map, skipped_non_fg = apply_fantis_overrides_and_collect_native(
        descriptors, en_us_all, schematics, recipes
    )

    # Reverse index: recipe key (`Recipe_X_C` or `URecipe_FF_*`) -> unlocking schematics (deduped)
    recipe_to_schems: dict[str, list[SchematicInfo]] = {k: [] for k in recipes}
    for s in schematics.values():
        for rkey in s.recipe_classes:
            if rkey in recipe_to_schems and s not in recipe_to_schems[rkey]:
                recipe_to_schems[rkey].append(s)

    excluded_ununlocked: list[str] = []
    rows_with_sort: list[tuple[tuple[int, str, str], dict[str, str]]] = []
    fallback_recipe_names: list[str] = []

    for rkey, rec in recipes.items():
        unlock_schems = recipe_to_schems.get(rkey, [])
        if not unlock_schems:
            excluded_ununlocked.append(rec.class_name)
            continue

        is_alt_str, category = determine_category_and_alternate(rec, unlock_schems)

        # Effective RecipeName
        if rec.is_native:
            if rec.ff_explicit_name:
                ff_recipe_name = rec.ff_explicit_name
            elif rec.products:
                p_info = descriptors[rec.products[0][0]]
                ff_recipe_name = p_info.ff_name or p_info.vanilla_name or rec.class_name
            else:
                ff_recipe_name = rec.class_name
            recipe_name_col = ff_recipe_name
        else:
            if rec.ff_explicit_name:
                ff_recipe_name = rec.ff_explicit_name
            elif rec.products:
                p_info = descriptors[rec.products[0][0]]
                if rec.has_override_false or rec.vanilla_name.casefold() == p_info.vanilla_name.casefold():
                    ff_recipe_name = p_info.ff_name or p_info.vanilla_name or rec.vanilla_name
                else:
                    ff_recipe_name = rec.vanilla_name
                    fallback_recipe_names.append(rec.class_name)
            else:
                ff_recipe_name = rec.vanilla_name
            recipe_name_col = fmt_with_vanilla(ff_recipe_name, rec.vanilla_name)

        # SourceMod
        if rec.is_native:
            source_mod = "FantisFactory"
        elif rec.is_patched:
            source_mod = "Vanilla (FF Patched)"
        else:
            source_mod = "Vanilla (FF Kept)"

        # ProducedIn (empty mProducedIn -> legacy Build Gun buildings)
        raw_producers = rec.produced_in if rec.produced_in else ["BP_BuildGun_C"]
        prod_labels: list[str] = []
        seen_prod: set[str] = set()
        for p in raw_producers:
            ff_p, van_p = producer_map.get(p, (p, p))
            formatted = fmt_with_vanilla(ff_p, van_p if van_p else None)
            if formatted not in seen_prod:
                seen_prod.add(formatted)
                prod_labels.append(formatted)
        produced_in_col = "; ".join(prod_labels)

        # Ingredients & Products (+ rates for non-Building)
        is_building = category == "Building"
        craft_time_col = "" if is_building else fmt_num(rec.duration)

        ing_parts: list[str] = []
        ing_rate_parts: list[str] = []
        for dcls, raw_amt in rec.ingredients:
            name_str, is_fluid = resolve_descriptor_pair(dcls, descriptors)
            amt = (raw_amt / 1000.0) if is_fluid else float(raw_amt)
            unit = " m³ " if is_fluid else "x "
            ing_parts.append(f"{fmt_num(amt)}{unit}{name_str}")
            if not is_building:
                rate = amt * (60.0 / rec.duration)
                runit = " m³/min " if is_fluid else "/min "
                ing_rate_parts.append(f"{fmt_num(rate)}{runit}{name_str}")

        prod_parts: list[str] = []
        prod_rate_parts: list[str] = []
        for dcls, raw_amt in rec.products:
            name_str, is_fluid = resolve_descriptor_pair(dcls, descriptors)
            amt = (raw_amt / 1000.0) if is_fluid else float(raw_amt)
            unit = " m³ " if is_fluid else "x "
            prod_parts.append(f"{fmt_num(amt)}{unit}{name_str}")
            if not is_building:
                rate = amt * (60.0 / rec.duration)
                runit = " m³/min " if is_fluid else "/min "
                prod_rate_parts.append(f"{fmt_num(rate)}{runit}{name_str}")

        # UnlockedBy & TechTier
        unlocked_labels: list[str] = []
        tiers: list[int] = []
        for s in unlock_schems:
            lbl, tier = format_schematic_entry(s)
            if lbl not in unlocked_labels:
                unlocked_labels.append(lbl)
            if tier is not None:
                tiers.append(tier)
        # Keep deterministic order for multi-unlock entries matching Vanilla CSV when vanilla
        unlocked_by_col = "; ".join(unlocked_labels)
        tech_tier_col = str(min(tiers)) if tiers else ""

        # Variable Power (ONLY when produced in HadronCollider / Converter / QuantumEncoder)
        uses_var_power = any(p in VARIABLE_POWER_MACHINES for p in raw_producers)
        if uses_var_power and (rec.var_power_const > 0.0 or rec.var_power_factor > 0.0):
            vp_min_col = fmt_num(rec.var_power_const)
            vp_max_col = fmt_num(rec.var_power_const + rec.var_power_factor)
        else:
            vp_min_col = ""
            vp_max_col = ""

        row_dict = OrderedDict([
            ("RecipeName", recipe_name_col),
            ("ClassName", rec.class_name),
            ("IsAlternate", is_alt_str),
            ("RecipeCategory", category),
            ("SourceMod", source_mod),
            ("ProducedIn", produced_in_col),
            ("CraftTimeSeconds", craft_time_col),
            ("Ingredients", "; ".join(ing_parts)),
            ("IngredientsPerMin", "; ".join(ing_rate_parts)),
            ("Products", "; ".join(prod_parts)),
            ("ProductsPerMin", "; ".join(prod_rate_parts)),
            ("UnlockedBy", unlocked_by_col),
            ("TechTier", tech_tier_col),
            ("VariablePowerMinMW", vp_min_col),
            ("VariablePowerMaxMW", vp_max_col),
            ("AssetPath", rec.asset_path),
        ])
        sort_key = (CATEGORY_ORDER[category], recipe_name_col.casefold(), rec.class_name.casefold())
        rows_with_sort.append((sort_key, row_dict))

    rows_with_sort.sort(key=lambda item: item[0])
    final_rows = [r for _, r in rows_with_sort]

    stats = {
        "total": len(final_rows),
        "excluded_ununlocked": excluded_ununlocked,
        "skipped_non_fgrecipe": sorted(set(skipped_non_fg)),
        "fallback_recipe_names": fallback_recipe_names,
    }
    return final_rows, stats


def main() -> int:
    rows, stats = build_csv_rows()
    OUT_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV_PATH.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_HEADERS)
        writer.writeheader()
        writer.writerows(rows)

    from collections import Counter
    cat_counts = Counter(r["RecipeCategory"] for r in rows)
    src_counts = Counter(r["SourceMod"] for r in rows)
    print(f"Wrote {len(rows)} recipes to {OUT_CSV_PATH}")
    print("By RecipeCategory:", dict(cat_counts))
    print("By SourceMod:", dict(src_counts))
    print("Excluded un-unlocked recipes:", stats["excluded_ununlocked"])
    if stats["skipped_non_fgrecipe"]:
        print("Skipped non-FGRecipe references (not in en-US.json):", stats["skipped_non_fgrecipe"])
    if stats["fallback_recipe_names"]:
        print(f"Vanilla fallback recipe names ({len(stats['fallback_recipe_names'])}):", stats["fallback_recipe_names"][:10])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
