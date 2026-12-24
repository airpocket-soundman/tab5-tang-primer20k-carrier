"""Conservative +5V copper path resistance to Core pins; KiCad Python."""
import collections,heapq,json,math
from pathlib import Path
import pcbnew
H=Path(__file__).resolve().parent
b=pcbnew.LoadBoard(str(H.parent/'tab5-fpga-carrier.kicad_pcb'))
mm=pcbnew.ToMM
tracks=[t for t in b.GetTracks() if t.GetNetname()=='VIN' and not isinstance(t,pcbnew.PCB_VIA)]
vias=[t for t in b.GetTracks() if t.GetNetname()=='VIN' and isinstance(t,pcbnew.PCB_VIA)]
pads=[(f.GetReference(),p) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()=='VIN']
g=collections.defaultdict(list);points={}
def node(layer,p):
 k=(layer,p.x,p.y);points[k]=p;return k
def edge(a,c,r):g[a].append((c,r));g[c].append((a,r))
for t in tracks:
 for p in (t.GetStart(),t.GetEnd()):node(t.GetLayer(),p)
for v in vias:
 ns=[node(l,v.GetPosition()) for l in (pcbnew.F_Cu,pcbnew.In2_Cu,pcbnew.B_Cu)]
 for a,c in zip(ns,ns[1:]):edge(a,c,.001) # 2mOhm full via conservative nominal
# Add junctions where finite-width copper overlaps despite offset centrelines.
for t in tracks:
 a=t.GetStart();c=t.GetEnd();dx=c.x-a.x;dy=c.y-a.y;ll=dx*dx+dy*dy
 for k,pp in list(points.items()):
  if k[0]!=t.GetLayer():continue
  q=max(0,min(1,((pp.x-a.x)*dx+(pp.y-a.y)*dy)/(ll or 1)))
  v=pcbnew.VECTOR2I(round(a.x+q*dx),round(a.y+q*dy));distance=(pp-v).EuclideanNorm()/1e6
  if 0<distance<=mm(t.GetWidth())/2:
   other=node(t.GetLayer(),v)
   edge(k,other,.00001724*distance/(.127*.0175))
# Include pads touching the interior of a track, not just segment endpoints.
for ref,p in pads:
 for t in tracks:
  if not p.IsOnLayer(t.GetLayer()):continue
  a=t.GetStart();c=t.GetEnd();dx=c.x-a.x;dy=c.y-a.y;ll=dx*dx+dy*dy
  pp=p.GetPosition();q=max(0,min(1,((pp.x-a.x)*dx+(pp.y-a.y)*dy)/(ll or 1)))
  v=pcbnew.VECTOR2I(round(a.x+q*dx),round(a.y+q*dy))
  if p.HitTest(v):node(t.GetLayer(),v)
for t in tracks:
 a=t.GetStart();c=t.GetEnd();dx=c.x-a.x;dy=c.y-a.y;ll=dx*dx+dy*dy
 hits=[]
 for k,p in list(points.items()):
  if k[0]!=t.GetLayer():continue
  q=((p.x-a.x)*dx+(p.y-a.y)*dy)/ll if ll else 0
  if -.000001<=q<=1.000001 and abs((p.x-a.x)*dy-(p.y-a.y)*dx)/math.sqrt(ll or 1)<10:hits.append((q,k))
 hits.sort()
 th=.035 if t.GetLayer() in (pcbnew.F_Cu,pcbnew.B_Cu) else .0175
 for (_,n),(_,m) in zip(hits,hits[1:]):
  length=math.hypot(n[1]-m[1],n[2]-m[2])/1e6
  edge(n,m,.00001724*length/(mm(t.GetWidth())*th))
for ref,p in pads:
 pn=('pad',ref,p.GetNumber())
 for k,pos in list(points.items()):
  if p.IsOnLayer(k[0]) and p.HitTest(pos):edge(pn,k,0)
source=('pad','U11','6');dist={source:0};q=[(0,str(source),source)]
while q:
 d,_,n=heapq.heappop(q)
 if d>dist[n]:continue
 for m,r in g[n]:
  nd=d+r
  if nd<dist.get(m,1e99):dist[m]=nd;heapq.heappush(q,(nd,str(m),m))
targets=[('J3','25'),('J3','27'),('J3','29'),('U2','7')]
res={ref+'.'+pin:dist.get(('pad',ref,pin)) for ref,pin in targets}
assert all(x is not None for x in res.values()),res
out={'ok':True,'source':'U11.OUT6','copper_path_resistance_ohm':res,'max_20C_ohm':max(res.values()),'max_85C_ohm':max(res.values())*(1+.00393*65),'path_drop_at_2A_85C_V':max(res.values())*(1+.00393*65)*2,'model':'Shortest series path,35um outer/17.5um inner,2mohm full via; conservative independent load routing, not hardware thermal qualification.'}
(H/'input_power_dc_check.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
