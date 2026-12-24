const p=await eda.dmt_Project.getCurrentProjectInfo();
if(p?.uuid!=="071dd542453b9a2e7e087126f9c3e9165fb5d8799f6ce654ed701b6d6ee0fd25")throw Error("Wrong project");
await eda.dmt_EditorControl.openDocument("860394c9e02d01b6");
const file=await eda.sch_ManufactureData.getNetlistFile("spark-migration-netlist","EasyEDA");
if(!file)throw Error("No netlist file");
return {name:file.name,saved:await eda.sys_FileSystem.saveFileToFileSystem("D:/github/airpocket-soundman/tab5-tang-primer20k-carrier/spark/main-power-r3/full/design/easyeda/schematic-netlist.txt",file,undefined,true)};
