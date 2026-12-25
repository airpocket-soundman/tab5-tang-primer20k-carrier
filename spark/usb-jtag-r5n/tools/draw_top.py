"""Draw the top side from the Gerber files (copper pads through the mask, silkscreen on top).
usage: python draw_top.py GERBER.zip X0 Y0 X1 Y1 PX_PER_MM OUT.png     (mm, board design axes: x right, y down)"""
import sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gerber_raster import Canvas, render
z = zipfile.ZipFile(sys.argv[1])
x0, y0, x1, y1, s = map(float, sys.argv[2:7])
gx0, gy0, gx1, gy1 = x0 - 2, 79 - y1, x1 - 2, 79 - y0


def layer(suffix):
    cv = Canvas(gx0, gy0, gx1, gy1, 1 / s)
    render(next(z.read(n).decode('utf8', 'replace') for n in z.namelist() if n.lower().endswith(suffix)), cv)
    return cv.array().astype(bool)


cu, mask, silk = layer('.gtl'), layer('.gts'), layer('.gto')
img = np.zeros(cu.shape + (3,), np.uint8)
img[:] = (20, 90, 50)
img[cu] = (30, 125, 70)
img[mask] = (150, 130, 90)
img[mask & cu] = (225, 190, 90)
img[silk & ~mask] = (255, 255, 255)
img[silk & mask] = (255, 0, 0)          # silk that falls into a mask opening
im = Image.fromarray(img)
d = ImageDraw.Draw(im)
for v in range(int(x0), int(x1) + 1):
    if v % 5 == 0:
        d.text(((v - x0) * s, 0), str(v), fill=(255, 255, 0))
for v in range(int(y0), int(y1) + 1):
    if v % 5 == 0:
        d.text((0, (v - y0) * s), str(v), fill=(255, 255, 0))
im.save(sys.argv[7])
print('silk pixels in mask openings (mm2):', round(float((silk & mask).sum()) / s / s, 4))
