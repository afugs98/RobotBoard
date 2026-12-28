#!/bin/bash
# Make every mechanical output for the main board from one board file. Run from anywhere:
#   bash run_all.sh <path to RobotBoardV1.kicad_pcb> <board commit> [out dir]
# The board's own Scripts/check_placement.py must sit next to it (heights, cable directions).
# Out dir defaults to this script's parent folder (Jobs/2026-12-RobotBoard/Mechanical). Never opens the KiCad app.
# Stops on the first failure, including a failed check.
set -eo pipefail
BOARD=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
COMMIT=${2:?give the board commit, e.g. 847a123}
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${3:-$(dirname "$HERE")}
KPY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
WORK=${MECH_WORK:-$(mktemp -d -t MainBoardMech)}     # set MECH_WORK to keep the work files somewhere else
mkdir -p "$WORK"
QUIET='/Debug:/d;/assert/d'
echo "board $BOARD, commit $COMMIT, out $OUT, work $WORK"
mkdir -p "$OUT"
"$KPY" "$HERE/extract_board.py" "$BOARD" "$WORK/mech.json" 2>&1 | sed "$QUIET"
python3 "$HERE/make_print_pdf.py" "$WORK/mech.json" "$OUT/MainBoardV1-1to1-Letter.pdf" --commit "$COMMIT"
python3 "$HERE/check_print_pdf.py" "$OUT/MainBoardV1-1to1-Letter.pdf" "$WORK/mech.json" | tee "$OUT/Checks-print.txt"
"$KPY" "$HERE/make_step.py" "$BOARD" "$OUT" --work "$WORK/step" 2>&1 | sed "$QUIET"
python3 "$HERE/check_step.py" "$OUT/MainBoardV1.step" "$OUT/MainBoardV1-STEP-boxes.json" "$WORK/mech.json" \
    --json "$WORK/real_extents.json" | tee "$OUT/Checks-step.txt"
python3 "$HERE/write_step_notes.py" "$WORK/mech.json" "$OUT/MainBoardV1-STEP-boxes.json" "$WORK/real_extents.json" \
    "$OUT/MainBoardV1-STEP-notes.md" --commit "$COMMIT"
echo "run_all: done; work files in $WORK"
