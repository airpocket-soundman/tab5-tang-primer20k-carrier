"""Free space around the moved part references, measured on the final Gerber files: distance from the ink of each reference
to the nearest mask opening, hole (vias too) and other silkscreen ink, and size of the ink.
usage: python check_refs.py GERBER.zip silkinfo.json refs.json
Exit code 1 if a reference is closer than 0.1 mm to one of them or joined to other ink."""
import json, sys, zipfile
from pathlib import Path
import numpy as np
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerber_raster import Canvas, render
from cmp_drill import load
sys.stdout.reconfigure(encoding='utf8')
R = .02
z = zipfile.ZipFile(sys.argv[1])
T = {t[2]: t for t in json.load(open(sys.argv[2], encoding='utf8'))['result'] if t[0] == 'Designator' and t[1] == 3}
def layer(s, c):
    cv = Canvas(*c, R)
    render(next(z.read(n).decode('utf8', 'replace') for n in z.namelist() if n.lower().endswith(s)), cv)
    return cv.array().astype(bool)
bad = 0
for r in json.load(open(sys.argv[3])):
    b = T[r][9]
    c = (b[0] - 2 - 2, b[1] + 79 - 2, b[2] - 2 + 2, b[3] + 79 + 2)
    S, K, H = layer('.gto', c), layer('.gts', c), Canvas(*c, R)
    for p, d, p0, p1 in load(sys.argv[1]):
        if c[0] - d < p0[0] < c[2] + d and c[1] - d < p0[1] < c[3] + d:
            H.stroke(p0, p1, d, 1)
    H = H.array().astype(bool)
    m = int(2 / R)
    box = np.zeros_like(S); box[m:-m, m:-m] = True
    lab, n = ndimage.label(S, structure=np.ones((3, 3)))
    own = np.isin(lab, np.setdiff1d(np.unique(lab[box]), [0]))       # whole strokes that touch the text box
    other = S & ~own
    m2 = m - int(.12 / R)                                            # the line width may stick out of the box a little, nothing more
    out = own.copy(); out[m2:-m2, m2:-m2] = False
    touch = bool(out.any())                                          # True = the text is joined to other ink
    far = ndimage.distance_transform_edt(~own) * R
    g = [round(float(far[a].min()), 2) if a.any() else 9 for a in (K, H, other)]
    ys = np.where(own.any(1))[0]
    bad += min(g) < .1 or touch
    print('%-4s rot %3d  ink height %.2f mm | to mask opening %.2f, hole %.2f, other silk %.2f mm%s' % (r, T[r][5], (ys[-1] - ys[0] + 1) * R, *g, ' JOINED' if touch else ''))
print('closer than 0.1 mm or joined to other ink:', bad)
print('RESULT', 'FAIL' if bad else 'PASS')
raise SystemExit(1 if bad else 0)
