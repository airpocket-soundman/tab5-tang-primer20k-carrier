"""Correct the pin names of the SW4 symbol inside a COPY of the ordered r5l project file (.epro2).
Real part (measured on the r5l board): pin 3 is the common of row A, pin 6 the common of row B.
Pin numbers, positions and nets are not touched here. usage: python 00-fix-symbol.py IN.epro2 OUT.epro2"""
import json, sys, zipfile
NEW = {'3': ('A_PGM', 'A_COM'), '4': ('A_COM', 'A_PGM'), '5': ('B_COM', 'B_PGM'), '6': ('B_PGM', 'B_COM')}
src = zipfile.ZipFile(sys.argv[1])
done = 0
with zipfile.ZipFile(sys.argv[2], 'w', zipfile.ZIP_DEFLATED) as out:
    for item in src.infolist():
        data = src.read(item.filename)
        if item.filename.endswith('.epru'):
            lines, start = data.decode('utf8').split('\n'), 0
            heads = [i for i, l in enumerate(lines) if l.startswith('{"type":"DOCHEAD"')] + [len(lines)]
            for a, b in zip(heads, heads[1:]):
                if '"docType":"SYMBOL"' not in lines[a] or not any('"value":"A_COM"' in l for l in lines[a:b]):
                    continue
                number = {}
                for l in lines[a:b]:
                    if '"key":"Pin Number"' in l:
                        d = json.loads(l.split('||', 1)[1].rstrip('|'))
                        number[d['parentId']] = d['value']
                for i in range(a, b):
                    if '"key":"Pin Name"' in lines[i]:
                        d = json.loads(lines[i].split('||', 1)[1].rstrip('|'))
                        if number[d['parentId']] in NEW:
                            old, new = NEW[number[d['parentId']]]
                            assert d['value'] == old
                            lines[i] = lines[i].replace('"value":"%s"' % old, '"value":"%s"' % new)
                            done += 1
            data = '\n'.join(lines).encode('utf8')
        out.writestr(item, data)
assert done and done % 4 == 0, done    # the project file may hold the symbol more than once
print('pin names corrected:', done)
