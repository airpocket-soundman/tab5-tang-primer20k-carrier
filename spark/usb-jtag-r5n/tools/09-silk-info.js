// Every visible silkscreen text and part reference with its mirror flag and box (for check_silk.py). Run with run_long.py 09-silk-info.js silkinfo.json
const cp=await eda.dmt_Project.getCurrentProjectInfo();if(!cp||cp.uuid!=="__PROJ__")throw Error("wrong project");
await eda.dmt_EditorControl.openDocument("__PCB__");await new Promise(r=>setTimeout(r,2000));
const M=v=>+(v*0.0254).toFixed(3),out=[];
const bb=async id=>{const b=await eda.pcb_Primitive.getPrimitivesBBox([id]);return b&&[M(b.minX),M(b.minY),M(b.maxX),M(b.maxY)];};
const cs=Object.fromEntries((await eda.pcb_PrimitiveComponent.getAll()).map(c=>[c.getState_PrimitiveId(),c.getState_Designator()]));
for(const s of await eda.pcb_PrimitiveString.getAll())out.push(["string",s.getState_Layer(),s.getState_Text(),M(s.getState_X()),M(s.getState_Y()),s.getState_Rotation(),s.getState_Mirror(),s.getState_Reverse(),M(s.getState_FontSize()),await bb(s.getState_PrimitiveId())]);
for(const a of await eda.pcb_PrimitiveAttribute.getAll()){const l=a.getState_Layer();if((l===3||l===4)&&(a.getState_ValueVisible()||a.getState_KeyVisible()))out.push([a.getState_Key(),l,a.getState_Value(),M(a.getState_X()),M(a.getState_Y()),a.getState_Rotation(),a.getState_Mirror(),a.getState_Reverse(),M(a.getState_FontSize()),await bb(a.getState_PrimitiveId()),cs[a.getState_ParentPrimitiveId()]]);}
return out;
