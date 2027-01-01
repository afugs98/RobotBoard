#!/usr/bin/env python3
"""PROTECTED copper gate (MainBoardMerge5 step 4, CheckStep4Plan MUST 2). Any Python 3, no KiCad needed:

    protected_copper.py <board.kicad_pcb>            # compare with protected_copper_base.txt; exit 1 on any change
    protected_copper.py <board.kicad_pcb> --write    # write the baseline (only where a reviewed job means to)

The rule: MOTOR_BUS, MOTOR_BUS_IN and TRK_FUSED (the motor feed and the traction-buck feed, hand-checked for current
and clearance) stay byte-identical through every step 4 job: every segment, arc, via and zone of those nets, the zone
fills included, and each footprint's position with its pads on those nets, exactly as the .kicad_pcb writes them
(uuids included). Another net's lane crosses MOTOR_BUS only by a layer change; where a guarded net meets MOTOR_BUS
(HOLD_CH at KiCad (183.47, 121.53)), it's the guarded net's copper that moves. A fill change (another net's new copper
cutting a MOTOR_BUS pour) fails too: that is MOTOR_BUS copper changing.
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "protected_copper_base.txt")
PROT = ("MOTOR_BUS", "MOTOR_BUS_IN", "TRK_FUSED")
NET_RE = re.compile(r'\(net "([^"]*)"\)')


def short(n):
    return n.split("/")[-1]


def blocks(lines, depth):
    """Yield (first line index, lines) of each block that opens at exactly `depth` tabs."""
    pre = "\t" * depth + "("
    close = "\t" * depth + ")"
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith(pre):
            if ln.rstrip().endswith(")") and ln.count("(") == ln.count(")"):
                yield i, [ln]
                i += 1
                continue
            j = i + 1
            while j < len(lines) and lines[j].rstrip("\n") != close:
                j += 1
            yield i, lines[i:j + 1]
            i = j + 1
        else:
            i += 1


def items(path):
    """{net: [text of each item]} for the protected nets."""
    lines = open(path).read().split("\n")
    out = {n: [] for n in PROT}
    for _, blk in blocks(lines, 1):
        head = blk[0].strip()
        kind = head[1:].split()[0].rstrip(")")
        if kind in ("segment", "arc", "via", "zone"):
            m = NET_RE.search("\n".join(blk[:12]))
            if m and short(m.group(1)) in PROT:
                out[short(m.group(1))].append("\n".join(blk))
        elif kind == "footprint":
            sub = list(blocks(blk, 2))
            at = next(("\n".join(b) for _, b in sub if b[0].strip().startswith("(at ")), "")
            ref = next((b[0].strip() for _, b in sub if b[0].strip().startswith('(property "Reference"')), "")
            for _, b in sub:
                if b[0].strip().startswith("(pad "):
                    m = NET_RE.search("\n".join(b))
                    if m and short(m.group(1)) in PROT:
                        out[short(m.group(1))].append(ref + "\n" + at + "\n" + "\n".join(b))
    return out


def digest(path):
    """{net: (items, sha256 of the sorted item texts)}"""
    res = {}
    for n, its in items(path).items():
        h = hashlib.sha256("\n\x00".join(sorted(its)).encode()).hexdigest()
        res[n] = (len(its), h)
    return res


def check(path, base=BASE):
    """(fails, lines)"""
    d = digest(path)
    lines, fails = [], []
    if not os.path.exists(base):
        return ["PROTECTED: no baseline %s" % base], []
    want = {}
    for ln in open(base):
        c = ln.split()
        if len(c) == 3 and not ln.startswith("#"):
            want[c[0]] = (int(c[1]), c[2])
    for n in PROT:
        same = d[n] == want.get(n)
        lines.append("PROTECTED: %-12s %4d items, %s%s" % (n, d[n][0], d[n][1][:12],
                                                          "" if same else "  CHANGED (baseline %s items, %s)" % (
                                                              want.get(n, ("?", "?"))[0], want.get(n, ("?", "?"))[1][:12])))
        if not same:
            fails.append("PROTECTED: %s changed" % n)
    return fails, lines


if __name__ == "__main__":
    board = sys.argv[1]
    if "--write" in sys.argv:
        with open(BASE, "w") as f:
            f.write("# protected_copper.py baseline: net, items, sha256. Written from %s\n" % os.path.basename(board))
            for n, (k, h) in digest(board).items():
                f.write("%s %d %s\n" % (n, k, h))
        print("wrote", BASE)
        sys.exit(0)
    fl, ls = check(board)
    print("\n".join(ls))
    print("PROTECTED: %s" % ("FAIL" if fl else "PASS"))
    sys.exit(1 if fl else 0)
