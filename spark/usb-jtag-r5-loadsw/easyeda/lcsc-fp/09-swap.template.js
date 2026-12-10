const REFS=__REFS__,APPLY=__APPLY__;
const W="C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/";
const read=async n=>JSON.parse(await (await eda.sys_FileSystem.readFileFromFileSystem(W+n)).text());
const T=await read("targets.json");const D=await read("devices.json");
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
await new Promise(r=>setTimeout(r,2000));
const out={};
for(const ref of REFS){
 const t=T[ref],d=D[t.lcsc];
 const old=(await eda.pcb_PrimitiveComponent.getAll()).find(c=>c.getState_Designator()===ref);
 if(!old){out[ref]={error:"old not found"};continue;}
 const oldPins=(await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(old.getState_PrimitiveId())).map(p=>({n:String(p.getState_PadNumber()),net:p.getState_Net()||"",x:p.getState_X(),y:p.getState_Y(),used:false}));
 const made=await eda.pcb_PrimitiveComponent.create({libraryUuid:d.libraryUuid,uuid:d.uuid},old.getState_Layer(),t.x,t.y,t.rot,false);
 if(!made){out[ref]={error:"create failed"};continue;}
 const id=made.getState_PrimitiveId();
 const pins=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id);
 const plan=[],problems=[];let maxDist=0;
 for(const p of pins){const n=String(p.getState_PadNumber()),x=p.getState_X(),y=p.getState_Y();
  const dist=o=>Math.hypot(o.x-x,o.y-y);
  let c=oldPins.filter(o=>o.n===n).sort((a,b)=>dist(a)-dist(b))[0],how="number";
  if(!c||dist(c)>30){const near=[...oldPins].sort((a,b)=>dist(a)-dist(b))[0];
   if(near&&dist(near)<=30){c=near;how="position";problems.push(["by-position",n,"->old "+near.n,near.net,+dist(near).toFixed(1)]);}
   else{problems.push(["no-match",n,c?+dist(c).toFixed(1):null]);c=null;}}
  if(c){c.used=true;for(const o of oldPins)if(o.net===c.net&&dist(o)<=8)o.used=true;maxDist=Math.max(maxDist,dist(c));plan.push({p,net:c.net,n,how});}}
 const lost=oldPins.filter(o=>!o.used&&o.net).map(o=>[o.n,o.net]);
 /* Pads that only differ in name, reviewed after the dry run: J4 mounting pads MP=205/206 (GND), J5 shield SH=20 (GND),
    U3 tab 2=4 (+3V3 = output of the TLV1117). Any other position-only match blocks the swap. */
 /* J2 (USB-C): the LCSC footprint merges the stacked pads (A1B12 etc.) and numbers the four shell slots 1-4. */
 const ALLOW={J2:{A1B12:"GND",B1A12:"GND",B4A9:"VBUS_PD",A4B9:"VBUS_PD","1":"GND","2":"GND","3":"GND","4":"GND"},J4:{"205":"GND","206":"GND"},J5:{"20":"GND"},U3:{"4":"+3V3"}};
 const unreviewed=problems.filter(q=>q[0]==="by-position"&&!((ALLOW[ref]||{})[q[1]]===q[3]));
 const hard=problems.filter(q=>q[0]==="no-match"&&oldPins.some(o=>o.n===q[1]&&o.net)).length>0||lost.length>0||unreviewed.length>0;
 const r={newPads:pins.length,oldPads:oldPins.length,maxDistMil:+maxDist.toFixed(1),problems:problems.slice(0,8),problemCount:problems.length,lost:lost.slice(0,8),lostCount:lost.length};
 if(!APPLY||hard){await eda.pcb_PrimitiveComponent.delete(id);r.applied=false;out[ref]=r;continue;}
 let setFail=0;
 for(const q of plan){if(!q.net)continue;try{const a=q.p.toAsync();a.setState_Net(q.net);await a.done();}catch(e){setFail++;}}
 const check=await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id);
 const wrong=check.filter(p=>{const q=plan.find(z=>z.p.getState_PrimitiveId()===p.getState_PrimitiveId());return q&&q.net&&p.getState_Net()!==q.net;}).length;
 if(setFail||wrong){await eda.pcb_PrimitiveComponent.delete(id);r.applied=false;r.setFail=setFail;r.wrong=wrong;out[ref]=r;continue;}
 const meta={designator:ref,uniqueId:old.getState_UniqueId(),supplier:"LCSC",supplierId:t.lcsc,addIntoBom:true};
 await eda.pcb_PrimitiveComponent.delete(old.getState_PrimitiveId());
 await eda.pcb_PrimitiveComponent.modify(id,meta);
 r.applied=true;out[ref]=r;
}
return out;
