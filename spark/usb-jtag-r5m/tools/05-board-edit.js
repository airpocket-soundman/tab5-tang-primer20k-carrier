// Apply ops.json (make_ops.py) to the board: tracks, vias, LED/resistor positions, SW4 pad nets, silkscreen. Run once.
const cp=await eda.dmt_Project.getCurrentProjectInfo();if(!cp||cp.uuid!=="__PROJ__")throw Error("wrong project");
await eda.dmt_EditorControl.openDocument("__PCB__");await new Promise(r=>setTimeout(r,2500));
const O=JSON.parse(await (await eda.sys_FileSystem.readFileFromFileSystem("__WORK__ops.json")).text());
const mil=v=>v/0.0254,near=(a,b,t)=>Math.abs(a-b)<(t||2),out={};
const strs=await eda.pcb_PrimitiveString.getAll();
if(strs.some(s=>/r5m/.test(s.getState_Text())))throw Error("already applied");
out.delLines=await eda.pcb_PrimitiveLine.delete(O.delete_lines);out.delVias=await eda.pcb_PrimitiveVia.delete(O.delete_vias);
const comps=Object.fromEntries((await eda.pcb_PrimitiveComponent.getAll()).map(c=>[c.getState_Designator(),c]));
out.moved=[];
for(const [ref,[x,y]] of Object.entries(O.moves)){const c=await eda.pcb_PrimitiveComponent.modify(comps[ref].getState_PrimitiveId(),{x:mil(x),y:mil(y)});out.moved.push([ref,c&&+(c.getState_X()*0.0254).toFixed(3),c&&+(c.getState_Y()*0.0254).toFixed(3)]);}
const swId=comps.SW4.getState_PrimitiveId();
for(const p of await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(swId)){const n=String(p.getState_PadNumber());if(n in O.padnets){const a=p.toAsync();a.setState_Net(O.padnets[n]);await a.done();}}
out.sw4=(await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(swId)).map(p=>[String(p.getState_PadNumber()),p.getState_Net()||""]);
let nl=0,nv=0;
for(const [net,l,x1,y1,x2,y2,w] of O.lines)if(await eda.pcb_PrimitiveLine.create(net,l,mil(x1),mil(y1),mil(x2),mil(y2),mil(w),false))nl++;
for(const [net,x,y,h,d] of O.vias)if(await eda.pcb_PrimitiveVia.create(net,mil(x),mil(y),mil(h),mil(d)))nv++;
out.newLines=[nl,O.lines.length];out.newVias=[nv,O.vias.length];
// LED polarity bars (cathode side), one per LED
const bars=(await eda.pcb_PrimitiveFill.getAll(3)).filter(f=>{const s=f.getState_ComplexPolygon().getSource();const a=s.flat();if(a[0]==="CIRCLE")return false;const cx=(a[0]+a[3])/2,cy=(a[1]+a[4])/2,X=cx*0.0254,Y=-cy*0.0254;return X>60&&X<71.5&&Y>13.5&&Y<17.2;});
out.oldBars=bars.length;if(bars.length!==4)throw Error("polarity bars: "+bars.length);
await eda.pcb_PrimitiveFill.delete(bars.map(f=>f.getState_PrimitiveId()));let bar=0;
for(const x of O.ledx){const a=mil(x-1.62),b=mil(x-1.42),c=mil(O.ledy-0.575),d=mil(O.ledy+0.575);const poly=eda.pcb_MathPolygon.createPolygon([a,c,"L",a,d,b,d,b,c,a,c]);if(await eda.pcb_PrimitiveFill.create(3,poly,""))bar++;}
out.newBars=bar;
// silkscreen texts
const drop=strs.filter(s=>s.getState_Layer()===3&&["SW4 MODE","POWER OFF!","PGM","OFF","RUN","LED0","LED1","LED2","LED3"].includes(s.getState_Text()));
out.dropped=drop.map(s=>s.getState_Text());await eda.pcb_PrimitiveString.delete(drop.map(s=>s.getState_PrimitiveId()));
const L=2,C=5,T=[["PGM",47.2,-8.6,2.5,0.3,L],["OFF",47.2,-11,2.5,0.3,L],["RUN",47.2,-13.4,2.5,0.3,L],["SW4 MODE",47.2,-6.45,1.1,0.15,L],["POWER OFF!",47.2,-15.75,1,0.15,L],...O.ledx.map((x,i)=>["LED"+i,x,O.laby,1,0.15,C])];
let ns=0;for(const [t,x,y,h,w,al] of T)if(await eda.pcb_PrimitiveString.create(3,mil(x),mil(y),t,"default",mil(h),mil(w),al,0,false,0,false,false))ns++;
out.newTexts=[ns,T.length];out.renamed=[];
for(const s of strs)if(/r5l/.test(s.getState_Text())){const n=s.getState_Text().replace("r5l","r5m");await eda.pcb_PrimitiveString.modify(s.getState_PrimitiveId(),{text:n});out.renamed.push(n);}
for(const a of await eda.pcb_PrimitiveAttribute.getAll())if(a.getState_ParentPrimitiveId()===swId&&a.getState_Key()==="Designator"){const m=await eda.pcb_PrimitiveAttribute.modify(a.getState_PrimitiveId(),{valueVisible:false});out.swRefHidden=m&&!m.getState_ValueVisible();}
for(const p of await eda.pcb_PrimitivePour.getAll())await p.rebuildCopperRegion();
out.saved=await eda.pcb_Document.save("__PCB__");
return out;
