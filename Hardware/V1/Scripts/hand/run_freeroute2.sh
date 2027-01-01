#!/bin/sh
# MainBoardFreeroute2 (2027-01-01): one Freerouting round on the stuck signal nets, then the import, merge and
# clean-up. Scratch only: every file is written under $W/<round>; the worktree board is read, never written.
#   sh Scripts/hand/run_freeroute2.sh <round> <start board> [prep flags...]
# <start board> is d37f9de's board for round r1, or the last round's cleaned board. From round 2 on, the clean
# step gets --prev=<start board>, so copper an earlier round kept (and the gates passed) is never cut. Then run the
# gates on the cleaned board and, if DRC or check_routing flag new copper, clean again with --drc / --cr.
set -e
V=/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardFreeroute2/Hardware/V1
S=$V/Scripts
W=/private/tmp/claude-501/s/859286711241/scratchpad/fr2
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
R=$1; B=$2; shift 2
D=$W/$R
mkdir -p $D/out $D/m $D/c
for d in $D $D/out $D/m $D/c; do cp $V/RobotBoardV1.kicad_pro $V/RobotBoardV1.kicad_dru $d/; done
nice -n 20 $PY $S/freeroute2_prep.py $B $D/RobotBoardV1.kicad_pcb $D/$R.dsn "$@" > $D/prep.log 2>&1
zsh $S/freeroute2_run.sh $D $R 1
nice -n 20 $PY $S/freeroute_import.py $D/RobotBoardV1.kicad_pcb $D/$R.ses $D/$R-scaffold.json $D/out/RobotBoardV1.kicad_pcb > $D/import.log 2>&1 || true
nice -n 20 $PY $S/freeroute2_merge.py $B $D/RobotBoardV1.kicad_pcb $D/out/RobotBoardV1.kicad_pcb $D/$R-targets.json $D/m/RobotBoardV1.kicad_pcb > $D/merge.log 2>&1
PREV=""; [ "$R" != r1 ] && PREV="--prev=$B"
nice -n 20 $PY $S/freeroute2_clean.py $D/m/RobotBoardV1.kicad_pcb $W/base/RobotBoardV1.kicad_pcb $D/c/RobotBoardV1.kicad_pcb $PREV --report=$D/clean.json > $D/clean.log 2>&1
