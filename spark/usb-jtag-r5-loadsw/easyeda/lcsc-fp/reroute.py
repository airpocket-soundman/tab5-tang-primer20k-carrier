"""Local re-route of the tracks that violate clearance after the LCSC footprint swap (EasyEDA copy only).

Run with KiCad's python (the A* router of ../../full/design/kicad/gen/maze.py imports pcbnew).
Input : <work>/geometry.json (12-export-geometry.js), <work>/violations.json (ids from the DRC)
Output: <work>/ops.json  = tracks/vias to delete and to create (mm), consumed by 13-apply-ops.js
"""
import json, math, sys, collections
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[1] / 'full/design/kicad/gen'))
import maze

W = Path(sys.argv[1])
G = json.load(open(W / 'geometry.json', encoding='utf8'))
V = json.load(open(W / 'violations.json', encoding='utf8'))     # list of [id, id] pairs
TOP, BOT, IN1, IN2 = 1, 2, 15, 16
LAYERS = [TOP, BOT, IN1, IN2]
lines = {l[0]: dict(net=l[1], layer=l[2], a=(l[3], l[4]), b=(l[5], l[6]), w=l[7]) for l in G['lines']}
vias = {v[0]: dict(net=v[1], p=(v[2], v[3]), d=v[4], h=v[5]) for v in G['vias']}
pads = []
for ref, num, net, layer, x, y, rot, shape, hole, pid in G['pads']:
    w = h = 0.5
    if shape and isinstance(shape, list) and len(shape) >= 3 and isinstance(shape[1], (int, float)):
        w, h = shape[1] * 0.0254, shape[2] * 0.0254
    if int(round(rot)) % 180 == 90:
        w, h = h, w
    pads.append(dict(ref=ref, num=num, net=net, layer=layer, box=(x - w / 2, y - h / 2, x + w / 2, y + h / 2), c=(x, y), id=pid, hole=hole))

def key(p): return (round(p[0], 3), round(p[1], 3))

class R(maze.Router):
    def __init__(self, window, res):
        self.res, self.clr = res, 0.132
        self.x0, self.y0, self.x1, self.y1 = window
        self.nx = int(round((self.x1 - self.x0) / res)) + 1
        self.ny = int(round((self.y1 - self.y0) / res)) + 1
        self.layers = LAYERS
        self.via_dia, self.via_drill, self.via_cost = 0.6, 0.3, 30.0
        self.prims = {l: [] for l in LAYERS}
        for p in pads:
            onl = LAYERS if (p['hole'] or p['layer'] not in (TOP, BOT)) else [p['layer']]
            for l in onl:
                self.prims[l].append(('rect', p['box'], p['net']))
        for v in vias.values():
            for l in LAYERS:
                self.prims[l].append(('circ', (v['p'][0], v['p'][1], v['d'] / 2), v['net']))
        for s in lines.values():
            if s['layer'] in self.prims:
                self.prims[s['layer']].append(('seg', (*s['a'], *s['b'], s['w']), s['net']))

    def _blocked(self, layer, net, grow):
        # the via map (grow = clearance + via radius) must also keep vias out of pads of the SAME net (no via-in-pad)
        m = super()._blocked(layer, net, grow)          # other nets: full clearance
        if abs(grow - (self.clr + self.via_dia / 2)) < 1e-9:
            saved = self.prims[layer]
            self.prims[layer] = [(k, g, '') for k, g, n in saved if k == 'rect' and n == net]
            try:
                own = super()._blocked(layer, net, self.via_dia / 2 + 0.05)
            finally:
                self.prims[layer] = saved
            m = bytearray(a | b for a, b in zip(m, own))
        return m

def degree(net, layer, p, skip):
    k = key(p)
    segs = [i for i, s in lines.items() if i not in skip and s['net'] == net and s['layer'] == layer and k in (key(s['a']), key(s['b']))]
    atvia = any(v['net'] == net and key(v['p']) == k for i, v in vias.items() if i not in skip)
    atpad = any(pp['net'] == net and pp['box'][0] <= p[0] <= pp['box'][2] and pp['box'][1] <= p[1] <= pp['box'][3] for pp in pads)
    return segs, atvia, atpad

def chain(start_id, near, skip, limit=2.5):
    """Grow from a segment (or from one end of it) along degree-2 nodes close to `near`. Returns ids, end points."""
    s = lines[start_id]
    ids = [start_id]
    ends = []
    for first in ('a', 'b'):
        node = s[first]
        cur = start_id
        while True:
            segs, atvia, atpad = degree(s['net'], s['layer'], node, skip | set(ids))
            if atvia or atpad or len(segs) != 1 or math.dist(node, near) > limit:
                break
            cur = segs[0]
            ids.append(cur)
            n = lines[cur]
            node = n['b'] if key(n['a']) == key(node) else n['a']
        ends.append(node)
    return ids, ends

# group the violating objects
bad_lines, bad_vias = [], set()
for pair in V:
    for obj in pair:
        if obj in lines and obj not in bad_lines:
            bad_lines.append(obj)
        if obj in vias:
            bad_vias.add(obj)
pad_by_id = {p['id']: p for p in pads}
near_of = {}
for pair in V:
    pad = next((pad_by_id[o] for o in pair if o in pad_by_id), None)
    for o in pair:
        if pad and o not in pad_by_id:
            near_of[o] = pad['c']

jobs, done = [], set()
for vid in bad_vias:            # a via too close to a pad: re-route the two tracks that meet at it (a new via is chosen)
    v = vias[vid]
    attached = [i for i, s in lines.items() if s['net'] == v['net'] and min(math.dist(v['p'], s['a']), math.dist(v['p'], s['b'])) < 0.02]
    by_layer = collections.defaultdict(list)
    for i in attached:
        by_layer[lines[i]['layer']].append(i)
    assert len(by_layer) == 2 and all(len(x) == 1 for x in by_layer.values()), ('unexpected via topology', vid, dict(by_layer))
    ids, terms = [], []
    for layer, (i,) in by_layer.items():
        s = lines[i]
        node = s['b'] if math.dist(s['a'], v['p']) < math.dist(s['b'], v['p']) else s['a']
        part = [i]
        while True:
            segs, atvia, atpad = degree(s['net'], layer, node, set(part) | {vid})
            if atvia or atpad or len(segs) != 1 or math.dist(node, v['p']) > 4.0:
                break
            part.append(segs[0])
            n = lines[segs[0]]
            node = n['b'] if key(n['a']) == key(node) else n['a']
        ids += part
        # a terminal that already lies inside a pad of the net starts from the pad centre (more room to leave the pad)
        for pp in pads:
            if pp['net'] == v['net'] and pp['layer'] == layer and pp['box'][0] <= node[0] <= pp['box'][2] and pp['box'][1] <= node[1] <= pp['box'][3]:
                node = pp['c']
                break
        terms.append((node[0], node[1], layer))
    jobs.append(dict(net=v['net'], w=lines[ids[0]]['w'], lines=ids, vias=[vid], terms=terms))
    done |= set(ids)

for lid in bad_lines:
    if lid in done:
        continue
    s = lines[lid]
    ids, ends = chain(lid, near_of.get(lid, s['a']), done)
    done |= set(ids)
    jobs.append(dict(net=s['net'], w=s['w'], lines=ids, vias=[], terms=[(ends[0][0], ends[0][1], s['layer']), (ends[1][0], ends[1][1], s['layer'])]))

# optional hand-written jobs (manual.json: [{net, w, lines, vias, terms}]) replace the derived jobs of the same net
if (W / 'manual.json').exists():
    manual = json.load(open(W / 'manual.json', encoding='utf8'))
    jobs = [j for j in jobs if j['net'] not in {m['net'] for m in manual}] + manual

# rip everything up first, then route one job after the other
removed_l, removed_v = {}, {}
for j in jobs:
    for i in j['lines']:
        removed_l[i] = lines.pop(i)
    for i in j['vias']:
        removed_v[i] = vias.pop(i)
ops = dict(delete_lines=list(removed_l), delete_vias=list(removed_v), lines=[], vias=[])
failed = []
newid = 0
for j in sorted(jobs, key=lambda j: -len(j['vias'])):
    xs = [t[0] for t in j['terms']]
    ys = [t[1] for t in j['terms']]
    result = None
    own = sorted({t[2] for t in j['terms']})
    # a terminal sitting on a remaining via of the net can start on any allowed layer
    j['terms'] = [(t[0], t[1], None) if any(v['net'] == j['net'] and math.dist(v['p'], t[:2]) < 0.02 for v in vias.values()) else t for t in j['terms']]
    attempts = [(1.5, 0.025, 0.132, own), (3.0, 0.025, 0.1278, own), (3.0, 0.025, 0.1278, sorted(set(own) | {BOT})), (6.0, 0.05, 0.1278, sorted(set(own) | {BOT})), (3.0, 0.025, 0.1278, sorted(set(own) | {BOT, IN2}))]
    every = sorted(set(own) | {BOT, IN2})
    attempts += [(3.0, 0.0125, 0.1275, every), (6.0, 0.025, 0.1272, every)]
    for via_dia in (0.6, 0.5):          # 0.5/0.3 is the KiCad/EasyEDA rule minimum, used only if 0.6 does not fit
        for margin, res, clr, layers in attempts:
            router = R((min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin), res)
            router.clr, router.via_dia = clr, via_dia
            result = router.route(j['net'], j['w'], j['terms'], layers)
            if result:
                break
        if result:
            j['via_dia'] = via_dia
            break
    if not result:
        failed.append((j['net'], j['terms']))
        continue
    tracks, nv = result
    terms = j['terms']
    for layer, pts, w in tracks:
        # snap the grid end points back onto the exact original nodes
        pts = [list(p) for p in pts]
        for idx in (0, -1):
            for t in j['terms']:
                if t[2] in (layer, None) and math.dist(pts[idx], t[:2]) < 0.05:
                    pts[idx] = [t[0], t[1]]
        for a, b in zip(pts, pts[1:]):
            ops['lines'].append([j['net'], layer, round(a[0], 5), round(a[1], 5), round(b[0], 5), round(b[1], 5), w])
            lines['new%d' % newid] = dict(net=j['net'], layer=layer, a=tuple(a), b=tuple(b), w=w)
            newid += 1
    for x, y in nv:
        ops['vias'].append([j['net'], round(x, 5), round(y, 5), 0.3, j['via_dia']])
        vias['newv%d' % newid] = dict(net=j['net'], p=(x, y), d=j['via_dia'], h=0.3)
        newid += 1
    print('routed', j['net'], 'replaced', len(j['lines']), 'segments with', sum(len(t[1]) - 1 for t in tracks), 'new vias', len(nv))
print('failed', failed)
(W / 'ops.json').write_text(json.dumps(ops), encoding='utf8')
print('delete lines', len(ops['delete_lines']), 'vias', len(ops['delete_vias']), '| create lines', len(ops['lines']), 'vias', len(ops['vias']))
