#!/usr/bin/env python3
"""
Phase 0 Inspector for FantisFactory Single-Machine Pipeline.

Queries docs/vanilla_buildable_specs.json for a target vanilla buildable
and prints a complete Phase 0 Spec Card (meshes, dimensions, clearances,
ports in UE cm and identity-proxy Blender meters, plus load-ref commands).

Optionally generates a read-only headless UE5 SubobjectDataSubsystem probe
script via --write-ue-probe to verify non-identity FGColoredInstanceMeshProxy
transforms, SCS parent-space links, mInstanceDataCDO, VAT wires, and sockets.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_SPECS_PATH = DEFAULT_REPO_ROOT / "docs" / "vanilla_buildable_specs.json"


def _ue_cm_to_blender_m(loc: list[float]) -> tuple[float, float, float]:
    """Identity-proxy conversion: Blender (+X, +Y, +Z) m = (+ux/100, -uy/100, +uz/100)."""
    x, y, z = float(loc[0]), float(loc[1]), float(loc[2])
    return (x / 100.0, -y / 100.0, z / 100.0)


def _fmt_vec(vals: list[float] | tuple[float, ...], prec: int = 3) -> str:
    return "(" + ", ".join(f"{float(v):.{prec}f}" for v in vals) + ")"


def _resolve_match(buildables: list[dict[str, Any]], query: str) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    q_low = query.strip().lower()
    exact_bp = [b for b in buildables if b.get("BlueprintClass", "").lower() == q_low]
    if len(exact_bp) == 1:
        return exact_bp[0], exact_bp

    # Support query without _C suffix (e.g. Build_SmelterMk1)
    if not q_low.endswith("_c"):
        exact_bp_c = [b for b in buildables if b.get("BlueprintClass", "").lower() == f"{q_low}_c"]
        if len(exact_bp_c) == 1:
            return exact_bp_c[0], exact_bp_c

    exact_dn = [b for b in buildables if b.get("display_name", "").lower() == q_low]
    if len(exact_dn) == 1:
        return exact_dn[0], exact_dn

    matches = [
        b
        for b in buildables
        if q_low in b.get("BlueprintClass", "").lower()
        or q_low in b.get("display_name", "").lower()
        or q_low in b.get("PackagePath", "").lower()
    ]
    if len(matches) == 1:
        return matches[0], matches
    return None, matches


def _bp_class_to_ue_path(entry: dict[str, Any]) -> str:
    pkg_path = entry.get("PackagePath", "")
    bp_class = entry.get("BlueprintClass", "")
    # Example PackagePath: FactoryGame/Content/FactoryGame/Buildable/Factory/SmelterMk1/Build_SmelterMk1.uasset
    marker = "FactoryGame/Content/"
    if marker in pkg_path:
        rel = pkg_path.split(marker, 1)[1]
    else:
        rel = pkg_path
    if rel.endswith(".uasset"):
        rel = rel[:-len(".uasset")]
    ue_pkg = f"/Game/{rel}" if not rel.startswith("/") else rel
    return f"{ue_pkg}.{bp_class}"


def _build_ue_probe_script(entry: dict[str, Any]) -> str:
    bp_class = entry.get("BlueprintClass", "")
    ue_bp_path = _bp_class_to_ue_path(entry)
    mesh_paths = entry.get("Meshes", [])
    return f'''#!/usr/bin/env python3
"""
Read-only headless UE5 SCS & SubobjectDataSubsystem Probe for {bp_class}.
Run:
  source tools/env.sh && "${{UE_EDITOR_CMD}}" "${{UPROJECT}}" -DisablePlugins=LaserPointer \\
    -unattended -nop4 -nosplash -NullRHI -run=pythonscript -script=<this_script.py>
"""

import unreal

BP_CLASS_PATH = {ue_bp_path!r}
MESH_PATHS = {mesh_paths!r}


def _vec_str(v):
    return f"({{v.x:.3f}}, {{v.y:.3f}}, {{v.z:.3f}})"


def _rot_str(r):
    return f"(P={{r.pitch:.2f}}, Y={{r.yaw:.2f}}, R={{r.roll:.2f}})"


def main():
    unreal.log("================================================================")
    unreal.log(f"[SCS-PROBE] Target: {{BP_CLASS_PATH}}")
    cls = unreal.load_class(None, BP_CLASS_PATH)
    if cls is None:
        unreal.log_error(f"Failed to load class: {{BP_CLASS_PATH}}")
        return
    cdo = unreal.get_default_object(cls)
    unreal.log(f"[SCS-PROBE] Loaded CDO: {{cdo.get_name()}} ({{cls.get_name()}})")

    # 1. SubobjectDataSubsystem hierarchy (SCS parent-child + RelativeTransform)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    handles = sds.k2_gather_subobject_data_for_blueprint(cls.get_outer()) if hasattr(cls, "get_outer") else []
    if not handles:
        handles = sds.k2_gather_subobject_data_for_instance(cdo)
    unreal.log(f"[SCS-PROBE] Subobject handles: {{len(handles)}}")
    by_handle = {{}}
    for h in handles:
        data = lib.get_data(h)
        by_handle[str(h)] = (h, data)
    for h in handles:
        data = lib.get_data(h)
        obj = lib.get_object_for_blueprint(data, cls.get_outer()) if hasattr(lib, "get_object_for_blueprint") else lib.get_object(data)
        if obj is None:
            obj = lib.get_object(data)
        parent_h = lib.get_parent_handle(data)
        parent_name = "<ROOT>"
        if str(parent_h) in by_handle:
            pobj = lib.get_object(by_handle[str(parent_h)][1])
            if pobj is not None:
                parent_name = pobj.get_name()
        name = obj.get_name() if obj else str(lib.get_display_name(data))
        cname = obj.get_class().get_name() if obj else "?"
        loc_info = ""
        if obj and hasattr(obj, "get_editor_property"):
            try:
                rl = obj.get_editor_property("relative_location")
                rr = obj.get_editor_property("relative_rotation")
                loc_info = f" relLoc={{_vec_str(rl)}} relRot={{_rot_str(rr)}}"
            except Exception:
                pass
            if cname in ("FGVertexAnimatedMeshComponent", "FGColoredVTXAnimMesh"):
                extra = []
                for prop in ("mWireMesh", "mAnimationAsset", "bHasWire", "bNeedsSimulationForWires"):
                    try:
                        extra.append(f"{{prop}}={{obj.get_editor_property(prop)}}")
                    except Exception:
                        pass
                if extra:
                    loc_info += " [" + ", ".join(extra) + "]"
            if cname == "FGFactoryLegsComponent":
                try:
                    legs = obj.get_editor_property("mLegSocketNames")
                    loc_info += f" mLegSocketNames={{list(legs)}}"
                except Exception:
                    pass
        unreal.log(f"  SCS: {{name}} ({{cname}}) | parent={{parent_name}}{{loc_info}}")

    # 2. AbstractInstance lightweight instances (mInstanceDataCDO)
    try:
        inst_data = cdo.get_editor_property("mInstanceDataCDO")
        if inst_data:
            instances = inst_data.get_editor_property("Instances")
            unreal.log(f"[SCS-PROBE] mInstanceDataCDO Instances: {{len(instances)}}")
            for idx, inst in enumerate(instances):
                sm = inst.get_editor_property("StaticMesh")
                tr = inst.get_editor_property("RelativeTransform")
                t = tr.translation
                r = tr.rotation.rotator()
                unreal.log(f"  LW[{{idx}}]: {{sm.get_path_name() if sm else None}} loc={{_vec_str(t)}} rot={{_rot_str(r)}}")
    except Exception as exc:
        unreal.log(f"[SCS-PROBE] mInstanceDataCDO n/a: {{exc}}")

    # 3. Decorator class (FogPlane check)
    try:
        deco = cdo.get_editor_property("mDecoratorClass")
        unreal.log(f"[SCS-PROBE] mDecoratorClass: {{deco.get_path_name() if deco else None}}")
    except Exception:
        pass

    # 4. Referenced StaticMesh sockets
    for mp in MESH_PATHS:
        sm = unreal.load_asset(mp.split(".")[0])
        if isinstance(sm, unreal.StaticMesh):
            b = sm.get_bounds()
            ext = b.box_extent
            orig = b.origin
            unreal.log(f"[SCS-PROBE] Mesh {{mp}}: origin={{_vec_str(orig)}} extent={{_vec_str(ext)}}")
            for sock in sm.get_sockets_by_tag(""):
                unreal.log(
                    f"    SOCKET {{sock.socket_name}}: loc={{_vec_str(sock.relative_location)}} "
                    f"rot={{_rot_str(sock.relative_rotation)}}"
                )
    unreal.log("================================================================")


if __name__ == "__main__":
    main()
'''


def _print_spec_card(entry: dict[str, Any]) -> None:
    bp = entry.get("BlueprintClass", "")
    dn = entry.get("display_name", "")
    tier = entry.get("tier", "?")
    cat = entry.get("category", "?")
    pkg = entry.get("PackagePath", "")
    ue_path = _bp_class_to_ue_path(entry)

    print("=" * 72)
    print(f"FantisFactory Phase 0 Spec Card :: {dn} ({bp})")
    print("=" * 72)
    print(f"Tier / Category : Tier {tier} | {cat}")
    print(f"Blueprint Path  : {ue_path}")
    print(f"Package Path    : {pkg}")

    meshes = entry.get("Meshes", [])
    vat_meshes = [m for m in meshes if "VAT" in m or "SK_" in m]
    static_meshes = [m for m in meshes if m not in vat_meshes]
    print("\n--- Referenced Vanilla Meshes ---")
    for m in static_meshes:
        print(f"  [STATIC] {m}")
    for m in vat_meshes:
        print(f"  [HIDE/VAT/SK] {m}   <-- Hide / swap via HiddenVfxProxyMeshPath")

    glbs = entry.get("extracted_glbs", [])
    print("\n--- Extracted Reference GLBs ---")
    if not glbs:
        print("  (none listed in vanilla_buildable_specs.json)")
    for g in glbs:
        size_m = g.get("size_m", [0, 0, 0])
        bmin = g.get("bounds_min_m", [0, 0, 0])
        bmax = g.get("bounds_max_m", [0, 0, 0])
        tris = g.get("triangles", 0)
        rel = g.get("glb_rel", "")
        print(f"  GLB      : {rel}")
        print(f"  Size (m) : {_fmt_vec(size_m)} | Tris: {tris:,}")
        print(f"  Bounds m : min={_fmt_vec(bmin)} max={_fmt_vec(bmax)}")
        print(
            f"  Load Cmd : /usr/bin/blender --background --python tools/blender_ue_toolkit.py -- "
            f"load-ref {rel} assets/blender/tier{int(tier):02d}/SM_FF_{dn.replace(' ', '')}.blend"
        )

    clearances = entry.get("Clearances", [])
    print("\n--- Clearances (UE cm -> meters) ---")
    for idx, cl in enumerate(clearances):
        bmin = [v / 100.0 for v in cl.get("BoxMinCm", [0, 0, 0])]
        bmax = [v / 100.0 for v in cl.get("BoxMaxCm", [0, 0, 0])]
        print(f"  [{idx}] {cl.get('Type', '?')}: min={_fmt_vec(bmin)}m max={_fmt_vec(bmax)}m")

    def _print_conn_group(title: str, items: list[dict[str, Any]]) -> None:
        print(f"\n--- {title} ({len(items)}) ---")
        if not items:
            print("  (none)")
            return
        for c in items:
            name = c.get("Name", "?")
            ctype = c.get("Type", "?")
            kind = c.get("DirectionOrKind", "")
            loc = c.get("RelativeLocationCm", [0, 0, 0])
            rot = c.get("RelativeRotationDeg", [0, 0, 0])
            bm = _ue_cm_to_blender_m(loc)
            kind_str = f" [{kind}]" if kind else ""
            print(
                f"  {name:18s} ({ctype}){kind_str}\n"
                f"    UE cm     : {_fmt_vec(loc, 2)} rot={_fmt_vec(rot, 1)}\n"
                f"    Blender m : {_fmt_vec(bm, 3)}   (assuming identity FGColoredInstanceMeshProxy)"
            )

    _print_conn_group("ConveyorConnections", entry.get("ConveyorConnections", []))
    _print_conn_group("PipeConnections", entry.get("PipeConnections", []))
    _print_conn_group("PowerConnections", entry.get("PowerConnections", []))

    print("\n" + "!" * 72)
    print("WARNING: VERIFY SCS PARENT-SPACE BEFORE MODELING PORTS / POWER MASTS!")
    print("  1. FGColoredInstanceMeshProxy may have non-identity RelativeLocation /")
    print("     RelativeRotation (e.g. Build_SmelterMk1_C has Yaw=-180, Y=-30 cm).")
    print("  2. FGPowerConnectionComponent is often parented to FGColoredInstanceMeshProxy")
    print("     (mesh-local space), while Conveyor*/Pipe*/Indicator parent to RootComponent.")
    print("  3. Run --write-ue-probe <probe.py> via headless UnrealEditor-Cmd to verify.")
    print("!" * 72)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect a vanilla Satisfactory buildable from docs/vanilla_buildable_specs.json."
    )
    parser.add_argument("query", help="BlueprintClass (e.g. Build_SmelterMk1_C), display name, or substring.")
    parser.add_argument("--specs", type=Path, default=DEFAULT_SPECS_PATH, help="Path to vanilla_buildable_specs.json")
    parser.add_argument(
        "--write-ue-probe",
        type=Path,
        default=None,
        help="Write a read-only headless UE5 SubobjectDataSubsystem probe script for the matched buildable.",
    )
    args = parser.parse_args()

    if not args.specs.exists():
        print(f"[ERROR] Specs file not found: {args.specs}", file=sys.stderr)
        return 1

    data = json.loads(args.specs.read_text(encoding="utf-8"))
    buildables = data.get("buildables", [])
    match, matches = _resolve_match(buildables, args.query)

    if match is None:
        if not matches:
            print(f"[ERROR] No buildables matched {args.query!r} in {args.specs}", file=sys.stderr)
            return 1
        print(f"Multiple buildables matched {args.query!r} ({len(matches)} matches). Re-run with an exact BlueprintClass:")
        for b in sorted(matches, key=lambda x: (str(x.get("tier", "")), x.get("BlueprintClass", ""))):
            print(
                f"  Tier {str(b.get('tier', '?')):2s} | {b.get('BlueprintClass', ''):40s} | "
                f"{b.get('display_name', '')} ({b.get('category', '')})"
            )
        return 2

    _print_spec_card(match)

    if args.write_ue_probe is not None:
        args.write_ue_probe.parent.mkdir(parents=True, exist_ok=True)
        args.write_ue_probe.write_text(_build_ue_probe_script(match), encoding="utf-8")
        print(f"\n[OK] Wrote UE5 headless SCS probe script -> {args.write_ue_probe}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
