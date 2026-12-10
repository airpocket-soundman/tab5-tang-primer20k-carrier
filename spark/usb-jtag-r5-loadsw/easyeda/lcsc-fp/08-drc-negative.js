const q=(await eda.pcb_PrimitiveComponent.getAll()).find(c=>c.getState_Designator()==="Q4");
const id=q.getState_PrimitiveId(),x=q.getState_X(),y=q.getState_Y();
await eda.pcb_PrimitiveComponent.modify(id,{x:x+60});
await new Promise(r=>setTimeout(r,2000));
let drc;
try{drc=await eda.pcb_Drc.check(true,false,true);}finally{await eda.pcb_PrimitiveComponent.modify(id,{x:x,y:y});}
const summary={};const walk=n=>{if(Array.isArray(n))n.forEach(walk);else if(n&&typeof n==="object"){if(n.errorType){const k=n.errorType+" | "+(n.errorObjType||"");summary[k]=(summary[k]||0)+1;}Object.values(n).forEach(v=>typeof v==="object"&&walk(v));}};
walk(drc);
const back=(await eda.pcb_PrimitiveComponent.getAll()).find(c=>c.getState_Designator()==="Q4");
return {summary,restored:[back.getState_X(),back.getState_Y()],expected:[x,y]};
