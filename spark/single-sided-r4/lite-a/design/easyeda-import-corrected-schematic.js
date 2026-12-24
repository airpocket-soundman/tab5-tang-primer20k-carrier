const uuid="d886903bbe5e84fd8a1c016bbe997aa85e6a490d5cd1c7b4f55bf84628899fd6";
if(!await eda.dmt_Project.openProject(uuid))throw Error("Cannot open target project");
const file=await eda.sys_FileSystem.readFileFromFileSystem("D:/github/airpocket-soundman/tab5-tang-primer20k-carrier/spark/single-sided-r4/lite-a/design/import-compat/spark-label-power.kicad_sch");
if(!file)throw Error("No corrected schematic");
const result=await eda.sys_FileManager.importProjectByProjectFile(file,"KiCad",undefined,{operation:"Existing Project",existingProjectUuid:uuid});
return {result};
