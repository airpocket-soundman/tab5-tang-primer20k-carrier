const pages=await eda.dmt_Schematic.getAllSchematicPagesInfo();
await eda.dmt_EditorControl.openDocument(pages[0].uuid);
await new Promise(r=>setTimeout(r,3000));
const comps=(await eda.sch_PrimitiveComponent.getAll()).filter(c=>c.getState_ComponentType?.()==="netflag");
const flagNet={},flagName={};
for(const c of comps){flagNet[c.getState_Net()]=(flagNet[c.getState_Net()]||0)+1;flagName[c.getState_Name?.()]=(flagName[c.getState_Name?.()]||0)+1;}
const wires=await eda.sch_PrimitiveWire.getAll();
const wireNet={};for(const w of wires){const n=w.getState_Net()||"(empty)";if(/GND|3V3|5V|empty/.test(n))wireNet[n]=(wireNet[n]||0)+1;}
const f=comps.find(c=>c.getState_Designator()==="#PWR001");
const attrs=(await eda.sch_PrimitiveAttribute.getAll(f.getState_PrimitiveId())).map(a=>[a.getState_Key(),a.getState_Value()]);
const pins=(await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(f.getState_PrimitiveId())).map(p=>({n:p.getState_PinNumber(),name:p.getState_PinName?.(),other:p.getState_OtherProperty?.()}));
return {flagNet,flagName,wireNet,attrs,pins,methods:Object.getOwnPropertyNames(Object.getPrototypeOf(f)).filter(k=>/Net|Name/.test(k))};
