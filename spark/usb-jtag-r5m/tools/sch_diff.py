"""Pins whose schematic net changed. usage: python sch_diff.py BEFORE.enet AFTER.enet"""
import json, sys
def load(f):
    o = {}
    for c in json.load(open(f, encoding='utf8'))['components'].values():
        for k, p in (c.get('pinInfoMap') or c.get('pins') or {}).items():
            o[(c['props'].get('Designator'), str(p.get('number', k)))] = p.get('net') or ''
    return o
a, b = load(sys.argv[1]), load(sys.argv[2])
print('pins', len(a), len(b))
for k in sorted(set(a) | set(b), key=str):
    if a.get(k) != b.get(k):
        print(k, a.get(k), '->', b.get(k))
