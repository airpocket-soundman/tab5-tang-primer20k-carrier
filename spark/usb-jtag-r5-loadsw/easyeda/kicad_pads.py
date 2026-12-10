import pcbnew, json
from pathlib import Path
H = Path(__file__).resolve().parent
b = pcbnew.LoadBoard(str(H.parent / 'full/design/kicad/tab5-fpga-carrier-r5l.kicad_pcb'))
mm = pcbnew.ToMM
out = []
for f in b.GetFootprints():
    for p in f.Pads():
        out.append([f.GetReference(), p.GetNumber(), p.GetNetname().lstrip('/'), round(mm(p.GetX()), 3), round(mm(p.GetY()), 3)])
nets = sorted(str(n).lstrip('/') for n in b.GetNetInfo().NetsByName().keys() if str(n))
json.dump({'pads': out, 'nets': nets}, open(H / 'import-compat/kpads.json', 'w'))
print(len(out), len(nets))
