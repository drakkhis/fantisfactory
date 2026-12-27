# UE5 AAA Mesh Checklist (FantisFactory / Satisfactory 1.2+)

Use this checklist for both new asset authoring and upgrading legacy Tier 0–3 `.blend` assets identified by `audit_ue5_meshes.py`.

## 1. Real-Time Triangle Budgets (`SM_*` Hero Mesh in `Export_Model`)
| Category | Examples | Max Triangles |
| :--- | :--- | :--- |
| **Mega-Structures (`mega`)** | `SM_FF_TheKeep_HUB`, `SM_FF_SpireOfAscension_Phase*` | `<= 25,000` tris |
| **Machines, Vehicles & Large Buildables (`machine`)** | Smelters, Foundries, Boilers, Turbines, Windmills, Stations, Coaches, Cisterns, Storage Chests, Workbenches | `<= 12,000` tris |
| **Logistics & Structural Modules (`logistics`)** | Conveyor belts, Lifts & lift parts, Pipes, Pipe Supports, Junctions, Valves, Pumps, Splitters, Mergers, Power Posts, Foundations | `<= 5,000` tris |
| **Items, Resources & Equipment (`item`)** | Ore rocks, Ingots, Plates, Tubing, Girders, Axes, Staves, Dredge Rigs | `<= 5,000` tris (`<= 2,000` target for small stackable items) |

## 2. Silhouette, Edge Crispness & Topology Hygiene
1. **No Raw Un-Beveled Brick Boxes:** Exposed 90° edges on stone plinths, iron bumpers, oak cabins, crates, and foundations should use chamfer bevels (`0.008–0.025 m`, `bevel_segments=1` on complex machines, `2` on close-up props) so grazing sunlight catches crisp specular rim highlights.
2. **Weighted Split Normals:** Every finished hero mesh should pass through `WeightedNormal` + angle-based sharp edge marking (`35°–45°`) so `me.has_custom_normals == True` and flat stone/metal faces never pillow-shade.
3. **Facade Material & Depth Variety (`>= 2.0 m` heroes):** Avoid flat monochrome slabs; break walls and housings with stone plinth bases, iron corner straps/rivets, brass collar bands, glowing ember viewports/windows (`M_FF_EmberGlow`), port hoods (`1.88 m` wide on belt ports), and exposed timber frames.
4. **Clean Manifold, Zero Z-Fighting & Clear Glass:** Zero non-manifold edges, zero degenerate faces (`area < 1e-8`), zero loose vertices, and zero coplanar surfaces (`>= 2–6 cm` proud offsets on grates/plates/trim). Keep pipe/belt ports `>= 0.15 m` clear of plinths/stairs with recessed `M_FF_PortVoid` insets, split stack tubes around illuminated lantern bays, and use single-walled `M_FF_ClearCisternGlass` (`mp.bm_open_cylinder(..., recalc_normals=False)`, never `MI_FF_PneumaticTube_Glass`).
5. **Unit Transform:** Every object inside `Export_Model` must have scale `(1.0, 1.0, 1.0)`.

## 3. UVs & Lightmaps (`UV0` + `UV1`)
- **`UV0` (`UVMap`):** World-scale box projection with `FF_PRESERVE_UV` axis-aligned grain preserved on `bm_beam` timber girders, railings, and posts (`zero_area_uv0_ratio ~= 0`).
- **`UV1` (`Lightmap`):** Non-overlapping Smart UV Project (`angle_limit=66 deg`, `island_margin=0.02`, `scale_to_bounds=True`) present on every StaticMesh.

## 4. UE5 Collision (`UCX_*`) & Sockets (`SOCKET_*`)
- **Naming:** `UCX_<MeshName>_01`, `UCX_<MeshName>_02`, ... (exact `SM_*` prefix match), `display_type = "WIRE"`, `hide_render = True`.
- **Manifold & Non-Blocking:** Closed convex hulls (`non_manifold_edges == 0`). Never block belt mouths, pipe nozzles, ladder zones, or vehicle drive bays (e.g., Coach Depot bay clears `Y < +4.50 m` below `Z = +7.50 m`).
- **Sockets (`SOCKET_*`):** Plain-axes Empties inside `Export_Model` at unit scale `(1, 1, 1)` matching exact UE cm equivalents in `ue_import_manifest.json` (`UE cm = (+bx*100, -by*100, +bz*100)`).

## 5. Coordinate, SCS Parent-Space & Origin Preservation Rules
- **SCS Parent Space Matters:** Always verify component parents in UE5 `SubobjectDataSubsystem` (`FGPowerConnectionComponent` is commonly parented to `FGColoredInstanceMeshProxy`, so convert via `Blender = (+mx/100, -my/100, +mz/100)` directly, whereas `RootComponent`-parented ports/indicators use the inverse proxy transform; relocate all secondary VFX vent sockets onto fantasy chimney crowns).
- **Grounded Buildables (`Stage 0..3` standard floor):** Centered cleanly on footprint with legs/plinths aligned to `foot_01..0N` sockets.
- **NEVER `center_xy_and_ground_z0()` on:**
  - Skeletal bone attachments (`SM_FF_SteamCoach_Body` at `BodyJoint (0,0,0)`, `SM_FF_SteamCoach_Wheel` at axle `(0,0,0)`)
  - Waterline extractors (`SM_FF_WaterWheelPump`, submerged blades below `Z = 0`)
  - Offset-proxy machines (`SM_FF_BrassFoundry`, etc.) or rotating sub-meshes (`_Flywheel`, `_Sails`) whose pivot sits at local `(0, 0, 0)`.
