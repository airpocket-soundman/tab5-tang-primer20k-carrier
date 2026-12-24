from pathlib import Path
import sys,json,pcbnew
H=Path(__file__).resolve().parent;v=sys.argv[1];K=H/v/'design/kicad';P=K/'tab5-fpga-carrier.kicad_pcb';b=pcbnew.LoadBoard(str(P));mm=pcbnew.FromMM
V=lambda x,y:pcbnew.VECTOR2I(mm(x),mm(y))
shifts=([((30.5,54.2),(30.2,54.5))] if v=='full' else [((43.8,38.3),(43.8,38.5))])
for a,z in shifts:
 old,new=V(*a),V(*z)
 for t in b.GetTracks():
  if t.GetNetname()!='GND':continue
  if isinstance(t,pcbnew.PCB_VIA):
   if (t.GetPosition()-old).EuclideanNorm()<100:t.SetPosition(new)
  else:
   if (t.GetStart()-old).EuclideanNorm()<100:t.SetStart(new)
   if (t.GetEnd()-old).EuclideanNorm()<100:t.SetEnd(new)
d=json.loads((K/'sim/drc-final.json').read_text());dead={i['uuid'] for x in d['violations'] if x['type']=='track_dangling' for i in x['items']}
for t in list(b.GetTracks()):
 if t.m_Uuid.AsString() in dead and t.GetNetname()=='VIN':b.RemoveNative(t)
pcbnew.SaveBoard(str(P),b);b=pcbnew.LoadBoard(str(P));b.BuildConnectivity();pcbnew.ZONE_FILLER(b).Fill(b.Zones());pcbnew.SaveBoard(str(P),b)
