const ok=await eda.dmt_Project.openProject("ea5788fe46a12a6cfb156243999b2d19bb6fa1fd3bb4908b84166c86fd4c1525");
await new Promise(r=>setTimeout(r,3000));
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
const p=await eda.dmt_Project.getCurrentProjectInfo();
return {ok,name:p&&p.friendlyName};
