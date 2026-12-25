"""r5m checks on the EasyEDA data: board nets = schematic nets, SW4 position model of the REAL part, and the difference to r5l.
usage: python check_design.py geometry-r5l.json geometry.json SCHEMATIC.enet"""
import collections, json, math, sys
sys.stdout.reconfigure(encoding='utf8')
old, new = (json.load(open(f, encoding='utf8')) for f in sys.argv[1:3])
E = json.load(open(sys.argv[3], encoding='utf8'))
sch = {}
for c in E['components'].values():
    for k, p in (c.get('pinInfoMap') or c.get('pins') or {}).items():
        sch[(c['props'].get('Designator'), str(p.get('number', k)))] = p.get('net') or ''
fail = []
def check(ok, text):
    print('PASS' if ok else 'FAIL', text)
    if not ok:
        fail.append(text)

# 1. every pad's net on the board equals the schematic net of that pin (renamed pads of the LCSC footprints mapped)
REN = {('J4', '205'): 'MP', ('J4', '206'): 'MP', ('J5', '20'): 'SH', ('U3', '4'): '2'}
J2 = {'A1B12': ('A1', 'B12'), 'B1A12': ('B1', 'A12'), 'B4A9': ('B4', 'A9'), 'A4B9': ('A4', 'B9'), '1': ('SH',), '2': ('SH',), '3': ('SH',), '4': ('SH',)}
brd = collections.defaultdict(set)
for p in new['pads']:
    for n in (J2.get(p[1], (p[1],)) if p[0] == 'J2' else (REN.get((p[0], p[1]), p[1]),)):
        brd[(p[0], n)].add(p[2])
clean = lambda n: '' if n.startswith('unconnected') else n
bad = [(k, v, brd.get(k)) for k, v in sch.items() if clean(v) and {clean(x) for x in brd.get(k, set())} != {clean(v)}]
BOARD_ONLY = {('J1', '3'), ('J4', 'MP')}          # mechanical pads without a schematic pin, GND, unchanged from r5l
bad += [(k, sch.get(k), v) for k, v in brd.items() if k not in BOARD_ONLY and any(clean(x) for x in v) and not clean(sch.get(k, ''))]
check(not bad, 'board = schematic: %d schematic pins, %d with a net, mismatches %d %s' % (len(sch), sum(bool(clean(v)) for v in sch.values()), len(bad), bad[:8]))

check(all(brd[k] == {'GND'} for k in BOARD_ONLY), 'board-only mechanical pads J1.3 and J4.MP are GND')

# 2. SW4: contacts of the real SS-23D03-G080 (row A and 6-8 in RUN measured on the r5l board; 6-7 and 5-6 follow from the same layout)
REAL = {'RUN': [('3', '1'), ('6', '8')], 'OFF': [('3', '2'), ('6', '7')], 'PGM': [('3', '4'), ('6', '5')]}
def sw4(nets):
    """Problems of a pad->net table with the real contacts."""
    out = []
    for pos, pairs in REAL.items():
        j = [{nets.get(a, ''), nets.get(b, '')} for a, b in pairs]
        # nets tied to GND in this position, following both contacts
        g, grow = {'GND'}, True
        while grow:
            grow = False
            for s in j:
                if '' not in s and s & g and not s <= g:
                    g |= s
                    grow = True
        run, pgm, cfg = 'SW_RUN' in g, 'SW_PGM' in g, 'PD_CFG1' in g
        want = {'RUN': (True, False, True), 'OFF': (False, False, False), 'PGM': (False, True, False)}[pos]
        if (run, pgm, cfg) != want:
            out.append('%s: RUN switch %s, PGM switch %s, CFG1 to GND %s' % (pos, run, pgm, cfg))
        if any({'SW_RUN', 'SW_PGM'} <= s for s in j):
            out.append(pos + ': SW_RUN and SW_PGM joined')
    return out
tab = lambda G: {p[1]: p[2] for p in G['pads'] if p[0] == 'SW4'}
a, b = sw4(tab(old)), sw4(tab(new))
check(bool(a), 'the r5l wiring is rejected by the real contact model: ' + '; '.join(a))
check(not b, 'r5m SW4: RUN -> RUN switch only + CFG1 low, OFF -> none, PGM -> PGM switch only + CFG1 open %s' % b)
s = sw4({k: sch.get(('SW4', k), '') for k in '12345678'})
check(not s, 'same result from the schematic nets %s' % s)
check({n for n in tab(new).values() if n} == {'SW_RUN', 'SW_PGM', 'GND', 'PD_CFG1'}, 'SW4 carries no power net')

# 3. difference to r5l
pn = lambda G: collections.Counter((p[0], p[1], p[2]) for p in G['pads'])
d = (pn(old) - pn(new)) + (pn(new) - pn(old))
check({k[0] for k in d} == {'SW4'} and {k[1] for k in d} == {'3', '4', '5', '6'}, 'pads with another net: ' + ', '.join(sorted('%s.%s' % k[:2] for k in d)))
pos = lambda G: {c[0]: (round(c[1], 3), round(c[2], 3), round(c[3]) % 360, c[4]) for c in G['comps']}
m = {k for k in pos(old) if pos(old)[k] != pos(new).get(k)} | (set(pos(new)) - set(pos(old)))
check(m == {'D5', 'D6', 'D7', 'D8', 'R42', 'R43', 'R44', 'R45'}, 'parts moved: ' + ', '.join(sorted(m)))
leds = [pos(new)['D%d' % n] for n in (5, 6, 7, 8)]
check(len({(l[1], l[2]) for l in leds}) == 1 and {round(q[0] - p[0], 3) for p, q in zip(leds, leds[1:])} == {4.0}, 'LED0-3 in one line, same direction, 4.0 mm pitch: %s' % leds)
def copper(G):
    o = collections.defaultdict(set)
    for l in G['lines']:
        if l[2] in (1, 2, 15, 16):
            o[l[1]].add((l[2],) + tuple(sorted([(round(l[3], 3), round(l[4], 3)), (round(l[5], 3), round(l[6], 3))])) + (round(l[7], 3),))
    for v in G['vias']:
        o[v[1]].add(('via', round(v[2], 3), round(v[3], 3), round(v[4], 3)))
    return o
co, cn = copper(old), copper(new)
ch = {n: (len(co[n] - cn[n]), len(cn[n] - co[n])) for n in set(co) | set(cn) if co[n] != cn[n]}
check(set(ch) <= {'GND', 'SW_PGM', 'PD_CFG1'} | {f % i for f in ('F_LED%d', 'LED%d_A') for i in range(4)}, 'nets with changed tracks/vias (removed, added): %s' % dict(sorted(ch.items())))
g = [x for x in co['GND'] - cn['GND'] if x[0] == 'via']
check(not g, 'no GND via removed')
raise SystemExit(1 if fail else 0)
