#!/usr/bin/env python3
"""Widen the tracks of named nets to a floor, then take back each widening that DRC objects to.

Usage (KiCad's bundled Python):
  widen_nets.py apply  <in.kicad_pcb> <out.kicad_pcb> <record.json> NET:w,NET:w,...
  widen_nets.py revert <in.kicad_pcb> <out.kicad_pcb> <record.json> <drc.json>

apply sets every track of each NET narrower than w mm to w, in place (centre lines unchanged), except a track with
an end inside a pad narrower than w + 0.15 mm (a pin entry stays as it is), and records each change. revert puts
back the original width of every recorded track DRC names in a clearance, hole-clearance, short or solder-mask
violation, and of the same net's widened tracks within WIDEN_RADIUS mm of it (default 1.5; 0 takes back only the named ones) (run it until DRC is clean).
Guarded nets are refused. Nothing else changes.
"""
import json
import os
import sys

import pcbnew as p

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import route_board as RB  # noqa: E402

RADIUS = float(os.environ.get("WIDEN_RADIUS", "1.5"))     # mm
mode, SRC, OUT, REC = sys.argv[1:5]
b = p.LoadBoard(SRC)
if mode == "apply":
    want = {n: p.FromMM(float(w)) for n, w in (x.split(":") for x in sys.argv[5].split(","))}
    assert not set(want) & (RB.GUARDED | RB.GUARDED_2L), "never widen guarded nets"
    pads = {}
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            pads.setdefault(RB.short(pd.GetNetname()), []).append(pd)
    rec, kept = {}, 0
    for t in b.GetTracks():
        n = RB.short(t.GetNetname())
        if t.Type() == p.PCB_VIA_T or n not in want or t.GetWidth() >= want[n]:
            continue
        pin = False
        for e in (t.GetStart(), t.GetEnd()):
            for pd in pads.get(n, []):
                if pd.IsOnLayer(t.GetLayer()) and pd.HitTest(e):
                    sz = pd.GetSize(t.GetLayer())
                    if min(sz.x, sz.y) < want[n] + p.FromMM(0.15):
                        pin = True
        if pin:
            kept += 1
            continue
        rec[t.m_Uuid.AsString()] = t.GetWidth()
        t.SetWidth(want[n])
    json.dump(rec, open(REC, "w"))
    print("widened %d tracks; %d pin-entry tracks left as they were" % (len(rec), kept))
else:
    rec = json.load(open(REC))
    bad = set()
    for v in json.load(open(sys.argv[5]))["violations"]:
        if v["type"] in ("clearance", "hole_clearance", "shorting_items", "copper_edge_clearance", "track_width",
                     "solder_mask_bridge"):
            bad |= {i["uuid"] for i in v["items"]}
    n = 0
    tr = [t for t in b.GetTracks() if t.m_Uuid.AsString() in rec]
    hit = [t for t in tr if t.m_Uuid.AsString() in bad]
    for t in tr:          # DRC names one pair per item: take back the same net's widening within 1.5 mm too
        if t.GetWidth() == rec[t.m_Uuid.AsString()]:
            continue
        seg = p.SEG(t.GetStart(), t.GetEnd())
        if t in hit or any(h.GetNetCode() == t.GetNetCode() and seg.Distance(p.SEG(h.GetStart(), h.GetEnd())) <=
                           p.FromMM(RADIUS) for h in hit):
            t.SetWidth(rec[t.m_Uuid.AsString()])
            n += 1
    print("put back %d of %d widened tracks" % (n, len(rec)))
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(OUT, b)
print("wrote %s" % OUT)
