"""Draw one side of the board from the Gerber files: pads through the mask, silkscreen on top, holes, board edge.
usage: python draw_board.py GERBER.zip top|bottom X0 Y0 X1 Y1 PX_PER_MM OUT.png ["TITLE"]
mm, board design axes (x right, y down, seen from the TOP). The bottom is drawn as seen from below (mirrored left-right)."""
import sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerber_raster import Canvas, render
from cmp_drill import load
z = zipfile.ZipFile(sys.argv[1])
side = sys.argv[2]
x0, y0, x1, y1, s = map(float, sys.argv[3:8])
gx0, gy0, gx1, gy1 = x0 - 2, 79 - y1, x1 - 2, 79 - y0
def layer(suffix):
    cv = Canvas(gx0, gy0, gx1, gy1, 1 / s)
    render(next(z.read(n).decode('utf8', 'replace') for n in z.namelist() if n.lower().endswith(suffix)), cv)
    return cv.array().astype(bool)
t = side == 'top'
cu, mask, silk = (layer(e) for e in (('.gtl', '.gts', '.gto') if t else ('.gbl', '.gbs', '.gbo')))
yy, xx = np.mgrid[0:cu.shape[0], 0:cu.shape[1]]
bx, by = xx / s + x0, yy / s + y0
cxr, cyr = np.clip(bx, 5, 124), np.clip(by, 4, 76)
inside = (bx >= 2) & (bx <= 127) & (by >= 1) & (by <= 79) & (np.hypot(bx - cxr, by - cyr) <= 3)
img = np.zeros(cu.shape + (3,), np.uint8)
img[:] = (20, 90, 50); img[cu] = (30, 125, 70); img[mask] = (150, 130, 90); img[mask & cu] = (225, 190, 90)
img[silk & ~mask] = (255, 255, 255); img[silk & mask] = (255, 0, 0)          # red: silk inside a mask opening
img[~inside] = (70, 70, 75); img[silk & ~inside] = (170, 170, 175)
im = Image.fromarray(img); d = ImageDraw.Draw(im)
for p, dia, a, b in load(sys.argv[1]):
    if dia < .31:
        continue
    q = [((v[0] + 2 - x0) * s, (79 - v[1] - y0) * s) for v in (a, b)]; r = dia / 2 * s
    d.line(q, fill=(15, 15, 15), width=max(1, int(2 * r)))
    for u, v in q:
        d.ellipse((u - r, v - r, u + r, v + r), fill=(15, 15, 15))
if not t:
    im = im.transpose(Image.FLIP_LEFT_RIGHT); d = ImageDraw.Draw(im)
f = ImageFont.truetype('arial.ttf', max(12, int(s * .55)) if s < 60 else 26)
step = 1 if x1 - x0 <= 16 else 5
for v in range(int(np.ceil(x0)), int(x1) + 1):
    if v % step == 0:
        X = (v - x0) * s if t else im.width - (v - x0) * s
        d.line((X, 0, X, 6), fill=(255, 255, 0)); d.text((X + 2, 4), str(v), fill=(255, 255, 0), font=f)
for v in range(int(np.ceil(y0)), int(y1) + 1):
    if v % (step if y1 - y0 <= 16 else 5) == 0:
        d.line((0, (v - y0) * s, 6, (v - y0) * s), fill=(255, 255, 0)); d.text((8, (v - y0) * s - 8), str(v), fill=(255, 255, 0), font=f)
if len(sys.argv) > 9:
    g = ImageFont.truetype('arial.ttf', 28); w = d.textlength(sys.argv[9], font=g)
    d.rectangle((im.width / 2 - w / 2 - 8, im.height - 40, im.width / 2 + w / 2 + 8, im.height - 4), fill=(0, 0, 0)); d.text((im.width / 2 - w / 2, im.height - 38), sys.argv[9], fill=(255, 255, 255), font=g)
im.save(sys.argv[8])
print(side, 'silk pixels in mask openings (mm2):', round(float((silk & mask & inside).sum()) / s / s, 4))
