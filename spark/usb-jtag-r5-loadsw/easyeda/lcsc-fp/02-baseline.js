const REFS=["J4","J5","JP1","JP3","Q1","Q2","Q3","Q4","Q5","Q7","Q8","Q11","Q12","Q13","Q14","Q15","U1","U3","U4","U5","U6","U7","U8","U9","U10","U19"];
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
await new Promise(r=>setTimeout(r,5000));
const comps=await eda.pcb_PrimitiveComponent.getAll();
const parts={};
for(const c of comps){const d=c.getState_Designator();if(!REFS.includes(d))continue;const id=c.getState_PrimitiveId();
 const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id);
 parts[d]={id,x:c.getState_X(),y:c.getState_Y(),rot:c.getState_Rotation(),fp:c.getState_Footprint?.(),pins:(pins||[]).map(p=>[String(p.getState_PadNumber()),p.getState_Net()||"",+p.getState_X().toFixed(2),+p.getState_Y().toFixed(2)])};}
const lines=await eda.pcb_PrimitiveLine.getAll();
const vias=await eda.pcb_PrimitiveVia.getAll();
const nets=await eda.pcb_Net.getAllNetsName();
const rules=await eda.pcb_Drc.getCurrentRuleConfiguration();
const spacing=rules?.config?.Spacing?.["Safe Spacing"]?.copperThickness1oz?.tables?.["1"]?.content?.[0]?.[0];
const drc=await eda.pcb_Drc.check(true,false,true);
const out={components:comps.length,lines:lines.length,vias:vias.length,nets:nets.length,trackSpacing:spacing,drc,parts};
await eda.sys_FileSystem.saveFileToFileSystem("C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/baseline.json",new Blob([JSON.stringify(out)],{type:"application/json"}),undefined,true);
return {components:comps.length,lines:lines.length,vias:vias.length,nets:nets.length,trackSpacing:spacing,drc:JSON.stringify(drc).slice(0,900),got:Object.keys(parts).length,Q4:parts.Q4};
