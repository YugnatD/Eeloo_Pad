#!/usr/bin/env python3
"""Main board v2.5 (third audit, 2026-12-24), schematic and board.

  - D12 (SMBJ20CA, 12 V input): LCSC C19077576 was down to 6 pieces -> C78414 (Brightking), same part, same package.
  - C83, C84 (15 pF on the USB hub crystal): not fitted.  The CH334F has built-in crystal capacitors and the WCH
    application circuit shows none.  The footprints stay, in case the crystal ever needs them.
Usage: python3 -I main_v25.py <in.kicad_sch> <out.kicad_sch> <in.kicad_pcb> <out.kicad_pcb>
"""
import sys
import pcbnew
s_in, s_out, p_in, p_out = sys.argv[1:5]
NEW = {'LCSC Part': 'C78414', 'Manufacturer_Name': 'Brightking'}
OLD = {'LCSC Part': 'C19077576', 'Manufacturer_Name': 'hongjiacheng'}
t = open(s_in, encoding='utf8').read()


def symbol(ref):
    i = t.index(f'(property "Reference" "{ref}"')
    a = t.rindex('\n\t(symbol\n', 0, i)
    return a, t.index('\n\t)\n', i) + 4


for ref in ('C83', 'C84'):
    a, e = symbol(ref); s = t[a:e]
    assert s.count('(dnp no)') == 1, ref
    t = t[:a] + s.replace('(dnp no)', '(dnp yes)') + t[e:]
a, e = symbol('D12'); s = t[a:e]
for k in NEW:
    o = f'(property "{k}" "{OLD[k]}"'
    assert s.count(o) == 1, k
    s = s.replace(o, f'(property "{k}" "{NEW[k]}"')
t = t[:a] + s + t[e:]
open(s_out, 'w', encoding='utf8').write(t)
b = pcbnew.LoadBoard(p_in)
for ref in ('C83', 'C84'):
    b.FindFootprintByReference(ref).SetDNP(True)
for k in NEW:
    f = b.FindFootprintByReference('D12')
    assert f.GetFieldText(k) == OLD[k]
    f.SetField(k, NEW[k])
b.Save(p_out)
