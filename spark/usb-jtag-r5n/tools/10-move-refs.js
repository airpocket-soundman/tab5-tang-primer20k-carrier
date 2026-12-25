// Move the part references of refs.json (place_refs.py) on the top silkscreen. Position and rotation only; run again = no change.
let cp=await eda.dmt_Project.getCurrentProjectInfo();
if(!cp){await eda.dmt_Project.openProject("__PROJ__");await new Promise(r=>setTimeout(r,4000));cp=await eda.dmt_Project.getCurrentProjectInfo();}
if(!cp||cp.uuid!=="__PROJ__")throw Error("wrong project");
await eda.dmt_EditorControl.openDocument("__PCB__");await new Promise(r=>setTimeout(r,2500));
const O=JSON.parse(await (await eda.sys_FileSystem.readFileFromFileSystem("__WORK__refs.json")).text());
const mil=v=>v/0.0254,M=v=>+(v*0.0254).toFixed(3),out=[];
const cs=Object.fromEntries((await eda.pcb_PrimitiveComponent.getAll()).map(c=>[c.getState_PrimitiveId(),c.getState_Designator()]));
const box=async id=>{const b=await eda.pcb_Primitive.getPrimitivesBBox([id]);return [M(b.minX),M(-b.maxY),M(b.maxX),M(-b.minY)];};
for(const a of await eda.pcb_PrimitiveAttribute.getAll()){
 const ref=cs[a.getState_ParentPrimitiveId()],o=O[ref];if(!o||a.getState_Key()!=="Designator"||a.getState_Layer()!==3)continue;
 const id=a.getState_PrimitiveId(),want=o.box;
 await eda.pcb_PrimitiveAttribute.modify(id,{rotation:o.rot,fontSize:mil(o.size)});
 let b=await box(id);const s=(await eda.pcb_PrimitiveAttribute.get([id]))[0];
 await eda.pcb_PrimitiveAttribute.modify(id,{x:s.getState_X()+mil(want[0]-b[0]),y:s.getState_Y()-mil(want[1]-b[1])});
 b=await box(id);const e=(await eda.pcb_PrimitiveAttribute.get([id]))[0];
 out.push([ref,e.getState_Rotation(),M(e.getState_FontSize()),M(e.getState_LineWidth()),b,Math.max(...b.map((v,i)=>Math.abs(v-want[i])))<0.02,e.getState_ValueVisible()]);
}
return {out,saved:await eda.pcb_Document.save("__PCB__")};
