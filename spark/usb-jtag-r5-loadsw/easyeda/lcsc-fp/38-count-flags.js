// Read only: how many net flags of each kind, and any two at the same place.
const comps=(await eda.sch_PrimitiveComponent.getAll()).filter(c=>c.getState_ComponentType?.()==="netflag");
const by={},at={};
for(const c of comps){const k=((c.getState_Component?.()||{}).name||"?")+"|"+c.getState_Net();by[k]=(by[k]||0)+1;
  const p=Math.round(c.getState_X())+","+Math.round(c.getState_Y());(at[p]=at[p]||[]).push([c.getState_PrimitiveId(),(c.getState_Component?.()||{}).name,c.getState_Net()]);}
return {n:comps.length,by,stacked:Object.values(at).filter(v=>v.length>1)};
