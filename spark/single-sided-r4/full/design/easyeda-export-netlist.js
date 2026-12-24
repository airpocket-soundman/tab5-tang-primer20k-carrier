const p=await eda.dmt_Project.getCurrentProjectInfo();
if(p?.uuid!=="cd2e33d9ad2aaff07808921a54e53f67d559e04846e76e49926f46f87768092a")throw Error("Wrong project");
await eda.dmt_EditorControl.openDocument("d98f9d4af23681c2");
const file=await eda.sch_ManufactureData.getNetlistFile("spark-migration-netlist","EasyEDA");
if(!file)throw Error("No netlist file");
return {name:file.name,saved:await eda.sys_FileSystem.saveFileToFileSystem("D:/github/airpocket-soundman/tab5-tang-primer20k-carrier/spark/single-sided-r4/full/design/easyeda/schematic-netlist.txt",file,undefined,true)};
