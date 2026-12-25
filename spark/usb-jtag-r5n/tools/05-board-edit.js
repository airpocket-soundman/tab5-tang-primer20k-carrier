// Apply ops.json (make_ops.py) to the board: J3 +0.5 mm, J2 -2.0 mm, tracks, one via, texts. Run once.
const cp=await eda.dmt_Project.getCurrentProjectInfo();if(!cp||cp.uuid!=="__PROJ__")throw Error("wrong project");
await eda.dmt_EditorControl.openDocument("__PCB__");await new Promise(r=>setTimeout(r,2500));
const O=JSON.parse(await (await eda.sys_FileSystem.readFileFromFileSystem("__WORK__ops.json")).text());
const mil=v=>v/0.0254,out={};
const strs=await eda.pcb_PrimitiveString.getAll();
if(strs.some(s=>/r5n/.test(s.getState_Text())))throw Error("already applied");
out.delLines=await eda.pcb_PrimitiveLine.delete(O.delete_lines);out.delVias=await eda.pcb_PrimitiveVia.delete(O.delete_vias);
const comps=Object.fromEntries((await eda.pcb_PrimitiveComponent.getAll()).map(c=>[c.getState_Designator(),c]));
out.moved=[];
for(const [ref,dx] of Object.entries(O.dx)){const c0=comps[ref],x=c0.getState_X(),y=c0.getState_Y();const c=await eda.pcb_PrimitiveComponent.modify(c0.getState_PrimitiveId(),{x:x+mil(dx),y});out.moved.push([ref,+(x*0.0254).toFixed(4),c&&+(c.getState_X()*0.0254).toFixed(4),c&&+(c.getState_Y()*0.0254).toFixed(4),c&&c.getState_Rotation(),c&&c.getState_Layer()]);}
let nl=0,nv=0;
for(const [net,l,x1,y1,x2,y2,w] of O.lines)if(await eda.pcb_PrimitiveLine.create(net,l,mil(x1),mil(y1),mil(x2),mil(y2),mil(w),false))nl++;
for(const [net,x,y,h,d] of O.vias)if(await eda.pcb_PrimitiveVia.create(net,mil(x),mil(y),mil(h),mil(d)))nv++;
out.newLines=[nl,O.lines.length];out.newVias=[nv,O.vias.length];
// the marks that belong to J3 (bottom silkscreen) follow it
out.texts=[];
for(const s of strs)if(s.getState_Layer()===4&&["1","30","J3 TAB5 M5-BUS"].includes(s.getState_Text())){const n=await eda.pcb_PrimitiveString.modify(s.getState_PrimitiveId(),{x:s.getState_X()+mil(O.dx.J3)});out.texts.push([s.getState_Text(),n&&+(n.getState_X()*0.0254).toFixed(3)]);}
out.renamed=[];
for(const s of strs)if(/r5m/.test(s.getState_Text())){const n=s.getState_Text().replace("r5m","r5n");await eda.pcb_PrimitiveString.modify(s.getState_PrimitiveId(),{text:n});out.renamed.push(n);}
for(const p of await eda.pcb_PrimitivePour.getAll())await p.rebuildCopperRegion();
out.saved=await eda.pcb_Document.save("__PCB__");
return out;
