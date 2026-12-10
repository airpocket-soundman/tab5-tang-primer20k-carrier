"""r5l: add orientation marks on F.SilkS for the parts that had no silkscreen at all (KiCad python).

Follow-up to the JLCPCB request (order SMT026120761044_Y42, "no polarity marks on the silkscreen").
Diodes (KiCad pad 1 = cathode) get a bar beyond the cathode pad; ICs and transistors get a dot next to
pin 1. C1/C7 already have '+' (add_polarity_silk.py). A mark is only placed where it is clear of pads
and of other silkscreen, outside every part body (so it stays visible after assembly) and closer to
its own pin 1 than to any other pin of the part. Silkscreen only: no copper, no placement change.
Rerunning replaces the group 'orientation_marks'. Run: KiCad python add_orientation_silk.py
"""
import math
from pathlib import Path
import pcbnew

P = Path(__file__).resolve().parent.parent / 'tab5-fpga-carrier-r5l.kicad_pcb'
GROUP = 'orientation_marks'
DIODES = ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8']
PIN1 = ['U1', 'U2', 'U3', 'U4', 'U5', 'U6', 'U7', 'U8', 'U9', 'U10', 'Q1', 'Q2', 'Q3', 'Q4', 'Q5']
DOT_R, BAR_W = 0.25, 0.2                     # mm: dot radius, bar line width
CLEAR_PAD, CLEAR_SILK, CLEAR_BODY, EDGE = 0.15, 0.15, 0.05, 0.4
mm, iu = pcbnew.ToMM, pcbnew.FromMM


def box(bb, grow=0.0):
    return (mm(bb.GetLeft()) - grow, mm(bb.GetTop()) - grow, mm(bb.GetRight()) + grow, mm(bb.GetBottom()) + grow)


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def main():
    b = pcbnew.LoadBoard(str(P))
    for g in list(b.Groups()):
        if g.GetName() == GROUP:
            for item in list(g.GetItems()):
                b.Remove(item)
            b.Remove(g)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    pads, silk, body = [], [], []
    for f in b.GetFootprints():
        pads += [box(p.GetBoundingBox(), CLEAR_PAD) for p in f.Pads() if p.IsOnLayer(pcbnew.F_Mask) or p.IsOnLayer(pcbnew.F_Cu)]
        silk += [box(g.GetBoundingBox(), CLEAR_SILK) for g in f.GraphicalItems() if g.GetLayer() == pcbnew.F_SilkS]
        silk += [box(t.GetBoundingBox(), CLEAR_SILK) for t in f.GetFields() if t.GetLayer() == pcbnew.F_SilkS and t.IsVisible()]
        fab = [box(g.GetBoundingBox()) for g in f.GraphicalItems() if g.GetLayer() == pcbnew.F_Fab and isinstance(g, pcbnew.PCB_SHAPE)]
        if fab:
            body.append((min(x[0] for x in fab) - CLEAR_BODY, min(x[1] for x in fab) - CLEAR_BODY,
                         max(x[2] for x in fab) + CLEAR_BODY, max(x[3] for x in fab) + CLEAR_BODY))
    silk += [box(d.GetBoundingBox(), CLEAR_SILK) for d in b.GetDrawings() if d.GetLayer() == pcbnew.F_SilkS]
    edge = box(b.GetBoardEdgesBoundingBox(), -EDGE)

    def free(r):
        inside = r[0] > edge[0] and r[1] > edge[1] and r[2] < edge[2] and r[3] < edge[3]
        return inside and not any(overlap(r, o) for o in pads + silk + body)

    group = pcbnew.PCB_GROUP(b)
    group.SetName(GROUP)
    b.Add(group)
    placed, failed = {}, []

    def add(shape):
        shape.SetLayer(pcbnew.F_SilkS)
        b.Add(shape)
        group.AddItem(shape)
        silk.append(box(shape.GetBoundingBox(), CLEAR_SILK))

    def dot(ref, p1, others):
        best = None
        for i in range(-60, 61):
            for j in range(-60, 61):
                x, y = p1[0] + i * 0.05, p1[1] + j * 0.05
                d = math.hypot(x - p1[0], y - p1[1])
                if d > 2.6 or (best and d >= best[0]):
                    continue
                if others and min(math.hypot(x - u, y - v) for u, v in others) < d + 0.25:
                    continue
                if free((x - DOT_R, y - DOT_R, x + DOT_R, y + DOT_R)):
                    best = (d, x, y)
        if not best:
            return False
        _, x, y = best
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_CIRCLE)
        s.SetCenter(pcbnew.VECTOR2I(iu(x), iu(y)))
        s.SetEnd(pcbnew.VECTOR2I(iu(x + DOT_R - 0.05), iu(y)))
        s.SetWidth(iu(0.1))
        s.SetFilled(True)
        add(s)
        placed[ref] = ('dot', round(x, 2), round(y, 2))
        return True

    def bar(ref, f):
        p = {q.GetNumber(): q for q in f.Pads() if q.GetNumber()}
        k, a = p['1'].GetPosition(), p['2'].GetPosition()
        ux, uy = mm(k.x - a.x), mm(k.y - a.y)
        n = math.hypot(ux, uy)
        ux, uy = round(ux / n), round(uy / n)       # footprints are at quarter turns
        kb = box(p['1'].GetBoundingBox())
        cx, cy = mm(k.x), mm(k.y)
        half_along = (kb[2] - kb[0]) / 2 if ux else (kb[3] - kb[1]) / 2
        half_across = (kb[3] - kb[1]) / 2 if ux else (kb[2] - kb[0]) / 2
        for gap in [0.3 + 0.05 * i for i in range(30)]:
            for length in (2 * half_across, 1.5 * half_across, max(0.8, half_across)):
                mx, my = cx + ux * (half_along + gap), cy + uy * (half_along + gap)
                hx, hy = (0, length / 2) if ux else (length / 2, 0)
                r = (mx - hx - BAR_W / 2, my - hy - BAR_W / 2, mx + hx + BAR_W / 2, my + hy + BAR_W / 2)
                if free(r):
                    s = pcbnew.PCB_SHAPE(b)
                    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
                    s.SetStart(pcbnew.VECTOR2I(iu(mx - hx), iu(my - hy)))
                    s.SetEnd(pcbnew.VECTOR2I(iu(mx + hx), iu(my + hy)))
                    s.SetWidth(iu(BAR_W))
                    add(s)
                    placed[ref] = ('bar', round(mx, 2), round(my, 2), round(length, 2))
                    return True
        return False

    for ref in DIODES:
        if not bar(ref, fps[ref]):
            failed.append(ref)
    for ref in PIN1:
        f = fps[ref]
        pos = lambda q: (mm(q.GetPosition().x), mm(q.GetPosition().y))
        p1 = pos(next(q for q in f.Pads() if q.GetNumber() == '1'))
        others = [pos(q) for q in f.Pads() if q.GetNumber() not in ('', '1')]
        if not dot(ref, p1, others):
            failed.append(ref)
    b.Save(str(P))
    for k, v in placed.items():
        print(k, v)
    print('placed', len(placed), 'failed', failed)


if __name__ == '__main__':
    main()
