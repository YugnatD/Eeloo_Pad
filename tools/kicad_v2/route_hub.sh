#!/bin/bash
# USB / hub block routing of the v2 main board (after route_power.sh).
# usage: route_hub.sh <in.kicad_pcb (power routed)> <workdir>   -> <workdir>/hub.kicad_pcb
set -e
IN=$1; W=$2; T=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$W"; cd "$W"
F='Debug|GetWidth|assert'
py() { python3 -I "$@" 2>&1 | grep -Ev "$F" || true; }
export RES=0.05 MARGIN=0.02 ALLOWFAIL=1      # 0.5 mm pitch pads (CH334F, USB-C) need the fine grid

# 1. clear the hub area: v1 fragments of the broken nets + power tracks crossing it (never GND)
py $T/rip_box.py "$IN" h0.kicad_pcb 150,114,168,134 /USB_DP /USB_DM /HUB_V33 'Net-(F1-Pad1)' /VBUS /VBUS_USB
REGION=145,100,190,140 py $T/route_nets.py h0.kicad_pcb h1.kicad_pcb '/HUB_V33:0.3,0.25,0.2'

# 2. hand-drawn: USB-C escapes (v1 pattern: DM bridge behind the pads, DP joined outside), VBUS bridge on F under J1,
#    upstream pair J1 -> U9 (0.5 mm pitch, orthogonal), U9 flow-through, U9 -> U8 with one via per line
py $T/add_tracks.py h1.kicad_pcb h2.kicad_pcb \
 "/USB_DP|B|0.2|171.75,108.09;171.75,110.2" "/USB_DP|B|0.2|172.75,108.09;172.75,109.2;171.75,110.2" \
 "/USB_DM|B|0.2|172.25,108.09;172.25,107.1;171.25,107.1;171.25,110.2" \
 "/CC1|B|0.2|170.75,108.09;170.75,109.5" "/CC2|B|0.2|173.75,108.09;173.75,109.5" \
 "Net-(F1-Pad1)|B|0.5|174.4,108.09;174.4,109.28,v" "Net-(F1-Pad1)|B|0.5|169.6,108.09;169.6,109.25,v" \
 "Net-(F1-Pad1)|F|0.5|174.4,109.28;174.4,108.68;173.95,108.23;170.05,108.23;169.6,108.68;169.6,109.25" \
 "/USB_DM|B|0.2|171.25,110.2;171.25,119.1;170.75,119.6;161.35,119.6;160.85,120.1;160.85,123.93" \
 "/USB_DP|B|0.2|171.75,110.2;171.75,119.31;170.96,120.1;163.25,120.1;162.75,120.6;162.75,123.93" \
 "/USB_DM|F|0.2|158.93,125.63;159.5,125.63;160.0,126.13;160.0,126.2,v" "/USB_DM|B|0.2|160.0,126.2;160.85,126.2" "/USB_DM|B|0.2|160.85,123.93;160.85,126.21" \
 "/USB_DP|F|0.2|158.93,125.13;159.6,125.13;159.8,125.33;162.9,125.33;163.1,125.53;163.1,128.0,v" "/USB_DP|B|0.2|163.1,128.0;162.75,127.65;162.75,126.21" "/USB_DP|B|0.2|162.75,123.93;162.75,126.21" \
 "/USB1_DM|F|0.2|129.71,180.38;131.99,180.38" "/USB1_DP|F|0.2|129.71,182.28;131.99,182.28"

# 3. hub power and CC (Q2 is DNP: USB-C VBUS / VBUS_USB carry almost nothing -> thinner)
export INC=1 HW=1.0 TC=3 DP=2
REGION=140,100,195,155 py $T/route_nets.py h2.kicad_pcb h3.kicad_pcb '/VBUS:0.8,0.6,0.4,0.3:20' '/CC2:0.25,0.2' '/CC1:0.25,0.2' \
   'Net-(F1-Pad1):0.5,0.4,0.3:20' '/VBUS_USB:0.4,0.3:20'
REGION=140,100,195,155 py $T/route_nets.py h3.kicad_pcb h4.kicad_pcb '/VBUS:0.8,0.6,0.4,0.3:20'

# 4. downstream: USB2 -> RP2040 (R11/R12), USB1 -> ESP32-P4 header + U11 (DP first so DM follows it)
REGION=100,100,200,200 py $T/route_nets.py h4.kicad_pcb h5.kicad_pcb '/USB2_DM:0.2:40' '/USB2_DP:0.2:40'
DP=3 REGION=100,100,200,200 py $T/route_nets.py h5.kicad_pcb hub.kicad_pcb '/USB1_DP:0.2:60' '/USB1_DM:0.2:60'
echo DONE "$W/hub.kicad_pcb"
