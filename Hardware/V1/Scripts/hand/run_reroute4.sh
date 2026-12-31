#!/bin/sh
# MainBoardReroute4 (2026-12-31): the full four-layer re-route from cff772c's placement, in order. Run from a scratch
# folder holding cff772c's board as RobotBoardV1.kicad_pcb with the repo's .kicad_pro (25 netclass patterns) and
# .kicad_dru beside it (the DRCs here need the dru's courtyard and JLC rules). KiCad's bundled Python, nice 20.
#   sh run_reroute4.sh <Scripts dir> <089ce85 board>
set -e
S=$1; BASE=$2
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
F="swig/python\|assert\|debug: adding\|wxapp"
B=$PWD/RobotBoardV1.kicad_pcb
drc_repair() { nice -n 20 $K pcb drc --format json --severity-all -o $1.json $B >/dev/null 2>&1 || true
               nice -n 20 $PY $S/route_repair.py $B $1.json 2>&1 | grep -v -i "$F" | tail -2; }
# 1. Strip: 17,102 tracks, 2,162 vias and the 5 SWPOUR zones out; the base's 116 vias and 29 zones stay
nice -n 20 $PY $S/hand/strip.py $B $BASE
# 2. One full pass, with the safety list and JOINED's 28 first (7,279 s; 261 unconnected after)
nice -n 20 $PY $S/route_board.py --board=$B --passes=1 --small --first=$S/route_first_reroute4.txt 2>&1 | grep -v -i "$F" > route.log
# 3. DRC json and route_repair (took out a dangling 3V3 stub at C213 and one 3V3 clearance piece at U202)
drc_repair drc1
# 4. One --only run on the stuck nets that are on the first list, in joined_base.txt, or floored (73 nets,
#    stucknets.py; 1,943 s; 261 -> 253). --ripup isn't used: it only rips copper the same run drew.
nice -n 20 $PY $S/route_stuck.py $B stuck1.tsv 2>&1 | grep -v -i "$F" | tail -1
NETS=$(nice -n 20 $PY $S/hand/stucknets.py stuck1.tsv $S/joined_base.txt $S/route_first_reroute4.txt 2>/dev/null | tail -1)
nice -n 20 $PY $S/route_board.py --board=$B --passes=1 --small --only=$NETS 2>&1 | grep -v -i "$F" > only1.log
drc_repair drc2
# 5. The switch-node pours (run_fixes2 finish)
nice -n 20 $PY $S/hand/sw_pour.py $S $B BUCK_SW,TRK_SW,NVB_SW,AUX_SW
# 6. WIDTH: fix_widths on the two failing nets (3V3_BUCK joined at 0.51 mm; GATE_12V's re-route was put back)
nice -n 20 $PY $S/route_board.py --board=$B --passes=1 --small --fixw --only=3V3_BUCK,GATE_12V 2>&1 | grep -v -i "$F" > fixw1.log
# 7. GATE_12V's 0.20 mm feed from Q906.2 east to the via at (33.93, 71.83): the router's stair-step pieces overlapped
#    into small loops (WIDTH holds loops to 0.40 mm, and 0.40 mm there breaks clearance to Q906.3, F1001 and the
#    SW_24V / PUMP_PWR pours). Taken out and drawn again on the same vertices as one clean 0.20 mm polyline, with
#    one segment on the pad
nice -n 20 $PY - $B <<'PYEOF'
import sys
import pcbnew as p
b = p.LoadBoard(sys.argv[1])
rm = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetLayer() == p.F_Cu
      and t.GetNetname().split("/")[-1] == "GATE_12V"
      and all(17.8 < p.ToMM(q.x) - 50 < 33.95 and 71.7 < p.ToMM(q.y) - 50 < 100.5 for q in (t.GetStart(), t.GetEnd()))]
for t in rm:
    b.Remove(t)
print("GATE_12V: took out", len(rm), "F.Cu pieces")
p.SaveBoard(sys.argv[1], b)
PYEOF
nice -n 20 $PY $S/hand/draw.py $B GATE_12V F.Cu 0.2 17.925,100.425 18.125,99.475 18.175,99.375 18.325,99.225 \
    18.575,98.875 18.825,98.625 20.225,86.625 20.225,80.225 20.475,77.525 23.975,73.925 24.975,73.525 33.925,71.825
# 8. 3V3's B.Cu trunk from U202 ended 0.2 mm short of C213.1 with no via (the dangling stub step 3 found): the via
#    cff772c had there (0.45 / 0.20) and the 0.40 mm F.Cu leg into the pad
nice -n 20 $PY $S/hand/draw.py $B 3V3 B.Cu 0.55 68.325,20.825 68.525,20.925 --via=68.525,20.925,0.45,0.2
nice -n 20 $PY $S/hand/draw.py $B 3V3 F.Cu 0.4 68.525,20.925 68.675,21.125
nice -n 20 $PY $S/hand/refill.py $B $B
# 9. PUMP_GH came out with two vias (PUMPG allows one): taken out and drawn as cff772c had it (run_fixes3 step 3;
#    the pump parts are where cff772c put them), 0.40 mm on F.Cu, no via
nice -n 20 $PY $S/hand/rip.py $B --nets=PUMP_GH
nice -n 20 $PY $S/hand/draw.py $B PUMP_GH F.Cu 0.4 35.975,63.5 35.975,62.35 41.55,62.35 41.55,63.4
nice -n 20 $PY $S/hand/refill.py $B $B
# Step 7 took out 31 pieces (GATE_12V F.Cu tracks with both ends inside x 17.8-33.95, y 71.7-100.5; not rip.py,
# whose --box also takes any via the box touches).
# Not replayed from run_fixes2/3: the coordinate draws (BRAKE_PWR joints, PS_G, MDD_N, PUMP_ON, TRK_VCC, the U202
# 3V3 box pour, the USB_3V3 via move): this route's copper is elsewhere, and WIDTH and DRC pass without them. The
# pump placement (run_fixes3 step 3) is already in cff772c's board. localrip.sh was not run (4-5 min an island).
