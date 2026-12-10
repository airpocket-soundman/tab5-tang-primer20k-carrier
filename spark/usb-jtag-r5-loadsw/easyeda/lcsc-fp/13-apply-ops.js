await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
const ops=JSON.parse(await (await eda.sys_FileSystem.readFileFromFileSystem("C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/ops.json")).text());
const mil=v=>v/0.0254;
const before={lines:(await eda.pcb_PrimitiveLine.getAll()).length,vias:(await eda.pcb_PrimitiveVia.getAll()).length};
const dl=await eda.pcb_PrimitiveLine.delete(ops.delete_lines);
const dv=ops.delete_vias.length?await eda.pcb_PrimitiveVia.delete(ops.delete_vias):true;
let made=0,vm=0;
for(const [net,layer,x1,y1,x2,y2,w] of ops.lines){if(await eda.pcb_PrimitiveLine.create(net,layer,mil(x1),mil(y1),mil(x2),mil(y2),mil(w),false))made++;}
for(const [net,x,y,hole,dia] of ops.vias){if(await eda.pcb_PrimitiveVia.create(net,mil(x),mil(y),mil(hole),mil(dia)))vm++;}
for(const p of await eda.pcb_PrimitivePour.getAll()){await p.rebuildCopperRegion();}
await new Promise(r=>setTimeout(r,3000));
const after={lines:(await eda.pcb_PrimitiveLine.getAll()).length,vias:(await eda.pcb_PrimitiveVia.getAll()).length};
return {before,dl,dv,made,want:ops.lines.length,vm,after};
