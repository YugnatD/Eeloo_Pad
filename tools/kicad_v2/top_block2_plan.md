# Top board, block 2 (keys + I2C/INT/address): DONE, written 2026-12-13 (design notes kept for reference)

Block 3 (GND, route_top.sh -> b3) done in scratch; small block-2 retouches in top_ic.py (CTRL9 via 37.55, I2C 38.3/39.0,
IC8 supply via 40.0, J23.8 via +0.84).  Below: the original block-2 design notes.

State: kicad_v2/top/top.kicad_pcb = block 1 (approved). Nothing from block 2 has been written to the project.
top_lanes.py exists (F lanes to x 232, pitch 0.5) and has run cleanly in scratch, but the plan below changes it.

## Why the plan changed
- With the v1 pin map, IC2 gets 17 keys from both sides, and I2C must cross every key access, so it cannot be routed flat.
- Grid router: fails on 4 to 9 nets whatever the order.

## Proposal (needs user approval: schematic and firmware change)
New pin map in make_top_sch.py:
- P2 = {4 LIGHT, 5 BRAKE, 6 GEAR, 7 ORBIT_SURFACE, 8 SEA_EARTH, 9 CIBLE_ORBIT, 10 CTRL0, 11 CTRL1,
  13 CTRL9, 14 CTRL2, 15 CTRL7, 16 CTRL6, 17 CTRL5, 18 CTRL4, 19 CTRL3, 20 CTRL8}
  - All 16 inputs are used, so there are no tied pins on IC2. Guard the empty tie list in top_backbones.expander.
- P8 = {13 SAS, 14 RCS}; all other inputs stay tied to +3.3V.
- Firmware: 0x20 is fully remapped; 0x22 has only SAS (P10) and RCS (P11).

## Hand-routing geometry (mm)
**Left key lanes**
- F lanes: pitch 0.65, lane k at y = 37 + 0.65k.
- Staircase drop vias at x_k = 226.2 + 0.8(13 − k).
- From each via, B goes down to its level L_k = 42.3 + 0.5k, then right under IC2.
- CTRL8:
  - F: R41.2 → (244.0, 35.48) → (244.0, 38.9), via there.
  - B: down to 41.8, right to 249.03, then up to its via.
- Top-row vias at y 41.0 (A) / 40.0 (B), alternating: 249.03 A, 249.68 B, … 253.57 B (CTRL9, fed from above).
- Bottom-row vias at y 49.95 (A) / 50.85 (B), alternating from 248.38 A to 252.93 B.

**CTRL9**
- F: R42.2 → via (263.27, 37.3).
- B: left at y 37.3 to 253.57, down to via (253.57, 40.0).

**SAS**
- F: R31.2 → via (294.52, 37.1).
- B: left at y 37.1 to 276.0, down to via (276.0, 41.7).
- F: → (273.57, 41.7) → IC8.13.

**RCS**
- F: R32.2 → (313.57, 37.9) → via (299.6, 37.9).
- B: left at y 37.9 to 276.8, down to via (276.8, 40.9).
- F: → (272.93, 40.9) → IC8.14.

**I2C: SCL**
- B: J23.6 → (293, 41.3) → via (279.4, 41.3).
- F: up to y 38.7, left; stubs down at 267.73 (IC8.22) and at 247.72 (IC2.22).

**I2C: SDA**
- B: J23.5 → (291.73, 45) → (291.73, 42.0) → via (280.4, 42.0).
- F: up to y 38.0, left to 247.07, down to IC2.23.
- IC8 branch: via (266.7, 38.0), B to via (266.7, 40.6), then F to IC8.23.

**INT**
- IC2.1, F: up to 46.6 under the body, right to via (254.9, 46.6).
- B: right to via (265.5, 46.6); F from there to IC8.1.
- B onward: (265.5, 46.6) → (284.5, 46.6) → (286.1, 45) → (289.2, 45) → J23.7.

**Address A0**
- IC2, via (248.38, 40.2):
  - B: up to 38.0, left to 241.9, down to via (241.9, 40.75).
  - F: to R107.2.
- IC8, via (268.38, 40.4):
  - B: down to 41.5, left to via (261.9, 40.75).
  - F: to R160.2.

**Address A1 / A2 (F)**
- A1: pin 2 → y 49.4 → x 242.3 → R110.1.
- A2: pin 3 → y 50.2 → R112.1.
- IC8: the same, offset by +20 in x.

**Changes to block 1 objects (apply them in the block-2 script so block 1 stays identical)**
- J23.8 feed: B → F, plus a via at (290.46, 36.3).
- IC8 supply: move the via to (264.86, 39.6) with B from the bus; F only from 39.6 to 42.6.

## Order of work
1. Schematic, ERC, netlist.
2. route_top.sh up to b1; check the LED routing is unchanged.
3. Lanes and IC scripts.
4. DRC, image.
5. Ask the user before writing anything to the project.
