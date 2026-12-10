const comps=await eda.pcb_PrimitiveComponent.getAll();
const q=comps.filter(c=>c.getState_PrimitiveId()==="76cb33030b6b990c")[0];
if(!q)return {error:"new Q4 not found"};
const old=comps.find(c=>c.getState_Designator()==="Q4"&&c.getState_PrimitiveId()!=="76cb33030b6b990c");
const nets={"1":"CORE_PGOOD","2":"GND","3":"BUS_OE_MID"};
const log=[];
const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(q.getState_PrimitiveId());
for(const p of pins){const n=String(p.getState_PadNumber());let ok=null,err=null;
 try{const a=p.toAsync();a.setState_Net(nets[n]);await a.done();ok="async";}catch(e){err=String(e);}
 log.push({n,ok,err});}
const after=(await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(q.getState_PrimitiveId())).map(p=>[String(p.getState_PadNumber()),p.getState_Net()||""]);
const meta={designator:"Q4",uniqueId:old.getState_UniqueId(),supplier:"LCSC",supplierId:"C8545",addIntoBom:true};
let mod=null;
if(after.every(([n,v])=>v===nets[n])){
 const del=await eda.pcb_PrimitiveComponent.delete(old.getState_PrimitiveId());
 const m=await eda.pcb_PrimitiveComponent.modify(q.getState_PrimitiveId(),meta);
 mod={del,d:m?.getState_Designator(),uid:m?.getState_UniqueId?.(),sup:m?.getState_SupplierId?.()};
}
return {log,after,mod};
