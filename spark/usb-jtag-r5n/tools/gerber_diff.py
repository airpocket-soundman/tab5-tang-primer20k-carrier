"""Where do two Gerber sets differ? usage: python gerber_diff.py OLD.zip NEW.zip   (board axes in mm, x right, y down)"""
import sys, zipfile
from pathlib import Path
import numpy as np
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerber_raster import Canvas, render
from cmp_drill import load, norm
RES = 0.025
def layer(zf, suf):
    z = zipfile.ZipFile(zf)
    cv = Canvas(-0.5, -0.5, 125.5, 78.5, RES)
    render(next(z.read(n).decode('utf8', 'replace') for n in z.namelist() if n.lower().endswith(suf)), cv)
    return cv.array().astype(bool)
for suf in ('.gtl', '.g1', '.g2', '.gbl', '.gts', '.gbs', '.gtp', '.gto', '.gbo'):
    d = ndimage.binary_opening(layer(sys.argv[1], suf) ^ layer(sys.argv[2], suf), np.ones((2, 2)))
    lab, n = ndimage.label(ndimage.binary_dilation(d, iterations=40))
    box = [(round(s[1].start * RES + 1.5 + 1, 1), round(s[0].start * RES + .5 + 1, 1), round(s[1].stop * RES + 1.5 - 1, 1), round(s[0].stop * RES + .5 - 1, 1)) for s in ndimage.find_objects(lab)]
    print(suf, 'changed mm2', round(float(d.sum()) * RES * RES, 2), 'areas x0,y0,x1,y1:', box)
a, b = ({(h[0], h[1]) + tuple((round(p[0], 2), round(p[1], 2)) for p in h[2:]) for h in map(norm, load(f))} for f in sys.argv[1:3])
print('holes', len(a), '->', len(b), '| removed', len(a - b), '| added', len(b - a), [(h[1], round(h[2][0] + 2, 2), round(79 - h[2][1], 2)) for h in sorted(b - a)])
