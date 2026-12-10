"""Compare the holes and slots of the EasyEDA drill files with the KiCad order drill files.
usage: python cmp_drill.py EASYEDA_GERBER.zip KICAD_GERBERS.zip"""
import re, sys, zipfile, math
sys.stdout.reconfigure(encoding='utf8')


def parse(text, plated):
    tools, tool, cur, out, route = {}, None, [0.0, 0.0], [], None
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(';'):
            continue
        m = re.match(r'T0*(\d+)C([\d.]+)', line)
        if m:
            tools[int(m.group(1))] = float(m.group(2))
            continue
        m = re.match(r'T0*(\d+)$', line)
        if m:
            tool = int(m.group(1))
            continue

        def xy(s, prev):
            x = re.search(r'X(-?[\d.]+)', s)
            y = re.search(r'Y(-?[\d.]+)', s)
            return [float(x.group(1)) if x else prev[0], float(y.group(1)) if y else prev[1]]
        if 'G85' in line:
            a, b = line.split('G85')
            p = xy(a, cur)
            q = xy(b, p)
            out.append((plated, tools[tool], tuple(p), tuple(q)))
            cur = q
        elif line.startswith('G00'):
            cur = xy(line, cur)
            route = list(cur)
        elif re.match(r'G0?[123]', line) and ('X' in line or 'Y' in line) and not line.startswith(('G05', 'G90')):
            q = xy(line, cur)
            out.append((plated, tools[tool], tuple(cur), tuple(q)))
            cur = q
        elif line[0] in 'XY':
            cur = xy(line, cur)
            out.append((plated, tools[tool], tuple(cur), tuple(cur)))
    return out


def load(path):
    z = zipfile.ZipFile(path)
    holes = []
    for n in z.namelist():
        if n.lower().endswith('.drl'):
            holes += parse(z.read(n).decode('utf8', 'replace'), 'NPTH' not in n.upper())
    return holes


def norm(h):
    plated, d, p, q = h
    a, b = sorted([p, q])
    return plated, d, a, b


def main():
    eda, kic = [norm(h) for h in load(sys.argv[1])], [norm(h) for h in load(sys.argv[2])]
    # common offset between the two coordinate systems, from the 3.2 mm mounting holes
    def mounts(hs):
        return sorted(h[2] for h in hs if abs(h[1] - 3.2) < 0.01)
    me, mk = mounts(eda), mounts(kic)
    off = (sum(a[0] - b[0] for a, b in zip(me, mk)) / len(mk), sum(a[1] - b[1] for a, b in zip(me, mk)) / len(mk))
    print('holes+slots: EasyEDA', len(eda), 'KiCad', len(kic), '| slots: EasyEDA', sum(h[2] != h[3] for h in eda), 'KiCad', sum(h[2] != h[3] for h in kic))
    print('mounting holes', len(me), len(mk), '| offset EasyEDA-KiCad (mm)', [round(v, 4) for v in off])
    left = list(eda)
    unmatched, worst, size = [], 0.0, []
    for h in kic:
        def dist(e):
            a = (e[2][0] - off[0], e[2][1] - off[1]); b = (e[3][0] - off[0], e[3][1] - off[1])
            return max(math.dist(a, h[2]), math.dist(b, h[3]))
        best = min(left, key=dist) if left else None
        if best is None or dist(best) > 0.4:
            unmatched.append(h)
            continue
        left.remove(best)
        worst = max(worst, dist(best))
        if abs(best[1] - h[1]) > 0.03 or best[0] != h[0] or dist(best) > 0.08:
            size.append((h, best, round(dist(best), 3)))
    print('KiCad holes without an EasyEDA partner:', len(unmatched))
    for h in unmatched[:20]:
        print('   kicad', h)
    print('EasyEDA holes without a KiCad partner:', len(left))
    for h in left[:20]:
        print('   easyeda', h)
    print('matched but different size/plating/position (>0.03 / >0.08 mm):', len(size), '| worst position', round(worst, 3))
    for k, e, d in size[:30]:
        print('   kicad', k, ' easyeda', (e[0], e[1], e[2], e[3]), d)


if __name__ == '__main__':
    main()
