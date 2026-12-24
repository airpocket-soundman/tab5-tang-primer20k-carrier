"""Route the isolated external-main-power revision. Run with KiCad Python."""
from pathlib import Path
import json, sys
import pcbnew

H=Path(__file__).resolve().parent
variant=sys.argv[1]
assert variant in ('full','lite-a')
K=H/variant/'design/kicad'
sys.path.insert(0,str(K/'gen'))
import design
import route_pcb as rt
mm=pcbnew.FromMM
def V(x,y):return pcbnew.VECTOR2I(mm(x),mm(y))
def xy(p):return pcbnew.ToMM(p.x),pcbnew.ToMM(p.y)

def rect(f,a,z,layer,width=.05):
    g=pcbnew.PCB_SHAPE(f);g.SetShape(pcbnew.SHAPE_T_RECT);g.SetStart(V(*a));g.SetEnd(V(*z));g.SetLayer(layer);g.SetWidth(mm(width));f.Add(g)

def land(f,n,x,y,w,h):
    p=pcbnew.PAD(f);p.SetNumber(str(n));p.SetAttribute(pcbnew.PAD_ATTRIB_SMD);p.SetShape(pcbnew.PAD_SHAPE_RECT);p.SetPosition(V(x,y));p.SetSize(V(w,h))
    ls=pcbnew.LSET()
    for l in (pcbnew.F_Cu,pcbnew.F_Mask,pcbnew.F_Paste):ls.AddLayer(l)
    p.SetLayerSet(ls);f.Add(p)

def efuse():
    f=pcbnew.FOOTPRINT(None);f.SetFPID(pcbnew.LIB_ID('carrier','TI_RPW0010A_TPS25947'));f.SetAttributes(pcbnew.FP_SMD)
    f.SetLibDescription('TI RPW0010A,4225183/A08/2019. Composite same-number corner lands form recommended L shapes. IN5/OUT6 full2.4mm power lands. No exposed ground pad.')
    rect(f,(-1,-1),(1,1),pcbnew.F_Fab);rect(f,(-1.45,-1.45),(1.45,1.45),pcbnew.F_CrtYd)
    for n,x,y in [(1,-.9,-.7),(4,-.9,.7),(7,.9,.7),(10,.9,-.7)]:
        land(f,n,x,y,.6,.3)
        land(f,n,(-.725 if x<0 else .725),(-.875 if y<0 else .875),.25,.65)
    for n,x,y in [(2,-.9,-.225),(3,-.9,.225),(8,.9,.225),(9,.9,-.225)]:land(f,n,x,y,.6,.25)
    land(f,5,-.25,0,.3,2.4);land(f,6,.25,0,.3,2.4)
    return f

def switch():
    f=pcbnew.FOOTPRINT(None);f.SetFPID(pcbnew.LIB_ID('carrier','SW_XKB5858_Z_TP75_C692487'));f.SetAttributes(pcbnew.FP_SMD)
    f.SetLibDescription('XKB5858-Z-TP-75 RevA1 2025-07-16. TOP-view mirror of manufacturer BOTTOM-view pin diagram. Contact1-2 released/2-3 latched. Second pole4/5/6 unused. Recommended land10x5 envelope rotated90deg,1x3mm lands,pitch2mm.')
    rect(f,(-2.9,-2.9),(2.9,2.9),pcbnew.F_Fab);rect(f,(-3.2,-5.3),(3.2,5.3),pcbnew.F_CrtYd)
    for n,x,y in [(1,2,-3.5),(2,0,-3.5),(3,-2,-3.5),(4,2,3.5),(5,0,3.5),(6,-2,3.5)]:land(f,n,x,y,1,3)
    return f

P=K/'tab5-fpga-carrier.kicad_pcb'
b=pcbnew.LoadBoard(str(P));fps={f.GetReference():f for f in b.GetFootprints()}
assert 'U11' not in fps,'Already revised; rerouting must use a fresh legacy source copy.'
models={c.ref:c for c in design.build()}
for name in ('VIN_OR','MAIN_EN','MAIN_ON','MAIN_OV','MAIN_CT','MAIN_ILM'):
    if not b.FindNet(name):b.Add(pcbnew.NETINFO_ITEM(b,name))
# Rebuild only the changed12V tree and old FPGA-stop enable routes.
oldsw=fps['SW3'];oldpads=[xy(p.GetPosition()) for p in oldsw.Pads()]
removed={}
cx,cy=models['U11'].pos
input_rects=[]
for ref in ('D1','D2','D3','C1'):
    for pad in fps[ref].Pads():
        if pad.GetNetname()=='VIN':
            box=pad.GetBoundingBox();box.Inflate(mm(.35));input_rects.append(box)
cluster=pcbnew.BOX2I(V(cx-6,cy-5),V(12,10))
for t in list(b.GetTracks()):
    n=t.GetNetname()
    cut_vin=n=='VIN' and (t.GetBoundingBox().Intersects(cluster) or any(t.GetBoundingBox().Intersects(box) for box in input_rects))
    if cut_vin or n=='BUCK_EN' or (n=='GND' and any(min(__import__('math').dist(xy(t.GetStart()),p),__import__('math').dist(xy(t.GetEnd()),p))<.01 for p in oldpads)):
        removed[n]=removed.get(n,0)+1;b.RemoveNative(t)
for ref in ('D1','D2','D3','C1'):
    for pad in fps[ref].Pads():
        if pad.GetNetname()=='VIN':pad.SetNet(b.FindNet('VIN_OR'))
for ref in ['SW3','U11','R53','R54','R55','R56','R57','R58','C25','C26']:
    c=models[ref]
    if ref=='SW3':f=switch()
    elif ref=='U11':f=efuse()
    else:
        lib,name=c.fp.split(':');f=pcbnew.FootprintLoad('C:/Program Files/KiCad/10.0/share/kicad/footprints/'+lib+'.pretty',name)
        assert f is not None,c.fp
    if ref in ('SW3','U11'):pcbnew.FootprintSave(str(K/'lib/carrier.pretty'),f)
    b.Add(f)
    if c.side=='B':f.Flip(V(0,0),False)
    f.SetReference(ref);f.SetValue(c.value);f.SetPosition(V(*c.pos));f.SetOrientationDegrees(c.rot)
    f.Reference().SetVisible(False);f.Value().SetVisible(False)
    pins=c.pads if c.pads is not None else c.pins
    for p in f.Pads():
        net=pins.get(p.GetNumber())
        if net:p.SetNet(b.FindNet(net))
    if ref=='SW3':b.RemoveNative(oldsw)

# Re-stitch local grounds after adding bottom-side pads; remove old ground
# vias beneath the new package rather than accepting via-in-pad shorts.
cx,cy=models['U11'].pos
for t in list(b.GetTracks()):
    if t.GetNetname()=='GND':
        bb=t.GetBoundingBox()
        if pcbnew.ToMM(bb.GetRight())>=cx-6 and pcbnew.ToMM(bb.GetLeft())<=cx+6 and pcbnew.ToMM(bb.GetBottom())>=cy-5 and pcbnew.ToMM(bb.GetTop())<=cy+5:
            b.RemoveNative(t)


x0,y0,x1,y1=design.BOARD
rt.GRID=.1;rt.TW=.127
r=rt.Router(b,x0,y0,x1,y1);r.load(design.BOARD);r.max_exp=100000
layers={pcbnew.F_Cu:0,pcbnew.In2_Cu:1,pcbnew.B_Cu:2}
for t in b.GetTracks():
    n=r.nid(t.GetNetname())
    if isinstance(t,pcbnew.PCB_VIA):
        for l in range(3):r.stamp_disc(l,*xy(t.GetPosition()),n,pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu))/2+rt.CLR+rt.TW/2)
    elif t.GetLayer() in layers:r.stamp_path(layers[t.GetLayer()],[xy(t.GetStart()),xy(t.GetEnd())],n,pcbnew.ToMM(t.GetWidth()))
r.base=[o.copy() for o in r.occ]
# Seed retained switched-VIN copper as attachment targets. DRC verifies that
# retained islands really connect; these seeds are not duplicated in output.
seed=[('VIN',layers[t.GetLayer()],[xy(t.GetStart()),xy(t.GetEnd())],pcbnew.ToMM(t.GetWidth())) for t in b.GetTracks() if t.GetNetname()=='VIN' and not isinstance(t,pcbnew.PCB_VIA) and t.GetLayer() in layers]
r.tracks.extend(seed)
# Escape the long narrow power lands through their ends; widen outside the package.
for net,pin,direction in [('VIN_OR','5',-1),('VIN','6',1)]:
    entries=r.pads[net]
    for i,(x,y,ls,ref) in enumerate(entries):
        if ref=='U11.'+pin:
            pts=[(x,y),(x,y+direction*2.0)]
            r.perm.append((net,ls[0],pts,.25));r.stamp_path(ls[0],pts,r.nid(net),.25)
            entries[i]=(x,y+direction*2.0,ls,ref)
    r.base=[o.copy() for o in r.occ]
# Use the horizontal portion of composite corner pads as the routing anchor.
for net,pin in [('MAIN_EN','1'),('MAIN_CT','7')]:
    a=[e for e in r.pads[net] if e[3]=='U11.'+pin]
    chosen=max(a,key=lambda e:abs(e[0]-cx))
    r.pads[net]=[e for e in r.pads[net] if e[3]!='U11.'+pin]+[chosen]
r.add_escape_stubs({'U11.1':(1.3,lambda x,y:(-1,0)), 'U11.2':(1.3,lambda x,y:(-1,0)), 'U11.7':(1.3,lambda x,y:(1,0)), 'U11.9':(1.3,lambda x,y:(1,0))})
# Ground8 is between two signals; reserve a remote stitch before routing them.
fp=next(f for f in b.GetFootprints() if f.GetReference()=='U11')
gp=next(p for p in fp.Pads() if p.GetNumber()=='8');gx,gy=xy(gp.GetPosition());gpts=[(gx,gy),(cx+2.8,gy)]
r.perm.append(('GND',0,gpts,.127));r.stamp_path(0,gpts,r.nid('GND'),.127)
r.vias.append(('GND',cx+2.8,gy))
for l in range(3):r.stamp_disc(l,cx+2.8,gy,r.nid('GND'),.51)
r.base=[o.copy() for o in r.occ]
branch=[e for e in r.pads['VIN_OR'] if e[3].startswith(('SW3.','R57.'))]
r.pads['VIN_OR']=[e for e in r.pads['VIN_OR'] if e not in branch]
failed=[]
for net,w in [('MAIN_EN',.127),('MAIN_OV',.127),('MAIN_CT',.127),('MAIN_ILM',.127),('VIN_OR',.127),('VIN',.127),('BUCK_EN',.2),('MAIN_ON',.2)]:
    ok=r.route_net(net,w,30);print(variant,net,ok,flush=True)
    if not ok:failed.append(net)
r.pads['VIN_OR']+=branch
ok=r.route_net('VIN_OR',.2,30);print(variant,'VIN_OR control branches',ok,flush=True)
if not ok:failed.append('VIN_OR control branches')
localgrounds={ref for x,y,l,ref in r.gnd_pads() if ref.split('.')[0] in {'R53','R54','R55','R56','R57','R58','C25','C26'}}
r.stitch_gnd(select=lambda ref:ref in localgrounds)
for name,l,pts,w in r.perm+r.tracks[len(seed):]:
    for a,z in zip(pts,pts[1:]):
        if a==z:continue
        t=pcbnew.PCB_TRACK(b);t.SetStart(V(*a));t.SetEnd(V(*z));t.SetNet(b.FindNet(name));t.SetLayer([pcbnew.F_Cu,pcbnew.In2_Cu,pcbnew.B_Cu][l]);t.SetWidth(mm(w));b.Add(t)
seen_ground=[]
for name,x,y in r.vias:
    if name=='GND' and any(__import__('math').dist((x,y),p)<.56 for p in seen_ground):continue
    if name=='GND':seen_ground.append((x,y))
    v=pcbnew.PCB_VIA(b);v.SetPosition(V(x,y));v.SetWidth(mm(.6));v.SetDrill(mm(.3));v.SetViaType(pcbnew.VIATYPE_THROUGH);v.SetNet(b.FindNet(name));b.Add(v)
tb=b.GetTitleBlock();tb.SetRevision('single-sided-main-power-r4');tb.SetDate('2026-10-26')
pcbnew.SaveBoard(str(P),b)
# Reload to discard stale zone connectivity inherited from old footprints.
b=pcbnew.LoadBoard(str(P));b.BuildConnectivity();pcbnew.ZONE_FILLER(b).Fill(b.Zones());pcbnew.SaveBoard(str(P),b)
(K/'sim/main-power-route.json').write_text(json.dumps({'variant':variant,'failed_nets':failed,'removed_old_tracks':removed,'new_power_track_mm':.6,'IC_power_neck_mm':.25,'new_SMD_side':'top','main_switch':'C692487','efuse':'C3662793'},indent=2)+'\n')
raise SystemExit(1 if failed else 0)
