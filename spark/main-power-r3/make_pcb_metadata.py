"""Create a documented API metadata update, preserving all PCB geometry."""
from pathlib import Path
import sys,json
H=Path(__file__).resolve().parent;v=sys.argv[1];root=H/v;D=root/'design'
sys.path.insert(0,str(D/'kicad/gen'));import design
info=json.loads((D/'easyeda/import-project.json').read_text())['result']['project'];uuid=info['uuid']
mapping={c.ref:{'value':c.value,'lcsc':c.lcsc,'footprint':c.fp,'bom':not c.dnp and not c.ref.startswith('H'),'comment':c.comment} for c in design.build()}
code='''const p=await eda.dmt_Project.getCurrentProjectInfo();
if(p?.uuid!==PROJECT)throw Error("Wrong metadata project");
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
const doc=await eda.dmt_SelectControl.getCurrentDocumentInfo();
if(doc?.parentProjectUuid!==p.uuid)throw Error("Wrong PCB");
const mapping=MAPPING;
const components=await eda.pcb_PrimitiveComponent.getAll();let count=0;
for(const c of components){
 const ref=c.getState_Designator(),m=mapping[ref];if(!m)continue;
 const extra={...(c.getState_OtherProperty()||{}),Value:m.value,LCSC:m.lcsc,"Origin Footprint":m.footprint,Comment:m.comment};
 const result=await eda.pcb_PrimitiveComponent.modify(c.getState_PrimitiveId(),{designator:ref,name:m.value,addIntoBom:m.bom,supplier:m.lcsc?"LCSC":"",supplierId:m.lcsc,otherProperty:extra});
 if(!result)throw Error("Metadata update failed: "+ref);count++;
}
if(count!==EXPECTED)throw Error("Incomplete metadata update");
return {count,saved:await eda.pcb_Document.save()};
'''.replace('PROJECT',json.dumps(uuid)).replace('MAPPING',json.dumps(mapping,ensure_ascii=False)).replace('EXPECTED',str(len(mapping)))
(D/'easyeda-apply-pcb-metadata.js').write_text(code,encoding='utf8')
print('Prepared',len(mapping),'PCB component metadata entries.')
