// Import the corrected copy (00-fix-symbol.py) of the ordered r5l project as a NEW project; the original is not opened.
const file=await eda.sys_FileSystem.readFileFromFileSystem("__WORK__r5m-start.epro2");
if(!file)throw Error("epro2 not readable");
const paths=await eda.sys_FileSystem.getProjectsPaths();
const project=await eda.sys_FileManager.importProjectByProjectFile(file,"EasyEDA Pro",undefined,{operation:"New Project",newProjectOwnerTeamUuid:paths[0],newProjectName:"r5m-carrier",newProjectFriendlyName:"r5m carrier"});
if(!project)throw Error("Import returned no project");
const opened=await eda.dmt_Project.openProject(project.uuid);
await new Promise(r=>setTimeout(r,4000));
return {project:project.uuid,opened,pcbs:(await eda.dmt_Pcb.getAllPcbsInfo()).map(x=>[x.uuid,x.name]),pages:(await eda.dmt_Schematic.getAllSchematicPagesInfo()).map(x=>[x.uuid,x.name]),boards:(await eda.dmt_Board.getAllBoardsInfo()).map(b=>[b.name,b.schematic&&b.schematic.uuid,b.pcb&&b.pcb.uuid])};
