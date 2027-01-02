#!/usr/bin/env python3
"""The gate comparator (job 0b, CheckStep4V2 MUST 5). Reads one job's logs (as chk8.sh writes them) and checks every
row of the gate table (Scripts/gate_baseline.tsv) against its baseline. Exits 1 on any miss: a gate that fails, a log
that's missing, or a row it doesn't know. Plain python3, no KiCad needed:

    python3 Scripts/gate_check.py <log prefix> --board=<board file> [--full] [--base=<gate table>]
        [--first-chain=<reason>]

<log prefix> is the path up to the log's own name, e.g.
Exports/RobotBoardV1-MainBoardMerge5-Step4-2027-01-01-Job2 (then -check_routing.txt, -drc.rpt, ...). Rows whose rule
starts with "full:" are checked only with --full; without it they print "skip". One line per row, then
"gate_check: PASS" or "gate_check: FAIL (<ids>)".

Job 0c (CheckJob0b NIT 3): every log must carry the line "BOARD sha256=<first 16 hex of the board file's sha256>"
(chk8 deletes the job's old logs first and stamps each log at the end). A log without the board's stamp is a miss,
so a log left from an earlier run, or from another board, can't pass.

The pour gate (2027-01-01, CheckPourGate W1-W4), rows check_pours and test_pours. chk8 gets them with these steps
(the re-check of 6f069e3, MUST 2). First the previous job's board: all three files from that job's commit <prev>,
with the same stem, and this copy is the board chk8 passes as its <previous job's board> ($2), so copper_diff and
check_pours get the same file (W1). Project files copied from today's tree would hide a job's rule change: a changed
clearance would refill both boards the same way.

    D=$R/prev_$1; rm -rf $D; mkdir -p $D
    for x in kicad_pcb kicad_pro kicad_dru; do git show <prev>:Hardware/V1/RobotBoardV1.$x > $D/RobotBoardV1.$x; done
    # then run chk8 with $2 = $D/RobotBoardV1.kicad_pcb

Both runs also name the two commits (Scripts/job_guard.py; Wags, after the re-check of 6f069e3), set once in chk8:
<prev> is the commit the board above came from, <cur> the commit that holds this job's board (so commit the job's
board before chk8, and its logs after; if HEAD is still the previous job, prev and cur are the same commit and the
guard stops the run). A job that doesn't touch the board file adds --board-unchanged=<reason>; without it,
identical boards stop the run. Each board must be its commit's board (sha256 against git show; the lead, after
4cf6a4d), so $2 must be the git-show copy above and $PWD's board the one committed as <cur>; the same for the
.kicad_pro and .kicad_dru beside each (after 22f332a). A job never passes --cur-uncommitted (a test run's flag;
gate_check misses it). <prev> must be the <cur> named in the ok commits row of the last committed job gate_check log
(the previous job's; gate_check finds it from git and misses a job that skips one), and <cur> must be HEAD or an
ancestor of it when gate_check runs. The first job under that rule, when no committed log names a cur yet, passes
gate_check --first-chain="<reason>" (FIRST below); gate_check prints it in the row. Keep each reason in its own
variable, quoted, so its spaces survive, and use the "=" form (the space form would take the next option as the
reason):

    PREV=<prev>; CUR=<cur>; UNCH=""; FIRST=""      # schematic-only job: UNCH="<reason>"; the first chained: FIRST
    ... Scripts/gate_check.py $E --board=... ${FIRST:+"--first-chain=$FIRST"} ...
    ... Scripts/copper_diff.py $2 $PWD/RobotBoardV1.kicad_pcb --prev-commit=$PREV --cur-commit=$CUR \\
        ${UNCH:+"--board-unchanged=$UNCH"} --allow=$4 --allow-fills=$5 --allow-moves=$6 ...

Then, with chk8's usual nice and noise filter, after the copper diff and before the stamp loop
(`for f in $E-*; do echo "BOARD sha256=..." >> $f; done`), so both logs get the stamp:

    echo "== check_pours"; rm -rf $R/pours; nice -n 20 $PY Scripts/check_pours.py $2 $PWD/RobotBoardV1.kicad_pcb \\
        --prev-commit=$PREV --cur-commit=$CUR ${UNCH:+"--board-unchanged=$UNCH"} \\
        --allow-file=Scripts/pour_allow.tsv --scratch=$R/pours 2>&1 | grep -v -i "$F" > $E-check_pours.txt
    tail -1 $E-check_pours.txt; pro
    echo "== test_pours"; rm -rf $R/tp; nice -n 20 $PY Scripts/test_pours.py $R/tp 2>&1 | grep -v -i "$F" \\
        > $E-test_pours.txt; tail -1 $E-test_pours.txt; pro

check_pours refuses a board without its .kicad_pro and .kicad_dru beside it. The check_pours row misses unless all
of these hold:
- W3: the last line starts "check_pours: PASS" (a crash leaves no last line: a miss), "inputs unchanged: yes", and
  the POURS line says MISS 0;
- W2: the rule header lines are exactly Scripts/pour_rules.py's for its DEFAULTS (so no threshold option, no
  --no-necks), and the log's "allowed:" lines are exactly the rows of the allow-file, the row's baseline
  (Scripts/pour_allow.tsv): none missing, none extra;
- W1: the log's before board has the sha256 copper_diff's log names as its before board (copper_diff prints
  "copper_diff: before <path> (sha256 ...)"), and its after board is the --board file;
- W4: no WARN on F.Cu or B.Cu, no neck WARN, and no WARN on a strict plane zone (pour_rules.STRICT_PLANES: GND
  In2.Cu, the power strip): each needs a row in the allow-file (net, layer, WARN, reason), which turns it into
  ALLOW. Other plane WARNs (a spread-out loss over 0.5 %, a void over 4 mm2, a joined GND hole) stay
  informational.
Scripts/pour_allow.tsv is the job's reviewed allow-file: a job that needs an allowance adds its rows in its own
commit, each with its reason, and the checker reads them; the next job takes them out. It has no rows today.
The commits row (job_guard) misses unless check_pours' and copper_diff's logs both name the commits, the same two
(a log without the lines misses); prev isn't cur and is an ancestor of cur in this repo (git merge-base); and
copper_diff's two boards differ, or both logs carry the same non-empty --board-unchanged reason, which the row
prints ("BOARD UNCHANGED") for the reviewer. The flag with boards that differ misses too. And (the lead, after
4cf6a4d) copper_diff's two boards must be prev's and cur's committed boards (git show), so a log with
--cur-uncommitted (a test run's after board in no commit) misses: it's for test runs only. After 22f332a, the row
also misses unless the .kicad_pro and .kicad_dru named in the logs' boards line are prev's and cur's committed ones;
cur is HEAD or an ancestor of it (an amended or rebased board commit leaves an orphan); and prev is the cur named in
the ok commits row of the last committed job gate_check log that ends "gate_check: PASS" (Exports/*-gate_check.txt,
in cur's tree, by the newest commit that added or changed one; a FAIL log, a MISS commits row or a log from before
the rule is skipped: MUST A, after ff674de), so a job can't skip the previous job's board. After ff674de it also
misses when an older job's log (one in prev's tree) isn't the same blob in cur's tree: changed or deleted by any
commit, a merge included, and a rename too (after 7d2f710; a job's rerun of its own log is fine), and when a merge
after the chained log joins two parallel jobs: both parents' last chained logs name a cur and neither cur is an
ancestor of the other (after 6232cc5, MUST G; a side with no chain or an older one, such as main moved on while the
job ran, is normal). The reviewer decides. After 271fd7c the chained log itself must be the blob the commit that
first added it after its named cur gave it (git log --full-history --diff-filter=A --reverse <named cur>..cur;
after 6232cc5 every such add, on any side of a merge, must be cur's blob), so an edit of the previous job's log
misses, and so does a side branch's forged copy kept by a merge, and a rerun that overwrites a job's log under the
same name (give a rerun's logs a new name). The row prints that commit ("chained
from <file> (added in <commit>)"). A gate_check log with two gate_check: result lines or two commits rows misses
in the lookup, and so does a check_pours or copper_diff log with two commits, boards or board-unchanged lines. A
test set's gate_check log is named *-gate_check-testset.txt, so it never joins the chain. The first job under the
rule, when no such log names a cur, passes gate_check --first-chain=<reason>, which the row prints ("FIRST CHAIN")
for the reviewer; the flag when a log names a cur, or an empty reason, misses.
The test_pours row misses unless the log says 0 wrong and at least the baseline's cases, and its "tested:" line
names today's check_pours.py, pour_rules.py, test_pours.py and job_guard.py (their sha256), so a log from an older
script, or from a weakened self-test, fails.
"""
import hashlib
import glob
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


STAMP = None


def board_stamp(path):
    return "BOARD sha256=" + hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


def read(path):
    if not os.path.exists(path):
        raise Miss("log missing: %s" % os.path.basename(path))
    t = open(path, errors="replace").read()
    if STAMP is None or STAMP not in t:
        raise Miss("log not stamped with this board (%s): %s" % (STAMP, os.path.basename(path)))
    return "\n".join(ln for ln in t.splitlines() if not ln.startswith("BOARD sha256=")) + "\n"


class Miss(Exception):
    pass


def line(text, start):
    for ln in text.splitlines():
        if ln.startswith(start):
            return ln
    raise Miss("no line starting %r" % start)


def num(rx, text, what):
    m = re.search(rx, text)
    if not m:
        raise Miss("can't read %s" % what)
    return int(m.group(1))


def n_of_n(text, rx, at_least, what):
    m = re.search(rx, text)
    if not m:
        raise Miss("can't read %s" % what)
    a, b = int(m.group(1)), int(m.group(2))
    if a != b:
        raise Miss("%s: %d of %d" % (what, a, b))
    if b < at_least:
        raise Miss("%s: %d cases, baseline %d (cases lost)" % (what, b, at_least))
    return "%d of %d" % (a, b)


def drc_counts(P):
    t = read(P + "-drc.rpt")
    cats = {}
    sev = {}
    lines = t.splitlines()
    for i, ln in enumerate(lines):
        m = re.match(r"^\[([a-z_]+)\]", ln)
        if m:
            c = m.group(1)
            cats[c] = cats.get(c, 0) + 1
            s = lines[i + 1].strip().split("; ")[-1] if i + 1 < len(lines) else ""
            sev.setdefault(c, set()).add(s)
    if "Found" not in t:
        raise Miss("DRC report unreadable")
    return cats, sev


def check(gid, base, P):
    if gid == "drc_errors":
        cats, sev = drc_counts(P)
        n = sum(v for c, v in cats.items() if c != "unconnected_items" and "error" in sev[c])
        if n > int(base):
            raise Miss("%d DRC errors besides unconnected (baseline %s)" % (n, base))
        return "%d" % n
    if gid in ("drc_unconnected", "drc_via_dangling", "drc_lib_mismatch"):
        cats, _ = drc_counts(P)
        n = cats.get({"drc_unconnected": "unconnected_items", "drc_via_dangling": "via_dangling",
                      "drc_lib_mismatch": "lib_footprint_mismatch"}[gid], 0)
        if n > int(base):
            raise Miss("%d (baseline %s)" % (n, base))
        return "%d" % n
    if gid == "drc_categories":
        cats, _ = drc_counts(P)
        new = sorted(set(cats) - set(base.split(",")))
        if new:
            raise Miss("new DRC categories: %s" % ", ".join(new))
        return ", ".join("%s %d" % kv for kv in sorted(cats.items()))
    cr = None
    if gid in ("islands", "joined", "zero_lines", "fanout", "fails", "railgap", "protected"):
        cr = read(P + "-check_routing.txt")
    if gid == "islands":
        n = num(r"ISLANDS: stuck connections (\d+)", cr, "ISLANDS")
        if n > int(base):
            raise Miss("%d (baseline %s)" % (n, base))
        return "%d" % n
    if gid == "joined":
        n = num(r"JOINED: .*now with a stuck island: (\d+)", cr, "JOINED")
        f = line(cr, "FAILS:")
        m = re.search(r"'JOINED: ([^']*)'", f)
        names = set(x.strip() for x in m.group(1).split(",")) if m else set()
        new = sorted(names - set(base.split(",")))
        if new or n > len(base.split(",")):
            raise Miss("%d joined, new names: %s" % (n, ", ".join(new) or "none"))
        return "%d, no new name" % n
    if gid == "zero_lines":
        got = []
        for k in base.split(","):
            ln = line(cr, k + ":") if k != "ONE" else line(cr, "ONE ")
            if k == "R3":
                v = num(r"within [\d.]+ mm of (\d+)", ln, "R3")
            elif k == "WIDTH":
                v = num(r"needs: (\d+)", ln, "WIDTH") + num(r"current: (\d+)", ln, "WIDTH vias")
            elif k == "VIP":
                v = num(r"SMD pad (\d+)", ln, "VIP") + num(r"touching one (\d+)", ln, "VIP touching")
            elif k == "PADLESS":
                v = num(r"no pad (\d+)", ln, "PADLESS")
            else:
                v = num(r"problems (\d+)", ln, k)
            if v:
                raise Miss("%s: %d" % (k, v))
            got.append("%s 0" % k)
        return ", ".join(got)
    if gid == "fanout":
        n = num(r"still open (\d+)", line(cr, "FANOUT (released)"), "FANOUT")
        if n > int(base):
            raise Miss("%d still open" % n)
        return "%d open" % n
    if gid == "fails":
        f = line(cr, "FAILS:")
        ent = re.findall(r"'([A-Z0-9_ ()]+?):", f)
        new = sorted(set(ent) - set(base.split(",")))
        if new:
            raise Miss("FAILS has %s" % ", ".join(new))
        return "only %s" % (", ".join(ent) or "none")
    if gid == "railgap":
        ln = line(cr, "RAILGAP:")
        m = re.search(r"(\d+) in all, baseline (\S+); new or worse (\d+)", ln)
        if not m:
            raise Miss("RAILGAP line unreadable (old check_routing?): %s" % ln[:120])
        tot, bl, nw = int(m.group(1)), m.group(2), int(m.group(3))
        if nw or tot > int(base) or bl != base:
            raise Miss("%d in all, baseline file %s, table %s, new or worse %d" % (tot, bl, base, nw))
        return "%d in all, new or worse 0" % tot
    if gid == "protected":
        want = {}
        for ln in open(os.path.join(HERE, "..", base) if not os.path.isabs(base) else base).read().splitlines():
            if ln.strip() and not ln.startswith("#"):
                n, k, h = ln.split()
                want[n] = (int(k), h)
        got = {}
        for ln in cr.splitlines():
            m = re.match(r"PROTECTED: (\S+)\s+(\d+) items, ([0-9a-f]+)", ln)
            if m:
                got[m.group(1)] = (int(m.group(2)), m.group(3))
        bad = [n for n, (k, h) in want.items() if n not in got or got[n][0] != k or not h.startswith(got[n][1])]
        if bad or "PROTECTED:" in line(cr, "FAILS:"):
            raise Miss("changed: %s" % ", ".join(bad or ["(FAILS lists PROTECTED)"]))
        return "%d nets unchanged" % len(want)
    if gid == "check_placement":
        t = read(P + "-check_placement.txt").strip().splitlines()
        if not t or t[-1].strip() != "check_placement: PASS":
            raise Miss(t[-1] if t else "empty")
        return "PASS"
    if gid == "check_ripold":
        fs = sorted(glob.glob(glob.escape(P) + "-check_ripold_*.txt"))
        if len(fs) < int(base):
            raise Miss("%d logs, baseline %s" % (len(fs), base))
        bad = [os.path.basename(f) for f in fs if not read(f).strip().endswith("check_ripold: PASS")]
        if bad:
            raise Miss("not PASS: %s" % ", ".join(bad))
        return "%d PASS" % len(fs)
    if gid == "canary":
        t = read(P + "-canary.txt").strip().splitlines()
        if not t or not t[-1].startswith("PASS"):
            raise Miss(t[-1] if t else "empty")
        return "PASS"
    if gid == "test_railgap":
        t = read(P + "-test_railgap.txt")
        m = re.search(r"(\d+) cases, (\d+) wrong", t)
        if not m:
            raise Miss("no summary line")
        if int(m.group(2)) or int(m.group(1)) < int(base):
            raise Miss("%s cases, %s wrong (baseline %s cases)" % (m.group(1), m.group(2), base))
        return "%s cases, 0 wrong" % m.group(1)
    if gid == "test_r5":
        return n_of_n(read(P + "-test_r5.txt"), r"(\d+) of (\d+) as expected", int(base), "test_r5")
    if gid == "copper_diff":
        t = read(P + "-copperdiff.txt").strip().splitlines()
        if not t or t[-1].strip() != "copper_diff: PASS":
            raise Miss(t[-1] if t else "empty")
        return "PASS"
    if gid == "test_route_rules":
        return n_of_n(read(P + "-test_route_rules.txt"), r"(\d+) of (\d+) as expected", int(base), gid)
    if gid == "test_ripold":
        return n_of_n(read(P + "-cff772c-test_ripold.txt"), r"(\d+) of (\d+) as expected", int(base), gid)
    if gid == "test_fixwidths":
        return n_of_n(read(P + "-test_fixwidths.txt"), r"(\d+) of (\d+) cases ok", int(base), gid)
    if gid == "erc":
        n = num(r"ERC messages: (\d+)", read(P + "-erc.rpt"), "ERC")
        if n > int(base):
            raise Miss("%d ERC messages (baseline %s)" % (n, base))
        return "%d" % n
    if gid == "check_netlist":
        n = num(r": (\d+) problems", read(P + "-check_netlist.txt"), "check_netlist")
        if n > int(base):
            raise Miss("%d problems" % n)
        return "%d problems" % n
    if gid == "test_pin_rules":
        return n_of_n(read(P + "-test_pin_rules.txt"), r"(\d+) of (\d+) as expected", int(base), gid)
    if gid == "test_gates":
        t = read(P + "-test_gates.txt")
        m = re.search(r"(\d+) cases, (\d+) wrong", t)
        if not m or int(m.group(2)) or int(m.group(1)) < int(base):
            raise Miss(m.group(0) if m else "no summary line")
        return "%s cases, 0 wrong" % m.group(1)
    if gid == "check_pours":
        return check_pours_row(base, P)
    if gid == "test_pours":
        t = read(P + "-test_pours.txt")
        m = re.search(r"test_pours: (\d+) cases, (\d+) wrong", t)
        if not m or int(m.group(2)) or int(m.group(1)) < int(base):
            raise Miss("%s (baseline %s cases)" % (m.group(0) if m else "no summary line", base))
        m2 = re.search(r"^tested: (.*)$", t, re.M)
        got = dict(re.findall(r"(\S+\.py) sha256=([0-9a-f]{16})", m2.group(1))) if m2 else {}
        now = {s: sha16(os.path.join(HERE, s)) for s in TESTED}
        if got != now:
            raise Miss("the log tested %s; today's are %s" % (", ".join("%s %s" % kv for kv in sorted(got.items()))
                                                             or "unnamed scripts",
                                                             ", ".join("%s %s" % kv for kv in sorted(now.items()))))
        return "%s cases, 0 wrong, today's %s" % (m.group(1), ", ".join(TESTED))
    if gid == "commits":
        return commits_row(P)
    raise Miss("unknown gate id (add a handler or take the row out in a reviewed commit)")


TESTED = ("check_pours.py", "pour_rules.py", "test_pours.py", "job_guard.py")   # test_pours' "tested:" line


def commits_row(P):
    """The self-compare guard (Wags, after the re-check of 6f069e3): check_pours' and copper_diff's logs both name
    the job's --prev-commit and --cur-commit, the same two; prev is a strict ancestor of cur; and the two boards
    differ, or both logs carry the same --board-unchanged reason (then the row says so, for the reviewer); and
    (the lead, after 4cf6a4d) copper_diff's two boards are prev's and cur's committed boards (git show), with no
    --cur-uncommitted (a test run's flag, never a job's); and (after 22f332a) the boards line's .kicad_pro and
    .kicad_dru are prev's and cur's committed ones, cur is HEAD or an ancestor of it, and prev is the cur named by
    the last committed job gate_check log at or before cur (or --first-chain=<reason>, when no such log names one).
    Each deciding "if" ends with "# GUARD:<name>" (test_gates builds a mutant without it)."""
    sys.path.insert(0, HERE)
    import job_guard as JG
    logs = {"check_pours": (read(P + "-check_pours.txt"), ""), "copper_diff": (read(P + "-copperdiff.txt"),
                                                                              "copper_diff: ")}
    found = {}
    for k, (txt, pre) in logs.items():
        c = re.search(r"^%scommits: prev ([0-9a-f]{40}) cur ([0-9a-f]{40}) " % pre, txt, re.M)
        u = re.search(r"^%sboard unchanged: (.*)$" % pre, txt, re.M)
        b = re.search(r"^%sboards: (.*)$" % pre, txt, re.M)
        found[k] = (c.groups() if c else None, u.group(1).strip() if u else None, b.group(1).strip() if b else None)
    missing = [k for k, v in found.items() if None in v]
    if missing:  # GUARD:lines
        raise Miss("no commits, boards or board-unchanged line in %s's log (a job run passes --prev-commit and "
                   "--cur-commit)" % " and ".join(missing))
    twice = ["%s's %s" % (k, tag) for k, (txt, pre) in sorted(logs.items()) for tag in ("commits", "boards",
                                                                                        "board unchanged")
             if len(re.findall(r"^%s%s: " % (pre, tag), txt, re.M)) > 1]
    if twice:  # GUARD:once
        raise Miss("more than one %s line (two runs in one log?)" % ", ".join(twice))
    (c1, u1, b1), (c2, u2, b2) = found["check_pours"], found["copper_diff"]
    if c1 != c2 or u1 != u2 or b1 != b2:  # GUARD:agree
        raise Miss("check_pours and copper_diff name different commits, boards or board-unchanged lines: %s %s / %s "
                   "%s" % (c1[0][:12], c1[1][:12], c2[0][:12], c2[1][:12]))
    if "UNCOMMITTED" in b1:  # GUARD:uncommitted
        raise Miss("the current board is in no commit (--cur-uncommitted, for test runs only, never a job's log set)")
    prev, cur = c1
    if prev == cur:  # GUARD:same
        raise Miss("self-compare: prev and cur are the same commit %s" % prev[:12])
    r = subprocess.run(["git", "-C", HERE, "merge-base", "--is-ancestor", prev, cur], stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE)
    if r.returncode != 0:  # GUARD:ancestor
        raise Miss("prev %s isn't an ancestor of cur %s in this repo" % (prev[:12], cur[:12]))
    r = subprocess.run(["git", "-C", HERE, "merge-base", "--is-ancestor", cur, "HEAD"], stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE)
    if r.returncode != 0:  # GUARD:curhead
        raise Miss("cur %s isn't HEAD or an ancestor of it (an amended or rebased board commit?)" % cur[:12])
    shas = [re.search(r"^copper_diff: %s\s+.+ \(sha256 ([0-9a-f]{16})\)" % tag, logs["copper_diff"][0], re.M)
            for tag in ("before", "after")]
    if not all(shas):
        raise Miss("copper_diff's log doesn't name both boards")
    same = shas[0].group(1) == shas[1].group(1)
    flag = re.match(r"^YES, allowed: (.*) \(sha256 [0-9a-f]{16}\)$", u1)
    if same and not flag:  # GUARD:unchanged
        raise Miss("the previous and current boards are the same file (sha256 %s) and no --board-unchanged reason"
                   % shas[0].group(1))
    if flag and not flag.group(1).strip():  # GUARD:reason
        raise Miss("--board-unchanged with no reason")
    if flag and not same:  # GUARD:flag
        raise Miss("--board-unchanged, but the boards differ (%s, %s)" % (shas[0].group(1), shas[1].group(1)))
    hp, hc = JG.board_sha16(prev), JG.board_sha16(cur)
    if shas[0].group(1) != hp:  # GUARD:prevboard
        raise Miss("copper_diff's previous board (sha256 %s) isn't %s's committed board (%s)"
                   % (shas[0].group(1), prev[:12], hp))
    if shas[1].group(1) != hc:  # GUARD:curboard
        raise Miss("copper_diff's current board (sha256 %s) isn't %s's committed board (%s)"
                   % (shas[1].group(1), cur[:12], hc))
    note = ("; BOARD UNCHANGED, allowed: %s (reviewer: check this job touches no board file)" % flag.group(1)
            if flag else "; the board changed")
    bm = re.match(r"^prev [0-9a-f]{12} pcb [0-9a-f]{16} pro (\w+) dru (\w+), all committed; cur [0-9a-f]{12} pcb "
                  r"[0-9a-f]{16} pro (\w+) dru (\w+)", b1)
    if not bm:
        raise Miss("can't read the boards line: %s" % b1[:80])
    cp, cc = JG.committed16(prev), JG.committed16(cur)
    if bm.group(1, 2) != JG.proj(cp):  # GUARD:prevproj
        raise Miss("the previous project files (pro, dru %s) aren't %s's committed ones (%s)"
                   % (", ".join(bm.group(1, 2)), prev[:12], ", ".join(map(str, JG.proj(cp)))))
    if bm.group(3, 4) != JG.proj(cc):  # GUARD:curproj
        raise Miss("the current project files (pro, dru %s) aren't %s's committed ones (%s)"
                   % (", ".join(bm.group(3, 4)), cur[:12], ", ".join(map(str, JG.proj(cc)))))
    chain = chain_check(prev, cur, FIRST_CHAIN)
    return "prev %s, cur %s, both committed boards and project files%s%s" % (prev[:12], cur[:12], note, chain)


FIRST_CHAIN = None       # --first-chain=<reason>
JOB_LOGS = "Hardware/V1/Exports/*-gate_check.txt"      # a job's; a test set's is *-gate_check-testset.txt


def git_top(*args):
    top = subprocess.run(["git", "-C", HERE, "rev-parse", "--show-toplevel"], stdout=subprocess.PIPE,
                         universal_newlines=True).stdout.strip()
    return subprocess.run(["git", "-C", top] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True).stdout


def chain_check(prev, cur, first):
    """The chain (the lead, after 22f332a; MUST A and SHOULDs B and C after ff674de): prev is the cur named by the
    last chained job gate_check log at or before cur (last_job_log), or first (--first-chain=<reason>) when there's
    none; every job gate_check log in prev's tree is the same blob in cur's; and every merge after that log has parents
    whose last chained logs agree. The row's text, or Miss."""
    path, named, at, full = last_job_log(cur)
    if first is not None and not first.strip():  # GUARD:chainreason
        raise Miss("--first-chain with no reason")
    if named and not prev.startswith(named):  # GUARD:chain
        raise Miss("prev %s skips a job: the last chained gate_check log at or before cur (%s) names cur %s"
                   % (prev[:12], path, named))
    if not named and first is None:  # GUARD:firstchain
        raise Miss("no committed gate_check log at or before cur passes and names a cur: the first job under the "
                   "chain rule passes --first-chain=<reason>")
    if named and first is not None:  # GUARD:chainflag
        raise Miss("--first-chain given, but %s names cur %s" % (path, named))
    old = old_log_changes(prev, cur)
    if old:  # GUARD:oldlog
        raise Miss("an older job's gate_check log in prev's tree isn't the same in cur's tree (%s); a job adds its own "
                   "log, never edits or deletes an older one" % ", ".join(old))
    added = None
    if named:
        # SHOULD D (after 271fd7c): the chained log is the blob the commit that first added it after its named cur
        # gave it (the previous job's logs commit), not an edit since. MUST G (after 6232cc5): every add of it after
        # its named cur, on any side of a merge (--full-history, so a merge that keeps a side branch's forged copy
        # can't hide the real add), must be cur's blob
        adds = git_top("log", "--full-history", "--format=%H", "--diff-filter=A", "--reverse", "%s..%s" % (named, cur),
                       "--", full).split()
        added = adds[0] if adds else None
        now = git_top("rev-parse", "%s:%s" % (cur, full))
        same = bool(adds) and all(git_top("rev-parse", "%s:%s" % (x, full)) == now for x in adds)
        if not same:  # GUARD:chainedit
            raise Miss("the chained log %s isn't as it was added after its named cur %s (%s): edited since, "
                       "overwritten by a rerun, or added twice; the reviewer decides"
                       % (path, named, "added in %s" % ", ".join(x[:12] for x in adds) if adds else
                          "not added after it"))
        for m in git_top("rev-list", "--merges", "%s..%s" % (at, cur)).split():
            sides = [last_job_log(par)[1] for par in git_top("rev-list", "--parents", "-n", "1", m).split()[1:]]
            # MUST G: a side with no chain, or an older one (main, moved on while the job ran), is normal; two jobs
            # run in parallel (both sides name a cur, neither an ancestor of the other) aren't
            ns = [s for s in sides if s]
            parallel = len(ns) == 2 and not (is_ancestor(ns[0], ns[1]) or is_ancestor(ns[1], ns[0]))
            if parallel:  # GUARD:merge
                raise Miss("merge %s: its parents' last chained logs name curs of two parallel jobs (%s); the "
                           "reviewer decides" % (m[:12], ", ".join(ns)))
    return ("; FIRST CHAIN, allowed: %s (reviewer: check no earlier job log passes and names a cur)" % first.strip()
            if first is not None else "; chained from %s (added in %s)" % (path, added[:12]))


def is_ancestor(a, b):
    """a is b or an ancestor of it."""
    return subprocess.run(["git", "-C", HERE, "merge-base", "--is-ancestor", a, b], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE).returncode == 0


def chained(txt, name=""):
    """The cur a job gate_check log's ok commits row names, if the log ends gate_check: PASS (MUST A); else None.
    Miss on a log with more than one gate_check: result line or commits row (Nit E, after 271fd7c)."""
    runs = max(len(re.findall(r"^gate_check: ", txt, re.M)), len(re.findall(r"^\S+\s+commits\s", txt, re.M)))
    if runs > 1:  # GUARD:onerun
        raise Miss("the gate_check log %s holds more than one run (two gate_check: lines or commits rows)" % name)
    m = re.search(r"^ok\s+commits\s+prev [0-9a-f]{12,40}, cur ([0-9a-f]{12,40})", txt, re.M)
    ends = [ln for ln in txt.splitlines() if ln.startswith("gate_check: ")]
    return m.group(1) if m and ends and ends[-1].startswith("gate_check: PASS") else None


def last_job_log(cur):
    """(file name, the cur it names, the commit that last added or changed it) of the last chained job gate_check log
    in cur's tree: by the newest commit reachable from cur that added or changed one, skipping every log that doesn't
    end "gate_check: PASS" with an ok commits row (a failed run's logs, a MISS commits row, a log from before the
    chain rule), and its path from the repo's top. (None, None, None, None) if there's none."""
    have = set(git_top("ls-tree", "-r", "--name-only", cur, "Hardware/V1/Exports/").split("\n"))
    seen, at = set(), None
    for ln in git_top("log", "--format=@%H", "--name-only", "--diff-filter=AM", cur, "--", JOB_LOGS).splitlines():
        if ln.startswith("@"):
            at = ln[1:]
        elif ln and ln in have and ln not in seen and ln.endswith("-gate_check.txt"):
            seen.add(ln)
            named = chained(git_top("show", "%s:%s" % (cur, ln)), os.path.basename(ln))
            if named is None:  # GUARD:passonly
                continue
            return os.path.basename(ln), named, at, ln
    return None, None, None, None


def old_log_changes(prev, cur):
    """Job gate_check logs in prev's tree (an older job's) whose blob in cur's tree isn't the same: changed or
    deleted, by any commit, a merge included (SHOULD B, the lead after 7d2f710). A legitimate deletion (a rename)
    misses too; the reviewer handles it. A job's own log, added after prev and rerun, isn't one."""
    def blobs(c):
        out = {}
        for ln in git_top("ls-tree", "-r", c, "Hardware/V1/Exports/").splitlines():
            meta, _, p = ln.partition("\t")
            if p.endswith("-gate_check.txt"):
                out[p] = meta.split()[2]
        return out
    b0, b1 = blobs(prev), blobs(cur)
    return ["%s %s" % (os.path.basename(p), "deleted" if p not in b1 else "changed") for p in sorted(b0)
            if b1.get(p) != b0[p]]


def sha16(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


def read_pour_allow(path):
    """The job's reviewed pour allow-file: {(net, layer or *, WARN or MISS, reason)}."""
    rows = set()
    for ln in open(path).read().splitlines():
        if ln.strip() and not ln.lstrip().startswith("#"):
            c = [x.strip() for x in ln.split("\t")]
            if len(c) != 4 or c[2] not in ("WARN", "MISS") or not c[0] or not c[3]:
                raise Miss("bad row in %s (net, layer or *, WARN or MISS, reason): %r" % (os.path.basename(path), ln))
            rows.add((c[0], c[1] or "*", c[2], c[3]))
    return rows


def check_pours_row(base, P):
    """The pour gate's log (CheckPourGate W1-W4): it passed (the last line, inputs unchanged, MISS 0), with the
    default rules, against copper_diff's before board and this board, with exactly the allow-file's allowances, and
    every outer-layer, neck or strict-plane (pour_rules.STRICT_PLANES: In2 GND) WARN allowed."""
    import pour_rules as PR
    t = read(P + "-check_pours.txt")
    lines = [ln for ln in t.splitlines() if ln.strip()]
    probs = []
    last = lines[-1] if lines else ""
    if not last.startswith("check_pours: PASS"):
        probs.append("last line %r" % (last[:90] if last.startswith("check_pours: ") else
                                       "missing (the run stopped early)"))
    if "inputs unchanged: yes" not in lines:
        probs.append("no 'inputs unchanged: yes'")
    m = [re.match(r"^POURS: .*; MISS (\d+), WARN (\d+), allowed (\d+)$", ln) for ln in lines]
    m = [x for x in m if x]
    if not m or int(m[0].group(1)) != 0:
        probs.append("POURS line %s" % ("MISS %s" % m[0].group(1) if m else "missing"))
    want = PR.header_lines(PR.DEFAULTS)
    got = [ln for ln in lines if ln.startswith(PR.HEADER_PREFIXES)]
    if got != want:
        diff = [g for g in got if g not in want] or ["(lines missing)"]
        probs.append("rule header not the defaults (pour_rules.py): %s" % diff[0][:110])
    boards = {}
    for tag in ("before", "after"):
        mm = [re.match(r"^%s\s+(.+) \(sha256 ([0-9a-f]{16})\)" % tag, ln) for ln in lines]
        mm = [x for x in mm if x]
        boards[tag] = mm[0].group(2) if mm else None
    cd = [re.match(r"^copper_diff: before\s+(.+) \(sha256 ([0-9a-f]{16})\)", ln)
          for ln in read(P + "-copperdiff.txt").splitlines()]
    cd = [x for x in cd if x]
    if not cd:
        probs.append("copper_diff's log names no before board")
    elif boards["before"] != cd[0].group(2):
        probs.append("before board sha256 %s, copper_diff's %s" % (boards["before"], cd[0].group(2)))
    if "BOARD sha256=%s" % boards["after"] != STAMP:
        probs.append("after board sha256 %s isn't this board (%s)" % (boards["after"], STAMP))
    af = os.path.join(HERE, "..", base) if not os.path.isabs(base) else base
    rows = read_pour_allow(af)
    al = set()
    for ln in lines:
        if ln.startswith("allowed:"):
            x = re.match(r"^allowed: (\S+) on (.+?) up to (WARN|MISS): (.*)$", ln)
            if not x:
                probs.append("unreadable %r" % ln[:80])
                continue
            al.add((x.group(1), "*" if x.group(2) == "every layer" else x.group(2), x.group(3), x.group(4).strip()))
    if al - rows:
        probs.append("allowed but not in %s: %s" % (base, ", ".join("%s %s" % a[:2] for a in sorted(al - rows))))
    if rows - al:
        probs.append("in %s but not used by the run: %s" % (base, ", ".join("%s %s" % a[:2] for a in
                                                                          sorted(rows - al))))
    loose = []
    for ln in lines:
        w = re.match(r"^WARN\s+(\S+)\s+(\S+\.Cu)\s", ln)
        if w and (w.group(2) in ("F.Cu", "B.Cu") or " neck " in ln or (w.group(1), w.group(2)) in PR.STRICT_PLANES):
            loose.append("%s %s" % (w.group(1), w.group(2)))
    if loose:
        probs.append("WARN not in the allow-file (outer layer, neck or strict plane): %s" % ", ".join(loose))
    if probs:
        raise Miss("; ".join(probs))
    return "PASS, MISS 0, %s plane WARN, %d allowed" % (m[0].group(2), len(al))


def main(argv):
    global STAMP
    args = [a for a in argv[1:] if not a.startswith("--")]
    full = "--full" in argv
    bf = next((a[len("--board="):] for a in argv if a.startswith("--board=")), None)
    if not bf or not os.path.exists(bf):
        print("gate_check: FAIL (--board=<board file> is required and must exist: %s)" % bf)
        return 1
    STAMP = board_stamp(bf)
    global FIRST_CHAIN
    FIRST_CHAIN = next((a[len("--first-chain="):] for a in argv if a.startswith("--first-chain=")), None)
    print("board %s: %s" % (bf, STAMP))
    basef = next((a[len("--base="):] for a in argv if a.startswith("--base=")), os.path.join(HERE, "gate_baseline.tsv"))
    if len(args) != 1:
        print(__doc__)
        return 2
    P = args[0]
    rows = []
    for ln in open(basef).read().splitlines():
        if ln.strip() and not ln.startswith("#"):
            c = ln.split("\t")
            if len(c) != 3:
                print("gate_check: FAIL (bad row in %s: %r)" % (basef, ln))
                return 1
            rows.append(c)
    bad = []
    for gid, base, rule in rows:
        if rule.startswith("full:") and not full:
            print("skip  %-17s (full only)" % gid)
            continue
        try:
            got = check(gid, base, P)
            print("ok    %-17s %s" % (gid, got))
        except Miss as e:
            print("MISS  %-17s %s   [rule: %s]" % (gid, e, rule))
            bad.append(gid)
    print("gate_check: %s" % ("FAIL (%s)" % ", ".join(bad) if bad else "PASS (%d rows)" % len(rows)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
