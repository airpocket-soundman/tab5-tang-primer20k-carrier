"""Annular ring of plated holes, copper clearance around non-plated holes, and wall between holes.
usage: python check_holes.py GERBER.zip
Exit code 1 if a hole wall is under 0.3 mm, a ring under MIN_RING, or copper is closer than MIN_NPTH to a non-plated hole
(not the 3.2 mm mounting holes, see below)."""
import math, sys, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerber_raster import Canvas, render
from cmp_drill import load
sys.stdout.reconfigure(encoding='utf8')
MIN_RING, MIN_NPTH = 0.075, 0.2        # mm; rings are measured in steps of 0.01 (0.10 in the design reads as 0.08)
z = zipfile.ZipFile(sys.argv[1])
RES = 0.0125
layers = {}
for key, suf in (('F', '.gtl'), ('I1', '.g1'), ('I2', '.g2'), ('B', '.gbl')):
    cv = Canvas(-0.5, -0.5, 125.5, 78.5, RES)
    render(next(z.read(n).decode('utf8', 'replace') for n in z.namelist() if n.lower().endswith(suf)), cv)
    layers[key] = (cv, cv.img.load())
holes = sorted(set((p, d, tuple(sorted([a, b]))) for p, d, a, b in load(sys.argv[1])))


def around(seg, r):
    """Points at distance r from a hole or slot centre line."""
    (ax, ay), (bx, by) = seg
    base = math.atan2(by - ay, bx - ax)
    length = math.dist(seg[0], seg[1])
    for t in range(0, 360, 6):
        th = base + math.radians(t)
        cx, cy = (bx, by) if math.cos(math.radians(t)) >= 0 else (ax, ay)
        yield cx + r * math.cos(th), cy + r * math.sin(th)
    if length:
        nx, ny = -(by - ay) / length, (bx - ax) / length
        for i in range(1, 8):
            x, y = ax + (bx - ax) * i / 8, ay + (by - ay) * i / 8
            yield x + nx * r, y + ny * r
            yield x - nx * r, y - ny * r


def copper(key, x, y):
    cv, px = layers[key]
    a, b = cv.px(x, y)
    return 0 <= a < cv.w and 0 <= b < cv.h and px[int(a), int(b)]


ring_min, npth_min = [], []
for plated, d, seg in holes:
    if plated:
        for key in ('F', 'B'):
            w = 0.0
            while w < 0.5 and all(copper(key, x, y) for x, y in around(seg, d / 2 + w + 0.01)):
                w += 0.01
            ring_min.append((round(w, 2), key, d, seg[0]))
    else:
        for key in layers:
            c = 0.0
            while c < 0.6 and not any(copper(key, x, y) for x, y in around(seg, d / 2 + c + 0.01)):
                c += 0.01
            npth_min.append((round(c, 2), key, d, seg[0]))


def segdist(s, t):
    def pd(p, a, b):
        ab = (b[0] - a[0], b[1] - a[1])
        n = ab[0] ** 2 + ab[1] ** 2
        u = 0 if not n else max(0, min(1, ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / n))
        return math.dist(p, (a[0] + ab[0] * u, a[1] + ab[1] * u))
    return min(pd(s[0], *t), pd(s[1], *t), pd(t[0], *s), pd(t[1], *s))


walls = []
for i, (p, d, s) in enumerate(holes):
    for q, e, t in holes[i + 1:]:
        if abs(s[0][0] - t[0][0]) < 5 and abs(s[0][1] - t[0][1]) < 5:
            w = segdist(s, t) - (d + e) / 2
            if w < 0.3:
                walls.append((round(w, 3), d, s[0], e, t[0]))
ring_min.sort()
npth_min.sort()
print('plated holes', sum(h[0] for h in holes), '| smallest annular ring (outer layers, mm):', ring_min[:4])
per_size = {}
for c, key, d, p in npth_min:
    per_size.setdefault(d, c)
# 0.0 at the 3.2 mm mounting holes: EasyEDA flashes a copper disc of exactly the hole size, which the drill removes
print('non-plated holes', sum(not h[0] for h in holes), '| smallest copper clearance per hole size (mm):', per_size)
print('hole walls under 0.3 mm:', len(walls), sorted(walls)[:5])
fail = [n for n, x in (('hole wall', walls), ('annular ring', ring_min[0][0] < MIN_RING),
                       ('copper near a non-plated hole', [d for d, c in per_size.items() if c < MIN_NPTH and d != 3.2])) if x]
print('RESULT', 'FAIL: ' + ', '.join(fail) if fail else 'PASS')
raise SystemExit(1 if fail else 0)
