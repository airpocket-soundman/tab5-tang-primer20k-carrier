import json, collections
from pathlib import Path
p = Path(__file__).resolve().parent / 'final-checks-lcsc-fp.json'
r = json.loads(p.read_text(encoding='utf8'))
r = r.get('result', r)
sch = r.pop('schDrc', None)
if sch is not None:
    r['schDrcByType'] = dict(collections.Counter(x.get('type') for x in sch))
    r['schDrcByRule'] = dict(collections.Counter(f"{x.get('type')}:{x.get('rule')}" for x in sch))
    r['schDrcFatal'] = sum(v for k, v in r['schDrcByType'].items() if k and 'fatal' in k.lower() or k == 'error')
p.write_text(json.dumps(r, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
print(json.dumps(r, ensure_ascii=False))
