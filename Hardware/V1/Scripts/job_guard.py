#!/usr/bin/env python3
"""The self-compare guard (2027-01-01, Wags, after the re-check of 6f069e3), shared by check_pours.py and
copper_diff.py, plain python3 (gate_check.py uses it too). A job's run names the two commits it compares:

    --prev-commit=<sha> --cur-commit=<sha> [--board-unchanged=<reason>] [--cur-uncommitted=<reason>]
                                                                             (or "--prev-commit <sha>", etc.)

<prev> is the previous job's commit (the one its board and project files came from, with `git show`); <cur> is the
commit that holds the job's board. It fails outright (the script stops before it compares anything) if:
- only one of the two commits is given, or either isn't a commit of this repo;
- prev and cur are the same commit (a self-compare);
- prev isn't a strict ancestor of cur (`git merge-base --is-ancestor`);
- the previous and current board files have the same sha256, unless --board-unchanged gives a reason (a job that
  doesn't touch the board file, a schematic-only job); the flag with boards that differ also fails, and so does an
  empty reason;
- (2027-01-01, the lead, after 4cf6a4d) the previous board file isn't <prev>'s committed board, or the current one
  isn't <cur>'s (sha256 against `git show <commit>:Hardware/V1/RobotBoardV1.kicad_pcb`); and (after 22f332a) the
  same for the .kicad_pro and .kicad_dru beside each board. A test run whose after files are in no commit (run 2's
  noPF board and project) says so with --cur-uncommitted=<reason>: printed and flagged like --board-unchanged, and
  gate_check refuses it in a job's log set. The flag with cur's committed files, an empty reason, or the flag with
  --board-unchanged (after 22f332a), also fails. The self-compare (prev = cur) fails whatever the flags.
Each "if" that decides a guard ends with "# GUARD:<name>", so the self-tests can build a mutant with that guard
taken out (its condition made False) and show a case then goes wrong (test_pours.py; gate_check's own guards,
marked the same way, in test_gates.py). Without any of the options the run isn't a job run: the header
says "commits: none given", and gate_check fails such a log.
"""
import hashlib
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OPTS = ("--prev-commit", "--cur-commit", "--board-unchanged", "--cur-uncommitted")
BOARD_PATH = "Hardware/V1/RobotBoardV1.kicad_pcb"      # from the repo's top, as `git show <commit>:<path>` takes it


class GuardError(Exception):
    pass


def take_options(argv):
    """argv without the guard's options, and {option: value}, for both "--opt=v" and "--opt v"."""
    rest, got = [], {}
    i = 0
    while i < len(argv):
        a = argv[i]
        k = a.split("=", 1)[0]
        if k in OPTS:
            if "=" in a:
                got[k] = a.split("=", 1)[1]
            elif i + 1 < len(argv):
                got[k] = argv[i + 1]
                i += 1
            else:
                raise GuardError("%s needs a value" % k)
        else:
            rest.append(a)
        i += 1
    return rest, got


def git(*args):
    return subprocess.run(["git", "-C", HERE] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True)


def resolve(sha):
    r = git("rev-parse", "--verify", "--quiet", sha + "^{commit}")
    if r.returncode != 0 or not r.stdout.strip():   # (also caught by the ancestor guard)
        raise GuardError("%s isn't a commit of this repo" % sha)
    return r.stdout.strip()


def sha16(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


def committed_sha16(commit, ext=".kicad_pcb"):
    """The sha256 (16 hex) of <commit>'s board (or its .kicad_pro, .kicad_dru), as `git show` gives its bytes; None
    if it has none."""
    r = subprocess.run(["git", "-C", HERE, "show", "%s:%s%s" % (commit, BOARD_PATH[:-len(".kicad_pcb")], ext)],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return hashlib.sha256(r.stdout).hexdigest()[:16] if r.returncode == 0 else None


def board_sha16(commit):
    return committed_sha16(commit)


def check_commits(prev, cur):
    """(prev, cur) as full shas, or GuardError."""
    p, c = resolve(prev), resolve(cur)
    if p == c:  # GUARD:same
        raise GuardError("self-compare: --prev-commit and --cur-commit are the same commit %s" % p[:12])
    if git("merge-base", "--is-ancestor", p, c).returncode != 0:  # GUARD:ancestor
        raise GuardError("--prev-commit %s isn't an ancestor of --cur-commit %s" % (p[:12], c[:12]))
    return p, c


def check(got, before, after):
    """The guard's header lines for a run (got from take_options, before and after the two board files); raises
    GuardError on any failed guard. The .kicad_pro and .kicad_dru beside each board (same stem) are held to the same
    commit as its board."""
    if not got:
        return ["commits: none given (not a job run: gate_check fails this log)"]
    if "--prev-commit" not in got or "--cur-commit" not in got:  # GUARD:both
        raise GuardError("a job run needs both --prev-commit and --cur-commit")
    p, c = check_commits(got["--prev-commit"], got["--cur-commit"])
    why = got.get("--board-unchanged")
    if why is not None and not why.strip():  # GUARD:reason
        raise GuardError("--board-unchanged needs a reason")
    unc = got.get("--cur-uncommitted")
    if unc is not None and not unc.strip():  # GUARD:uncreason
        raise GuardError("--cur-uncommitted needs a reason")
    if why is not None and unc is not None:  # GUARD:twoflags
        raise GuardError("--board-unchanged and --cur-uncommitted together (an unchanged board is a committed one)")
    fb, fa = files16(before), files16(after)
    hb, ha = fb[".kicad_pcb"], fa[".kicad_pcb"]
    if hb == ha and why is None:  # GUARD:unchanged
        raise GuardError("the previous and current boards are the same file (sha256 %s): a self-compare, or a job that "
                         "doesn't touch the board (then say so with --board-unchanged=<reason>)" % hb)
    if hb != ha and why is not None:  # GUARD:flag
        raise GuardError("--board-unchanged given, but the boards differ (sha256 %s, %s)" % (hb, ha))
    cp, cc = committed16(p), committed16(c)
    hp, hc = cp[".kicad_pcb"], cc[".kicad_pcb"]
    if hb != hp:  # GUARD:prevboard
        raise GuardError("the previous board (sha256 %s) isn't %s's committed board (%s)" % (hb, p[:12], hp))
    if ha != hc and unc is None:  # GUARD:curboard
        raise GuardError("the current board (sha256 %s) isn't %s's committed board (%s): commit the job's board "
                         "before the run (a test run's board in no commit: --cur-uncommitted=<reason>)" % (ha, c[:12],
                                                                                                          hc))
    if proj(fb) != proj(cp) or None in proj(cp):  # GUARD:prevproj
        raise GuardError("the previous project files (pro, dru %s) aren't %s's committed ones (%s)"
                         % (", ".join(map(str, proj(fb))), p[:12], ", ".join(map(str, proj(cp)))))
    if (proj(fa) != proj(cc) or None in proj(cc)) and unc is None:  # GUARD:curproj
        raise GuardError("the current project files (pro, dru %s) aren't %s's committed ones (%s)"
                         % (", ".join(map(str, proj(fa))), c[:12], ", ".join(map(str, proj(cc)))))
    if fa == cc and unc is not None:  # GUARD:uncflag
        raise GuardError("--cur-uncommitted given, but the current board is %s's committed board (%s)" % (c[:12], ha))
    side = "pcb %s pro %s dru %s"
    return ["commits: prev %s cur %s (prev a strict ancestor of cur)" % (p, c),
            ("boards: prev %s " + side + ", all committed; cur %s " + side) % ((p[:12],) + trio(fb) + (c[:12],) +
                                                                              trio(fa)) +
            (", all committed" if unc is None else
             " UNCOMMITTED (a test run only; gate_check refuses it), allowed: %s (%s's committed %s)"
             % (unc.strip(), c[:12], side % trio(cc))),
            ("board unchanged: YES, allowed: %s (sha256 %s)" % (why.strip(), hb)) if why is not None else
            ("board unchanged: no (sha256 %s -> %s)" % (hb, ha))]


EXTS = (".kicad_pcb", ".kicad_pro", ".kicad_dru")


def files16(board):
    """{ext: sha256 (16 hex) or None} of the board and the project files beside it (same stem)."""
    stem = os.path.splitext(board)[0]
    return {e: sha16(stem + e) if os.path.exists(stem + e) else None for e in EXTS}


def committed16(commit):
    """{ext: sha256 (16 hex) or None} of <commit>'s board and project files."""
    return {e: committed_sha16(commit, e) for e in EXTS}


def proj(d):
    return (d[".kicad_pro"], d[".kicad_dru"])


def trio(d):
    return tuple(d[e] or "none" for e in EXTS)
