const p=await eda.dmt_Project.getCurrentProjectInfo();
if(p?.uuid!=="d886903bbe5e84fd8a1c016bbe997aa85e6a490d5cd1c7b4f55bf84628899fd6")throw Error("Wrong project");
const board=await eda.dmt_Board.createBoard("60d8d73e2a1c21a3","52caa9452ee66dee");
await eda.dmt_EditorControl.openDocument("14b9dcae251ad721");
const source=await eda.sys_FileManager.getDocumentSource();
if(!source)throw Error("No schematic source");
return {board,saved:await eda.sys_FileSystem.saveFileToFileSystem("D:/github/airpocket-soundman/tab5-tang-primer20k-carrier/spark/single-sided-r4/lite-a/design/easyeda/label-main-source.txt",new Blob([source],{type:"text/plain"}),undefined,true)};
