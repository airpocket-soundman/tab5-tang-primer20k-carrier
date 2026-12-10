// Make every schematic component's Footprint attribute point at the footprint its PCB part really uses.
// Runs for at most ~35 s per call (bridge timeout); rerun until "remaining" is 0.
const t0=Date.now();
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
await new Promise(r=>setTimeout(r,2000));
const want={};
for(const c of await eda.pcb_PrimitiveComponent.getAll()){const d=c.getState_Designator();if(d)want[d]=c.getState_Footprint();}
const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,2000));
const comps=(await eda.sch_PrimitiveComponent.getAll()).filter(c=>{const d=c.getState_Designator();return d&&want[d];});
const todo=comps.filter(c=>(c.getState_Footprint?.()||{}).uuid!==want[c.getState_Designator()].uuid);
const done=[],failed=[];
for(const c of todo){
  if(Date.now()-t0>35000)break;
  const d=c.getState_Designator();
  const a=(await eda.sch_PrimitiveAttribute.getAll(c.getState_PrimitiveId())).find(x=>x.getState_Key()==="Footprint");
  const m=a&&await eda.sch_PrimitiveAttribute.modify(a.getState_PrimitiveId(),{value:want[d].uuid});
  (m&&m.getState_Value()===want[d].uuid?done:failed).push(d);
}
const saved=await eda.sch_Document.save();
return {parts:comps.length,done:done.length,failed,remaining:todo.length-done.length-failed.length,saved,doneRefs:done.join(",")};
