// Bottom silkscreen texts: EasyEDA already mirrors the bottom layer when it plots, so the strings made with mirror=true
// (43-add-info-texts.js of r5l) came out as mirror writing. Set mirror=false on every bottom string and turn the J3 label by 180 degrees.
let cp=await eda.dmt_Project.getCurrentProjectInfo();
if(!cp){await eda.dmt_Project.openProject("__PROJ__");await new Promise(r=>setTimeout(r,4000));cp=await eda.dmt_Project.getCurrentProjectInfo();}
if(!cp||cp.uuid!=="__PROJ__")throw Error("wrong project");
await eda.dmt_EditorControl.openDocument("__PCB__");await new Promise(r=>setTimeout(r,2500));
const st=s=>[s.getState_Text(),+(s.getState_X()*0.0254).toFixed(3),+(s.getState_Y()*0.0254).toFixed(3),s.getState_Rotation(),s.getState_AlignMode(),s.getState_Mirror()];
const b=(await eda.pcb_PrimitiveString.getAll()).filter(s=>s.getState_Layer()===4),out={before:b.map(st),done:[]};
// Without the double mirroring the vertical J3 label would read bottom-up; the KiCad master reads top-down (seen from below).
for(const s of b){const rotation=s.getState_Text()==="J3 TAB5 M5-BUS"?270:s.getState_Rotation();if(s.getState_Mirror()||rotation!==s.getState_Rotation())out.done.push([s.getState_Text(),!!(await eda.pcb_PrimitiveString.modify(s.getState_PrimitiveId(),{mirror:false,rotation}))]);}
out.after=(await eda.pcb_PrimitiveString.getAll()).filter(s=>s.getState_Layer()===4).map(st);
out.saved=await eda.pcb_Document.save("__PCB__");
return out;
