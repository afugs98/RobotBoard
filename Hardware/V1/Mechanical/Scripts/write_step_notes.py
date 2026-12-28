#!/usr/bin/env python3
"""Write MainBoardV1-STEP-notes.md from the extracted board and the STEP check. Plain python3.

    python3 write_step_notes.py <mech.json> <MainBoardV1-STEP-boxes.json> <real_extents.json> <out.md> --commit <sha>
"""
import datetime
import json
import sys


def f1(v):
    return ("%.2f" % v).rstrip("0").rstrip(".")


def main():
    argv = sys.argv[1:]
    commit = "unknown"
    if "--commit" in argv:
        i = argv.index("--commit"); commit = argv[i + 1]; del argv[i:i + 2]
    mech, bj, ext = (json.load(open(a)) for a in argv[:3])
    out = argv[3]
    W, H, T = mech["width"], mech["height"], mech["thickness"]
    S, PCB, RJ, USB = bj["stack"], bj["nuc_pcb"], bj["rj45"], bj["usb"]
    rows = bj["rows"]
    n_real = sum(1 for r in rows if r["model"].startswith("real"))
    part_boxes = [b for b in bj["boxes"] if b["ref"] != "H1503"]
    nuc_boxes = [b for b in bj["boxes"] if b["ref"] == "H1503"]
    n_none = sum(1 for r in rows if r["model"].startswith("none"))
    tall = sorted((p for p in mech["parts"] if p["height"] and p["height"] > 4.5), key=lambda p: -p["height"])
    lo, hi = ext.get("_lowest", [None, ""]), ext.get("_highest", [None, ""])
    nucl = mech["nucleo"]["outline"]
    L = []
    a = L.append
    a("# Main board V1: STEP notes")
    a("")
    a("*Board commit %s (placement fix pass: placed, not routed). Made %s by `Scripts/run_all.sh`; re-run it on the "
      "final commit. EST = estimate, ASSUMED = not checked.*" % (commit, datetime.date.today().isoformat()))
    a("")
    a("**`MainBoardV1.step`**: the board, %d parts with real KiCad 3D models, %d parts as sized boxes, and the "
      "Nucleo as %d boxes. Units mm." % (n_real, len(part_boxes), len(nuc_boxes)))
    a("")
    a("| | |")
    a("|---|---|")
    a("| Origin | The board's **lower-left corner**. x right, y up, z up. |")
    a("| Board | %s × %s mm, %s mm thick, 2 mm corner radius. Bottom face z = 0, top face z = %s; every part sits on z = %s. (KiCad writes the board solid as the dielectric only, z −0.05 to 1.52.) |" % (f1(W), f1(H), f1(T), f1(T), f1(T)))
    a("| Tallest part | **%s mm EST above the top face**: %s (%s). |" % (
        f1(tall[0]["height"]), " and ".join(p["ref"] for p in tall if p["height"] == tall[0]["height"]),
        tall[0]["height_src"]))
    a("| Nucleo | Underside %s mm EST above the top face, its top %s mm EST, RJ45 top **%s mm EST**. |" % (f1(S), f1(S + PCB), f1(S + PCB + RJ)))
    a("| Below the board | No parts on the bottom side. Through-hole pin tails: %s mm below the bottom face in KiCad's models (%s). |" % (f1(-lo[0]) if lo[0] is not None else "?", lo[1]))
    a("| Checked | `check_step.py` reads the STEP back: the board is 0–%s × 0–%s; every box lands within 0.01 mm of its footprint; every real-model height matches the placement report. |" % (f1(W), f1(H)))
    a("")
    a("## Keep-out heights")
    a("")
    a("Heights are above the main board's **top face** (STEP z = height + %s)." % f1(T))
    a("")
    a("| Zone | Keep clear to | From |")
    a("|---|---|---|")
    top1 = [p for p in tall if p["height"] == tall[0]["height"]]
    rest = [p for p in tall if p["height"] < tall[0]["height"] and not p["zio"]]
    a("| Whole board, above | **%s mm%s**%s | %s |" % (
        f1(tall[0]["height"]), " EST" if tall[0]["height_src"].startswith("EST") else "",
        ", plus room to pull the fuses upward" if "Fuseholder" in tall[0]["fp"] else "",
        ", ".join("%s (board x %s–%s, y %s–%s)" % (p["ref"], f1(min(q[0] for q in p["courtyard"])),
                                                   f1(max(q[0] for q in p["courtyard"])),
                                                   f1(min(q[1] for q in p["courtyard"])),
                                                   f1(max(q[1] for q in p["courtyard"]))) for p in top1)))
    a("| Nucleo area (board x %s–%s, y %s–%s), above | **%s mm EST** | The Nucleo's RJ45 (%s mm EST above the Nucleo) |"
      % (f1(nucl[0]), f1(nucl[2]), f1(nucl[1]), f1(nucl[3]), f1(S + PCB + RJ), f1(RJ)))
    a("| Rest of the board, above | %s mm%s | %s |" % (
        f1(rest[0]["height"]), " EST" if rest[0]["height_src"].startswith("EST") else "",
        "; ".join("%s %s%s" % (p["ref"], f1(p["height"]), " EST" if p["height_src"].startswith("EST") else "")
                  for p in rest[:5])))
    a("| Below the bottom face | **3 mm EST** | THT pin tails (1.5 mm in KiCad's models; real tails depend on trimming), plus screw heads at the holes |")
    a("| Under the Nucleo, between the boards | Parts on our board ≤ 1.25 mm; MH5's M3 screw head (3 mm EST) under the Nucleo's top-right corner. Assumes the Nucleo's morpho headers CN11/CN12 are not fitted (it ships without; never fit them) | Placement rule |")
    a("")
    a("Cables need room past the board edges too: see the arrows on the 1:1 print.")
    a("")
    a("## The Nucleo stack (all EST until the Owner measures the real Nucleo)")
    a("")
    a("| Item | From | To | Note |")
    a("|---|---|---|---|")
    a("| Zio sockets J1502–J1505 | 0 | 8.5 | Real model (KiCad PinSocket, 8.5 mm body) |")
    a("| Nucleo PCB box, 70 × 133.34 × %s | %s | %s | Underside on the socket tops (EST) |" % (f1(PCB), f1(S), f1(S + PCB)))
    a("| ST-LINK USB box | %s | %s | %s mm EST; cable leaves toward the board's bottom edge |" % (f1(S + PCB), f1(S + PCB + USB), f1(USB)))
    a("| RJ45 box | %s | %s | %s mm EST; cable leaves toward the board's top edge |" % (f1(S + PCB), f1(S + PCB + RJ), f1(RJ)))
    a("| Top keep-out envelope (orange box, STEP only) | %s | %s | Over the whole Nucleo outline; hide it to see the Nucleo |" % (f1(S + PCB), f1(S + PCB + RJ)))
    a("")
    a("Heights above our board's top face. Not modeled: the Nucleo's other parts, its male Zio pins, and the "
      "M2.5 spacers and screws at the five standoff holes (4.0 mm round spacers, ASSUMED). The Nucleo is in the "
      "frame of KiCad's ST_Morpho footprint, H1503, with the ST-LINK end toward our bottom edge.")
    a("")
    a("## Holes (board mm, origin at the lower-left corner)")
    a("")
    a("| Hole | x | y | Drill | For | KiCad (x, y) |")
    a("|---|---|---|---|---|---|")
    n = 0
    for h in sorted(mech["holes"], key=lambda h: (h["ref"] == "H1503", h["ref"], h["x"])):
        if h["ref"] == "H1503":
            n += 1
            name = "Nucleo standoff %d" % n
            use = "M2.5 spacer under the Nucleo (NPTH)"
        else:
            name = h["ref"]
            use = "M3 main-board mounting (%s)" % ("plated" if h["plated"] else "NPTH")
        a("| %s | %.2f | %.2f | %.1f | %s | (%.2f, %.2f) |" % (name, h["x"], h["y"], h["drill"], use, h["kicad"][0], h["kicad"][1]))
    a("")
    a("## Which parts are boxes")
    a("")
    a("%d parts have no 3D model in this KiCad install (the library lists one, but the file isn't shipped) or none "
      "at all (project footprints). Each is a box: its courtyard's extent (so ~0.25–0.5 mm bigger than the body each "
      "side), from the board up to the height below. Boxes are named `Box_<ref>_h<height>mm` in the STEP." % len(part_boxes))
    a("")
    a("| Ref | Footprint | Box (board x × y) | Height | Height from |")
    a("|---|---|---|---|---|")
    for b in sorted(part_boxes, key=lambda b: (-b["height"], b["ref"])):
        e = b["expect"]
        a("| %s%s | %s | %s × %s | %s | %s |" % (b["ref"], " (DNP)" if b.get("dnp") else "", b["footprint"],
                                              f1(e[3] - e[0]), f1(e[4] - e[1]), f1(b["height"]), b["height_source"]))
    a("")
    a("The Nucleo boxes: %s." % ", ".join("`%s`" % b["name"] for b in nuc_boxes))
    a("")
    a("## Real models: connectors and tall parts")
    a("")
    a("Extents as read back from the STEP (board mm). Heights are KiCad's model figures, not the makers'.")
    a("")
    a("| Ref | x | y | Height |")
    a("|---|---|---|---|")
    for r in sorted((k for k in ext if not k.startswith("_")), key=lambda k: -(ext[k][5])):
        e = ext[r]
        a("| %s | %.2f–%.2f | %.2f–%.2f | %s |" % (r, e[0], e[3], e[1], e[4], f1(e[5] - T)))
    a("")
    a("All %d other real-model parts (small parts) are in the STEP too; `MainBoardV1-STEP-parts.csv` lists every "
      "footprint with its model or box. %d footprints have no body at all: the six M3 holes, four fiducials and two "
      "test pads." % (n_real - len([k for k in ext if not k.startswith("_")]), n_none))
    a("")
    a("## Not in the STEP")
    a("")
    a("- Mating plugs and cables. Their directions are on the 1:1 print.")
    a("- Screws, nuts, spacers and standoffs.")
    a("- The Nucleo's real shape (boxes only).")
    a("- F901's mini-blade fuse, if KiCad's holder model leaves it out (ASSUMED; the holder is %s mm)." % f1(
        next((p["height"] for p in mech["parts"] if p["ref"] == "F901"), 0)))
    a("- DNP parts **are** in: J703 and J1902 (boxes or models), so the space they'd take shows.")
    a("")
    a("## ASSUMED and EST")
    a("")
    a("- Every height marked EST in the tables: no 3D model in this KiCad install, so a typical catalog figure "
      "(from the placement report, `check_placement.py` HEIGHT_EST).")
    a("- The Nucleo stack: %s mm to its underside (the socket body), PCB %s mm, RJ45 %s mm and ST-LINK USB %s mm "
      "above its top." % (f1(S), f1(PCB), f1(RJ), f1(USB)))
    a("- Nucleo outline 70 × 133.34 mm (ST UM2408); KiCad's F.Fab outline is 133.4, centered on the same middle.")
    a("- Pin tails below the board come from KiCad's models; real ones depend on how the leads are trimmed.")
    open(out, "w").write("\n".join(L) + "\n")
    print("write_step_notes: %s" % out)


if __name__ == "__main__":
    main()
