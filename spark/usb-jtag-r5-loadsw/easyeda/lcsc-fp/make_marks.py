"""Copy the KiCad silkscreen group 'orientation_marks' into a script for EasyEDA (KiCad python).
Dots and bars become filled shapes on the top silkscreen (the line API is copper only). Writes 26-add-marks.js next to this file."""
import json
from pathlib import Path
import pcbnew
H = Path(__file__).resolve().parent
b = pcbnew.LoadBoard(str(H.parents[1] / 'full/design/kicad/tab5-fpga-carrier-r5l.kicad_pcb'))
mil = lambda v: round(pcbnew.ToMM(v) / 0.0254, 4)
out = []
for g in b.Groups():
    if g.GetName() != 'orientation_marks':
        continue
    for item in g.GetItems():
        s = item.Cast()
        if s.GetShape() == pcbnew.SHAPE_T_CIRCLE:
            c = s.GetCenter()
            d = 2 * s.GetRadius() + s.GetWidth()
            out.append([mil(c.x) - 0.4, -mil(c.y), mil(c.x) + 0.4, -mil(c.y), mil(d)])
        else:
            a, e = s.GetStart(), s.GetEnd()
            out.append([mil(a.x), -mil(a.y), mil(e.x), -mil(e.y), mil(s.GetWidth())])
js = '''const M=%s;
await eda.dmt_EditorControl.openDocument("52caa9452ee66dee");
await new Promise(r=>setTimeout(r,2000));
const before=(await eda.pcb_PrimitiveFill.getAll(3)).length;
let made=0;
if(before===0){for(const m of M){
  const [x1,y1,x2,y2,w]=m,h=w/2;
  let src;
  if(Math.abs(x2-x1)<1&&y1===y2){src=["CIRCLE",(x1+x2)/2,y1,h];}
  else if(y1===y2){const a=Math.min(x1,x2)-h,c=Math.max(x1,x2)+h;src=[a,y1-h,"L",c,y1-h,c,y1+h,a,y1+h,a,y1-h];}
  else{const a=Math.min(y1,y2)-h,c=Math.max(y1,y2)+h;src=[x1-h,a,"L",x1+h,a,x1+h,c,x1-h,c,x1-h,a];}
  const poly=eda.pcb_MathPolygon.createPolygon(src);
  if(poly&&await eda.pcb_PrimitiveFill.create(3,poly,""))made++;
}}
const after=(await eda.pcb_PrimitiveFill.getAll(3)).length;
const saved=await eda.pcb_Document.save();
return {want:M.length,before,made,after,saved};
''' % json.dumps(out)
(H / '26-add-marks.js').write_text(js, encoding='utf8')
print(len(out), 'marks')
