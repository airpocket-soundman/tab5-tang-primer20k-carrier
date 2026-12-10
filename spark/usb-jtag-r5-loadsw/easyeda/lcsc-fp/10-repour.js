await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
const pours=await eda.pcb_PrimitivePour.getAll();
const log=[];
for(const p of pours){try{await p.rebuildCopperRegion();log.push([p.getState_Net(),p.getState_Layer(),"ok"]);}catch(e){log.push([p.getState_Net(),String(e)]);}}
await new Promise(r=>setTimeout(r,4000));
return log;
