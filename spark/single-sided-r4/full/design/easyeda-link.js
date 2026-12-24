const p=await eda.dmt_Project.getCurrentProjectInfo();
if(p?.uuid!=="cd2e33d9ad2aaff07808921a54e53f67d559e04846e76e49926f46f87768092a")throw Error("Wrong project");
const board=await eda.dmt_Board.createBoard("cb17e151c49013cb","52caa9452ee66dee");
await eda.dmt_EditorControl.openDocument("d98f9d4af23681c2");
const source=await eda.sys_FileManager.getDocumentSource();
if(!source)throw Error("No schematic source");
return {board,saved:await eda.sys_FileSystem.saveFileToFileSystem("D:/github/airpocket-soundman/tab5-tang-primer20k-carrier/spark/single-sided-r4/full/design/easyeda/label-main-source.txt",new Blob([source],{type:"text/plain"}),undefined,true)};
