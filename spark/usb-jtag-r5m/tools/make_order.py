"""Order files from the EasyEDA exports, checked against the ordered r5l set: only the eight moved parts may differ.
usage: python make_order.py WORKDIR"""
import csv, hashlib, math, shutil, sys
from pathlib import Path
H = Path(__file__).resolve().parent
R5L, OUT, W = H.parents[1] / 'usb-jtag-r5-loadsw/easyeda/order-easyeda', H.parent / 'order', Path(sys.argv[1])
MOVED = {'D5', 'D6', 'D7', 'D8', 'R42', 'R43', 'R44', 'R45'}
def rows(p):
    raw = p.read_bytes()
    t = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode('utf-8-sig')
    return list(csv.DictReader(t.splitlines(), delimiter='\t' if '\t' in t.splitlines()[0] else ','))
def mm(s):
    s = s.strip()
    return float(s[:-3]) * 0.0254 if s.endswith('mil') else float(s[:-2] if s.endswith('mm') else s)
bom, cpl = rows(R5L / 'jlc-bom.csv'), rows(R5L / 'jlc-cpl.csv')
ebom, pnp = rows(W / 'r5m-easyeda-bom.csv'), {r['Designator']: r for r in rows(W / 'r5m-easyeda-pnp.csv')}
col = next(k for k in ebom[0] if k.strip().lower().startswith('designator'))
part = {x.strip(): r['Supplier Part'].strip() for r in ebom for x in r[col].split(',')}
bad, moved, out = [], [], []
for r in bom:
    for x in r['Designator'].split(','):
        if part.get(x.strip()) != r['LCSC Part #']:
            bad.append((x, 'part number'))
for c in cpl:
    e = pnp[c['Designator']]
    if abs((float(e['Rotation']) - float(c['Rotation']) + 180) % 360 - 180) > 0.01:
        bad.append((c['Designator'], 'rotation'))
    if math.hypot(mm(e['Mid X']) - mm(c['Mid X']), mm(e['Mid Y']) - mm(c['Mid Y'])) > 0.01:
        moved.append(c['Designator'])
    out.append([c['Designator'], '%.4fmm' % mm(e['Mid X']), '%.4fmm' % mm(e['Mid Y']), c['Layer'], '%g' % (float(e['Rotation']) % 360)])
assert not bad, bad
assert set(moved) == MOVED, moved
OUT.mkdir(exist_ok=True)
shutil.copyfile(R5L / 'jlc-bom.csv', OUT / 'jlc-bom.csv')      # same parts, same numbers (checked above)
with open(OUT / 'jlc-cpl.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation']); w.writerows(out)
shutil.copyfile(W / 'r5m-easyeda-gerber.zip', OUT / 'gerbers.zip')
(OUT / 'SHA256SUMS.txt').write_text(''.join('%s  %s\n' % (hashlib.sha256((OUT / n).read_bytes()).hexdigest(), n) for n in ('gerbers.zip', 'jlc-bom.csv', 'jlc-cpl.csv')), encoding='ascii', newline='\n')
print('parts', len(cpl), '| BOM rows', len(bom), '| moved:', sorted(moved), '| other differences: 0')
