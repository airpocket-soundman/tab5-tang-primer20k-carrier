"""EasyEDA schematic netlist (.enet) vs KiCad schematic netlist (kicadxml): which pins are connected together.
usage: python verify_sch_nets.py ENET KICAD_XML"""
import json, sys, collections, xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding='utf8')
E = json.load(open(sys.argv[1], encoding='utf8'))
eda = {}
for c in E['components'].values():
    ref = c['props'].get('Designator')
    pins = c.get('pinInfoMap') or c.get('pins') or {}
    for key, p in pins.items():
        eda[(ref, str(p.get('number', key)))] = p.get('net') or ''
kic = {}
for net in ET.parse(sys.argv[2]).findall('.//nets/net'):
    name = net.attrib['name'].lstrip('/')
    for n in net.findall('node'):
        kic[(n.attrib['ref'], n.attrib['pin'])] = '' if name.startswith('unconnected-') else name
common = [k for k in kic if k in eda]
print('KiCad pins', len(kic), '| EasyEDA pins', len(eda), '| common', len(common), '| KiCad-only', len(kic) - len(common))
def groups(m):
    g = collections.defaultdict(set)
    for k in common:
        if m[k]:
            g[m[k]].add(k)
    return g
gk, ge = groups(kic), groups(eda)
print('connected nets: KiCad', len(gk), 'EasyEDA', len(ge))
# EasyEDA nets that contain pins of more than one KiCad net (short), and KiCad nets split over several EasyEDA nets (open)
shorts = {n: sorted({kic[k] or '(nc)' for k in s}) for n, s in ge.items() if len({kic[k] for k in s}) > 1}
opens = {n: sorted({eda[k] or '(nc)' for k in s}) for n, s in gk.items() if len(s) > 1 and len({eda[k] for k in s}) > 1}
print('EasyEDA nets joining several KiCad nets:', len(shorts))
for n, v in list(shorts.items())[:12]:
    print('  ', n, '<-', v[:12])
print('KiCad nets split in EasyEDA:', len(opens))
for n, v in list(opens.items())[:12]:
    print('  ', n, '->', v[:12])
renamed = sorted({(a, eda[next(iter(s))]) for a, s in gk.items() if len({eda[k] for k in s}) == 1 and eda[next(iter(s))] != a})
print('same connections but different net name:', len(renamed), renamed[:10])
