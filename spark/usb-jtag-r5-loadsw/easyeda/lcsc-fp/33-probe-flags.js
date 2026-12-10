const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,3000));
const comps=await eda.sch_PrimitiveComponent.getAll();
const flags=comps.filter(c=>c.getState_ComponentType?.()==="netflag");
const byNet={};for(const f of flags){const n=f.getState_Net();byNet[n]=(byNet[n]||0)+1;}
const dump=async f=>({d:f.getState_Designator(),id:f.getState_PrimitiveId(),net:f.getState_Net(),name:f.getState_Name?.(),x:f.getState_X(),y:f.getState_Y(),rot:f.getState_Rotation(),symbol:f.getState_Symbol?.(),component:f.getState_Component?.(),attrs:(await eda.sch_PrimitiveAttribute.getAll(f.getState_PrimitiveId())).map(a=>[a.getState_Key(),a.getState_Value(),a.getState_PrimitiveId()])});
const gnd=flags.find(f=>f.getState_Net()==="power_GND"),flg=flags.filter(f=>f.getState_Net()==="power_PWR_FLAG");
const wires=await eda.sch_PrimitiveWire.getAll();
const at=(x,y)=>wires.filter(w=>{const l=w.getState_Line();const p=Array.isArray(l[0])?l.flat():l;for(let i=0;i<p.length;i+=2)if(Math.abs(p[i]-x)<0.5&&Math.abs(p[i+1]-y)<0.5)return true;return false;}).map(w=>({id:w.getState_PrimitiveId(),net:w.getState_Net(),line:w.getState_Line()}));
return {byNet,gnd:await dump(gnd),flag:await dump(flg[0]),flagWires:flg.map(f=>({d:f.getState_Designator(),x:f.getState_X(),y:f.getState_Y(),w:at(f.getState_X(),f.getState_Y())}))};
