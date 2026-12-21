#!/usr/bin/env python3
"""Stage v2 of the Eeloo Pad enclosure (SolidCraft batch JSON): simplified screen module, J45 VH header + keep-outs,
panel connectors, panel ribs, splice pads/plates + alignment pin holes, back-cover lip / feet / vent.
Frame: X = x_kicad, Y = -y_kicad, Z = 0 front face of the panel."""
import json, os
OUT = os.path.join(os.path.dirname(__file__), '..', 'build')
def P(name, expr): return {"command": "parameters.add", "params": {"name": name, "expression": expr}}
def box(name, c, s, op, target=None, body=None):
    p = {"name": name, "length": s[0], "width": s[1], "height": s[2], "center": c, "operation": op}
    if target: p["targets"] = target if isinstance(target, list) else [target]
    if body: p["body_name"] = body
    return {"command": "solid.box", "params": p}
def cyl(name, base, d, h, op, target=None, body=None, axis=None):
    p = {"name": name, "diameter": d, "height": h, "base": base, "operation": op}
    if target: p["targets"] = target if isinstance(target, list) else [target]
    if body: p["body_name"] = body
    if axis: p["axis"] = axis
    return {"command": "solid.cylinder", "params": p}
def kbox(name, x0, y0, x1, y1, zc, h, op, target=None, body=None):
    """box from kicad x/y extents (numbers) and a z centre/height (expressions)"""
    return box(name, [round((x0+x1)/2, 3), round(-(y0+y1)/2, 3), zc], [round(x1-x0, 3), round(y1-y0, 3), h], op, target, body)

s = [P("vh_h", "11.5 mm"), P("vh_ko", "15 mm"), P("rib_t", "1.8 mm"), P("rib_h", "7 mm"),
     P("lip_w", "2 mm"), P("lip_h", "3 mm"), P("lip_clr", "0.3 mm"), P("foot_d", "12 mm"), P("foot_dp", "1 mm"),
     P("pad_t", "6 mm"), P("pad_h", "14 mm"), P("splice_t", "3 mm"), P("pin_d", "1.9 mm")]

# ---- A. simplified Waveshare 3.4C module (from its STEP: case Ø115 z -5.85..3.75, rear plate 85.5x65 z -11.35..-3.75, USB-A) ----
cx, cy, z0 = "150 mm + main_dx", "-(150 mm + main_dy)", "z_main + scr_off"
s += [cyl("ScrCase", [cx, cy, f"{z0} - 5.85 mm"], "115 mm", "9.6 mm", "new", body="ScreenModule_simpl"),
      box("ScrRear", [cx, f"{cy} - 4.5 mm", f"{z0} - 7.55 mm"], ["85.5 mm", "65 mm", "7.6 mm"], "join", "ScreenModule_simpl"),
      box("ScrUSBA", [f"{cx} + 37.145 mm", f"{cy} + 3.5 mm", f"{z0} - 8.255 mm"], ["12.23 mm", "13.1 mm", "6.99 mm"], "join", "ScreenModule_simpl"),
      # main-board 2x20 male header (part of U10 footprint), up to the module rear plate
      box("J8hdr", ["139.74 mm + main_dx", "-(174.47 mm + main_dy)", "z_main - 0.0525 mm"], ["50.8 mm", "5.08 mm", "5.905 mm"], "new", body="J8_2x20_header_proxy")]

# ---- B. J45 = JST VH B2P-VH vertical on B.Cu (no 3D model): body + 15 mm keep-out for VHR-2N housing + wire bend ----
vx0, vx1, vy0, vy1 = 186.1, 195.4, 167.8, 177.3   # footprint bbox, main-board coords
s += [box("VH_J45", [f"{(vx0+vx1)/2} mm + main_dx", f"-({(vy0+vy1)/2} mm + main_dy)", "z_main - pcb_t - vh_h/2"], [f"{vx1-vx0} mm", f"{vy1-vy0} mm", "vh_h"], "new", body="J45_VH_header"),
      box("KO_VH", [f"{(vx0+vx1)/2} mm + main_dx", f"-({(vy0+vy1)/2} mm + main_dy)", "z_main - pcb_t - vh_h - vh_ko/2"], [f"{vx1-vx0} mm", f"{vy1-vy0} mm", "vh_ko"], "new", body="KO_DC_wire")]
# wire corridor 8 x 8 mm from the VH housing to the panel jack (top wall, x = dc_x), at Z -44
s += [kbox("KO_W1", 222, 194, 249, 202, "-44 mm", "8 mm", "join", "KO_DC_wire"),
      kbox("KO_W2", 241, 40, 249, 202, "-44 mm", "8 mm", "join", "KO_DC_wire"),
      kbox("KO_W3", 241, 37, 262, 45, "-39.5 mm", "17 mm", "join", "KO_DC_wire")]
# USB-C plug + cable corridor from J1 (mouth at the main-board top edge) towards the top wall
s += [kbox("KO_USB", 197, 45, 210, 126, "-24.5 mm", "9 mm", "new", body="KO_USB_cable")]

# ---- C. panel-mount parts in the top wall (outer face Y = -(iy0 - wall), inner Y = -iy0) ----
s += [cyl("DCflange", ["dc_x", "-(iy0 - wall)", "-port_z"], "15 mm", "2 mm", "new", body="DC_panel_jack_M12", axis=[0, 1, 0]),
      cyl("DCthread", ["dc_x", "-(iy0 - wall)", "-port_z"], "12 mm", "wall", "join", "DC_panel_jack_M12", axis=[0, -1, 0]),
      cyl("DCnut", ["dc_x", "-iy0", "-port_z"], "17 mm", "2.5 mm", "join", "DC_panel_jack_M12", axis=[0, -1, 0]),
      cyl("DCbody", ["dc_x", "-iy0 - 2.5 mm", "-port_z"], "11 mm", "15.5 mm", "join", "DC_panel_jack_M12", axis=[0, -1, 0]),
      box("USBext", ["usb_x", "-(iy0 + 11 mm)", "-port_z"], ["30 mm", "22 mm", "11 mm"], "new", body="USBC_panel_extension"),
      box("USBflange", ["usb_x", "-(iy0 - wall - 0.75 mm)", "-port_z"], ["36 mm", "1.5 mm", "11 mm"], "new", body="USBC_panel_ext_flange")]

# ---- D. stiffening ribs on the back of the panel (only where no board / part is behind) ----
zr, hr = "-(T + rib_h/2) + 0.5 mm", "rib_h + 1 mm"
H = [("RibH1", 15.0, 121.0, 80.5, "FrontL"), ("RibH2", 230.5, 368.5, 80.5, "FrontR"), ("RibH3", 43.0, 120.0, 125.0, "FrontL"),
     ("RibH4", 243.0, 320.0, 125.0, "FrontR"), ("RibH5", 43.0, 120.0, 190.0, "FrontL"), ("RibH6", 15.0, 120.0, 230.0, "FrontL")]
V = [("RibV1a", 43.0, 116.0, 145.0, "FrontL"), ("RibV1b", 43.0, 172.0, 240.0, "FrontL"), ("RibV2", 120.0, 116.0, 240.0, "FrontL"),
     ("RibV3", 245.0, 116.0, 240.0, "FrontR"), ("RibV4", 320.0, 52.5, 240.0, "FrontR"), ("RibV5", 275.0, 52.5, 88.0, "FrontR"),
     ("RibV6", 38.0, 52.5, 114.0, "FrontL")]
for n, x0, x1, y, t in H:
    s.append(box(n, [round((x0+x1)/2, 3), -y, zr], [x1-x0, "rib_t", hr], "join", t))
for n, x, y0, y1, t in V:
    s.append(box(n, [x, round(-(y0+y1)/2, 3), zr], ["rib_t", y1-y0, hr], "join", t))

# ---- E. joining the two front shells: pads with M3 inserts on the inside walls + splice plates + pin holes ----
zp = "-30 mm"
# top wall (inner face Y = -iy0), seam at x = 229.3 ; bottom wall (inner face Y = -iy1), seam at x = 242
for n, x0, x1, t in [("PadT1", 213.3, 227.3, "FrontL"), ("PadT2", 231.3, 245.3, "FrontR")]:
    s.append(box(n, [round((x0+x1)/2, 3), "-(iy0 + pad_t/2) + 0.5 mm", zp], [x1-x0, "pad_t + 1 mm", "pad_h"], "join", t))
for n, x0, x1, t in [("PadB1", 226.0, 240.0, "FrontL"), ("PadB2", 244.0, 258.0, "FrontR")]:
    s.append(box(n, [round((x0+x1)/2, 3), "-(iy1 - pad_t/2) - 0.5 mm", zp], [x1-x0, "pad_t + 1 mm", "pad_h"], "join", t))
s += [box("SpliceTop", [229.3, "-(iy0 + pad_t + splice_t/2)", zp], ["32 mm", "splice_t", "pad_h"], "new", body="Splice_Top"),
      box("SpliceBot", [242.0, "-(iy1 - pad_t - splice_t/2)", zp], ["32 mm", "splice_t", "pad_h"], "new", body="Splice_Bottom")]
for k, (x, t) in enumerate([(220.3, "FrontL"), (238.3, "FrontR")]):
    s.append(cyl(f"InsT{k+1}", [x, "-(iy0 + pad_t)", zp], "ins_d", "5 mm", "cut", t, axis=[0, 1, 0]))
    s.append(cyl(f"SpT{k+1}", [x, "-(iy0 + pad_t + splice_t + 1 mm)", zp], "m3_clr", "splice_t + 2 mm", "cut", "Splice_Top", axis=[0, 1, 0]))
for k, (x, t) in enumerate([(233.0, "FrontL"), (251.0, "FrontR")]):
    s.append(cyl(f"InsB{k+1}", [x, "-(iy1 - pad_t)", zp], "ins_d", "5 mm", "cut", t, axis=[0, -1, 0]))
    s.append(cyl(f"SpB{k+1}", [x, "-(iy1 - pad_t - splice_t - 1 mm)", zp], "m3_clr", "splice_t + 2 mm", "cut", "Splice_Bottom", axis=[0, -1, 0]))
# alignment pins (1.75 mm filament, holes Ø1.9, 4 mm each side) across the seam faces
for k, z in enumerate(["-10 mm", "-45 mm"]):
    s.append(cyl(f"PinTopWall{k+1}", ["229.3 mm - 4 mm", "-(iy0 - wall/2)", z], "pin_d", "8 mm", "cut", ["FrontL", "FrontR"], axis=[1, 0, 0]))
    s.append(cyl(f"PinBotWall{k+1}", ["242 mm - 4 mm", "-(iy1 + wall/2)", z], "pin_d", "8 mm", "cut", ["FrontL", "FrontR"], axis=[1, 0, 0]))
for k, x in enumerate([185.0, 215.0]):
    s.append(cyl(f"PinPanel88_{k+1}", [x, "-85 mm", "-T/2"], "pin_d", "6 mm", "cut", ["FrontL", "FrontR"], axis=[0, -1, 0]))
for k, x in enumerate([210.0, 235.0]):
    s.append(cyl(f"PinPanel116_{k+1}", [x, "-112.5 mm", "-T/2"], "pin_d", "8 mm", "cut", ["FrontL", "FrontR"], axis=[0, -1, 0]))
json.dump({"commands": s}, open(os.path.join(OUT, 'v2_stage1.json'), 'w'), indent=1)

# ---- F. back cover: centring lip, feet recesses, vent slots ----
b = [{"command": "sketch.create", "params": {"plane": "XY", "offset": "-D", "name": "LipSk"}},
     {"command": "sketch.rectangle.rounded", "params": {"p0": ["ix0 + lip_clr", "-(iy1 - lip_clr)"], "p1": ["ix1 - lip_clr", "-(iy0 + lip_clr)"], "radius": "r_out - wall - lip_clr"}},
     {"command": "sketch.rectangle.rounded", "params": {"p0": ["ix0 + lip_clr + lip_w", "-(iy1 - lip_clr - lip_w)"], "p1": ["ix1 - lip_clr - lip_w", "-(iy0 + lip_clr + lip_w)"], "radius": "0.5 mm"}},
     {"command": "sketch.finish", "params": {}},
     {"command": "solid.extrude", "params": {"distance": "lip_h", "name": "LipRing", "body_name": "Lip", "operation": "new"}}]
BB = []
for x in ("ix0 + 3.5 mm", "ix1 - 3.5 mm"):
    for y in ("iy0 + 3.5 mm", "iy1 - 3.5 mm"):
        BB.append((x, y))
for x in (100, 180, 200, 280):
    BB.append((f"{x} mm", "iy0 + 3.5 mm"))
for x in (100, 180, 200, 300):
    BB.append((f"{x} mm", "iy1 - 3.5 mm"))
BB += [("ix0 + 3.5 mm", "128 mm"), ("ix1 - 3.5 mm", "128 mm")]
for i, (x, y) in enumerate(BB):
    b.append(cyl(f"LipBossClr{i+1}", [x, f"-({y})", "-D - 1 mm"], "bb_d + 1 mm", "lip_h + 2 mm", "cut", "Lip"))
b += [{"command": "solid.split_body", "params": {"body": "Lip", "plane": {"origin": ["back_seam_x", 0, 0], "normal": [1, 0, 0]}, "body_name": "Lip2", "name": "LipSplit"}}]
# (ring + split approach replaced: lip written as straight segments by the inline script, see README)

c = []
for k, (x, y, t) in enumerate([(32.5, 34.0, "BackL"), (32.5, 222.6, "BackL"), (351.0, 34.0, "BackR"), (351.0, 222.6, "BackR")]):
    c.append(cyl(f"Foot{k+1}", [x, -y, "-(D + Tb) - 1 mm"], "foot_d", "foot_dp + 1 mm", "cut", t))
for k in range(6):   # vent slots over U12 / L2 (buck), main-board coords 179..196 x 124..134 + offset
    x = 207.5 + 5*k
    c.append(kbox(f"Vent{k+1}", x - 1.25, 145.0, x + 1.25, 166.0, "-(D + Tb/2)", "Tb + 2 mm", "cut", "BackR"))
json.dump({"commands": c}, open(os.path.join(OUT, 'v2_stage3_back.json'), 'w'), indent=1)
print(len(s), len(b), len(c))

# ---- F'. centring lip as straight segments between the back-cover bosses (|x - boss| >= 5 mm), joined to BackL / BackR ----
zc, h = "-D + lip_h/2 - 0.5 mm", "lip_h + 1 mm"
lip = []
def seg(n, cx, cy, lx, ly, t):
    lip.append({"command": "solid.box", "params": {"name": n, "length": lx, "width": ly, "height": h, "center": [cx, cy, zc], "operation": "join", "targets": [t]}})
yt, yb = "-(iy0 + lip_clr + lip_w/2)", "-(iy1 - lip_clr - lip_w/2)"
xl, xr = "ix0 + lip_clr + lip_w/2", "ix1 - lip_clr - lip_w/2"
for i, (a, bb, t) in enumerate([(24, 95, "BackL"), (105, 175, "BackL"), (205, 275, "BackR"), (285, 359.5, "BackR")]):
    seg(f"LipTop{i+1}", (a+bb)/2, yt, bb-a, "lip_w", t)
for i, (a, bb, t) in enumerate([(24, 95, "BackL"), (105, 175, "BackL"), (205, 295, "BackR"), (305, 359.5, "BackR")]):
    seg(f"LipBot{i+1}", (a+bb)/2, yb, bb-a, "lip_w", t)
for i, (a, bb) in enumerate([(25.5, 123), (133, 231.1)]):
    seg(f"LipLeft{i+1}", xl, -(a+bb)/2, "lip_w", bb-a, "BackL")
    seg(f"LipRight{i+1}", xr, -(a+bb)/2, "lip_w", bb-a, "BackR")
json.dump({"commands": lip}, open(os.path.join(OUT, 'v2_stage2_lip.json'), 'w'), indent=1)
