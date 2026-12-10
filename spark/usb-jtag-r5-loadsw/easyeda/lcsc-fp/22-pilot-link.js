await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
await new Promise(r=>setTimeout(r,3000));
const pcb=await eda.pcb_PrimitiveComponent.getAll();
const pf=pcb.find(c=>c.getState_Designator()==="C2").getState_Footprint();
const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,3000));
const comps=await eda.sch_PrimitiveComponent.getAll();
const c=comps.find(x=>x.getState_Designator()==="C2");
const id=c.getState_PrimitiveId();
const attrs=await eda.sch_PrimitiveAttribute.getAll(id);
const a=attrs.find(x=>x.getState_Key()==="Footprint");
let m,err;
try{m=await eda.sch_PrimitiveAttribute.modify(a.getState_PrimitiveId(),{value:pf.uuid});}catch(e){err=String(e.message||e);}
const again=(await eda.sch_PrimitiveComponent.getAll()).find(x=>x.getState_Designator()==="C2").getState_Footprint();
const drc=await eda.sch_Drc.check(true,false,true);
return {pf,attrId:a.getState_PrimitiveId(),modified:m&&m.getState_Value(),err,again,miss:drc.filter(x=>x.rule==="MISSFOOTPRINT").length};
