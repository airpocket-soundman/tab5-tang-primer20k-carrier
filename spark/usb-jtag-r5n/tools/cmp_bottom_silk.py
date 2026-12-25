"""Bottom silkscreen seen from below: the KiCad r5l master above, this board below. J3's marks sit 0.5 mm further right (top view) on r5n.
usage: python cmp_bottom_silk.py KICAD_GERBERS.zip GERBER.zip OUT.png
Prints, per text, the ink box centre in both and how well the shapes agree directly and when flipped left-right."""
import sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerber_raster import Canvas, render
sys.stdout.reconfigure(encoding='utf8')
R = 0.02
# KiCad plots at absolute page coordinates; find its board frame from the outline
def text(z, suf):
    f = zipfile.ZipFile(z)
    return next(f.read(n).decode('utf8', 'replace') for n in f.namelist() if n.lower().endswith(suf))
def shot(z, box):                       # box = x0, y0, x1, y1 in board axes (y down)
    cv = Canvas(box[0] - 2, 79 - box[3], box[2] - 2, 79 - box[1], R)
    render(text(z, '.gbo'), cv)
    return cv.array()[:, ::-1]          # from below
BOX = {'1': (50.4, 21, 53, 23.3), '30': (54.5, 59, 58.6, 61.2), 'J3 TAB5 M5-BUS': (57.7, 36, 60.2, 54), 'TAB5 x TANG20K CARRIER': (40, 63.7, 84, 66.3), 'POWER OFF BEFORE (UN)PLUG': (40, 68.3, 84, 70.7)}
def box(a):
    ys, xs = np.nonzero(a)
    return xs.min(), xs.max(), ys.min(), ys.max()
def norm(a):
    b = box(a)
    i = Image.fromarray(a[b[2]:b[3] + 1, b[0]:b[1] + 1]).convert('L').resize((600, 600)).filter(ImageFilter.GaussianBlur(12))
    return np.array(i, float)
for k, b in BOX.items():
    dx = .5 if k in ('1', '30', 'J3 TAB5 M5-BUS') else 0
    p, q = shot(sys.argv[1], b), shot(sys.argv[2], (b[0] + dx, b[1], b[2] + dx, b[3]))
    c = [((b[2] - (v[0] + v[1]) / 2 * R), b[1] + (v[2] + v[3]) / 2 * R) for v in (box(p), box(q))]
    P, Q = norm(p), norm(q)
    cc = lambda m, n: float(np.corrcoef(m.ravel(), n.ravel())[0, 1])
    print('%-26s centre KiCad (%.2f, %.2f)  this (%.2f, %.2f)  match: as is %.2f, flipped %.2f, turned %.2f' % (k, *c[0], c[1][0] + dx, c[1][1], cc(P, Q), cc(P, Q[:, ::-1]), cc(P, Q[::-1, ::-1])))
a, b = (Image.fromarray(shot(z, (43, 18, 81, 72))).convert('L').resize((1140, 1620)) for z in sys.argv[1:3])
i = Image.new('L', (2300, 1620), 128); i.paste(a, (0, 0)); i.paste(b, (1160, 0)); i.save(sys.argv[3])
