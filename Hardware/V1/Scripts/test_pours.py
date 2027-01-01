#!/usr/bin/env python3
"""Self-test of the pour gate, check_pours.py (2027-01-01). Small synthetic boards built here with pcbnew, saved in
<scratch dir>, and run through check_pours.py as the gate runs it (a subprocess). KiCad's bundled Python, at nice 20:

    $PY Scripts/test_pours.py <scratch dir>

Each board is 4 layers, 80 x 60 mm, with the project's own RobotBoardV1.kicad_pro beside it (its net classes and
clearances), plus one test pattern: TEST_PP is a Power-class net that isn't on rail_rule's list. The zones keep
every island (island removal "never"), so a cut-off piece stays an island. Cases:
  1 no change: PASS, every power zone "ok" (the signal pour "info"), no area change
  2 a signal track across the SW_24V B.Cu pour: MISS (split), and it names the track's net
  3 a wide signal track 15 mm into the pour, no split: MISS on the area loss, not a split
  4 three signal vias through the In1 GND plane: not a MISS (PASS, the rows ok or WARN)
  5 case 3 with --allow=SW_24V:<reason>: PASS, the row is ALLOW and shows the reason
  6 a signal net's pour (SIG_POUR, Default class) split by a track: reported ("info", not gated), PASS
  7 a split that keeps the island count (2 -> 2: a divider moved): MISS, one before island now in 2
  8 TEST_PP (Power class, not on the rail list) split: gated, MISS
  9 the thresholds are options: case 4 with --warn-mm2=0.1 WARNs; with --miss-mm2=0.1 it MISSes
 10 a power zone gone from the after board: MISS
 11 --allow without a reason: usage error (exit 2), nothing run
 12 the inputs are never written (their sha256 before and after every run above)
 13 neck (reported only): a track notch leaving about 4 mm of a 10 mm pour: after-neck 3.5-4.3 mm, none before
Ends "test_pours: N cases, M wrong".
"""
import hashlib
import json
import os
import re
import subprocess
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else None
PY = sys.executable
PRO = os.path.join(HERE, "..", "RobotBoardV1.kicad_pro")
FILT = ("swig/python", "assert", "debug: adding", "wxapp")
bad, ran = [], []
HASHES = {}


def case(n, text, ok, got=""):
    ran.append(n)
    print("%-4s %2d %s%s" % ("ok" if ok else "BAD", n, text, (" (" + got + ")") if got else ""))
    if not ok:
        bad.append(n)


def mm(v):
    return p.FromMM(v)


def pt(x, y):
    return p.VECTOR2I(mm(x), mm(y))


class Spec:
    """A synthetic board: zones [(net, layer, name, [(x, y)...])], tracks [(net, layer, x0, y0, x1, y1, width)],
    vias [(net, x, y)]."""
    def __init__(self):
        self.zones = [("SW_24V", p.B_Cu, "SW_24V pour", [(10, 10), (40, 10), (40, 20), (10, 20)]),
                      ("GND", p.In1_Cu, "In1 GND", [(5, 25), (75, 25), (75, 55), (5, 55)]),
                      ("SIG_POUR", p.F_Cu, "signal pour", [(45, 5), (75, 5), (75, 15), (45, 15)]),
                      ("TEST_PP", p.F_Cu, "TEST_PP pour", [(10, 5), (40, 5), (40, 8), (10, 8)])]
        self.tracks = []
        self.vias = []

    def copy(self):
        s = Spec()
        s.zones, s.tracks, s.vias = list(self.zones), list(self.tracks), list(self.vias)
        return s


def build(spec, path):
    b = p.BOARD()
    b.SetCopperLayerCount(4)
    nets = {}
    for n in ("GND", "SW_24V", "SIG_A", "SIG_B", "SIG_POUR", "TEST_PP"):
        ni = p.NETINFO_ITEM(b, n)
        b.Add(ni)
        nets[n] = ni
    e = p.PCB_SHAPE(b)
    e.SetShape(p.SHAPE_T_RECT)
    e.SetStart(pt(0, 0))
    e.SetEnd(pt(80, 60))
    e.SetLayer(p.Edge_Cuts)
    e.SetWidth(mm(0.1))
    b.Add(e)
    for net, L, name, poly in spec.zones:
        z = p.ZONE(b)
        z.SetLayer(L)
        z.SetNet(nets[net])
        z.SetZoneName(name)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in poly:
            ol.Append(mm(x), mm(y))
        z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_NEVER)
        z.SetMinThickness(mm(0.25))
        z.SetLocalClearance(mm(0.3))
        z.SetPadConnection(p.ZONE_CONNECTION_FULL)
        b.Add(z)
    for net, L, x0, y0, x1, y1, w in spec.tracks:
        t = p.PCB_TRACK(b)
        t.SetStart(pt(x0, y0))
        t.SetEnd(pt(x1, y1))
        t.SetWidth(mm(w))
        t.SetLayer(L)
        t.SetNet(nets[net])
        b.Add(t)
    for net, x, y in spec.vias:
        v = p.PCB_VIA(b)
        v.SetViaType(p.VIATYPE_THROUGH)
        v.SetPosition(pt(x, y))
        v.SetLayerPair(p.F_Cu, p.B_Cu)
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(nets[net])
        b.Add(v)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    p.SaveBoard(path, b)
    pro = json.load(open(PRO))
    pro["net_settings"].setdefault("netclass_patterns", []).append({"netclass": "Power", "pattern": "TEST_PP"})
    pro["meta"]["filename"] = os.path.basename(os.path.splitext(path)[0]) + ".kicad_pro"
    json.dump(pro, open(os.path.splitext(path)[0] + ".kicad_pro", "w"), indent=2)
    HASHES[path] = sha(path)
    return path


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def run(bf, af, extra=()):
    r = subprocess.run([PY, os.path.join(HERE, "check_pours.py"), bf, af] + list(extra), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True)
    txt = "\n".join(ln for ln in r.stdout.splitlines() if not any(f in ln.lower() for f in FILT))
    rows = {}
    for ln in txt.splitlines():
        m = re.match(r"^(ok|WARN|MISS|ALLOW|info)\s+(\S+)\s+(\S+\.Cu)\s", ln)
        if m:
            rows[(m.group(2), m.group(3))] = (m.group(1), ln)
    last = txt.strip().splitlines()[-1] if txt.strip() else ""
    return r.returncode, rows, last, txt


def pair(tag, after_spec, before_spec=None):
    bf = build(before_spec or Spec(), os.path.join(SCR, tag, "before", "B.kicad_pcb"))
    af = build(after_spec, os.path.join(SCR, tag, "after", "B.kicad_pcb"))
    return bf, af


def main():
    if not SCR:
        print(__doc__)
        return 2
    os.makedirs(SCR, exist_ok=True)

    # 1 no change
    bf, af = pair("c1", Spec())
    rc, rows, last, txt = run(bf, af)
    same = len(rows) == 4 and all((st == "info") == (k[0] == "SIG_POUR") and (st in ("ok", "info")) and
                                  re.search(r"\s[+-]0\.00\s+[+-]0\.0%", ln) for k, (st, ln) in rows.items())
    case(1, "no change: PASS, power zones ok, the signal pour info, no area change",
         rc == 0 and last.startswith("check_pours: PASS") and same,
         "%d rows, %s" % (len(rows), last[:60]))

    # 2 a track across SW_24V's B.Cu pour
    s = Spec()
    s.tracks.append(("SIG_A", p.B_Cu, 25, 8, 25, 22, 0.25))
    bf, af = pair("c2", s)
    rc, rows, last, txt = run(bf, af)
    st, ln = rows.get(("SW_24V", "B.Cu"), ("?", ""))
    case(2, "track across SW_24V B.Cu: MISS split, names SIG_A",
         rc == 1 and st == "MISS" and "split" in ln and re.search(r"cut by SIG_A\s", txt) is not None,
         "%s; %s" % (st, ln.split("   ")[-1][:60]))

    # 3 a wide track 15 mm into the pour, no split
    s3 = Spec()
    s3.tracks.append(("SIG_A", p.B_Cu, 5, 15, 25, 15, 2.0))
    bf3, af3 = pair("c3", s3)
    rc, rows, last, txt = run(bf3, af3)
    st, ln = rows.get(("SW_24V", "B.Cu"), ("?", ""))
    case(3, "wide track into SW_24V B.Cu: MISS on area, no split",
         rc == 1 and st == "MISS" and "lost" in ln and "split" not in ln, "%s; %s" % (st, ln.split("   ")[-1][:60]))

    # 4 three vias through the In1 GND plane
    s4 = Spec()
    s4.vias += [("SIG_A", 20, 40), ("SIG_A", 30, 40), ("SIG_B", 50, 45)]
    bf4, af4 = pair("c4", s4)
    rc, rows, last, txt = run(bf4, af4)
    st, ln = rows.get(("GND", "In1.Cu"), ("?", ""))
    m = re.search(r"\s([+-]\d+\.\d+)\s+[+-]\d+\.\d+%", ln)
    case(4, "three vias through In1 GND: not a MISS", rc == 0 and st in ("ok", "WARN"),
         "%s, %s mm2" % (st, m.group(1) if m else "?"))

    # 5 case 3 allowed
    rc, rows, last, txt = run(bf3, af3, ["--allow=SW_24V:test: the pump pour is being reshaped"])
    st, ln = rows.get(("SW_24V", "B.Cu"), ("?", ""))
    case(5, "allowed SW_24V: PASS, ALLOW with its reason",
         rc == 0 and st == "ALLOW" and "the pump pour is being reshaped" in ln and "allowed: SW_24V" in last, st)

    # 6 a signal net's pour split
    s = Spec()
    s.tracks.append(("SIG_A", p.F_Cu, 60, 3, 60, 17, 0.25))
    bf, af = pair("c6", s)
    rc, rows, last, txt = run(bf, af)
    st, ln = rows.get(("SIG_POUR", "F.Cu"), ("?", ""))
    case(6, "signal pour split: info, not gated, PASS",
         rc == 0 and st == "info" and "not gated" in ln and "split" in ln, st)

    # 7 the count stays 2 -> 2 but one before island is cut
    sb = Spec()
    sb.tracks.append(("SIG_A", p.B_Cu, 18, 8, 18, 22, 0.25))
    sa = Spec()
    sa.tracks.append(("SIG_A", p.B_Cu, 32, 8, 32, 22, 0.25))
    bf, af = pair("c7", sa, sb)
    rc, rows, last, txt = run(bf, af)
    st, ln = rows.get(("SW_24V", "B.Cu"), ("?", ""))
    case(7, "split with the island count kept (2 -> 2): MISS",
         rc == 1 and st == "MISS" and "2 -> 2" in ln and "now in 2" in ln, st)

    # 8 TEST_PP (Power class by pattern, not on the rail list)
    s = Spec()
    s.tracks.append(("SIG_A", p.F_Cu, 25, 3, 25, 10, 0.25))
    bf, af = pair("c8", s)
    rc, rows, last, txt = run(bf, af, ["-v"])
    st, ln = rows.get(("TEST_PP", "F.Cu"), ("?", ""))
    cls = re.search(r"TEST_PP .*\n\s+power: (.*)", txt)
    case(8, "Power-class TEST_PP split: gated, MISS", rc == 1 and st == "MISS" and "split" in ln,
         "%s, power: %s" % (st, cls.group(1) if cls else "?"))

    # 9 thresholds as options
    rc1, rows1, _, _ = run(bf4, af4, ["--warn-mm2=0.1"])
    rc2, rows2, _, _ = run(bf4, af4, ["--miss-mm2=0.1"])
    s1 = rows1.get(("GND", "In1.Cu"), ("?",))[0]
    s2 = rows2.get(("GND", "In1.Cu"), ("?",))[0]
    case(9, "case 4 with --warn-mm2=0.1 WARNs, with --miss-mm2=0.1 MISSes",
         rc1 == 0 and s1 == "WARN" and rc2 == 1 and s2 == "MISS", "%s, %s" % (s1, s2))

    # 10 a power zone gone
    s = Spec()
    s.zones = [z for z in s.zones if z[0] != "SW_24V"]
    bf, af = pair("c10", s)
    rc, rows, last, txt = run(bf, af)
    st, ln = rows.get(("SW_24V", "B.Cu"), ("?", ""))
    case(10, "SW_24V's pour gone: MISS", rc == 1 and st == "MISS" and "zone gone" in ln, st)

    # 11 an allowance needs a reason
    rc, rows, last, txt = run(bf3, af3, ["--allow=SW_24V"])
    case(11, "--allow without a reason: exit 2, nothing run", rc == 2 and not rows and "needs a reason" in txt,
         "exit %d" % rc)

    # 12 inputs untouched
    changed = [f for f, h in HASHES.items() if sha(f) != h]
    case(12, "no input board written (%d boards)" % len(HASHES), not changed, ", ".join(changed))

    # 13 neck
    s = Spec()
    s.tracks.append(("SIG_A", p.B_Cu, 25, 8, 25, 15.5, 0.25))
    bf, af = pair("c13", s)
    rc, rows, last, txt = run(bf, af)
    st, ln = rows.get(("SW_24V", "B.Cu"), ("?", ""))
    m = re.search(r"\s(\S+) -> (\S+)\s+SW_24V pour", ln)
    nb, na = (m.group(1), m.group(2)) if m else ("?", "?")
    try:
        okn = nb == "-" and 3.5 <= float(na) <= 4.3
    except ValueError:
        okn = False
    case(13, "notch leaving ~4 mm: neck - before, 3.5-4.3 mm after", okn, "%s -> %s, %s" % (nb, na, st))

    print("test_pours: %d cases, %d wrong%s" % (len(ran), len(bad), (": " + ", ".join(map(str, bad))) if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
