#!/usr/bin/env python3
"""MainBoardFreeroute (2026-12-30): bring Freerouting's session back into the board.

    freeroute_import.py <prepped.kicad_pcb> <session.ses> <scaffold.json> <out.kicad_pcb>

KiCad's bundled Python. The prepped board is freeroute_prep.py's output. pcbnew.ImportSpecctraSES replaces every
track and via with the session's; the session holds the protected copper unchanged plus Freerouting's new copper.
Then the scaffold links freeroute_prep.py added (only so Freerouting could see contacts KiCad already has) are
deleted again, the zones are refilled and the board is saved to <out.kicad_pcb>.

Checks printed (and exit 1 on a miss): every track and via of the prepped board, scaffold aside, is still there at
the same place, width, layer and net; and nothing new sits on a net that was already joined (the -incomplete.json
list beside the session).
"""
import json
import os
import sys

import pcbnew as p

SRC, SES, SCAF, OUT = sys.argv[1:5]
TOL = 300                     # nm: the session's 0.1 um grid


def key_t(t):
    s, e = t.GetStart(), t.GetEnd()
    a, c = (s.x, s.y), (e.x, e.y)
    return (t.GetNetname(), t.GetLayer(), t.GetWidth(), min(a, c), max(a, c))


def rnd(pt):
    return (int(round(pt[0] / 1000.0)), int(round(pt[1] / 1000.0)))     # um


def ksnap(k):
    return (k[0], k[1], int(round(k[2] / 1000.0)), rnd(k[3]), rnd(k[4]))


b = p.LoadBoard(SRC)
scaf = json.load(open(SCAF))
before_t, before_v = {}, {}
for t in b.GetTracks():
    if t.Type() == p.PCB_VIA_T:
        c = t.GetPosition()
        before_v[(t.GetNetname(), rnd((c.x, c.y)), int(round(t.GetWidth(p.F_Cu) / 1000.0)))] = True
    else:
        before_t[ksnap(key_t(t))] = True
assert p.ImportSpecctraSES(b, SES), "import failed"
scaf_keys = {}
for net, lay, s, e in scaf:
    a, c = rnd(s), rnd(e)
    scaf_keys[(net, lay, min(a, c), max(a, c))] = True
dead = []
after_t, after_v = {}, {}
new_tracks, new_vias = [], []
for t in b.GetTracks():
    if t.Type() == p.PCB_VIA_T:
        c = t.GetPosition()
        k = (t.GetNetname(), rnd((c.x, c.y)), int(round(t.GetWidth(p.F_Cu) / 1000.0)))
        after_v[k] = True
        if k not in before_v:
            new_vias.append(t)
        continue
    k = ksnap(key_t(t))
    if (k[0], b.GetLayerName(k[1]), k[3], k[4]) in scaf_keys and k[2] == 100:
        dead.append(t)
        continue
    after_t[k] = True
    if k not in before_t:
        new_tracks.append(t)
for t in dead:
    b.Delete(t)
lost_t = [k for k in before_t if k not in after_t and not ((k[0], b.GetLayerName(k[1]), k[3], k[4]) in scaf_keys
                                                            and k[2] == 100)]
lost_v = [k for k in before_v if k not in after_v]
print("import: %d scaffold links deleted; new copper: %d tracks, %d vias" % (len(dead), len(new_tracks), len(new_vias)))
print("prepped copper missing after the import: %d tracks, %d vias" % (len(lost_t), len(lost_v)))
for k in (lost_t + lost_v)[:20]:
    print("   ", k)
inc = json.load(open(os.path.splitext(SES)[0] + "-incomplete.json"))
bad = sorted({t.GetNetname() for t in new_tracks + new_vias if t.GetNetname() not in inc})
print("new copper on nets already joined: %d %s" % (len(bad), bad[:10]))
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(OUT, b)
print("wrote %s" % OUT)
sys.exit(1 if (lost_t or lost_v or bad) else 0)
