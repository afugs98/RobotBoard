#!/bin/sh
# A copy of the scratch gate runner (rs/m5/chk8.sh) as job 0c ran it; its paths point at the scratch folder.
# MainBoardMerge5 step 4: the per-job gate table, on the worktree's board, logs in Exports.
#   sh chk8.sh <job label> <previous job's board> [full|-] [allowed nets] [fill-only nets] [allowed moves]
# job 0c: the job's old logs are deleted first, and every log is stamped with the board file's hash at the end.
# job 0b: the copper diff is Scripts/copper_diff.py (pads, footprints, fills too), and the last step is
# Scripts/gate_check.py over the gate table; this script exits with gate_check's status.
cd /private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1
R=/private/tmp/claude-501/s/859286711241/scratchpad/rs
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
F="swig/python\|assert\|debug: adding\|wxapp"
E=Exports/RobotBoardV1-MainBoardMerge5-Step4-2027-01-01-$1
E1=Exports/RobotBoardV1-MainBoardMerge5-1b-2026-12-31; EZ=Exports/RobotBoardV1-MainBoardMerge5-Zio-2027-01-01; O=Exports/RobotBoardV1-MainBoardMerge5-2026-12-31
pro() { git checkout -- RobotBoardV1.kicad_pro; }
rm -f $E-*
echo "== check_routing"; nice -n 20 $PY Scripts/check_routing.py RobotBoardV1.kicad_pcb --fanout 2>&1 | grep -v -i "$F" > $E-check_routing.txt; grep "^FAILS\|^ISLANDS\|^WIDTH\|^JOINED\|^R3\|^R5\|^ONE\|^PADLESS\|^PUMPG\|^FANOUT (rel\|^VIP\|^RAILGAP\|^PROTECTED\|   NEW" $E-check_routing.txt | cut -c1-300; pro
echo "== DRC"; nice -n 20 $K pcb drc --refill-zones --severity-all --schematic-parity --format report -o $E-drc.rpt RobotBoardV1.kicad_pcb 2>&1 | tail -2
grep "^\[" $E-drc.rpt | sed 's/\].*/]/' | sort | uniq -c; grep -A3 "^\[via_dangling" $E-drc.rpt | grep -o "\[[^]]*\]" | sort -u | tr '\n' ' '; echo; $PY $R/m5/unr.py $E-drc.rpt; pro
echo "== test_railgap"; nice -n 20 $PY Scripts/test_railgap.py $PWD/RobotBoardV1.kicad_pcb $R/m5/s4 2>&1 | grep -v -i "$F" > $E-test_railgap.txt; tail -1 $E-test_railgap.txt; pro
echo "== test_r5"; nice -n 20 $PY Scripts/test_r5.py $PWD/RobotBoardV1.kicad_pcb 2>&1 | grep -v -i "$F" > $E-test_r5.txt; tail -1 $E-test_r5.txt; pro
echo "== check_placement"; nice -n 20 $PY Scripts/check_placement.py RobotBoardV1.kicad_pcb --tall $R/c1/heights.json 2>&1 | grep -v -i "$F" > $E-check_placement.txt; tail -1 $E-check_placement.txt; pro
if [ "$3" = full ]; then
echo "== test_route_rules"; nice -n 20 $PY Scripts/test_route_rules.py $R/d18/RobotBoardV1.kicad_pcb $R/trr5 $R/w1/b03f.kicad_pcb $PWD/RobotBoardV1.kicad_pcb $R/b81/RobotBoardV1.kicad_pcb /private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardRouteSmall/Hardware/V1/RobotBoardV1.kicad_pcb 2>&1 | grep -v -i "$F" > $E-test_route_rules.txt; tail -1 $E-test_route_rules.txt; pro
echo "== test_ripold"; nice -n 20 $PY Scripts/test_ripold.py /private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardRouteSmall/Hardware/V1/RobotBoardV1.kicad_pcb 2>&1 | grep -v -i "$F" > $E-cff772c-test_ripold.txt; tail -1 $E-cff772c-test_ripold.txt; pro
echo "== test_fixwidths"; nice -n 20 $PY Scripts/test_fixwidths.py $PWD/RobotBoardV1.kicad_pcb 2>&1 | grep -v -i "$F" > $E-test_fixwidths.txt; tail -1 $E-test_fixwidths.txt; pro
echo "== ERC / netlist"; nice -n 20 $K sch erc -o $E-erc.rpt RobotBoardV1.kicad_sch 2>&1 | tail -1; nice -n 20 $K sch export netlist -o $R/m5/s4/step4.net RobotBoardV1.kicad_sch >/dev/null 2>&1
python3 Scripts/check_netlist.py $R/m5/s4/step4.net > $E-check_netlist.txt 2>&1; tail -1 $E-check_netlist.txt
mkdir -p $R/tpr; python3 Scripts/test_pin_rules.py $R/m5/s4/step4.net $R/tpr > $E-test_pin_rules.txt 2>&1; tail -1 $E-test_pin_rules.txt
fi
echo "== canary"; rm -rf $R/canary9; mkdir -p $R/canary9; zsh /Users/afuglem/Initiatives/Projects/ElectricalTeam/Tools/JlcpcbRules/test/RunTest-V3.sh $R/canary9 $PWD/RobotBoardV1.kicad_dru > $E-canary.txt 2>&1; tail -1 $E-canary.txt
echo "== check_ripold (8)"
nice -n 20 $PY Scripts/check_ripold.py $R/m5/run10/before.kicad_pcb $PWD/RobotBoardV1.kicad_pcb $O-route_ripold.log --fanout 2>&1 | grep -v -i "$F" > $E-check_ripold_run10.txt; echo "run10: $(tail -1 $E-check_ripold_run10.txt)"
nice -n 20 $PY Scripts/check_ripold.py $R/m5/run11/before.kicad_pcb $PWD/RobotBoardV1.kicad_pcb $O-route_rdymb.log --fanout 2>&1 | grep -v -i "$F" > $E-check_ripold_run11.txt; echo "run11: $(tail -1 $E-check_ripold_run11.txt)"
nice -n 20 $PY Scripts/check_ripold.py $R/m5/s2/zio/before.kicad_pcb $PWD/RobotBoardV1.kicad_pcb $EZ-route.log --fanout 2>&1 | grep -v -i "$F" > $E-check_ripold_zio.txt; echo "zio: $(tail -1 $E-check_ripold_zio.txt)"
for x in r1:r1/before r1b_b:r1b/before_b r2c:r2c/before r2e:r2e/before r3:r3/before; do
  n=${x%%:*}; bf=${x#*:}
  nice -n 20 $PY Scripts/check_ripold.py $R/m5/$bf.kicad_pcb $PWD/RobotBoardV1.kicad_pcb $E1-route_$n.log --fanout 2>&1 | grep -v -i "$F" > $E-check_ripold_$n.txt; echo "$n: $(tail -1 $E-check_ripold_$n.txt)"
done; pro
echo "== copper diff against $2"; nice -n 20 $PY Scripts/copper_diff.py $2 $PWD/RobotBoardV1.kicad_pcb --allow=$4 --allow-fills=$5 --allow-moves=$6 2>&1 | grep -v -i "$F" > $E-copperdiff.txt; cut -c1-160 $E-copperdiff.txt | head -20; pro
nice -n 20 $PY Scripts/route_stats.py RobotBoardV1.kicad_pcb 2>&1 | grep -v -i "$F" > $E-stats.txt; head -3 $E-stats.txt; pro
rm -f ripold_chk_after.kicad_pro ripold_chk_before.kicad_pro
G=""
H=$(shasum -a 256 RobotBoardV1.kicad_pcb | cut -c1-16); C=$(git rev-parse --short HEAD)
for f in $E-*; do echo "BOARD sha256=$H commit=$C" >> $f; done
if [ "$3" = full ]; then
echo "== test_gates"; rm -rf $R/tg; nice -n 20 $PY Scripts/test_gates.py $PWD/RobotBoardV1.kicad_pcb $R/tg $E 2>&1 | grep -v -i "$F" > $E-test_gates.txt; tail -1 $E-test_gates.txt; pro; G=--full
echo "BOARD sha256=$H commit=$C" >> $E-test_gates.txt
fi
echo "== gate_check"; python3 Scripts/gate_check.py $E --board=$PWD/RobotBoardV1.kicad_pcb $G > $E-gate_check.txt; rc=$?; grep -v "^ok\|^skip" $E-gate_check.txt
git status --short | grep -v "^??"
exit $rc
