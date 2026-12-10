// KiCad footprint ids of J2, J4, J5, U3 as they are in the untouched import (the "r5l baseline check" project).
await eda.dmt_Project.openProject("14b6926f1fd03fb509afd489c7f6e4781381b9fbaabec24370b9f737a7392695");
await new Promise(r=>setTimeout(r,4000));
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
await new Promise(r=>setTimeout(r,4000));
const out={};
for(const c of await eda.pcb_PrimitiveComponent.getAll()){const d=c.getState_Designator();if(["J2","J4","J5","U3"].includes(d))out[d]=c.getState_Footprint();}
await eda.dmt_Project.openProject("ea5788fe46a12a6cfb156243999b2d19bb6fa1fd3bb4908b84166c86fd4c1525");
return out;
