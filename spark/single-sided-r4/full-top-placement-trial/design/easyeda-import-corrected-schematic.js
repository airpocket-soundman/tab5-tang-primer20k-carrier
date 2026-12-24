const uuid="071dd542453b9a2e7e087126f9c3e9165fb5d8799f6ce654ed701b6d6ee0fd25";
if(!await eda.dmt_Project.openProject(uuid))throw Error("Cannot open target project");
const file=await eda.sys_FileSystem.readFileFromFileSystem("D:/github/airpocket-soundman/tab5-tang-primer20k-carrier/spark/main-power-r3/full/design/import-compat/spark-label-power.kicad_sch");
if(!file)throw Error("No corrected schematic");
const result=await eda.sys_FileManager.importProjectByProjectFile(file,"KiCad",undefined,{operation:"Existing Project",existingProjectUuid:uuid});
return {result};
