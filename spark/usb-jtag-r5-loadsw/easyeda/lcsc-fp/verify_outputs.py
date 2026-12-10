"""Compare the EasyEDA pick-and-place and BOM exports with order/jlc-cpl.csv and order/jlc-bom.csv, and check vias in pads.
usage: python verify_outputs.py WORKDIR"""
import csv, json, math, sys
from pathlib import Path
H = Path(__file__).resolve().parent
R = H.parents[1]
W = Path(sys.argv[1])
def rows(p):
    raw = p.read_bytes()
    t = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode('utf-8-sig')
    d = '\t' if '\t' in t.splitlines()[0] else ','
    return list(csv.DictReader(t.splitlines(), delimiter=d))
def mm(s):
    s = s.strip()
    if s.endswith('mm'): return float(s[:-2])
    if s.endswith('mil'): return float(s[:-3]) * 0.0254
    return float(s)
cpl = {r['Designator']: r for r in rows(R / 'order/jlc-cpl.csv')}
pnp = {r['Designator']: r for r in rows(W / 'r5l-easyeda-pnp.csv')}
missing = sorted(set(cpl) - set(pnp))
rot, pos, origin = [], [], []
for ref, c in cpl.items():
    if ref not in pnp: continue
    p = pnp[ref]
    if abs((float(p['Rotation']) - float(c['Rotation']) + 180) % 360 - 180) > 0.01:
        rot.append((ref, c['Rotation'], p['Rotation']))
    origin.append((ref, mm(p['Mid X']) - mm(c['Mid X']), mm(p['Mid Y']) - mm(c['Mid Y'])))
# the EasyEDA export may use a different origin: remove the common offset (median), then look at the residual
xs = sorted(o[1] for o in origin); ys = sorted(o[2] for o in origin)
ox, oy = xs[len(xs) // 2], ys[len(ys) // 2]
for ref, dx, dy in origin:
    d = math.hypot(dx - ox, dy - oy)
    if d > 0.05: pos.append((ref, round(d, 3)))
print(json.dumps({'cpl_parts': len(cpl), 'missing_in_easyeda': missing, 'rotation_differences': rot,
                  'origin_offset_mm': [round(ox, 3), round(oy, 3)], 'position_differences_over_0.05mm': pos}, ensure_ascii=False))
bom_k = {}
for r in rows(R / 'order/jlc-bom.csv'):
    for ref in r['Designator'].split(','): bom_k[ref] = r['LCSC Part #']
bom_e = {}
erows = rows(W / 'r5l-easyeda-bom.csv')
refcol = next(k for k in erows[0] if k.lower().startswith('designator'))
supcol = next(k for k in erows[0] if k.strip().lower() == 'supplier part')
for r in erows:
    for ref in r[refcol].split(','): bom_e[ref.strip()] = r[supcol].strip()
bad = [(ref, v, bom_e.get(ref)) for ref, v in bom_k.items() if bom_e.get(ref) != v]
print(json.dumps({'bom_parts': len(bom_k), 'bom_differences': bad[:20], 'n_differences': len(bad)}))
G = json.load(open(W / 'geometry.json', encoding='utf8'))
inpad = []
for v in G['vias']:
    if v[0].startswith('ie'): continue          # vias that came with the import are the KiCad ones
    for p in G['pads']:
        if p[8]: continue
        w, h = p[7][1] * 0.0254, p[7][2] * 0.0254
        if int(round(p[6])) % 180 == 90: w, h = h, w
        if abs(v[2] - p[4]) < w / 2 + v[4] / 2 - 0.15 and abs(v[3] - p[5]) < h / 2 + v[4] / 2 - 0.15:
            inpad.append((v[1], p[0] + '.' + p[1]))
print('new vias:', sum(not v[0].startswith('ie') for v in G['vias']), '| new vias overlapping an SMD pad:', inpad)
