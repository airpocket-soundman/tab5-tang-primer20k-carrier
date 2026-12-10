// Replace the imported KiCad power symbols (whose library part still carries the name power_xxx) with EasyEDA's own
// net flags at the same place. The schematic page must already be open. A few seconds of work per call (bridge
// timeout 30 s); rerun until "remaining" is 0. Do not start a second run while one is still going.
const t0=Date.now();
const old=(await eda.sch_PrimitiveComponent.getAll()).filter(c=>c.getState_ComponentType?.()==="netflag"&&/^power_/.test((c.getState_Component?.()||{}).name||""));
let done=0,failed=0;
for(const f of old){
  if(Date.now()-t0>8000)break;
  const net=f.getState_Net(),kind=net==="GND"?"Ground":"Power";
  const made=await eda.sch_PrimitiveComponent.createNetFlag(kind,net,f.getState_X(),f.getState_Y(),f.getState_Rotation(),f.getState_Mirror());
  if(made&&await eda.sch_PrimitiveComponent.delete(f.getState_PrimitiveId()))done++;else failed++;
}
const left=old.length-done-failed;
const saved=left===0?await eda.sch_Document.save():null;
return {old:old.length,done,failed,remaining:left,saved};
