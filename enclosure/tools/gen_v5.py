#!/usr/bin/env python3
"""Stage v5 of the enclosure (SolidCraft batch JSON): case adapted to the real screen module, Waveshare ESP32-P4-WIFI6-Touch-LCD-4C
(round case dia. 126 x 6, four M4 rear bosses), 8 mm M4 spacers + 0.5 mm washers.
Run on a copy of the v4 .sc.  Frame: X = x_kicad, Y = -y_kicad, Z = 0 front face of the panel.  Feature ids = ids of the v4 design."""
import json, os
B = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(B, 'build', 'v5_changes.json')
add = lambda n, e, c: {"command": "parameters.add", "params": {"name": n, "expression": e, "comment": c}}
chg = lambda n, e: {"command": "parameters.change", "params": {"name": n, "expression": e}}
ed = lambda f, **k: {"command": "timeline.edit", "params": {"feature": f, "set": k}}
def cyl(n, base, d, h, op, target=None, body=None):
    p = {"name": n, "diameter": d, "height": h, "base": base, "operation": op}
    if target: p["targets"] = [target]
    if body: p["body_name"] = body
    return {"command": "solid.cylinder", "params": p}
CX, CY = "150 mm + main_dx", "-(150 mm + main_dy)"
s = [add("scr_case", "126 mm", "diametre du boitier rond du module 4C"),
     add("scr_clr", "0.8 mm", "jeu radial autour du module dans la poche"),
     add("scr_wclr", "1 mm", "jeu radial entre le module et le creux de la paroi du bas"),
     add("seam_b", "247 mm", "x du joint de la coque dans la moitie basse (hors de la poche ecran)"),
     chg("scr_open", "103 mm"), chg("scr_pocket", "scr_case + 2*scr_clr"), chg("scr_bezel", "3.63 mm"), chg("scr_off", "14.87 mm"),
     # ---- A. main board v2.6 (dia. 4.3 holes) ----
     {"command": "component.delete", "params": {"component": "MAIN"}},
     {"command": "file.insert_step", "params": {"path": os.path.abspath(os.path.join(B, 'boards', 'main_noscreen.step')), "flatten": True, "name": "MAIN",
                                                "matrix": [1, 0, 0, "main_dx", 0, 1, 0, "-main_dy", 0, 0, 1, "z_main - pcb_t"]}},
     # ---- B. proxy of the 4C module (module frame: z = z_main + scr_off) ----
     ed(352, base=[CX, CY, "z_main + scr_off - 2.37 mm"], height="6 mm", radius="scr_case/2"),
     ed(353, corner=[CX, CY + " - 4.5 mm", "z_main + scr_off - 6.87 mm"], height="9.2 mm"),        # -11.47 .. -2.27 (touches the case)
     ed(354, corner=[CX + " + 37.145 mm", CY + " + 3.5 mm", "z_main + scr_off - 8.375 mm"])]
for f in (565, 566): 
    x = "112.5 mm" if f == 565 else "187.5 mm"
    s.append(ed(f, base=[f"{x} + main_dx", "-(187.5 mm + main_dy)", "z_main + scr_off - 11.6 mm"], height="5.23 mm", radius="5.05 mm"))
for k, (dx, dy) in enumerate([(-37.5, -37.5), (37.5, -37.5), (-37.5, 37.5), (37.5, 37.5)]):
    x, y = f"150 mm + main_dx + ({dx} mm)", f"-(150 mm + main_dy + ({dy} mm))"
    s += [cyl(f"ScrBoss{k+1}", [x, y, "z_main + scr_off - 6.37 mm"], "7.12 mm", "4.1 mm", "join", "ScreenModule_simpl"),
          ed(538 + 2*k, base=[x, y, "z_main"], height="scr_off - 6.37 mm", radius="4 mm"),                 # washer 0.5 + spacer 8, dia. 8 max
          ed(539 + 2*k, base=[x, y, "z_main - pcb_t - 4 mm"], height="4 mm", radius="3.5 mm")]              # M4 cylinder head
# ---- C. shell seam: down through the WinBR window opening, then x = seam_b, clear of the pocket; every pin along x ----
s += [{"command": "sketch.move_points", "params": {"sketch": 346, "moves": [
        {"point": "l1.end", "to": [229.3, -98]}, {"point": "l2.end", "to": [238, -98]}, {"point": "l3.end", "to": [238, -106]},
        {"point": "l4.end", "to": [247, -106]}, {"point": "l5.end", "to": [247, -246]}]}}]
for f, x, y in ((399, "229.3 mm", 83), (400, "seam_b", 120), (401, "seam_b", 150), (402, "seam_b", 218)):
    s.append(ed(f, base=[f"{x} - 4 mm", f"-{y} mm", "-T/2"], axis=[1, 0, 0], height="8 mm"))
L, Rr = "seam_b - 9 mm", "seam_b + 9 mm"
s += [ed(383, corner=[L, "-(iy1 - pad_t/2) - 0.5 mm", "-30 mm"]), ed(384, corner=[Rr, "-(iy1 - pad_t/2) - 0.5 mm", "-30 mm"]),
      ed(386, corner=["seam_b", "-(iy1 - pad_t - splice_t/2)", "-30 mm"]),
      ed(391, base=[L, "-(iy1 - pad_t)", "-30 mm"]), ed(392, base=[L, "-(iy1 - pad_t - splice_t - 1 mm)", "-30 mm"]),
      ed(393, base=[Rr, "-(iy1 - pad_t)", "-30 mm"]), ed(394, base=[Rr, "-(iy1 - pad_t - splice_t - 1 mm)", "-30 mm"])]
for f, z in ((396, "-10 mm"), (398, "-45 mm"), (580, "-10 mm"), (594, "-45 mm")):
    s.append(ed(f, base=["seam_b - 4 mm", "-(iy1 + wall/2 - pin_pad/2)", z]))
for f, x, xn in ((520, L, 238), (523, Rr, 256)):
    s += [ed(f, corner=[x, "-(iy1 - (pad_t)/2 + 0.5 mm/2)", "-30 mm + pad_h/2 + (pad_t)/2 - 1 mm/2"]), ed(f+1, edges=[[xn, -233.6, -17.0]])]
for f, sg, z, ze in ((574, "-", "-10 mm", -6.7), (577, "+", "-10 mm", -6.7), (588, "-", "-45 mm", -41.7), (591, "+", "-45 mm", -41.7)):
    s += [ed(f, corner=[f"seam_b {sg} 2.5 mm", "-(iy1 - (pin_pad)/2 + 0.5 mm/2)", f"{z} + 2.1 mm + (pin_pad)/2 - 4.2 mm/2"]),
          ed(f+1, edges=[[247 + (2.5 if sg == "+" else -2.5), -238.4, ze]])]
# ---- D. panel ribs out of the way of the disc and of the new seam ----
RZ = "-(T + rib_h/2) + 0.5 mm"
s += [ed(376, corner=[115, -178, RZ]), ed(377, corner=["seam_b + 3 mm", -178, RZ]),
      ed(370, corner=[79, -125, RZ], length="72"), ed(372, corner=[79, -190, RZ], length="72"), ed(373, corner=[65, -230, RZ], length="100"),
      ed(371, corner=[285, -125, RZ], length="70")]
# ---- E. recess inside the bottom wall (the disc comes to 0.43 mm of it), 45 deg end so that it prints without support ----
s += [cyl("WallRecess", [CX, CY, "-T - 9 mm"], "scr_case + 2*scr_wclr", "9 mm", "new", body="WallRecess"),
      {"command": "solid.chamfer", "params": {"name": "WallRecess_slope", "body": "WallRecess", "edges": [[181.36, -(176.17 + 64), -13.0]], "distance": "1 mm"}},
      {"command": "solid.combine", "params": {"name": "WallRecess_cut", "target": "FrontL", "tools": ["WallRecess"], "operation": "cut"}}]
if __name__ == '__main__':
    json.dump({"commands": s}, open(OUT, 'w'), indent=1); print(len(s))
