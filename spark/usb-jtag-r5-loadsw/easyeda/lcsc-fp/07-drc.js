await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
await new Promise(r=>setTimeout(r,3000));
const drc=await eda.pcb_Drc.check(true,false,true);
await eda.sys_FileSystem.saveFileToFileSystem("C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/drc.json",new Blob([JSON.stringify(drc)],{type:"application/json"}),undefined,true);
const summary={};const items=[];
const walk=n=>{if(Array.isArray(n))n.forEach(walk);else if(n&&typeof n==="object"){if(n.errorType){const k=n.errorType+" | "+(n.errorObjType||"");summary[k]=(summary[k]||0)+1;if(items.length<14)items.push([k,n.obj1&&n.obj1.suffix,n.obj2&&n.obj2.suffix,n.explanation&&n.explanation.param&&n.explanation.param.minDistance]);}Object.values(n).forEach(v=>typeof v==="object"&&walk(v));}};
walk(drc);
return {categories:drc.length,summary,items};
