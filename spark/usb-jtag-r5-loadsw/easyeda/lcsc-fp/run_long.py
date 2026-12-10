"""Run an EasyEDA script that takes longer than the bridge's 30 s: start it as a background promise inside EasyEDA,
then poll for the result. usage: python run_long.py SCRIPT.js [OUT.json] [MAX_SECONDS]"""
import json, sys, time, urllib.request, urllib.error
from pathlib import Path
sys.stdout.reconfigure(encoding='utf8')


def call(code):
    req = urllib.request.Request('http://127.0.0.1:49620/execute', data=json.dumps({'code': code}).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=55) as r:
            res = json.load(r)
    except urllib.error.HTTPError as e:
        res = json.loads(e.read().decode('utf8'))
    for _ in range(2):
        if isinstance(res, str):
            res = json.loads(res)
    return res


src = Path(sys.argv[1]).read_text(encoding='utf8')
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 400
key = 'job%d' % int(time.time() * 1000)
start = call('globalThis.__jobs=globalThis.__jobs||{};const k=%s;globalThis.__jobs[k]={state:"running"};'
             '(async()=>{%s\n})().then(v=>{globalThis.__jobs[k]={state:"done",value:v};},e=>{globalThis.__jobs[k]={state:"error",error:String(e&&e.message||e)};});'
             'return k;' % (json.dumps(key), src))
if not start.get('success'):
    raise SystemExit(json.dumps(start, ensure_ascii=False))
t0 = time.time()
while time.time() - t0 < limit:
    time.sleep(5)
    r = call('return (globalThis.__jobs||{})[%s]||{state:"lost"};' % json.dumps(key))
    if not r.get('success'):
        continue
    job = r['result']
    if job['state'] == 'running':
        continue
    if job['state'] != 'done':
        raise SystemExit(json.dumps(job, ensure_ascii=False))
    out = {'success': True, 'result': job.get('value'), 'seconds': round(time.time() - t0)}
    if len(sys.argv) > 2 and sys.argv[2] != '-':
        Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=2))
    break
else:
    raise SystemExit('still running after %d s' % limit)
