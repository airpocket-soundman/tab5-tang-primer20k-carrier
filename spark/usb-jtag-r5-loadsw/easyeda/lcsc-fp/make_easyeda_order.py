"""Build the JLCPCB upload set from the EasyEDA exports.
usage: python make_easyeda_order.py WORKDIR
Reads r5l-easyeda-{gerber.zip,bom.csv,pnp.csv} (UTF-16, tab separated) and writes into ../order-easyeda/:
gerbers.zip (unchanged), jlc-bom.csv and jlc-cpl.csv (JLCPCB columns, UTF-8), SHA256SUMS.txt.
The assembled-part list is the one of ../../order/jlc-bom.csv (DNP / hand-soldered parts are left out);
part numbers, positions and rotations come from the EasyEDA exports and must agree with the KiCad order files."""
import csv, hashlib, math, shutil, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf8')
HERE = Path(__file__).resolve().parent
KICAD = HERE.parents[1] / 'order'
OUT = HERE.parent / 'order-easyeda'
W = Path(sys.argv[1])


def rows(p):
    raw = p.read_bytes()
    text = raw.decode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else raw.decode('utf-8-sig')
    delim = '\t' if '\t' in text.splitlines()[0] else ','
    return list(csv.DictReader(text.splitlines(), delimiter=delim))


def mm(s):
    s = s.strip()
    if s.endswith('mil'):
        return float(s[:-3]) * 0.0254
    return float(s[:-2] if s.endswith('mm') else s)


kbom = rows(KICAD / 'jlc-bom.csv')
kcpl = {r['Designator']: r for r in rows(KICAD / 'jlc-cpl.csv')}
ebom = rows(W / 'r5l-easyeda-bom.csv')
epnp = {r['Designator']: r for r in rows(W / 'r5l-easyeda-pnp.csv')}
refcol = next(k for k in ebom[0] if k.strip().lower().startswith('designator'))
part = {}
for r in ebom:
    for ref in r[refcol].split(','):
        part[ref.strip()] = r['Supplier Part'].strip()
wanted = [ref.strip() for r in kbom for ref in r['Designator'].split(',')]
problems = []
for r in kbom:
    for ref in (x.strip() for x in r['Designator'].split(',')):
        if part.get(ref) != r['LCSC Part #']:
            problems.append('%s: EasyEDA %s, order %s' % (ref, part.get(ref), r['LCSC Part #']))
for ref in wanted:
    if ref not in epnp or ref not in kcpl:
        problems.append(ref + ': missing in a placement file')
        continue
    e, k = epnp[ref], kcpl[ref]
    if abs((float(e['Rotation']) - float(k['Rotation']) + 180) % 360 - 180) > 0.01:
        problems.append('%s: rotation %s / %s' % (ref, e['Rotation'], k['Rotation']))
    if math.hypot(mm(e['Mid X']) - mm(k['Mid X']), mm(e['Mid Y']) - mm(k['Mid Y'])) > 0.05:
        problems.append(ref + ': position differs by more than 0.05 mm')
if set(wanted) != set(kcpl):
    problems.append('order BOM and CPL list different parts')
if problems:
    raise SystemExit('\n'.join(problems))

OUT.mkdir(exist_ok=True)
with open(OUT / 'jlc-bom.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(list(kbom[0].keys()))
    for r in kbom:                      # same rows as the KiCad order, part number taken from EasyEDA
        r = dict(r)
        r['LCSC Part #'] = part[r['Designator'].split(',')[0].strip()]
        w.writerow(r.values())
with open(OUT / 'jlc-cpl.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
    for ref, k in kcpl.items():
        e = epnp[ref]
        w.writerow([ref, '%.4fmm' % mm(e['Mid X']), '%.4fmm' % mm(e['Mid Y']), k['Layer'], '%g' % (float(e['Rotation']) % 360)])
shutil.copyfile(W / 'r5l-easyeda-gerber.zip', OUT / 'gerbers.zip')
sums = ''.join('%s  %s\n' % (hashlib.sha256((OUT / n).read_bytes()).hexdigest(), n) for n in ('gerbers.zip', 'jlc-bom.csv', 'jlc-cpl.csv'))
(OUT / 'SHA256SUMS.txt').write_text(sums, encoding='ascii', newline='\n')
extra = sorted(set(epnp) - set(wanted))
print('parts', len(wanted), '| BOM rows', len(kbom), '| left out of the EasyEDA exports:', extra, '| in EasyEDA BOM only:', sorted(set(part) - set(wanted)))
print(sums)
