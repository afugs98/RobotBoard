#!/usr/bin/env python3
"""MainBoardMerge5 1b, hand step: take out dangling stubs of some nets, in place (KiCad's own connectivity test):

    prune_dangling.py <board> NET[,NET...]

Repeats until none is left: a track with an end that meets nothing (KiCad's TestTrackEndpointDangling) and a via
that meets copper on one layer only (DRC's via_dangling: no pad or zone, and its tracks all on one layer; tracks
that meet at a via's centre still meet without it; a track that ends off the centre but inside the via's pad gets a
short link to the centre first, inside the via's old copper) go. Only the named nets. Used after restore_clear.py and the
router joined CHG_INH_RAW and PR_PWM_R from their old pieces: the left-out pieces' neighbours stay as stubs.
"""
import sys

import pcbnew as p

B = sys.argv[1]
NETS = set(sys.argv[2].split(","))
b = p.LoadBoard(B)
trash, out, links = [], {}, []
for rnd in range(20):
    b.BuildConnectivity()
    cn = b.GetConnectivity()
    gone = []
    for t in b.GetTracks():
        if t.GetNetname().split("/")[-1] not in NETS:
            continue
        if t.Type() == p.PCB_VIA_T:
            q, r = t.GetPosition(), t.GetWidth(p.F_Cu) // 2
            code = t.GetNetCode()
            if any(pd.GetNetCode() == code and pd.HitTest(q) for fp in b.GetFootprints() for pd in fp.Pads()):
                continue
            if any(z.GetNetCode() == code and any(z.HitTestFilledArea(L, q) for L in (p.F_Cu, p.B_Cu))
                   for z in b.Zones()):
                continue
            tr = [x for x in b.GetTracks() if x.GetNetCode() == code and x.Type() == p.PCB_TRACE_T and
                  any((e - q).EuclideanNorm() <= r for e in (x.GetStart(), x.GetEnd()))]
            if len({x.GetLayer() for x in tr}) <= 1:
                for x in tr:
                    if q in (x.GetStart(), x.GetEnd()):
                        continue
                    e = min((x.GetStart(), x.GetEnd()), key=lambda e_: (e_ - q).EuclideanNorm())
                    k = p.PCB_TRACK(b)
                    k.SetStart(e); k.SetEnd(q); k.SetWidth(x.GetWidth()); k.SetLayer(x.GetLayer())
                    k.SetNetCode(code)
                    b.Add(k)
                    links.append(k)
                gone.append(t)
        elif cn.TestTrackEndpointDangling(t, False):
            gone.append(t)
    if not gone:
        break
    for t in gone:
        nm = t.GetNetname().split("/")[-1]
        out[nm] = out.get(nm, 0) + 1
        b.Remove(t)
        trash.append(t)
print("dangling items taken out: %s; %d links to a via's centre" % (
    ", ".join("%s %d" % kv for kv in sorted(out.items())) or "none", len(links)))
p.ZONE_FILLER(b).Fill(b.Zones())
b.Save(B)
