"""Repeat a time-budgeted EasyEDA script until it reports remaining = 0. usage: python run_link.py [SCRIPT.js]"""
import json, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent
CALL = H.parents[2] / 'easyeda_call.py'
sys.stdout.reconfigure(encoding='utf8')
for i in range(20):
    p = subprocess.run([sys.executable, str(CALL), str(H / (sys.argv[1] if len(sys.argv) > 1 else '23-link-footprints.js'))], capture_output=True, text=True, encoding='utf8',
                       env={**__import__('os').environ, 'PYTHONIOENCODING': 'utf8'})
    try:
        r = json.loads(p.stdout)['result']
    except Exception:
        print(p.stdout[-800:], p.stderr[-800:])
        sys.exit(1)
    print(i, {k: v for k, v in r.items() if k != 'doneRefs'}, flush=True)
    if r['remaining'] == 0:
        break
