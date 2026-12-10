// Rename the imported power nets power_GND / power_+3V3 / power_+5V to the names the PCB uses.
// At most ~35 s per call (bridge timeout); rerun until "remaining" is 0.
const t0=Date.now();
const MAP={"power_GND":"GND","power_+3V3":"+3V3","power_+5V":"+5V"};
const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,1500));
const flags=(await eda.sch_PrimitiveComponent.getAll()).filter(c=>c.getState_ComponentType?.()==="netflag"&&MAP[c.getState_Net()]);
const wires=(await eda.sch_PrimitiveWire.getAll()).filter(w=>MAP[w.getState_Net()]);
let done=0,failed=0;
const late=()=>Date.now()-t0>35000;
for(const w of wires){if(late())break;try{const m=await eda.sch_PrimitiveWire.modify(w.getState_PrimitiveId(),{net:MAP[w.getState_Net()]});m?done++:failed++;}catch(e){failed++;}}
for(const f of flags){if(late())break;
  const want=MAP[f.getState_Net()];
  const a=(await eda.sch_PrimitiveAttribute.getAll(f.getState_PrimitiveId())).find(x=>x.getState_Key()==="Name");
  const m=a&&await eda.sch_PrimitiveAttribute.modify(a.getState_PrimitiveId(),{value:want});
  m?done++:failed++;}
const saved=await eda.sch_Document.save();
return {wires:wires.length,flags:flags.length,done,failed,remaining:wires.length+flags.length-done-failed,saved};
