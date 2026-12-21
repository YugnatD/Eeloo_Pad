#!/usr/bin/env python3
"""Render one layer of a board region with the stored zone fills (GND dimmed), tracks, pads and vias.

usage: python3 -I render_fill.py board out.png F|B x0,y0,x1,y1 scale
"""
import sys
import pcbnew
from pcbnew import ToMM as M
from PIL import Image, ImageDraw

src, out, lay = sys.argv[1], sys.argv[2], sys.argv[3]
x0, y0, x1, y1 = [float(v) for v in sys.argv[4].split(',')]
S = float(sys.argv[5])
b = pcbnew.LoadBoard(src)
L = pcbnew.F_Cu if lay == 'F' else pcbnew.B_Cu
W, H = int((x1 - x0) * S), int((y1 - y0) * S)
im = Image.new('RGB', (W, H), (15, 15, 15)); d = ImageDraw.Draw(im)
P = lambda x, y: ((x - x0) * S, (y - y0) * S)
base = (150, 40, 40) if L == pcbnew.F_Cu else (40, 70, 150)
for z in b.Zones():
    if z.GetIsRuleArea() or not z.IsOnLayer(L): continue
    ps = z.GetFilledPolysList(L)
    col = (60, 60, 30) if z.GetNetname() == 'GND' else (70, 30, 70)
    for i in range(ps.OutlineCount()):
        o = ps.COutline(i)
        d.polygon([P(M(o.CPoint(k).x), M(o.CPoint(k).y)) for k in range(o.PointCount())], fill=col)
        for h in range(ps.HoleCount(i)):
            hh = ps.CHole(i, h)
            d.polygon([P(M(hh.CPoint(k).x), M(hh.CPoint(k).y)) for k in range(hh.PointCount())], fill=(15, 15, 15))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() != L: continue
    c = (230, 200, 60) if t.GetNetname() == 'GND' else base
    d.line([P(M(t.GetStart().x), M(t.GetStart().y)), P(M(t.GetEnd().x), M(t.GetEnd().y))], fill=c, width=max(1, int(M(t.GetWidth()) * S)))
for f in b.GetFootprints():
    for p in f.Pads():
        if not p.IsOnLayer(L): continue
        bb = p.GetBoundingBox()
        c = (0, 220, 120) if p.GetNetname() == 'GND' else (170, 170, 170)
        d.rectangle([P(M(bb.GetLeft()), M(bb.GetTop())), P(M(bb.GetRight()), M(bb.GetBottom()))], outline=c)
    x, y = M(f.GetPosition().x), M(f.GetPosition().y)
    if x0 < x < x1 and y0 < y < y1: d.text(P(x, y), f.GetReference(), fill=(220, 220, 220))
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T: continue
    x, y = M(t.GetPosition().x), M(t.GetPosition().y); r = 0.3 * S
    c = (0, 255, 120) if t.GetNetname() == 'GND' else (230, 230, 230)
    d.ellipse([P(x, y)[0] - r, P(x, y)[1] - r, P(x, y)[0] + r, P(x, y)[1] + r], outline=c)
im.save(out)
