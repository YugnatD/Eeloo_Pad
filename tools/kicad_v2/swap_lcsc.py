#!/usr/bin/env python3
"""Replace one catalogue part by another in every symbol / footprint that uses it (fields only, no geometry).
usage: swap_lcsc.py OLD_LCSC OLD_MPN OLD_MFR  NEW_LCSC NEW_MPN NEW_MFR  file.kicad_sch|pcb ...   (edits in place: use on copies)"""
import re, sys
o, n, files = sys.argv[1:4], sys.argv[4:7], sys.argv[7:]
def blocks(s):
    for m in re.finditer(r'\n(\t+)\((symbol|footprint)\b', s):
        if m.group(1) != '\t': continue
        e = s.find('\n\t)', m.end()); yield m.start(), e + 3
for f in files:
    s = open(f, newline='').read(); out, p, k = [], 0, 0
    for a, e in blocks(s):
        t = s[a:e]
        if f'"LCSC Part" "{o[0]}"' in t:
            k += 1
            for x, y in zip(o, n): t = t.replace(f'"{x}"', f'"{y}"')
        out += [s[p:a], t]; p = e
    open(f, 'w', newline='').write(''.join(out) + s[p:]); print(f, k, 'pièces')
    assert o[0] not in ''.join(out) + s[p:], 'reste ' + o[0]
