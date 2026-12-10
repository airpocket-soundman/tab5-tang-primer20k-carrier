const base="D:/GitHub/r5l-regen/spark/usb-jtag-r5-loadsw/easyeda/order-easyeda/";
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");await new Promise(r=>setTimeout(r,3000));
const m=eda.pcb_ManufactureData,out={};
const save=async(k,f)=>{if(!f){out[k]='none';return;}out[k]={name:f.name,size:f.size,saved:await eda.sys_FileSystem.saveFileToFileSystem(base+f.name,f,undefined,true)};};
await save('gerber',await m.getGerberFile('r5l-easyeda-gerber'));
await save('bom',await m.getBomFile('r5l-easyeda-bom','csv'));
await save('pnp',await m.getPickAndPlaceFile('r5l-easyeda-pnp','csv'));
return out;
