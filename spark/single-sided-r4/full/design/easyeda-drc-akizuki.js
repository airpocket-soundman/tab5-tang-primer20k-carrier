const project=await eda.dmt_Project.getCurrentProjectInfo();
const doc=await eda.dmt_SelectControl.getCurrentDocumentInfo();
if(project?.uuid!=="cd2e33d9ad2aaff07808921a54e53f67d559e04846e76e49926f46f87768092a"||doc?.parentProjectUuid!==project.uuid)throw Error("Unexpected PCB context");
const details=await eda.pcb_Drc.check(true,false,true);
const saved=await eda.sys_FileSystem.saveFileToFileSystem("D:/github/airpocket-soundman/tab5-tang-primer20k-carrier/spark/single-sided-r4/full/design/easyeda/akizuki-drc-details.json",new Blob([JSON.stringify(details,null,2)],{type:"application/json"}),undefined,true);
return {projectUuid:project.uuid,detailEntries:details.length,saved};
