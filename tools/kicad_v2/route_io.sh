#!/bin/bash
# I2C / connectors / ADC block of the v2 main board (after route_rp2040.sh).
# usage: route_io.sh <in.kicad_pcb (rp2040 routed)> <v1 Eeloo_Pad.kicad_pcb copy> <workdir>  -> <workdir>/io.kicad_pcb
set -e
IN=$1; V1=$2; W=$3; T=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$W"; cd "$W"
F='Debug|GetWidth|assert'
py() { python3 -I "$@" 2>&1 | grep -Ev "$F" | grep -v '^   +' || true; }
C=/control_module; U=$C/uC1
export ALLOWFAIL=1 INC=1 HW=1.0 TC=3 DP=3

# 1. analog lines protection column -> ADC, in IC4 pin order (middle first so no pin gets walled in), then local nets
A=""; for n in G_AXIS_X G_AXIS_Y G_AXIS_R D_AXIS_X D_AXIS_Y D_AXIS_R; do A="$A $C/JOY_${n}_IN:0.25,0.2"; done
REGION=100,100,200,200 RES=0.05 MARGIN=0.02 py $T/route_nets.py "$IN" o1.kicad_pcb \
  $C/JOY_D_AXIS_X:0.25,0.2:10 $C/JOY_D_AXIS_Y:0.25,0.2:10 $C/JOY_D_AXIS_R:0.25,0.2:10 $C/EXT1:0.25,0.2:10 $C/THROTTLE:0.25,0.2:10 \
  $C/JOY_G_AXIS_R:0.25,0.2:10 $C/JOY_G_AXIS_Y:0.25,0.2:10 $C/JOY_G_AXIS_X:0.25,0.2:10 \
  $C/THROTTLE_IN:0.25,0.2 $C/EXT1_IN:0.25,0.2 $A $C/JOY_BTN_D_IN:0.25,0.2 $C/JOY_BTN_G_IN:0.25,0.2 $C/STAGE_IN:0.25,0.2 \
  'Net-(IC4-A0):0.25,0.2' 'Net-(IC4-A1):0.25,0.2' 'Net-(IC6-EN):0.25,0.2' 'Net-(Q1-G):0.25,0.2' 'Net-(D7-A):0.6,0.5,0.4:30' \
  $C/LED_CTRL_50:0.25,0.2 $C/LED_DIN_TOP:0.25,0.2 $C/I2C1_SCL_50:0.25,0.2:20 $C/I2C1_SDA_50:0.25,0.2:20 \
  $C/LED_RET_TOP:0.25,0.2:20 $C/LED_RET_KEY:0.25,0.2:20

# 2. RP2040 GPIO: v1 QFN escapes (same relative placement); EXT1_INT excluded (its v1 escape crosses the v2 SWD)
py $T/copy_v1_tracks.py "$V1" o1.kicad_pcb o2.kicad_pcb J13 -5.5,-5.5,5.5,5.5 $C/I2C1_SCL_33 $C/I2C1_SDA_33 $C/I2C0_SCL_33 \
   $C/I2C0_SDA_33 $C/I2C_GPIO_EXT0_INT $C/LED_CTRL_33 $C/VIBRO_CTRL_33
REGION=100,100,200,200 RES=0.05 MARGIN=0.02 py $T/route_nets.py o2.kicad_pcb o3.kicad_pcb $C/I2C0_SCL_33:0.2,0.15:20 \
   $C/I2C0_SDA_33:0.2,0.15:20 $C/I2C_GPIO_EXT0_INT:0.2,0.15:20 $C/LED_CTRL_33:0.2,0.15:20 $C/VIBRO_CTRL_33:0.2,0.15:20

# 3. pins without usable escape: 0.02 grid aligned on the QFN pads.  SWD (rp2040 block) runs under pins 25-28:
#    take it out, route the GPIO first, put SWD back.  STAGE vias kept off the test points.
py $T/rip_box.py o3.kicad_pcb o4.kicad_pcb 100,100,200,200 $U/SWD
export RES=0.02 MARGIN=0 MAXEXP=3e7 HW=1.5
REGION=105.01,110.01,165.01,190.01 KEEPOUT='120.95,150.95,135.05,153.05' py $T/route_nets.py o4.kicad_pcb o5.kicad_pcb \
   $C/STAGE:0.15:20 $C/JOY_BTN_G:0.15:20 $C/JOY_BTN_D:0.15:20
REGION=100.01,100.01,160.01,160.01 py $T/route_nets.py o5.kicad_pcb o6a.kicad_pcb $C/I2C_GPIO_EXT1_INT:0.2,0.15:20 \
   $C/I2C1_SDA_33:0.2,0.15:20
REGION=100.01,100.01,160.01,160.01 MARGIN=0.02 py $T/route_nets.py o6a.kicad_pcb o6.kicad_pcb $C/I2C1_SCL_33:0.2,0.15:20  # starts from its v1 escape
REGION=110.01,110.01,150.01,160.01 KEEPOUT='135.35,129.3,136.4,130.4' py $T/route_nets.py o6.kicad_pcb o7.kicad_pcb $U/SWD:0.15:30

# 4. remove unused v1 escape stubs / one-layer vias on every routed net (never GND)
mapfile -t NETS < <(python3 -I -c "
import pcbnew; b = pcbnew.LoadBoard('o7.kicad_pcb')
print('\n'.join(sorted({t.GetNetname() for t in b.GetTracks()} - {'GND', ''})))" 2>/dev/null | grep -Ev "$F")
py $T/trim_dangling.py o7.kicad_pcb io.kicad_pcb "${NETS[@]}"
echo DONE "$W/io.kicad_pcb"
