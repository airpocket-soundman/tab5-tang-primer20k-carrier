from pathlib import Path
import sys,pcbnew
K=Path(__file__).resolve().parent/sys.argv[1]/'design/kicad';p=K/'tab5-fpga-carrier.kicad_pcb';b=pcbnew.LoadBoard(str(p))
for f in b.GetFootprints():
 if f.GetReference()=='D3':f.SetValue('SMBJ13A-13-F')
 if f.GetReference()=='C26':f.SetValue('1n')
pcbnew.SaveBoard(str(p),b)
