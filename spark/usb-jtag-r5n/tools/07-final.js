// Name the documents r5n, close and reopen both, run both DRCs, write the project file and the counts.
const cp=await eda.dmt_Project.getCurrentProjectInfo();if(!cp||cp.uuid!=="__PROJ__")throw Error("wrong project");
const wait=ms=>new Promise(r=>setTimeout(r,ms)),N="tab5-fpga-carrier-r5n";
const b=(await eda.dmt_Board.getAllBoardsInfo())[0];
const named=[await eda.dmt_Pcb.modifyPcbName("__PCB__",N),await eda.dmt_Schematic.modifySchematicPageName("__PAGE__",N),b.name===N||await eda.dmt_Board.modifyBoardName(b.name,N)];
let tab=await eda.dmt_EditorControl.openDocument("__PAGE__");await wait(2000);await eda.sch_Document.save();await eda.dmt_EditorControl.closeDocument(tab);await wait(2000);
await eda.dmt_EditorControl.openDocument("__PAGE__");await wait(5000);
const s=await eda.sch_Drc.check(true,false,true);const by={};for(const x of s){const k=(x.level||x.type||"?")+":"+x.rule;by[k]=(by[k]||0)+1;}
await eda.dmt_EditorControl.openDocument("__PCB__");await wait(4000);
const p=await eda.pcb_Drc.check(true,false,true);
const o={editorVersion:await eda.sys_Environment.getEditorCurrentVersion(),components:(await eda.pcb_PrimitiveComponent.getAll()).length,lines:(await eda.pcb_PrimitiveLine.getAll()).length,vias:(await eda.pcb_PrimitiveVia.getAll()).length,nets:(await eda.pcb_Net.getAllNetsName()).length,pcbDrcEntries:p.length,schDrcEntries:s.length,schDrcByRule:by,schDrcRaw:s.slice(0,3)};
await eda.pcb_Document.save("__PCB__");
const f=await eda.sys_FileManager.getProjectFile("tab5-fpga-carrier-r5n",undefined,"epro2");
o.saved=await eda.sys_FileSystem.saveFileToFileSystem("__WORK__tab5-fpga-carrier-r5n.epro2",f,undefined,true);
return {named,...o};
