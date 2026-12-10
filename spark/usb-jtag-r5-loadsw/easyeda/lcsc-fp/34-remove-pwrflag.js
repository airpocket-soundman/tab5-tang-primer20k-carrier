// KiCad PWR_FLAG symbols are ERC helpers; EasyEDA imported them as net flags of one global net and shorted the rails.
// Delete the 8 flags and their zero-length stub wires, then try renaming one GND flag + wire to see what works.
const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,3000));
let comps=await eda.sch_PrimitiveComponent.getAll();
const flags=comps.filter(c=>c.getState_ComponentType?.()==="netflag"&&c.getState_Net()==="power_PWR_FLAG");
const wires=await eda.sch_PrimitiveWire.getAll();
const stubs=wires.filter(w=>{const p=w.getState_Line().flat?w.getState_Line().flat():w.getState_Line();
  return flags.some(f=>p.every((v,i)=>Math.abs(v-(i%2?f.getState_Y():f.getState_X()))<0.5));});
const r={flags:flags.length,stubs:stubs.length};
if(flags.length){r.delW=await eda.sch_PrimitiveWire.delete(stubs.map(w=>w.getState_PrimitiveId()));
  r.delF=await eda.sch_PrimitiveComponent.delete(flags.map(f=>f.getState_PrimitiveId()));}
// pilot rename on one GND flag
comps=await eda.sch_PrimitiveComponent.getAll();
const g=comps.find(c=>c.getState_Designator()==="#PWR001");
const a=(await eda.sch_PrimitiveAttribute.getAll(g.getState_PrimitiveId())).find(x=>x.getState_Key()==="Name");
await eda.sch_PrimitiveAttribute.modify(a.getState_PrimitiveId(),{value:"GND"});
const g2=(await eda.sch_PrimitiveComponent.getAll()).find(c=>c.getState_Designator()==="#PWR001");
r.flagNetAfter=g2.getState_Net();
const w=(await eda.sch_PrimitiveWire.getAll()).find(w=>w.getState_PrimitiveId()&&w.getState_Net()==="power_GND"&&JSON.stringify(w.getState_Line()).startsWith("[260"));
if(w){r.wireBefore=[w.getState_PrimitiveId(),w.getState_Line()];
  try{const m=await eda.sch_PrimitiveWire.modify(w.getState_PrimitiveId(),{net:"GND"});r.wireAfter=m&&m.getState_Net();}catch(e){r.wireErr=String(e.message||e);}}
r.saved=await eda.sch_Document.save();
return r;
