"""Find new places for the part references that collide on the top silkscreen (references only; nothing else moves).
usage: python place_refs.py GERBER.zip silkinfo.json geometry.json OUT-refs.json
Obstacles: mask openings, holes (vias too), all silkscreen ink and text boxes that stay, and the area of every part (box around its pads and body)."""
import json, math, sys, zipfile
from pathlib import Path
import numpy as np
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerber_raster import Canvas, render
from cmp_drill import load
sys.stdout.reconfigure(encoding='utf8')
MOVE = ['JP1', 'JP3', 'Q13', 'Q15', 'Q7', 'Q8', 'Q2', 'U1', 'U4', 'U5', 'R93']          # R95 is free as soon as Q15 has moved
R, GAP = .025, .12
z = zipfile.ZipFile(sys.argv[1])
T = json.load(open(sys.argv[2], encoding='utf8'))['result']
G = json.load(open(sys.argv[3], encoding='utf8'))
def layer(s):
    cv = Canvas(-1, -1, 126, 79, R)
    render(next(z.read(n).decode('utf8', 'replace') for n in z.namelist() if n.lower().endswith(s)), cv)
    return cv.array()
S, K = layer('.gto'), layer('.gts')
H = Canvas(-1, -1, 126, 79, R)
for p, d, a, b in load(sys.argv[1]):
    H.stroke(a, b, d, 1)
H = H.array()
ix = lambda x: int(round((x - 2 + 1) / R))          # board axes: x right, y down
iy = lambda y: int(round((y - 79 + 79 + 0) / R))
cell = lambda b: (slice(iy(b[1]), iy(b[3]) + 1), slice(ix(b[0]), ix(b[2]) + 1))   # b = x0, y0, x1, y1 (y down)
flip = lambda b: (b[0], -b[3], b[2], -b[1])
info = {t[2]: t for t in T if t[0] == 'Designator' and t[1] == 3}
# all present ink counts as an obstacle, also that of the references that will move away
fixed = np.zeros_like(S)
for t in T:
    if t[1] == 3 and not (t[0] == 'Designator' and t[2] in MOVE):
        fixed[cell(flip(t[9]))] = True
parts = {}
for p in G['pads']:
    if p[3] == 2 or p[0][0] == 'H':
        continue
    if isinstance(p[7][1], (int, float)):
        w, h = p[7][1] * .0127, p[7][2] * .0127
        if round(p[6]) % 180 == 90:
            w, h = h, w
    else:
        w = h = .65
    b = parts.setdefault(p[0], [9e9, 9e9, -9e9, -9e9])
    b[0], b[1], b[2], b[3] = min(b[0], p[4] - w), min(b[1], -p[5] - h), max(b[2], p[4] + w), max(b[3], -p[5] + h)
parts.pop('J3', None)
body = np.zeros_like(S)
BIG = {'J4'}                                         # the core board is above its socket area, texts there stay readable before it is fitted
for r, b in parts.items():
    if r not in BIG:
        body[cell(b)] = True
near = np.ones((2 * int(GAP / R) + 1,) * 2)
hard = ndimage.binary_dilation(S | K, near) | H | ndimage.binary_dilation(fixed, np.ones((5, 5))) | body
cum = np.pad(hard.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
free = lambda b: (lambda s: cum[s[0].stop, s[1].stop] - cum[s[0].start, s[1].stop] - cum[s[0].stop, s[1].start] + cum[s[0].start, s[1].start] == 0)(cell(b))
def dist(a, b):
    return math.hypot(max(0, a[0] - b[2], b[0] - a[2]), max(0, a[1] - b[3], b[1] - a[3]))
out, taken = {}, []
for r in MOVE:
    b = flip(info[r][9]); w, h = b[2] - b[0], b[3] - b[1]
    L, D = (h, w) if round(info[r][5]) % 180 == 90 else (w, h)      # length and height of the text
    P = parts[r]; best = []
    for size in ([1.0] if D <= .8 else [1.0, .8 / D]):
        for rot, (w, h) in ((0, (L * size, D * size)), (90, (D * size, L * size))):
            for x in np.arange(P[0] - 3 - w, P[2] + 3, .05):
                for y in np.arange(P[1] - 3 - h, P[3] + 3, .05):
                    c = (x, y, x + w, y + h)
                    if c[0] < 2.4 or c[1] < 1.4 or c[2] > 126.6 or c[3] > 78.6 or not free(c) or any(dist(c, t) < .15 for t in taken):
                        continue
                    d = dist(c, P); o = min((dist(c, q), k) for k, q in parts.items() if k != r)
                    mid = abs((c[0] + c[2] - P[0] - P[2]) / 2) if d and (c[1] >= P[3] or c[3] <= P[1]) else abs((c[1] + c[3] - P[1] - P[3]) / 2)
                    best.append((d + .4 * mid + (.3 if rot else 0) + (1.0 if size < 1 else 0) + (3 * (d - o[0] + .1) if o[0] < d + .1 else 0), round(d, 2), round(o[0], 2), o[1], rot, round(size * D, 3), tuple(round(float(v), 3) for v in c)))
    best.sort()
    print(r, 'now', tuple(round(v, 2) for v in b), 'part', tuple(round(v, 2) for v in P), 'places', len(best))
    for q in best[:1] + [q for q in best if q[4] != (best[0][4] if best else 0)][:1] + [q for q in best if best[0][5] != q[5]][:1]:
        print('    score %.2f own %.2f next %.2f %s rot %d size %.3f box %s' % q)
    if best:
        out[r] = {'rot': best[0][4], 'size': best[0][5], 'box': best[0][6]}
        taken.append(best[0][6])
json.dump(out, open(sys.argv[4], 'w'), indent=1)
