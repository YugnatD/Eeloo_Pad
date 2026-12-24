#!/usr/bin/env python3
"""Silkscreen labels for the v2 boards: board name + version, and what each connector is for.

Every text goes to a free spot of the silkscreen (no pad, hole, part body, other text, board edge) and stays closer
to its own connector than to any other one.  On main, reference texts that were drawn over each other are moved apart.
Silkscreen only: no copper, no part is touched.
Usage: python3 -I board_labels.py <board> <in.kicad_pcb> <out.kicad_pcb>
"""
import sys
import numpy as np
import pcbnew
from PIL import Image, ImageDraw

VERSION = dict(main='v2.5', top='v2.3', key='v2.1', disp='v2.1', thr='v2.1', io='v2.1')
LABELS = dict(
    main={'J1': 'USB PC', 'J3': 'BTN G', 'J4': 'JOY G X', 'J5': 'JOY G Y', 'J6': 'JOY G R', 'J7': 'BTN D', 'J8': 'JOY D X',
          'J9': 'JOY D Y', 'J10': 'JOY D R', 'J11': 'GAZ', 'J14': 'EXT', 'J20': 'TOP', 'J21': 'KEY', 'J22': 'DISP',
          'J44': 'VIBRO', 'J45': '12V IN', 'J46': 'STAGE'},
    top={'J23': 'MAIN J20'}, key={'J24': 'MAIN J21'}, disp={'J25': 'MAIN J22'}, thr={'J26': 'MAIN J11'},
    io={'J27': 'USB PC', 'J28': '12V DC', 'J29': 'MAIN J1', 'J30': 'MAIN J45'})
ROW = dict(main=(198.45, ['J3', 'J4', 'J5', 'J6', 'J7', 'J8', 'J9', 'J10', 'J11', 'J14']))   # labels aligned under the connectors
BUTTONS = dict(main={'SW3': 'RESET', 'SW4': 'BOOT'})
MOVE_REF = dict(main=['J7', 'J8', 'J11', 'SW3', 'SW4'])      # reference texts that were drawn over each other
ROWS_REF = dict(main=['R1', 'R2', 'R135', 'R136', 'R137', 'R138', 'R139', 'R140', 'R141', 'R142', 'R143', 'R144', 'R145', 'R146',
                      'R147', 'R148', 'R149', 'R150', 'R151', 'R152', *(f'C{i}' for i in range(123, 131))])   # 3 rows of parts: reference beside the part
PLUS_MINUS = dict(main=['J45'], io=['J30'])          # pin 1 = +12V, pin 2 = GND
S = 10                                               # pixels per mm
MM = 1e6

name, src, dst = sys.argv[1:4]
b = pcbnew.LoadBoard(src)
fps = {f.GetReference(): f for f in b.GetFootprints()}
bb = b.GetBoardEdgesBoundingBox()
x0, y0 = bb.GetX() / MM, bb.GetY() / MM
W, H = int(bb.GetWidth() / MM * S) + 1, int(bb.GetHeight() / MM * S) + 1
px = lambda p: ((p.x / MM - x0) * S, (p.y / MM - y0) * S)


def draw(d, poly, fill=1):
    poly = pcbnew.SHAPE_POLY_SET(poly)
    poly.Simplify()
    for i in range(poly.OutlineCount()):
        o = poly.Outline(i)
        d.polygon([px(o.CPoint(k)) for k in range(o.PointCount())], fill=fill)


def shape(item, layer, clear):
    p = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(p, layer, int(clear * MM), 10000, pcbnew.ERROR_OUTSIDE)
    return p


def obstacles(back):
    silk, crt, cu = (pcbnew.B_SilkS, pcbnew.B_CrtYd, pcbnew.B_Cu) if back else (pcbnew.F_SilkS, pcbnew.F_CrtYd, pcbnew.F_Cu)
    hard, soft = Image.new('L', (W, H), 0), Image.new('L', (W, H), 0)
    d, ds = ImageDraw.Draw(hard), ImageDraw.Draw(soft)
    for f in fps.values():
        c = f.GetCourtyard(crt)
        if c.OutlineCount():
            draw(d, c)
        for p in f.Pads():
            if p.IsOnLayer(cu) or p.GetDrillSize().x:
                draw(d, shape(p, cu, 0.25))
                if p.GetDrillSize().x:
                    r = p.GetDrillSize().x / MM / 2 + 0.3
                    cx, cy = px(p.GetPosition())
                    d.ellipse([cx - r * S, cy - r * S, cx + r * S, cy + r * S], fill=1)
        for g in [*([] if f.GetReference() in MOVE_REF.get(name, []) else [f.Reference()]), f.Value(), *f.GraphicalItems()]:
            if g.GetLayer() == silk and (not hasattr(g, 'IsVisible') or g.IsVisible()):
                draw(d, shape(g, silk, 0.2))
            if g.GetLayer() == pcbnew.Edge_Cuts:
                draw(d, shape(g, pcbnew.Edge_Cuts, 0.5))
        if f.GetReference().startswith('H'):            # screw head
            r = 3.5
            cx, cy = px(f.GetPosition())
            d.ellipse([cx - r * S, cy - r * S, cx + r * S, cy + r * S], fill=1)
        if f.GetReference().startswith('LED') and 'FJ5241' in f.GetValue() and f.IsFlipped() == back:
            q = f.GetBoundingBox(False)
            a, e = px(q.GetOrigin()), px(q.GetEnd())
            d.rectangle([*a, *e], fill=1)
    for g in b.GetDrawings():
        if g.GetLayer() == pcbnew.Edge_Cuts:
            draw(d, shape(g, pcbnew.Edge_Cuts, 0.6))
        elif g.GetLayer() == silk:
            draw(d, shape(g, silk, 0.2))
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            r = t.GetDrillValue() / MM / 2 + 0.05
            cx, cy = px(t.GetPosition())
            ds.ellipse([cx - r * S, cy - r * S, cx + r * S, cy + r * S], fill=1)
    # outside the board
    o = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(o, True)
    m = Image.new('L', (W, H), 1)
    dm = ImageDraw.Draw(m)
    draw(dm, o, 0)
    return [np.asarray(hard).astype(np.int64) | np.asarray(m).astype(np.int64), np.asarray(soft).astype(np.int64)]


for ref in ROWS_REF.get(name, []):
    f, g = fps[ref], fps[ref].Reference()
    g.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); g.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    g.SetTextAngleDegrees(0); g.SetKeepUpright(False)
    g.SetVisible(True); g.SetLayer(pcbnew.B_SilkS if f.IsFlipped() else pcbnew.F_SilkS)   # two of them were on B.Fab
    g.SetTextSize(pcbnew.VECTOR2I(int(0.85 * MM), int(0.85 * MM))); g.SetTextThickness(int(0.15 * MM))
    c = f.GetPosition()
    g.SetPosition(pcbnew.VECTOR2I(c.x - int(3.3 * MM), c.y))
OB = {s: obstacles(s) for s in (False, True)}


def integral(a):
    return np.pad(a.cumsum(0).cumsum(1), ((1, 0), (1, 0)))


def free(a, w, h):
    """sum of the obstacles in every w x h window, indexed by its top-left pixel"""
    i = integral(a)
    return i[h:, w:] - i[:-h, w:] - i[h:, :-w] + i[:-h, :-w]


def make(text, back, size, thick, rot):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(text)
    t.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(int(size * MM), int(size * MM)))
    t.SetTextThickness(int(thick * MM))
    t.SetMirrored(back)
    t.SetTextAngleDegrees(rot)
    t.SetPosition(pcbnew.VECTOR2I(0, 0))
    return t


def dist_to(ref):
    """distance (mm) from every pixel to the body of a connector"""
    f = fps[ref]
    q = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd).BBox()
    a, e = px(q.GetOrigin()), px(q.GetEnd())
    X, Y = np.meshgrid(np.arange(W), np.arange(H))
    return np.hypot(np.maximum(0, np.maximum(a[0] - X, X - e[0])), np.maximum(0, np.maximum(a[1] - Y, Y - e[1]))) / S


def place(text, back, near=None, sizes=((1.0, 0.15),), limit=9.0, rots=(0, 90), at=None):
    hard, soft = OB[back]
    others = [r for r in fps if (r[0] == 'J' and r[1:].isdigit() or r[:2] == 'SW' and near and near[:2] == 'SW') and r != near and fps[r].IsFlipped() == back and r != 'J13']
    own = dist_to(near) if near else None
    oth = np.minimum.reduce([dist_to(r) for r in others]) if near and others else None
    for size, thick in sizes:
        best = None
        for rot in rots:
            t = make(text, back, size, thick, rot)
            q = t.GetBoundingBox()
            w, h = int(q.GetWidth() / MM * S) + 2, int(q.GetHeight() / MM * S) + 2
            if w >= W or h >= H:
                continue
            bad, via = free(hard, w, h), free(soft, w, h)
            n, m = bad.shape
            cy, cx = np.arange(n) + h // 2, np.arange(m) + w // 2
            if near:
                D = own[np.ix_(cy, cx)]
                # every point of the text nearer to its connector than to another one: check centre and both ends
                ok = np.ones_like(D, bool)
                if oth is not None:
                    for ey, ex in ((0, 0), (-(h // 2) + 1, -(w // 2) + 1), (h // 2 - 1, w // 2 - 1)):
                        ok &= own[np.ix_(np.clip(cy + ey, 0, H - 1), np.clip(cx + ex, 0, W - 1))] < oth[np.ix_(np.clip(cy + ey, 0, H - 1), np.clip(cx + ex, 0, W - 1))]
                cost = D + (0 if rot == 0 else 0.4)
                cost = np.where(ok & (D < limit), cost, np.inf)
            elif at:
                X, Y = np.meshgrid(cx, cy)
                cost = np.hypot(X - (at[0] - x0) * S, Y - (at[1] - y0) * S) / S + (0 if rot == 0 else 0.4)
                cost = np.where(cost < limit, cost, np.inf)
            else:
                X, Y = np.meshgrid(cx, cy)
                cost = np.minimum.reduce([X, Y, W - X, H - Y]) / S * 0.05 + (0 if rot == 0 else 3)
            cost = np.where(bad > 0, np.inf, cost + via * 0.05)
            k = np.unravel_index(np.argmin(cost), cost.shape)
            if np.isfinite(cost[k]) and (best is None or cost[k] < best[0]):
                best = (cost[k], t, q, k, w, h, int(via[k]))
        if best:
            c, t, q, (r, k), w, h, nv = best
            ox, oy = x0 + (k + 1) / S - q.GetX() / MM, y0 + (r + 1) / S - q.GetY() / MM
            t.SetPosition(pcbnew.VECTOR2I(int(round(ox * MM)), int(round(oy * MM))))
            b.Add(t)
            z = t.GetBoundingBox()
            i0, j0 = int((z.GetX() / MM - x0 - .2) * S), int((z.GetY() / MM - y0 - .2) * S)
            hard[max(0, j0):j0 + h + 4, max(0, i0):i0 + w + 4] = 1
            print(f'  {near or "":4} {text!r:26} {"B" if back else "F"} ({z.GetCenter().x / MM:.1f},{z.GetCenter().y / MM:.1f}) h={size} vias={nv} cout={c:.1f}')
            return t
    print('  !! pas de place pour', near, text)
    return None


print('==', name)
ok = True
for ref in PLUS_MINUS.get(name, []):
    f = fps[ref]
    for num, s in (('1', '+'), ('2', '-')):
        p = next(p for p in f.Pads() if p.GetNumber() == num).GetPosition()
        ok &= None is not place(s, f.IsFlipped(), at=(p.x / MM, p.y / MM), sizes=((1.5, 0.25), (1.2, 0.2)), limit=9, rots=(0,))
y, row = ROW.get(name, (0, []))
for ref in row:
    t = make(LABELS[name].pop(ref), fps[ref].IsFlipped(), 0.9, 0.15, 0)
    c = fps[ref].GetCourtyard(pcbnew.B_CrtYd).BBox().GetCenter()
    t.SetPosition(pcbnew.VECTOR2I(c.x, int(y * MM)))
    q, hard = t.GetBoundingBox(), OB[True][0]
    (i0, j0), (i1, j1) = (map(int, px(p)) for p in (q.GetOrigin(), q.GetEnd()))
    if hard[j0:j1, i0:i1].any():
        print('  !! place occupee', ref, hard[j0:j1, i0:i1].sum())
        ok = False
    hard[j0 - 2:j1 + 2, i0 - 2:i1 + 2] = 1
    b.Add(t)
for ref, txt in [*BUTTONS.get(name, {}).items(), *LABELS[name].items()]:
    ok &= None is not place(txt, fps[ref].IsFlipped(), near=ref, sizes=((1.0, 0.15), (0.9, 0.15), (0.8, 0.13)))
side = {'main': True, 'top': True, 'key': True, 'disp': True, 'thr': True, 'io': False}[name]
keep = []
for ref in MOVE_REF.get(name, []):
    t = place(ref, fps[ref].IsFlipped(), near=ref)
    ok &= t is not None
    if t:
        g = fps[ref].Reference()
        g.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); g.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        g.SetTextAngle(t.GetTextAngle()); g.SetPosition(t.GetPosition())
        g.SetTextSize(t.GetTextSize()); g.SetTextThickness(t.GetTextThickness())
        b.Remove(t); keep.append(t)
title = f'EELOO PAD {name.upper()} {VERSION[name]}'
ok &= any(None is not place(title, s, sizes=(z,)) for z in ((1.5, 0.25), (1.2, 0.18), (1.0, 0.15)) for s in (side, not side))
b.Save(dst)
sys.exit(0 if ok else 1)
