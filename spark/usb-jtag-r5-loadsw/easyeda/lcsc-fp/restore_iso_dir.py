"""ISO_DIR: replace whatever is there by the KiCad tracks with one 0.04 mm nudge (x 68.60 -> 68.64 for the vertical
run that passed the longer LCSC pad U8.11 at 0.093 mm). Merges into <work>/ops.json."""
import json, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent
W = Path(sys.argv[1])
G = json.load(open(W / 'geometry.json', encoding='utf8'))
ops = json.load(open(W / 'ops.json', encoding='utf8'))
out = subprocess.run([r'C:\Program Files\KiCad\10.0\bin\python.exe', str(H / 'kicad_net.py'), 'ISO_DIR'], capture_output=True, text=True).stdout
kicad = json.loads(next(l for l in out.splitlines() if l.startswith('[')))
def nudge(x, y):
    return (68.64, y) if abs(x - 68.6) < 1e-6 and (abs(y + 46.9) < 1e-6 or abs(y + 47.9) < 1e-6) else (x, y)
ops['delete_lines'] = sorted(set(ops['delete_lines']) | {l[0] for l in G['lines'] if l[1] == 'ISO_DIR'})
ops['delete_vias'] = sorted(set(ops['delete_vias']) | {v[0] for v in G['vias'] if v[1] == 'ISO_DIR'})
ops['lines'] = [l for l in ops['lines'] if l[0] != 'ISO_DIR']
ops['vias'] = [v for v in ops['vias'] if v[0] != 'ISO_DIR']
n = 0
for item in kicad:
    assert item[0] == 'seg'
    _, layer, x1, y1, x2, y2, w = item
    (x1, y1), (x2, y2) = nudge(x1, y1), nudge(x2, y2)
    ops['lines'].append(['ISO_DIR', layer, x1, y1, x2, y2, w])
    n += 1
(W / 'ops.json').write_text(json.dumps(ops), encoding='utf8')
print('ISO_DIR segments restored', n, '| delete lines', len(ops['delete_lines']), 'vias', len(ops['delete_vias']), '| create lines', len(ops['lines']), 'vias', len(ops['vias']))
