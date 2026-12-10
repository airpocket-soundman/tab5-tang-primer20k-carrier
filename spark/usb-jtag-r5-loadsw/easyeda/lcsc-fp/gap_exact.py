"""Exact (vector) gap between the filled regions and the drawn tracks of one copper layer, without rasterising.
usage: python gap_exact.py GERBER.zip SUFFIX"""
import re, sys, zipfile, math, collections
import numpy as np
sys.stdout.reconfigure(encoding='utf8')
z = zipfile.ZipFile(sys.argv[1])
text = next(z.read(n).decode('utf8', 'replace') for n in z.namelist() if n.lower().endswith(sys.argv[2].lower()))
scale = 10 ** int(re.search(r'%FSLAX\d(\d)', text).group(1))
body = re.sub(r'%[^%]*%', lambda m: m.group(0).replace('*', '~') if m.group(0).startswith('%AM') else m.group(0), text, flags=re.S)
widths = {int(a): float(b) for a, b in re.findall(r'%ADD(\d+)C,([\d.]+)', text)}
cur, ap, region, pts, edges, tracks, other = (0.0, 0.0), None, False, [], [], [], 0
for s in (t.strip() for t in re.sub(r'%.*?%', '', text, flags=re.S).split('*')):
    if not s or s.startswith('G04'):
        continue
    if s == 'G36':
        region = True
        continue
    if s == 'G37':
        region = False
        continue
    d = re.match(r'^(?:G54)?D(\d+)$', s)
    if d and int(d.group(1)) >= 10:
        ap = int(d.group(1))
        continue
    m = re.match(r'^(?:G0?[123])?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+)?(?:J-?\d+)?(?:D0?(\d))?$', s)
    if not m or not (m.group(1) or m.group(2)):
        continue
    new = (int(m.group(1)) / scale if m.group(1) else cur[0], int(m.group(2)) / scale if m.group(2) else cur[1])
    code = int(m.group(3) or 1)
    if code == 1:
        if region:
            edges.append((cur, new))
        elif ap in widths:
            tracks.append((cur, new, widths[ap]))
    cur = new
E = np.array(edges)
A, B = E[:, 0], E[:, 1]


def seg_dist(p, a, b):
    ab = b - a
    t = np.clip(((p - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12), 0, 1)
    return np.linalg.norm(p - (a + ab * t[..., None]), axis=-1)


hist, worst = collections.Counter(), []
for a, b, w in tracks:
    a, b = np.array(a), np.array(b)
    lo, hi = np.minimum(a, b) - 0.5, np.maximum(a, b) + 0.5
    sel = ~((np.maximum(A, B) < lo).any(1) | (np.minimum(A, B) > hi).any(1))
    if not sel.any():
        continue
    As, Bs = A[sel], B[sel]
    d = min(seg_dist(a, As, Bs).min(), seg_dist(b, As, Bs).min(), seg_dist(As, a, b).min(), seg_dist(Bs, a, b).min()) - w / 2
    if d > 0.01:            # <= 0: the region belongs to the same net as the track
        hist[round(float(d), 3)] += 1
        worst.append((round(float(d), 4), tuple(np.round((a + b) / 2, 3).tolist()), w))
worst.sort()
print('region edges', len(edges), '| tracks', len(tracks))
print('most common track-to-fill gaps (mm):', sorted(hist.items(), key=lambda t: -t[1])[:8])
print('smallest:', worst[:5])
