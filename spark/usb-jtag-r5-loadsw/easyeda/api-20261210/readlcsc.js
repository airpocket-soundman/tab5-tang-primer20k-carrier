const out={};
for(const [ns,kind,doc] of [[eda.sch_PrimitiveComponent,'sch',"30968987fbc1647d"],[eda.pcb_PrimitiveComponent,'pcb',"52caa9452ee66dee"]]){
 await eda.dmt_EditorControl.openDocument(doc);await new Promise(r=>setTimeout(r,3000));
 out[kind]={};for(const c of await ns.getAll()){const d=c.getState_Designator();if(d&&!d.startsWith('#'))out[kind][d]=[c.getState_Supplier(),c.getState_SupplierId()];}
 try{out[kind+'_saved']=kind==='sch'?await eda.sch_Document.save():await eda.pcb_Document.save();}catch(e){out[kind+'_saved']=String(e);}
}
return out;
