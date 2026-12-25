"""Work out the board edit r5m -> r5n: J3 (Tab5 M5-Bus header) 0.5 mm to the right, J2 (USB-C) 2.0 mm to the left.
usage: python make_ops.py geometry-start.json OUT-ops.json      (mm; EasyEDA axes, y negative downwards)
Every new track is checked against all remaining copper, holes and the board edge."""
import json, math, sys
sys.stdout.reconfigure(encoding='utf8')
G = json.load(open(sys.argv[1], encoding='utf8'))
DJ3, DJ2 = 0.5, -2.0
EDGE = 2.0                                   # left board edge
R3 = 66.9 * .0254 / 2                        # J3 pad radius
line = {l[0]: l for l in G['lines']}
dele, L = [], []


def path(net, lay, w, *pts):
    for a, b in zip(pts, pts[1:]):
        if math.dist(a, b) > 1e-4:
            L.append([net, lay, round(a[0], 5), round(a[1], 5), round(b[0], 5), round(b[1], 5), w])


def drop(net, lay, *ids):
    for i in ids:
        assert line[i][1] == net and line[i][2] == lay, (i, line[i])
        assert i not in dele, i
        dele.append(i)


# ---- J3: other nets that would touch the moved pads, moved over (same layer, same width, no via)
drop('+3V3', 1, 'ie2487', 'ie2522', 'ie2399')
path('+3V3', 1, .3, (56.5, -20), (58, -21.5), (58, -22.3), (58.65147, -22.95147))
drop('+3V3', 1, 'ie2549', 'ie2547', 'ie2460')
path('+3V3', 1, .3, (63.8, -52.3), (57.9, -58.2), (57.9, -58.5), (56.9, -59.5))
drop('HPD_B', 1, 'ie3845', 'ie3840', 'ie3837', 'ie3831', 'ie3836')
path('HPD_B', 1, .127, (53.1, -31.2), (55.3, -31.2), (55.5, -31.4), (55.5, -33.3), (55.7, -33.5), (56.3, -33.5))
drop('JTAG_TDI', 1, 'ie4495', 'ie4481', 'ie4484', 'ie4497', 'ie4478', 'ie4490', 'ie4476')
path('JTAG_TDI', 1, .127, (53.85, -51.5), (55.15, -51.5), (55.5, -51.85), (55.5, -53.75), (55.7, -53.95), (57.48, -53.95), (57.88, -54.35), (57.88, -55.9), (57.65, -56.13), (57.65, -56.5))
# ---- J3: nets that end on a J3 pad and also have to move
J3 = {p[1]: (p[4], p[5]) for p in G['pads'] if p[0] == 'J3'}
N3 = {p[1]: p[2] for p in G['pads'] if p[0] == 'J3'}
new = lambda n: (J3[n][0] + DJ3, J3[n][1])
special = {'16', '12', '20', '25', '27', '29'}
x, y = new('16')
drop('M_AUX2', 1, 'ie3114', 'ie3111', 'ie3117', 'ie3110')
path('M_AUX2', 1, .127, (x, y), (x, -39.829), (57.9, -38.7), (57.9, -36.7), (58.2, -36.4))
x, y = new('12')
drop('TAB_3V3', 16, 'ie4610', 'ie4613', 'ie4616', 'ie4615', 'ie4611', 'ie4614')
path('TAB_3V3', 16, .127, (x, y), (x, -35.071), (57.5, -35.8), (57.5, -36.5), (57.86, -36.86), (57.86, -47), (58.46, -47.6), (58.46, -47.96), (63.9, -53.4))
x, y = new('20')
drop('M_D4', 16, 'ie4817', 'ie4812', 'ie4815', 'ie4814')
path('M_D4', 16, .127, (x, y), (x, -45.129), (55.5, -46.4), (55.5, -53.6), (55.7, -53.8), (57.4, -53.8))
drop('TAB_HVIN', 16, 'ie4678', 'ie4683')
path('TAB_HVIN', 16, .5, new('29'), new('27'), new('25'), (53.73, -52.63))
# ---- J3: all other pins. The track outside the pad stays where it is; inside the pad a short piece leads to the new centre.
for n in J3:
    net, c = N3[n], new(n)
    if not net or n in special:
        continue
    own = [l for l in G['lines'] if l[1] == net and l[0] not in dele]
    at = lambda q: [l for l in own if min(math.dist(l[3:5], q), math.dist(l[5:7], q)) < 1e-3]
    first = [l for l in own if min(math.dist(l[3:5], J3[n]), math.dist(l[5:7], J3[n])) < 0.06]
    if not first:
        continue
    assert len(first) == 1, (n, first)
    cur, seg = (first[0][3:5] if math.dist(first[0][3:5], J3[n]) < math.dist(first[0][5:7], J3[n]) else first[0][5:7]), first[0]
    while True:
        far = seg[5:7] if math.dist(seg[3:5], cur) < 1e-3 else seg[3:5]
        if math.dist(far, c) > R3:
            break
        drop(net, seg[2], seg[0])
        nxt = [l for l in at(far) if l[0] != seg[0]]
        assert len(nxt) == 1, (n, far, nxt)
        cur, seg = far, nxt[0]
    drop(net, seg[2], seg[0])
    d = (far[0] - cur[0], far[1] - cur[1])
    hits = []
    if abs(d[0]) > 1e-6:
        hits.append((c[0], cur[1] + (c[0] - cur[0]) * d[1] / d[0]))
    if abs(d[1]) > 1e-6:
        hits.append((cur[0] + (c[1] - cur[1]) * d[0] / d[1], c[1]))
    hits = [h for h in hits if math.dist(h, c) < 0.55 and (far[0] - h[0]) * d[0] + (far[1] - h[1]) * d[1] > 0]
    h = min(hits, key=lambda h: math.dist(h, c))
    path(net, seg[2], seg[7], c, h, far)
    print('J3.%s %s: joint %.2f mm from the new centre' % (n, net, math.dist(h, c)))
# ---- J2: the short tracks next to the connector move with it; the tracks to the right get 2.0 mm longer
SH = {'USB_DP': ['ie3725', 'ie3731', 'ie3736', 'ie3737', 'ie3740', 'c645edc0ec4c429e'],
      'USB_DM': ['ie3747', 'ie3748', 'ie3750', 'ie3751', 'ie3752', 'ie3753', 'ie3756', 'ie3760', 'ie3764', '13f046f05324a743', '728755977d04af3d'],
      'CC2': ['ie3773', 'ie3774'], 'VBUS_PD': ['ie2177']}
for net, ids in SH.items():
    drop(net, 1, *ids)
    for i in ids:
        l = line[i]
        path(net, 1, l[7], (l[3] + DJ2, l[4]), (l[5] + DJ2, l[6]))
for net, i, end in (('USB_DP', 'ie3726', 0), ('USB_DM', 'ie3746', 0), ('CC1', 'ie3718', 1), ('VBUS_PD', 'ie2167', 0), ('VBUS_PD', 'ie2184', 0)):
    drop(net, 1, i)
    p = [list(line[i][3:5]), list(line[i][5:7])]
    p[end][0] += DJ2
    path(net, 1, line[i][7], *p)
drop('CC2', 16, 'ie3778', 'ie3777')
V = [['CC2', 8.6184 + DJ2, -28.0609, 0.29972, 0.59944]]
delv = ['ie3776']
path('CC2', 16, .127, (6.6184, -28.0609), (6.6184, -27.537), (14.6677, -19.4877))


# ---- clearance of the new copper and of the moved pads against everything that stays
def segd(p, q, r, s):
    def pt(a, b, c):
        d = (c[0] - b[0], c[1] - b[1]); n = d[0] ** 2 + d[1] ** 2
        t = 0 if not n else max(0, min(1, ((a[0] - b[0]) * d[0] + (a[1] - b[1]) * d[1]) / n))
        return math.dist(a, (b[0] + t * d[0], b[1] + t * d[1]))
    o = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if o(p, q, r) * o(p, q, s) < 0 and o(r, s, p) * o(r, s, q) < 0:
        return 0
    return min(pt(p, r, s), pt(q, r, s), pt(r, p, q), pt(s, p, q))


ALL = {1, 2, 15, 16}
old = [(l[1], {l[2]}, tuple(l[3:5]), tuple(l[5:7]), l[7] / 2, 'line ' + l[0]) for l in G['lines'] if l[0] not in dele and l[2] in ALL]
old += [(v[1], ALL, (v[2], v[3]), (v[2], v[3]), v[4] / 2, 'via ' + v[0]) for v in G['vias'] if v[0] not in delv]
moved = []
for p in G['pads']:
    x = p[4] + {'J3': DJ3, 'J2': DJ2}.get(p[0], 0)
    y = p[5]
    if isinstance(p[7][1], (int, float)):
        w, h = p[7][1] * .0254, p[7][2] * .0254
        if round(p[6]) % 180 == 90:
            w, h = h, w
    elif p[0] == 'J2':
        w, h = 1.3, .6                       # the four wide power/GND pads
    else:
        continue
    # a rectangle as a bundle of round-ended strokes (inside the true outline except for the last 0.05 mm of the corners)
    k = 0.05 if p[7][0] in ('RECT', 'POLYGON') else min(w, h) / 2
    if k == 0.05:
        c = [(x - w / 2 + k, y - h / 2 + k), (x + w / 2 - k, y - h / 2 + k), (x + w / 2 - k, y + h / 2 - k), (x - w / 2 + k, y + h / 2 - k)]
        st = list(zip(c, c[1:] + c[:1])) + [((x, y), (x, y))]
    else:
        st = [((x - w / 2 + k, y), (x + w / 2 - k, y)) if w > h else ((x, y - h / 2 + k), (x, y + h / 2 - k))]
    for a, b in st:
        it = (p[2] or 'nc-%s.%s' % (p[0], p[1]), ALL if p[3] == 12 else {p[3]}, a, b, k, 'pad %s.%s' % (p[0], p[1]))
        (moved if p[0] in ('J2', 'J3') else old).append(it)
PEG = [(8.57091 + DJ2 + 1.2056, -25.99998 + s * 2.9) for s in (-1, 1)]       # J2 plastic pegs, 0.6 mm holes without plating
newc = [(l[0], {l[1]}, (l[2], l[3]), (l[4], l[5]), l[6] / 2, 'new line') for l in L] + [(v[0], ALL, (v[1], v[2]), (v[1], v[2]), v[4] / 2, 'new via') for v in V] + moved
worst = []
for i, n in enumerate(newc):
    for m in old + newc[i + 1:]:
        if n[0] != m[0] and n[1] & m[1] and not (n[5][:6] == m[5][:6] and n[5][:3] == 'pad'):
            worst.append((round(segd(n[2], n[3], m[2], m[3]) - n[4] - m[4], 3), n[0], n[5], n[2], n[3], m[0], m[5], m[2], m[3]))
worst.sort(key=lambda t: t[0])
peg = sorted((round(segd(q, q, m[2], m[3]) - .3 - m[4], 3), m[0], m[5]) for q in PEG for m in old + newc)
edge = sorted((round(min(n[2][0], n[3][0]) - n[4] - EDGE, 3), n[0], n[5]) for n in newc)
# hole walls: moved J3 holes, J2 slots/pegs and the new via against every other hole
hole = lambda p, dx: (((p[4] + dx, p[5]),) * 2, .5) if p[0] == 'J3' else ((((p[4] + dx - (s := (p[8][2] - p[8][1]) * .0254 / 2)), p[5]), (p[4] + dx + s, p[5])), p[8][1] * .0254 / 2)
H = [(*hole(p, DJ3 if p[0] == 'J3' else DJ2), p[0] + '.' + p[1]) for p in G['pads'] if p[0] in ('J2', 'J3') and p[3] == 12] + [((q, q), .3, 'peg') for q in PEG] + [(((v[1], v[2]),) * 2, v[3] / 2, 'new via') for v in V]
O = [(((v[2], v[3]),) * 2, v[5] / 2, v[0]) for v in G['vias'] if v[0] not in delv] + [(((p[4], p[5]),) * 2, p[8][1] * .0254 / 2, p[0] + '.' + p[1]) for p in G['pads'] if p[8] and p[3] == 12 and p[0] not in ('J2', 'J3')]
wall = sorted((round(segd(*a[0], *b[0]) - a[1] - b[1], 3), a[2], b[2]) for i, a in enumerate(H) for b in O + H[i + 1:])
print('delete lines', len(dele), 'vias', len(delv), '| new lines', len(L), 'vias', len(V))
print('smallest copper gaps (mm):', *worst[:12], sep='\n  ')
print('J2 pegs to copper:', peg[:3], '| new copper to the left edge:', edge[:2], '| hole walls:', wall[:3])
face = 8.57091 + DJ2 - 200.547 * .0254
print('J2 face at x = %.3f: %.3f mm outside the board edge (was %.3f mm inside)' % (face, EDGE - face, face - DJ2 - EDGE))
json.dump({'delete_lines': dele, 'delete_vias': delv, 'lines': L, 'vias': V, 'dx': {'J3': DJ3, 'J2': DJ2}}, open(sys.argv[2], 'w'), indent=1)
assert worst[0][0] >= 0.127 and wall[0][0] >= .25 and peg[0][0] >= .2 and edge[0][0] >= .3
