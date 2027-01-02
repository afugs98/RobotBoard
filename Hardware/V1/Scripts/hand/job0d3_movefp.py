#!/usr/bin/env python3
"""Job 0d.3 (MainBoardMerge5, 2027-01-01), hand step: move parts by a small offset, in place (KiCad's bundled Python).

    job0d3_movefp.py <board> REF@dx,dy ...      (mm)
"""
import sys

import pcbnew as p

b = p.LoadBoard(sys.argv[1])
for a in sys.argv[2:]:
    ref, d = a.split("@")
    dx, dy = [float(v) for v in d.split(",")]
    f = b.FindFootprintByReference(ref)
    q = f.GetPosition()
    f.SetPosition(p.VECTOR2I(q.x + p.FromMM(dx), q.y + p.FromMM(dy)))
    print("%s: (%.3f, %.3f) -> (%.3f, %.3f)" % (ref, p.ToMM(q.x), p.ToMM(q.y), p.ToMM(q.x) + dx, p.ToMM(q.y) + dy))
b.Save(sys.argv[1])
