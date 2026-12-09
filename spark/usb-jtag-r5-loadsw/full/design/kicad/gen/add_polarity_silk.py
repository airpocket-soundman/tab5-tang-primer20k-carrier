"""r5l: add '+' polarity marks on F.SilkS next to pad 1 (+) of C1 and C7 (KiCad python).

JLCPCB (2026-12-09, order SMT026120761044_Y42) asked to confirm polarity because the silkscreen
had no polarity marks. C1/C7 footprints carry no silkscreen; the LCSC footprints (C2983388,
C242173) mark pad 1 as '+', the same as the KiCad pad 1 (VIN / BUCK_5V).
D10/D11 (PESD5V0U1BL, bidirectional; LCSC footprint SOD-882 '-BI') need no polarity mark.
Only silkscreen text is added; no copper, no placement. Run: KiCad python add_polarity_silk.py
"""
import pcbnew
from pathlib import Path
P = Path(__file__).resolve().parent.parent / 'tab5-fpga-carrier-r5l.kicad_pcb'
MARKS = {'C1': (32.6, 57.0), 'C7': (41.9, 52.9)}   # KiCad mm, just outside pad 1
b = pcbnew.LoadBoard(str(P))
fps = {f.GetReference(): f for f in b.GetFootprints()}
for ref in MARKS:
    pad = [p for p in fps[ref].Pads() if p.GetNumber() == '1'][0]
    assert pad.GetNetname() in ('VIN', 'BUCK_5V'), (ref, pad.GetNetname())
for d in list(b.GetDrawings()):
    if d.GetClass() == 'PCB_TEXT' and d.GetText() == '+' and d.GetLayer() == pcbnew.F_SilkS:
        b.Remove(d)
for ref, (x, y) in MARKS.items():
    t = pcbnew.PCB_TEXT(b)
    t.SetText('+'); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.2), pcbnew.FromMM(1.2)))
    t.SetTextThickness(pcbnew.FromMM(0.2))
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    b.Add(t)
b.Save(str(P))
print('polarity marks:', MARKS)
