const REF="Q4",LCSC="C8545";
const pads=async()=>{const comps=await eda.pcb_PrimitiveComponent.getAll();const c=comps.find(x=>x.getState_Designator()===REF);const id=c.getState_PrimitiveId();
 const ps=(await eda.pcb_PrimitivePad.getAll()).filter(p=>p.getState_ParentComponentPrimitiveId&&p.getState_ParentComponentPrimitiveId()===id);
 return {comp:[c.getState_X(),c.getState_Y(),c.getState_Rotation(),c.getState_Footprint?.()],pads:ps.map(p=>[p.getState_PadNumber(),p.getState_Net(),+p.getState_X().toFixed(2),+p.getState_Y().toFixed(2)])};};
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");await new Promise(r=>setTimeout(r,2000));
const before=await pads();
const dev=await eda.lib_Device.getByLcscIds(LCSC);
return {before,dev};
