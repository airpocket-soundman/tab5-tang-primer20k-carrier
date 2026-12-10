const t=await eda.pcb_PrimitiveString.getAll();
const r28=(await eda.pcb_PrimitiveComponent.getAll()).filter(c=>c.getState_Designator()==="R28").map(c=>[c.getState_X(),c.getState_Y(),c.getState_Rotation()]);
return {plus:t.filter(s=>s.getState_Text()==="+").map(s=>[s.getState_X(),s.getState_Y(),s.getState_Layer()]),r28};
