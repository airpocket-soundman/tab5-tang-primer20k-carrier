// Copper pour to other nets: 0.254 mm (KiCad master uses 0.25 mm). Then rebuild the four GND pours and save.
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
await new Promise(r=>setTimeout(r,2000));
const rules=await eda.pcb_Drc.getCurrentRuleConfiguration();
const table=rules.config.Spacing["Safe Spacing"].copperThickness1oz.tables["1"].content;
const before=table[7].slice();
table[7]=table[7].map(v=>Math.max(v,0.254));
const set=await eda.pcb_Drc.overwriteCurrentRuleConfiguration(rules.config);
const after=(await eda.pcb_Drc.getCurrentRuleConfiguration()).config.Spacing["Safe Spacing"].copperThickness1oz.tables["1"].content[7];
if(!set||after[0]!==0.254)return {set,before,after,stopped:true};
const pours=[];
for(const p of await eda.pcb_PrimitivePour.getAll()){await p.rebuildCopperRegion();pours.push([p.getState_Net(),p.getState_Layer()]);}
const saved=await eda.pcb_Document.save("52caa9452ee66dee");
return {set,before,after,pours,saved};
