#!/bin/bash
# RP2040 block routing of the v2 main board (after route_hub.sh).
# usage: route_rp2040.sh <in.kicad_pcb (hub routed)> <v1 Eeloo_Pad.kicad_pcb copy> <workdir>  -> <workdir>/rp2040.kicad_pcb
set -e
IN=$1; V1=$2; W=$3; T=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$W"; cd "$W"
F='Debug|GetWidth|assert'
py() { python3 -I "$@" 2>&1 | grep -Ev "$F" || true; }
U=/control_module/uC1
export ALLOWFAIL=1 INC=1 HW=1.0 TC=3 DP=2

# 1. internal nets: same relative placement as v1 (translation only) -> copy the fabricated v1 routing
py $T/copy_v1_tracks.py "$V1" "$IN" r1.kicad_pcb J13 -12,-11,10,12 $U/+1.1V +3.3V $U/QSPI_SCLK $U/QSPI_SD0 $U/QSPI_SD1 \
   $U/QSPI_SD2 $U/QSPI_SD3 $U/QSPI_SS 'Net-(J13-USB_DP)' 'Net-(J13-USB_DM)' $U/XIN $U/XOUT
py $T/rip_near.py r1.kicad_pcb r2.kicad_pcb +3.3V 0.03 137.445,114.595 142.645,127.595 133.845,118.195   # v1 stubs going nowhere

# 2. BOOT button
REGION=100,100,170,170 RES=0.05 py $T/route_nets.py r2.kicad_pcb r3.kicad_pcb 'Net-(R8-Pad2):0.25,0.2:30'

# 3. SWD / RUN to test points and RESET button: 0.4 mm pitch exits -> 0.15 mm, 0.02 grid aligned on the QFN pads
export REGION=110.01,110.01,150.01,160.01 RES=0.02 MARGIN=0
py $T/route_nets.py r3.kicad_pcb r4.kicad_pcb "$U/SWCLK:0.15:30"
KEEPOUT='135.35,129.3,136.4,130.4' py $T/route_nets.py r4.kicad_pcb r5.kicad_pcb "$U/SWD:0.15:30"     # keep its via off C18
py $T/route_nets.py r5.kicad_pcb rp2040.kicad_pcb "$U/RUN:0.15:30"
echo DONE "$W/rp2040.kicad_pcb"
