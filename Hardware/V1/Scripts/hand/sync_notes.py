#!/usr/bin/env python3
"""Copy design.py's role and note into the board footprints' Role and Notes fields (hidden, F.Fab), for the refs
named, so DRC's schematic parity matches after a note-only design.py change. No copper changes. In place:

    sync_notes.py <board> REF[,REF...]
"""
import os
import sys

import pcbnew as p

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import design  # noqa: E402

B, refs = sys.argv[1], sys.argv[2].split(",")
b = p.LoadBoard(B)
for ref in refs:
    dp = [q for q in design.PARTS if q["ref"] == ref][0]
    f = b.FindFootprintByReference(ref)
    for name, val in (("Role", dp["role"]), ("Notes", dp["note"])):
        if not val:
            continue
        old = f.GetFieldText(name) if f.HasField(name) else None
        if old != val:
            f.SetField(name, val)
            for fl in f.GetFields():
                if fl.GetName() == name:
                    fl.SetVisible(False)
                    fl.SetLayer(p.F_Fab)
            print("%s %s: updated" % (ref, name))
b.Save(B)
