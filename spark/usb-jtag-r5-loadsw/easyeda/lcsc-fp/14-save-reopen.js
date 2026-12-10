await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
const saved=await eda.pcb_Document.save();
const cur=await eda.dmt_SelectControl.getCurrentDocumentInfo();
const closed=await eda.dmt_EditorControl.closeDocument(cur.tabId);
await new Promise(r=>setTimeout(r,2000));
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
await new Promise(r=>setTimeout(r,6000));
return {saved,closed};
