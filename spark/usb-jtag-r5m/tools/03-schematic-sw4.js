// SW4 nets on the schematic: 1=SW_RUN 3=GND(common A) 4=SW_PGM 5=NC 6=PD_CFG1(common B) 8=GND.
const cp=await eda.dmt_Project.getCurrentProjectInfo();if(!cp||cp.uuid!=="__PROJ__")throw Error("wrong project");
await eda.dmt_EditorControl.openDocument("__PAGE__");await new Promise(r=>setTimeout(r,3000));
const all=await eda.sch_PrimitiveComponent.getAll();
const sw=all.find(c=>c.getState_Designator?.()==="SW4");
const pins=async()=>Object.fromEntries((await eda.sch_PrimitiveComponent.getAllPinsByPrimitiveId(sw.getState_PrimitiveId())).map(p=>[p.getState_PinNumber(),p]));
const near=(a,b)=>Math.abs(a-b)<0.01;
const wires=await eda.sch_PrimitiveWire.getAll();
const wireAt=(x,y)=>wires.filter(w=>{const l=w.getState_Line().flat();for(let i=0;i<l.length;i+=2)if(near(l[i],x)&&near(l[i+1],y))return true;});
const P=await pins(),log=[];
const flags=all.filter(c=>c.getState_ComponentType?.()==="netflag");
const gndLeft=flags.find(f=>near(f.getState_X(),1890)&&near(f.getState_Y(),-3240));
const gndPin4=flags.find(f=>near(f.getState_X(),1980)&&near(f.getState_Y(),-3210));
if(!gndLeft||!gndPin4||gndPin4.getState_Net()!=="GND")throw Error("unexpected start state");
for(const n of ["3","4","5"]){const w=wireAt(P[n].getState_X(),P[n].getState_Y());if(w.length!==1)throw Error("wire count "+n);log.push([n,"del",w[0].getState_Net(),await eda.sch_PrimitiveWire.delete(w[0].getState_PrimitiveId())]);}
log.push(["flag4",await eda.sch_PrimitiveComponent.delete(gndPin4.getState_PrimitiveId())]);
for(const [n,nc] of [["6",false],["5",true]]){const a=P[n].toAsync();a.setState_NoConnected(nc);await a.done();}
const mk=async(n,dx,net)=>{const x=P[n].getState_X(),y=P[n].getState_Y();const w=await eda.sch_PrimitiveWire.create([x,y,x+dx,y],net);log.push([n,"new",net||"(flag)",!!w]);};
await mk("3",-20);
log.push(["flag3",!!(await eda.sch_PrimitiveComponent.createNetFlag("Ground","GND",1890,-3210,gndLeft.getState_Rotation(),gndLeft.getState_Mirror()))]);
await mk("4",20,"SW_PGM");await mk("6",20,"PD_CFG1");
const note=(await eda.sch_PrimitiveText.getAll()).find(t=>/^R5L: SW4/.test(t.getState_Content()));
await eda.sch_PrimitiveText.modify(note.getState_PrimitiveId(),{content:"R5M: SW4 slide switch (signals only) 3,6=COMMON 1,8=RUN 2,7=OFF 4,5=PROGRAM (measured on r5l; 5-6 assumed); +5V through load switches Q11-Q15 (P-MOS); JP3 still manual; change only UNPOWERED"});
const Q=await pins();
return {log,nc:Object.keys(Q).filter(k=>Q[k].getState_NoConnected()),saved:await eda.sch_Document.save()};
