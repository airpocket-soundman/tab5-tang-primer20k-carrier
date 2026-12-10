const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,3000));
const drc=await eda.sch_Drc.check(true,false,true);
const comps=await eda.sch_PrimitiveComponent.getAll();
const wires=await eda.sch_PrimitiveWire.getAll();
const desc=async id=>{
  const c=comps.find(x=>x.getState_PrimitiveId()===id);
  if(c)return {kind:"component",d:c.getState_Designator(),type:c.getState_ComponentType?.(),name:c.getState_Name?.(),net:c.getState_Net?.(),x:c.getState_X(),y:c.getState_Y()};
  const w=wires.find(x=>x.getState_PrimitiveId()===id);
  if(w)return {kind:"wire",net:w.getState_Net(),line:w.getState_Line()};
  return {kind:"other",id};
};
const out=[];
for(const x of drc){
  const prims=[];
  for(const p of (x.primitives||[]).slice(0,6))prims.push(Object.assign({name:p.name},await desc(p.primitiveId)));
  const rest=Object.assign({},x);delete rest.primitives;
  out.push(Object.assign(rest,{n:(x.primitives||[]).length,prims}));
}
return out;
