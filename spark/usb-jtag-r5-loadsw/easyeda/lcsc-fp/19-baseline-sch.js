const file=await eda.sys_FileSystem.readFileFromFileSystem("C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/r5l-base.epro2");
const paths=await eda.sys_FileSystem.getProjectsPaths();
const project=await eda.sys_FileManager.importProjectByProjectFile(file,"EasyEDA Pro",undefined,{operation:"New Project",newProjectOwnerTeamUuid:paths[0],newProjectName:"r5l-baseline-check-20261210",newProjectFriendlyName:"r5l baseline check"});
await eda.dmt_Project.openProject(project.uuid);
await new Promise(r=>setTimeout(r,5000));
const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,5000));
const drc=await eda.sch_Drc.check(true,false,true);
const comps=await eda.sch_PrimitiveComponent.getAll();
const empty=comps.filter(c=>{const d=c.getState_Designator();return d&&!d.startsWith("#")&&!(c.getState_Footprint?.()||{}).uuid;}).length;
const count={};for(const x of drc){const k=x.type+":"+x.rule;count[k]=(count[k]||0)+1;}
return {project:project.uuid,count,emptyFootprint:empty};
