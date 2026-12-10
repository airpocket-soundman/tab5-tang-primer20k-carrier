const base="C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/";
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");await new Promise(r=>setTimeout(r,3000));
const m=eda.pcb_ManufactureData,out={};
const save=async(k,name,f)=>{if(!f){out[k]="none";return;}out[k]={name:f.name,size:f.size,saved:await eda.sys_FileSystem.saveFileToFileSystem(base+name,f,undefined,true)};};
await save("bom","r5l-easyeda-bom.csv",await m.getBomFile("r5l-easyeda-bom","csv"));
await save("pnp","r5l-easyeda-pnp.csv",await m.getPickAndPlaceFile("r5l-easyeda-pnp","csv"));
await save("gerber","r5l-easyeda-gerber.zip",await m.getGerberFile("r5l-easyeda-gerber"));
return out;
