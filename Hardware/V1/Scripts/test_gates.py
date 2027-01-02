#!/usr/bin/env python3
"""Self-test of the gate enforcement (job 0b, CheckStep4V2 MUST 5; job 0c, CheckJob0b NITs 1-3): copper_diff.py and
gate_check.py must fail a moved part, a new spot, a worse spot, a stale log and each copper change copper_diff once
missed, and pass the board as it is. Run with KiCad's Python, at nice 20:

    $PY Scripts/test_gates.py <board> <scratch dir> <passing log prefix>

<passing log prefix>: a chk8.sh log set that passes gate_check (without --full), e.g. this job's own. The test copies
it to the scratch dir, swaps in one changed log at a time and expects gate_check to fail on that row alone. It runs
check_routing twice (about a minute each). Ends "N cases, M wrong: ...".
"""
import glob
import re
import os
import shutil
import subprocess
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rail_rule as RG  # noqa: E402
import gate_check as GC  # noqa: E402

BOARD, SCR, PASSP = sys.argv[1], sys.argv[2], sys.argv[3]
PY = sys.executable
os.makedirs(SCR, exist_ok=True)
for ext in (".kicad_pro", ".kicad_dru"):            # check_routing reads the project beside the board
    src = os.path.splitext(BOARD)[0] + ext
    if os.path.exists(src):
        shutil.copy(src, os.path.join(SCR, "RobotBoardV1" + ext))
bad, ran = [], []
FILT = ("swig/python", "assert", "debug: adding", "wxapp")


def case(n, text, want_fail, failed, got=""):
    ran.append(n)
    ok = failed == want_fail
    print("%-4s %2d %s: %s, expected %s%s" % ("ok" if ok else "BAD", n, text, "fails" if failed else "passes",
                                             "fail" if want_fail else "pass", (" (" + got + ")") if got else ""))
    if not ok:
        bad.append(n)


def run(cmd, out=None):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True,
                       cwd=os.path.join(HERE, ".."))
    txt = "\n".join(ln for ln in r.stdout.splitlines() if not any(f in ln.lower() for f in FILT)) + "\n"
    if out:
        open(out, "w").write(txt)
    return r.returncode, txt


STAMP = GC.board_stamp(BOARD)


def unstamp(t):
    return "\n".join(ln for ln in t.splitlines() if not ln.startswith("BOARD sha256=")) + "\n"


def logset(tag, swap=None, stamp=None):
    """A copy of the passing log set under SCR/<tag>, with the logs in swap {suffix: text or None (delete)}; a
    swapped text is stamped with the board's stamp (or stamp)."""
    d = os.path.join(SCR, tag)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    pre = os.path.join(d, "L")
    for f in glob.glob(glob.escape(PASSP) + "-*"):
        shutil.copy(f, pre + f[len(PASSP):])
    for suf, txt in (swap or {}).items():
        if txt is None:
            os.remove(pre + suf)
        else:
            open(pre + suf, "w").write(unstamp(txt) + (stamp or STAMP) + "\n")
    return pre


def gate(pre, extra=()):
    rc, txt = run(["python3", os.path.join(HERE, "gate_check.py"), pre, "--board=" + BOARD] + list(extra))
    miss = [ln.split()[1] for ln in txt.splitlines() if ln.startswith("MISS")]
    return rc, miss, txt


def sh(n):
    return n.split("/")[-1]


# 1: the passing set passes
rc, miss, _ = gate(logset("pass"))
case(1, "gate_check on the passing log set", False, rc != 0, "misses: %s" % (miss or "none"))

# 2-4: cheap log edits, each must fail on its own row
cr = unstamp(open(PASSP + "-check_routing.txt").read())
rc, miss, _ = gate(logset("nolog", {"-canary.txt": None}))
case(2, "a missing log (canary)", True, rc != 0 and miss == ["canary"], str(miss))
tr = unstamp(open(PASSP + "-test_railgap.txt").read())
rc, miss, _ = gate(logset("fewer", {"-test_railgap.txt": tr.replace(tr.splitlines()[-1], "30 cases, 0 wrong: none")}))
case(3, "test_railgap with cases lost (30)", True, rc != 0 and miss == ["test_railgap"], str(miss))
tb = os.path.join(SCR, "unknown_table.tsv")
open(tb, "w").write(open(os.path.join(HERE, "gate_baseline.tsv")).read() + "nosuchgate\t0\ta row nobody handles\n")
rc, miss, _ = gate(logset("pass"), ["--base=" + tb])
case(4, "a gate-table row with no handler", True, rc != 0 and miss == ["nosuchgate"], str(miss))
cr_j = cr.replace("'JOINED: BRAKE4_SNS,", "'JOINED: A_NEW_NET, BRAKE4_SNS,")
rc, miss, _ = gate(logset("joined", {"-check_routing.txt": cr_j}))
case(5, "JOINED with a new name", True, rc != 0 and miss == ["joined"], str(miss))

# job 0d.3: a WIDEGAP failure (a coil-sink spot) fails the widegap row (and fails, which lists WIDEGAP)
cr_w = re.sub(r"WIDEGAP: 0 spots \(coil sink 0,", "WIDEGAP: 1 spots (coil sink 1,", cr).replace("; failing 0", "; failing 1")
rc, miss, _ = gate(logset("widegap", {"-check_routing.txt": cr_w}))
case(18, "WIDEGAP with one failing coil-sink spot", True, rc != 0 and "widegap" in miss and cr_w != cr, str(miss))

# job 0c (CheckJob0b NIT 3): a log from another board or an earlier run (its stamp differs) is a miss
rc, miss, _ = gate(logset("stale", {"-canary.txt": open(PASSP + "-canary.txt").read()},
                          stamp="BOARD sha256=0123456789abcdef"))
case(11, "a canary log stamped with another board's hash", True, rc != 0 and miss == ["canary"], str(miss))

# 6-8: a moved part (copper_diff), and an allowed net change
b = p.LoadBoard(BOARD)
fps = {f.GetReference(): f for f in b.GetFootprints()}
f = fps["R613"]
f.SetPosition(p.VECTOR2I(f.GetPosition().x + p.FromMM(0.1), f.GetPosition().y))
mv = os.path.join(SCR, "moved.kicad_pcb")
b.Save(mv)
rc, txt = run([PY, os.path.join(HERE, "copper_diff.py"), BOARD, mv, "--allow=" + ",".join(
    sorted({sh(pd.GetNetname()) for pd in f.Pads()}))])
case(6, "copper_diff: R613 moved 0.1 mm (its nets allowed, the move not)", True,
     rc != 0 and "R613" in txt.splitlines()[-1], txt.splitlines()[-1])
rc, miss, _ = gate(logset("moved", {"-copperdiff.txt": txt}))
case(7, "gate_check with that copper diff", True, rc != 0 and miss == ["copper_diff"], str(miss))
b = p.LoadBoard(BOARD)
v = sorted((t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and sh(t.GetNetname()).startswith("N_")),
           key=lambda t: (sh(t.GetNetname()), t.GetPosition().x, t.GetPosition().y))[0]
VN = sh(v.GetNetname())
v.SetPosition(p.VECTOR2I(v.GetPosition().x, v.GetPosition().y + p.FromMM(0.05)))
vf = os.path.join(SCR, "via.kicad_pcb")
b.Save(vf)
rc1, t1 = run([PY, os.path.join(HERE, "copper_diff.py"), BOARD, vf])
rc2, t2 = run([PY, os.path.join(HERE, "copper_diff.py"), BOARD, vf, "--allow=" + VN])
case(8, "copper_diff: a %s via moved 0.05 mm fails; with --allow=%s it passes" % (VN, VN), True,
     rc1 != 0 and rc2 == 0, "%s / %s" % (t1.splitlines()[-1], t2.splitlines()[-1]))

# the rows read from check_routing's log: a test track can also add an island (a floating stub), which those rows
# rightly fail; any other row failing means the swap broke something else
CR_ROWS = {"islands", "joined", "zero_lines", "fanout", "fails", "railgap", "protected", "widegap",
           "widegap_waivers"}

# 9: a new spot (a 3V3_PERIPH track 0.2 mm beside K_BUF), through check_routing
b = p.LoadBoard(BOARD)
nets = {sh(ni.GetNetname()): ni for ni in b.GetNetsByNetcode().values()}
kb = max((t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and sh(t.GetNetname()) == "K_BUF"
          and t.GetLayer() == p.F_Cu), key=lambda t: t.GetLength())
s_, e_ = kb.GetStart(), kb.GetEnd()
x0, y0, x1, y1 = p.ToMM(s_.x), p.ToMM(s_.y), p.ToMM(e_.x), p.ToMM(e_.y)
L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
ux, uy = (x1 - x0) / L, (y1 - y0) / L
off = p.ToMM(kb.GetWidth()) / 2 + 0.2 + 0.1
mx, my = (x0 + x1) / 2 - uy * off, (y0 + y1) / 2 + ux * off
t = p.PCB_TRACK(b)
t.SetStart(p.VECTOR2I(p.FromMM(mx - ux), p.FromMM(my - uy)))
t.SetEnd(p.VECTOR2I(p.FromMM(mx + ux), p.FromMM(my + uy)))
t.SetWidth(p.FromMM(0.2))
t.SetLayer(p.F_Cu)
t.SetNet(nets["3V3_PERIPH"])
b.Add(t)
nf = os.path.join(SCR, "newspot.kicad_pcb")
b.Save(nf)
_, txt = run([PY, os.path.join(HERE, "check_routing.py"), nf, "--fanout"])
rc, miss, _ = gate(logset("newspot", {"-check_routing.txt": txt}))
newl = [ln for ln in txt.splitlines() if ln.startswith("   NEW") and "K_BUF" in ln and "3V3_PERIPH" in ln]
case(9, "a new K_BUF/3V3_PERIPH spot at (%.1f, %.1f): check_routing names it, gate_check fails railgap" % (mx, my),
     True, rc != 0 and "railgap" in miss and set(miss) <= CR_ROWS and bool(newl), "%s; %s" % (miss, newl[:1]))

# 10: a worse spot: the rail track of a matched trk-trk spot 0.03 mm wider (its gap 0.015 mm smaller)
b = p.LoadBoard(BOARD)
sp, _ = RG.spots(b)
pick = None
for s in sorted(sp, key=lambda s: -s["gap"]):
    if s["what"] == ["trk-trk"] and s["gap"] > 0.1:
        pick = s
        break
rt, best = None, None
for tr_ in b.GetTracks():
    if tr_.Type() != p.PCB_TRACE_T or sh(tr_.GetNetname()) != pick["rail"] or b.GetLayerName(tr_.GetLayer()) != \
            pick["layer"]:
        continue
    d = RG._closest((pick["x"], pick["y"], pick["x"], pick["y"], 0.0),
                    (p.ToMM(tr_.GetStart().x), p.ToMM(tr_.GetStart().y), p.ToMM(tr_.GetEnd().x),
                     p.ToMM(tr_.GetEnd().y), p.ToMM(tr_.GetWidth()) / 2))[0]
    if best is None or d < best:
        rt, best = tr_, d
rt.SetWidth(rt.GetWidth() + p.FromMM(0.03))
wf = os.path.join(SCR, "worse.kicad_pcb")
b.Save(wf)
_, txt = run([PY, os.path.join(HERE, "check_routing.py"), wf, "--fanout"])
rc, miss, _ = gate(logset("worse", {"-check_routing.txt": txt}))
wl = [ln for ln in txt.splitlines() if ln.startswith("   NEW") and pick["safe"] in ln and pick["rail"] in ln
      and "worse" in ln]
case(10, "%s/%s at (%.1f, %.1f), %.3f mm: its rail track 0.03 mm wider is a worse spot; gate_check fails railgap" % (
    pick["safe"], pick["rail"], pick["x"], pick["y"], pick["gap"]), True,
    rc != 0 and "railgap" in miss and set(miss) <= CR_ROWS and bool(wl),
    "%s; %s" % (miss, wl[:1]))

# 19-21 (job 0d.3c; the screen of dde0e62 and CheckJob0d3b MUST 4): class C, the charger line against a driven net.
# A divider (MB5_DIV) 0.2 mm beside CHARGER_PRESENT, through check_routing: WIDEGAP names a C spot and gate_check
# fails widegap. The mutant: the same board with C_LOW_NODE emptied finds no C spot there, so the class is what
# catches it (a divider is neither a rail nor a push-pull output).
b = p.LoadBoard(BOARD)
nets = {sh(ni.GetNetname()): ni for ni in b.GetNetsByNetcode().values()}
cp_ = max((t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and sh(t.GetNetname()) == "CHARGER_PRESENT"
           and t.GetLayer() in (p.F_Cu, p.B_Cu)), key=lambda t: t.GetLength())
s_, e_ = cp_.GetStart(), cp_.GetEnd()
x0, y0, x1, y1 = p.ToMM(s_.x), p.ToMM(s_.y), p.ToMM(e_.x), p.ToMM(e_.y)
L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
ux, uy = (x1 - x0) / L, (y1 - y0) / L
off = p.ToMM(cp_.GetWidth()) / 2 + 0.2 + 0.075
mx, my = (x0 + x1) / 2 - uy * off, (y0 + y1) / 2 + ux * off
h_ = min(0.5, L / 2 - 0.1)
t = p.PCB_TRACK(b)
t.SetStart(p.VECTOR2I(p.FromMM(mx - ux * h_), p.FromMM(my - uy * h_)))
t.SetEnd(p.VECTOR2I(p.FromMM(mx + ux * h_), p.FromMM(my + uy * h_)))
t.SetWidth(p.FromMM(0.15))
t.SetLayer(cp_.GetLayer())
t.SetNet(nets["MB5_DIV"])
b.Add(t)
cf = os.path.join(SCR, "chgspot.kicad_pcb")
b.Save(cf)
_, txt = run([PY, os.path.join(HERE, "check_routing.py"), cf, "--fanout"])
rc, miss, _ = gate(logset("chgspot", {"-check_routing.txt": txt}))
cl = [ln for ln in txt.splitlines() if ln.startswith("   WIDE") and "CHARGER_PRESENT" in ln and "MB5_DIV" in ln]
case(19, "MB5_DIV 0.2 mm beside CHARGER_PRESENT at (%.1f, %.1f): check_routing names a C spot, gate_check fails "
     "widegap" % (mx, my), True, rc != 0 and "widegap" in miss and set(miss) <= CR_ROWS and bool(cl),
     "%s; %s" % (miss, cl[:1]))
b2 = p.LoadBoard(cf)
sp2, _ = RG.wide_spots(b2)
hit = [x for x in sp2 if x["kind"] == "C" and {x["safe"], x["rail"]} == {"CHARGER_PRESENT", "MB5_DIV"}]
keep_ = set(RG.C_LOW_NODE)
RG.C_LOW_NODE.clear()
sp3, _ = RG.wide_spots(b2)
RG.C_LOW_NODE |= keep_
hit3 = [x for x in sp3 if x["kind"] == "C" and {x["safe"], x["rail"]} == {"CHARGER_PRESENT", "MB5_DIV"}]
case(20, "mutant: C_LOW_NODE emptied, the planted CHARGER_PRESENT/MB5_DIV spot isn't found (and is found with it)",
     True, bool(hit) and not hit3, "with %d, without %d" % (len(hit), len(hit3)))
# 21 (CheckJob0d3b SHOULD 3): WIDE_WAIVED_OK's size is pinned; one more waiver fails widegap_waivers alone
cr_v = re.sub(r"WIDEGAP waivers: (\d+)", lambda m_: "WIDEGAP waivers: %d" % (int(m_.group(1)) + 1), cr)
rc, miss, _ = gate(logset("waivers", {"-check_routing.txt": cr_v}))
case(21, "one more WIDEGAP waiver than the table pins", True, rc != 0 and miss == ["widegap_waivers"] and cr_v != cr,
     str(miss))

# 12-16 (job 0c, CheckJob0b NIT 1-2): the copper copper_diff missed before, and fills-only allowance


def cu_case(n, text, mutate, allow=(), fills=(), want_fail=True):
    b_ = p.LoadBoard(BOARD)
    mutate(b_)
    f_ = os.path.join(SCR, "cu%d.kicad_pcb" % n)
    b_.Save(f_)
    rc_, t_ = run([PY, os.path.join(HERE, "copper_diff.py"), BOARD, f_, "--allow=" + ",".join(allow),
                   "--allow-fills=" + ",".join(fills)])
    case(n, "copper_diff: " + text, want_fail, rc_ != 0, t_.strip().splitlines()[-1])


def fp_(b_, ref):
    return next(f_ for f_ in b_.GetFootprints() if f_.GetReference() == ref)


def m12(b_):
    next(x for x in fp_(b_, "U722").Pads() if x.GetNumber() == "1").SetRoundRectRadiusRatio(0.05)


def m13(b_):
    f_ = fp_(b_, "JP701")
    for g in list(f_.GraphicalItems()):
        if g.GetLayer() == p.F_Cu:
            f_.Remove(g)


def m14(b_):
    s_ = p.PCB_SHAPE(b_)
    s_.SetShape(p.SHAPE_T_RECT)
    s_.SetStart(p.VECTOR2I(p.FromMM(140), p.FromMM(160)))
    s_.SetEnd(p.VECTOR2I(p.FromMM(141), p.FromMM(161)))
    s_.SetLayer(p.F_Cu)
    s_.SetFilled(True)
    s_.SetWidth(p.FromMM(0.1))
    b_.Add(s_)


def m15(b_):
    next(t_ for t_ in b_.GetTracks() if t_.Type() == p.PCB_VIA_T and sh(t_.GetNetname()) == "K_BUF"
         ).SetRemoveUnconnected(True)


def m16(b_):
    t_ = next(t_ for t_ in b_.GetTracks() if t_.Type() == p.PCB_TRACE_T and sh(t_.GetNetname()) == "GND")
    t_.SetWidth(t_.GetWidth() + p.FromMM(0.05))


cu_case(12, "U722 pad 1's roundrect ratio 0.25 -> 0.05", m12)
cu_case(13, "JP701's F.Cu bridge (a footprint polygon) deleted", m13)
cu_case(14, "a 1 x 1 mm F.Cu board rectangle added", m14)
cu_case(15, "a K_BUF via set to remove its unconnected layers", m15)
cu_case(16, "a GND track 0.05 mm wider, with --allow-fills=GND only", m16, fills=("GND",))
cu_case(16, "control: the same with --allow=GND passes", m16, allow=("GND",), want_fail=False)

print("\n%d cases, %d wrong: %s" % (len(ran), len(bad), bad or "none"))
sys.exit(1 if bad else 0)
