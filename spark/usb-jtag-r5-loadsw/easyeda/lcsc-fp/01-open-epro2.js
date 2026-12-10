const file=await eda.sys_FileSystem.readFileFromFileSystem("C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/r5l-base.epro2");
if(!file)throw Error("epro2 not readable");
const paths=await eda.sys_FileSystem.getProjectsPaths();
const project=await eda.sys_FileManager.importProjectByProjectFile(file,"EasyEDA Pro",undefined,{operation:"New Project",newProjectOwnerTeamUuid:paths[0],newProjectName:"r5l-lcsc-fp-20261210",newProjectFriendlyName:"r5l LCSC footprints"});
if(!project)throw Error("Import returned no project; paths="+JSON.stringify(paths));
const opened=await eda.dmt_Project.openProject(project.uuid);
await new Promise(r=>setTimeout(r,4000));
return {paths,project,opened,pcbs:(await eda.dmt_Pcb.getAllPcbsInfo()).map(x=>[x.uuid,x.name]),pages:(await eda.dmt_Schematic.getAllSchematicPagesInfo()).map(x=>[x.uuid,x.name]),boards:(await eda.dmt_Board.getAllBoardsInfo()).map(b=>[b.name,b.schematic&&b.schematic.uuid,b.pcb&&b.pcb.uuid])};
