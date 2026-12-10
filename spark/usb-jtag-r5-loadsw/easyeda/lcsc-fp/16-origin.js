await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
const before=await eda.pcb_Document.getCanvasOrigin();
const ok=await eda.pcb_Document.setCanvasOrigin(2/0.0254,-79/0.0254);
const after=await eda.pcb_Document.getCanvasOrigin();
const saved=await eda.pcb_Document.save();
return {before,ok,after,saved};
