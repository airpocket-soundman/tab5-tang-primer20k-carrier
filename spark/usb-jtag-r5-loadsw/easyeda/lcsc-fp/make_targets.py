"""Targets (EasyEDA coordinates in mil, rotation = JLC CPL angle) for the parts whose rotation differed.
Reads order/placement-corrections.json + order/jlc-bom.csv; writes targets.json next to this file and into the
EasyEDA work folder given as argv[1] (EasyEDA Pro 4 can only read below Documents/EasyEDA-Pro)."""
import csv, json, sys
from pathlib import Path
H = Path(__file__).resolve().parent
R = H.parents[1]
REFS = "J2 J4 J5 JP1 JP3 Q1 Q2 Q3 Q4 Q5 Q7 Q8 Q11 Q12 Q13 Q14 Q15 U1 U3 U4 U5 U6 U7 U8 U9 U10 U19".split()
pl = json.loads((R / 'order/placement-corrections.json').read_text(encoding='utf8'))['placements']
lcsc = {}
for row in csv.DictReader((R / 'order/jlc-bom.csv').open(encoding='utf-8-sig')):
    for ref in row['Designator'].split(','):
        lcsc[ref] = row['LCSC Part #']
out = {}
for ref in REFS:
    p = pl[ref]
    kx, ky = p['x_mm'] + 2.0, 79.0 - p['y_mm']
    out[ref] = {'lcsc': lcsc[ref], 'x': round(kx / 0.0254, 4), 'y': round(-ky / 0.0254, 4), 'rot': p['angle_deg'] % 360}
text = json.dumps(out, indent=1)
(H / 'targets.json').write_text(text + '\n', encoding='utf8')
if len(sys.argv) > 1:
    (Path(sys.argv[1]) / 'targets.json').write_text(text, encoding='utf8')
print(len(out), 'targets; Q4 =', out['Q4'])
