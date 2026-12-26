#!/usr/bin/env python3
"""JLCPCB files for one v2 board.  usage: make_fab.py <kicad_v2> <board> <out_dir>
Writes <board>_gerbers.zip, and if the board has SMD parts <board>_BOM.csv, <board>_CPL.csv (SMD only), <board>_pin1_F/B.png,
plus <board>_soudure_main.csv (through-hole parts, soldered by hand).  Source boards are only read.
Rotation: top = KiCad angle, bottom = 180 - KiCad angle (JLCPCB convention), then + ROT for packages whose correction is
the same in two public tables.  Everything polarised is listed in checks.json for the pin-1 checklist."""
import csv, json, os, re, subprocess, sys, zipfile, glob
from collections import OrderedDict
import pcbnew
K, N, OUT = sys.argv[1:4]
PCB = f'{K}/{N}/{N}.kicad_pcb'; G = f'{OUT}/gerber_{N}'; os.makedirs(G, exist_ok=True)
for f in glob.glob(G + '/*'): os.remove(f)
run = lambda *a: subprocess.run(['kicad-cli', 'pcb', 'export', *a, PCB], check=True, capture_output=True)
run('gerbers', '-o', G + '/', '--layers', 'F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts', '--subtract-soldermask')
run('drill', '-o', G + '/', '--format', 'excellon', '--excellon-units', 'mm', '--excellon-separate-th')
with zipfile.ZipFile(f'{OUT}/{N}_gerbers.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(glob.glob(G + '/*')):
        if not f.endswith('.gbrjob'): z.write(f, os.path.basename(f))
ROT = [(r'^TSSOP-24', 270)]                                                    # two public tables agree (they were wrong for TSOT-23-6 and CP_Elec)
ROT_LCSC = {'C7519': 270, 'C161747': 270, 'C2843335': 270, 'C400707': 270, 'C5187527': 270, 'C7484': 180, 'C20917': 180,
            'C2836437': 0, 'C5378731': 180,                                    # seen in the JLCPCB placement preview, wins over ROT
            'C780769': 270, 'C5444738': 270, 'C2071868': 180}                  # read on the jlcpcb.com/partdetail footprint (= JLCPCB zero angle); AP63200 differs from AP63203
CENTRE = re.compile(r'^USB_C')                                                 # JLCPCB origin = centre of all the pads, not the KiCad one
POL = re.compile(r'^(TSOT|SOT|CP_|TSSOP|SOP|SON|QFN|SC0914|Texas|LED_|D_SM|D_SOD|USB_C)')
NOPOL = {'D12', 'D_SMBJ'}                                                      # SMBJ20CA is bidirectional
b = pcbnew.LoadBoard(PCB); M = lambda v: v / 1e6
key = lambda f: (re.sub(r'\d+$', '', f.GetReference()), int(re.sub(r'\D', '', f.GetReference()) or 0))
bom, cpl, hand, chk = OrderedDict(), [], OrderedDict(), []
for f in sorted(b.GetFootprints(), key=key):
    r, fp = f.GetReference(), str(f.GetFPID().GetLibItemName()); a = f.GetAttributes()
    if f.IsDNP() or f.IsExcludedFromBOM() or fp.startswith(('TestPoint', 'MountingHole')): continue
    l = f.GetFieldText('LCSC Part') if f.HasField('LCSC Part') else ''
    if not a & pcbnew.FP_SMD:
        hand.setdefault((f.GetValue(), fp, l), []).append(r); continue
    assert l, r + ' has no LCSC number'
    bom.setdefault((l, fp), [f.GetValue(), []])[1].append(r)
    back = f.IsFlipped(); k = f.GetOrientationDegrees() % 360
    c = ROT_LCSC.get(l, next((v for p, v in ROT if re.match(p, fp)), None))
    rot = ((180 - k) if back else k) + (c or 0)
    bb = [p for p in f.Pads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD]
    x = (min(p.GetBoundingBox().GetLeft() for p in bb) + max(p.GetBoundingBox().GetRight() for p in bb)) / 2
    y = (min(p.GetBoundingBox().GetTop() for p in bb) + max(p.GetBoundingBox().GetBottom() for p in bb)) / 2
    q = f.GetPosition()
    if CENTRE.match(fp):
        pb = [p.GetBoundingBox() for p in f.Pads()]
        q = pcbnew.VECTOR2I((min(z.GetLeft() for z in pb) + max(z.GetRight() for z in pb)) // 2, (min(z.GetTop() for z in pb) + max(z.GetBottom() for z in pb)) // 2)
    cpl.append((r, f'{M(q.x):.4f}mm', f'{-M(q.y):.4f}mm', 'Bottom' if back else 'Top', f'{rot % 360:g}'))
    if POL.match(fp) and r not in NOPOL:
        p1 = next((p for p in f.Pads() if p.GetNumber() in ('1', 'A1')), None); d = p1.GetPosition()
        dx, dy = M(d.x - x) * (-1 if back else 1), M(d.y - y)
        w = lambda v, n, p: '' if abs(v) < 0.25 * max(abs(dx), abs(dy)) else (n if v < 0 else p)
        pos = ' '.join(t for t in (w(dy, 'haut', 'bas'), w(dx, 'gauche', 'droite')) if t)
        chk.append(dict(ref=r, value=f.GetValue(), fp=fp, lcsc=l, side='arrière' if back else 'avant', pin1=pos, rot=f'{rot % 360:g}', sure=c is not None, offset=round(max(abs(M(q.x)-M(x)), abs(M(q.y)-M(y))), 2)))
def wr(fn, h, rows):
    with open(f'{OUT}/{fn}', 'w', newline='') as fh: w = csv.writer(fh); w.writerow(h); w.writerows(rows)
if cpl:
    wr(f'{N}_BOM.csv', ['Comment', 'Designator', 'Footprint', 'LCSC Part #'], [(v, ','.join(rs), fp, l) for (l, fp), (v, rs) in bom.items()])
    wr(f'{N}_CPL.csv', ['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'], cpl)
wr(f'{N}_soudure_main.csv', ['Valeur', 'Repères', 'Qté', 'Empreinte', 'LCSC'], [(v, ' '.join(rs), len(rs), fp, l) for (v, fp, l), rs in hand.items()])
json.dump(chk, open(f'{OUT}/gerber_{N}/checks.json', 'w'), ensure_ascii=False)
# ---- pin-1 pictures, each side seen from its own face
if chk:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    bx = b.GetBoardEdgesBoundingBox(); W, H = M(bx.GetWidth()), M(bx.GetHeight()); s = min(20 / W, 14 / H)
    for back in (False, True):
        fs = [f for f in b.GetFootprints() if f.IsFlipped() == back and f.GetAttributes() & pcbnew.FP_SMD and not f.IsDNP()]
        if not any(f.GetReference() in {c['ref'] for c in chk} for f in fs): continue
        fig, ax = plt.subplots(figsize=(W * s, H * s + .5)); L = pcbnew.B_Cu if back else pcbnew.F_Cu; names = {c['ref'] for c in chk}
        ax.plot([M(bx.GetLeft()), M(bx.GetRight()), M(bx.GetRight()), M(bx.GetLeft()), M(bx.GetLeft())], [M(bx.GetTop())] * 2 + [M(bx.GetBottom())] * 2 + [M(bx.GetTop())], 'k', lw=1)
        for f in fs:
            on = f.GetReference() in names
            for p in f.Pads():
                if not p.IsOnLayer(L): continue
                o = p.GetEffectivePolygon(L).Outline(0); P = [(M(o.CPoint(i).x), M(o.CPoint(i).y)) for i in range(o.PointCount())]
                ax.fill(*zip(*P), color=('red' if on and p.GetNumber() in ('1', 'A1') else '#3b6ea5' if on else '#c8c8c8'), lw=0)
            if on: ax.text(M(f.GetPosition().x), M(f.GetPosition().y), f.GetReference(), ha='center', va='center', fontsize=8, weight='bold', bbox=dict(fc='white', ec='none', alpha=.7, pad=.5))
        ax.set_aspect('equal'); ax.invert_yaxis(); ax.axis('off')
        if back: ax.invert_xaxis()
        ax.set_title(f"{N} – face {'arrière (vue de dessous)' if back else 'avant'} – broche 1 en rouge", fontsize=11)
        fig.savefig(f"{OUT}/{N}_pin1_{'B' if back else 'F'}.png", dpi=110, bbox_inches='tight'); plt.close(fig)
print(N, 'BOM', len(bom), 'lignes', sum(len(v[1]) for v in bom.values()), 'pièces, CPL', len(cpl), ', à la main', sum(map(len, hand.values())), ', décalages origine>0.2:', [(c['ref'], c['offset']) for c in chk if c['offset'] > .2])
