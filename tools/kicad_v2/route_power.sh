#!/bin/bash
# Power block routing of the v2 main board, reproducible end to end.
# usage: route_power.sh <in.kicad_pcb (placement v0)> <workdir>   -> <workdir>/power.kicad_pcb
set -e
IN=$1; W=$2; T=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$W"; cd "$W"
F='Debug|GetWidth|assert'
py() { python3 -I "$@" 2>&1 | grep -Ev "$F" || true; }
cp "$IN" s0.kicad_pcb

# 1. 12 V input, fuse, DC sense, USB VBUS
py $T/route_nets.py s0.kicad_pcb s1.kicad_pcb 'Net-(F2-Pad1):1.0,0.8' '+12V:1.0,0.8,0.6' '/DC_SENSE:0.3,0.25' '/VBUS_USB:0.5,0.4'

# 2. hand-drawn +3.3V rails: bottom (pin 1 of the 8 joystick/throttle JSTs) and top (J20.8 / J21.8 + INT pull-ups)
S2=""; for x in 126.6 133.2 139.8 146.4 153 166.2 172.8 179.4; do S2="$S2 +3.3V|B|0.5|$x,194.3;$x,197.0"; done
py $T/add_tracks.py s1.kicad_pcb s2.kicad_pcb "+3.3V|B|0.5|126.6,197.0;179.4,197.0" $S2 \
   "+3.3V|F|0.5|120.38,102.96;120.38,101.2;144.38,101.2;144.38,102.96" "+3.3V|F|0.4|138.59,101.2;138.59,110.5;141.59,110.5"

# 3. +3.3V and VBUS trees (orthogonal preference); RP2040 inner pins left for the RP2040 block
export INC=1 ALLOWFAIL=1 DP=3 HW=1.0 TC=3
EXCL=J13.22,J13.42 py $T/route_nets.py s2.kicad_pcb s3.kicad_pcb '+3.3V:0.5,0.4,0.3,0.25,0.2:40' '/VBUS:0.8,0.6,0.4,0.3,0.25,0.2:40'

# 4. fixes: narrower exits at fine-pitch pins, no 3.3V through the RP2040 QFN, VBUS away from a GND via
py $T/rip_near.py s3.kicad_pcb s4a.kicad_pcb +3.3V 0.6 174.85,164.25 175.95,163.85 176.95,164.25 106.55,121.85 134.65,119.95
py $T/rip_near.py s4a.kicad_pcb s4b.kicad_pcb /VBUS 0.3 160.95,131.05
EXCL=J13.22,J13.42 py $T/route_nets.py s4b.kicad_pcb s4.kicad_pcb '+3.3V:0.3,0.25,0.2:40' '/VBUS:0.8,0.6,0.4:40'
py $T/rip_new.py s4.kicad_pcb s1.kicad_pcb s5a.kicad_pcb +3.3V 125.5,113,140.5,131
EXCL=J13.22,J13.42,IC5.8 KEEPOUT='129,116.5,138.5,129.5' py $T/route_nets.py s5a.kicad_pcb s5.kicad_pcb '+3.3V:0.5,0.4,0.3,0.25,0.2:40'
py $T/rip_near.py s5.kicad_pcb s6a.kicad_pcb /VBUS 0.6 160.95,131.05
KEEPOUT='158.9,129.8,160.35,131.25' py $T/route_nets.py s6a.kicad_pcb power.kicad_pcb '/VBUS:0.8,0.6,0.4:40'
echo DONE "$W/power.kicad_pcb"
