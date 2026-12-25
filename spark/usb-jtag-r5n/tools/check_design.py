"""r5n checks on the EasyEDA data: board nets = schematic nets, and the difference to r5m is only the J2/J3 move.
usage: python check_design.py geometry-r5m.json geometry.json SCHEMATIC-r5m.enet SCHEMATIC.enet ops.json"""
import collections, json, math, sys
sys.stdout.reconfigure(encoding='utf8')
old, new = (json.load(open(f, encoding='utf8')) for f in sys.argv[1:3])
O = json.load(open(sys.argv[5]))
def pins(f):
    s = {}
    for c in json.load(open(f, encoding='utf8'))['components'].values():
        for k, p in (c.get('pinInfoMap') or c.get('pins') or {}).items():
            s[(c['props'].get('Designator'), str(p.get('number', k)))] = p.get('net') or ''
    return s
sch0, sch = pins(sys.argv[3]), pins(sys.argv[4])
fail = []
def check(ok, text):
    print('PASS' if ok else 'FAIL', text)
    if not ok:
        fail.append(text)

check(sch0 == sch, 'schematic: every pin has the same net as in r5m (%d pins)' % len(sch))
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
pn = lambda G: collections.Counter((p[0], p[1], p[2]) for p in G['pads'])
check(pn(old) == pn(new), 'every board pad has the same net as in r5m (%d pads)' % len(new['pads']))

pos = lambda G: {c[0]: (c[1], c[2], round(c[3]) % 360, c[4]) for c in G['comps']}
a, b = pos(old), pos(new)
m = {k for k in a if math.dist(a[k][:2], b[k][:2]) > 1e-3 or a[k][2:] != b[k][2:]}
check(set(a) == set(b) and m == {'J2', 'J3'}, 'parts moved: %s; the other %d parts (holes H1-H6, core socket J4 ...) are where they were' % (sorted(m), len(b) - 2))
for r in ('J3', 'J2'):
    d = (round(b[r][0] - a[r][0], 3), round(b[r][1] - a[r][1], 3))
    pads = {(p[0], p[1], round(p[4], 2)): p for p in new['pads'] if p[0] == r}
    check(d == (O['dx'][r], 0) and a[r][2:] == b[r][2:], '%s: (%.3f, %.3f) -> (%.3f, %.3f), rotation and side unchanged' % (r, *a[r][:2], *b[r][:2]))

def copper(G):
    o = collections.defaultdict(collections.Counter)
    for l in G['lines']:
        if l[2] in (1, 2, 15, 16):
            o[l[1]][(l[2],) + tuple(sorted([(round(l[3], 3), round(l[4], 3)), (round(l[5], 3), round(l[6], 3))])) + (round(l[7], 3),)] += 1
    for v in G['vias']:
        o[v[1]][('via', round(v[2], 3), round(v[3], 3), round(v[4], 3))] += 1
    return o
co, cn = copper(old), copper(new)
ch = {n: (sum((co[n] - cn[n]).values()), sum((cn[n] - co[n]).values())) for n in set(co) | set(cn) if co[n] != cn[n]}
check(set(ch) == {l[0] for l in O['lines']}, 'nets with changed tracks/vias (removed, added): %s' % dict(sorted(ch.items())))
w = lambda G: {n: {(l[2], l[7]) for l in G['lines'] if l[1] == n and l[2] in (1, 2, 15, 16)} for n in ch}
check(w(old) == w(new), 'same layers and track widths on the changed nets')

def length(G, net, stubs=()):
    return sum(math.dist(l[3:5], l[5:7]) for l in G['lines'] if l[1] == net and l[2] in (1, 2, 15, 16))
def route(G, net, a, b):
    """Shortest copper path between two pads (tracks; a via counts 0), mm."""
    import heapq
    k = lambda x, y: (round(x, 2), round(y, 2))
    g = collections.defaultdict(list)
    for l in G['lines']:
        if l[1] == net and l[2] in (1, 2, 15, 16):
            p, q = (l[2],) + k(*l[3:5]), (l[2],) + k(*l[5:7])
            d = math.dist(l[3:5], l[5:7]); g[p].append((q, d)); g[q].append((p, d))
    nodes = list(g)
    for v in G['vias']:
        if v[1] == net:
            n = [x for x in nodes if math.dist(x[1:], v[2:4]) < .05]
            for i in n:
                g[i] += [(j, 0) for j in n if j != i]
    for p in G['pads']:
        if p[2] == net and p[3] in (1, 2) and isinstance(p[7][1], (int, float)):   # track ends on the same pad belong together
            ww, hh = p[7][1] * .0127, p[7][2] * .0127
            if round(p[6]) % 180 == 90:
                ww, hh = hh, ww
            n = [x for x in nodes if x[0] == p[3] and abs(x[1] - p[4]) <= ww and abs(x[2] - p[5]) <= hh]
            for i in n:
                g[i] += [(j, math.dist(i[1:], j[1:])) for j in n if j != i]
    P = {(p[0], p[1]): p for p in G['pads']}
    s, t = P[a], P[b]
    near = lambda p: min((math.dist(x[1:], p[4:6]), x) for x in g if x[0] == p[3])
    (d0, s), (d1, t) = near(s), near(t)
    best, h = {s: 0}, [(0, s)]
    while h:
        d, n = heapq.heappop(h)
        if n == t:
            return d + d0 + d1
        if d > best.get(n, 9e9):
            continue
        for q, e in g[n]:
            if d + e < best.get(q, 9e9):
                best[q] = d + e; heapq.heappush(h, (d + e, q))
for label, dp, dm in (('A side (A6/A7)', 'A6', 'A7'), ('B side (B6/B7)', 'B6', 'B7')):
    r = [[route(G, 'USB_DP', ('J2', dp), ('U17', '7')), route(G, 'USB_DM', ('J2', dm), ('U17', '6'))] for G in (old, new)]
    if None in r[0] + r[1]:
        check(False, 'USB path not found %s %s' % (label, r)); continue
    print('INFO USB %s J2 -> U17: D+ %.2f -> %.2f mm, D- %.2f -> %.2f mm, difference (D- minus D+) %.2f -> %.2f mm' % (label, r[0][0], r[1][0], r[0][1], r[1][1], r[0][1] - r[0][0], r[1][1] - r[1][0]))
    check(abs((r[1][1] - r[1][0]) - (r[0][1] - r[0][0])) < .02, 'USB length difference unchanged, %s' % label)
print('INFO total copper: ' + ', '.join('%s %.2f -> %.2f mm' % (n, length(old, n), length(new, n)) for n in ('USB_DP', 'USB_DM', 'CC1', 'CC2')))
H = {k: b[k][:2] for k in b if k[0] == 'H'}
p1 = [next(p for p in G['pads'] if p[0] == 'J3' and p[1] == '1') for G in (old, new)]
print('INFO J3 pin 1: (%.3f, %.3f) -> (%.3f, %.3f); from H3 dx %.2f -> %.2f, from H4 dx %.2f -> %.2f' % (*p1[0][4:6], *p1[1][4:6], p1[0][4] - H['H3'][0], p1[1][4] - H['H3'][0], p1[0][4] - H['H4'][0], p1[1][4] - H['H4'][0]))
raise SystemExit(1 if fail else 0)
