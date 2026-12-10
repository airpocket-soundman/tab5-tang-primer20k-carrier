// J2, J4, J5, U3: the LCSC footprints name some pads differently from the schematic symbol, so on the SCHEMATIC side
// these four keep the KiCad footprint (PIN2PAD errors and lost nets on an update otherwise). The PCB keeps LCSC.
const WANT={J2:"b6a370204b09708a",J4:"aba8afa3fc1c660b",J5:"32cfff82c648e20e",U3:"ef635161a1783f83"};
const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
let tab=await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,3000));
const set={};
for(const c of await eda.sch_PrimitiveComponent.getAll()){
  const d=c.getState_Designator();
  if(!WANT[d])continue;
  const a=(await eda.sch_PrimitiveAttribute.getAll(c.getState_PrimitiveId())).find(x=>x.getState_Key()==="Footprint");
  const m=await eda.sch_PrimitiveAttribute.modify(a.getState_PrimitiveId(),{value:WANT[d]});
  set[d]=m&&m.getState_Value()===WANT[d];
}
await eda.sch_Document.save();
await eda.dmt_EditorControl.closeDocument(tab);
await new Promise(r=>setTimeout(r,2000));
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,5000));
const drc=await eda.sch_Drc.check(true,false,true);
const count={};for(const x of drc){const k=x.type+":"+x.rule;count[k]=(count[k]||0)+1;}
const names={};for(const c of await eda.sch_PrimitiveComponent.getAll()){const d=c.getState_Designator();if(WANT[d])names[d]=c.getState_Footprint().name||null;}
return {set,names,count};
