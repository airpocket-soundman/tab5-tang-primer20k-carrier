// Import a copy of the r5m project file as a NEW project; the original r5m project is not opened.
const file=await eda.sys_FileSystem.readFileFromFileSystem("__WORK__r5n-start.epro2");
if(!file)throw Error("epro2 not readable");
const paths=await eda.sys_FileSystem.getProjectsPaths();
const project=await eda.sys_FileManager.importProjectByProjectFile(file,"EasyEDA Pro",undefined,{operation:"New Project",newProjectOwnerTeamUuid:paths[0],newProjectName:"r5n-carrier",newProjectFriendlyName:"r5n carrier"});
if(!project)throw Error("Import returned no project");
const opened=await eda.dmt_Project.openProject(project.uuid);
await new Promise(r=>setTimeout(r,4000));
return {project:project.uuid,opened,pcbs:(await eda.dmt_Pcb.getAllPcbsInfo()).map(x=>[x.uuid,x.name]),pages:(await eda.dmt_Schematic.getAllSchematicPagesInfo()).map(x=>[x.uuid,x.name]),boards:(await eda.dmt_Board.getAllBoardsInfo()).map(b=>[b.name,b.schematic&&b.schematic.uuid,b.pcb&&b.pcb.uuid])};
