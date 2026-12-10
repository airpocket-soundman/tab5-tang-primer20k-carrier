const W="C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/";
const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,3000));
const out={};
try{const f=await eda.sch_ManufactureData.getNetlistFile("r5l-sch-netlist");
  if(f){out.file={name:f.name,size:f.size};await eda.sys_FileSystem.saveFileToFileSystem(W+"sch-netlist.txt",f,undefined,true);}else out.file=null;}catch(e){out.fileErr=String(e.message||e);}
if(!out.file){try{const t=await eda.sch_Netlist.getNetlist();out.len=t&&t.length;if(t)await eda.sys_FileSystem.saveFileToFileSystem(W+"sch-netlist.txt",new Blob([t]),undefined,true);}catch(e){out.netErr=String(e.message||e);}}
return out;
