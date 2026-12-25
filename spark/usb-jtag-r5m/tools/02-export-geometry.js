// Export the board data (mm, EasyEDA axes: y is negative downwards) for the checks. Stops if another project is open.
const cp=await eda.dmt_Project.getCurrentProjectInfo();if(!cp||cp.uuid!=="__PROJ__")throw Error("wrong project");
await eda.dmt_EditorControl.openDocument("__PCB__");await new Promise(r=>setTimeout(r,2000));
const M=v=>+(v*0.0254).toFixed(5);
const lines=(await eda.pcb_PrimitiveLine.getAll()).map(l=>[l.getState_PrimitiveId(),l.getState_Net()||"",l.getState_Layer(),M(l.getState_StartX()),M(l.getState_StartY()),M(l.getState_EndX()),M(l.getState_EndY()),M(l.getState_LineWidth())]);
const vias=(await eda.pcb_PrimitiveVia.getAll()).map(v=>[v.getState_PrimitiveId(),v.getState_Net()||"",M(v.getState_X()),M(v.getState_Y()),M(v.getState_Diameter()),M(v.getState_HoleDiameter())]);
const pads=[],comps=[];
for(const c of await eda.pcb_PrimitiveComponent.getAll()){const ref=c.getState_Designator();comps.push([ref,M(c.getState_X()),M(c.getState_Y()),c.getState_Rotation(),c.getState_Layer(),c.getState_PrimitiveId()]);
 for(const p of await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId())||[])pads.push([ref,String(p.getState_PadNumber()),p.getState_Net()||"",p.getState_Layer(),M(p.getState_X()),M(p.getState_Y()),p.getState_Rotation(),p.getState_Pad?.(),p.getState_Hole?.()||null,p.getState_PrimitiveId()]);}
const strings=(await eda.pcb_PrimitiveString.getAll()).map(s=>[s.getState_PrimitiveId(),s.getState_Layer(),M(s.getState_X()),M(s.getState_Y()),s.getState_Text(),M(s.getState_FontSize()),M(s.getState_LineWidth()),s.getState_Rotation(),s.getState_AlignMode(),s.getState_Mirror()]);
const attrs=[];
try{for(const a of await eda.pcb_PrimitiveAttribute.getAll())attrs.push([a.getState_PrimitiveId(),a.getState_ParentPrimitiveId(),a.getState_Layer(),M(a.getState_X()),M(a.getState_Y()),a.getState_Key(),a.getState_Value(),a.getState_ValueVisible(),M(a.getState_FontSize()),a.getState_Rotation(),a.getState_AlignMode()]);}catch(e){attrs.push(String(e));}
const fills=(await eda.pcb_PrimitiveFill.getAll()).map(f=>[f.getState_PrimitiveId(),f.getState_Layer(),f.getState_ComplexPolygon().getSource()]);
const file=typeof OUTNAME==="string"?OUTNAME:"geometry.json";
await eda.sys_FileSystem.saveFileToFileSystem("__WORK__"+file,new Blob([JSON.stringify({lines,vias,pads,comps,strings,attrs,fills})],{type:"application/json"}),undefined,true);
return {file,lines:lines.length,vias:vias.length,pads:pads.length,comps:comps.length,strings:strings.length,attrs:attrs.length,fills:fills.length};
