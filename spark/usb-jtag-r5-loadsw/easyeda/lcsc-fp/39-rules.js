// Read only: the current design rules and the copper pours.
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
await new Promise(r=>setTimeout(r,2000));
const rules=await eda.pcb_Drc.getCurrentRuleConfiguration();
const pours=(await eda.pcb_PrimitivePour.getAll()).map(p=>({id:p.getState_PrimitiveId(),net:p.getState_Net(),layer:p.getState_Layer(),name:p.getState_PourName?.(),fill:p.getState_PourFillMethod?.(),preserve:p.getState_PreserveSilos?.(),width:p.getState_LineWidth?.()}));
return {rules,pours};
