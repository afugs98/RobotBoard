#!/usr/bin/env python3
"""MainBoardRouteSmall fixes 2 (2026-12-30; checker on 81924ee, findings 6 and 8, the lead's C): two local placement
moves on the ROUTED board, without re-running build_layout.py. KiCad's bundled Python:

    board_route_move.py <routed board in> <board out> [--dry]

- The pump gate driver goes next to Q1001 (it sat ~110 mm away at (146, 74), so PUMP_G / PUMP_GH / PUMP_GL and the
  driver's GATE_12V supply loop ran across the board): U1001, its VDD caps C1001 / C1002, its 12 V clamp D1001 and the
  gate resistors R1001 / R1002 into the free strip below and right of Q1001 (x 34-49, y 62-70). PUMP_ON (3.3 V logic
  from the ESP32) makes the long run instead.
- The tracker buck's inductor L1101 goes right under U1101, its pad 1 (TRK_SW) 2 mm right of and 8 mm below U1101.8,
  so TRK_SW can run on F.Cu alone with no vias (it went 12.7 mm round through two 0.6/0.3 vias). To make room, the
  feedback pair moves: R1101 0.6 mm left, R1102 below it, and the VCC cap C1104 0.6 mm right.
- No connector, socket, hole or outline moves. Copper on the moved parts' nets and any copper inside a moved part's
  new courtyard is left for the next step (route_board.py --only), which this script lists.
- Prints every moved part's old and new position. Fails if a part isn't at its checked spot.
"""
import sys

import pcbnew as p

OX = OY = 50.0
SRC, DST = sys.argv[1], sys.argv[2]
DRY = "--dry" in sys.argv

# board mm (KiCad = board + 50): footprint anchor and rotation. OLD: the checked spot on 81924ee.
OLD = {
    "U1001": (146.00, 73.59, 90.0), "C1001": (142.90, 79.09, -90.0), "C1002": (148.78, 77.03, 0.0),
    "D1001": (141.79, 72.80, 90.0), "R1001": (146.03, 77.78, -90.0), "R1002": (149.78, 74.78, 0.0),
    "L1101": (191.79, 113.79, 0.0), "R1101": (188.28, 107.78, 90.0), "R1102": (191.78, 105.78, 0.0),
    "C1104": (191.78, 103.78, 0.0),
}
NEW = {
    # pump driver, below / right of Q1001 (crt x 30.5-37.75, y 56.5-62.25; gate pin 4 at (31.22, 61.28)),
    # above F901 (crt y >= 65.5 for x <= 36.33), left of R721 (x >= 49.75)
    # MainBoardRouteSmall 23 (checker on 377dc68, finding 6, the coordinator's call (b)): the gate resistors lie
    # in one row 0.5 mm below Q1001's courtyard (a TDSON: the DRU's SON spacing), U1001 and its caps move right to
    # make room, and D1001 (the GATE_12V clamp, not in the gate loop) goes below C1001. (Fixes 2 had R1001 / R1002
    # vertical at (34.78 / 36.63, 63.88), 0.2 mm from Q1001's courtyard.)
    "R1001": (35.15, 63.55, 180.0),    # OUTH -> PUMP_G: PUMP_G pad left (towards R1003 / Q1001.4), OUTH pad right
    "R1002": (38.22, 63.55, 180.0),    # OUTL -> PUMP_G: PUMP_G pad left, OUTL pad right by U1001.3
    "U1001": (41.55, 64.59, -90.0),    # UCC27511: OUTL / OUTH / VDD on top (x 40.60 / 41.55 / 42.50)
    "C1002": (44.85, 63.28, 0.0),      # 100 nF VDD cap, right of U1001
    "C1001": (45.00, 66.64, -90.0),    # 4.7 uF VDD cap, below C1002
    "D1001": (43.50, 70.85, 0.0),      # SMAZ12 GATE_12V clamp, below C1001 (cathode left, on the GATE_12V feed)
    # tracker buck (U1101 crt x 181.25-189.74, y 100.25-105.84; J1901 crt x >= 195.97 for y <= 110.41)
    "L1101": (192.39, 109.24, 0.0),    # crt x 188.85-195.94, y 105.95-112.54; pad 1 (TRK_SW) at (190.32, 109.24)
    "R1101": (187.68, 107.78, 90.0),   # TRK_5V -> TRK_FB, 0.6 mm left (clear of L1101)
    "R1102": (187.68, 111.03, 90.0),   # TRK_FB -> GND, below R1101 (was beside C1104, where L1101 goes)
    "C1104": (192.38, 103.78, 0.0),    # VCC cap 0.6 mm right: TRK_SW runs between it and U1101's pins 5-7
}


def pose(fp):
    q = fp.GetPosition()
    return round(p.ToMM(q.x) - OX, 3), round(p.ToMM(q.y) - OY, 3), fp.GetOrientationDegrees()


def crt(fp):
    c = fp.GetCourtyard(p.F_CrtYd)
    bb = c.BBox() if c.OutlineCount() else fp.GetBoundingBox()
    return tuple(round(v, 2) for v in (p.ToMM(bb.GetX()) - OX, p.ToMM(bb.GetY()) - OY,
                                       p.ToMM(bb.GetRight()) - OX, p.ToMM(bb.GetBottom()) - OY))


b = p.LoadBoard(SRC)
fps = {f.GetReference(): f for f in b.GetFootprints()}
for r, (x, y, a) in OLD.items():
    got = pose(fps[r])
    if abs(got[0] - x) > 0.01 or abs(got[1] - y) > 0.01 or abs(((got[2] - a) + 180) % 360 - 180) > 0.01:
        raise SystemExit("%s isn't at its checked spot: %s" % (r, got))
old = {r: (pose(fps[r]), crt(fps[r])) for r in NEW}
for r, (x, y, a) in NEW.items():
    fp = fps[r]
    fp.SetOrientationDegrees(a)
    fp.SetPosition(p.VECTOR2I(p.FromMM(x + OX), p.FromMM(y + OY)))
nets = set()
print("moved parts (board mm, anchor and rotation; courtyard box):")
for r in NEW:
    print("  %-6s %-22s (%.2f, %.2f) %4.0f deg -> (%.2f, %.2f) %4.0f deg   crt %s -> %s" % (
        r, fps[r].GetValue()[:22], old[r][0][0], old[r][0][1], old[r][0][2], *pose(fps[r]), old[r][1], crt(fps[r])))
    for pd in fps[r].Pads():
        q = pd.GetPosition()
        print("         pad %s %-10s (%.2f, %.2f)" % (pd.GetNumber(), pd.GetNetname().split("/")[-1],
                                                     p.ToMM(q.x) - OX, p.ToMM(q.y) - OY))
        if pd.GetNetname().split("/")[-1] != "GND":
            nets.add(pd.GetNetname())
# other copper under the new courtyards (to re-route)
hit = set()
for r in NEW:
    c = fps[r].GetCourtyard(p.F_CrtYd)
    for t in b.GetTracks():
        if t.GetNetname() in nets:
            continue
        if t.Type() == p.PCB_VIA_T:
            if c.Collide(t.GetPosition(), t.GetWidth(p.F_Cu) // 2):
                hit.add(t.GetNetname())
        elif t.GetLayer() == p.F_Cu and c.Collide(p.SEG(t.GetStart(), t.GetEnd()), t.GetWidth() // 2):
            hit.add(t.GetNetname())
print("nets on the moved parts:", ",".join(sorted(n.split("/")[-1] for n in nets)))
print("other nets with copper under a new courtyard:", ",".join(sorted(n.split("/")[-1] for n in hit)))
if not DRY:
    b.Save(DST)
    print("saved", DST)
