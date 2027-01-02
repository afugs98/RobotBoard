#!/usr/bin/env python3
"""Job 0d.3b (MainBoardMerge5, 2027-01-02): do the gates see the single-short screen's spots? KiCad's Python:

    job0d3b_recall.py <board> [baseline.tsv] [--sections=tier1,tier2,pinpitch,waived] [-v]

For each row of screen_fb4ab96_spots.tsv in the sections named (default: the 72 real spots), it looks for a gate
finding of the same net pair (either order, or the same nodes through rail_rule's LINKS) within 1.5 mm:
  - a RAILGAP spot that is new or worse against the baseline (default railgap_baseline.tsv, the committed one), or
  - a WIDEGAP spot, or a waived spot of either rule (pin pitch: seen, and judged by the waiver lists).
It prints each row as SEEN (with the finding) or MISSED, and a last line "recall: S seen of N; M missed".
Run on fb4ab96's board with the new rules and baseline, it should see every row; run on the fixed board, every
row should be gone (nothing to see) except the listed exceptions, which show as waived.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import pcbnew as p  # noqa: E402
import rail_rule as RG  # noqa: E402

R = 1.5


def rows(secs):
    out = []
    for ln in open(os.path.join(HERE, "screen_fb4ab96_spots.tsv")).read().splitlines()[2:]:
        c = ln.split("\t")
        if c[0] in secs:
            out.append({"sec": c[0], "id": c[1], "a": c[2], "b": c[3], "gap": float(c[4]), "layer": c[5],
                        "x": float(c[6]), "y": float(c[7])})
    return out


def same_pair(s, r, a, b):
    if {s, r} == {a, b}:
        return True
    return (RG.same_node(s, a) and RG.same_node(r, b)) or (RG.same_node(s, b) and RG.same_node(r, a))


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("-")]
    secs = ["tier1", "tier2", "pinpitch", "waived"]
    for a in argv[1:]:
        if a.startswith("--sections="):
            secs = a.split("=", 1)[1].split(",")
    base = RG.read_tsv(args[1] if len(args) > 1 else os.path.join(HERE, "..", "railgap_baseline.tsv"))
    b = p.LoadBoard(args[0])
    sp, ws = RG.spots(b)
    new, _n = RG.gate(sp, base)
    wsp, wws = RG.wide_spots(b)
    found = [("RAILGAP new", s) for s in new] + [("RAILGAP waived", s) for s in ws] + \
            [("WIDEGAP", s) for s in wsp] + [("WIDEGAP waived", s) for s in wws]
    seen = 0
    rs = rows(secs)
    for r in rs:
        hit = [(w, s) for w, s in found if same_pair(s["safe"], s["rail"], r["a"], r["b"]) and
               (math.hypot(s["x"] - r["x"], s["y"] - r["y"]) < R or
                (s["box"][0] - R <= r["x"] <= s["box"][2] + R and s["box"][1] - R <= r["y"] <= s["box"][3] + R))]
        seen += bool(hit)
        print("%-6s %-8s %-4s %-16s %-16s %.3f (%.2f, %.2f)  %s" % (
            "SEEN" if hit else "MISSED", r["sec"], r["id"], r["a"], r["b"], r["gap"], r["x"], r["y"],
            ("%s: %s" % (hit[0][0], RG.fmt(hit[0][1]))) if hit else ""))
    print("recall: %d seen of %d; %d missed" % (seen, len(rs), len(rs) - seen))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
