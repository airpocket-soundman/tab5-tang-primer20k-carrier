"""r5l: add the labels a user needs (board name, input rating, connector / button / LED names).

Each label is put at the free position nearest to its anchor: clear of pads, of other silkscreen, of part
bodies (so it stays readable after assembly) and inside the board. Silkscreen only: no copper, no placement
change. The labels form the group 'info_silk'. Run once: KiCad python add_info_silk.py
"""
import math
from pathlib import Path
import pcbnew

P = Path(__file__).resolve().parent.parent / 'tab5-fpga-carrier-r5l.kicad_pcb'
GROUP = 'info_silk'
mm, iu = pcbnew.ToMM, pcbnew.FromMM
F, B = pcbnew.F_SilkS, pcbnew.B_SilkS
CLEAR_PAD, CLEAR_SILK, EDGE = 0.2, 0.2, 0.5

# (id, text, layer, size mm, anchor (x, y), search radius, angles)
LABELS = [
    # power input: the part that can destroy the board
    ('dc_v', 'DC 12V ONLY', F, 1.2, (10.0, 42.5), 9, (0,)),
    ('dc_p', 'CENTER +', F, 1.2, (10.0, 44.5), 11, (0,)),
    ('usb', 'USB-C PD/JTAG', F, 1.0, (9.0, 19.5), 9, (0, 90)),
    ('hdmi', 'HDMI OUT', F, 1.0, (117.0, 30.0), 10, (0, 90)),
    ('core', 'TANG PRIMER 20K CORE', F, 1.2, (90.0, 40.0), 12, (90, 0)),
    ('sw1', 'SW1 BTN0', F, 1.0, (14.0, 15.5), 7, (0,)),
    ('sw2', 'SW2 TAB5 RST', F, 1.0, (23.0, 11.0), 5, (90,)),
    ('pmod1', 'PMOD1', F, 1.0, (108.0, 60.0), 4, (90,)),
    ('pmod2', 'PMOD2', F, 1.0, (112.5, 29.5), 10, (0, 90)),
    ('gpio', 'GPIO', F, 1.0, (121.5, 34.0), 8, (0,)),
    ('name', 'TAB5 x TANG PRIMER 20K\nCARRIER r5l  PoC', F, 1.2, (111.0, 71.0), 16, (0,)),
    ('back_name', 'TAB5 x TANG20K CARRIER r5l', B, 1.5, (62.0, 65.0), 25, (0,)),
    ('back_j3', 'J3 TAB5 M5-BUS', B, 1.2, (56.3, 45.0), 25, (0, 90)),
    ('back_pwr', 'POWER OFF BEFORE (UN)PLUG', B, 1.2, (62.0, 70.0), 30, (0,)),
]
# labels tied to one pad: (text, ref, pad, layer, size); the label must be nearer to that pad than to the others of the part
PIN_LABELS = [('1', 'J3', '1', B, 1.0), ('30', 'J3', '30', B, 1.0),
              ('3V3', 'J6', '11', F, 1.0), ('GND', 'J6', '9', F, 1.0), ('3V3', 'J7', '11', F, 1.0), ('GND', 'J7', '9', F, 1.0),
              ('3V3', 'J8', '1', F, 1.0), ('GND', 'J8', '2', F, 1.0)] + \
             [(str(i), 'J8', str(i + 3), F, 1.0) for i in range(7)]
LEDS = [('LED0', 'D5'), ('LED1', 'D6'), ('LED2', 'D7'), ('LED3', 'D8')]


def box(bb, grow=0.0):
    return (mm(bb.GetLeft()) - grow, mm(bb.GetTop()) - grow, mm(bb.GetRight()) + grow, mm(bb.GetBottom()) + grow)


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def main():
    b = pcbnew.LoadBoard(str(P))
    if any(g.GetName() == GROUP for g in b.Groups()):
        # removing board items from Python breaks KiCad 10's bindings, so the labels are not replaced in place
        raise SystemExit("The board already has the '%s' group. Delete it in KiCad (or restore the board) and rerun." % GROUP)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    blocked = {F: [], B: []}
    for f in b.GetFootprints():
        for p in f.Pads():
            r = box(p.GetBoundingBox(), CLEAR_PAD)
            if p.IsOnLayer(pcbnew.F_Mask) or p.IsOnLayer(pcbnew.F_Cu):
                blocked[F].append(r)
            if p.IsOnLayer(pcbnew.B_Mask) or p.IsOnLayer(pcbnew.B_Cu):
                blocked[B].append(r)
        for g in f.GraphicalItems():
            if g.GetLayer() in blocked:
                blocked[g.GetLayer()].append(box(g.GetBoundingBox(), CLEAR_SILK))
        for t in f.GetFields():
            if t.GetLayer() in blocked and t.IsVisible():
                blocked[t.GetLayer()].append(box(t.GetBoundingBox(), CLEAR_SILK))
        # part body (top side parts; J3 is on the bottom)
        side = B if f.IsFlipped() else F
        fab_layer = pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab
        fab = [box(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() == fab_layer and isinstance(g, pcbnew.PCB_SHAPE)]
        if fab and f.GetReference() != 'J4':      # the Core module covers J4's area anyway: the CORE label goes there
            blocked[side].append((min(x[0] for x in fab), min(x[1] for x in fab), max(x[2] for x in fab), max(x[3] for x in fab)))
    for d in b.GetDrawings():
        if d.GetLayer() in blocked:
            blocked[d.GetLayer()].append(box(d.GetBoundingBox(), CLEAR_SILK))
    edge = box(b.GetBoardEdgesBoundingBox(), -EDGE)
    group = pcbnew.PCB_GROUP(b)
    group.SetName(GROUP)
    b.Add(group)
    placed, failed = {}, []

    def make(text, layer, size, angle):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(text)
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(iu(size), iu(size)))
        t.SetTextThickness(iu(0.15 if size < 1.3 else 0.2))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetMirrored(layer == B)
        t.SetTextAngle(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
        return t

    def put(key, text, layer, size, anchor, radius, angles, accept=lambda x, y: True):
        best = None
        for angle in angles:
            t = make(text, layer, size, angle)
            t.SetPosition(pcbnew.VECTOR2I(iu(anchor[0]), iu(anchor[1])))
            r0 = box(t.GetBoundingBox())
            rel = (r0[0] - anchor[0], r0[1] - anchor[1], r0[2] - anchor[0], r0[3] - anchor[1])
            n = int(radius / 0.2)
            for i in range(-n, n + 1):
                for j in range(-n, n + 1):
                    x, y = anchor[0] + i * 0.2, anchor[1] + j * 0.2
                    d = math.hypot(x - anchor[0], y - anchor[1]) + (0.5 if angle != angles[0] else 0)
                    if d > radius or (best and d >= best[0]):
                        continue
                    r = (x + rel[0], y + rel[1], x + rel[2], y + rel[3])
                    if r[0] < edge[0] or r[1] < edge[1] or r[2] > edge[2] or r[3] > edge[3]:
                        continue
                    if any(overlap(r, o) for o in blocked[layer]) or not accept(x, y):
                        continue
                    best = (d, x, y, angle)
        if not best:
            failed.append(key)
            return
        _, x, y, angle = best
        t = make(text, layer, size, angle)
        t.SetPosition(pcbnew.VECTOR2I(iu(x), iu(y)))
        b.Add(t)
        group.AddItem(t)
        blocked[layer].append(box(t.GetBoundingBox(), CLEAR_SILK))
        placed[key] = (text, round(x, 2), round(y, 2), angle, round(math.hypot(x - anchor[0], y - anchor[1]), 1))

    pos = lambda q: (mm(q.GetPosition().x), mm(q.GetPosition().y))
    for text, ref, num, layer, size in PIN_LABELS:
        pads = {q.GetNumber(): pos(q) for q in fps[ref].Pads() if q.GetNumber()}
        own = pads.pop(num)
        # pads in the same row/column pair carry the same signal on PMOD supply pins: allow the partner
        others = [v for k, v in pads.items() if not (ref in ('J6', 'J7') and int(k) == int(num) + 1)]
        put('%s.%s' % (ref, num), text, layer, size, own, 5.0, (0, 90),
            lambda x, y, own=own, others=others, gpio=ref == 'J8' and int(num) > 2: math.dist((x, y), own) + 0.2 < min(math.dist((x, y), o) for o in others)
            and (not gpio or x < own[0]))
    for text, ref in LEDS:
        own = pos(fps[ref])
        others = [pos(fps[r]) for _, r in LEDS if r != ref]
        put(ref, text, F, 1.0, own, 5.0, (0, 90),
            lambda x, y, own=own, others=others: math.dist((x, y), own) + 0.3 < min(math.dist((x, y), o) for o in others))
    for key, text, layer, size, anchor, radius, angles in LABELS:
        put(key, text, layer, size, anchor, radius, angles)
    b.Save(str(P))
    for k, v in placed.items():
        print(k, v)
    print('placed', len(placed), 'failed', failed)


if __name__ == '__main__':
    main()
