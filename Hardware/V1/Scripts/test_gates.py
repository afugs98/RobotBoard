#!/usr/bin/env python3
"""Self-test of the gate enforcement (job 0b, CheckStep4V2 MUST 5; job 0c, CheckJob0b NITs 1-3): copper_diff.py and
gate_check.py must fail a moved part, a new spot, a worse spot, a stale log and each copper change copper_diff once
missed, and pass the board as it is. Run with KiCad's Python, at nice 20:

    $PY Scripts/test_gates.py <board> <scratch dir> <passing log prefix>

<passing log prefix>: a chk8.sh log set that passes gate_check (without --full), e.g. this job's own. The test copies
it to the scratch dir, swaps in one changed log at a time and expects gate_check to fail on that row alone. It runs
check_routing twice (about a minute each). Ends "N cases, M wrong: ...".
Cases 17-30 (the pour gate, CheckPourGate W1-W4; the set must hold -check_pours.txt and -test_pours.txt): the
passing rows; a FAIL log; no last line; inputs unchanged: NO; a loosened rule header; a before board other than
copper_diff's; an allowed: line not in the allow-file; an outer WARN and a neck WARN with no allow-file row; the
control (that WARN with its row, and a plane WARN, pass); a test_pours log of another check_pours.py; one wrong;
a test_pours log of another test_pours.py; a WARN on the In2 GND power strip with no row (re-check of 6f069e3).
Cases 31-52 (the self-compare guard, job_guard): the commits row ok and flagged on the passing set (its two boards are
one file, with a --board-unchanged reason); each fails on a log without its commits lines (either log), logs that
name different commits, a self-compare, a prev that isn't an ancestor, identical boards without the flag, the flag
with boards that differ, an empty reason, --cur-uncommitted (a test run's flag), and (the lead, after 4cf6a4d) a
previous or current board that isn't its commit's committed board; then a mutant of gate_check with each of those
guards taken out, which its case must catch. The passing set's check_pours and copper_diff logs must be job runs
(--prev-commit=d37f9de, --cur-commit=3e71601, each board its commit's, --board-unchanged); gate_check gets
--first-chain for it. Case 53 is case 16's control (renumbered after 22f332a). Cases 54-68 (after 22f332a): the row
misses a cur outside HEAD's history, a .kicad_pro or .kicad_dru that isn't its commit's, a prev that skips the job
a committed log names, no --first-chain when no log names a cur, an empty --first-chain, and --first-chain when one
does; the chained case (57) passes; then a mutant per new guard. Cases 69-78 (after ff674de): the chain lookup on
commits built in a scratch object store (GIT_OBJECT_DIRECTORY, the real store as an alternate; case 54's commit too,
so the test never writes to the repo): a committed FAIL log and a MISS commits row are skipped, --first-chain is
refused under them, an older job's log changed in prev..cur misses (its own rerun doesn't), a merge whose parents
chain to different curs misses (the same cur doesn't); then a mutant per new guard. Cases 79-82 (after 7d2f710):
the old-log guard compares trees, so an older job's log edited in a merge commit, or deleted, misses; a mutant each.
Cases 83-89 (after 271fd7c): a log with its commits line twice misses (mutant 84); the previous job's own log edited
after its logs commit misses, unedited it chains and the row names the commit that added it; a gate_check log
holding two runs misses; a mutant each (88, 89). Cases 90-93 (after 6232cc5, MUST G): the real merge the README
requires (job N-1's logs brought in by a merge with main moved on) chains; a side branch's forged copy of the
previous job's log kept by a merge misses; case 74 is now a merge of two parallel jobs; mutants undoing each MUST G
change (no --full-history; the old merge rule) are caught.
"""
import glob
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


FIRST_ARG = "--first-chain=test_gates' passing set: no committed job log at or before its cur names a cur"


def gate(pre, extra=(), script=None, first=True):
    """gate_check on a log set; first: with FIRST_ARG (the passing set's cur, 3e71601, has no chained log before it)."""
    rc, txt = run(["python3", script or os.path.join(HERE, "gate_check.py"), pre, "--board=" + BOARD] + list(extra) +
                  ([FIRST_ARG] if first else []))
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
case(7, "gate_check with that copper diff (run without the job's commits, so the commits row misses too)", True,
     rc != 0 and "copper_diff" in miss and set(miss) <= {"copper_diff", "commits"}, str(miss))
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
CR_ROWS = {"islands", "joined", "zero_lines", "fanout", "fails", "railgap", "protected"}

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
cu_case(53, "control of case 16: the same with --allow=GND passes (renumbered from a second 16, after 22f332a)", m16,
        allow=("GND",), want_fail=False)

# 17-30 (CheckPourGate W1-W4; 29-30 after its re-check of 6f069e3): the pour gate's rows. Each case swaps one
# edited check_pours (or test_pours) log into the passing set; gate_check must fail on that row alone, or pass the
# controls.
CP = unstamp(open(PASSP + "-check_pours.txt").read())
TP = unstamp(open(PASSP + "-test_pours.txt").read())
rc, miss, txt = gate(logset("pass"))
rowok = [ln.split()[1] for ln in txt.splitlines() if ln.startswith("ok") and ln.split()[1] in ("check_pours",
                                                                                                 "test_pours")]
case(17, "the passing set's check_pours and test_pours rows", False, sorted(rowok) != ["check_pours", "test_pours"],
     "ok rows: %s" % rowok)


def cp_case(n, text, cp, want_fail=True, extra=(), tp=None):
    sw = {"-check_pours.txt": cp}
    if tp is not None:
        sw = {"-test_pours.txt": tp}
    rc_, miss_, t_ = gate(logset("cp%d" % n, sw), extra)
    row = "test_pours" if tp is not None else "check_pours"
    got = [ln for ln in t_.splitlines() if ln.startswith("MISS") or ln.startswith("ok    " + row)]
    case(n, text, want_fail, rc_ != 0 and miss_ == [row] if want_fail else rc_ != 0,
         "; ".join(g[:150] for g in got) or "misses: none")


def sub(rx, rep, text, count=1):
    import re
    out, k = re.subn(rx, rep, text, count=count, flags=re.M)
    assert k, rx
    return out


cp_fail = sub(r"^check_pours: PASS.*$", "check_pours: FAIL (PUMP_LO B.Cu lost 39.07 mm2 (26.23 %))",
              sub(r"MISS 0, WARN", "MISS 1, WARN", CP))
cp_case(18, "check_pours: a FAIL log", cp_fail)
cp_case(19, "check_pours: a log with no last line (it stopped after the table)",
        "\n".join(ln for ln in CP.splitlines() if not ln.startswith(("inputs unchanged", "POURS:", "check_pours: P"))))
cp_case(20, "check_pours: inputs unchanged: NO", CP.replace("inputs unchanged: yes", "inputs unchanged: NO"))
cp_case(21, "check_pours: a loosened rule header (plane MISS at 10 %)",
        sub(r"^(rule plane .*?a loss over )2 %", r"\g<1>10 %", CP))
cp_case(22, "check_pours: a before board other than copper_diff's", sub(r"^(before .*\(sha256 )[0-9a-f]{16}\)",
                                                                         r"\g<1>0123456789abcdef)", CP))
cp_case(23, "check_pours: an allowed: line not in the allow-file",
        sub(r"^(gated: .*)$", r"\1\nallowed: SW_24V on every layer up to MISS: reshaping the pour", CP))
warn_row = sub(r"MISS 0, WARN 0,", "MISS 0, WARN 1,", sub(r"^ok    (PUMP_LO\s+B\.Cu .*)$",
                                                          r"WARN  \1   lost 6.00 mm2 (4.03 %)", CP))
cp_case(24, "check_pours: an outer-layer WARN (PUMP_LO B.Cu) with no allow-file row", warn_row)
cp_case(25, "check_pours: a neck WARN (SW_24V F.Cu) with no allow-file row",
        sub(r"MISS 0, WARN 0,", "MISS 0, WARN 1,", sub(r"^ok    (SW_24V\s+F\.Cu .*)$",
                                                        r"WARN  \1   neck 5.80 -> 1.81 mm (69 % narrower)", CP)))
af_ = os.path.join(SCR, "pour_allow_test.tsv")
open(af_, "w").write("# test\nPUMP_LO\tB.Cu\tWARN\tthe pump pour moved (test)\n")
tb2 = os.path.join(SCR, "pour_table.tsv")
open(tb2, "w").write("".join(ln.replace("\tScripts/pour_allow.tsv\t", "\t%s\t" % af_) + "\n" for ln in
                             open(os.path.join(HERE, "gate_baseline.tsv")).read().splitlines()))
ack = sub(r"^(gated: .*)$", r"\1\nallowed: PUMP_LO on B.Cu up to WARN: the pump pour moved (test)", CP)
ack = sub(r"^ok    (PUMP_LO\s+B\.Cu .*)$", r"ALLOW \1   (allowed: the pump pour moved (test); would be WARN: lost 6.00 "
          r"mm2 (4.03 %))", sub(r"MISS 0, WARN 0, allowed 0", "MISS 0, WARN 1, allowed 1", ack))
cp_case(26, "control: that WARN with its allow-file row (ALLOW), and a plane WARN (informational)",
        sub(r"^ok    (3V3_PERIPH\s+In2\.Cu .*)$", r"WARN  \1   lost 42.64 mm2 (0.57 %)", ack), want_fail=False,
        extra=["--base=" + tb2])
cp_case(27, "test_pours: a log of another check_pours.py", None,
        tp=sub(r"check_pours.py sha256=[0-9a-f]{16}", "check_pours.py sha256=0123456789abcdef", TP))
cp_case(28, "test_pours: one case wrong", None, tp=sub(r"(\d+) cases, 0 wrong", r"\1 cases, 1 wrong: 30", TP))
cp_case(29, "test_pours: a log of another test_pours.py (a weakened self-test)", None,
        tp=sub(r"test_pours.py sha256=[0-9a-f]{16}", "test_pours.py sha256=0123456789abcdef", TP))
cp_case(30, "check_pours: a plane WARN on the In2 GND power strip with no allow-file row",
        sub(r"MISS 0, WARN 0,", "MISS 0, WARN 1,", sub(r"^ok    (GND\s+In2\.Cu .*)$",
                                                        r"WARN  \1   one void 5.01 mm2 at (60.0, 100.0)", CP)))

# 31-52 (the self-compare guard, job_guard; Wags, after the re-check of 6f069e3; committed boards, the lead, after
# 4cf6a4d): the commits row, on edited copies of the passing set's check_pours and copper_diff logs, then a mutant of
# gate_check per guard.
import re  # noqa: E402
CD = unstamp(open(PASSP + "-copperdiff.txt").read())
cm = re.search(r"^commits: prev ([0-9a-f]{40}) cur ([0-9a-f]{40}) ", CP, re.M)
PREV_, CUR_ = cm.groups() if cm else ("?" * 40, "?" * 40)
rc, miss, txt = gate(logset("pass"))
crow = [ln for ln in txt.splitlines() if ln.startswith("ok    commits")]
case(31, "the passing set's commits row: ok, both committed boards and project files, flagged BOARD UNCHANGED (its "
     "boards are one file) and FIRST CHAIN (--first-chain)", False,
     not (crow and "BOARD UNCHANGED, allowed:" in crow[0] and "both committed boards and project files" in crow[0] and
          "FIRST CHAIN, allowed: test_gates' passing set" in crow[0]), (crow or ["no ok row"])[0][:150])


def both(fn):
    """check_pours' and copper_diff's logs, each edited by fn(text, prefix of its lines)."""
    return {"-check_pours.txt": fn(CP, ""), "-copperdiff.txt": fn(CD, "copper_diff: ")}


def drop(text, pre):
    return "\n".join(ln for ln in text.splitlines()
                     if not ln.startswith((pre + "commits:", pre + "board unchanged:", pre + "boards:")))


def commits(p_, c_):
    return lambda text, pre: text.replace("%scommits: prev %s cur %s" % (pre, PREV_, CUR_),
                                          "%scommits: prev %s cur %s" % (pre, p_, c_))


def unch(new):
    return lambda text, pre: re.sub(r"^(%sboard unchanged: ).*$" % re.escape(pre), lambda m: m.group(1) + new, text,
                                    flags=re.M)


def uncommitted(text, pre):
    new, n = re.subn(r"^(%sboards: .*; cur [0-9a-f]{12} pcb [0-9a-f]{16} pro \w+ dru \w+), all committed$"
                     % re.escape(pre), lambda m: m.group(1) + " UNCOMMITTED (a test run only; gate_check refuses it),"
                     " allowed: test (x's committed pcb y)", text, flags=re.M)
    assert n == 1, "no boards line to edit"
    return new


def cd_sha(tag, new):
    return lambda text: re.sub(r"^(copper_diff: %s .*\(sha256 )[0-9a-f]{16}\)" % tag, r"\g<1>%s)" % new, text,
                               count=1, flags=re.M)


OTHER = subprocess.run(["git", "-C", HERE, "rev-parse", "9efe4cc"], stdout=subprocess.PIPE,
                       universal_newlines=True).stdout.strip()     # a child of d37f9de, an ancestor of today's HEAD
hb_ = re.search(r"^copper_diff: before .*\(sha256 ([0-9a-f]{16})\)", CD, re.M).group(1)
X_ = "0123456789abcdef"
CSW = {   # case: (text, the swapped logs, the commits row's message)
    32: ("check_pours' log without its commits lines", {"-check_pours.txt": drop(CP, "")}, "in check_pours's log"),
    33: ("copper_diff's log without its commits lines", {"-copperdiff.txt": drop(CD, "copper_diff: ")},
         "in copper_diff's log"),
    34: ("the two logs name different commits (check_pours' prev another real ancestor, %s)" % OTHER[:7],
         {"-check_pours.txt": commits(OTHER, CUR_)(CP, "")}, "name different commits"),
    35: ("a self-compare: prev = cur in both logs", both(commits(CUR_, CUR_)), "self-compare"),
    36: ("prev not an ancestor of cur (swapped) in both logs", both(commits(CUR_, PREV_)), "isn't an ancestor"),
    37: ("identical boards without the flag", both(unch("no (sha256 %s -> %s)" % (hb_, hb_))), "same file"),
    38: ("the flag, but copper_diff's boards differ", {"-copperdiff.txt": cd_sha("after ", X_)(CD)},
         "but the boards differ"),
    39: ("the flag with an empty reason, in both logs", both(unch("YES, allowed:  (sha256 %s)" % hb_)),
         "with no reason"),
    40: ("--cur-uncommitted (a test run's flag) in both logs", both(uncommitted), "in no commit"),
    41: ("copper_diff's previous board isn't prev's committed board", dict(
        both(unch("no (sha256 %s -> %s)" % (X_, hb_))), **{"-copperdiff.txt": cd_sha("before", X_)(
            unch("no (sha256 %s -> %s)" % (X_, hb_))(CD, "copper_diff: "))}), "previous board"),
    42: ("copper_diff's current board isn't cur's committed board", dict(
        both(unch("no (sha256 %s -> %s)" % (hb_, X_))), **{"-copperdiff.txt": cd_sha("after ", X_)(
            unch("no (sha256 %s -> %s)" % (hb_, X_))(CD, "copper_diff: "))}), "current board"),
}


def projsha(side, new):
    """The boards line's prev .kicad_pro, or cur .kicad_dru, sha set to new."""
    pat = (r"^(%sboards: prev [0-9a-f]{12} pcb [0-9a-f]{16} pro )[0-9a-f]{16}" if side == "prev" else
           r"^(%sboards: .*; cur [0-9a-f]{12} pcb [0-9a-f]{16} pro [0-9a-f]{16} dru )[0-9a-f]{16}")
    return lambda text, pre: re.sub(pat % re.escape(pre), lambda m: m.group(1) + new, text, count=1, flags=re.M)


def full(c):
    return subprocess.run(["git", "-C", HERE, "rev-parse", c], stdout=subprocess.PIPE,
                          universal_newlines=True).stdout.strip()


# after 22f332a: real commits for the chain. 4cf6a4d's tree holds the first gate_check log with an ok commits row
# (PourGateFix3, a test set's, named as a job's then), naming cur 3e71601; 3e71601's tree holds none.
C3E, C4C = full("3e71601"), full("4cf6a4d")
# from here on, git writes objects only to a scratch object store, reading the real one as an alternate (the lead,
# after ff674de: case 54's commit and the chain commits below never reach the real repo)
TOP = subprocess.run(["git", "-C", HERE, "rev-parse", "--show-toplevel"], stdout=subprocess.PIPE,
                     universal_newlines=True).stdout.strip()
REAL_OBJS = os.path.abspath(os.path.join(TOP, subprocess.run(
    ["git", "-C", TOP, "rev-parse", "--git-common-dir"], stdout=subprocess.PIPE, universal_newlines=True
).stdout.strip(), "objects"))
SOBJS = os.path.join(SCR, "objs")
shutil.rmtree(SOBJS, ignore_errors=True)
os.makedirs(os.path.join(SOBJS, "info"))
os.environ.update(GIT_OBJECT_DIRECTORY=SOBJS, GIT_ALTERNATE_OBJECT_DIRECTORIES=REAL_OBJS, GIT_OPTIONAL_LOCKS="0")
# a cur outside HEAD's history: a child of 4cf6a4d with its tree, made here with fixed names and dates (so always the
# same object), no ref, no checkout, in the scratch store only
GENV = dict(os.environ, GIT_AUTHOR_NAME="test_gates", GIT_AUTHOR_EMAIL="test_gates@invalid",
            GIT_COMMITTER_NAME="test_gates", GIT_COMMITTER_EMAIL="test_gates@invalid",
            GIT_AUTHOR_DATE="2027-01-01T00:00:00-0700", GIT_COMMITTER_DATE="2027-01-01T00:00:00-0700")
DANGLE = subprocess.run(["git", "-C", HERE, "commit-tree", "--no-gpg-sign", C4C + "^{tree}", "-p", C4C, "-m",
                         "test_gates: a cur outside HEAD's history (no ref, scratch object store)"],
                        stdout=subprocess.PIPE,
                        universal_newlines=True, env=GENV).stdout.strip()
CSW.update({
    54: ("cur not HEAD or its ancestor (a dangling child of 4cf6a4d, %s)" % DANGLE[:7],
         both(commits(C4C, DANGLE)), "isn't HEAD or an ancestor"),
    55: ("the boards line's previous .kicad_pro isn't prev's committed one", both(projsha("prev", X_)),
         "previous project files"),
    56: ("the boards line's current .kicad_dru isn't cur's committed one", both(projsha("cur", X_)),
         "current project files"),
    58: ("a job that skips one: prev d37f9de, cur 4cf6a4d, whose last log names cur 3e71601", both(commits(PREV_,
                                                                                                     C4C)),
         "skips a job"),
    59: ("no committed log names a cur (cur 3e71601) and no --first-chain", {}, "passes --first-chain"),
    60: ("--first-chain with an empty reason", {}, "--first-chain with no reason"),
    61: ("--first-chain when the last log names a cur (prev 3e71601, cur 4cf6a4d)", both(commits(C3E, C4C)),
         "--first-chain given, but"),
    83: ("check_pours' log with its commits line twice (Nit E, after 271fd7c)", {"-check_pours.txt": re.sub(
        r"^(commits: .*)$", r"\1\n\1", CP, count=1, flags=re.M)}, "more than one check_pours's commits line"),
})
CX = {58: ((), False), 59: ((), False), 60: (("--first-chain=",), False), 61: ((FIRST_ARG,), False)}


def crow_miss(txt):
    return " ".join(ln for ln in txt.splitlines() if ln.startswith("MISS  commits"))


for n, (text, sw, msg) in sorted(CSW.items()):
    ext, fst = CX.get(n, ((), True))
    rc, miss, txt = gate(logset("cm%d" % n, sw), ext, first=fst)
    got = [ln for ln in txt.splitlines() if ln.startswith("MISS")]
    # 41: check_pours' before board is pinned to copper_diff's (W1), so that row misses too
    rows_ok = set(miss) <= {"commits", "check_pours"} if n == 41 else miss == ["commits"]
    case(n, "commits row: " + text, True, rc != 0 and "commits" in miss and rows_ok and msg in crow_miss(txt),
         "; ".join(g[:140] for g in got))

# 57: the chained case passes: prev 3e71601, cur 4cf6a4d, the cur its last committed log names
rc, miss, txt = gate(logset("cm57", both(commits(C3E, C4C))), first=False)
crow = [ln for ln in txt.splitlines() if ln.startswith("ok    commits")]
case(57, "commits row: chained (prev 3e71601 = the cur named by 4cf6a4d's last log): ok, chained from that log", False,
     not (crow and "chained from RobotBoardV1-PourGateFix3-2027-01-01-gate_check.txt" in crow[0] and
          "FIRST CHAIN" not in crow[0]), (crow or ["no ok row: %s" % crow_miss(txt)[:120]])[0][:160])

# 43-52 and 62-68: a mutant of gate_check per guard of the commits row ("if" made False): its case must then go
# wrong (the row passes, or misses without that guard's message)
GSRC = open(os.path.join(HERE, "gate_check.py")).read()
UMARKS = {"passonly": 69, "oldlog": 72, "merge": 74, "chainedit": 85, "onerun": 87}   # in-process below (UMUT)
GMARKS = {"lines": 32, "agree": 34, "same": 35, "ancestor": 36, "unchanged": 37, "flag": 38, "reason": 39,
          "uncommitted": 40, "prevboard": 41, "curboard": 42, "curhead": 54, "prevproj": 55, "curproj": 56,
          "chain": 58, "firstchain": 59, "chainreason": 60, "chainflag": 61, "once": 83}
GMNO = {"once": 84}      # mutant case numbers past 68
for k, (g, n) in enumerate(sorted(GMARKS.items(), key=lambda kv: kv[1])):
    mut = re.sub(r"if .*:  # GUARD:%s$" % g, "if False:  # GUARD:%s (mutant)" % g, GSRC, count=1, flags=re.M)
    mut = mut.replace("HERE = os.path.dirname(os.path.abspath(__file__))", "HERE = %r" % HERE)
    mut = mut.replace("import pour_rules as PR", "sys.path.insert(0, HERE)\n    import pour_rules as PR")
    mp = os.path.join(SCR, "gate_check_mut_%s.py" % g)
    open(mp, "w").write(mut)
    ext, fst = CX.get(n, ((), True))
    rc, miss, txt = gate(logset("cm%d" % n, CSW[n][1]), ext, script=mp, first=fst)
    case(GMNO.get(g, 43 + k if k < 10 else 52 + k),
         "gate_check mutant without the commits row's %r guard: case %d goes wrong" % (g, n), True,
         mut != GSRC and sorted(re.findall(r"# GUARD:(\w+)", GSRC)) == sorted(list(GMARKS) + list(UMARKS)) and
         not (rc != 0 and CSW[n][2] in crow_miss(txt)), "mutant: exit %d, misses %s; %s" % (rc, miss,
                                                                                       crow_miss(txt)[:100]))

# 69-78 (the lead, after ff674de: MUST A, SHOULDs B and C): the chain lookup on commits built in the scratch object
# store (children of 4cf6a4d, whose last chained log is PourGateFix3's, naming cur 3e71601), called in-process.
import importlib.util  # noqa: E402
LOGDIR = "Hardware/V1/Exports/"


def mk(parents, date, files, msg="test_gates chain probe"):
    """A commit (scratch store, scratch index, no ref) with parents[0]'s tree plus files {path: text}."""
    env = dict(os.environ, GIT_INDEX_FILE=os.path.join(SCR, "idx"), GIT_AUTHOR_NAME="test_gates",
               GIT_AUTHOR_EMAIL="test_gates@invalid", GIT_COMMITTER_NAME="test_gates",
               GIT_COMMITTER_EMAIL="test_gates@invalid", GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)

    def g(*a, **kw):
        return subprocess.run(["git", "-C", TOP] + list(a), stdout=subprocess.PIPE, universal_newlines=True,
                              env=env, check=True, **kw).stdout.strip()
    g("read-tree", parents[0])
    for pth, txt in files.items():
        if txt is None:
            g("update-index", "--force-remove", pth)
            continue
        blob = g("hash-object", "-w", "--stdin", input=txt)
        g("update-index", "--add", "--cacheinfo", "100644,%s,%s" % (blob, pth))
    tree = g("write-tree")
    return g("commit-tree", "--no-gpg-sign", tree, *sum((["-p", q] for q in parents), []), "-m", msg)


def plog(prev12, cur12, end="gate_check: PASS (28 rows)"):
    return "ok    commits           prev %s, cur %s, both committed boards and project files\n%s\n" % (prev12, cur12,
                                                                                                    end)


D0 = "2027-01-02T%02d:00:00-0700"
S1 = mk([C4C], D0 % 9, {LOGDIR + "J1-gate_check.txt": plog(C3E[:12], "a" * 12, "MISS  copper_diff       FAIL\n"
                                                                                  "gate_check: FAIL (copper_diff)")})
S2 = mk([S1], D0 % 10, {LOGDIR + "J2-gate_check.txt": "MISS  commits           prev %s isn't ...\ngate_check: FAIL "
                                                      "(commits)\n" % C3E[:12]})
T1 = mk([C4C], D0 % 11, {LOGDIR + "K-gate_check.txt": plog(C3E[:12], C4C[:12])})
T1b = mk([T1], D0 % 12, {LOGDIR + "K-gate_check.txt": plog(C3E[:12], C4C[:12]) + "(the same job's rerun)\n"})
T2 = mk([T1], D0 % 13, {LOGDIR + "K-gate_check.txt": plog(C3E[:12], T1[:12])})
MA = mk([C4C], D0 % 14, {LOGDIR + "L1-gate_check.txt": plog(C3E[:12], C3E[:12])})
# after 6232cc5 (MUST G): two parallel jobs off 4cf6a4d, board commits XA and XB, logs LA and LB, merged in PM
D1 = "2027-01-03T%02d:00:00-0700"
XA = mk([C4C], D1 % 9, {"Hardware/V1/noteA.txt": "job A's board\n"})
LA = mk([XA], D1 % 10, {LOGDIR + "A-gate_check.txt": plog(C4C[:12], XA[:12])})
XB = mk([C4C], D1 % 11, {"Hardware/V1/noteB.txt": "job B's board\n"})
LB = mk([XB], D1 % 12, {LOGDIR + "B-gate_check.txt": plog(C4C[:12], XB[:12])})
PM = mk([LA, LB], D1 % 13, {LOGDIR + "B-gate_check.txt": plog(C4C[:12], XB[:12]),
                            "Hardware/V1/noteB.txt": "job B's board\n"}, "merge")
# the checker's real-merge probe: job N-1 on its branch (board commit PC1, logs commit PL) while main moves on (PZ);
# a real merge PMD = (PZ, PL) brings it in; job N's cur PCD, after it
PC1 = mk([C4C], D1 % 14, {"Hardware/V1/note1.txt": "job N-1's board\n"})
PL = mk([PC1], D1 % 15, {LOGDIR + "JN1-gate_check.txt": plog(C4C[:12], PC1[:12])})
PZ = mk([C4C], D1 % 16, {"Hardware/V1/mainnote.txt": "main moved on\n"})
PMD = mk([PZ, PL], D1 % 17, {"Hardware/V1/note1.txt": "job N-1's board\n",
                             LOGDIR + "JN1-gate_check.txt": plog(C4C[:12], PC1[:12])}, "merge job N-1 into main")
PCD = mk([PMD], D1 % 18, {"Hardware/V1/note7.txt": "job N's board\n"})
# a side branch off PC1 forges that log (naming its own FS1), and a merge keeps the forged copy
FS1 = mk([PC1], D1 % 19, {"Hardware/V1/note5.txt": "side\n"})
FS2 = mk([FS1], D1 % 20, {LOGDIR + "JN1-gate_check.txt": plog(C4C[:12], FS1[:12])})
FM4 = mk([PL, FS2], D1 % 21, {"Hardware/V1/note5.txt": "side\n",
                              LOGDIR + "JN1-gate_check.txt": plog(C4C[:12], FS1[:12])}, "merge keeping the forgery")
FB4 = mk([FM4], D1 % 22, {"Hardware/V1/note6.txt": "c\n"})
MC = mk([C4C], D0 % 17, {"Hardware/V1/Exports/unrelated.txt": "no log here\n"})
M2 = mk([MA, MC], D0 % 18, {"Hardware/V1/Exports/unrelated.txt": "no log here\n"}, "merge")
FIX3 = "RobotBoardV1-PourGateFix3-2027-01-01-gate_check.txt"
# after 7d2f710: an older job's log edited in a merge commit (T1's K, in the merge of T1 and its child T1c), and one
# deleted (4cf6a4d's Fix3, with the previous job's own log added, so the chain itself holds)
T1c = mk([T1], D0 % 19, {"Hardware/V1/Exports/unrelated.txt": "no log here\n"})
MX = mk([T1, T1c], D0 % 20, {LOGDIR + "K-gate_check.txt": plog(C3E[:12], T1[:12])}, "merge")
TD = mk([C4C], D0 % 21, {LOGDIR + FIX3: None, LOGDIR + "N-gate_check.txt": plog(C3E[:12], C4C[:12])})
# after 271fd7c: the previous job's own log edited (T1's K, naming its cur 4cf6a4d, made to name 3e71601), and a log
# holding two runs (both naming cur 3e71601, so without the guard it would chain)
TE = mk([T1], D0 % 22, {LOGDIR + "K-gate_check.txt": plog(C3E[:12], C3E[:12])})
DB = mk([C4C], D0 % 23, {LOGDIR + "J3-gate_check.txt": plog("0a86f888e4f0", C3E[:12], "MISS  copper_diff       "
                                                                                      "FAIL\ngate_check: FAIL "
                                                                                      "(copper_diff)") +
                         plog("0a86f888e4f0", C3E[:12])})


def chain(mod, prev, cur, first=None):
    try:
        return "ok: " + mod.chain_check(prev, cur, first)
    except mod.Miss as e:
        return "MISS: %s" % e


UNIT = {   # case: (text, the test (module -> text), the text it must contain)
    69: ("a committed FAIL log (with an ok commits row) is skipped: the chain goes back to Fix3's cur",
         lambda m: "%s; %s" % (m.last_job_log(S1)[:2], chain(m, C3E, S1)),
         "('%s', '3e71601419cf'); ok: ; chained from %s" % (FIX3, FIX3)),
    70: ("a log with a MISS commits row is skipped too", lambda m: str(m.last_job_log(S2)[:2]),
         "('%s', '3e71601419cf')" % FIX3),
    71: ("--first-chain refused when an earlier PASS log names a cur (the newest log's commits row a MISS)",
         lambda m: chain(m, C3E, S2, "x"), "MISS: --first-chain given, but %s" % FIX3),
    72: ("an older job's log (K, in prev's tree) changed in cur's tree, rather than a log of its own added",
         lambda m: chain(m, T1, T2), "isn't the same in cur's tree (K-gate_check.txt changed)"),
    73: ("control: the old-log check ignores the same job's rerun of its own log (added after prev; since 271fd7c "
         "the chain misses such an overwrite, case 85's rule)", lambda m: str(m.old_log_changes(C4C, T1b)), "[]"),
    74: ("a merge of two parallel jobs (each side's last log names a cur, neither an ancestor of the other)",
         lambda m: chain(m, XB, PM), "name curs of two parallel jobs"),
    75: ("control: a merge whose parents chain to the same cur", lambda m: chain(m, C3E, M2),
         "ok: ; chained from L1-gate_check.txt"),
    79: ("an older job's log (K, in prev's tree) edited in a merge commit", lambda m: chain(m, T1, MX),
         "isn't the same in cur's tree (K-gate_check.txt changed)"),
    80: ("an older job's log (Fix3, in prev's tree) deleted, the chain itself holding", lambda m: chain(m, C4C, TD),
         "isn't the same in cur's tree (%s deleted)" % FIX3),
    85: ("the previous job's own log (K, added after its cur 4cf6a4d) edited to name another cur (3e71601)",
         lambda m: chain(m, C3E, TE), "the chained log K-gate_check.txt isn't as it was added after its named cur"),
    86: ("control: that log unedited: ok, and the row names the commit that added it",
         lambda m: chain(m, C4C, T1), "ok: ; chained from K-gate_check.txt (added in %s)" % T1[:12]),
    87: ("a gate_check log holding two runs (FAIL, then PASS, concatenated)", lambda m: chain(m, C3E, DB),
         "holds more than one run"),
    90: ("the real merge the README requires: job N-1's logs brought in with main moved on; job N chains (MUST G)",
         lambda m: chain(m, PC1, PCD), "ok: ; chained from JN1-gate_check.txt (added in %s)" % PL[:12]),
    91: ("a side branch's forged copy of the previous job's log, kept by a merge", lambda m: chain(m, FS1, FB4),
         "the chained log JN1-gate_check.txt isn't as it was added after its named cur"),
}
# mutants of the two MUST G changes themselves (a string each, put back as it was)
SMUT = [("nofullhistory", '"log", "--full-history", ', '"log", ', 91, 92),
        ("strictmerge", "parallel = len(ns) == 2 and not (is_ancestor(ns[0], ns[1]) or is_ancestor(ns[1], ns[0]))",
         "parallel = len(set((s or \"\")[:12] for s in sides)) > 1", 90, 93)]
UMUT = [("passonly", 69, 76), ("oldlog", 72, 77), ("merge", 74, 78), ("oldlog", 79, 81), ("oldlog", 80, 82),
        ("chainedit", 85, 88), ("onerun", 87, 89)]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GC = load(os.path.join(HERE, "gate_check.py"), "gate_check_real")
for n, (text, fn, want) in sorted(UNIT.items()):
    got = fn(GC)
    case(n, "chain: " + text, False, want not in got, got[:160])
for g, n, mc in UMUT:
    mut = re.sub(r"if .*:  # GUARD:%s$" % g, "if False:  # GUARD:%s (mutant)" % g, GSRC, count=1, flags=re.M)
    mut = mut.replace("HERE = os.path.dirname(os.path.abspath(__file__))", "HERE = %r" % HERE)
    mp = os.path.join(SCR, "gate_check_mut_%s.py" % g)
    open(mp, "w").write(mut)
    text, fn, want = UNIT[n]
    try:
        got = fn(load(mp, "gate_check_mut_%s" % g))
    except Exception as e:
        got = "crashes: %s" % type(e).__name__
    case(mc, "gate_check mutant without the chain's %r guard: case %d goes wrong" % (g, n), True,
         mut != GSRC and want not in got, got[:120])
for g, old, new, n, mc in SMUT:
    mut = GSRC.replace(old, new).replace("HERE = os.path.dirname(os.path.abspath(__file__))", "HERE = %r" % HERE)
    mp = os.path.join(SCR, "gate_check_mut_%s.py" % g)
    open(mp, "w").write(mut)
    text, fn, want = UNIT[n]
    try:
        got = fn(load(mp, "gate_check_mut_%s" % g))
    except Exception as e:
        got = "crashes: %s" % type(e).__name__
    case(mc, "gate_check mutant %s (the MUST G change undone): case %d goes wrong" % (g, n), True,
         GSRC.count(old) == 1 and want not in got, got[:120])
NEW = [DANGLE, S1, S2, T1, T1b, T2, MA, MC, M2, T1c, MX, TD, TE, DB, XA, LA, XB, LB, PM, PC1, PL, PZ, PMD, PCD, FS1,
       FS2, FM4, FB4]
print("scratch commits (case 54 and the chain; none in the real store): " + " ".join(c[:12] for c in NEW))

print("\n%d cases, %d wrong: %s" % (len(ran), len(bad), bad or "none"))
sys.exit(1 if bad else 0)
