#!/usr/bin/env python3
"""Phase 0 audit: which AWESOME Shop buildables are covered by FantisVisualPatcher, and what lane/look each needs.

Usage: python3 tools/audit_shop_coverage.py
Writes: docs/AWESOME_SHOP_COVERAGE.json and docs/AWESOME_SHOP_COVERAGE.md
Inputs: docs/tier_buildables_registry.json, docs/vanilla_buildable_specs.json,
        FantisFactory/Source/FantisFactory/Private/FantisVisualPatcher.cpp
Lanes: A = re-skin (material only), B = replace mesh (new geometry + sockets), C = special (hand-handled)
"""
import json, re, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
reg = json.loads((ROOT / 'docs/tier_buildables_registry.json').read_text())['buildables']
specs = json.loads((ROOT / 'docs/vanilla_buildable_specs.json').read_text())['buildables']
cpp = (ROOT / 'FantisFactory/Source/FantisFactory/Private/FantisVisualPatcher.cpp').read_text(encoding='utf-8', errors='ignore')

shop = [i for i in reg if 'AWESOME Shop' in i['unlock_reason'] and 'Recipe_ResourceSink' not in i['recipe_class']]

# ---- existing material-set coverage: generated customizer table + Apply*Overrides function
INL_PATH = ROOT / 'FantisFactory/Source/FantisFactory/Private/FantisCustomizerMaterialsGenerated.inl'
inl = INL_PATH.read_text(encoding='utf-8', errors='ignore') if INL_PATH.exists() else ''
INL_KEY_LABELS = {
    'TimberFicsitFoundations': 'M_FF_TimberFoundation (T0 timber)',
    'DressedStoneFoundations': 'M_FF_DressedStoneFoundation (T2 stone)',
    'BasaltCobbleFoundations': 'M_FF_CobbleFoundation (Basalt Cobblestone)',
    'RivetedIronFoundations': 'M_FF_RivetedIronDeck (Riveted Iron Decking)',
    'BurnishedMarbleFoundations': 'M_FF_PolishedMarble (Burnished Marble Flagstone)',
    'TimberFicsitWalls': 'M_FF_TimberWall (T0 timber)',
    'DressedStoneWalls': 'M_FF_DressedStoneWall (T2 stone)',
    'IronBastionWalls': 'M_FF_IronBastionWall (Iron-Clad Bastion Wall)',
    'PatinaCopperRoofs': 'M_FF_PatinaCopperRoof (Patina Copper Roof)',
}
covered_cls, covered_prefix, covered_sub = {}, {}, {}
for key, mat in INL_KEY_LABELS.items():
    m_arr = re.search(r'kCustomizer%sBuildClasses\[\]\s*=\s*\{(.*?)\};' % key, inl, re.DOTALL)
    if not m_arr:
        continue
    for c in re.findall(r'(Build_[A-Za-z0-9_]+?)_C"', m_arr.group(1)):
        covered_cls.setdefault(c + '_C', []).append(mat)

m_arch = re.search(r'bool FFantisVisualPatcher::ApplyCustomizerArchitecturalMaterialOverrides\(\)\s*\{', cpp)
if m_arch:
    body = cpp[m_arch.start():m_arch.start() + 40000]
    end = re.search(r'\n}\n', body)
    body = body[:end.end()] if end else body
    for c in re.findall(r'(Build_[A-Za-z0-9_]+?)_C"', body):
        covered_cls.setdefault(c + '_C', []).append('ApplyCustomizerArchitecturalMaterialOverrides')
    for p in re.findall(r'StartsWith\(TEXT\("([A-Za-z0-9_]+)"', body):
        covered_prefix.setdefault(p, []).append('ApplyCustomizerArchitecturalMaterialOverrides')
    for p in re.findall(r'Contains\(TEXT\("([A-Za-z0-9_]+)"', body):
        covered_sub.setdefault(p, []).append('ApplyCustomizerArchitecturalMaterialOverrides')

# ---- lane + look heuristics
TIER_LOOK = {2: 'Dressed stone / cobble / dark basalt + riveted wrought iron', 3: 'Steel-strapped frames, patina copper, brass fittings',
             4: 'Polished brass + glass, clockwork', 5: 'Runed brass / mithril', 6: 'Runed brass / mithril'}
B_KEYS = ['Hole', 'Wall Mount', 'Ceiling Mount', 'Wall Support', 'Outlet', 'Clean Pipeline', 'Ladder', 'Elevator', 'Street Light', 'Flood',
          'Indoor', 'Light Control', 'Monitor', 'Conveyor Wall', 'Wall Attachment']
C_KEYS = ['Gate', 'Shelf', 'Storage Box', 'Cart', 'Sign', 'Billboard', 'Label']
def lane(i):
    n = i['display_name']
    if any(k in n for k in C_KEYS): return 'C'
    if any(k in n for k in B_KEYS) or i['category'].split(',')[0] in ('Conveyors', 'Pipelines & Fluid Logistics', 'Power Generation & Distribution') : return 'B'
    return 'A'

by_name = collections.defaultdict(list)
for s in specs: by_name[s.get('display_name')].append(s)

rows = []
for i in shop:
    ss = by_name.get(i['display_name'], [])
    s = ss[0] if ss else None
    cls = s['BlueprintClass'] if s else None
    glbs = [Path(g['glb_rel']).stem for g in (s or {}).get('extracted_glbs', [])]
    cov = covered_cls.get(cls, []) if cls else []
    if not cov and glbs:
        for p, mats in covered_prefix.items():
            if any(g.lower().startswith(p.lower()) for g in glbs): cov = mats; break
    if not cov and glbs:
        for p, mats in covered_sub.items():
            if any(p.lower() in g.lower() for g in glbs): cov = mats; break
    ports = {k: len(s.get(k, [])) for k in ('ConveyorConnections', 'PipeConnections', 'PowerConnections')} if s else {}
    rows.append(dict(tier=i['tier'], name=i['display_name'], bundle=i['unlock_reason'].replace('AWESOME Shop: ', ''), category=i['category'],
        recipe=i['recipe_class'], build_class=cls, meshes=glbs, tris=sum(g.get('triangles', 0) for g in (s or {}).get('extracted_glbs', [])),
        ports=ports, lane=lane(i), target_look=TIER_LOOK.get(i['tier'], ''), current_cover=cov,
        look_matches_tier=(bool(cov) and (('T2' in cov[0]) == (i['tier'] == 2)))))

(ROOT / 'docs/AWESOME_SHOP_COVERAGE.json').write_text(json.dumps(rows, indent=1))
n = len(rows); matched = sum(1 for r in rows if r['build_class']); cov = [r for r in rows if r['current_cover']]
wrong = [r for r in cov if not r['look_matches_tier']]
lanes = collections.Counter(r['lane'] for r in rows)
md = ['# AWESOME Shop Coverage Audit', '', f'Generated by `tools/audit_shop_coverage.py`. **{n}** shop buildables; **{matched}** matched to an extracted vanilla blueprint spec; '
      f'**{len(cov)}** already re-skinned by an existing material set ({len(wrong)} of those in a look that does not match their unlock tier).', '',
      f'Lanes: A re-skin **{lanes["A"]}**, B replace **{lanes["B"]}**, C special **{lanes["C"]}**.', '',
      '| Tier | Item | Bundle | Lane | Build class | Mesh(es) | Ports (conv/pipe/pwr) | Current cover | Tier-correct |', '|---|---|---|---|---|---|---|---|---|']
for r in sorted(rows, key=lambda r: (r['tier'], r['lane'], r['name'])):
    p = r['ports']
    md.append(f"| T{r['tier']} | {r['name']} | {r['bundle'][:38]} | {r['lane']} | `{r['build_class'] or '—'}` | {', '.join(r['meshes'][:2]) or '—'} | "
              f"{p.get('ConveyorConnections','-')}/{p.get('PipeConnections','-')}/{p.get('PowerConnections','-')} | {'; '.join(r['current_cover'][:1]) or '—'} | "
              f"{'' if not r['current_cover'] else ('yes' if r['look_matches_tier'] else 'NO')} |")
(ROOT / 'docs/AWESOME_SHOP_COVERAGE.md').write_text('\n'.join(md) + '\n')
print(f'{n} items | matched specs {matched} | already covered {len(cov)} | wrong-look {len(wrong)} | lanes {dict(lanes)}')
print('unmatched (no spec):', [r['name'] for r in rows if not r['build_class']][:40])
