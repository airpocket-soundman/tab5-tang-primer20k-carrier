"""Widen new VIN copper, using actual DRC constraints, and report every neck."""
from pathlib import Path
import json,sys,subprocess,collections
import pcbnew
H=Path(__file__).resolve().parent;v=sys.argv[1];K=H/v/'design/kicad';P=K/'tab5-fpga-carrier.kicad_pcb';CLI=Path(sys.executable).parent/'kicad-cli.exe'
base=H.parent/('lcsc-priority' if v=='full' else 'lcsc-lite-a')/'design/kicad/tab5-fpga-carrier.kicad_pcb'
old=pcbnew.LoadBoard(str(base));oldids={t.m_Uuid.AsString() for t in old.GetTracks()}
b=pcbnew.LoadBoard(str(P));levels=[.6,.5,.4,.3,.25,.2,.15,.127]
selected={t.m_Uuid.AsString():0 for t in b.GetTracks() if not isinstance(t,pcbnew.PCB_VIA) and t.GetNetname()=='VIN' and t.m_Uuid.AsString() not in oldids}
for t in b.GetTracks():
    if t.m_Uuid.AsString() in selected:t.SetWidth(pcbnew.FromMM(.6))
for f in b.GetFootprints():
    if f.GetReference()=='C26':f.SetValue('1n')
for iteration in range(12):
    pcbnew.SaveBoard(str(P),b);b=pcbnew.LoadBoard(str(P));b.BuildConnectivity();pcbnew.ZONE_FILLER(b).Fill(b.Zones());pcbnew.SaveBoard(str(P),b)
    out=K/'sim/drc-final.json';r=subprocess.run([str(CLI),'pcb','drc','--severity-all','--format','json','-o',str(out),str(P)],capture_output=True)
    if r.returncode:raise RuntimeError(r.stdout.decode('utf8',errors='replace'))
    d=json.loads(out.read_text(encoding='utf8'));print(v,'DRC',iteration,len(d['violations']),'unconnected',len(d['unconnected_items']),flush=True)
    tracks={t.m_Uuid.AsString():t for t in b.GetTracks()};changed=False
    for violation in d['violations']:
        for item in violation['items']:
            uid=item['uuid'];t=tracks.get(uid)
            if not t:continue
            if violation['type']=='via_dangling' and t.GetNetname()=='VIN':b.RemoveNative(t);changed=True;continue
            if uid in selected and violation['type'] in ('clearance','hole_clearance','shorting_items','solder_mask_bridge'):
                index=selected[uid]
                if index+1<len(levels):selected[uid]=index+1;t.SetWidth(pcbnew.FromMM(levels[index+1]));changed=True
    if not changed:break
widths=collections.defaultdict(float)
necks=[]
for t in b.GetTracks():
    if not isinstance(t,pcbnew.PCB_VIA) and t.GetNetname()=='VIN' and t.m_Uuid.AsString() in selected:
        w=round(pcbnew.ToMM(t.GetWidth()),3);length=pcbnew.ToMM(t.GetLength());widths[str(w)]+=length
        if w<.4:necks.append({'width_mm':w,'length_mm':length,'start_mm':[pcbnew.ToMM(t.GetStart().x),pcbnew.ToMM(t.GetStart().y)],'end_mm':[pcbnew.ToMM(t.GetEnd().x),pcbnew.ToMM(t.GetEnd().y)]})
(K/'sim/power-copper-widths.json').write_text(json.dumps({'new_switched_VIN_length_by_width_mm':dict(widths),'necks':necks,'note':'DRC clearance checked. Width/length and actual resistance must be included in current/temperature review; DRC alone does not establish current rating.'},indent=2)+'\n')
print('VIN new copper width/length',dict(widths),flush=True)
if d['violations'] or d['unconnected_items']:raise SystemExit(1)
