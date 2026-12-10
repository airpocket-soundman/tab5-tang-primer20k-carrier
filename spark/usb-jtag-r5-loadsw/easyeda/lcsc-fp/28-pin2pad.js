// Which parts have a schematic pin number with no pad of that number on the PCB footprint (or the reverse)?
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
await new Promise(r=>setTimeout(r,2000));
const pads={};
for(const c of await eda.pcb_PrimitiveComponent.getAll()){
  const d=c.getState_Designator();
  pads[d]=new Set((await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId())).map(p=>String(p.getState_PadNumber())).filter(Boolean));
}
const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,2000));
const out=[];
for(const c of await eda.sch_PrimitiveComponent.getAll()){
  const d=c.getState_Designator();
  if(!d||!pads[d])continue;
  const pins=new Set((await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId())).map(p=>String(p.getState_PinNumber())));
  const noPad=[...pins].filter(p=>!pads[d].has(p)),noPin=[...pads[d]].filter(p=>!pins.has(p));
  if(noPad.length||noPin.length)out.push({d,noPad,noPin});
}
return out;
