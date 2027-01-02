#!/usr/bin/env python3
"""The self-compare guard (2027-01-01, Wags, after the re-check of 6f069e3), shared by check_pours.py and
copper_diff.py, plain python3 (gate_check.py uses it too). A job's run names the two commits it compares:

    --prev-commit=<sha> --cur-commit=<sha> [--board-unchanged=<reason>]     (or "--prev-commit <sha>", etc.)

<prev> is the previous job's commit (the one its board and project files came from, with `git show`); <cur> is the
commit that holds the job's board. It fails outright (the script stops before it compares anything) if:
- only one of the two commits is given, or either isn't a commit of this repo;
- prev and cur are the same commit (a self-compare);
- prev isn't a strict ancestor of cur (`git merge-base --is-ancestor`);
- the previous and current board files have the same sha256, unless --board-unchanged gives a reason (a job that
  doesn't touch the board file, a schematic-only job); the flag with boards that differ also fails, and so does an
  empty reason.
Each "if" that decides a guard ends with "# GUARD:<name>", so the self-tests can build a mutant with that guard
taken out (its condition made False) and show a case then goes wrong (test_job_guard.py; gate_check's own guards,
marked the same way, in test_gates.py). Without any of the three options the run isn't a job run: the header
says "commits: none given", and gate_check fails such a log.
"""
import hashlib
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OPTS = ("--prev-commit", "--cur-commit", "--board-unchanged")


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
    GuardError on any failed guard."""
    if not got:
        return ["commits: none given (not a job run: gate_check fails this log)"]
    if "--prev-commit" not in got or "--cur-commit" not in got:  # GUARD:both
        raise GuardError("a job run needs both --prev-commit and --cur-commit")
    p, c = check_commits(got["--prev-commit"], got["--cur-commit"])
    hb, ha = sha16(before), sha16(after)
    why = got.get("--board-unchanged")
    if why is not None and not why.strip():  # GUARD:reason
        raise GuardError("--board-unchanged needs a reason")
    if hb == ha and why is None:  # GUARD:unchanged
        raise GuardError("the previous and current boards are the same file (sha256 %s): a self-compare, or a job that "
                         "doesn't touch the board (then say so with --board-unchanged=<reason>)" % hb)
    if hb != ha and why is not None:  # GUARD:flag
        raise GuardError("--board-unchanged given, but the boards differ (sha256 %s, %s)" % (hb, ha))
    return ["commits: prev %s cur %s (prev a strict ancestor of cur)" % (p, c),
            ("board unchanged: YES, allowed: %s (sha256 %s)" % (why.strip(), hb)) if why is not None else
            ("board unchanged: no (sha256 %s -> %s)" % (hb, ha))]
