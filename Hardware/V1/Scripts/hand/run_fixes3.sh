#!/bin/sh
# MainBoardRouteSmall 23 (checker on 377dc68): the hand steps on 377dc68's board, in order. KiCad's bundled Python,
# at nice 20, from Hardware/V1, on the repo board with the repo's .kicad_pro beside it (restore it with
# git checkout after each save: pcbnew re-saves it). No router run.
#   sh Scripts/hand/run_fixes3.sh RobotBoardV1.kicad_pcb
set -e
B=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
S=$(cd "$(dirname "$0")/.." && pwd)
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
draw() { nice -n 20 $PY $S/hand/draw.py $B "$@"; }
# 1. BRAKE_PWR's three B.Cu joints out of J902.1 / J903.1 / J904.1 (1.00 mm, finding 1) to the 1.82 mm floor:
#    2.00 mm at J903 and J904; 1.90 mm at J902, where 2.00 mm came 0.25 mm from a GND via at (12.33, 26.88)
nice -n 20 $PY $S/hand/setw.py $B BRAKE_PWR B.Cu 2.0 10.775,37.875 10.775,49.475
nice -n 20 $PY $S/hand/setw.py $B BRAKE_PWR B.Cu 1.9 10.775,26.275
# 2. U202's 3V3 pour (finding 3): USB_3V3's via 0.27 mm south-east, and the pour band 0.80 mm wide (was 0.51)
nice -n 20 $PY $S/hand/mvvia.py $B USB_3V3 48.28,19.62 48.43,19.85
nice -n 20 $PY $S/hand/sw_pour.py $S $B 3V3 --w=0.80 --box=45.1,17.5,49.0,19.4
# 3. The pump driver (finding 6, the coordinator's call (b)): rip the local pump copper, move the parts
#    (board_route_move.py's NEW table has the same spots), and draw the gate loop and the local GND / GATE_12V
nice -n 20 $PY $S/hand/rip.py $B --nets=PUMP_GH,PUMP_GL "--box=34.5,64.2,37.2,64.6@PUMP_G" \
    "--box=40.5,63.5,47.0,68.0@GATE_12V" "--box=37.9,64.5,43.8,67.6@GND" "--box=43.4,62.5,43.8,62.9@GND" \
    "--box=46.2,62.8,46.4,62.9@GND"
nice -n 20 $PY $S/hand/place.py $B R1001=35.15,63.55,180 R1002=38.22,63.55,180 U1001=41.55,64.59,-90 \
    C1002=44.85,63.28,0 C1001=45.00,66.64,-90 D1001=43.50,70.85,0
draw PUMP_G F.Cu 0.4 32.58,64.67 37.395,64.67
draw PUMP_G F.Cu 0.4 34.325,64.67 34.325,63.6
draw PUMP_G F.Cu 0.4 37.395,64.67 37.395,63.6
draw PUMP_GH F.Cu 0.4 35.975,63.5 35.975,62.35 41.55,62.35 41.55,63.4
draw PUMP_GL F.Cu 0.4 39.045,63.5 40.6,63.5
draw GATE_12V F.Cu 0.4 42.5,63.4 44.075,63.4 44.075,64.9          # U1001.1 - C1002.1 - C1001.1, 0.40 mm (nit)
draw GATE_12V F.Cu 0.4 44.075,65.165 43.2,65.6 43.2,69.1 42.4,70.2  # C1001.1 - D1001.1
draw GATE_12V F.Cu 0.2 35.62,70.67 40.6,70.85                       # the 0.2 mm feed from the west, to D1001.1
draw GND F.Cu 0.4 40.6,65.8 40.6,67.25 --via=40.6,67.25,0.6,0.3
draw GND F.Cu 0.4 41.55,65.8 41.55,67.25 --via=41.55,67.25,0.6,0.3
draw GND F.Cu 0.4 45.3,68.4 45.3,70.2
draw GND F.Cu 0.4 46.0,68.115 47.05,68.115 --via=47.05,68.115,0.6,0.3
draw GND F.Cu 0.4 45.675,63.0 46.28,62.47
# 4. refill
nice -n 20 $PY $S/hand/refill.py $B $B
