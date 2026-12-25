"""Correct the Comment text of SW4 in an exported project file (.epro2): it still described the wrong pads of r5l.
Only that text changes (once in the part definition, once on the schematic). Nets, pads and drawings are not touched.
usage: python fix_sw4_comment.py FILE.epro2        (rewrites the file; run again = no change)"""
import sys, zipfile
from pathlib import Path
PART, SHEET = '"Comment":"RUN/PROGRAM slide switch, SIGNALS ONLY', '"value":"RUN/PROGRAM slide switch, SIGNALS ONLY'
NEW = ('RUN/PROGRAM slide switch, SIGNALS ONLY (rated 0.3 A: it does not carry the +5V current). '
       'Commons: pad3 (pole A) = GND, pad6 (pole B) = PD_CFG1. '
       'pos1=RUN: 1-3 puts SW_RUN to GND (BUCK_5V load switch on) and 6-8 puts PD_CFG1 to GND (PD requests 12V); '
       'pos2=middle: all open (both load switches off, PD requests 5V via R73); '
       'pos3=PROGRAM: 3-4 puts SW_PGM to GND (VBUS_PD load switch on) and pad5 is NC, so PD_CFG1 stays open (5V request; CH224A CFG1 max 3.8V). '
       'Contacts measured on a real part (r5l board, 2026-12-25); 5-6 in PROGRAM and 6-7 in the middle are assumed from the symmetry. JP3 is NOT linked.')
p = Path(sys.argv[1])
with zipfile.ZipFile(p) as z:
    items = [(i, z.read(i)) for i in z.infolist()]
found = 0
for k, (i, d) in enumerate(items):
    if not i.filename.endswith('.epru'):
        continue
    t = d.decode('utf8')
    for head in (PART, SHEET):
        a = t.find(head)
        while a >= 0:
            a = t.index('RUN/PROGRAM', a)
            b = t.index('"', a)
            assert t[b - 1] != '\\'
            t = t[:a] + NEW + t[b:]
            found += 1
            a = t.find(head, a)
    items[k] = (i, t.encode('utf8'))
assert found == 2, found
tmp = p.with_suffix('.tmp')
with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
    for i, d in items:
        z.writestr(i, d)
tmp.replace(p)
print('SW4 comments written:', found)
