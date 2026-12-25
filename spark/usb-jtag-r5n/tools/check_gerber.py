"""Check a Gerber set against the pad-net list, using only the artwork and drill files.
usage: python check_gerber.py GERBER.zip geometry.json
  - opens: pads of one net that are not connected by copper + plated holes
  - shorts: pads of different nets that are connected
  - clearance: places where two different copper islands on a layer are closer than MIN_GAP
  - mask / paste openings over every top SMD pad, vias without mask opening, copper to board edge
Exit code 1 if there is an open, a short, a pad without copper / mask opening / paste, two nets closer than MIN_GAP,
or copper closer than MIN_EDGE to the board edge. Copper without any pad (fill slivers) is only reported.
geometry.json comes from 12-export-geometry.js (EasyEDA data coordinates; Gerber = data - (2, -79))."""
import json, sys, zipfile, math, collections
from pathlib import Path
import numpy as np
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerber_raster import Canvas, render
from cmp_drill import load as load_drill
sys.stdout.reconfigure(encoding='utf8')

RES, MIN_GAP, MIN_EDGE = 0.0125, 0.115, 0.2          # mm; the design rule is 0.127 (raster tolerance allowed)
OFF = (2.0, -79.0)
z = zipfile.ZipFile(sys.argv[1])
G = json.load(open(sys.argv[2], encoding='utf8'))


def find(*suffixes):
    for n in z.namelist():
        if any(n.lower().endswith(s.lower()) for s in suffixes):
            return z.read(n).decode('utf8', 'replace')
    raise KeyError(suffixes)


def raster(*suffixes):
    cv = Canvas(-0.5, -0.5, 125.5, 78.5, RES)
    render(find(*suffixes), cv)
    return cv


LAYERS = {'F': ('.gtl',), 'I1': ('.g1',), 'I2': ('.g2',), 'B': ('.gbl',)}
canv = {k: raster(*v) for k, v in LAYERS.items()}
cu = {k: c.array() for k, c in canv.items()}
holes = load_drill(sys.argv[1])
cv0 = canv['F']


def px(x, y):
    a, b = cv0.px(x, y)
    return min(max(int(b), 0), cv0.h - 1), min(max(int(a), 0), cv0.w - 1)


lab, base = {}, {}
total = 0
for k, a in cu.items():
    l, n = ndimage.label(a, structure=np.ones((3, 3)))
    lab[k], base[k] = l, total
    total += n
parent = list(range(total + 1))


def root(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


def union(a, b):
    parent[root(a)] = root(b)


# plated holes and slots join the layers: take the copper found on the annular ring
npth = 0
for plated, d, p, q in holes:
    if not plated:
        npth += 1
        continue
    ids = []
    for k in lab:
        found = set()
        for c in (p, q):
            for rr in (d / 2 + 0.03, d / 2 + 0.08):
                for t in range(0, 360, 30):
                    r, col = px(c[0] + rr * math.cos(math.radians(t)), c[1] + rr * math.sin(math.radians(t)))
                    v = lab[k][r, col]
                    if v:
                        found.add(v + base[k])
        # on one layer the ring may touch a neighbouring island only at the outer radius: keep the most frequent
        if found:
            counts = collections.Counter()
            for c in (p, q):
                for t in range(0, 360, 15):
                    r, col = px(c[0] + (d / 2 + 0.04) * math.cos(math.radians(t)), c[1] + (d / 2 + 0.04) * math.sin(math.radians(t)))
                    v = lab[k][r, col]
                    if v:
                        counts[v + base[k]] += 1
            if counts:
                ids.append(counts.most_common(1)[0][0])
    for i in ids[1:]:
        union(ids[0], i)

# pads: EasyEDA geometry rows are [ref, num, net, layer, x, y, rot, shape, hole, id]
pads = []
for p in G['pads']:
    ref, num, net, layer, x, y = p[:6]
    gx, gy = x - OFF[0], y - OFF[1]
    # the API reports a 'hole' on four SMD pads of J2 that have none in the drill files: only multi-layer pads (12) have holes
    pads.append((ref, num, net, layer, gx, gy, p[7], p[8] if layer == 12 else None))
net_roots, root_nets, missing = collections.defaultdict(set), collections.defaultdict(set), []
for ref, num, net, layer, x, y, shape, hole in pads:
    if not net:
        continue
    keys = ['F', 'B', 'I1', 'I2'] if (layer == 12 or hole) else (['B'] if layer == 2 else ['F'])
    ids = set()
    for k in keys:
        r, c = px(x, y)
        win = lab[k][max(r - 2, 0):r + 3, max(c - 2, 0):c + 3]
        ids |= {int(v) + base[k] for v in np.unique(win) if v}
    if hole and not ids:
        for k in keys:
            for t in range(0, 360, 20):
                for rr in (0.4, 0.55, 0.7, 0.9):
                    r, c = px(x + rr * math.cos(math.radians(t)), y + rr * math.sin(math.radians(t)))
                    if lab[k][r, c]:
                        ids.add(int(lab[k][r, c]) + base[k])
                if ids:
                    break
            if ids:
                break
    if not ids:
        missing.append((ref, num, net))
        continue
    for i in ids:
        net_roots[net].add(root(i))
        root_nets[root(i)].add(net)
opens = {n: len(r) for n, r in net_roots.items() if len(r) > 1}
shorts = [sorted(n) for n in root_nets.values() if len(n) > 1]
print('copper islands', total, '| plated holes', len(holes) - npth, '| non-plated', npth)
print('nets checked', len(net_roots), '| pads without copper', len(missing), missing[:6])
print('OPEN nets (pads in separate copper groups):', len(opens), dict(list(opens.items())[:10]))
print('SHORTS (different nets joined):', len(shorts), shorts[:10])

# clearance between different islands on the same layer
half = MIN_GAP / 2 / RES
close = collections.Counter()
at = {}
where = []
T, M = 1600, 24
for k, l in lab.items():
    for r0 in range(0, l.shape[0], T):
        for c0 in range(0, l.shape[1], T):
            sub = l[max(r0 - M, 0):r0 + T + M, max(c0 - M, 0):c0 + T + M]
            if not sub.any():
                continue
            dist, (ir, ic) = ndimage.distance_transform_edt(sub == 0, return_indices=True)
            near = sub[ir, ic]
            for ax in (0, 1):
                a = near[:-1, :] if ax == 0 else near[:, :-1]
                b = near[1:, :] if ax == 0 else near[:, 1:]
                da = dist[:-1, :] if ax == 0 else dist[:, :-1]
                db = dist[1:, :] if ax == 0 else dist[:, 1:]
                hit = (a != b) & (da + db + 1 < 2 * half)
                for r, c in zip(*np.nonzero(hit)):
                    key = (k, min(int(a[r, c]), int(b[r, c])), max(int(a[r, c]), int(b[r, c])))
                    gap = (da[r, c] + db[r, c] + 1) * RES
                    if key not in close or gap < close[key]:
                        close[key] = gap
                        # board position (mm) of the closest point, for the report
                        at[key] = (round((max(c0 - M, 0) + int(c)) * RES - 0.5, 2), round(78.5 - (max(r0 - M, 0) + int(r)) * RES, 2))
bad = []
for (k, a, b), gap in close.items():
    na, nb = root_nets.get(root(a + base[k]), set()), root_nets.get(root(b + base[k]), set())
    if root(a + base[k]) != root(b + base[k]):
        bad.append((k, round(gap, 3), sorted(na)[:2], sorted(nb)[:2], at[(k, a, b)]))
bad.sort(key=lambda t: t[1])
print('different-net copper closer than %.3f mm:' % MIN_GAP, len(bad), '| smallest', float(bad[0][1]) if bad else None, [(b[0], float(b[1]), b[2], b[3], b[4]) for b in bad[:5]])
print('  of these below 0.100 mm:', sum(1 for b in bad if b[1] < 0.100))
two_nets = [b for b in bad if b[2] and b[3]]
print('  of these with a net on both sides:', len(two_nets))

# copper to board edge (outline is the 125 x 78 mm rectangle with rounded corners)
edge = min(min(np.nonzero(a)[1].min() * RES - 0.5, 125 - (np.nonzero(a)[1].max() * RES - 0.5),
               np.nonzero(a)[0].min() * RES - 0.5, 78 - (np.nonzero(a)[0].max() * RES - 0.5)) for a in cu.values() if a.any())
print('copper to board edge, minimum (mm):', round(float(edge), 3))

mask, paste = raster('.gts').array(), raster('.gtp').array()


def frac(a, x, y, r=1):
    rr, cc = px(x, y)
    return a[rr - r:rr + r + 1, cc - r:cc + r + 1].mean()


smd = [p for p in pads if p[3] == 1 and not p[7]]
nomask = sorted({(p[0], p[1]) for p in smd if frac(mask, p[4], p[5]) < 0.5})
nopaste = sorted({p[0] for p in smd if frac(paste, p[4], p[5], 6) == 0})
print('top SMD pads', len(smd), '| without mask opening:', len(nomask), nomask[:8])
print('parts with an SMD pad without paste:', nopaste)
vias_open = sum(1 for v in G['vias'] if frac(mask, v[2] - OFF[0], v[3] - OFF[1]) > 0.5)
print('vias', len(G['vias']), '| vias with a mask opening at the centre:', vias_open)
fail = [n for n, x in (('open', opens), ('short', shorts), ('pad without copper', missing), ('two nets too close', two_nets), ('no mask opening', nomask),
                       ('no paste', nopaste), ('copper near the board edge', edge < MIN_EDGE)) if x]
print('RESULT', 'FAIL: ' + ', '.join(fail) if fail else 'PASS')
raise SystemExit(1 if fail else 0)
