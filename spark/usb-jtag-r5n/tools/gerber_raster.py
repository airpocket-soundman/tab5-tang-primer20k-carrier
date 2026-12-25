"""Small RS-274X rasteriser (what the KiCad and EasyEDA Gerbers of this board use): C/R/O/P apertures, aperture
macros (primitives 1, 4, 20, 21), G36 regions, G01/G02/G03 in multi-quadrant mode, LPD/LPC. Millimetres only."""
import math, re
import numpy as np
from PIL import Image, ImageDraw


class Canvas:
    def __init__(self, x0, y0, x1, y1, res):
        self.x0, self.y1, self.res = x0, y1, res
        self.w, self.h = int(math.ceil((x1 - x0) / res)), int(math.ceil((y1 - y0) / res))
        self.img = Image.new('1', (self.w, self.h), 0)
        self.d = ImageDraw.Draw(self.img)

    def px(self, x, y):
        return ((x - self.x0) / self.res, (self.y1 - y) / self.res)

    def circle(self, x, y, r, v):
        cx, cy = self.px(x, y)
        r /= self.res
        self.d.ellipse([cx - r, cy - r, cx + r - 1, cy + r - 1], fill=v)

    def poly(self, pts, v):
        if len(pts) > 2:
            self.d.polygon([self.px(*p) for p in pts], fill=v)

    def stroke(self, a, b, width, v):
        r = width / 2
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        if n > 0:
            ox, oy = -dy / n * r, dx / n * r
            self.poly([(a[0] + ox, a[1] + oy), (b[0] + ox, b[1] + oy), (b[0] - ox, b[1] - oy), (a[0] - ox, a[1] - oy)], v)
        self.circle(a[0], a[1], r, v)
        self.circle(b[0], b[1], r, v)

    def array(self):
        return np.array(self.img, dtype=bool)


def _expr(s, args):
    s = s.replace('x', '*').replace('X', '*')
    s = re.sub(r'\$(\d+)', lambda m: str(args[int(m.group(1)) - 1]) if int(m.group(1)) <= len(args) else '0', s)
    assert re.fullmatch(r'[\d.+\-*/() eE]+', s), s
    return float(eval(s, {'__builtins__': {}}))


def _rot(p, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def flash(cv, ap, x, y, v):
    kind, args, macro = ap
    if kind == 'C':
        cv.circle(x, y, args[0] / 2, v)
    elif kind == 'R':
        w, h = args[0] / 2, args[1] / 2
        cv.poly([(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], v)
    elif kind == 'O':
        w, h = args[0], args[1]
        if w >= h:
            cv.stroke((x - (w - h) / 2, y), (x + (w - h) / 2, y), h, v)
        else:
            cv.stroke((x, y - (h - w) / 2), (x, y + (h - w) / 2), w, v)
    elif kind == 'P':
        n, rot = int(args[1]), args[2] if len(args) > 2 else 0
        cv.poly([(x + args[0] / 2 * math.cos(math.radians(rot + 360 * i / n)), y + args[0] / 2 * math.sin(math.radians(rot + 360 * i / n)))
                 for i in range(n)], v)
    else:
        for prim in macro:
            if prim.startswith('0 '):
                continue
            f = [_expr(t, args) for t in prim.split(',') if t.strip()]
            code = int(f[0])
            on = v if f[1] else 0
            if code == 1:
                c = _rot((f[3], f[4]), f[5] if len(f) > 5 else 0)
                cv.circle(x + c[0], y + c[1], f[2] / 2, on)
            elif code == 20:
                w, a, b, rot = f[2], (f[3], f[4]), (f[5], f[6]), f[7] if len(f) > 7 else 0
                dx, dy = b[0] - a[0], b[1] - a[1]
                n = math.hypot(dx, dy)
                if n:
                    ox, oy = -dy / n * w / 2, dx / n * w / 2
                    pts = [(a[0] + ox, a[1] + oy), (b[0] + ox, b[1] + oy), (b[0] - ox, b[1] - oy), (a[0] - ox, a[1] - oy)]
                    cv.poly([(x + q[0], y + q[1]) for q in (_rot(p, rot) for p in pts)], on)
            elif code == 21:
                w, h, cx, cy, rot = f[2], f[3], f[4], f[5], f[6] if len(f) > 6 else 0
                pts = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
                cv.poly([(x + q[0], y + q[1]) for q in (_rot(p, rot) for p in pts)], on)
            elif code == 4:
                n = int(f[2])
                coords = f[3:3 + 2 * (n + 1)]
                rot = f[3 + 2 * (n + 1)] if len(f) > 3 + 2 * (n + 1) else 0
                pts = [_rot((coords[2 * i], coords[2 * i + 1]), rot) for i in range(n + 1)]
                cv.poly([(x + p[0], y + p[1]) for p in pts], on)
            else:
                raise ValueError('macro primitive %d' % code)


def _arc(start, end, i, j, cw):
    cx, cy = start[0] + i, start[1] + j
    r = math.hypot(i, j)
    a0, a1 = math.atan2(start[1] - cy, start[0] - cx), math.atan2(end[1] - cy, end[0] - cx)
    if cw:
        if a1 >= a0 - 1e-9:
            a1 -= 2 * math.pi
    elif a1 <= a0 + 1e-9:
        a1 += 2 * math.pi
    n = max(2, int(abs(a1 - a0) * r / 0.02) + 1)
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n)] + [end]


def render(text, cv):
    """Draw one Gerber layer onto the canvas. Returns the list of flashes (x, y, aperture)."""
    macros, apertures, flashes = {}, {}, []
    for m in re.finditer(r'%AM([^*]+)\*(.*?)%', text, re.S):
        macros[m.group(1)] = [p.strip() for p in m.group(2).replace('\n', '').split('*') if p.strip()]
    body = re.sub(r'%AM.*?%', '', text, flags=re.S)
    fs = re.search(r'%FSLAX(\d)(\d)Y\d\d\*%', body)
    scale = 10 ** int(fs.group(2))
    assert '%MOMM*%' in body
    cur, ap, mode, region, rpts, ink = (0.0, 0.0), None, 1, False, [], 1
    for tok in re.finditer(r'%([^%]*)%|([^%*]*)\*', body):
        if tok.group(1) is not None:
            s = tok.group(1).strip()
            m = re.match(r'ADD(\d+)([^,*]+),?([^*]*)\*', s)
            if m:
                name = m.group(2)
                args = [float(v) for v in m.group(3).split('X') if v != ''] if name in 'CROP' else [float(v) for v in re.split(r'[,X]', m.group(3)) if v != '']
                apertures[int(m.group(1))] = (name if name in ('C', 'R', 'O', 'P') else 'M', args, macros.get(name))
            elif s.startswith('LPC'):
                ink = 0
            elif s.startswith('LPD'):
                ink = 1
            continue
        s = tok.group(2).strip()
        if not s or s.startswith('G04'):
            continue
        g = re.match(r'^G0?(\d+)', s)
        if g:
            code = int(g.group(1))
            if code in (1, 2, 3):
                mode = code
            elif code == 36:
                region, rpts = True, []
            elif code == 37:
                cv.poly(rpts, ink)
                region, rpts = False, []
            s = s[g.end():]
            if not s:
                continue
        m = re.match(r'^(?:X(-?\d+))?(?:Y(-?\d+))?(?:I(-?\d+))?(?:J(-?\d+))?(?:D0?(\d+))?$', s)
        if not m:
            d = re.match(r'^D(\d+)$', s)
            if d:
                ap = apertures[int(d.group(1))]
            continue
        x, y, i, j, d = m.groups()
        if d is not None and int(d) >= 10:
            ap = apertures[int(d)]
            continue
        new = (int(x) / scale if x else cur[0], int(y) / scale if y else cur[1])
        d = int(d) if d else 1
        if d == 2:
            if region and rpts:
                cv.poly(rpts, ink)
            rpts = [new] if region else rpts
        elif d == 1:
            path = [cur, new] if mode == 1 else _arc(cur, new, int(i or 0) / scale, int(j or 0) / scale, mode == 2)
            if region:
                if not rpts:
                    rpts = [cur]
                rpts += path[1:]
            else:
                w = ap[1][0] if ap[0] == 'C' else min(ap[1][:2])
                for a, b in zip(path, path[1:]):
                    cv.stroke(a, b, w, ink)
        elif d == 3:
            flash(cv, ap, new[0], new[1], ink)
            flashes.append((new[0], new[1], ap))
        cur = new
    return flashes
