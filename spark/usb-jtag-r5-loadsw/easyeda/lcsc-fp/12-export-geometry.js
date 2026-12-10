const M=v=>+(v*0.0254).toFixed(5);
const lines=(await eda.pcb_PrimitiveLine.getAll()).map(l=>[l.getState_PrimitiveId(),l.getState_Net()||"",l.getState_Layer(),M(l.getState_StartX()),M(l.getState_StartY()),M(l.getState_EndX()),M(l.getState_EndY()),M(l.getState_LineWidth())]);
const vias=(await eda.pcb_PrimitiveVia.getAll()).map(v=>[v.getState_PrimitiveId(),v.getState_Net()||"",M(v.getState_X()),M(v.getState_Y()),M(v.getState_Diameter()),M(v.getState_HoleDiameter())]);
const comps=await eda.pcb_PrimitiveComponent.getAll();
const pads=[];
for(const c of comps){const ref=c.getState_Designator();const ps=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId());
 for(const p of ps||[])pads.push([ref,String(p.getState_PadNumber()),p.getState_Net()||"",p.getState_Layer(),M(p.getState_X()),M(p.getState_Y()),p.getState_Rotation(),p.getState_Pad?.(),p.getState_Hole?.()||null,p.getState_PrimitiveId()]);}
await eda.sys_FileSystem.saveFileToFileSystem("C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/geometry.json",new Blob([JSON.stringify({lines,vias,pads})],{type:"application/json"}),undefined,true);
return {lines:lines.length,vias:vias.length,pads:pads.length,samplePad:pads.filter(p=>p[0]==="U1").slice(0,3)};
