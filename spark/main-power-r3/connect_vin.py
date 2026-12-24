"""Join actual retained VIN islands, then trim cut-off legacy stubs."""
from pathlib import Path
import sys,math,json
import pcbnew
H=Path(__file__).resolve().parent;v=sys.argv[1];K=H/v/'design/kicad';sys.path.insert(0,str(K/'gen'))
import design,route_pcb as rt
P=K/'tab5-fpga-carrier.kicad_pcb';b=pcbnew.LoadBoard(str(P));mm=pcbnew.FromMM
def V(x,y):return pcbnew.VECTOR2I(mm(x),mm(y))
def xy(p):return pcbnew.ToMM(p.x),pcbnew.ToMM(p.y)
# One physical via per position/net. Duplicate generated vias are redundant.
seen=set()
for t in list(b.GetTracks()):
    if isinstance(t,pcbnew.PCB_VIA):
        key=(t.GetNetname(),t.GetPosition().x,t.GetPosition().y)
        if key in seen:b.RemoveNative(t)
        else:seen.add(key)
b.BuildConnectivity();conn=b.GetConnectivity()
items=[p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()=='VIN']+[t for t in b.GetTracks() if t.GetNetname()=='VIN']
todo={i.m_Uuid.AsString():i for i in items};groups=[]
while todo:
    stack=[next(iter(todo.values()))];group=[]
    while stack:
        t=stack.pop();key=t.m_Uuid.AsString()
        if key not in todo:continue
        del todo[key];group.append(t)
        stack.extend(x for x in conn.GetConnectedItems(t,pcbnew.EXCLUDE_ZONES) if x.GetNetname()=='VIN')
    groups.append(group)
valid=[];pruned=0
for g in groups:
    if any(x.GetClass()=='PAD' for x in g):valid.append(g)
    else:
        for t in g:b.RemoveNative(t);pruned+=1
print(v,'physical VIN components:',len(valid),'orphan copper removed:',pruned,flush=True)
u=next(f for f in b.GetFootprints() if f.GetReference()=='U11');ux,uy=xy(u.GetPosition())
anchors=[]
layers={pcbnew.F_Cu:0,pcbnew.In2_Cu:1,pcbnew.B_Cu:2}
for i,g in enumerate(valid):
    ts=[t for t in g if t.GetClass()=='PCB_TRACK' and t.GetLayer() in layers]
    wide=[t for t in ts if pcbnew.ToMM(t.GetWidth())>=.4];ts=wide or ts
    options=[(*xy(p),layers[t.GetLayer()]) for t in ts for p in (t.GetStart(),t.GetEnd())]
    if any(p.GetClass()=='PAD' and p.GetParentFootprint().GetReference()=='U11' for p in g):
        a=max(options,key=lambda a:math.dist(a[:2],(ux,uy)))
    else:a=min(options,key=lambda a:math.dist(a[:2],(ux,uy)))
    anchors.append((a[0],a[1],(a[2],),'island'+str(i)))
if len(valid)>1:
    x0,y0,x1,y1=design.BOARD;r=rt.Router(b,x0,y0,x1,y1);r.load(design.BOARD);r.max_exp=350000
    for t in b.GetTracks():
        n=r.nid(t.GetNetname())
        if isinstance(t,pcbnew.PCB_VIA):
            for l in range(3):r.stamp_disc(l,*xy(t.GetPosition()),n,pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu))/2+rt.CLR+rt.TW/2)
        elif t.GetLayer() in layers:r.stamp_path(layers[t.GetLayer()],[xy(t.GetStart()),xy(t.GetEnd())],n,pcbnew.ToMM(t.GetWidth()))
    r.base=[o.copy() for o in r.occ];r.pads['VIN']=anchors
    assert r.route_net('VIN',.127,30),'Could not join actual VIN components'
    for name,l,pts,w in r.tracks:
        for a,z in zip(pts,pts[1:]):
            t=pcbnew.PCB_TRACK(b);t.SetStart(V(*a));t.SetEnd(V(*z));t.SetWidth(mm(w));t.SetLayer([pcbnew.F_Cu,pcbnew.In2_Cu,pcbnew.B_Cu][l]);t.SetNet(b.FindNet(name));b.Add(t)
    for name,x,y in r.vias:
        t=pcbnew.PCB_VIA(b);t.SetPosition(V(x,y));t.SetWidth(mm(.6));t.SetDrill(mm(.3));t.SetViaType(pcbnew.VIATYPE_THROUGH);t.SetNet(b.FindNet(name));b.Add(t)
# Merge only near-coincident same-net vias whose retained copper still covers
# the removed via centre. This removes duplicate drill hits without moving routes.
kept=[]
for t in list(b.GetTracks()):
    if not isinstance(t,pcbnew.PCB_VIA):continue
    x,y=xy(t.GetPosition())
    if any(n==t.GetNetname() and math.dist((x,y),(a,z))<.25 for n,a,z in kept):b.RemoveNative(t)
    else:kept.append((t.GetNetname(),x,y))
# Trim graph leaves only when their endpoint does not touch a VIN pad or via.
def node(p,l):return (round(p.x/100),round(p.y/100),l)
tracks=[t for t in b.GetTracks() if t.GetNetname()=='VIN' and not isinstance(t,pcbnew.PCB_VIA)]
pads=[p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname()=='VIN']
viaxy={tuple(xy(t.GetPosition())) for t in b.GetTracks() if isinstance(t,pcbnew.PCB_VIA) and t.GetNetname()=='VIN'}
for iteration in range(500):
    adj={}
    for t in tracks:
        for p in (t.GetStart(),t.GetEnd()):adj.setdefault(node(p,t.GetLayer()),[]).append(t)
    leaves=[]
    for t in tracks:
        for p in (t.GetStart(),t.GetEnd()):
            if len(adj[node(p,t.GetLayer())])!=1:continue
            if xy(p) in viaxy:continue
            if any(q.IsOnLayer(t.GetLayer()) and q.GetBoundingBox().Contains(p) for q in pads):continue
            # Endpoint may attach to the middle of another collinear segment.
            x,y=xy(p);touch=False
            for other in tracks:
                if other==t or other.GetLayer()!=t.GetLayer():continue
                a,z=xy(other.GetStart()),xy(other.GetEnd());dx,dy=z[0]-a[0],z[1]-a[1]
                f=((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy) if dx*dx+dy*dy else -1
                if 0<=f<=1 and math.dist((x,y),(a[0]+f*dx,a[1]+f*dy))<pcbnew.ToMM(t.GetWidth()+other.GetWidth())/2+1e-4:touch=True;break
            if not touch:leaves.append(t);break
    if not leaves:break
    for t in leaves:
        if t in tracks:tracks.remove(t);b.RemoveNative(t)
pcbnew.SaveBoard(str(P),b);b=pcbnew.LoadBoard(str(P));b.BuildConnectivity();pcbnew.ZONE_FILLER(b).Fill(b.Zones());pcbnew.SaveBoard(str(P),b)
(K/'sim/main-vin-connectivity.json').write_text(json.dumps({'initial_pad_islands':len(valid),'orphan_items_removed':pruned,'joined_anchors':anchors,'trim_iterations':iteration},indent=2)+'\n')
print('Joined and trimmed VIN copper.',flush=True)
