#!/usr/bin/env python3
"""Self-test of the pour gate, check_pours.py (2027-01-01; CheckPourGate MUSTs 1-4 added the same day). Run with
KiCad's bundled Python, at nice 20, from anywhere inside the repo:

    $PY Scripts/test_pours.py <scratch dir>

Two kinds of case. Synthetic boards built here with pcbnew, and planted copies of the real board pinned at commit
d37f9de (PINNED, read with `git show` with its .kicad_pro and .kicad_dru; the plants are the checker's, from
CheckPourGate). Each runs through check_pours.py as the gate runs it (a subprocess). The real-board runs take about a
minute each, two at a time; the whole test about 4 minutes.

The synthetic boards are 4 layers, 80 x 60 mm, with the project's own RobotBoardV1.kicad_pro and .kicad_dru beside
each (its net classes and clearances). TEST_PP is a Power-class net (by a pattern added to the copy) that isn't on
rail_rule's list; SIG_POUR is a Default-class net on no list. The zones keep every island (island removal "never"),
so a cut-off piece stays an island. The inner-layer zone keeps 0.5 mm, as the real planes do (a 0.6 mm via costs it
about 2 mm2). Cases:
  1 no change: PASS, every zone "ok", no area change
  2 a signal track across the SW_24V B.Cu pour: MISS (split), and it names the track's net
  3 a wide signal track 15 mm into the pour, no split: MISS on the area loss, not a split
  4 three separate signal vias through the In1 GND plane: not a MISS (PASS, the rows ok or WARN)
  5 case 3 with --allow=SW_24V:<reason>: PASS, the row is ALLOW and shows the reason
  6 SIG_POUR (Default class, on no list) split by a track: gated, MISS (MUST 4: every zone is gated)
  7 a split that keeps the island count (2 -> 2: a divider moved): MISS, one before island now in 2
  8 TEST_PP (Power class, not on the rail list) split: gated, MISS
  9 the thresholds are options: case 4 with --plane-warn-pct=0.1 WARNs, with --plane-miss-pct=0.1 MISSes, with
    --miss-mm2=0.1 stays ok (a plane has no total mm2 line), with --void-warn-mm2=1 WARNs and --void-miss-mm2=1
    MISSes; case 12's outer pour with --miss-pct=1 MISSes
 10 a zone gone from the after board: MISS
 11 --allow without a reason: usage error (exit 2), nothing run
 12 neck: a track notch leaving about 4 mm of a 10 mm pour: the new neck 3.5-4.3 mm; no neck WARN (over 2 mm)
 13 14 separate signal vias through In1 GND: over 20 mm2 but under 2 %: PASS, the row ok or WARN on rule "plane";
    able to fail: the same boards with --plane-miss-pct=0.5 MISS
 14 a wide In1 track taking 2-5 % of the plane: MISS; able to pass: with --plane-miss-pct=10 and
    --void-miss-mm2=1000 it doesn't MISS
 15 a second notch narrowing case 12's 4.1 mm neck to about 1.5 mm (area loss under the WARN lines): SW_24V is a
    high-current net, so MISS on the neck (the lead, 2027-01-01)
 16 control for 15: narrowed to about 2.35 mm (over 2.0 mm): ok
 17 case 15 on a TEST_PP pour (not high-current): WARN on the neck, PASS
 18 the checker's P2c, synthetic: SW_24V's pour already has a 1.0 mm neck; a second notch elsewhere cuts a 10 mm
    corridor to about 1.8 mm. The one-minimum neck missed it; the width-by-width count must MISS it (high-current)
 19 the before board has no .kicad_pro beside it: exit 2, nothing run (MUST 1)
 20 the after board has no .kicad_dru beside it: exit 2, nothing run
 21 stale files in --scratch/before and --scratch/after are gone after the run (each emptied before the copy)
 22 a lone via through In1 GND: ok (one void of about 2 mm2)
 23 five vias in a row, 1 mm pitch: WARN (one void of 4-10 mm2)
 24 seven vias in a row: MISS (one void over 10 mm2)
 25 a 4 x 4 mm keep-out in In1 GND: MISS (a 16 mm2 void, under 1 % of the plane)
 26 a via joining two 3-via holes (about 5 mm2 each) in In1 GND into one of about 11 mm2: WARN (joined hole, GND),
    with the "joins holes" info line
 Real board (PINNED), one run per planted board:
 27 P2a + P2c + a lone via: PACK_PROT B.Cu cut to 1.5 mm and SW_24V F.Cu's 5.8 mm corridor cut to 1.8 mm both MISS
    on the neck (high-current); In1 GND and In2 3V3 ok for the lone via
 28 five vias in a row at (292, 66): In1 GND WARN on the void (about 8 mm2), PASS
 29 seven vias in a row: In1 GND MISS on the void (about 11 mm2)
 30 a 4 x 4 mm keep-out in In1 GND at (234, 66): MISS on the void (16 mm2)
 31 the inputs are never written (their sha256 before and after every run above)
 32 --allow-file: a WARN row leaves case 3's area MISS a MISS; a MISS row (layer *) makes it ALLOW; each is printed
    as an "allowed:" line
 33 case 15 on a BRAKE_PWR pour (high-current since the re-check of 6f069e3; today BRAKE_PWR has tracks, no pour):
    MISS on the neck
 The self-compare guard (job_guard.py; Wags, after the re-check of 6f069e3; committed boards, the lead, after
 4cf6a4d), each case through both check_pours and copper_diff, on real committed boards (git show) of OLDER 0a86f88,
 PINNED d37f9de and its child 9efe4cc (the same board as PINNED):
 34 a job run, OLDER -> PINNED: the guard passes, the commits and boards in the header (a full check_pours run; and
    without the options: "commits: none given")
 35 a self-compare (the same commit twice): both FAIL, nothing compared
 36 prev not an ancestor of cur: both FAIL
 37 identical boards without --board-unchanged: both FAIL
 38 identical boards with --board-unchanged <reason>: both PASS, the reason in the header
 39 --board-unchanged with boards that differ: both FAIL
 40 --board-unchanged with an empty reason: both FAIL
 41 only --prev-commit: both FAIL
 42 a previous board that isn't prev's committed board (one byte added): both FAIL
 43 a current board that isn't cur's committed board: both FAIL
 44 that board with --cur-uncommitted <reason>: the guard passes, UNCOMMITTED and the reason in the header
 45 --cur-uncommitted with an empty reason: both FAIL
 46 --cur-uncommitted with cur's committed board: both FAIL
 (after 22f332a; case 35 now has the flag and the same committed board, so only the self-compare guard stops it)
 47 --board-unchanged with --cur-uncommitted: both FAIL
 48-51 a previous .kicad_pro or .kicad_dru, or a current one, that isn't its commit's: both FAIL
 52-64 a mutant of job_guard.py per guard (same, ancestor, unchanged, flag, reason, both, prevboard, curboard,
    uncreason, uncflag, twoflags, prevproj, curproj: its "if" made False): each lets its case's inputs through, or
    fails them without the guard's message, so removing a guard fails that case
Ends "test_pours: N cases, M wrong". The line "tested:" names the sha256 of check_pours.py, pour_rules.py, this
file and job_guard.py, so gate_check can tell a log of today's scripts from an older one, or from a weakened self-test.
"""
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import uuid

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else None
PY = sys.executable
PRO = os.path.join(HERE, "..", "RobotBoardV1.kicad_pro")
DRU = os.path.join(HERE, "..", "RobotBoardV1.kicad_dru")
PINNED = "d37f9de"          # the real board the plants were measured on (CheckPourGate)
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


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


class Spec:
    """A synthetic board: zones [(net, layer, name, [(x, y)...])], tracks [(net, layer, x0, y0, x1, y1, width)],
    vias [(net, x, y)], keep-outs [(layer, x0, y0, x1, y1)] (no fill)."""
    def __init__(self):
        self.zones = [("SW_24V", p.B_Cu, "SW_24V pour", [(10, 10), (40, 10), (40, 20), (10, 20)]),
                      ("GND", p.In1_Cu, "In1 GND", [(5, 25), (75, 25), (75, 55), (5, 55)]),
                      ("SIG_POUR", p.F_Cu, "signal pour", [(45, 5), (75, 5), (75, 15), (45, 15)]),
                      ("TEST_PP", p.F_Cu, "TEST_PP pour", [(10, 5), (40, 5), (40, 8), (10, 8)])]
        self.tracks = []
        self.vias = []
        self.keepouts = []

    def copy(self):
        s = Spec()
        s.zones, s.tracks, s.vias, s.keepouts = list(self.zones), list(self.tracks), list(self.vias), \
            list(self.keepouts)
        return s


def build(spec, path):
    b = p.BOARD()
    b.SetCopperLayerCount(4)
    nets = {}
    for n in ("GND", "SW_24V", "SIG_A", "SIG_B", "SIG_POUR", "TEST_PP", "BRAKE_PWR"):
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
        z.SetLocalClearance(mm(0.5 if L not in (p.F_Cu, p.B_Cu) else 0.3))
        z.SetPadConnection(p.ZONE_CONNECTION_FULL)
        b.Add(z)
    for L, x0, y0, x1, y1 in spec.keepouts:
        z = p.ZONE(b)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowVias(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetLayer(L)
        z.SetZoneName("test keep-out")
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            ol.Append(mm(x), mm(y))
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
    shutil.copyfile(DRU, os.path.splitext(path)[0] + ".kicad_dru")
    HASHES[path] = sha(path)
    return path


def run(bf, af, extra=()):
    r = subprocess.run(["nice", "-n", "20", PY, os.path.join(HERE, "check_pours.py"), bf, af] + list(extra),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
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


def tail(ln, zone):
    return ln.split(zone)[-1]


def col(ln, zone):
    """The neck / void column of a row: (old, new) for 'a -> b', else (text, None)."""
    m = re.search(r"\s(\S+) -> (\S+)\s+(?:outer|plane)\s+" + re.escape(zone), ln)
    if m:
        return m.group(1), m.group(2)
    m = re.search(r"\s(void \S+|same|-|off)\s+(?:outer|plane)\s+" + re.escape(zone), ln)
    return (m.group(1) if m else "?"), None


def fnum(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


# ---- the real board, pinned ----

def strip_fills(t):
    """The board text without its (filled_polygon ...) blocks, so no stored fill can re-net a planted item on load
    (the gate refills anyway)."""
    out, i = [], 0
    while True:
        j = t.find("(filled_polygon", i)
        if j < 0:
            out.append(t[i:])
            break
        k = t.rfind("\n", 0, j) + 1
        out.append(t[i:k])
        d, m = 0, j
        while True:
            c = t[m]
            if c == "(":
                d += 1
            elif c == ")":
                d -= 1
                if d == 0:
                    break
            m += 1
        i = t.find("\n", m) + 1
    return "".join(out)


def seg(net, lay, x0, y0, x1, y1, w):
    return ('\t(segment\n\t\t(start %g %g)\n\t\t(end %g %g)\n\t\t(width %g)\n\t\t(layer "%s")\n\t\t(net "%s")\n'
            '\t\t(uuid "%s")\n\t)\n' % (x0, y0, x1, y1, w, lay, net, uuid.uuid4()))


def via(net, x, y):
    return ('\t(via\n\t\t(at %g %g)\n\t\t(size 0.6)\n\t\t(drill 0.3)\n\t\t(layers "F.Cu" "B.Cu")\n\t\t(net "%s")\n'
            '\t\t(uuid "%s")\n\t)\n' % (x, y, net, uuid.uuid4()))


def keepout(lay, x0, y0, x1, y1):
    return ('\t(zone\n\t\t(layer "%s")\n\t\t(uuid "%s")\n\t\t(name "planted 4x4 hole")\n\t\t(hatch edge 0.5)\n'
            '\t\t(connect_pads\n\t\t\t(clearance 0)\n\t\t)\n\t\t(min_thickness 0.25)\n\t\t(keepout\n'
            '\t\t\t(tracks allowed)\n\t\t\t(vias allowed)\n\t\t\t(pads allowed)\n\t\t\t(copperpour not_allowed)\n'
            '\t\t\t(footprints allowed)\n\t\t)\n\t\t(fill\n\t\t\t(thermal_gap 0.5)\n\t\t\t(thermal_bridge_width 0.5)\n'
            '\t\t)\n\t\t(polygon\n\t\t\t(pts\n\t\t\t\t(xy %g %g) (xy %g %g) (xy %g %g) (xy %g %g)\n'
            '\t\t\t)\n\t\t)\n\t)\n'
            % (lay, uuid.uuid4(), x0, y0, x1, y0, x1, y1, x0, y1))


SIG = "PF_ATL"           # a signal net; every planted item touches no other copper (the checker's netprobe3)
C1, C2 = (234.0, 66.0), (292.0, 66.0)    # clear 12 x 12 mm spots of In1 GND on PINNED (the checker's plant.py)
REAL = {
    27: [seg(SIG, "B.Cu", 95.5, 177.5, 89.15, 177.5, 0.3),        # P2a: PACK_PROT B.Cu's 7.0 mm to 1.5 mm
         seg(SIG, "F.Cu", 81.0, 140.0, 85.85, 140.0, 0.1),        # P2c: SW_24V F.Cu's 5.8 mm corridor to 1.8 mm
         via(SIG, C2[0], C2[1])],                                 # a lone via
    28: [via(SIG, C2[0] - 2 + k, C2[1]) for k in range(5)],       # W2fence5
    29: [via(SIG, C2[0] - 3 + k, C2[1]) for k in range(7)],       # W4fence7
    30: [keepout("In1.Cu", C1[0] - 2, C1[1] - 2, C1[0] + 2, C1[1] + 2)],   # W1hole4x4
}


def real_boards():
    """PINNED's board and project under SCR/real/before, and one planted copy per REAL case."""
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=HERE, stdout=subprocess.PIPE,
                         universal_newlines=True, check=True).stdout.strip()
    rel = os.path.relpath(os.path.join(HERE, "..", "RobotBoardV1"), top)
    d = os.path.join(SCR, "real", "before")
    shutil.rmtree(os.path.join(SCR, "real"), ignore_errors=True)
    os.makedirs(d)
    for ext in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
        data = subprocess.run(["git", "show", "%s:%s%s" % (PINNED, rel, ext)], cwd=top, stdout=subprocess.PIPE,
                              check=True).stdout
        open(os.path.join(d, "RobotBoardV1" + ext), "wb").write(data)
    bf = os.path.join(d, "RobotBoardV1.kicad_pcb")
    base = strip_fills(open(bf).read()).rstrip()
    assert base.endswith(")")
    out = {}
    for n, items in REAL.items():
        dn = os.path.join(SCR, "real", "c%d" % n)
        os.makedirs(dn)
        af = os.path.join(dn, "RobotBoardV1.kicad_pcb")
        open(af, "w").write(base[:-1] + "".join(items) + ")\n")
        for ext in (".kicad_pro", ".kicad_dru"):
            shutil.copyfile(os.path.join(d, "RobotBoardV1" + ext), os.path.join(dn, "RobotBoardV1" + ext))
        HASHES[af] = sha(af)
        out[n] = af
    HASHES[bf] = sha(bf)
    return bf, out


CHILD = "9efe4cc"          # a child of PINNED with the same board (the guard's board-unchanged cases)
OLDER = "0a86f88"          # an ancestor of PINNED with a different board (MainBoardMerge5 step 3, H5)
GUARDS = {"same": 35, "ancestor": 36, "unchanged": 37, "flag": 39, "reason": 40, "both": 41, "prevboard": 42,
          "curboard": 43, "uncreason": 45, "uncflag": 46, "twoflags": 47, "prevproj": 48, "curproj": 50}


def run_cd(bf, af, extra=()):
    r = subprocess.run(["nice", "-n", "20", PY, os.path.join(HERE, "copper_diff.py"), bf, af, "--allow=SIG_A"] +
                       list(extra),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    txt = "\n".join(ln for ln in r.stdout.splitlines() if not any(f in ln.lower() for f in FILT))
    return r.returncode, txt


def committed(tag, commit, add=None):
    """<commit>'s board, .kicad_pro and .kicad_dru (git show) under SCR/guard/<tag>; add = {ext: bytes} appended to
    that file make one that is in no commit."""
    top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=HERE, stdout=subprocess.PIPE,
                         universal_newlines=True, check=True).stdout.strip()
    rel = os.path.relpath(os.path.join(HERE, "..", "RobotBoardV1"), top)
    d = os.path.join(SCR, "guard", tag)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for ext in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
        data = subprocess.run(["git", "show", "%s:%s%s" % (commit, rel, ext)], cwd=top, stdout=subprocess.PIPE,
                              check=True).stdout
        open(os.path.join(d, "RobotBoardV1" + ext), "wb").write(data + (add or {}).get(ext, b""))
    bf = os.path.join(d, "RobotBoardV1.kicad_pcb")
    HASHES[bf] = sha(bf)
    return bf


def guard_cases(pool):
    """34-64: the self-compare guard (job_guard.py) through check_pours and copper_diff, on real committed boards,
    and a mutant per guard."""
    bA, bP, bP2 = committed("A", OLDER), committed("P", PINNED), committed("P2", PINNED)
    bAx, bPx = committed("Ax", OLDER, {".kicad_pcb": b"\n"}), committed("Px", PINNED, {".kicad_pcb": b"\n"})
    bA2 = committed("A2", OLDER)
    bApro, bAdru = committed("Apro", OLDER, {".kicad_pro": b"\n"}), committed("Adru", OLDER, {".kicad_dru": b"\n"})
    bPpro, bPdru = committed("Ppro", PINNED, {".kicad_pro": b"\n"}), committed("Pdru", PINNED, {".kicad_dru": b"\n"})
    ok_c = ["--prev-commit=" + OLDER, "--cur-commit=" + PINNED]
    un_c = ["--prev-commit=" + PINNED, "--cur-commit=" + CHILD]
    why = "schematic-only job (test)"
    unc = "a test run's board, in no commit (test)"
    inputs = {   # case: (before, after, options, the guard's message or None for a pass)
        34: (bA, bP, ok_c, None),
        35: (bP, bP2, ["--prev-commit=" + PINNED, "--cur-commit=" + PINNED, "--board-unchanged=" + why],
             "self-compare"),
        36: (bP, bA, ["--prev-commit=" + PINNED, "--cur-commit=" + OLDER], "isn't an ancestor"),
        37: (bP, bP2, un_c, "same file"),
        38: (bP, bP2, un_c + ["--board-unchanged", why], None),
        39: (bA, bP, ok_c + ["--board-unchanged=" + why], "boards differ"),
        40: (bP, bP2, un_c + ["--board-unchanged="], "--board-unchanged needs a reason"),
        41: (bA, bP, ["--prev-commit=" + OLDER], "needs both"),
        42: (bAx, bP, ok_c, "the previous board"),
        43: (bA, bPx, ok_c, "the current board"),
        44: (bA, bPx, ok_c + ["--cur-uncommitted", unc], None),
        45: (bA, bPx, ok_c + ["--cur-uncommitted="], "--cur-uncommitted needs a reason"),
        46: (bA, bP, ok_c + ["--cur-uncommitted=" + unc], "but the current board is"),
        47: (bA, bA2, ok_c + ["--board-unchanged=" + why, "--cur-uncommitted=" + unc], "together"),
        48: (bApro, bP, ok_c, "the previous project files"),
        49: (bAdru, bP, ok_c, "the previous project files"),
        50: (bA, bPpro, ok_c, "the current project files"),
        51: (bA, bPdru, ok_c, "the current project files"),
    }
    text = {34: "a job run, prev %s, cur %s, each its commit's board: the guard passes in both, the commits and "
                "boards in the header; without the options the header says none given" % (OLDER, PINNED),
            35: "a self-compare (%s twice, its committed board both sides, with --board-unchanged): both FAIL "
                "before comparing" % PINNED,
            36: "prev not an ancestor of cur (%s -> %s): both FAIL" % (PINNED, OLDER),
            37: "identical boards without --board-unchanged: both FAIL",
            38: "identical boards with --board-unchanged <reason> (space form): both PASS, the reason in the header",
            39: "--board-unchanged with boards that differ: both FAIL",
            40: "--board-unchanged with an empty reason: both FAIL",
            41: "only --prev-commit: both FAIL",
            42: "a previous board that isn't prev's committed board (one byte added): both FAIL",
            43: "a current board that isn't cur's committed board: both FAIL",
            44: "that board with --cur-uncommitted <reason>: the guard passes in both, UNCOMMITTED and the reason "
                "in the header",
            45: "--cur-uncommitted with an empty reason: both FAIL",
            46: "--cur-uncommitted with cur's committed board: both FAIL",
            47: "--board-unchanged with --cur-uncommitted (prev's board passed as cur's): both FAIL",
            48: "a previous .kicad_pro that isn't prev's committed one (one byte added): both FAIL",
            49: "a previous .kicad_dru that isn't prev's committed one: both FAIL",
            50: "a current .kicad_pro that isn't cur's committed one: both FAIL",
            51: "a current .kicad_dru that isn't cur's committed one: both FAIL"}
    full = {c: subprocess.run(["git", "-C", HERE, "rev-parse", c], stdout=subprocess.PIPE, universal_newlines=True
                              ).stdout.strip() for c in (PINNED, CHILD, OLDER)}
    # the passes run check_pours on the real board (a full refill each), in the pool with the real plants
    real = {n: pool.submit(run, inputs[n][0], inputs[n][1], inputs[n][2] + ["--scratch=" + os.path.join(
        SCR, "guard", "scr%d" % n)]) for n in (34, 38, 44)}
    s = Spec()
    s.vias.append(("SIG_A", 30, 40))
    sbf, saf = pair("g0", s)
    rc0, _, _, t0 = run(sbf, saf)
    for n, (b_, a_, opt, msg) in sorted(inputs.items()):
        rc1, rows1, last1, t1 = real[n].result() if n in real else run(b_, a_, opt)
        rc2, t2 = run_cd(b_, a_, opt)
        last2 = t2.strip().splitlines()[-1] if t2.strip() else ""
        if msg is None:
            pc, cc = (PINNED, CHILD) if n == 38 else (OLDER, PINNED)
            want = "commits: prev %s cur %s " % (full[pc], full[cc])
            ok = rc1 in (0, 1) and "(guard:" not in last1 and last1.startswith("check_pours: ") and \
                rc2 in (0, 1) and "(guard:" not in last2 and last2.startswith("copper_diff: ")
            ok = ok and want in t1 and ("copper_diff: " + want) in t2
            bl = "boards: prev %s pcb %s pro " % (full[pc][:12], HASHES[b_][:16])
            ok = ok and bl in t1 and ("copper_diff: " + bl) in t2
            if n == 38:
                ok = ok and rc1 == 0 and last1.startswith("check_pours: PASS") and last2 == "copper_diff: PASS" and \
                    "board unchanged: YES, allowed: %s" % why in t1 and \
                    "copper_diff: board unchanged: YES, allowed: %s" % why in t2
            elif n == 44:
                ok = ok and all("UNCOMMITTED (a test run only; gate_check refuses it), allowed: %s" % unc in x
                                for x in (t1, t2))
            else:
                ok = ok and "board unchanged: no" in t1 and "copper_diff: board unchanged: no" in t2 and \
                    re.search(r"; cur %s pcb \w+ pro \w+ dru \w+, all committed$" % full[cc][:12], t1, re.M) and \
                    rc0 == 0 and "commits: none given" in t0
        else:
            ok = rc1 == 1 and not rows1 and last1.startswith("check_pours: FAIL (guard: ") and msg in last1 and \
                rc2 == 1 and last2.startswith("copper_diff: FAIL (guard: ") and msg in last2 and "refilled" not in t1
        case(n, text[n], ok, "%s / %s" % (last1[:80], last2[:80]))

    # 52-64 a mutant per guard: that guard's "if" made False must let its case's inputs through (or fail them for
    # another reason, without the guard's message)
    import importlib.util
    src = open(os.path.join(HERE, "job_guard.py")).read()
    marks = re.findall(r"# GUARD:(\w+)", src)
    for k, (g, n) in enumerate(sorted(GUARDS.items(), key=lambda kv: kv[1])):
        mut = re.sub(r"if .*:  # GUARD:%s$" % g, "if False:  # GUARD:%s (mutant)" % g, src, count=1, flags=re.M)
        mut = mut.replace("HERE = os.path.dirname(os.path.abspath(__file__))", "HERE = %r" % HERE)
        mp = os.path.join(SCR, "job_guard_mut_%s.py" % g)
        open(mp, "w").write(mut)
        spec = importlib.util.spec_from_file_location("job_guard_mut_%s" % g, mp)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        b_, a_, opt, msg = inputs[n]
        _, got = m.take_options(opt)
        try:
            m.check(got, b_, a_)
            caught, what = True, "let through"
        except m.GuardError as e:
            caught, what = msg not in str(e), "still raises: %s" % str(e)[:60]
        except Exception as e:          # a mutant that crashes instead of naming the guard also goes wrong
            caught, what = True, "crashes: %s" % type(e).__name__
        case(52 + k, "mutant without the %r guard: case %d's inputs go wrong (the case catches it)" % (g, n),
             caught and mut != src and sorted(marks) == sorted(GUARDS), what)


def main():
    if not SCR:
        print(__doc__)
        return 2
    os.makedirs(SCR, exist_ok=True)
    print("tested: " + ", ".join("%s sha256=%s" % (f, sha(os.path.join(HERE, f))[:16]) for f in
                                 ("check_pours.py", "pour_rules.py", "test_pours.py", "job_guard.py")))

    # the real-board runs go first, in the background, two at a time
    rbf, rafs = real_boards()
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=2)
    futs = {n: pool.submit(run, rbf, af, ["--scratch=" + os.path.join(SCR, "real", "scr%d" % n)])
            for n, af in sorted(rafs.items())}

    # 1 no change
    bf, af = pair("c1", Spec())
    rc, rows, last, txt = run(bf, af)
    same = len(rows) == 4 and all(st == "ok" and re.search(r"\s[+-]0\.00\s+[+-]0\.00%", ln) and " same " in ln
                                  for k, (st, ln) in rows.items())
    case(1, "no change: PASS, every zone ok, no area change", rc == 0 and last.startswith("check_pours: PASS") and
         same, "%d rows, %s" % (len(rows), last[:60]))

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
         "%s, %s mm2, %s" % (st, m.group(1) if m else "?", col(ln, "In1 GND")[0]))

    # 5 case 3 allowed
    rc, rows, last, txt = run(bf3, af3, ["--allow=SW_24V:test: the pump pour is being reshaped"])
    st, ln = rows.get(("SW_24V", "B.Cu"), ("?", ""))
    case(5, "allowed SW_24V: PASS, ALLOW with its reason",
         rc == 0 and st == "ALLOW" and "the pump pour is being reshaped" in ln and "allowed: SW_24V" in last, st)

    # 6 a Default-class pour on no list, split: gated
    s = Spec()
    s.tracks.append(("SIG_A", p.F_Cu, 60, 3, 60, 17, 0.25))
    bf, af = pair("c6", s)
    rc, rows, last, txt = run(bf, af, ["-v"])
    st, ln = rows.get(("SIG_POUR", "F.Cu"), ("?", ""))
    case(6, "SIG_POUR (Default class, on no list) split: gated, MISS",
         rc == 1 and st == "MISS" and "split" in ln and "SIG_POUR F.Cu" in last, st)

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

    # 9 thresholds as options (the outer half runs after case 12 builds its boards)
    res9 = []
    for opt, want in ((["--plane-warn-pct=0.1"], (0, "WARN")), (["--plane-miss-pct=0.1"], (1, "MISS")),
                      (["--miss-mm2=0.1", "--warn-mm2=0.1"], (0, "ok")), (["--void-warn-mm2=1"], (0, "WARN")),
                      (["--void-miss-mm2=1"], (1, "MISS"))):
        rc_, rows_, _, _ = run(bf4, af4, opt)
        s_ = rows_.get(("GND", "In1.Cu"), ("?",))[0]
        res9.append(((rc_, s_) == want, "%s %s" % (opt[0][2:], s_)))
    nine = all(ok for ok, _ in res9)
    nine_got = ", ".join(g for _, g in res9)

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

    # 12 neck
    s = Spec()
    s.tracks.append(("SIG_A", p.B_Cu, 25, 8, 25, 15.5, 0.25))
    bf, af = pair("c12", s)
    rc, rows, last, txt = run(bf, af)
    st, ln = rows.get(("SW_24V", "B.Cu"), ("?", ""))
    nb, na = col(ln, "SW_24V pour")
    okn = fnum(na) is not None and 3.5 <= fnum(na) <= 4.3
    case(12, "notch leaving ~4 mm: a new neck of 3.5-4.3 mm, no neck WARN",
         okn and "neck" not in tail(ln, "SW_24V pour"), "%s -> %s, %s" % (nb, na, st))
    bf12, af12 = bf, af

    # 9, the outer half: case 12's pour (1.7 %) with --miss-pct=1
    rc4, rows4, _, _ = run(bf12, af12, ["--miss-pct=1", "--no-necks"])
    s4o = rows4.get(("SW_24V", "B.Cu"), ("?",))[0]
    case(9, "thresholds are options: planes by --plane-*-pct and --void-*, outer by --miss-pct",
         nine and rc4 == 1 and s4o == "MISS", nine_got + ", outer --miss-pct=1 " + s4o)

    # 13 fourteen vias through In1 GND
    s13 = Spec()
    s13.vias += [("SIG_A" if k % 2 else "SIG_B", 12 + 4 * k, 35 + 10 * (k % 2)) for k in range(14)]
    bf13, af13 = pair("c13", s13)
    rc, rows, last, txt = run(bf13, af13)
    st, ln = rows.get(("GND", "In1.Cu"), ("?", ""))
    m = re.search(r"\s[+-](\d+\.\d+)\s+[+-](\d+\.\d+)%", ln)
    lossmm, losspct = (float(m.group(1)), float(m.group(2))) if m else (0, 0)
    rcx, rowsx, _, _ = run(bf13, af13, ["--plane-miss-pct=0.5"])
    sx = rowsx.get(("GND", "In1.Cu"), ("?",))[0]
    case(13, "14 vias through In1 GND: over 20 mm2, under 2 %: PASS (ok or WARN, rule plane); MISS at 0.5 %",
         rc == 0 and st in ("ok", "WARN") and " plane " in ln and lossmm > 20 and losspct < 2 and rcx == 1 and
         sx == "MISS", "%s, %.2f mm2, %.2f %%; with --plane-miss-pct=0.5: %s" % (st, lossmm, losspct, sx))

    # 14 a wide In1 track: 2-5 % of the plane
    s14 = Spec()
    s14.tracks.append(("SIG_A", p.In1_Cu, 10, 40, 30, 40, 2.0))
    bf14, af14 = pair("c14", s14)
    rc, rows, last, txt = run(bf14, af14)
    st, ln = rows.get(("GND", "In1.Cu"), ("?", ""))
    m = re.search(r"\s[+-](\d+\.\d+)\s+[+-](\d+\.\d+)%", ln)
    losspct = float(m.group(2)) if m else 0
    rcx, rowsx, _, _ = run(bf14, af14, ["--plane-miss-pct=10", "--void-miss-mm2=1000"])
    sx = rowsx.get(("GND", "In1.Cu"), ("?",))[0]
    case(14, "In1 loss of 2-5 %: MISS; with --plane-miss-pct=10 --void-miss-mm2=1000 not a MISS",
         rc == 1 and st == "MISS" and 2 < losspct < 5 and rcx == 0 and sx in ("ok", "WARN"),
         "%s, %.2f %%; with the options: %s" % (st, losspct, sx))

    # 15, 16, 17 a second notch from the other side narrows case 12's neck
    s_pp = s.copy()
    s_pp.zones[0] = ("TEST_PP", p.B_Cu, "TEST_PP wide pour", s.zones[0][3])
    s_br = s.copy()
    s_br.zones[0] = ("BRAKE_PWR", p.B_Cu, "BRAKE_PWR pour", s.zones[0][3])
    for n, ye, want, base, net, zone in ((15, 17.85, "MISS", s, "SW_24V", "SW_24V pour"),
                                         (16, 18.7, "ok", s, "SW_24V", "SW_24V pour"),
                                         (17, 17.85, "WARN", s_pp, "TEST_PP", "TEST_PP wide pour"),
                                         (33, 17.85, "MISS", s_br, "BRAKE_PWR", "BRAKE_PWR pour")):
        sa = base.copy()
        sa.tracks.append(("SIG_B", p.B_Cu, 25, 22, 25, ye, 0.25))
        bfn, afn = pair("c%d" % n, sa, base)
        rc, rows, last, txt = run(bfn, afn)
        st, ln = rows.get((net, "B.Cu"), ("?", ""))
        nb, na = col(ln, zone)
        tl = tail(ln, zone)
        if want == "MISS":
            ok = rc == 1 and st == "MISS" and "neck" in tl and "high-current" in tl and "lost" not in tl
            text = "second notch, neck to ~1.5 mm on %s (high-current): MISS on the neck" % net
        elif want == "WARN":
            ok = rc == 0 and st == "WARN" and "neck" in tl and "lost" not in tl
            text = "the same on TEST_PP (not high-current): WARN on the neck, PASS"
        else:
            ok = rc == 0 and st == "ok"
            text = "control: neck to ~2.35 mm (over 2.0): ok"
        case(n, text, ok, "%s, neck %s -> %s%s" % (st, nb, na, tl[:70]))

    # 18 P2c, synthetic: a new neck where the pour's minimum is elsewhere
    sb = Spec()
    sb.tracks.append(("SIG_A", p.B_Cu, 15, 8, 15, 18.575, 0.25))       # an existing 1.0 mm neck at x 15
    sa = sb.copy()
    sa.tracks.append(("SIG_B", p.B_Cu, 30, 22, 30, 12.225, 0.25))      # the 10 mm corridor at x 30 cut to 1.8 mm
    bf, af = pair("c18", sa, sb)
    rc, rows, last, txt = run(bf, af)
    st, ln = rows.get(("SW_24V", "B.Cu"), ("?", ""))
    nb, na = col(ln, "SW_24V pour")
    tl = tail(ln, "SW_24V pour")
    case(18, "P2c synthetic: a 1.8 mm cut beside an older 1.0 mm neck: MISS on the neck (high-current)",
         rc == 1 and st == "MISS" and "neck" in tl and fnum(na) is not None and 1.6 <= fnum(na) <= 2.0 and
         "split" not in tl, "%s, neck %s -> %s" % (st, nb, na))

    # 19, 20 no project beside a board (MUST 1)
    bf, af = pair("c19", Spec())
    os.remove(os.path.splitext(bf)[0] + ".kicad_pro")
    rc, rows, last, txt = run(bf, af)
    case(19, "the before board without its .kicad_pro: exit 2, nothing run",
         rc == 2 and not rows and "no B.kicad_pro" in txt and "refilled" not in txt, "exit %d: %s" % (rc, last[:70]))
    bf, af = pair("c20", Spec())
    os.remove(os.path.splitext(af)[0] + ".kicad_dru")
    rc, rows, last, txt = run(bf, af)
    case(20, "the after board without its .kicad_dru: exit 2, nothing run",
         rc == 2 and not rows and "no B.kicad_dru" in txt and "refilled" not in txt, "exit %d: %s" % (rc, last[:70]))

    # 21 stale files in the scratch folders
    sc = os.path.join(SCR, "c21", "scratch")
    stale = []
    for tag in ("before", "after"):
        os.makedirs(os.path.join(sc, tag), exist_ok=True)
        for f in ("B.kicad_pro", "Old.kicad_pro", "stale.txt"):
            stale.append(os.path.join(sc, tag, f))
            open(stale[-1], "w").write("stale, from an earlier run\n")
    bf, af = pair("c21", Spec())
    rc, rows, last, txt = run(bf, af, ["--scratch=" + sc])
    left = [f for f in stale if os.path.exists(f) and "stale" in open(f).read()]
    case(21, "stale files in --scratch/before and /after: gone after the run, PASS",
         rc == 0 and not left and last.startswith("check_pours: PASS"), "left: %s" % (left or "none"))

    # 22-25 voids in In1 GND
    for n, vias_, kos, want, text in (
            (22, [("SIG_A", 30, 40)], [], "ok", "a lone via: ok"),
            (23, [("SIG_A", 30 + k, 40) for k in range(5)], [], "WARN", "five vias in a row: WARN on the void"),
            (24, [("SIG_A", 30 + k, 40) for k in range(7)], [], "MISS", "seven vias in a row: MISS on the void"),
            (25, [], [(p.In1_Cu, 28, 38, 32, 42)], "MISS", "a 4 x 4 mm keep-out: MISS on the void")):
        sa = Spec()
        sa.vias += vias_
        sa.keepouts += kos
        bf, af = pair("c%d" % n, sa)
        rc, rows, last, txt = run(bf, af)
        st, ln = rows.get(("GND", "In1.Cu"), ("?", ""))
        v = col(ln, "In1 GND")[0]
        tl = tail(ln, "In1 GND")
        ok = st == want and (rc == 1) == (want == "MISS") and v.startswith("void")
        if want != "ok":
            ok = ok and "one void" in tl
        case(n, text, ok, "%s, %s%s" % (st, v, tl[:60]))

    # 26 a via joining two holes of GND
    sb = Spec()
    sb.vias += [("SIG_A", 20 + k, 40) for k in range(3)] + [("SIG_A", 24.4 + k, 40) for k in range(3)]
    sa = sb.copy()
    sa.vias.append(("SIG_B", 23.2, 40))
    bf, af = pair("c26", sa, sb)
    rc, rows, last, txt = run(bf, af)
    st, ln = rows.get(("GND", "In1.Cu"), ("?", ""))
    tl = tail(ln, "In1 GND")
    case(26, "a via joining two 3-via holes into one over 10 mm2 on GND: WARN (joined hole), PASS",
         rc == 0 and st == "WARN" and "joins 2 holes" in tl and "joins holes:" in txt and "one void" not in tl,
         "%s%s" % (st, tl[:80]))

    # 32 the allow-file's levels
    afw, afm = os.path.join(SCR, "allow_warn.tsv"), os.path.join(SCR, "allow_miss.tsv")
    open(afw, "w").write("# test\nSW_24V\tB.Cu\tWARN\tthe pump pour is being reshaped (test)\n")
    open(afm, "w").write("# test\nSW_24V\t*\tMISS\tthe pump pour is being reshaped (test)\n")
    rcw, rowsw, lastw, txtw = run(bf3, af3, ["--allow-file=" + afw])
    rcm, rowsm, lastm, txtm = run(bf3, af3, ["--allow-file=" + afm])
    sw_, sm_ = rowsw.get(("SW_24V", "B.Cu"), ("?",))[0], rowsm.get(("SW_24V", "B.Cu"), ("?",))[0]
    case(32, "allow-file: a WARN row leaves case 3's MISS a MISS; a MISS row makes it ALLOW; both printed",
         rcw == 1 and sw_ == "MISS" and "allowed up to WARN only" in txtw and
         "allowed: SW_24V on B.Cu up to WARN: the pump pour is being reshaped (test)" in txtw and
         rcm == 0 and sm_ == "ALLOW" and "allowed: SW_24V on every layer up to MISS:" in txtm,
         "WARN row: %s, exit %d; MISS row: %s, exit %d" % (sw_, rcw, sm_, rcm))

    guard_cases(pool)

    # 27-30 the real board
    for n in sorted(futs):
        rc, rows, last, txt = futs[n].result()
        if n == 27:
            a_st, a_ln = rows.get(("PACK_PROT", "B.Cu"), ("?", ""))
            c_st, c_ln = rows.get(("SW_24V", "F.Cu"), ("?", ""))
            g_st = rows.get(("GND", "In1.Cu"), ("?",))[0]
            v_st = rows.get(("3V3", "In2.Cu"), ("?",))[0]
            a_nk, c_nk = col(a_ln, "PACK_PROT pour"), col(c_ln, "SW_24V pour")
            ok = rc == 1 and a_st == "MISS" and "neck" in tail(a_ln, "PACK_PROT pour") and c_st == "MISS" and \
                "neck" in tail(c_ln, "SW_24V pour") and g_st == "ok" and v_st == "ok" and \
                "split" not in a_ln + c_ln
            case(27, "real P2a (PACK_PROT B.Cu to 1.5 mm) and P2c (SW_24V F.Cu to 1.8 mm): MISS on the neck; "
                 "a lone via: ok", ok, "P2a %s %s -> %s, P2c %s %s -> %s, In1 GND %s, In2 3V3 %s" % (
                     a_st, a_nk[0], a_nk[1], c_st, c_nk[0], c_nk[1], g_st, v_st))
        else:
            st, ln = rows.get(("GND", "In1.Cu"), ("?", ""))
            v = col(ln, "In1 GND plane")[0]
            want = {28: "WARN", 29: "MISS", 30: "MISS"}[n]
            text = {28: "real: five vias in a row at (292, 66): In1 GND WARN on the void, PASS",
                    29: "real: seven vias in a row: In1 GND MISS on the void",
                    30: "real: a 4 x 4 mm keep-out in In1 GND at (234, 66): MISS on the void"}[n]
            ok = st == want and (rc == 1) == (want == "MISS") and "one void" in tail(ln, "In1 GND plane")
            case(n, text, ok, "%s, %s, exit %d" % (st, v, rc))
    pool.shutdown()

    # 31 inputs untouched
    changed = [f for f, h in HASHES.items() if sha(f) != h]
    case(31, "no input board written (%d boards)" % len(HASHES), not changed, ", ".join(changed))

    print("test_pours: %d cases, %d wrong%s" % (len(ran), len(bad), (": " + ", ".join(map(str, bad))) if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
