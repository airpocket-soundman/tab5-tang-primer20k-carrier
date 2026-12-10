"""Every pad's net by reference + pad number: EasyEDA (geometry.json) vs KiCad (../import-compat/kpads.json made by
../kicad_pads.py). Renamed pads of the LCSC footprints are mapped explicitly. usage: python verify_nets.py WORKDIR"""
import json, sys, collections
from pathlib import Path
H = Path(__file__).resolve().parent
G = json.load(open(Path(sys.argv[1]) / 'geometry.json', encoding='utf8'))
K = json.load(open(H.parent / 'import-compat/kpads.json'))
RENAME = {('J4', '205'): 'MP', ('J4', '206'): 'MP', ('J5', '20'): 'SH', ('U3', '4'): '2'}
def clean(n): return '' if n.startswith('unconnected') else n
kic = collections.defaultdict(set)
for ref, num, net, x, y in K['pads']:
    kic[(ref, num)].add(clean(net))
# J2: the LCSC footprint merges stacked pads (one pad for two KiCad numbers) and numbers the four shell slots 1-4
J2 = {'A1B12': ('A1', 'B12'), 'B1A12': ('B1', 'A12'), 'B4A9': ('B4', 'A9'), 'A4B9': ('A4', 'B9'),
      '1': ('SH',), '2': ('SH',), '3': ('SH',), '4': ('SH',)}
eda = collections.defaultdict(set)
for p in G['pads']:
    for num in (J2.get(p[1], (p[1],)) if p[0] == 'J2' else (RENAME.get((p[0], p[1]), p[1]),)):
        eda[(p[0], num)].add(clean(p[2]))
bad = []
for key, nets in kic.items():
    if not key[1] or not any(nets): continue
    if eda.get(key) != nets: bad.append((key, sorted(nets), sorted(eda.get(key, []))))
extra = [(k, sorted(v)) for k, v in eda.items() if any(v) and k not in kic]
print('kicad ref+pad entries with a net:', sum(1 for k, v in kic.items() if k[1] and any(v)), '| mismatches:', len(bad), '| EasyEDA-only pads with a net:', len(extra))
for b in bad[:12]: print('  ', b)
for e in extra[:6]: print('  extra', e)
