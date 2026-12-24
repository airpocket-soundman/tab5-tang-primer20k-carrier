const p=await eda.dmt_Project.getCurrentProjectInfo();
if(p?.uuid!=="d886903bbe5e84fd8a1c016bbe997aa85e6a490d5cd1c7b4f55bf84628899fd6")throw Error("Wrong project");
await eda.dmt_EditorControl.openDocument("14b9dcae251ad721");
const file=await eda.sch_ManufactureData.getNetlistFile("spark-migration-netlist","EasyEDA");
if(!file)throw Error("No netlist file");
return {name:file.name,saved:await eda.sys_FileSystem.saveFileToFileSystem("D:/github/airpocket-soundman/tab5-tang-primer20k-carrier/spark/single-sided-r4/lite-a/design/easyeda/schematic-netlist.txt",file,undefined,true)};
