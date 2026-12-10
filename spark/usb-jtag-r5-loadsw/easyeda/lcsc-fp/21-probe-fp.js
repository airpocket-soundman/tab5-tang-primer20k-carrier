const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,3000));
const comps=await eda.sch_PrimitiveComponent.getAll();
const pick=d=>comps.find(c=>c.getState_Designator()===d);
const dump=async d=>{const c=pick(d);const id=c.getState_PrimitiveId();
 let attrs=[];try{const a=await eda.sch_PrimitiveAttribute.getAll(id);attrs=a.map(x=>[x.getState_Key(),x.getState_Value()]);}catch(e){attrs=String(e.message||e);}
 return {id,component:c.getState_Component?.(),symbol:c.getState_Symbol?.(),footprint:c.getState_Footprint?.(),name:c.getState_Name?.(),other:c.getState_OtherProperty?.(),attrs};};
const p=await eda.dmt_Project.getCurrentProjectInfo();
const out={project:p.uuid,C1:await dump("C1"),C2:await dump("C2"),R1:await dump("R1"),Q4:await dump("Q4")};
const fps={};for(const c of comps){const d=c.getState_Designator();if(!d||d.startsWith("#"))continue;const f=c.getState_Footprint?.()||{};if(f.uuid)fps[f.name]=f.uuid;}
out.linkedFootprints=fps;
return out;
