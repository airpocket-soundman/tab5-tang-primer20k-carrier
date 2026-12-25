"""Top solder mask openings that expose pads of two different nets (no mask dam between them).
usage: python check_maskdam.py GERBER.zip geometry.json
Exit code 1 if there is such an opening."""
import collections, json, sys, zipfile
from pathlib import Path
import numpy as np
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerber_raster import Canvas, render
sys.stdout.reconfigure(encoding='utf8')
z = zipfile.ZipFile(sys.argv[1])
cv = Canvas(-0.5, -0.5, 125.5, 78.5, 0.0125)
render(next(z.read(n).decode('utf8', 'replace') for n in z.namelist() if n.lower().endswith('.gts')), cv)
lab, n = ndimage.label(cv.array(), structure=np.ones((3, 3)))
nets = collections.defaultdict(set)
for p in json.load(open(sys.argv[2], encoding='utf8'))['pads']:
    ref, num, net, layer = p[:4]
    if layer not in (1, 12):
        continue
    a, b = cv.px(p[4] - 2.0, p[5] + 79.0)
    v = lab[int(b), int(a)]
    if v:
        nets[v].add((net or ref + '.' + num, ref))
bad = [sorted(s) for s in nets.values() if len({net for net, ref in s}) > 1]
print('mask openings', n, '| openings shared by different nets:', len(bad), sorted(collections.Counter(tuple(sorted({r for _, r in s})) for s in bad).items())[:20])
print('RESULT', 'FAIL' if bad else 'PASS')
raise SystemExit(1 if bad else 0)
