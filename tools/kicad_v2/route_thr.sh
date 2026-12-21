#!/bin/bash
# Routing of the v2 throttle board (kicad_v2/thr), reproducible end to end.
# usage: route_thr.sh <thr netlist (kicad-cli sch export netlist)> <workdir>   -> <workdir>/p0.kicad_pcb (placement),
#        b1.kicad_pcb (block 1), b2.kicad_pcb (block 2)
set -e
NET=$(realpath "$1"); W=$2; T=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$T/../.." && pwd)
mkdir -p "$W"; cd "$W"
F='Debug|GetWidth|assert'
py() { python3 -I "$@" 2>&1 | grep -Ev "$F" | grep -v '^   +' || true; }

# 0. placement (RV1 at its v1 position, J26 on B under the slider, 3 M3 holes on the left strip)
py $T/make_thr_pcb.py "$ROOT" "$NET" p0.kicad_pcb

# 1. block 1 - +3.3V and THROTTLE_IN on B.Cu, 0.3 mm, hand-drawn (GND comes with the planes in block 2)
#    +3.3V: the 3 pin-3 pads (ALPS / Bourns) at the top end, lane x 35.7 between the mounting tabs, through the
#           0.85 mm gap between the bottom pads 34.45 (wiper) and 36.95 (GND), right of the 34.95 wiper pad, J26.1
#    THROTTLE_IN: the 3 pin-2 pads (link above the GND pad 31.95 as in v1), then J26.2
py $T/add_tracks.py p0.kicad_pcb b1.kicad_pcb \
  '+3.3V|B|0.3|31.45,122.15;31.95,123.9;36.95,123.9;35.7,125.15;35.7,194.4;36.25,195.0;36.25,197.6;35.7,198.15;35.7,199.69' \
  '/THROTTLE_IN|B|0.3|29.45,193.9;30.85,192.5;33.05,192.5;34.45,193.9;34.95,195.65;33.2,197.4;33.2,199.69'

# 2. block 2 - GND planes F + B (clearance 0.2, min width 0.25), stitching vias where both fills exist, kicad-cli fill
#    (zone fill needs the project file next to the board: same basename .kicad_pro)
refill() { cp "$ROOT/kicad_v2/thr/thr.kicad_pro" "${1%.kicad_pcb}.kicad_pro"
           kicad-cli pcb drc --refill-zones --save-board -o /dev/null "$1" >/dev/null 2>&1 || true; }
py $T/add_gnd_zones.py b1.kicad_pcb z0.kicad_pcb 0.2 0.25; refill z0.kicad_pcb
py $T/gnd_stitch.py z0.kicad_pcb z1.kicad_pcb 5                                   # whole board, 5 mm grid
# GND pad 36.95,193.9 (bottom right): B spokes blocked by the +3.3V track -> short B stub to the plane at the edge
py $T/add_tracks.py z1.kicad_pcb b2.kicad_pcb 'GND|B|0.3|36.95,193.9;38.6,193.9'
refill b2.kicad_pcb
echo DONE "$W/b2.kicad_pcb"
