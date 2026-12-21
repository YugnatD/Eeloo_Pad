"""Placement view: F side and B side (seen from top) next to each other. args: board out.png [scale]"""
import sys, pcbnew
from pcbnew import ToMM as M
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]; S = float(sys.argv[3]) if len(sys.argv) > 3 else 8
b = pcbnew.LoadBoard(src)
bb = b.GetBoardEdgesBoundingBox(); x0, y0 = M(bb.GetLeft()) - 3, M(bb.GetTop()) - 3
W, H = int((M(bb.GetWidth()) + 6) * S), int((M(bb.GetHeight()) + 6) * S)
im = Image.new('RGB', (2 * W + 20, H + 24), (25, 25, 25)); d = ImageDraw.Draw(im)
for side, ox, lay, cu, name in ((0, 0, pcbnew.F_CrtYd, pcbnew.F_Cu, 'F (dessus, sous l ecran)'),
                                (1, W + 20, pcbnew.B_CrtYd, pcbnew.B_Cu, 'B (dos, vu de dessus)')):
    P = lambda x, y: (ox + (x - x0) * S, 24 + (y - y0) * S)
    d.text((ox + 4, 4), name, fill=(230, 230, 230))
    for g in b.GetDrawings():          # board outline (Edge.Cuts segments)
        if g.GetLayer() == pcbnew.Edge_Cuts and g.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            d.line([P(M(g.GetStart().x), M(g.GetStart().y)), P(M(g.GetEnd().x), M(g.GetEnd().y))], fill=(220, 200, 60))
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() != cu: continue
        d.line([P(M(t.GetStart().x), M(t.GetStart().y)), P(M(t.GetEnd().x), M(t.GetEnd().y))],
               fill=(200, 70, 70) if side == 0 else (70, 120, 230), width=max(1, int(M(t.GetWidth()) * S)))
    for f in b.GetFootprints():
        mine = (f.IsFlipped() == bool(side))
        for p in f.Pads():
            if not (p.IsOnLayer(cu)): continue
            pb = p.GetBoundingBox(); th = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
            col = (150, 150, 150) if mine else (90, 90, 90)
            if th and not mine: col = (160, 90, 160)
            d.rectangle([P(M(pb.GetLeft()), M(pb.GetTop())), P(M(pb.GetRight()), M(pb.GetBottom()))], outline=col)
        if not mine: continue
        c = f.GetCourtyard(lay).BBox()
        if c.GetWidth():
            d.rectangle([P(M(c.GetLeft()), M(c.GetTop())), P(M(c.GetRight()), M(c.GetBottom()))], outline=(60, 200, 120))
        x, y = M(f.GetPosition().x), M(f.GetPosition().y)
        d.text(P(x - 2, y - 1.5), f.GetReference(), fill=(255, 255, 255))
im.save(out)
