const drc=await eda.pcb_Drc.check(true,false,true);
await eda.sys_FileSystem.saveFileToFileSystem("C:/Users/yamashita_y00031/Documents/EasyEDA-Pro/r5l-work/drc.json",new Blob([JSON.stringify(drc)],{type:"application/json"}),undefined,true);
const list=[];const walk=n=>{if(Array.isArray(n))n.forEach(walk);else if(n&&typeof n==="object"){if(n.errorType&&n.errorObjType){const pos=n.explanation&&n.explanation.errData&&n.explanation.errData.position;list.push([n.errorType,n.errorObjType,n.obj1&&n.obj1.suffix,n.obj2&&n.obj2.suffix,n.explanation&&n.explanation.param&&n.explanation.param.minDistance,n.layer,n.objs]);}Object.values(n).forEach(v=>typeof v==="object"&&walk(v));}};
walk(drc);
return {count:list.length,list:list.map(x=>x.slice(0,6)+""),objs:list.map(x=>x[6])};
