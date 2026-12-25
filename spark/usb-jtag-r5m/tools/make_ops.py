"""Work out the board edit (r5l -> r5m) from the exported r5l geometry and check the new copper against everything else.
usage: python make_ops.py geometry-r5l.json OUT-ops.json      (mm; EasyEDA axes, y negative downwards)"""
import json, math, sys
G = json.load(open(sys.argv[1], encoding='utf8'))
LEDX, LEDY, RESY, LABY = [62.5, 66.5, 70.5, 74.5], -3.0, -4.55, -1.85
RP, DP = 0.82448, 0.7874                 # pad centre offsets of the 0603 resistor / LED footprints
near = lambda a, b, c, d, t=0.02: abs(a - c) < t and abs(b - d) < t
pad = {(p[0], p[1]): p for p in G['pads']}
# ---- what goes away
del_l, del_v = [], []
for l in G['lines']:
    i, net, lay, x1, y1, x2, y2, w = l
    upper = min(-y1, -y2) < 24 and max(-y1, -y2) < 24 and max(x1, x2) < 76
    if net in ('SW_PGM', 'LED0_A', 'LED1_A', 'LED2_A', 'LED3_A'):
        del_l.append(i)
    elif net == 'PD_CFG1' and lay == 1 and 39 < x1 < 43 and -y1 < 11:
        del_l.append(i)
    elif net == 'PD_CFG1' and lay == 2 and near(x1, y1, 40.7, -11) and near(x2, y2, 40.5, -10.8):
        del_l.append(i)
    elif net == 'F_LED0' and lay == 1 and upper:
        del_l.append(i)
    elif net == 'F_LED1' and lay in (1, 2) and upper:
        del_l.append(i)
    elif net in ('F_LED2', 'F_LED3') and lay == 1 and upper:
        del_l.append(i)
for v in G['vias']:
    if v[1] in ('SW_PGM', 'LED0_A', 'LED1_A', 'LED2_A', 'LED3_A') or v[1] == 'PD_CFG1' and near(v[2], v[3], 40.5, -10.8) \
            or v[1] == 'F_LED1' and (near(v[2], v[3], 60.8, -22.9) or near(v[2], v[3], 52.8, -18.4)):
        del_v.append(v[0])
# GND stubs that belonged to the old places (SW4 pad 4 and the four LEDs): follow each chain up to a via or another pad
starts = [pad[('SW4', '4')]] + [pad[('D%d' % n, '1')] for n in (5, 6, 7, 8)]
gnd = [l for l in G['lines'] if l[1] == 'GND']
for s in starts:
    todo = [(s[4], s[5])]
    while todo:
        x, y = todo.pop()
        for l in gnd:
            if l[0] in del_l:
                continue
            for a, b in ((l[3:5], l[5:7]), (l[5:7], l[3:5])):
                if near(a[0], a[1], x, y, 0.3 if (x, y) == (s[4], s[5]) else 0.02):
                    del_l.append(l[0])
                    if not any(v[1] == 'GND' and near(v[2], v[3], *b, 0.05) for v in G['vias']) and not any(p[2] == 'GND' and near(p[4], p[5], *b, 0.3) for p in G['pads']):
                        todo.append(tuple(b))
                    break
# ---- new copper
L, V = [], []
def path(net, lay, w, *pts):
    for a, b in zip(pts, pts[1:]):
        L.append([net, lay, *a, *b, w])
P = lambda r, n: (pad[(r, n)][4], pad[(r, n)][5])
path('SW_PGM', 1, 0.25, P('SW4', '4'), (42.95, -8.5), (38.7, -8.5), (37.7, -7.5), P('R94', '2'))
path('PD_CFG1', 2, 0.25, P('SW4', '6'), (40.7, -11.0))
for i, x in enumerate(LEDX):
    path('LED%d_A' % i, 1, 0.127, (x + DP, LEDY), (x + RP, RESY))
    path('GND', 1, 0.25, (x - DP, LEDY), (x - 2.2, LEDY))
    V.append(['GND', x - 2.2, LEDY, 0.29972, 0.59944])
via = lambda net, x, y: V.append([net, x, y, 0.29972, 0.59944])
R1 = [(x - RP, RESY) for x in LEDX]
via('F_LED0', 62.6, -5.7)
path('F_LED0', 1, 0.127, R1[0], (62.6, -5.7))
path('F_LED0', 2, 0.127, (62.6, -5.7), (63.0, -6.1), (63.0, -13.2))
via('F_LED1', 66.6, -5.7)
path('F_LED1', 1, 0.127, R1[1], (66.6, -5.7))
path('F_LED1', 16, 0.127, (66.6, -5.7), (60.8, -11.5), (60.8, -22.9))
path('F_LED2', 1, 0.127, (70.0, -6.5), (70.0, -4.87), R1[2])
path('F_LED3', 1, 0.127, (73.3, -6.5), (73.3, -4.93), R1[3])
moves = {}
for i, x in enumerate(LEDX):
    moves['D%d' % (5 + i)] = [x, LEDY]
    moves['R%d' % (42 + i)] = [x, RESY]
padnets = {'3': 'GND', '4': 'SW_PGM', '5': '', '6': 'PD_CFG1'}
# ---- clearance of the new copper against all remaining copper (centre-line distances)
def segd(p, q, r, s):
    def pt(a, b, c):
        d = (c[0] - b[0], c[1] - b[1]); n = d[0] ** 2 + d[1] ** 2
        t = 0 if not n else max(0, min(1, ((a[0] - b[0]) * d[0] + (a[1] - b[1]) * d[1]) / n))
        return math.dist(a, (b[0] + t * d[0], b[1] + t * d[1]))
    o = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if o(p, q, r) * o(p, q, s) < 0 and o(r, s, p) * o(r, s, q) < 0:
        return 0
    return min(pt(p, r, s), pt(q, r, s), pt(r, p, q), pt(s, p, q))
items = [(l[1], {l[2]}, tuple(l[3:5]), tuple(l[5:7]), l[7] / 2, 'line') for l in G['lines'] if l[0] not in del_l and l[2] in (1, 2, 15, 16)]
items += [(v[1], {1, 2, 15, 16}, (v[2], v[3]), (v[2], v[3]), v[4] / 2, 'via') for v in G['vias'] if v[0] not in del_v]
for p in G['pads']:
    net, x, y = p[2], p[4], p[5]
    if p[0] == 'SW4' and p[1] in padnets:
        net = padnets[p[1]] or 'nc-SW4.' + p[1]
    if p[0] in moves:
        ox, oy = next((c[1], c[2]) for c in G['comps'] if c[0] == p[0])
        x, y = x - ox + moves[p[0]][0], y - oy + moves[p[0]][1]
    if not isinstance(p[7][1], (int, float)):
        continue
    w, h = p[7][1] * .0254, p[7][2] * .0254
    if round(p[6]) % 180 == 90:
        w, h = h, w
    r = min(w, h) / 2
    a, b = ((x - w / 2 + r, y), (x + w / 2 - r, y)) if w > h else ((x, y - h / 2 + r), (x, y + h / 2 - r))
    items.append((net or 'nc-%s.%s' % (p[0], p[1]), {1, 2, 15, 16} if p[3] == 12 else {p[3]}, a, b, r * (1 if w != h else 1), p[0] + '.' + p[1]))
new = [(l[0], {l[1]}, (l[2], l[3]), (l[4], l[5]), l[6] / 2, 'new line') for l in L] + [(v[0], {1, 2, 15, 16}, (v[1], v[2]), (v[1], v[2]), v[4] / 2, 'new via') for v in V]
worst = []
for i, n in enumerate(new):
    for m in items + new[i + 1:]:
        if n[0] != m[0] and n[1] & m[1]:
            worst.append((round(segd(n[2], n[3], m[2], m[3]) - n[4] - m[4], 3), n[0], n[5], n[2], m[0], m[5], m[2]))
worst.sort()
print('delete lines', len(del_l), 'vias', len(del_v), '| new lines', len(L), 'vias', len(V))
print('smallest gaps (mm):', *worst[:6], sep='\n  ')
json.dump({'delete_lines': del_l, 'delete_vias': del_v, 'lines': L, 'vias': V, 'moves': moves, 'padnets': padnets,
           'ledx': LEDX, 'ledy': LEDY, 'laby': LABY}, open(sys.argv[2], 'w'), indent=1)
assert worst[0][0] >= 0.127
left = [(l[1], l[0], l[2:7]) for l in G['lines'] if l[0] in del_l and l[1] == 'GND']
print('GND stubs removed:', *left, sep='\n  ')
