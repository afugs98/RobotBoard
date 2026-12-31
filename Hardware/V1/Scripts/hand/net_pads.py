#!/usr/bin/env python3
"""MainBoardRouteSmall hand step (2026-12-30), KiCad's bundled Python: the pads and tracks of a net (inspection).
usage: net_pads.py <board> NETSUFFIX
Keep the right .kicad_pro next to any board copy: a board loaded without it gets default netclasses."""
import pcbnew as p, sys
b = p.LoadBoard(sys.argv[1])
for fp in b.GetFootprints():
    for pd in fp.Pads():
        if pd.GetNetname().endswith(sys.argv[2]):
            q = pd.GetPosition()
            print(fp.GetReference(), pd.GetNumber(), round(p.ToMM(q.x)-50,2), round(p.ToMM(q.y)-50,2), round(p.ToMM(pd.GetSize().x),2), round(p.ToMM(pd.GetSize().y),2), pd.GetAttribute())
for t in b.GetTracks():
    if t.GetNetname().endswith(sys.argv[2]):
        s,e=t.GetStart(),t.GetEnd()
        print(t.GetClass(), t.GetLayerName(), round(p.ToMM(t.GetWidth()),2), round(p.ToMM(s.x)-50,2), round(p.ToMM(s.y)-50,2), round(p.ToMM(e.x)-50,2), round(p.ToMM(e.y)-50,2))
