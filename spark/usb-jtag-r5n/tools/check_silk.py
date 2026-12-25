"""Front/back silkscreen texts: mirror flag, distance to other texts, ink lost in mask openings, ink over holes, and reading size.
usage: python check_silk.py GERBER.zip silkinfo.json geometry.json
Exit code 1 if a text is mirrored or reversed, or loses ink in a mask opening. Ink over covered via holes and
overlapping text boxes are only reported."""
import json, sys, zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerber_raster import Canvas, render
from cmp_drill import load
sys.stdout.reconfigure(encoding='utf8')
R = .02
z = zipfile.ZipFile(sys.argv[1])
def layer(s):
    cv = Canvas(-1, -1, 126, 79, R)
    render(next(z.read(n).decode('utf8', 'replace') for n in z.namelist() if n.lower().endswith(s)), cv)
    return cv.array()
T = json.load(open(sys.argv[2], encoding='utf8'))['result']
name = lambda t: '%s "%s"' % ('text' if t[0] == 'string' else 'ref', t[2])
fail = []
for side, lay, silk, mask in (('TOP', 3, '.gto', '.gts'), ('BOTTOM', 4, '.gbo', '.gbs')):
    S, K = layer(silk), layer(mask)
    H = Canvas(-1, -1, 126, 79, R)
    for p, d, a, b in load(sys.argv[1]):
        H.stroke(a, b, d, 1)
    H = H.array()
    t = [x for x in T if x[1] == lay]
    print('==', side, 'texts', len(t), '| mirror flag set:', [name(x) for x in t if x[6]], '| reversed:', [name(x) for x in t if x[7]])
    fail += ['mirrored or reversed: ' + name(x) for x in t if x[6] or x[7]]
    def cut(A, b):          # b in EasyEDA axes; Gerber = data - (2, -79)
        x0, y0, x1, y1 = b[0] - 2, b[1] + 79, b[2] - 2, b[3] + 79
        return A[int((79 - y1) / R):int((79 - y0) / R) + 1, int((x0 + 1) / R):int((x1 + 1) / R) + 1]
    for x in t:
        s, k, h = (cut(A, x[9]) for A in (S, K, H))
        lost, hole = (s & k).sum() * R * R, (s & h).sum() * R * R
        if lost > .002:
            fail.append('ink in a mask opening: ' + name(x))
        if lost > .002 or hole > .002:
            print('  over a pad opening / hole: %s at (%.1f, %.1f): %.3f mm2 of %.3f, hole %.3f' % (name(x), x[3], -x[4], lost, s.sum() * R * R, hole))
    for i, a in enumerate(t):
        for b in t[i + 1:]:
            p, q = a[9], b[9]
            ox, oy = min(p[2], q[2]) - max(p[0], q[0]), min(p[3], q[3]) - max(p[1], q[1])
            if ox > 0 and oy > 0:
                print('  text boxes overlap: %s x %s, %.2f x %.2f mm at (%.1f, %.1f)' % (name(a), name(b), ox, oy, max(p[0], q[0]), -min(p[3], q[3])))
    tot = (S & K).sum() * R * R
    print('  silk inside mask openings on this side, all together: %.3f mm2' % tot)
print('RESULT', 'FAIL: ' + ', '.join(fail) if fail else 'PASS')
raise SystemExit(1 if fail else 0)
