"""Run 09-swap.template.js for the given references, a few at a time (bridge calls time out after ~55 s).
usage: python run_swap.py dry|apply REF [REF ...]   -> merges the results into swap-results-<mode>.json"""
import json, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent
SPARK = H.parents[2]
mode, refs = sys.argv[1], sys.argv[2:]
template = (H / '09-swap.template.js').read_text(encoding='utf8')
res_path = H / f'swap-results-{mode}.json'
results = json.loads(res_path.read_text(encoding='utf8')) if res_path.exists() else {}
for i in range(0, len(refs), 3):
    chunk = refs[i:i + 3]
    js = H / '_chunk.js'
    js.write_text(template.replace('__REFS__', json.dumps(chunk)).replace('__APPLY__', 'true' if mode == 'apply' else 'false'), encoding='utf8')
    out = H / '_chunk.json'
    p = subprocess.run([sys.executable, str(SPARK / 'easyeda_call.py'), str(js), str(out)], capture_output=True, encoding='utf8', errors='replace',
                       env={**__import__('os').environ, 'PYTHONIOENCODING': 'utf8'})
    if p.returncode:
        print('FAILED', chunk, p.stdout[-300:], p.stderr[-300:]); break
    r = json.loads(out.read_text(encoding='utf8'))['result']
    results.update(r)
    res_path.write_text(json.dumps(results, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
    for k, v in r.items():
        print(k, v)
for f in ('_chunk.js', '_chunk.json'):
    (H / f).unlink(missing_ok=True)
