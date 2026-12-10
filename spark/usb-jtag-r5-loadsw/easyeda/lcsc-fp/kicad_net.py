"""Print the KiCad tracks of one net in EasyEDA coordinates (mm, y negated). KiCad python."""
import pcbnew, sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
b = pcbnew.LoadBoard(str(H.parents[1] / 'full/design/kicad/tab5-fpga-carrier-r5l.kicad_pcb'))
mm = pcbnew.ToMM
L = {pcbnew.F_Cu: 1, pcbnew.B_Cu: 2, pcbnew.In1_Cu: 15, pcbnew.In2_Cu: 16}
out = []
for t in b.GetTracks():
    if t.GetNetname().lstrip('/') != sys.argv[1]:
        continue
    if t.GetClass() == 'PCB_VIA':
        out.append(['via', round(mm(t.GetX()), 4), round(-mm(t.GetY()), 4)])
    else:
        out.append(['seg', L[t.GetLayer()], round(mm(t.GetStart().x), 4), round(-mm(t.GetStart().y), 4),
                    round(mm(t.GetEnd().x), 4), round(-mm(t.GetEnd().y), 4), round(mm(t.GetWidth()), 4)])
print(json.dumps(out))
