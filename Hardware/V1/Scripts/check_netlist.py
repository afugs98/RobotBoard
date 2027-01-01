#!/usr/bin/env python3
"""Compare a KiCad netlist export (kicadsexpr) against design.py, pin by pin.

Usage: python3 Scripts/check_netlist.py <netlist.net>
Exit 0 when every pin in design.py is on the net the design says (or unconnected for NC), and (Draft7) the
structural checks pass: drive-port pinout vs the spec table, DRV_SLEEP_EN pull-downs and gating, the NRST stretcher,
the short-trip latch, H7 NRST open-drain, the mode links, and the analog-input clamps.
"""
import os
import re
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import parse, find, findall  # noqa: E402
import design  # noqa: E402

root = parse(open(sys.argv[1]).read())[0]
got = {}      # (ref, pin) -> net name
for net in findall(find(root, "nets"), "net"):
    name = find(net, "name")[1].lstrip("/")
    name = name.split("/")[-1]
    for node in findall(net, "node"):
        got[(find(node, "ref")[1], find(node, "pin")[1])] = name
bad = 0
nets_design = {}
for p in design.PARTS:
    for pin, net in p["pins"].items():
        pins = [pin]
        if pin.startswith("["):  # stacked pin notation, e.g. [1,15,38,39]
            pins = pin.strip("[]").split(",")
        for pn in pins:
            g = got.get((p["ref"], pn), got.get((p["ref"], pin)))
            if net == "NC":
                if g and not g.startswith("unconnected-") and not g.startswith("Net-("):
                    print("NC pin on a net: %s.%s -> %s" % (p["ref"], pn, g)); bad += 1
                continue
            nets_design.setdefault(net, set()).add((p["ref"], pn))
            if g != net:
                print("MISMATCH %s.%s: design %s, netlist %s" % (p["ref"], pn, net, g)); bad += 1
print("pin-by-pin: checked %d parts, %d nets: %d problems" % (len(design.PARTS), len(nets_design), bad))
# Checker fix 12 (2026-12-31): every part's VALUE and FOOTPRINT in the netlist must be design.py's
# (build_schematic.py appends " (DNP)" to a DNP part's value), so a part swapped on the schematic (a PTC for a 0R, a
# zener for a 1N4148W) is caught.
# Checker re-check fix 6 (2026-12-31): every part's DNP state must be design.py's too, both ways (a fitted part shown
# DNP, a DNP part shown fitted), read from the netlist's dnp flag AND the value's " (DNP)" suffix, each on its own.
vf_bad = 0
for c_ in findall(find(root, "components"), "comp"):
    ref_ = find(c_, "ref")[1]
    p_ = next((q for q in design.PARTS if q["ref"] == ref_), None)
    if p_ is None:
        print("PART %s is in the netlist but not in design.py" % ref_); vf_bad += 1
        continue
    v_ = find(c_, "value")[1]
    sfx_ = v_.endswith(" (DNP)")
    flag_ = any(find(pr_, "name")[1] == "dnp" for pr_ in findall(c_, "property"))
    want_ = "DNP" if p_["dnp"] else "fitted"
    if flag_ != p_["dnp"]:
        print("DNP %s: design %s, netlist %s (dnp flag)" % (ref_, want_, "DNP" if flag_ else "fitted")); vf_bad += 1
    if sfx_ != p_["dnp"]:
        print("DNP %s: design %s, netlist value %s" % (ref_, want_, "ends ' (DNP)'" if sfx_ else "has no ' (DNP)'"))
        vf_bad += 1
    v_ = v_[:-len(" (DNP)")] if sfx_ else v_
    fp_ = find(c_, "footprint")[1] if find(c_, "footprint") else ""
    if v_ != p_["value"]:
        print("VALUE %s: design %r, netlist %r" % (ref_, p_["value"], v_)); vf_bad += 1
    if fp_ != p_["fp"]:
        print("FOOTPRINT %s: design %s, netlist %s" % (ref_, p_["fp"], fp_)); vf_bad += 1
print("values, footprints and DNP state: checked %d parts against design.py: %d problems"
      % (len(findall(find(root, "components"), "comp")), vf_bad))
bad += vf_bad

# ---------------------------------------------------------------- Draft7 structural checks (on the NETLIST's nets)
N_PHYS = len(design.PARTS)
# MainBoardNucleo fix pass: each 3-pad mode link (design.LINK3S) is split into its two logical halves for the
# structural rules (refs <ref>/A and <ref>/B, DNP unless fitted, nets read from the netlist's pads 1-2 and 3-2)
design.PARTS = design.structural_parts()
LINK3_REFS = {L_["ref"] for L_ in design.LINK3S}
for p in design.PARTS:
    if "phys" in p:
        got[(p["ref"], "1")] = got.get(p["phys"])
        got[(p["ref"], "2")] = got.get((p["phys"][0], "2"))
BYROLE = {p["role"]: p for p in design.PARTS if p["role"]}
BYREF = {p["ref"]: p for p in design.PARTS}
# ChargerFallback (Owner via Wags, 2026-12-30): a NORMALLY BRIDGED solder jumper is copper: the netlist shows it as a
# part between two nets, but as fabricated those nets are one. Read from the NETLIST (footprint name and dnp flag), so
# a jumper swapped for an open one, or a DNP part fitted, is seen. The structural rules below run on the AS-BUILT view
# (bridged pads merged); got_raw keeps the schematic's nets for the jumper and fallback rules.
NET_FP, NET_DNP = {}, set()
for c_ in findall(find(root, "components"), "comp"):
    ref_ = find(c_, "ref")[1]
    NET_FP[ref_] = find(c_, "footprint")[1] if find(c_, "footprint") else ""
    for pr_ in findall(c_, "property"):
        if find(pr_, "name")[1] == "dnp":
            NET_DNP.add(ref_)


def bridged_pads(fp):
    """Pad pairs a solder-jumper footprint ties together as fabricated (KiCad's net_tie_pad_groups)."""
    name_ = fp.split(":")[-1]
    if not name_.startswith("SolderJumper-") or "_Bridged" not in name_:
        return []
    if "Bridged123" in name_ or "Bridged2Bar123" in name_:
        return [("1", "2"), ("2", "3")]
    return [("1", "2")]                       # SolderJumper-2 ..._Bridged_ and SolderJumper-3 ..._Bridged12


def merged(gmap, ties, keep=()):
    """gmap with the nets joined by ties [(ref, pa, pb)] renamed to one name per group: a rail if one is in it, else
    a name from keep, else the net on the tie's first pad."""
    parent = {}

    def root_(n):
        while parent.get(n, n) != n:
            n = parent[n]
        return n
    for ref_, pa, pb in ties:
        na, nb = gmap.get((ref_, pa)), gmap.get((ref_, pb))
        if na and nb and root_(na) != root_(nb):
            parent[root_(nb)] = root_(na)
    groups = {}
    for n in set(gmap.values()):
        groups.setdefault(root_(n), set()).add(n)
    name_ = {}
    for r_, g_ in groups.items():
        pick = ([x for x in ("GND", "3V3") if x in g_] + [x for x in keep if x in g_] + [r_])[0]
        for n in g_:
            name_[n] = pick
    return {k: name_.get(v, v) for k, v in gmap.items()}


got_raw = dict(got)
BRIDGES = [(r_, a_, b_) for r_, fp_ in NET_FP.items() for a_, b_ in bridged_pads(fp_)]
got = merged(got_raw, BRIDGES)
members = {}
for (ref, pn), name in got.items():
    if ref in LINK3_REFS:
        continue   # the physical 3-pad part: its halves stand in for it
    members.setdefault(name, set()).add((ref, pn))
nstruct = 0


def check(ok, msg):
    global bad, nstruct
    nstruct += 1
    if not ok:
        print("STRUCTURE: " + msg)
        bad += 1


def jpin(k):
    """MainBoardNucleo: the net on the Zio contact that carries J1501's old logical pin k."""
    role_, pn_ = design.MODULE_TO_ZIO[k]
    return pin_net(role_, pn_)


def pin_net(role, pn):
    p = BYROLE.get(role)
    return got.get((p["ref"], pn)) if p else None


def two_terminal(lib, a, b, fitted_only=True):
    """Parts of this lib whose two pins sit on nets a and b (netlist)."""
    out = []
    for p in design.PARTS:
        if p["lib"] != lib or (fitted_only and p["dnp"]):
            continue
        n = {got.get((p["ref"], "1")), got.get((p["ref"], "2"))}
        if n == {a, b}:
            out.append(p["ref"])
    return out


def res(a, b):
    return two_terminal("Device:R", a, b)


def gate(role):
    """(input nets, output net) of a single gate, whatever part it is built from (Draft11 line merges: an AND2 may
    be a 1G11 with its third input tied to VCC, an OR2 a 1G0832 with B tied to VCC, a buffer half a 2G17)."""
    p = BYROLE[role]
    lib = p["lib"].split(":")[1]
    n = lambda k: got.get((p["ref"], k))
    vcc = n("5") if lib != "74LVC2G08" else n("8")
    if lib in ("74LVC1G08", "74LVC1G32", "74LVC1G00"):
        return {n("1"), n("2")}, n("4")
    if lib == "74LVC1G11":
        ins = [n("1"), n("3"), n("6")]
        if ins.count(vcc) == 1:
            ins.remove(vcc)
        return set(ins), n("4")
    if lib == "74LVC1G0832":
        if n("3") == vcc:                      # B high: Y = A OR C
            return {n("1"), n("6")}, n("4")
        return {n("1"), n("3"), n("6")}, n("4")
    if lib in ("74LVC1G17", "74LVC1G14"):
        return {n("2")}, n("4")
    if lib in ("74LVC2G17", "74LVC2G14"):
        return {n("1")}, n("6")
    return set(), None


def kind(role):
    lib = BYROLE[role]["lib"].split(":")[1]
    if lib == "74LVC1G0832" and got.get((BYROLE[role]["ref"], "3")) == got.get((BYROLE[role]["ref"], "5")):
        return "OR"
    return {"74LVC1G08": "AND", "74LVC1G11": "AND", "74LVC1G32": "OR", "74LVC2G17": "BUF", "74LVC1G17": "BUF"}.get(lib)


# 1. drive-port pinout: an independent copy of the spec's table (DesignSpec-V1-Draft.md, Draft 7)
SPEC_PORT = ["PWM_L", "GND", "PWM_R", "GND", "DIR_L", "DIR_R", "DRV_SLEEP_EN", "GND", "VREF_L", "VREF_R", "GND",
             "ISENSE_L", "ISENSE_R", "GND", "TEMP", "REGEN_I", "GND", "NFAULT_N", "SHORT_N", "REGEN_N", "GND",
             "AT_LIM_N", "BOARD_PRESENT_N", "REF_SENSE"]  # pin 24 REF_SENSE: lead + Firmware, 2026-12-23;
#                                                     pin 22 AT_LIMIT_N (power board) / MDDS_TX (MDDS30 mode only), Draft11
check([design.DRIVE_PORT[i + 1] for i in range(24)] == SPEC_PORT, "design.DRIVE_PORT differs from the spec's table")
for X, port in (("F", "PF"), ("R", "PR")):
    j = BYROLE["J_PORT_" + X]
    check(j["fp"].endswith("43045-2400_2x12_P3.00mm_Horizontal"), "J_PORT_%s footprint is not the Micro-Fit 2x12" % X)
    for i, name in enumerate(SPEC_PORT):
        want = "GND" if name == "GND" else port + "_" + name
        check(got.get((j["ref"], str(i + 1))) == want,
              "J_PORT_%s pin %d: want %s, got %s" % (X, i + 1, want, got.get((j["ref"], str(i + 1)))))
    # 2. DRV_SLEEP_EN pull-down at the port, and every output through a series R from a gate
    check(res(port + "_DRV_SLEEP_EN", "GND"), "%s_DRV_SLEEP_EN has no pull-down" % port)
    for n in ("PWM_L", "PWM_R", "DIR_L", "DIR_R", "DRV_SLEEP_EN"):
        src = [r for r in (two_terminal("Device:R", port + "_" + n, x) for x in members) if r]
        check(any(BYREF[r[0]]["value"].startswith("100R") for r in src), "%s_%s has no 100R series R" % (port, n))
    # lead's point 2: outputs low with the bus off / chain off
    check(pin_net("U_PWM_" + X, "2") == "DRV_RUN" and pin_net("U_PWM_" + X, "6") == "DRV_RUN",
          "U_PWM_%s not gated by DRV_RUN" % X)
    check(pin_net("U_DIR_" + X, "2") == "BUS_GOOD_FAST" and pin_net("U_DIR_" + X, "6") == "BUS_GOOD_FAST",
          "U_DIR_%s not gated by BUS_GOOD_FAST" % X)
    check(gate("U_DSE_" + X) == ({"DSE_INT", "BUS_GOOD_FAST"}, port + "_DSE_G") and kind("U_DSE_" + X) == "AND",
          "U_DSE_%s not DSE_INT AND BUS_GOOD_FAST" % X)
    for side in ("L", "R"):
        q = "Q_VREF_%s%s" % (X, side)
        check(pin_net(q, "1") == "BUS_LOW" and pin_net(q, "3") == "%s_VREF_%s" % (port, side)
              and pin_net(q, "2") == "GND", "%s does not clamp %s_VREF_%s on BUS_LOW" % (q, port, side))
    for n in ("NFAULT_N", "SHORT_N", "REGEN_N", "BOARD_PRESENT_N"):
        check(res(port + "_" + n, "3V3_PERIPH") and not res(port + "_" + n, "3V3"),
              "%s_%s must pull up to 3V3_PERIPH only" % (port, n))
    # H7Main (MDDS30 RX safe state, 2026-12-25): pin 22 pulls up to 3V3_MOTOR, so the MDDS30's RX idles high
    # whenever the motor bus is up, whatever PERIPH does
    check(res(port + "_AT_LIM_N", "3V3_MOTOR") and not res(port + "_AT_LIM_N", "3V3_PERIPH")
          and not res(port + "_AT_LIM_N", "3V3"), "%s_AT_LIM_N must pull up to 3V3_MOTOR only" % port)
    for g in ("U_PWM_", "U_DIR_"):
        check(pin_net(g + X, "8") == "3V3_PERIPH", g + X + " not on 3V3_PERIPH")
check(res("DSE_INT", "GND"), "DSE_INT has no pull-down")
check(res("DRIVE_EN", "GND"), "DRIVE_EN has no pull-down")
check(res("BUS_LOW", "GND"), "BUS_LOW has no pull-down")
check(pin_net("U_DSE", "6") == "SHORT_OK" and pin_net("U_DSE", "3") == "BUS_GOOD_FAST" and pin_net("U_DSE", "1") == "EN_A",
      "U_DSE is not EN_A AND BUS_GOOD_FAST AND SHORT_OK")
check({pin_net("U_EN_A", k) for k in ("1", "3", "6")} == {"DRV_HELD", "DRIVE_EN", "ONB_OK"},
      "U_EN_A is not DRV_HELD AND DRIVE_EN AND ONB_OK")
check({pin_net("U_HOLD_AND", k) for k in ("1", "3", "6")} == {"K_BUF", "MB_SEL", "ESTOP_OK"},
      "U_HOLD_AND is not K_BUF AND MB_SEL AND ESTOP_OK")
check(gate("U_RUN") == ({"K_BUF", "BUS_GOOD_FAST"}, "DRV_RUN") and kind("U_RUN") == "AND", "U_RUN is not K_BUF AND BUS_GOOD_FAST")

# 3. NRST stretcher: STR_IN on the '123's ~A, Q_STR in series in K1's coil path, fail-safe gate pull-down
check(pin_net("U_STR", "1") == "STR_IN", "U_STR pin 1 (~A) is not STR_IN")
check(pin_net("U_STR", "2") == "3V3" and pin_net("U_STR", "3") == "3V3", "U_STR B / ~CLR not tied high")
# H7Main: the fitted pull-up is the build mode's: 3V3 (mode A, LNK_STRPU_A) or MOD_3V3 (mode B, LNK_STRPU_B), never both
check(bool(res("STR_IN", "3V3" if design.BUILD_MODE == "A" else "MOD_3V3"))
      and not res("STR_IN", "MOD_3V3" if design.BUILD_MODE == "A" else "3V3"),
      "STR_IN has no pull-up to its build mode's rail (or has both)")
check(pin_net("U_STR_INV", "2") == "STR_Q" and pin_net("U_STR_INV", "4") == "STR_OK", "U_STR_INV wrong")
check(pin_net("Q_WDT", "3") == "K1_COIL_LO" and pin_net("Q_WDT", "2") == "K1_Q2", "Q_WDT moved")
check(pin_net("Q_STR", "1") == "STR_OK" and pin_net("Q_STR", "3") == "K1_Q2" and pin_net("Q_STR", "2") == "K1_Q3",
      "Q_STR is not in series K1_Q2 -> K1_Q3 with gate STR_OK")
# ChargerSoftware (Owner, 2026-12-30) + ChargerFallback: AS BUILT the chain is K1_COIL_LO -> Q_WDT -> Q_STR ->
# [JP_CHG_Q bridged; Q_CHG DNP] -> Q_K1_ALLOW -> GND, so K1_Q4 is merged into K1_Q3 in this view
check(BYROLE["Q_CHG"]["ref"] in NET_DNP and BYROLE["R_CHG_PD"]["ref"] in NET_DNP and "K1_Q4" not in members,
      "Q_CHG / K1_Q4 are back in K1's coil chain as built (Q704 and R708 must be DNP with JP_CHG_Q bridged: the "
      "charger lockout is firmware-only, Owner 2026-12-30)")
# H7Main (Firmware): Q_K1_ALLOW at the bottom of the coil chain, gate from J1501 pin 39 through 330R, pulled to DROP
check(pin_net("Q_K1_ALLOW", "3") == "K1_Q3" and pin_net("Q_K1_ALLOW", "2") == "GND" and pin_net("Q_K1_ALLOW", "1") == "K1_ALLOW",
      "Q_K1_ALLOW is not K1_Q3 -> GND with gate K1_ALLOW")
# MainBoardNucleo (Firmware): the gate is a 3-pad either/or: LNK_KALLOW_B (the M4's PE0 via 330R) or LNK_KALLOW_A (a
# fixed allow level, mode A only); with neither fitted the pull-down holds 'drop'
check(BYROLE["LNK_KALLOW_A"]["dnp"] == (design.BUILD_MODE != "A") and BYROLE["LNK_KALLOW_B"]["dnp"] == (design.BUILD_MODE != "B")
      and {got.get((BYROLE["LNK_KALLOW_A"]["ref"], k)) for k in "12"} == {"3V3", "K1_ALLOW"}
      and {got.get((BYROLE["LNK_KALLOW_B"]["ref"], k)) for k in "12"} == {"K1A_H7", "K1_ALLOW"},
      "K1_ALLOW links: A (3V3 -> gate) fitted only in mode A, B (K1A_H7 -> gate) only in mode B")
check(bool(res("K1_ALLOW", "GND")) and pin_net("R_MOD_K1_ALLOW", "1") == "M_K1_ALLOW"
      and pin_net("R_MOD_K1_ALLOW", "2") == "K1A_H7" and jpin(39) == "M_K1_ALLOW",
      "K1_ALLOW: J1501 39 -> 330R -> K1_ALLOW with a pull-down")
check({(r, pn) for r, pn in members.get("K1_ALLOW", ())} == {(BYROLE["R_K1_ALLOW_PD"]["ref"], "1"),
      (BYROLE["Q_K1_ALLOW"]["ref"], "1")} | {(BYROLE[x]["ref"], pn_) for x in ("LNK_KALLOW_A", "LNK_KALLOW_B")
                                             for pn_ in "12" if got.get((BYROLE[x]["ref"], pn_)) == "K1_ALLOW"},
      "K1_ALLOW has another member (nothing may pull it toward 'allow' but the M4 or the mode-A link)")
check({r for r, _ in members.get("K1_Q2", ())} == {BYROLE["Q_WDT"]["ref"], BYROLE["Q_STR"]["ref"]},
      "K1_Q2 has extra members")
check({r for r, _ in members.get("K1_Q3", ()) if r not in NET_DNP}
      == {BYROLE["Q_STR"]["ref"], BYROLE["Q_K1_ALLOW"]["ref"], BYROLE["JP_CHG_Q"]["ref"]},
      "K1_Q3 has extra members (nothing may bypass Q_K1_ALLOW)")
check(bool(res("STR_OK", "GND")), "STR_OK has no pull-down (Q_STR must fail off)")
lnk = BYROLE["LNK_STR_B"]
check(lnk["dnp"] == (design.BUILD_MODE != "B") and {got.get((lnk["ref"], "1")), got.get((lnk["ref"], "2"))} == {"H7_NRST", "STR_IN"},
      "LNK_STR_B must sit between H7_NRST and STR_IN, fitted only in a mode-B build")

# 4. short-trip latch: S-R from the AUP1G74 (7 ~PRE, 6 ~CLR, 5 Q, 3 ~Q; CLK and D low)
for pn, want in (("7", "TRIP_PRE_N"), ("6", "TRIP_CLR_N"), ("5", "SHORT_TRIP"), ("3", "SHORT_OK"),
                 ("1", "GND"), ("2", "GND"), ("8", "3V3_PERIPH")):
    check(pin_net("U_TRIP", pn) == want, "U_TRIP pin %s: want %s, got %s" % (pn, want, pin_net("U_TRIP", pn)))
check({pin_net("U_SET", k) for k in ("1", "3", "6")} == {"SHF_S", "SHR_S", "NF_OK"}, "U_SET inputs wrong")
check(pin_net("U_SET", "4") == "TRIP_SET_N", "U_SET output wrong")
check(pin_net("U_NF", "6") == "DSE_DLY_N" and {pin_net("U_NF", "1"), pin_net("U_NF", "3")} == {"NFF_S", "NFR_S"},
      "U_NF: NFAULT AND-pair or blanking OR input wrong")
check(gate("U_CLR") == ({"K_BUF", "DRV_HELD"}, "CLR_OR") and kind("U_CLR") == "OR"
      and gate("U_CLR_AND") == ({"CLR_OR", "MB_GT5"}, "TRIP_CLR_N") and kind("U_CLR_AND") == "AND",
      "TRIP_CLR_N is not (K_BUF OR DRV_HELD) AND MB_GT5 (U_CLR, U_CLR_AND)")
check(any(r == BYROLE["U_EXP2"]["ref"] for r, _ in members.get("SHORT_TRIP", ())), "SHORT_TRIP not reported")
check(any(r == BYROLE["U_EXP2"]["ref"] for r, _ in members.get("BUS_GOOD_FAST", ())), "LOW_BUS not reported")

# 5. H7 NRST is open-drain: only Q_NRST's drain, resistors, the DNP stretcher link and the socket on it
q = BYROLE["Q_NRST"]
check(got.get((q["ref"], "2")) == "GND", "Q_NRST source not GND")
for net in ("H7_NRST", "M_NRST"):
    for ref, pn in members.get(net, ()):
        p = BYREF[ref]
        ok = (p["lib"] == "Device:R" or (ref == q["ref"] and pn == "3") or p["role"] == "J_CN8")
        check(ok, "%s: %s.%s (%s) could drive NRST high" % (net, ref, pn, p["lib"]))
check(any(r == q["ref"] and pn == "3" for r, pn in members.get("H7_NRST", ())), "Q_NRST drain not on H7_NRST")

# 6. mode links: the build mode's links fitted, the other mode's DNP (H7Main: mode B fitted); an A/B pair shares one node
links = {}
for p in design.PARTS:
    if p["role"].startswith("LNK_") or p["role"] in ("R_HB_A", "R_HB_B"):
        name, mode = p["role"].rsplit("_", 1)
        links.setdefault(name, {})[mode] = p
for name, d in sorted(links.items()):
    for m in ("A", "B"):
        if m in d:
            want_fit = (m == design.BUILD_MODE)
            check(d[m]["dnp"] != want_fit, "%s_%s must be %s (mode %s build)" % (
                name, m, "fitted" if want_fit else "DNP", design.BUILD_MODE))
    if "A" in d and "B" in d:
        na = {got.get((d["A"]["ref"], "1")), got.get((d["A"]["ref"], "2"))}
        nb = {got.get((d["B"]["ref"], "1")), got.get((d["B"]["ref"], "2"))}
        check(len(na & nb) == 1, name + ": A and B links share no node")

# 7. analog inputs survive ~4.8 V and can't back-feed 3V3: each ADC node is a divider (bottom R to GND, top R no
#    smaller than the bottom), and no diode or other part ties it to a rail
for node in ("ISF_L_A", "ISF_R_A", "ISR_L_A", "ISR_R_A", "TEMP_F_A", "TEMP_R_A", "REGEN_F_A", "REGEN_R_A",
             "REFS_F_A", "REFS_R_A"):
    check(bool(res(node, "GND")), node + " has no divider bottom")
    for ref, pn in members.get(node, ()):
        p = BYREF[ref]
        check(p["lib"] in ("Device:R", "Device:C", "Analog_ADC:ADS7828"),
              "%s: %s (%s) on an ADC node (clamp into a rail?)" % (node, ref, p["lib"]))
# 8. REGEN_I and REF_SENSE side by side on U_ADC2, pair matched per port (read single-ended and subtracted; Draft9)
for port, a, b in (("PF", "1", "2"), ("PR", "3", "4")):
    check(pin_net("U_ADC2", a) == "REGEN_%s_A" % port[1] and pin_net("U_ADC2", b) == "REFS_%s_A" % port[1],
          "U_ADC2 matched pair CH%d/CH%d is not REGEN_I / REF_SENSE %s" % (int(a) - 1, int(b) - 1, port))
# ---------------------------------------------------------------- Draft8
# S1: the latch powers up tripped: ~PRE = TRIP_SET_N AND POR_OK, POR_OK a Schmitt on an RC from 3V3_PERIPH
check(gate("U_PRE_AND") == ({"TRIP_SET_N", "POR_OK"}, "TRIP_PRE_N") and kind("U_PRE_AND") == "AND",
      "U_PRE_AND is not TRIP_SET_N AND POR_OK -> ~PRE")
# Draft9 (D8-S1): POR_OK from a TPS3808G30 supervisor watching 3V3_PERIPH (SENSE and VDD), open drain + pull-up
check(BYROLE["U_POR"]["value"] == "TPS3808G30DBVR" and pin_net("U_POR", "1") == "POR_OK"
      and pin_net("U_POR", "5") == "3V3_PERIPH" and pin_net("U_POR", "6") == "3V3_PERIPH"
      and pin_net("U_POR", "3") == "3V3_PERIPH", "U_POR is not a supervisor on 3V3_PERIPH driving POR_OK")
print("  (U_POR pin 4 CT is on net %r: open = 20 ms)" % pin_net("U_POR", "4"))
check(bool(res("3V3_PERIPH", "POR_OK")), "POR_OK has no pull-up to 3V3_PERIPH")
check({r for r, _ in members.get("POR_OK", ())} == {BYROLE[x]["ref"] for x in ("U_POR", "U_PRE_AND", "R_POR_PU")},
      "POR_OK has other members (it must be only the supervisor, its pull-up and U_PRE_AND)")
# lead change: brakes need SW_24V-on AND SHORT_OK AND BUS_GOOD_FAST; the bypass is inside the AND
# Draft9: BRAKE_GATE = (BRAKE_RELEASE OR J905) AND SW24_BUF AND (SHORT_OK AND BUS_GOOD_BRK)
check(gate("U_BRK") == ({"BRAKE_RELEASE", "BRK_BYP"}, "BRK_REQ") and kind("U_BRK") == "OR",
      "U_BRK is not BRAKE_RELEASE OR bypass")
check({pin_net("U_BRK_OK", k) for k in ("1", "3", "6")} == {"BRK_REQ", "SW24_BUF", "BRK_SB"}
      and pin_net("U_BRK_OK", "4") == "BRAKE_GATE", "U_BRK_OK is not BRK_REQ AND SW24_BUF AND BRK_SB")
check(gate("U_BRK_SB") == ({"SHORT_OK", "BUS_GOOD_BRK"}, "BRK_SB") and kind("U_BRK_SB") == "AND",
      "U_BRK_SB is not SHORT_OK AND BUS_GOOD_BRK")
check(bool(res("SHORT_OK", "GND")), "SHORT_OK has no pull-down (brakes must stay engaged with PERIPH off)")
# B2: K1's self-hold branch goes through the hold resistor; Q_START feeds the coil directly
check(pin_net("K1", "8") == "K1_HOLD" and pin_net("K1", "4") == "STOP_RET", "K1 pole A not STOP_RET -> K1_HOLD")
check(BYROLE["R_K1_HOLD"]["value"].startswith("330R") and bool(res("K1_HOLD", "K1_COIL_HI")), "R_K1_HOLD missing")
check(pin_net("Q_START", "3") == "K1_COIL_HI" and pin_net("Q_START", "2") == "STOP_RET", "Q_START not STOP_RET -> coil")
check({r for r, _ in members.get("K1_HOLD", ())} == {BYROLE["K1"]["ref"], BYROLE["R_K1_HOLD"]["ref"]}, "K1_HOLD extra members")
# B1: I2C address map from the address pins. Mode A joins both segments, so check them as one bus.
def a(role, pn):
    return 1 if pin_net(role, pn) == "3V3" else 0 if pin_net(role, pn) == "GND" else None
addr = {
    "U_EXP": 0x20 + a("U_EXP", "1") + 2 * a("U_EXP", "2") + 4 * a("U_EXP", "3"),
    "U_EXP3": 0x20 + a("U_EXP3", "21") + 2 * a("U_EXP3", "2") + 4 * a("U_EXP3", "3"),   # Draft11: a TCA9535
    "U_EXP2": 0x20 + a("U_EXP2", "21") + 2 * a("U_EXP2", "2") + 4 * a("U_EXP2", "3"),
    "U_ADC1": 0x48 + a("U_ADC1", "12") + 2 * a("U_ADC1", "13"),
    "U_ADC2": 0x48 + a("U_ADC2", "12") + 2 * a("U_ADC2", "13"),
    "U_DAC": 0x4C + a("U_DAC", "9") + 2 * a("U_DAC", "10"),
    "OLED": 0x3C,
}
want_addr = {"U_EXP": 0x20, "U_EXP2": 0x21, "U_EXP3": 0x22, "U_ADC1": 0x4A, "U_ADC2": 0x4B, "U_DAC": 0x4C, "OLED": 0x3C}
check(addr == want_addr, "I2C addresses %s" % {k: hex(v) for k, v in addr.items()})
check(len(set(addr.values())) == len(addr), "I2C address clash")
check(0x48 not in addr.values(), "a device sits at 0x48, the DAC7574's broadcast address")
# S2: no pull-up from the DAC side of U_DAC_SW to 3V3_PERIPH
for n in ("DAC_SDA", "DAC_SCL"):
    check(not res(n, "3V3_PERIPH"), n + " has a pull-up to 3V3_PERIPH (feeds a dead module in mode B)")
# S3 and item 2: every line INTO the module leaves a buffer powered from MOD_3V3, then a series R
for mnet in ("M_SCK", "M_MOSI", "M_CS", "M_RB_L", "M_RB_R", "M_START", "M_CHG", "M_MODE",
             "M_WS1", "M_WS2", "M_WS3", "M_WS4", "M_ATL_F", "M_ATL_R", "M_PERIPH_OK", "M_KBUF"):
    rs = [r for r, _ in members.get(mnet, ()) if BYREF[r]["lib"] == "Device:R"]
    ok = False
    for r in rs:
        other = ({got.get((r, "1")), got.get((r, "2"))} - {mnet}).pop()
        for ref, pn in members.get(other, ()):
            p = BYREF[ref]
            outs_ = {"74xx:74LVC125": ("3", "6", "8", "11"), "74xGxx:74LVC1G125": ("4",)}.get(p["lib"], ())
            if pn in outs_ and got.get((ref, "14" if p["lib"] == "74xx:74LVC125" else "5")) == "MOD_3V3":
                ok = True   # MainBoardNucleo: a buffer OUTPUT on the line, the buffer powered from MOD_3V3
    check(ok, mnet + " is not driven by an Ioff buffer on MOD_3V3")
# S8: the mode-B stretcher pull-up is from MOD_3V3
lb = BYROLE["LNK_STRPU_B"]
check(lb["dnp"] == (design.BUILD_MODE != "B") and {got.get((lb["ref"], "1")), got.get((lb["ref"], "2"))} == {"MOD_3V3", "STR_IN"},
      "LNK_STRPU_B wrong")
# H7Main (mode B build): the M4 is the only fitted driver of the MDDS30 command buffers (J1501 13/14 -> U1202/U1203),
# the heartbeat and the safety bus; nothing ties the ESP32 segment to the safety bus
if design.BUILD_MODE == "B":
    check(bool(res("H7_PWM_L", "PWM_L")) and not res("ESP25", "PWM_L") and bool(res("M_PWM_L", "H7_PWM_L"))
          and pin_net("U_MDDS_F", "2") == "PWM_L", "front MDDS30 buffer is not fed from J1501 pin 13 through LNK_PWML_B")
    check(bool(res("H7_PWM_R", "PWM_R")) and not res("ESP33", "PWM_R") and bool(res("M_PWM_R", "H7_PWM_R"))
          and pin_net("U_MDDS_R", "2") == "PWM_R", "rear MDDS30 buffer is not fed from J1501 pin 14 through LNK_PWMR_B")
    check(jpin(13) == "M_PWM_L" and jpin(14) == "M_PWM_R", "J1501 13/14 moved")
    check(bool(res("H7_HB", "HEARTBEAT_SEL")) and not res("ESP4", "HEARTBEAT_SEL"), "heartbeat is not the M4's alone")
    check(not res("SDA", "SAFE_SDA") and not res("SCL", "SAFE_SCL") and bool(res("H7_SDA", "SAFE_SDA"))
          and bool(res("H7_SCL", "SAFE_SCL")), "safety bus is not the M4's alone")
    check(bool(res("SAFE_SDA", "MOD_3V3")) and bool(res("SAFE_SCL", "MOD_3V3")) and not res("SAFE_SDA", "3V3")
          and not res("SAFE_SCL", "3V3"), "safety-bus pull-ups must be to MOD_3V3 only in mode B")
# nit 3 / Draft11: MDDS_OE_N is pulled down only, open-drain, by two FETs in series: MDDS_EN (jumper MDDS30 AND no
# front board) and PR_BOARD_PRESENT_N (no rear board). Its only other members: the buffers' OE pins and the pull-up.
check(gate("U_MDDS_OE") == ({"MDD", "ONB_N", "PF_BOARD_PRESENT_N"}, "MDDS_EN") and kind("U_MDDS_OE") == "AND",
      "U_MDDS_OE is not MDD AND ONB_N AND PF_BOARD_PRESENT_N")
check(pin_net("Q_MDDS_OE1", "1") == "MDDS_EN" and pin_net("Q_MDDS_OE1", "3") == "MDDS_OE_N"
      and pin_net("Q_MDDS_OE1", "2") == "MDDS_OE_S" and pin_net("Q_MDDS_OE2", "1") == "PR_BOARD_PRESENT_N"
      and pin_net("Q_MDDS_OE2", "3") == "MDDS_OE_S" and pin_net("Q_MDDS_OE2", "2") == "GND",
      "MDDS_OE_N is not pulled low through Q_MDDS_OE1 (MDDS_EN) and Q_MDDS_OE2 (PR_BOARD_PRESENT_N) in series")
check({(r_, pn_) for r_, pn_ in members.get("MDDS_OE_N", ())} == {
          (BYROLE["U_MDDS_F"]["ref"], "1"), (BYROLE["U_MDDS_R"]["ref"], "1"), (BYROLE["Q_MDDS_OE1"]["ref"], "3"),
          (BYROLE["R_MDDS_OE_PU"]["ref"], "1")} and pin_net("R_MDDS_OE_PU", "2") == "3V3_MOTOR",
      "MDDS_OE_N has another driver, or its pull-up isn't to 3V3_MOTOR (buffers off at power-up)")
check(bool(res("MDDS_EN", "GND")), "MDDS_EN has no pull-down (buffers must stay off with PERIPH off)")
# Draft11: AT_LIMIT_N on pin 22: one pull-up (3V3_MOTOR since H7Main, was 3V3_PERIPH), no pull-up on the MDDS buffer
# side (no 3V3_MOTOR <-> 3V3_PERIPH path), 330R from the buffer, a series R to U504 P06/P07 and the module buffer, 100k pull-down there
for X, port, pin in (("F", "PF", "10"), ("R", "PR", "11")):
    net = port + "_AT_LIM_N"
    check({BYREF[r_]["value"] for r_, _ in members.get(net, ()) if BYREF[r_]["lib"] == "Device:R"} >= {"10k", "330R"}
          and res("MDDS_%s_BUF" % X, net) and BYREF[res("MDDS_%s_BUF" % X, net)[0]]["value"] == "330R",
          net + ": the MDDS buffer must reach pin 22 through 330R")
    rails_ = {"3V3_MOTOR", "3V3_PERIPH", "3V3"}
    check(not [r_ for r_, _ in members.get("MDDS_%s_BUF" % X, ()) if BYREF[r_]["lib"] == "Device:R"
               and {got.get((r_, "1")), got.get((r_, "2"))} & rails_],
          "MDDS_%s_BUF has a pull-up (back-feed path between rails through pin 22)" % X)
    check(bool(res(net, port + "_ATL")) and pin_net("U_EXP3", pin) == port + "_ATL" and bool(res(port + "_ATL", "GND")),
          "%s: series R to %s on U504 pin %s with a pull-down" % (net, port + "_ATL", pin))
# Draft11: the moved slow signals land on U504
for pn_, n_ in (("13", "TRK_PWR_EN"), ("14", "MODEM_PWRKEY"), ("15", "CHARGER_PRESENT")):
    check(pin_net("U_EXP3", pn_) == n_, "U504 pin %s is not %s" % (pn_, n_))
for n_ in ("TRK_PWR_EN", "MODEM_PWRKEY"):
    check(bool(res(n_, "GND")), n_ + " (an expander output) has no pull-down")
# lead (power board Draft4): REGEN_I and REF_SENSE get identical dividers and filter caps, pair by pair
def front_end(src, node):
    top = res(src, node)
    bot = res(node, "GND")
    cap = two_terminal("Device:C", node, "GND")
    others = sorted(r for r, _ in members.get(node, ()) if r not in top + bot + cap and BYREF[r]["role"] != "U_ADC2")
    sig = lambda refs: sorted((BYREF[r]["value"], BYREF[r]["fp"]) for r in refs)
    return sig(top), sig(bot), sig(cap), others
for port, a_, b_ in (("PF", "REGEN_F_A", "REFS_F_A"), ("PR", "REGEN_R_A", "REFS_R_A")):
    fa = front_end(port + "_REGEN_I", a_)
    fb = front_end(port + "_REF_SENSE", b_)
    check(fa == fb, "%s REGEN_I and REF_SENSE front ends differ: %s vs %s" % (port, fa, fb))
    check(len(fa[0]) == len(fa[1]) == len(fa[2]) == 1 and not fa[3], "%s REGEN_I front end is not one R / R / C" % port)
    check(all("0.1%" in v for v, _ in fa[0] + fa[1]), "%s REGEN_I/REF_SENSE dividers are not 0.1 %%" % port)
# ---------------------------------------------------------------- Draft9
# D8-S2: the brakes' BUS_GOOD is a ~30 ms RC copy through a Schmitt buffer; the drivers keep BUS_GOOD_FAST
check(gate("U_BG_SCH") == ({"BG_RC"}, "BUS_GOOD_BRK") and kind("U_BG_SCH") == "BUF",
      "U_BG_SCH is not a Schmitt buffer BG_RC -> BUS_GOOD_BRK")
check(BYROLE["R_BG_F"]["value"].startswith("27k") and BYROLE["C_BG_F"]["value"].startswith("1uF") and bool(res("BUS_GOOD_FAST", "BG_RC"))
      and bool(two_terminal("Device:C", "BG_RC", "GND")), "brake BUS_GOOD RC missing")
check(bool(res("BUS_GOOD_BRK", "GND")), "BUS_GOOD_BRK has no pull-down")
# Draft10 (checker nit 1): BG_RC has its own 1M to GND, so R_BG_F open fails with the brakes on
bgpd = [r_ for r_ in res("BG_RC", "GND")]
check(len(bgpd) == 1 and BYREF[bgpd[0]]["value"] == "1M" and BYREF[bgpd[0]]["role"] == "R_BG_PD",
      "BG_RC has no 1M pull-down (R924 open would freeze the brake filter)")
check(pin_net("U_EXP2", "14") == "BUS_GOOD_FAST", "TCA9535 P11 is not BUS_GOOD_FAST")
for r_, _ in members.get("BUS_GOOD_BRK", ()):
    check(r_ in {BYROLE[x]["ref"] for x in ("U_BG_SCH", "U_BRK_SB", "R_BGB_PD")}, "BUS_GOOD_BRK reaches %s" % r_)
# D8-S4 (LEAD CHANGE): the contactor closes only with the bus ready, then holds for the arm
check(pin_net("U_LOGIC", "7") == "CON_PRE", "U_LOGIC A output is not CON_PRE")
# Job 0d (CheckJob0b B.4, option a with option c): the third input is K1_ON, so coil-off clears CON_EN directly too
check(gate("U_CON_AND") == ({"CON_PRE", "RDY_OR", "K1_ON"}, "CON_EN") and kind("U_CON_AND") == "AND",
      "CON_EN is not CON_PRE AND RDY_OR AND K1_ON")
check(gate("U_CON_OR") == ({"BUS_RDY", "CON_EN"}, "RDY_OR") and kind("U_CON_OR") == "OR",
      "RDY_OR is not BUS_RDY OR CON_EN")
drv = [r_ for r_, pn in members.get("CON_EN", ()) if (r_, pn) in {(BYROLE["U_CON_AND"]["ref"], "4")}]
check(len(drv) == 1, "CON_EN driver")
# Job 0d (CheckJob0b MUST B1, option c): KB_N = NOT (K_BUF AND K1_ON). Q_KB_INV's source reaches GND only through
# Q_KB_ARM (gate K1_ON, 1M pull-down), so at every coil-off KB_N goes high and Q_TMR_RST / Q_PW_RST reset both timers,
# even with K_BUF stuck high. Pinned on the netlist's nets (gate, drain, source), independent of design.py's pin map.
fet_ = lambda role: tuple(pin_net(role, k) for k in ("1", "3", "2"))
check(fet_("Q_KB_INV") == ("K_BUF", "KB_N", "KB_S"), "Q_KB_INV: gate K_BUF, drain KB_N, source KB_S (to Q_KB_ARM)")
check(fet_("Q_KB_ARM") == ("K1_ON", "KB_S", "GND"), "Q_KB_ARM: gate K1_ON, drain KB_S, source GND")
check(members.get("KB_S", set()) == {(BYROLE["Q_KB_INV"]["ref"], "2"), (BYROLE["Q_KB_ARM"]["ref"], "3")},
      "KB_S must be only Q_KB_INV's source and Q_KB_ARM's drain (nothing bypasses the series FET)")
check(BYROLE["Q_KB_ARM"]["value"] == BYROLE["Q_KB_INV"]["value"] == design.LL_NFET,
      "Q_KB_ARM must be Q_KB_INV's logic-level 60 V SOT-23 line")
check([BYREF[r_]["value"] for r_ in res("K1_ON", "GND")] == ["1M"],
      "K1_ON needs exactly one 1M pull-down to GND (R_KB_ARM_PD: an open gate branch reads 'coil off')")
check([BYREF[r_]["value"] for r_ in res("3V3", "KB_N")] == ["100k"], "KB_N: one 100k pull-up to 3V3 (R_KB_PU)")
check(fet_("Q_TMR_RST") == ("KB_N", "TMR_RC", "GND") and fet_("Q_PW_RST") == ("KB_N", "PW_RC", "GND"),
      "the timer reset FETs: gate KB_N, drain TMR_RC / PW_RC, source GND")
check(pin_net("U_BUS_RDY", "3") == "RDY_MB" and pin_net("U_BUS_RDY", "4") == "RDY_CK"
      and pin_net("U_BUS_RDY", "1") == "BUS_RDY" and pin_net("U_BUS_RDY", "5") == "RDY_VCC",
      "U_BUS_RDY: + RDY_MB, - RDY_CK, out BUS_RDY, supply RDY_VCC")
check(bool(res("K_BUF", "RDY_VCC")), "RDY_VCC is not fed from K_BUF (zero parked)")
check(bool(res("RDY_MB", "GND")) and bool(res("CHAIN_K", "RDY_CK")) and bool(res("RDY_CK", "GND")), "bus-ready dividers")
# MainBoardOptoInputs 5 (the lead): BUS_RDY reads the real bus, J102 side of F_MBUS, so with F103 blown
# precharge can't raise BUS_RDY and the contactor can't close onto an uncharged bus. The board-side MOTOR_BUS is what precharge feeds: no tap on it may reach RDY_MB
_mb_in = pin_net("J_MOTOR_BUS", "1")
check(_mb_in == "MOTOR_BUS_IN" and {pin_net("F_MBUS", "1"), pin_net("F_MBUS", "2")} == {"MOTOR_BUS_IN", "MOTOR_BUS"}
      and pin_net("D_PRE2", "1") == "MOTOR_BUS" and res("MOTOR_BUS_IN", "RDY_MB") == [BYROLE["R_RDY_MB_TOP"]["ref"]]
      and not res("MOTOR_BUS", "RDY_MB"),
      "BUS_RDY tap: R_RDY_MB_TOP must run from MOTOR_BUS_IN (J102 side of F_MBUS) to RDY_MB, and nothing from the "
      "board-side MOTOR_BUS (precharge-fed) may reach RDY_MB: a tripped F103 would let BUS_RDY rise")
check(bool(res("BUS_RDY", "RDY_MB")) and bool(res("BUS_RDY", "GND")), "bus-ready hysteresis / pull-down")
# Firmware: PERIPH_OK on U504 P5; the jumper bits are held low with PERIPH off
check(pin_net("U_EXP3", "9") == "PERIPH_OK" and bool(res("3V3_PERIPH", "PERIPH_OK")) and bool(res("PERIPH_OK", "GND")),
      "PERIPH_OK on U504 P5 with 100k from PERIPH and 1M to GND")
for n_ in ("ONB_N", "MDD_N"):
    check(bool(res(n_, "GND")), n_ + " floats with PERIPH off")
# VREF headroom: 10k from the DAC, 20k to GND, per port
for port_, side_ in (("PF", "L"), ("PF", "R"), ("PR", "L"), ("PR", "R")):
    vn = "%s_VREF_%s" % (port_, side_)
    bot = res(vn, "GND")
    check(len(bot) == 1 and BYREF[bot[0]]["value"].startswith("20k"), vn + " lower leg is not 20k")
# item 5: every logic part, comparator and supervisor has an LCSC code, and its footprint matches the package bought
PKG = {"DBVR": ("SOT-23-5", "SOT-23-6"), "W5-7": ("SOT-23-5",), "DCKR": ("SOT-353_SC-70-5",),
       "GW,125": ("SOT-363_SC-70-6",), "DCUR": ("VSSOP-8_2.3x2mm",), "DCTR": ("SSOP-8_2.95x2.8mm",), "PWR": ("TSSOP-14",)}
for p_ in design.PARTS:
    if p_["lib"].startswith(("74xGxx:", "74xx:", "Comparator:", "Power_Supervisor:")):
        check(str(p_["lcsc"]).startswith("C"), "%s %s has no LCSC code" % (p_["ref"], p_["value"]))
        suf = [k for k in PKG if p_["value"].endswith(k)]
        check(len(suf) == 1 and any(f in p_["fp"] for f in PKG[suf[0]]),
              "%s %s footprint %s doesn't match the package" % (p_["ref"], p_["value"], p_["fp"]))
# ---------------------------------------------------------------- Draft11: wheel-speed inputs
ESP = BYROLE["U_ESP32"]["ref"]
WS_PIN = {"WS1": ("12", "GPIO27"), "WS2": ("11", "GPIO26"), "WS3": ("6", "GPIO34")}
for w in ("WS1", "WS2", "WS3", "WS4"):
    if w in WS_PIN:
        check(got.get((ESP, WS_PIN[w][0])) == w + "_E", "%s is not on %s" % (w, WS_PIN[w][1]))
    else:
        lk = BYROLE["LNK_E14_A"]
        check({got.get((lk["ref"], "1")), got.get((lk["ref"], "2"))} == {"WS4_E", "ESP14"}
              and got.get((ESP, "13")) == "ESP14", "WS4 does not reach GPIO14 through LNK_E14_A")
    check(gate("U_%s_SCH" % w) == ({w + "_F"}, w) and pin_net("U_%s_SCH" % w, "5") == "3V3_PERIPH",
          "U_%s_SCH is not a Schmitt %s_F -> %s on 3V3_PERIPH" % (w, w, w))
    check(bool(res(w, w + "_E")) and bool(res(w + "_E", "GND")), w + ": series R to the GPIO and a pull-down there")
    check(bool(res(w + "_SIG", w + "_PWR")) and bool(res(w + "_SIG", w + "_F")) and bool(res(w + "_F", "GND"))
          and bool(two_terminal("Device:C", w + "_F", "GND")) and bool(two_terminal("Device:D_Zener", w + "_F", "GND")),
          w + ": pull-up to its own supply, series R, divider, RC and clamp")
    for r_, pn_ in set(members.get(w + "_SIG", ())) | set(members.get(w + "_F", ())):
        other = {got.get((r_, "1")), got.get((r_, "2"))}
        check(not other & {"3V3", "3V3_PERIPH", "MOD_3V3", "3V3_MOTOR"}, "%s: %s ties the sensor line to a logic rail" % (w, r_))
    check(pin_net("U_%s_LDO" % w, "1") == w + "_LDO" and pin_net("U_%s_LDO" % w, "8") == "SENS_VIN"
          and pin_net("U_%s_LDO" % w, "5") == "SENS_VIN", "U_%s_LDO: IN and EN on SENS_VIN, OUT on %s_LDO" % (w, w))
    # Draft12 (checker S1 / S2): OUT-to-IN Schottky, and a PTC between the LDO and the port
    check(pin_net("D_%s_RV" % w, "2") == w + "_LDO" and pin_net("D_%s_RV" % w, "1") == "SENS_VIN",
          "D_%s_RV: anode %s_LDO, cathode SENS_VIN (OUT never above IN)" % (w, w))
    check({pin_net("F_" + w, "1"), pin_net("F_" + w, "2")} == {w + "_LDO", w + "_PWR"}
          and BYROLE["F_" + w]["lib"] == "Device:Polyfuse", "F_%s: a PTC from %s_LDO to %s_PWR" % (w, w, w))
    check({r_ for r_, _ in members.get(w + "_LDO", ())} == {BYROLE[k]["ref"] for k in
          ("U_%s_LDO" % w, "D_%s_RV" % w, "F_" + w, "R_%s_FB11" % w, "JP_%s_5V" % w)} | {r_ for r_, _ in
          members.get(w + "_LDO", ()) if BYREF[r_]["lib"] == "Device:C"},
          "%s_LDO: only the LDO, its caps, divider, Schottky and PTC (the port is after the PTC)" % w)
    j = BYROLE["J_" + w]
    check([got.get((j["ref"], k)) for k in ("1", "2", "4")] == [w + "_PWR", w + "_SIG", "GND"], "J_%s pinout" % w)
check(pin_net("Q_SENS", "3") == "SENS_VIN" and pin_net("Q_SENS_DRV", "1") == "PERIPH_EN",
      "SENS_VIN is not switched from PERIPH_EN")
# Draft12 (checker S3): the four CHAIN_K-driven gates are 2N7002s (VGS +-20 V), not the logic-level line
for role_ in ("Q_SW_K", "Q_DIS_OFF", "Q_TRIP_OFF", "Q_PRE_K"):
    check(BYROLE[role_]["lib"] == "Transistor_FET:2N7002" and BYROLE[role_]["value"].startswith("2N7002"),
          "%s must be a 2N7002 (VGS +-20 V; its gate sees up to ~17 V)" % role_)
for pn_ in ("14", "23", "24", "25", "29"):            # GPIO12, 15, 2, 0, 5: strapping pins
    check(not str(got.get((ESP, pn_))).startswith("WS"), "a wheel sensor on a strapping pin (module pin %s)" % pn_)
for k_, m_ in ((29, "M_WS1"), (30, "M_WS2"), (32, "M_WS3"), (33, "M_WS4"), (34, "M_ATL_F"), (35, "M_ATL_R"),
               (37, "M_KBUF"), (38, "M_PERIPH_OK"), (27, "M_RB_L"), (28, "M_RB_R"), (13, "M_PWM_L"), (14, "M_PWM_R"),
               (22, "M_CHG")):
    check(jpin(k_) == m_, "J1501 pin %d is not %s" % (k_, m_))
# Draft12c: the H7 break line is K_BUF through an Ioff buffer on MOD_3V3 (enabled) and 330R
check(pin_net("U_MODBUF4", "9") == "K_BUF" and pin_net("U_MODBUF4", "10") == "GND"
      and pin_net("U_MODBUF4", "8") == "KBUF_B" and pin_net("R_MOD_KBUF", "1") == "KBUF_B"
      and pin_net("R_MOD_KBUF", "2") == "M_KBUF", "M_KBUF: K_BUF -> U_MODBUF4 ch3 (OE low) -> 330R -> J1501 37")
# H7Main (Firmware, 2026-12-26): PERIPH_OK to the M4 on J1501 pin 38, through U_MODBUF4 ch4 (OE low) and 330R
check(pin_net("U_MODBUF4", "12") == "PERIPH_OK" and pin_net("U_MODBUF4", "13") == "GND"
      and pin_net("U_MODBUF4", "11") == "PERIPHOK_B" and pin_net("R_MOD_PERIPH_OK", "1") == "PERIPHOK_B"
      and pin_net("R_MOD_PERIPH_OK", "2") == "M_PERIPH_OK" and jpin(38) == "M_PERIPH_OK",
      "M_PERIPH_OK: PERIPH_OK -> U_MODBUF4 ch4 (OE low) -> 330R -> J1501 38")
check(pin_net("U_EXP3", "9") == "PERIPH_OK" and [BYREF[r_]["value"] for r_ in res("3V3_PERIPH", "PERIPH_OK")] == ["10k"],
      "PERIPH_OK: U504 P5 keeps it, pulled up by one 10k from 3V3_PERIPH (high margin with the module buffer's Ioff)")
# H7Main (coordinator): the three arming interlocks, stated as rules so a later pass can't lose them quietly.
# (a) welded K1 pole B / K1 latched without Start: K_BUF = K_SCH (pole B's CHAIN_K) AND K1_ON (coil) AND ARMED_L, and
#     ARMED_L is set only by a Start gate pulse and cleared whenever the coil is off
check({pin_net("U_KBUF_AND", k) for k in ("1", "3", "6")} == {"K_SCH", "K1_ON", "ARMED_L"}
      and pin_net("U_KBUF_AND", "4") == "K_BUF", "K_BUF is not K_SCH AND K1_ON AND ARMED_L")
check(pin_net("U_SCHMITT", "1") == "K1_SENSE" and pin_net("U_SCHMITT", "6") == "K_SCH" and bool(res("CHAIN_K", "K1_SENSE")),
      "K_SCH is not a Schmitt copy of K1_SENSE (CHAIN_K, K1 pole B)")
check(pin_net("U_ARM", "7") == "START_GATE_N" and pin_net("U_ARM", "6") == "K1_ON" and pin_net("U_ARM", "5") == "ARMED_L",
      "ARMED_L is not set by START_GATE_N and cleared by K1_ON (U_ARM)")
# (b) stuck Start: the button and REMOTE_START both reach K1 only through the edge-triggered one-shot and U_AND
check(pin_net("U_START", "2") == "START_DB" and bool(res("START_RAW", "START_DB")) and pin_net("U_START", "1") == "GND"
      and pin_net("D_RS", "1") == "START_RAW" and pin_net("U_ST_OPTO", "3") == "START_RAW"
      and gate("U_AND") == ({"START_PULSE", "WDT_OK"}, "START_GATE"),
      "Start path: START_RAW (button through U_ST_OPTO, REMOTE_START via D_RS) -> RC -> '123 B (edge) -> U_AND with "
      "WDT_OK (third input on 3V3 through JP_CHG_AND as built: ChargerSoftware)")
# H7Main (Wags; checker 2026-12-26: keep): the charger detect fails safe. A window on CHG_INH_N makes CHG_OK =
# no charger AND wire intact; every reader of the charger state takes CHG_OK, so an open wire reads "charger in"
check(pin_net("U_CHG_WLO", "3") == "CHG_INH_N" and pin_net("U_CHG_WLO", "4") == "CHG_VLO"
      and pin_net("U_CHG_WLO", "1") == "CHG_NOT_IN" and pin_net("U_CHG_WLO", "5") == "3V3",
      "U_CHG_WLO is not CHG_INH_N > CHG_VLO -> CHG_NOT_IN on always-on 3V3")
check(pin_net("U_CHG_WHI", "3") == "CHG_VHI" and pin_net("U_CHG_WHI", "4") == "CHG_INH_N"
      and pin_net("U_CHG_WHI", "1") == "CHG_WIRE_OK" and pin_net("U_CHG_WHI", "5") == "3V3",
      "U_CHG_WHI is not CHG_INH_N < CHG_VHI -> CHG_WIRE_OK on always-on 3V3")
check(gate("U_CHG_OK") == ({"CHG_NOT_IN", "CHG_WIRE_OK"}, "CHG_OK") and kind("U_CHG_OK") == "AND"
      and pin_net("U_CHG_OK", "5") == "3V3", "CHG_OK is not CHG_NOT_IN AND CHG_WIRE_OK")
check(bool(res("3V3", "CHG_VHI")) and bool(res("CHG_VHI", "CHG_VLO")) and bool(res("CHG_VLO", "GND")),
      "charger window divider 3V3 -> CHG_VHI -> CHG_VLO -> GND")
# ChargerSoftware (Owner, 2026-12-30): the charger lockout is software-only. CHG_OK's one reader is U801 (-> R803 ->
# CHARGER_PRESENT, firmware only); nothing in K1's coil chain or the Start logic may sit on any charger net.
CHG_NETS = {"CHG_INH_RAW", "CHG_INH_N", "CHG_NOT_IN", "CHG_WIRE_OK", "CHG_OK", "CHG_OK_BUF", "CHG_INV", "CHARGER_PRESENT",
            "CHG_E", "CHG_B", "M_CHG", "CHG_OVR_N", "CHG3_A", "CHG_VHI", "CHG_VLO"}
HW_ARM = [("Q_WDT", "1"), ("Q_STR", "1"), ("Q_K1_ALLOW", "1"), ("Q_K1_ALLOW", "3"), ("Q_STR", "2"), ("Q_STR", "3"),
          ("Q_WDT", "2"), ("Q_WDT", "3"), ("U_AND", "1"), ("U_AND", "3"), ("U_AND", "6"), ("U_AND", "4"),
          ("U_SCHMITT", "1"), ("U_SCHMITT", "6"), ("U_START", "2"),
          ("U_ARM", "5"), ("U_ARM", "6"), ("U_ARM", "7"), ("U_KBUF_AND", "1"), ("U_KBUF_AND", "3"), ("U_KBUF_AND", "6"),
          ("U_WDT", "2"), ("U_WDT", "5"), ("Q_START_DRV", "1")]
hit_ = sorted("%s.%s on %s" % (r_, k_, pin_net(r_, k_)) for r_, k_ in HW_ARM if pin_net(r_, k_) in CHG_NETS)
check(not hit_, "a charger signal reaches K1's coil chain or the Start logic (%s): the lockout is firmware-only" % hit_)
for n_ in ("K1_COIL_LO", "K1_Q2", "K1_Q3", "K1_ALLOW", "START_GATE", "START_PULSE", "WDT_OK", "STR_OK"):
    check(not [r_ for r_, _ in members.get(n_, ()) if r_ not in NET_DNP
               and any(got.get((r_, k_)) in CHG_NETS for k_ in ("1", "2", "3", "4", "5", "6"))
               and BYREF[r_]["lib"].split(":")[0] in ("Device", "Transistor_FET", "74xGxx", "74xx", "Jumper")],
          "%s shares a part with a charger net (a charger path into the arming hardware)" % n_)
check({(r_, k_) for r_, k_ in members.get("CHG_OK", ())} == {(BYROLE["U_CHG_OK"]["ref"], "4"), (BYROLE["U_CHG_INV"]["ref"], "2"),
      (BYROLE["U_SCHMITT"]["ref"], "3"), (BYROLE["Q_CHG"]["ref"], "1"), (BYROLE["R_CHG_PD"]["ref"], "1")},
      "CHG_OK may hold only U_CHG_OK's output, U801's input and the fallback's U_SCHMITT B, Q_CHG and R_CHG_PD "
      "(firmware's CHARGER_PRESENT is its only reader as built)")
check({(r_, k_) for r_, k_ in members.get("CHG_OK_BUF", ())} == {(BYROLE["U_SCHMITT"]["ref"], "4"), (BYROLE["JP_CHG_AND"]["ref"], "3")}
      and pin_net("U_AND", "6") == "3V3",
      "as built CHG_OK_BUF may reach only JP_CHG_AND's bridged-away pad, and U_AND's third input must be on 3V3 "
      "(through JP_CHG_AND's bridge)")
# ChargerFallback (Owner via Wags, 2026-12-30): the two normally bridged jumpers, on the schematic's own nets
JQ_, JA_ = BYROLE["JP_CHG_Q"]["ref"], BYROLE["JP_CHG_AND"]["ref"]
check(NET_FP.get(JQ_) == "Jumper:SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm" and BYREF[JQ_].get("nobom")
      and got_raw.get((JQ_, "1")) == "K1_Q3" and got_raw.get((JQ_, "2")) == "K1_Q4",
      "JP_CHG_Q: a normally BRIDGED 2-pad solder jumper (no BOM part) across Q_CHG, K1_Q3 to K1_Q4")
check(NET_FP.get(JA_) == "Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm" and BYREF[JA_].get("nobom")
      and got_raw.get((JA_, "1")) == "3V3" and got_raw.get((JA_, "2")) == "START_CHG_SEL"
      and got_raw.get((JA_, "3")) == "CHG_OK_BUF" and got_raw.get((BYROLE["U_AND"]["ref"], "6")) == "START_CHG_SEL"
      and {k for k, v in got_raw.items() if v == "START_CHG_SEL"} == {(JA_, "2"), (BYROLE["U_AND"]["ref"], "6")},
      "JP_CHG_AND: a 3-pad solder jumper BRIDGED 1-2, pad 1 3V3, centre pad 2 U_AND's third input only, pad 3 CHG_OK_BUF")
# The fallback build (JP_CHG_Q cut, Q704 + R708 fitted, JP_CHG_AND cut 1-2 and bridged 2-3) must be the old design's
# chain EXACTLY: every pin and every member of these nets as at 4082091 (MainBoardRouteSmall 18), by role
OLD_CHAIN = {
    "Q_WDT": {"1": "WDT_OK", "2": "K1_Q2", "3": "K1_COIL_LO"},
    "Q_STR": {"1": "STR_OK", "2": "K1_Q3", "3": "K1_Q2"},
    "Q_CHG": {"1": "CHG_OK", "2": "K1_Q4", "3": "K1_Q3"},
    "Q_K1_ALLOW": {"1": "K1_ALLOW", "2": "GND", "3": "K1_Q4"},
    "R_CHG_PD": {"1": "CHG_OK", "2": "GND"},
    "U_AND": {"1": "START_PULSE", "2": "GND", "3": "WDT_OK", "4": "START_GATE", "5": "3V3", "6": "CHG_OK_BUF"},
    "U_SCHMITT": {"1": "K1_SENSE", "2": "GND", "3": "CHG_OK", "4": "CHG_OK_BUF", "5": "3V3", "6": "K_SCH"},
    "U_CHG_OK": {"1": "CHG_NOT_IN", "2": "GND", "3": "CHG_WIRE_OK", "4": "CHG_OK", "5": "3V3", "6": "3V3"},
    "U_CHG_INV": {"2": "CHG_OK", "3": "GND", "4": "CHG_INV", "5": "3V3"},
}
OLD_MEMBERS = {
    "K1_Q2": {("Q_WDT", "2"), ("Q_STR", "3")},
    "K1_Q3": {("Q_STR", "2"), ("Q_CHG", "3")},
    "K1_Q4": {("Q_CHG", "2"), ("Q_K1_ALLOW", "3")},
    "CHG_OK": {("Q_CHG", "1"), ("R_CHG_PD", "1"), ("U_SCHMITT", "3"), ("U_CHG_INV", "2"), ("U_CHG_OK", "4")},
    "CHG_OK_BUF": {("U_AND", "6"), ("U_SCHMITT", "4")},
}
FB_TIES = [(r_, a_, b_) for r_, a_, b_ in BRIDGES if r_ not in (JQ_, JA_)] + [(JA_, "2", "3")]
got_fb = merged(got_raw, FB_TIES, keep=("CHG_OK_BUF",))
fb_bad = sorted("%s.%s on %s (old %s)" % (r_, k_, got_fb.get((BYROLE[r_]["ref"], k_)), n_)
                for r_, pins_ in OLD_CHAIN.items() for k_, n_ in pins_.items()
                if got_fb.get((BYROLE[r_]["ref"], k_)) != n_)
fb_jp = {JQ_, JA_}
for n_, want_ in OLD_MEMBERS.items():
    have_ = {(r_, k_) for (r_, k_), v in got_fb.items() if v == n_ and r_ not in fb_jp}
    if have_ != {(BYROLE[x]["ref"], k_) for x, k_ in want_}:
        fb_bad.append("%s holds %s" % (n_, sorted(have_)))
check(not fb_bad and BYROLE["R_CHG_PD"]["value"] == "10M" and BYROLE["Q_CHG"]["value"] == BYROLE["Q_WDT"]["value"]
      and NET_FP.get(BYROLE["Q_CHG"]["ref"]) == NET_FP.get(BYROLE["Q_WDT"]["ref"]),
      "the fallback build (JP_CHG_Q cut, Q704 + R708 fitted, JP_CHG_AND bridged 2-3) is not the old design's chain: %s"
      % fb_bad)
# ChargerSoftware: every firmware-facing copy of the charger state is downstream of JP_CHG_OVR. U504 P12 and the
# jumper's pad 1 are on CHARGER_PRESENT itself; U801 reaches it only through R803 (so a bridged jumper wins); the M4's
# copy is CHARGER_PRESENT -> LNK_CHG_B -> CHG_E -> U_MODBUF2 ch3 -> CHG_B -> 330R -> M_CHG (logical pin 22; J1504.27 = Zio CN9-27, PD1).
jp_ = BYROLE.get("JP_CHG_OVR")
check(bool(jp_) and not jp_["dnp"] and jp_.get("nobom") and pin_net("JP_CHG_OVR", "1") == "CHARGER_PRESENT"
      and pin_net("JP_CHG_OVR", "2") == "GND" and jp_["fp"].startswith("Jumper:SolderJumper-3_") and "_Open_" in jp_["fp"],
      "JP_CHG_OVR: an open 3-pad solder jumper (no BOM part), pad 1 CHARGER_PRESENT, pad 2 GND")
lchg_ = BYROLE["LNK_CHG_B"]
cp_members = {(r_, k_) for r_, k_ in members.get("CHARGER_PRESENT", ())}
cp_ok = {(BYROLE["JP_CHG_OVR"]["ref"], "1"), (BYROLE["U_EXP3"]["ref"], "15"), (BYROLE["D_CHG_CLAMP"]["ref"], "3")} | {
    (r_, k_) for r_ in res("CHG_INV", "CHARGER_PRESENT") + [lchg_["ref"]] for k_ in "12"
    if got.get((r_, k_)) == "CHARGER_PRESENT"} if jp_ else set()
check(cp_members == cp_ok and len(res("CHG_INV", "CHARGER_PRESENT")) == 1
      and BYREF[res("CHG_INV", "CHARGER_PRESENT")[0]]["value"] == "10k" and pin_net("U_CHG_INV", "4") == "CHG_INV"
      and {r_ for r_, _ in members.get("CHG_INV", ())} == {BYROLE["U_CHG_INV"]["ref"], res("CHG_INV", "CHARGER_PRESENT")[0]},
      "a firmware-facing charger input is not downstream of JP_CHG_OVR: CHARGER_PRESENT may hold only R803 (10k from "
      "U801), the jumper's pad 1, U504 P12, D_CHG_CLAMP and LNK_CHG_B")
check({got.get((lchg_["ref"], k_)) for k_ in "12"} == {"CHARGER_PRESENT", "CHG_E"} and pin_net("U_MODBUF2", "9") == "CHG_E"
      and pin_net("U_MODBUF2", "8") == "CHG_B" and bool(res("CHG_B", "M_CHG"))
      and {r_ for r_, _ in members.get("CHG_E", ())} == {lchg_["ref"], BYROLE["U_MODBUF2"]["ref"]} | set(res("CHG_E", "3V3"))
      and {r_ for r_, _ in members.get("CHG_B", ())} == {BYROLE["U_MODBUF2"]["ref"]} | set(res("CHG_B", "M_CHG")),
      "a firmware-facing charger input is not downstream of JP_CHG_OVR: the M4's copy must be CHARGER_PRESENT -> "
      "LNK_CHG_B -> CHG_E -> U_MODBUF2 -> CHG_B -> 330R -> M_CHG")
# ChargerSoftware option (a): one blob also bridges pad 3, so U504 P14 (CHG_OVR_N) tells firmware. It must never float.
check(pin_net("JP_CHG_OVR", "3") == "CHG_OVR_N" and pin_net("U_EXP3", "17") == "CHG_OVR_N"
      and res("CHG_OVR_N", "3V3") == [BYROLE["R_CHG_OVR_PU"]["ref"]]
      and {r_ for r_, _ in members.get("CHG_OVR_N", ())} == {BYROLE[x]["ref"] for x in ("JP_CHG_OVR", "U_EXP3", "R_CHG_OVR_PU")},
      "the override-sense pin floats or moved: CHG_OVR_N must be U504 P14 + JP_CHG_OVR pad 3 with one pull-up to 3V3")
# H7Main (checker nit 18): a whitelist, so any future reader on the raw node is caught. R801/R802/C801 have no role:
# R801 is the series R from J_CHG_INH, R802 the pull-up from 3V3, C801 the filter cap
check({r_ for r_, _ in members.get("CHG_INH_N", ())} ==
      {"R801", "R802", "C801", BYROLE["DZ_CHG"]["ref"], BYROLE["U_CHG_WLO"]["ref"], BYROLE["U_CHG_WHI"]["ref"]}
      and res("CHG_INH_RAW", "CHG_INH_N") == ["R801"] and res("3V3", "CHG_INH_N") == ["R802"],
      "CHG_INH_N may hold only R801, R802, C801, D802, U802, U803 (a reader on the raw node would read an open wire "
      "as 'no charger')")
check(pin_net("U_EXP3", "16") == "CHG_WIRE_OK" and pin_net("U_EXP3", "15") == "CHARGER_PRESENT"
      and jpin(22) == "M_CHG", "charger bits: U504 P12 CHARGER_PRESENT, P13 CHG_WIRE_OK, M_CHG on J1504.27 (CN9-27, PD1)")
# H7Main (checker fix 1): every 0.1 % part keeps its designator, value and nets, so a layout update can't re-link a
# placed precision part to another part (symbol UUIDs follow the designator)
comp_value = {}
for c_ in findall(find(root, "components"), "comp"):
    comp_value[find(c_, "ref")[1]] = find(c_, "value")[1]
# MainBoardMerge5 1c (CheckH7ShimAnswers, board problem 1): CHG_E's only pull is one 100k UP to always-on 3V3, so an
# open R803 or LNK_CHG_B reads "charger in" on PD1 (fails safe). Not to GND (the old way: an open read "no charger",
# unseen), not to MOD_3V3 (back-feeds an unpowered Nucleo with a charger in).
_pu = res("CHG_E", "3V3")
check(len(_pu) == 1 and comp_value.get(_pu[0]) == "100k" and _pu == [BYROLE["R_CHG_E_PU"]["ref"]]
      and not res("CHG_E", "GND") and not res("CHG_E", "MOD_3V3"),
      "CHG_E must have exactly one 100k pull-up to always-on 3V3 (R_CHG_E_PU) and no resistor to GND or MOD_3V3: an "
      "open R803 or LNK_CHG_B must read 'charger in' on PD1")
PRECISION = {
    "R413": ("140k 0.1%", {"MOTOR_BUS", "MOTOR_POWER_SENSE"}), "R414": ("10k 0.1%", {"MOTOR_POWER_SENSE", "GND"}),
    "R417": ("140k 0.1%", {"PS_TOP", "PACK_SENSE"}), "R418": ("10k 0.1%", {"PACK_SENSE", "GND"}),
    "R740": ("1M 0.1%", {"MOTOR_BUS", "MB_DIV"}), "R741": ("64.9k 0.1%", {"MB_DIV", "GND"}),
    "R742": ("24.3k 0.1%", {"CK_DIV", "CK_DIV60"}), "R743": ("1M 0.1%", {"CHAIN_K", "CK_DIV"}),
    "R744": ("39.2k 0.1%", {"CK_DIV60", "GND"}), "R760": ("2.00M 0.1%", {"K_BUF", "TMR_HI"}),
    "R761": ("825k 0.1%", {"TMR_HI", "TMR_LO"}), "R762": ("1.21M 0.1%", {"TMR_LO", "GND"}),
    "R764": ("1M 0.1%", {"K_BUF", "PW_TAP"}), "R765": ("1.5M 0.1%", {"PW_TAP", "PW_TAP_M"}),
    "R772": ("1M 0.1%", {"MOTOR_BUS_IN", "RDY_MB"}), "R773": ("64.9k 0.1%", {"RDY_MB", "GND"}),
    "R774": ("1M 0.1%", {"CHAIN_K", "RDY_CK"}), "R775": ("54.2k 0.1%", {"RDY_CK", "GND"}),
    "R778": ("150k 0.1%", {"PW_TAP_M", "GND"}),
    "R1618": ("100k 0.1%", {"PF_REGEN_I", "REGEN_F_A"}), "R1619": ("100k 0.1%", {"REGEN_F_A", "GND"}),
    "R1620": ("100k 0.1%", {"PF_REF_SENSE", "REFS_F_A"}), "R1621": ("100k 0.1%", {"REFS_F_A", "GND"}),
    "R1622": ("100k 0.1%", {"PR_REGEN_I", "REGEN_R_A"}), "R1623": ("100k 0.1%", {"REGEN_R_A", "GND"}),
    "R1624": ("100k 0.1%", {"PR_REF_SENSE", "REFS_R_A"}), "R1625": ("100k 0.1%", {"REFS_R_A", "GND"}),
    "R805": ("1.5M 0.1%", {"CHG_VHI", "CHG_VLO"}),
}
for ref_, (val_, nets_) in PRECISION.items():
    check(comp_value.get(ref_) == val_ and {got.get((ref_, "1")), got.get((ref_, "2"))} == nets_,
          "precision part %s must stay %s on %s (designators keep their part)" % (ref_, val_, "/".join(sorted(nets_))))
check({r for r, v in comp_value.items() if "0.1%" in v} == set(PRECISION),
      "a 0.1 % part was added or renumbered: add it to PRECISION in check_netlist.py")
# MainBoardChargerSW 2 (checker on 4be9720): the charger-sense clamp. Its leakage pulls an open wire's reading down;
# above design.CHG_LEAK_EDGE an open wire reads "unplugged", so with the software-only lockout the robot could arm
# with a broken inhibit wire. The part must have a datasheet IR limit at a voltage at or above the node's maximum,
# that limit plus the fixed leakage (the CH6 divider through R801) at most a third of the edge, and its VZ max hot
# must stay under the TLV7031 inputs' 7 V. From the netlist's value, looked up in design.ZENER_DS18004.
dz_ = BYROLE["DZ_CHG"]["ref"]
dzv_ = comp_value.get(dz_, "").split(" ")[0]
spec_ = design.ZENER_DS18004.get(dzv_)
if not spec_:
    check(False, "CHG CLAMP %s: '%s' has no datasheet limits in design.ZENER_DS18004" % (dz_, comp_value.get(dz_)))
else:
    vz_, ir_, vr_, tc_ = spec_
    vz_hot = vz_ + tc_ * 1e-3 * (design.CHG_HOT_C - 25)
    check(vr_ >= design.CHG_NODE_VMAX,
          "CHG CLAMP %s %s: IR is specified only up to %.1f V, below the node's %.1f V (no leakage bound for the "
          "open-wire reading)" % (dz_, dzv_, vr_, design.CHG_NODE_VMAX))
    check(ir_ + design.CHG_FIXED_LEAK <= design.CHG_LEAK_EDGE / 3,
          "CHG CLAMP %s %s: %.1f uA + %.1f uA fixed is more than a third of the %.1f uA blind-band edge"
          % (dz_, dzv_, ir_ * 1e6, design.CHG_FIXED_LEAK * 1e6, design.CHG_LEAK_EDGE * 1e6))
    check(vz_hot <= design.CHG_IN_ABSMAX,
          "CHG CLAMP %s %s: VZ up to %.2f V at %d C, above the TLV7031 inputs' %.1f V"
          % (dz_, dzv_, vz_hot, design.CHG_HOT_C, design.CHG_IN_ABSMAX))
# H7Main (checker fix 2): MODE_E's pull-down must be one 1M (its high comes through 57k from 3V3_PERIPH)
check(res("MODE_E", "GND") == [BYROLE["R_MODE_E_PD"]["ref"]] and comp_value.get(BYROLE["R_MODE_E_PD"]["ref"]) == "1M",
      "MODE_E pull-down must be one 1M (100k gives a high under VIH)")
# H7Main (checker fix 5): LM2936 output: two 22 uF behind a 1 ohm series R, no bare MLCC on its output pin
_esr = BYROLE["R_3V3M_ESR"]["ref"]
check(pin_net("U_3V3_MOTOR", "3") == "3V3_MOTOR" and res("3V3_MOTOR", "3V3M_ESR") == [_esr]
      and comp_value.get(_esr) == "1R"
      and sorted(comp_value.get(r, "") for r, _ in members.get("3V3M_ESR", ()) if r != _esr) == ["22uF 10V", "22uF 10V"],
      "U1201 LM2936 output: two 22 uF behind R_3V3M_ESR 1R (TI SNOSC48O 8.2.2.2)")
# MainBoardNucleo: the Nucleo's power pins. Only MOD_3V3 (CN8-7) and NUC_VIN (CN8-15) touch our rails; CN8-9 (5V) is open
_zio_nets = {}
for cn_ in ("CN7", "CN8", "CN9", "CN10"):
    for k_ in design.ZIO[cn_]:
        _zio_nets[(cn_, k_)] = pin_net("J_" + cn_, str(k_))
RAILS_ = {"3V3", "3V3_PERIPH", "3V3_MOTOR", "MOD_VIN", "5V_AUX", "5V_EXP", "EXP_3V3", "PACK_PROT", "TRK_5V", "USB_VBUS",
          "5V_DISP", "5V_RLY"}
check(_zio_nets[("CN8", 7)] == "MOD_3V3" and _zio_nets[("CN8", 15)] == "NUC_VIN"
      and not str(_zio_nets[("CN8", 9)] or "").startswith(("5V", "MOD", "3V3"))
      and sorted(k for k, n in _zio_nets.items() if n in ("MOD_3V3", "NUC_VIN")) == [("CN8", 7), ("CN8", 15)]
      and not any(n in RAILS_ for n in _zio_nets.values()),
      "Nucleo power: MOD_3V3 on CN8-7 and NUC_VIN on CN8-15 only; CN8-9 (5V) unconnected; no other rail on a socket")
check(sorted(k for k, n in _zio_nets.items() if n == "GND") ==
      sorted([("CN7", 8), ("CN8", 11), ("CN8", 13), ("CN9", 12), ("CN9", 23), ("CN10", 5), ("CN10", 17), ("CN10", 22),
              ("CN10", 27)]), "Nucleo grounds are CN7-8, CN8-11/13, CN9-12/23, CN10-5/17/22/27 (UM2408 Table 17)")
# every signal contact: no pull to any rail but MOD_3V3 (no back-feed into an unpowered Nucleo)
for (cn_, k_), n_ in sorted(_zio_nets.items()):
    if n_ and n_ not in ("GND", "MOD_3V3", "NUC_VIN") and not n_.startswith("unconnected-"):
        for rail_ in sorted(RAILS_):
            check(not res(n_, rail_), "%s-%d (%s) is pulled to %s (back-feeds an unpowered Nucleo)" % (cn_, k_, n_, rail_))
# expansion inputs into the Nucleo: an Ioff buffer on MOD_3V3, then 330R (as the old module lines)
for mnet in ("N_UARTA_RX", "N_UARTB_RX", "N_SPI3_MISO", "N_ENC1_A", "N_ENC1_B", "N_ENC2_A", "N_ENC2_B",
             # fix pass (checker S2): the expansion outputs leave through an Ioff buffer on MOD_3V3 too
             "EXP_PWM1", "EXP_PWM2", "EXP_PWM3", "EXP_PWM4", "EXP_UARTA_TX", "EXP_UARTB_TX"):
    rs = [r for r, _ in members.get(mnet, ()) if BYREF[r]["lib"] == "Device:R" and BYREF[r]["value"] == "330R"]
    ok = False
    for r in rs:
        other = ({got.get((r, "1")), got.get((r, "2"))} - {mnet}).pop()
        for ref, pn in members.get(other, ()):
            p = BYREF[ref]
            outs_ = {"74xx:74LVC125": ("3", "6", "8", "11"), "74xGxx:74LVC1G125": ("4",)}.get(p["lib"], ())
            if pn in outs_ and got.get((ref, "14" if p["lib"] == "74xx:74LVC125" else "5")) == "MOD_3V3":
                ok = True   # MainBoardNucleo: a buffer OUTPUT on the line, the buffer powered from MOD_3V3
    check(ok, mnet + " is not driven by an Ioff buffer on MOD_3V3")
check(pin_net("U_CAN", "5") == "MOD_3V3" and pin_net("U_CAN", "4") == "N_CAN_RX" and pin_net("U_CAN", "1") == "N_CAN_TX"
      and pin_net("U_CAN", "8") == "GND" and bool(res("N_CAN_TX", "MOD_3V3")),
      "CAN: MCP2562FD VIO on MOD_3V3 (RXD can't exceed it), STBY low, TXD pulled up to MOD_3V3")
for k_ in (1, 2):
    # MainBoardOptoInputs: the bumper's pull-up is now on the opto's collector, N_BUMPn (the opto rules below)
    n_ = "N_BUMP%d" % k_
    check(bool(res(n_, "MOD_3V3")) and not any(res(n_, r_) for r_ in RAILS_) and pin_net("J_BUMP%d" % k_, "2") == "GND"
          and pin_net("U_BUMP%d_OPTO" % k_, "4") == n_,
          "bumper %d: pull-up to MOD_3V3 only, on the opto's collector N_BUMP%d; switch to GND" % (k_, k_))
for k_ in (1, 2, 3, 4):
    check(bool(res("N_PWM%d" % k_, "GND")), "expansion PWM %d has no pull-down (must rest low through a reset)" % k_)
    check(bool(res("EXP_PWM%d" % k_, "GND")), "expansion PWM %d has no header-side pull-down (buffer unpowered)" % k_)
# fix pass (checker must-fix 1): EXP_3V3 comes from its own LDO on 5V_AUX, never from the Nucleo's 3V3. Fix 2 (re-check
# S2): no PTC after the LDO (the AP2112K folds back to 50 mA typ into a short), so its output IS EXP_3V3.
# Re-check N6: the "no part between EXP_3V3 and MOD_3V3" half looks at single parts on this board only. A two-part path
# (our pull-up to EXP_3V3 on one side, a module's or the Nucleo's pin on the other) is outside it: that back-feed is
# accepted and listed on sheet 21 (BACK-FEED) and in README open item 45.
check(pin_net("U_EXP_LDO", "1") == "5V_AUX" and pin_net("U_EXP_LDO", "5") == "EXP_3V3"
      and not any("MOD_3V3" in {got.get((q["ref"], "1")), got.get((q["ref"], "2"))} and
                  "EXP_3V3" in {got.get((q["ref"], "1")), got.get((q["ref"], "2"))} for q in design.PARTS),
      "EXP_3V3: AP2112K on 5V_AUX straight to EXP_3V3, and no part between EXP_3V3 and MOD_3V3")
# fix pass (checker must-fix 4): an ESD footprint on every off-board signal pin, line-to-GND only (no rail pin)
_tvs = {}
for q in design.PARTS:
    if q["lib"] == "Device:D_TVS":
        a_, b_ = got.get((q["ref"], "1")), got.get((q["ref"], "2"))
        check("GND" in (a_, b_) and not ({a_, b_} & RAILS_) and "MOD_3V3" not in (a_, b_),
              "%s: an ESD part must sit line-to-GND, no rail pin" % q["ref"])
        _tvs[a_ if b_ == "GND" else b_] = _tvs.get(a_ if b_ == "GND" else b_, 0) + 1
for jr_ in ("J_EXP", "J_DISP", "J_RELAY", "J_SD"):
    for pn_, n_ in sorted(BYROLE[jr_]["pins"].items()):
        net_ = pin_net(jr_, pn_)
        if net_ in ("GND", "CANH", "CANL") or net_ in RAILS_ or net_ is None or net_.startswith("unconnected-"):
            continue
        check(_tvs.get(net_, 0) >= 1, "%s pin %s (%s) has no ESD footprint" % (jr_, pn_, net_))
check(_tvs.get("N_I2C2_SCL", 0) >= 1 and _tvs.get("N_I2C2_SDA", 0) >= 1,
      "I2C2 needs an ESD footprint at the relay connector (2026-12-30: it left the display header)")
# 2026-12-30 (Wags, Owner approved; Firmware agreed 12-30): SPI3 MISO on PC11, SD card CS on PG6, generic display header
check(_zio_nets[("CN8", 8)] == "N_SPI3_MISO" and pin_net("U_EXPBUF1", "9") == "DISP_MISO"
      and pin_net("U_EXPBUF1", "8") == "MISO_B" and bool(res("MISO_B", "N_SPI3_MISO"))
      and bool(res("DISP_MISO", "EXP_3V3")) and bool(res("DISP_MISO_L", "DISP_MISO"))
      and pin_net("J_DISP", "9") == "DISP_MISO_L" and pin_net("J_SD", "3") == "DISP_MISO",
      "PC11 (CN8-8) must be N_SPI3_MISO: U_EXPBUF1 ch3 DISP_MISO -> MISO_B -> 330R, DISP_MISO pulled up to EXP_3V3, "
      "J_DISP pin 9 through the 0R link, J_SD pin 3")
check(_zio_nets[("CN10", 13)] == "N_SD_CS" and res("N_SD_CS", "SD_CS") == [BYROLE["R_SD_CS"]["ref"]]
      and comp_value.get(BYROLE["R_SD_CS"]["ref"]) == "100R" and pin_net("J_SD", "1") == "SD_CS",
      "PG6 (CN10-13) must be N_SD_CS, 100R to SD_CS on J_SD pin 1")
# 2026-12-30 (Owner via Wags, 12:36): display DC on PF11 (CN9-11), RST on PC7 (CN7-11, D21), each through its 100R;
# V2.4 (MainBoardPinSwap, 2027-01-01; waits for the Owner via Wags and Firmware): display DC moves to PB1 (CN9-7), so
# M_PACK can take PF11 (an FT_a ADC pin);
# PE4 (CN9-16) and PE3 (CN9-22) NC; port E is reserved for the M4 and the safety lines, so no display or SD line on it
def _nc(n_):
    return n_ is None or n_.startswith("unconnected-")


def _r100(a_, b_):
    rs_ = res(a_, b_)
    return len(rs_) == 1 and comp_value.get(rs_[0]) == "100R"


check(_zio_nets[("CN9", 7)] == "N_DISP_DC" and _r100("N_DISP_DC", "DISP_DC") and pin_net("J_DISP", "5") == "DISP_DC",
      "PB1 (CN9-7) must be N_DISP_DC, 100R to DISP_DC on J_DISP pin 5")
# V2.4 (MainBoardPinSwap; Research/2027-01-01-NucleoBackPowerAndPinRatings.md): the two always-live analog senses
# (M_MB from MOTOR_BUS, M_PACK from the pack divider) must land only on FT ADC pins. A TT pin (PB1, PA4, PA5, PC2_C,
# PC3_C) has a protection diode to VDD (RM0399 Rev 5 Fig. 76), so a live divider injects into an unpowered H7; an FT
# pin has none (Fig. 77). Pin types: DS12919 Rev 3 Table 8; Zio contacts: UM2408 Rev 6 Table 17. An independent copy
# of every Zio contact that reaches an H7 ADC input; a contact not listed here fails.
ZIO_ADC_TYPE = {("CN9", 3): ("PC0", "FT_a"), ("CN9", 11): ("PF11", "FT_a"), ("CN9", 7): ("PB1", "TT_a"),
                ("CN9", 5): ("PC3_C", "TT_a"), ("CN9", 9): ("PC2_C", "TT_a"), ("CN9", 1): ("PA3", "FT_ha"),
                ("CN9", 19): ("PF14", "FT_fha"), ("CN9", 24): ("PF8", "FT_ha"), ("CN9", 26): ("PF7", "FT_ha"),
                ("CN9", 28): ("PF9", "FT_ha"), ("CN7", 10): ("PA5", "TT_ha"), ("CN7", 12): ("PA6", "FT_a"),
                ("CN7", 17): ("PA4", "TT_a"), ("CN10", 7): ("PF6", "FT_ha"), ("CN10", 9): ("PF10", "FT_ha"),
                ("CN10", 11): ("PA2", "FT_a"), ("CN10", 29): ("PA0", "FT_a"), ("CN10", 31): ("PB0", "FT_a")}
for an_ in ("M_MB", "M_PACK"):
    at_ = sorted(k_ for k_, n_ in _zio_nets.items() if n_ == an_)
    check(bool(at_) and all(ZIO_ADC_TYPE.get(k_, ("?", "?"))[1] in ("FT_a", "FT_ha", "FT_fha") for k_ in at_),
          "%s must land only on FT ADC pins (no diode to VDD): it's on %s" % (
              an_, ", ".join("%s-%d (%s, %s)" % (k_ + ZIO_ADC_TYPE.get(k_, ("not an ADC pin", "?"))) for k_ in at_)
              or "no Zio contact"))
check(_zio_nets[("CN7", 11)] == "N_DISP_RST" and _r100("N_DISP_RST", "DISP_RST") and pin_net("J_DISP", "4") == "DISP_RST",
      "PC7 (CN7-11) must be N_DISP_RST, 100R to DISP_RST on J_DISP pin 4")
check(_nc(_zio_nets[("CN9", 16)]) and _nc(_zio_nets[("CN9", 22)]),
      "PE4 (CN9-16) and PE3 (CN9-22) must be NC (port E is reserved for the M4 and the safety lines)")
# UM2408 Rev 6 Table 17 (CN9/CN10 pinout): every Zio contact on port E
PORT_E_ZIO = {("CN9", 14): "PE2", ("CN9", 15): "PE9", ("CN9", 16): "PE4", ("CN9", 18): "PE5", ("CN9", 20): "PE6",
              ("CN9", 22): "PE3", ("CN10", 6): "PE11", ("CN10", 8): "PE14", ("CN10", 10): "PE13", ("CN10", 18): "PE8",
              ("CN10", 20): "PE7", ("CN10", 24): "PE10", ("CN10", 25): "PE2", ("CN10", 26): "PE12", ("CN10", 28): "PE6",
              ("CN10", 30): "PE15", ("CN10", 33): "PE0"}
_disp_ = ("N_DISP_", "N_SD_", "N_SPI3_")
for k_, pe_ in sorted(PORT_E_ZIO.items()):
    n_ = _zio_nets.get(k_)
    check(not (n_ or "").startswith(_disp_), "%s-%d (%s) carries %s: no display or SD line on port E" % (k_[0], k_[1], pe_, n_))
check([pin_net("J_SD", str(k)) for k in range(1, 5)] == ["SD_CS", "DISP_MOSI", "DISP_MISO", "DISP_SCK"]
      and _nc(pin_net("J_SD", "5")) and pin_net("J_SD", "6") is None,
      "J_SD must be the 1x5 SD order: SD_CS, MOSI, MISO, SCK, NC")
check([pin_net("J_DISP", str(k)) for k in range(1, 10)] ==
      ["5V_DISP", "GND", "DISP_CS", "DISP_RST", "DISP_DC", "DISP_MOSI", "DISP_SCK", "DISP_BL", "DISP_MISO_L"]
      and pin_net("J_DISP", "10") is None,
      "J_DISP must be the 1x9 generic SPI display order: 5V_DISP, GND, CS, RST, DC, MOSI, SCK, BL, MISO_L")
check([pin_net("J_TFT", str(k)) for k in range(1, 9)] ==
      ["3V3_PERIPH", "GND", "TFT_CS", "TFT_RST", "TFT_DC", "TFT_MOSI", "TFT_SCK", "TFT_BL_OUT"],
      "J_TFT must be the generic SPI display order: 3V3_PERIPH, GND, CS, RST, DC, MOSI, SCK, BL")
check(bool(res("N_I2C4_SCL", "EXP_I2C4_SCL")) and bool(res("N_I2C4_SDA", "EXP_I2C4_SDA")), "I2C4 needs its 100R series")
# MainBoardNucleo (Firmware, mode A kept): every shared line has exactly one source, through a 3-pad A/B pair
for name_ in ("R_HB", "LNK_PWML", "LNK_PWMR", "LNK_SDA", "LNK_SCL", "LNK_SDAPU", "LNK_SCLPU", "LNK_KALLOW", "LNK_E14",
              "LNK_STRAP", "LNK_STRPU", "LNK_ID"):
    check(name_ in links and set(links[name_]) == {"A", "B"}, "%s: needs an A/B either/or pair" % name_)

# MainBoardOptoInputs (2026-12-31; the Owner said yes through Wags; ElectricalTeam Research/2026-12-30-OptoInputReview.md
# with the checker's fixes): five external contact inputs through an LTV-817S. Each channel must be
#   rail -> 330R -> BAS416 (reverse guard, cathode to the LED) -> LED (pin 1 A, pin 2 K) -> the cable pin, contact to GND;
#   the cable pin carries only the LED, the connector and a 100 nF / ESD part to GND (nothing bypasses the opto);
#   output 10k (dark-current margin), the pull on the same rail as the LED;
#   and, the fail-safe direction: with NO LED current (dead LED, worn CTR, open wire, unplugged) the output reads the
#   channel's SAFE state. Common emitter (E on GND, C = output) with a pull-up reads HIGH dark; an emitter follower
#   (C on the rail, E = output) with a pull-down reads LOW dark.
OPTO_IN = [   # name, opto role, guard role, rail, cable net, cable pin, return pin, output net, safe dark reading, meaning
    ("ESTOP_SENSE", "U_ES_OPTO", "D_ES_RV", "3V3_PERIPH", "ESTOP_SNS_RAW", ("J_STOP", "5"), ("J_STOP", "6"),
     "ESTOP_SENSE", "HIGH", "pressed"),
    ("Start", "U_ST_OPTO", "D_ST_RV", "3V3", "START_SUP", ("J_STOP", "8"), ("J_STOP", "7"), "START_RAW", "LOW",
     "no Start"),
    ("Start sense", "U_SS_OPTO", "D_SS_RV", "3V3", "START_SUP2", ("J_START_SENSE", "1"), ("J_START_SENSE", "2"),
     "START_RAW2", "LOW", "no Start"),
    ("bumper 1", "U_BUMP1_OPTO", "D_BUMP1_RV", "MOD_3V3", "BUMP1_IN", ("J_BUMP1", "1"), ("J_BUMP1", "2"), "N_BUMP1",
     "HIGH", "hit"),
    ("bumper 2", "U_BUMP2_OPTO", "D_BUMP2_RV", "MOD_3V3", "BUMP2_IN", ("J_BUMP2", "1"), ("J_BUMP2", "2"), "N_BUMP2",
     "HIGH", "hit"),
]
for (nm_, u_, d_, rail_, cab_, cpin_, rpin_, out_, safe_, mean_) in OPTO_IN:
    up_ = BYROLE.get(u_)
    check(up_ is not None and not up_["dnp"] and comp_value.get(up_["ref"], "").startswith("LTV-817S")
          and up_["fp"] == "Package_DIP:SMDIP-4_W9.53mm", "%s: needs a fitted LTV-817S (%s)" % (nm_, u_))
    if up_ is None:
        continue
    a_, k_, e_, c_ = (pin_net(u_, x) for x in ("1", "2", "3", "4"))
    check(k_ == cab_ and pin_net(*cpin_) == cab_ and pin_net(*rpin_) == "GND",
          "%s: the LED's cathode must be the cable pin %s-%s (%s), its contact returning on %s-%s (GND)"
          % (nm_, cpin_[0], cpin_[1], cab_, rpin_[0], rpin_[1]))
    others_ = [(r_, pn_) for r_, pn_ in members.get(cab_, ()) if (r_, pn_) not in
               {(up_["ref"], "2"), (BYROLE[cpin_[0]]["ref"], cpin_[1])}]
    caps_ = [r_ for r_, pn_ in others_ if BYREF[r_]["lib"] in ("Device:C", "Device:D_TVS") and not BYREF[r_]["dnp"]
             and "GND" in {got.get((r_, "1")), got.get((r_, "2"))}]
    check(len(caps_) >= 1 and len(caps_) == len(others_),
          "%s: the cable pin %s must carry only the LED, the connector and a 100 nF / ESD part to GND (got %s)"
          % (nm_, cab_, sorted(r_ for r_, _ in others_)))
    dp_ = BYROLE.get(d_)
    dk_, da_ = (pin_net(d_, "1"), pin_net(d_, "2")) if dp_ else (None, None)
    led_r_ = res(da_, rail_) if da_ else []
    check(dp_ is not None and comp_value.get(dp_["ref"], "").startswith("BAS416") and dk_ == a_ and da_ != dk_
          and {x for x in members.get(a_, ())} == {(up_["ref"], "1"), (dp_["ref"], "1")}
          and len(led_r_) == 1 and comp_value.get(led_r_[0]) == "330R"
          and len(members.get(da_, ())) == 2,
          "%s: the LED must be fed %s -> 330R -> BAS416 (reverse guard) -> LED anode, nothing else on those nodes"
          % (nm_, rail_))
    if e_ == "GND" and c_ == out_:
        form_, lit_ = "common emitter", "LOW"
    elif c_ == rail_ and e_ == out_:
        form_, lit_ = "emitter follower", "HIGH"
    else:
        form_, lit_ = "neither", None
    check(lit_ is not None, "%s: the opto output must be a common emitter (E GND, C %s) or an emitter follower "
                            "(C %s, E %s)" % (nm_, out_, rail_, out_))
    ups_ = [r_ for x_ in RAILS_ | {"MOD_3V3"} for r_ in res(out_, x_)]
    downs_ = res(out_, "GND")
    dark_ = "HIGH" if ups_ and not downs_ else "LOW" if downs_ and not ups_ else "undefined"
    check(dark_ == safe_ and lit_ != safe_,
          "%s: with no LED current (dead LED, worn CTR, open wire) %s reads %s; it must read %s (%s)"
          % (nm_, out_, dark_, safe_, mean_))
    pull_ = ups_ + downs_
    check(len(pull_) == 1 and comp_value.get(pull_[0]) == "10k"
          and (not ups_ or res(out_, rail_) == ups_),
          "%s: the output needs one 10k pull resistor (to %s or GND; the opto's dark-current margin), got %s"
          % (nm_, rail_, [(r_, comp_value.get(r_)) for r_ in pull_]))
# MainBoardOptoInputs check (Should fix 1), tightened on the re-check of a0b9da1: REMOTE_START (U501 P4 -> R_RS ->
# D_RS -> START_RAW, R_ST_PD to GND, then the RC R703 -> START_DB with C701 to GND) must reach U_START's VIH at worst
# case, every value read from the netlist. Worst case: 3V3 3.2 V; TCA9534 VOH drop 13 mV (<= 50 ohm, TI-TCA9534 p.6);
# BAS416 VF 0.9 V max at 1 mA (Datasheets/Nexperia-BAS416-viaLCSC.pdf, printed p.3, "3 / 10"); R_ST_PD -1.5 %, R_RS
# and the RC resistor +1.5 %; U701 input leakage 1 uA through the RC resistor (SCES586E); the RC cap +10 %. VIH 2.0 V
# (SCES586E p.4). Margin (coordinator): START_RAW >= 2.10 V worst, and START_DB past VIH within 80 ms (Firmware holds
# REMOTE_START 100 ms). The old 1k R_RS (2.06 V, ~95 ms) fails both.
import math  # noqa: E402
RS_V_MIN, RS_T_MAX = 2.10, 0.080


def _ohms(v_):
    v_ = (v_ or "").split()[0] if v_ else ""
    mult = {"R": 1, "k": 1e3, "M": 1e6}
    for k_, m_ in mult.items():
        if k_ in v_:
            a_, _, b_ = v_.partition(k_)
            try:
                return float(a_ if "." in a_ or not b_ else a_ + "." + b_) * m_   # 4.7k, 10k, 4k7
            except ValueError:
                return None
    try:
        return float(v_)
    except ValueError:
        return None


def _farads(v_):
    """'2.2uF X7R 10V' -> 2.2e-6; '100nF' -> 1e-7; '4u7' -> 4.7e-6. None if unreadable."""
    v_ = ((v_ or "").split() or [""])[0].replace("\u00b5", "u").rstrip("F")
    for k_, m_ in (("p", 1e-12), ("n", 1e-9), ("u", 1e-6), ("m", 1e-3)):
        if k_ in v_:
            a_, _, b_ = v_.partition(k_)
            try:
                return float(a_ if "." in a_ or not b_ else a_ + "." + b_) * m_
            except ValueError:
                return None
    return None


_rs, _pd = BYROLE["R_RS"]["ref"], BYROLE["R_ST_PD"]["ref"]
_rrs, _rpd = _ohms(comp_value.get(_rs)), _ohms(comp_value.get(_pd))
_rcr, _rcc = res("START_RAW", "START_DB"), two_terminal("Device:C", "START_DB", "GND")
_rdb = _ohms(comp_value.get(_rcr[0])) if len(_rcr) == 1 else None
_cdb = sum(_farads(comp_value.get(c_)) or float("nan") for c_ in _rcc) if _rcc else None
check(pin_net("R_RS", "1") == "REMOTE_START" and pin_net("R_RS", "2") == "RS_D" and pin_net("D_RS", "2") == "RS_D"
      and pin_net("D_RS", "1") == "START_RAW" and {pin_net("R_ST_PD", "1"), pin_net("R_ST_PD", "2")} == {"START_RAW", "GND"}
      and _rrs and _rpd, "REMOTE_START path: U501 P4 -> R_RS -> D_RS -> START_RAW, R_ST_PD to GND")
check(bool(_rdb) and bool(_cdb) and _cdb == _cdb,
      "REMOTE_START RC: need one readable resistor START_RAW -> START_DB and readable caps START_DB -> GND, got %s / %s"
      % ([(r_, comp_value.get(r_)) for r_ in _rcr], [(c_, comp_value.get(c_)) for c_ in _rcc]))
if _rrs and _rpd and _rdb and _cdb and _cdb == _cdb:
    _rs_w, _pd_w, _rdb_w, _cdb_w = _rrs * 1.015, _rpd * 0.985, _rdb * 1.015, _cdb * 1.1
    _v_rs = (3.2 - 0.013 - 0.9) * _pd_w / (_pd_w + _rs_w) - 1e-6 * _rdb_w
    check(_v_rs >= RS_V_MIN, "REMOTE_START worst case: START_RAW %.2f V is below %.2f V (U_START's VIH 2.0 V + margin; "
          "R_RS %s, R_ST_PD %s)" % (_v_rs, RS_V_MIN, comp_value.get(_rs), comp_value.get(_pd)))
    if _v_rs > 2.0:
        _tau = (_rdb_w + _rs_w * _pd_w / (_rs_w + _pd_w)) * _cdb_w
        _t_rs = -_tau * math.log(1 - 2.0 / _v_rs)
        check(_t_rs <= RS_T_MAX, "REMOTE_START worst case: START_DB crosses VIH after %.0f ms, past %.0f ms (Firmware "
              "holds 100 ms; RC %s / %s)" % (_t_rs * 1e3, RS_T_MAX * 1e3, comp_value.get(_rcr[0]),
                                            " + ".join(comp_value.get(c_) for c_ in _rcc)))
# Re-check of a0b9da1 and its follow-ups (the lead): every PTC that sees the pack must be rated >= 60 V. The pack is
# 29.4 V, and the SMCJ33A / SMBJ33A let more through (clamp ~53 V); a tripped PTC carries the whole of it. Ratings come
# only from a datasheet on file, by the LCSC code bought; a code not in this table fails, so a swap has to bring its
# rating here. F_SAFETY must also take a hard J_STOP short from the pack: max fault current >= 40 A.
# MainBoardOptoInputs 6 (re-check of 7732b9b): the fuses are found from the NETLIST, not a list: every F-part with a
# pin on PACK_PROT, MOTOR_BUS or MOTOR_BUS_IN. The floor is 60 V, except where PTC_V_FLOOR names a lower one, with
# its reason. Max fault current is pinned only for F_SAFETY (the others are listed in the report: F1501 is 10 A).
# MainBoardOptoInputs 7: F103 is now a one-time fuse (not a PTC); the voltage rule still holds it (>= 60 V).
#   code: (Vmax, Imax fault, source)
PTC_RATING = {"C56705121": (60, 10, "LUTE 1812L100/60GRW, Datasheets/LUTE-1812L-viaLCSC.pdf"),
              "C960026": (30, 40, "BHFUSE BSMD1812-200-30V, LCSC listing"),
              "C48985875": (30, None, "LUTE 1812L300/30GR, LCSC listing"),
              "C3202936": (60, 100, "Bel Fuse 0ZCF0100AF2A, Datasheets/BelFuse-0ZCF-viaLCSC.pdf p.1"),
              "C18198350": (60, 40, "LUTE 2920L100/60GRL, Datasheets/LUTE-2920L-viaLCSC.pdf"),
              "C49326266": (60, 40, "LUTE 2920L200/60GR, Datasheets/LUTE-2920L-viaLCSC.pdf"),
              "C41414038": (60, 50, "LUTE 2512L100/60QR, Datasheets/LUTE-2512L-viaLCSC.pdf p.1"),
              "C20608683": (60, 40, "LUTE 1812L020/60GR, Datasheets/LUTE-1812L020-viaLCSC.pdf p.2"),
              "C19723490": (48, 40, "LUTE 1812L110/48QR, Datasheets/LUTE-1812L020-viaLCSC.pdf p.3 (the family table)"),
              # MainBoardOptoInputs 7: a one-time fuse not at LCSC, keyed by its MPN (found in the LCSC field's text)
              "0679L2000": (125, None, "Bel Fuse 0679L2000, Datasheets/BelFuse-0679L-Series.pdf p.1")}
# MainBoardOptoInputs 7 (the lead's call on item 72): F_MBUS is a one-time fuse that must clear a board-side short fed
# by the pack through the closed contactor: DC breaking capacity >= 1 kA. code: (A DC, at V DC, source). EST: Bel's
# 10 kA at 86 V DC is taken to cover 29.4 V (a fuse clears more easily at a lower voltage; the sheet has no 29 V figure).
FUSE_BREAK = {"0679L2000": (10000, 86, "Bel Fuse 0679L2000, BelFuse-0679L-Series.pdf p.1 (250 mA-10 A: 10,000 A DC at 86 V)")}
F_MBUS_BREAK_MIN = 1000
PTC_NETS = {"PACK_PROT", "MOTOR_BUS", "MOTOR_BUS_IN"}
PTC_V_DEFAULT, F_SAFETY_IMAX_MIN = 60, 40
# role: (floor V, why). F_SENS (the sensor feed, not the safety chain): above the SMCJ33A's 40.6 V VBR max, so it
# only sees more than its 48 V during a clamped surge (the checker's call on 7732b9b)
PTC_V_FLOOR = {"F_SENS": (41, "above the SMCJ33A's 40.6 V VBR max; not on the safety chain")}
PTC_MUST_FIND = ["F_SAFETY", "F_PRE", "F_MBUS", "PTC_DIS", "F_TRK", "F_MOD", "F_SENS"]
_lcsc_field = {}
for c_ in findall(find(root, "components"), "comp"):
    for f_ in findall(find(c_, "fields"), "field"):
        if find(f_, "name")[1] == "LCSC" and len(f_) > 2:
            _lcsc_field[find(c_, "ref")[1]] = str(f_[2])
_ptc_refs = sorted({ref for (ref, pn), n in got.items() if ref.startswith("F") and n in PTC_NETS},
                   key=lambda r_: (len(r_), r_))
_role_of = {p_["ref"]: p_["role"] for p_ in design.PARTS}
for role_ in PTC_MUST_FIND:     # a renamed net would otherwise empty the rule quietly
    check(BYROLE[role_]["ref"] in _ptc_refs, "PTC rule: %s (%s) not found on %s; the rule finds fuses by net"
          % (role_, BYROLE[role_]["ref"], "/".join(sorted(PTC_NETS))))
for _f in _ptc_refs:
    role_ = _role_of.get(_f) or "fuse"
    _txt = _lcsc_field.get(_f, "")
    _code = (_txt.split() or [""])[0]
    if not re.match(r"^C\d+$", _code):    # not an LCSC code: look for a known MPN in the text
        _code = next((k_ for k_ in PTC_RATING if not k_.startswith("C") and k_ in _txt), _code)
    _fv = PTC_RATING.get(_code, (None, None, "no datasheet rating on file"))
    _vmin, _why = PTC_V_FLOOR.get(role_, (PTC_V_DEFAULT, "pack 29.4 V + TVS clamp"))
    check(_fv[0] is not None and _fv[0] >= _vmin,
          "%s %s (%s): rated %s V, must be >= %d V (%s; %s)"
          % (role_, _f, _code or "no LCSC code", _fv[0], _vmin, _why, _fv[2]))
    if role_ == "F_SAFETY":
        check(_fv[1] is not None and _fv[1] >= F_SAFETY_IMAX_MIN,
              "%s %s (%s): max fault current %s A, must be >= %d A (a hard J_STOP short from the pack; %s)"
              % (role_, _f, _code or "no LCSC code", _fv[1], F_SAFETY_IMAX_MIN, _fv[2]))
    if role_ == "F_MBUS":
        _br = FUSE_BREAK.get(_code, (None, None, "no breaking-capacity figure on file (a PTC has none)"))
        check(_br[0] is not None and _br[0] >= F_MBUS_BREAK_MIN,
              "%s %s (%s): breaking capacity %s A DC, must be >= %d A DC (a board-side short fed by the pack through "
              "the closed contactor; %s)" % (role_, _f, _code or "no LCSC code", _br[0], F_MBUS_BREAK_MIN, _br[2]))
print("PTC rule: %d fuses on %s: %s" % (len(_ptc_refs), "/".join(sorted(PTC_NETS)), " ".join(_ptc_refs)))

# MainBoardOptoInputs 6 (re-check of 7732b9b, must-fix 1): every Power net must match a Power netclass pattern in the
# .kicad_pro, by its FULL netlist name (KiCad matches the whole name; a global net has no sheet path). Otherwise the
# router gives that copper default-class width and clearance. The list is layout_placement.POWER_NETS, read with ast
# (that file runs board code on import).
import ast  # noqa: E402
import fnmatch  # noqa: E402
import json  # noqa: E402
POWER_NETS = next(ast.literal_eval(n_.value) for n_ in ast.parse(open(os.path.join(HERE, "layout_placement.py")).read()).body
                  if isinstance(n_, ast.Assign) and getattr(n_.targets[0], "id", "") == "POWER_NETS")
_pro = json.load(open(os.path.join(os.path.dirname(HERE), "RobotBoardV1.kicad_pro")))
_pow_pat = [d_["pattern"] for d_ in _pro["net_settings"].get("netclass_patterns", []) if d_["netclass"] == "Power"]
_full = {}
for net_ in findall(find(root, "nets"), "net"):
    _nm = find(net_, "name")[1]
    _cl = find(net_, "class")
    _full.setdefault(_nm.split("/")[-1], []).append((_nm, _cl[1] if _cl else None))
for n_ in POWER_NETS:
    for fn_, cl_ in _full.get(n_, [(None, None)]):
        check(fn_ is not None and any(fnmatch.fnmatchcase(fn_, pt_) for pt_ in _pow_pat),
              "NETCLASS: %s (netlist name %r) matches no Power pattern in RobotBoardV1.kicad_pro: the router would "
              "give it default-class width and clearance" % (n_, fn_))
        # the export also names the class KiCad itself matched (the netlist must be exported with this .kicad_pro)
        check(cl_ in (None, "Power"), "NETCLASS: %s exports as class %r, not Power (KiCad's own match)" % (n_, cl_))
# MainBoardMerge5 1b: the same for the off-board 24 V field inputs (layout_placement.FIELD_NETS) and Field24, whose
# 0.25 mm clearance the router (route_board FIELD_FULL) and DRC both take from the .kicad_pro
FIELD_NETS = next(ast.literal_eval(n_.value) for n_ in ast.parse(open(os.path.join(HERE, "layout_placement.py")).read()).body
                  if isinstance(n_, ast.Assign) and getattr(n_.targets[0], "id", "") == "FIELD_NETS")
_fld_pat = [d_["pattern"] for d_ in _pro["net_settings"].get("netclass_patterns", []) if d_["netclass"] == "Field24"]
_fld_cls = [c_ for c_ in _pro["net_settings"]["classes"] if c_["name"] == "Field24"]
check(len(_fld_cls) == 1 and _fld_cls[0]["clearance"] >= 0.25 - 1e-9,
      "NETCLASS: RobotBoardV1.kicad_pro needs one Field24 class with clearance >= 0.25 mm")
for n_ in FIELD_NETS:
    for fn_, cl_ in _full.get(n_, [(None, None)]):
        check(fn_ is not None and any(fnmatch.fnmatchcase(fn_, pt_) for pt_ in _fld_pat),
              "NETCLASS: %s (netlist name %r) matches no Field24 pattern in RobotBoardV1.kicad_pro" % (n_, fn_))
        check(cl_ in (None, "Field24"), "NETCLASS: %s exports as class %r, not Field24 (KiCad's own match)" % (n_, cl_))
print("structure: %d checks" % nstruct)

# ---------------------------------------------------------------- Draft11: every pad on a net; pin-map audit
import pin_audit  # noqa: E402
FPDIR = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
_fpcache = {}


def fp_pads(fp):
    """Numbered copper pads of a stock footprint (paste-only, unnumbered and unplated mechanical pads left out)."""
    if fp not in _fpcache:
        lib, name = fp.split(":", 1)
        d_ = os.path.dirname(HERE) if lib == "RobotBoardV1" else FPDIR   # MainBoardNucleo fix pass: project library
        r = parse(open(os.path.join(d_, lib + ".pretty", name + ".kicad_mod")).read())[0]
        pads = set()
        for pd in findall(r, "pad"):
            layers = " ".join(str(x) for x in find(pd, "layers")[1:])
            if pd[1] and str(pd[2]) != "np_thru_hole" and "Cu" in layers:
                pads.add(str(pd[1]))
        _fpcache[fp] = pads
    return _fpcache[fp]


comp = {}                                  # ref -> (footprint, lib id) from the NETLIST
for c in findall(find(root, "components"), "comp"):
    ls = find(c, "libsource")
    comp[find(c, "ref")[1]] = (find(c, "footprint")[1], ls and "%s:%s" % (find(ls, "lib")[1], find(ls, "part")[1]))
info = {}                                  # (ref, pin) -> (pin function, pin type, net)
for net in findall(find(root, "nets"), "net"):
    name = find(net, "name")[1].split("/")[-1]
    for node in findall(net, "node"):
        pf, pt = find(node, "pinfunction"), find(node, "pintype")
        info[(find(node, "ref")[1], find(node, "pin")[1])] = (pf[1] if pf else "", pt[1] if pt else "", name)
npad = nc_used = 0
nc_hit = set()
for ref in sorted(comp):
    fp, lib = comp[ref]
    pads = fp_pads(fp)
    for pin in sorted(k[1] for k in info if k[0] == ref):
        if pin not in pads:
            check(False, "PAD: %s pin %s has no pad on %s" % (ref, pin, fp))
    for pad in sorted(pads):
        npad += 1
        n = info.get((ref, pad), ("", "", None))[2]
        if n and not n.startswith("unconnected-"):
            continue
        role_ = BYREF[ref]["role"] if ref in BYREF else ""
        key = (role_, pad) if (role_, pad) in pin_audit.NC else (lib, pad)
        reason = pin_audit.NC.get(key)
        if reason:
            nc_hit.add(key); nc_used += 1
        else:
            check(False, "PAD: %s pad %s (%s) has no net and isn't in the NC list" % (ref, pad, fp.split(":")[1]))
for k in sorted(set(pin_audit.NC) - nc_hit):
    check(False, "PAD: NC list entry %s pad %s matches no unconnected pad (stale)" % k)
print("pads: %d footprint pads, %d on the explicit NC list" % (npad, nc_used))
# MainBoardNucleo fix pass (checker must-fix 3): every A/B pair is ONE 3-pad footprint, so both sides can't be fitted
# Fix 2 (re-check S1): and the footprint variant must be the build mode's (paste and origin on the fitted position)
for L_ in design.LINK3S:
    check(comp.get(L_["ref"], ("", ""))[0] == design.MODELINK_FP,
          "%s (%s): an A/B mode-link pair must be one 3-pad footprint, the mode-%s variant (%s)"
          % (L_["ref"], L_["name"], design.BUILD_MODE, design.MODELINK_FP))
# Fix 2 (re-check must-fix 2): no fitted part with an unknown LCSC code unless it's on design.LCSC_TO_FIND
lcsc_unknown = 0
for c in findall(find(root, "components"), "comp"):
    ref = find(c, "ref")[1]
    if ref.startswith(("TP", "H")) or ref not in BYREF or BYREF[ref]["dnp"] or BYREF[ref].get("nobom"):
        continue
    fl_ = {find(f, "name")[1]: (f[2] if len(f) > 2 else "") for f in findall(find(c, "fields"), "field")}
    code_ = str(fl_.get("LCSC", "")).strip()
    if not code_ or code_.lower().startswith("unknown"):
        lcsc_unknown += 1
        check((find(c, "value")[1], find(c, "footprint")[1]) in design.LCSC_TO_FIND,
              "%s %s: fitted with an unknown LCSC code, and not on the known still-to-find list (design.LCSC_TO_FIND)"
              % (ref, find(c, "value")[1]))
print("lcsc: %d fitted parts with a code still to find (known still-to-find list: %d lines)"
      % (lcsc_unknown, len(design.LCSC_TO_FIND)))
for L_ in design.LINK3S:
    for r_ in (L_["role_a"], L_["role_b"]):
        check(not [q for q in design.PARTS if q["role"] == r_ and "phys" not in q],
              "%s exists as its own part: it must be a side of %s's 3-pad footprint" % (r_, L_["ref"]))


def canon(x):
    x = x.replace("~{", "").replace("{", "").replace("}", "").replace("_", "").upper()
    return pin_audit.ALIAS.get(x, x)


naudit = 0
covered = {}
for e in pin_audit.AUDIT:
    refs = [p["ref"] for p in design.PARTS if pin_audit.selected(e, p)]
    check(bool(refs), "AUDIT: row %s selects no part" % e["sel"])
    for ref in refs:
        covered.setdefault(ref, []).append(e["package"])
        fp, lib = comp[ref]
        if "footprint" in e:
            check(fp.split(":")[1] == e["footprint"], "AUDIT: %s footprint %s, the %s package needs %s" % (
                ref, fp.split(":")[1], e["package"], e["footprint"]))
        check(set(e["pads"]) == fp_pads(fp), "AUDIT: %s pads %s on %s, table says %s" % (
            ref, sorted(fp_pads(fp)), fp.split(":")[1], sorted(e["pads"])))
        for pad, want in e["pads"].items():
            naudit += 1
            fn, pt, n = info.get((ref, pad), ("", "", None))
            if fn.endswith("_" + pad):
                fn = fn[:-len(pad) - 1]
            if want.startswith("="):
                ok = (n or "").startswith("unconnected-") if want == "=NC" else n == want[1:]
                check(ok, "AUDIT: %s pad %s is on %s, datasheet table says %s" % (ref, pad, n, want[1:]))
            elif ":" in want:
                check(fn == "" and pt.replace("+no_connect", "") == want.split(":")[1],   # KiCad adds +no_connect
                                                                                          # to a pin left open
                      "AUDIT: %s pad %s is a %s pin %r, table says %s" % (ref, pad, pt, fn, want))
            else:
                check(canon(fn) == canon(want), "AUDIT: %s pad %s is symbol pin %r, datasheet says %s" % (
                    ref, pad, fn, want))
for p_ in design.PARTS:
    if pin_audit.in_scope(p_):
        check(p_["ref"] in covered, "AUDIT: %s (%s, %s) is in scope but not in the audit table" % (
            p_["ref"], p_["value"], p_["fp"].split(":")[1]))
    check(len(covered.get(p_["ref"], [])) <= 1, "AUDIT: %s is in more than one row" % p_["ref"])
print("pin-map audit: %d rows, %d parts, %d pads compared" % (len(pin_audit.AUDIT), len(covered), naudit))
print("checked %d parts, %d nets: %d problems" % (N_PHYS, len(nets_design), bad))
sys.exit(1 if bad else 0)
