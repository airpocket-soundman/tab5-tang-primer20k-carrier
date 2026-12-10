"""Repeat 23-link-footprints.js through the EasyEDA bridge until no schematic part is left to link."""
import json, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent
CALL = H.parents[2] / 'easyeda_call.py'
sys.stdout.reconfigure(encoding='utf8')
for i in range(10):
    p = subprocess.run([sys.executable, str(CALL), str(H / '23-link-footprints.js')], capture_output=True, text=True, encoding='utf8',
                       env={**__import__('os').environ, 'PYTHONIOENCODING': 'utf8'})
    try:
        r = json.loads(p.stdout)['result']
    except Exception:
        print(p.stdout[-800:], p.stderr[-800:])
        sys.exit(1)
    print(i, {k: r[k] for k in ('parts', 'done', 'failed', 'remaining', 'saved')}, flush=True)
    if r['remaining'] == 0:
        break
