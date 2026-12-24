const project=await eda.dmt_Project.getCurrentProjectInfo();
const doc=await eda.dmt_SelectControl.getCurrentDocumentInfo();
if(project?.uuid!=="071dd542453b9a2e7e087126f9c3e9165fb5d8799f6ce654ed701b6d6ee0fd25"||doc?.parentProjectUuid!==project.uuid)throw Error("Unexpected PCB context");
const details=await eda.pcb_Drc.check(true,false,true);
const saved=await eda.sys_FileSystem.saveFileToFileSystem("D:/github/airpocket-soundman/tab5-tang-primer20k-carrier/spark/main-power-r3/full/design/easyeda/akizuki-drc-details.json",new Blob([JSON.stringify(details,null,2)],{type:"application/json"}),undefined,true);
return {projectUuid:project.uuid,detailEntries:details.length,saved};
