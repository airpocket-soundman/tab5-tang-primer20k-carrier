const p=await eda.dmt_Project.getCurrentProjectInfo();
if(p?.uuid!=="071dd542453b9a2e7e087126f9c3e9165fb5d8799f6ce654ed701b6d6ee0fd25")throw Error("Wrong project");
const board=await eda.dmt_Board.createBoard("db4cb4c5af5310d7","52caa9452ee66dee");
await eda.dmt_EditorControl.openDocument("860394c9e02d01b6");
const source=await eda.sys_FileManager.getDocumentSource();
if(!source)throw Error("No schematic source");
return {board,saved:await eda.sys_FileSystem.saveFileToFileSystem("D:/github/airpocket-soundman/tab5-tang-primer20k-carrier/spark/main-power-r3/full/design/easyeda/label-main-source.txt",new Blob([source],{type:"text/plain"}),undefined,true)};
