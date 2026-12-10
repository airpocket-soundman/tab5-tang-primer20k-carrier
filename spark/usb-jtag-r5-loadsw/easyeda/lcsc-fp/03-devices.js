const LCSC=["C8545","C15127","C20526","C22471982","C916313","C49257","C42459160","C15578","C293965","C470961","C485802","C702204","C7813"];
const out={};
for(const id of LCSC){try{const r=await eda.lib_Device.getByLcscIds(id);const d=Array.isArray(r)?r[0]:r;out[id]=d?{keys:Object.keys(d),name:d.name,uuid:d.uuid,libraryUuid:d.libraryUuid,footprint:d.footprint,footprintUuid:d.footprintUuid,footprintName:d.footprintName,symbolName:d.symbolName}:null;}catch(e){out[id]={error:String(e)};}}
await eda.sys_FileSystem.saveFileToFileSystem("C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/devices.json",new Blob([JSON.stringify(out)],{type:"application/json"}),undefined,true);
return out;
