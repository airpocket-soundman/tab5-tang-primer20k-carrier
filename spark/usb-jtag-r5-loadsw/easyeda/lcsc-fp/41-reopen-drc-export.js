// Save, close and reopen the PCB (stale DRC otherwise), then DRC and export the manufacturing files.
const base="C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/";
const id="52caa9452ee66dee",wait=ms=>new Promise(r=>setTimeout(r,ms));
await eda.dmt_EditorControl.openDocument(id);await wait(2000);
await eda.pcb_Document.save(id);
const cur=await eda.dmt_SelectControl.getCurrentDocumentInfo();
const closed=await eda.dmt_EditorControl.closeDocument(cur.tabId);await wait(2000);
await eda.dmt_EditorControl.openDocument(id);await wait(6000);
const drc=await eda.pcb_Drc.check(true,false,true);
const m=eda.pcb_ManufactureData,out={closed,drc};
const save=async(k,name,f)=>{if(!f){out[k]="none";return;}out[k]={size:f.size,saved:await eda.sys_FileSystem.saveFileToFileSystem(base+name,f,undefined,true)};};
await save("gerber","r5l-easyeda-gerber.zip",await m.getGerberFile("r5l-easyeda-gerber"));
await save("bom","r5l-easyeda-bom.csv",await m.getBomFile("r5l-easyeda-bom","csv"));
await save("pnp","r5l-easyeda-pnp.csv",await m.getPickAndPlaceFile("r5l-easyeda-pnp","csv"));
return out;
