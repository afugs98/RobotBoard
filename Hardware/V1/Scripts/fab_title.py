#!/usr/bin/env python3
"""Set the title line of the F.Fab notes block below the board (the first note, at KiCad (50, 214)), in place.
KiCad's bundled Python. The title is generated, never typed by hand: the git branch the board file is on, the step
label given, the short commit the board was last committed at, and today's date (Mountain).

    fab_title.py <board> "<step label>"      e.g. fab_title.py RobotBoardV1.kicad_pcb "Step4 job 0d"

Only that one F.Fab text changes (a Fab graphic, not copper: copper_diff ignores it). It fails if the note isn't
found exactly once. layout_placement.py still writes its own title when it builds a placement from scratch.
"""
import datetime
import os
import subprocess
import sys
import zoneinfo

import pcbnew as p

BOARD, STEP = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(BOARD))
AT = (50.0, 214.0)          # KiCad mm: layout_placement.py's first FAB_NOTES line
PREFIX = "ROBOT MAIN BOARD V1"


def git(*a):
    return subprocess.run(["git", "-C", HERE] + list(a), capture_output=True, text=True, check=True).stdout.strip()


branch = git("rev-parse", "--abbrev-ref", "HEAD")
commit = git("log", "-1", "--format=%h", "--", os.path.basename(BOARD)) or "uncommitted"
today = datetime.datetime.now(zoneinfo.ZoneInfo("America/Denver")).strftime("%Y-%m-%d")
title = "%s - %s %s (routed; edited from the board at %s) - NOT FOR FAB - %s" % (PREFIX, branch, STEP, commit,
                                                                                      today)
b = p.LoadBoard(BOARD)
hits = [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == p.F_Fab
        and d.GetText().startswith(PREFIX)
        and abs(p.ToMM(d.GetPosition().x) - AT[0]) < 0.01 and abs(p.ToMM(d.GetPosition().y) - AT[1]) < 0.01]
if len(hits) != 1:
    raise SystemExit("the F.Fab title at %s: found %d" % (AT, len(hits)))
print("was: %s\nnow: %s" % (hits[0].GetText(), title))
hits[0].SetText(title)
b.Save(BOARD)
