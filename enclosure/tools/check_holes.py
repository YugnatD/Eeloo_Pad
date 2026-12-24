#!/usr/bin/env python3
"""Compare the hole axes of the case (SolidCraft inspect.holes, saved as JSON) with the mounting holes of kicad_v2/*.kicad_pcb."""
import json, sys, math, pcbnew
mm = pcbnew.ToMM
d = json.load(open(sys.argv[1])); H = []
for r in d['results'][:6]: H += r.get('holes', [])
off = {'main': (31.36, 26.17)}
zs = [h for h in H if abs(h['axis'][2]) > .9]
print('case holes', len(H))
for b in ('top', 'key', 'disp', 'thr', 'io'):
    bd = pcbnew.LoadBoard(f'/home/tanguy/Desktop/Eeloo_Pad/kicad_v2/{b}/{b}.kicad_pcb')
    for f in bd.GetFootprints():
        if f.GetReference()[0] == 'H' and f.GetReference()[1:].isdigit():
            x, y = mm(f.GetPosition().x), -mm(f.GetPosition().y)
            c = min((h for h in zs if h['body'].startswith('Front')), key=lambda h: math.hypot(h['center'][0]-x, h['center'][1]-y))
            print(f"{b:5}{f.GetReference():4} board ({x:.3f},{y:.3f}) case dia {c['diameter']:.2f} depth {c['depth']:.2f} z {c['center'][2]:.2f} {c['body']} offset {math.hypot(c['center'][0]-x, c['center'][1]-y):.4f}")
print('cover holes -> boss inserts')
for h in zs:
    if h['body'].startswith('Back') and abs(h['diameter']-3.4) < .01:
        c = min((k for k in zs if k['body'].startswith('Front') and abs(k['center'][2]+53) < .6), key=lambda k: math.hypot(k['center'][0]-h['center'][0], k['center'][1]-h['center'][1]))
        print(f"  {h['body']} ({h['center'][0]:.2f},{h['center'][1]:.2f}) cb {h.get('counterbore')} -> {c['body']} dia {c['diameter']} depth {c['depth']} offset {math.hypot(c['center'][0]-h['center'][0], c['center'][1]-h['center'][1]):.4f}")
print('splice holes -> pads')
for h in H:
    if h['body'].startswith('Splice'):
        c = min((k for k in H if k['body'].startswith('Front') and abs(k['axis'][1]) > .9 and k['diameter'] > 3), key=lambda k: math.hypot(k['center'][0]-h['center'][0], k['center'][2]-h['center'][2]) + (abs(k['center'][1]-h['center'][1]) > 20)*99)
        print(f"  {h['body']} {h['center']} -> {c['body']} dia {c['diameter']} depth {c['depth']} offset {math.hypot(c['center'][0]-h['center'][0], c['center'][2]-h['center'][2]):.4f}")
print('main posts (H5-H8 of kicad_v2/main, world = kicad + (31.36, 26.17))')
bd = pcbnew.LoadBoard('/home/tanguy/Desktop/Eeloo_Pad/kicad_v2/main/main.kicad_pcb')
for f in bd.GetFootprints():
    if f.GetReference() in ('H5', 'H6', 'H7', 'H8'):
        x, y = mm(f.GetPosition().x)+off['main'][0], -mm(f.GetPosition().y)-off['main'][1]
        c = min((h for h in zs if h['body'] == 'FrontL'), key=lambda h: math.hypot(h['center'][0]-x, h['center'][1]-y))
        print(f"  {f.GetReference()} ({x:.2f},{y:.2f}) case dia {c['diameter']:.2f} depth {c['depth']:.2f} z {c['center'][2]:.2f} offset {math.hypot(c['center'][0]-x, c['center'][1]-y):.4f}  wall to the screen pocket {math.hypot(x-181.36, y+176.17)-c['diameter']/2-63.8:.2f}")
