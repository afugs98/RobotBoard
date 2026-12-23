#!/usr/bin/env python3
"""Layout2 thermal cases by superposition (Draft6, paired high sides, ASSUMED H2b).

Run (system python3, after thermal_model.py has printed its BASIS lines for both drive modes):
  python3 thermal_cases.py basis_hs1.out basis_hs2.out [out.json]
thermal_model.py's network is linear in the losses, so each loss group's unit-watt response (basis=1) times that
group's watts, summed, gives every temperature for any current and duty. Losses: the FET package report's model
(Tools/Thermal/fetpkg-thermal-2026-12-23.py, loss()), generalised to N_HS dies: each die's RDS(on) is iterated with
its own junction temperature on the datasheet's normalised curve (25/100/125 C points; linear past 125, EST).
Heatsink: the model's isothermal 2.0 K/W sink; the 2.5 K/W case adds (total watts x 0.5 K/W) to every node (exact for
an isothermal sink, apart from the model's tiny top-surface leak, which makes it very slightly conservative).
A5 DECIDED (Owner, 2026-12-23): 30-35 A continuous per wheel, 60 A peaks for up to about 2 s. Design case: 35 A at 95 %
duty in 40 C air; then 60 A for 2 s from that steady state. The 2 s step is bounded, not simulated: the heatsink
(time constant minutes) is held at its 35 A temperature, and every junction rises by the extra watts times its full
steady-state resistance ABOVE THE HEATSINK (the basis runs give it per loss group). The true 2 s rise is lower, since
the copper and FR4 haven't settled in 2 s, so the bound is conservative.
Writes ThermalLayout2.json (summary lines read by design_calcs.py section 12)."""
import json
import os
import sys

AMB = 40.0                      # C, the lead's case
TJ_MAX = 125.0                  # C, Firmware's limit for sustained high duty (lead)
V, F_PWM = 29.4, 20e3
I_SRC, I_SNK = 0.150, 0.300     # DRV8701 IDRIVE 68k to AVDD (Table 5 p20)
T_DEAD, VF = 0.79e-6, 0.85      # the FET package report / design_calcs dead-time diode term (EST)
N_HS = 2
HS = dict(R=2.4e-3, f100=1.42, f125=1.61, Qsw=10.5e-9)    # NTMFS5C628NL p2 (max RDS(on), Qgs2 + Qgd); curve EST
LS = dict(R=0.75e-3, f100=1.35, f125=1.49, Qrr=144e-9, Qoss=227e-9)   # IPT007N06N Rev 2.3 p4-5, Diagram 9
R_SHUNT, R_BUS, P_DRV = 1e-3, 1e-3 / 3, 0.6


def rfac(p, T):
    a, b = p["f100"], p["f125"]
    if T <= 100:
        return 1 + (a - 1) * (T - 25) / 75
    return a + (b - a) * (T - 100) / 25


def losses(I, D, t_hs, t_lssw, t_lson):
    sw = D < 0.999
    p_sw = 0.5 * V * I * F_PWM * (N_HS * HS["Qsw"]) * (1 / I_SRC + 1 / I_SNK) if sw else 0.0
    p_rec = (LS["Qrr"] + LS["Qoss"]) * V * F_PWM if sw else 0.0
    hs_die = D * (I / N_HS) ** 2 * HS["R"] * rfac(HS, t_hs) + (p_sw + p_rec) / N_HS
    lssw = (1 - D) * I * I * LS["R"] * rfac(LS, t_lssw) + (VF * I * T_DEAD * F_PWM if sw else 0.0)
    lson = I * I * LS["R"] * rfac(LS, t_lson)
    # per unit of each basis group: hs = each PWMing die, lssw / lson / shunt / drv = each wheel's part, bus = total
    return dict(hs=hs_die, lssw=lssw, lson=lson, shunt=D * I * I * R_SHUNT, bus=(2 * D * I) ** 2 * R_BUS, drv=P_DRV)


COUNT = dict(hs=2 * N_HS, lssw=2, lson=2, shunt=2, bus=1, drv=2)      # parts per board in each group


def load(path):
    for line in open(path):
        if line.startswith("BASIS "):
            return json.loads(line[6:])
    raise SystemExit("no BASIS line in " + path)


def pair_coupling(b):
    """The model's die-to-partner coupling over the heatsink, K/W (from the basis run's 1 W-in-one-die solve)."""
    m = b["mutual"]
    return max(v - m["hs"] for q, v in m["junc"].items() if q != m["die"])


MUT = 0.0     # K/W pair coupling to assume instead of the model's (0 = the model's own); main() sets 3.5


def solve(b, I, D, r_hs=2.0):
    """Temperatures (C) at 40 C air: junctions, heatsink, probes; iterated on RDS(on)."""
    roles = {}
    leg_hs = [q for q in b["junc"]["hs"] if b["junc"]["hs"][q] > 0]
    t = {"hs": 100.0, "lssw": 100.0, "lson": 100.0}
    for _ in range(8):
        P = losses(I, D, t["hs"], t["lssw"], t["lson"])
        ptot = sum(P[g] * COUNT[g] for g in P)
        extra = ptot * (r_hs - 2.0)
        junc = {q: AMB + extra + sum(P[g] * b["junc"][g][q] for g in P) for q in b["junc"]["hs"]}
        if MUT:      # the FET package report's 3-3.5 K/W pair coupling, where the model shows less
            for q in sorted(b["junc"]["hs"], key=lambda q_: -b["junc"]["hs"][q_])[:2 * N_HS]:
                junc[q] += max(0.0, MUT - pair_coupling(b)) * P["hs"]
        hs_t = AMB + extra + sum(P[g] * b["hs"][g] for g in P)
        probes = {k: AMB + extra + sum(P[g] * b["probes"][g][k] for g in P) for k in b["probes"]["hs"]}
        # role temperatures for the next RDS(on) pass: the hottest die in each role
        hs_dies = sorted(b["junc"]["hs"], key=lambda q: -b["junc"]["hs"][q])[:2 * N_HS]
        lssw = sorted(b["junc"]["lssw"], key=lambda q: -b["junc"]["lssw"][q])[:2]
        lson = sorted(b["junc"]["lson"], key=lambda q: -b["junc"]["lson"][q])[:2]
        t = {"hs": max(junc[q] for q in hs_dies), "lssw": max(junc[q] for q in lssw),
             "lson": max(junc[q] for q in lson)}
        roles = dict(hs=hs_dies, lssw=lssw, lson=lson)
    hot = max(junc, key=junc.get)
    return dict(P=P, ptot=ptot, junc=junc, hs=hs_t, probes=probes, hot=hot, roles=roles)


def step(b, D, r_hs, i0=35.0, i1=60.0):
    """Bound on Tj after i1 for 2 s from the i0 steady state (heatsink frozen; see the docstring)."""
    s0 = solve(b, i0, D, r_hs)
    junc = dict(s0["junc"])
    for _ in range(8):     # RDS(on) at the stepped temperatures
        hs_dies, lssw, lson = s0["roles"]["hs"], s0["roles"]["lssw"], s0["roles"]["lson"]
        P1 = losses(i1, D, max(junc[q] for q in hs_dies), max(junc[q] for q in lssw), max(junc[q] for q in lson))
        P0 = s0["P"]
        junc = {q: s0["junc"][q] + sum((P1[g] - P0[g]) * (b["junc"][g][q] - b["hs"][g]) for g in P1)
                for q in s0["junc"]}
    hot = max(junc, key=junc.get)
    return dict(s0=s0, junc=junc, hot=hot, P1=P1)


def step_lines(bases, steps):
    """The simulated 60 A x 2 s step (thermal_model.py step=, drive hs1) on top of the 35 A 95 % steady state."""
    global MUT
    out = ["== A5 peak, simulated (thermal_model.py step=: implicit Euler, heat capacities EST; drive hs1, watts at "
           "the bound's temperatures, so slightly high)"]
    b = [x for x in bases if x["drive"] == "hs1"][0]
    st = steps[0]
    hist = st["hist"]
    dP = st["dP"]
    for mut in (0.0, 3.5):
        MUT = mut
        for r_hs in (2.0, 2.5):
            s0 = solve(b, 35.0, 0.95, r_hs)
            row = []
            for tt in (0.5, 1.0, 2.0):
                h = min(hist, key=lambda e: abs(e[0] - tt))
                dmut = max(0.0, mut - pair_coupling(b)) * dP["hs"] if mut else 0.0     # full coupling at once: high
                tj = {q: s0["junc"][q] + h[1][q] + (dmut if q in s0["roles"]["hs"] else 0.0) for q in h[1]}
                hot = max(tj, key=tj.get)
                row.append("%.1f s %s %.0f C" % (h[0], hot, tj[hot]))
            out.append("  %s, %.1f K/W: 35 A 95 %% steady %.0f C, then 60 A: %s" %
                       ("model coupling" if not mut else "pair %.1f K/W" % mut, r_hs, s0["junc"][s0["hot"]],
                        "; ".join(row)))
    MUT = 0.0
    # time constants from the step: fraction of each die's steady extra rise reached at 2 s, single-pole fit
    last = hist[-1]
    q = max(last[1], key=last[1].get)
    ss = sum(dP[g] * (b["junc"][g][q] - b["hs"][g]) for g in dP)     # steady rise over a frozen heatsink
    import math
    fr = last[1][q] / ss
    tau = -last[0] / math.log(1 - fr) if 0 < fr < 1 else float("nan")
    h05 = min(hist, key=lambda e: abs(e[0] - 0.5))
    fr05 = h05[1][q] / ss
    tau05 = -h05[0] / math.log(1 - fr05) if 0 < fr05 < 1 else float("nan")
    out.append("  FET area time constant (hottest die %s): %.0f %% of its over-heatsink rise by 0.5 s, %.0f %% by 2 s; "
               "single-pole fit tau %.1f s (from 0.5 s) to %.1f s (from 2 s): heating and cooling alike (linear "
               "network). Heatsink: R x C = 2.0 K/W x ~270 J/K (EST) = ~9 min. Bus necks: ~0.02 s along the copper, "
               "the board around them ~1-3 s (EST)." % (q, fr05 * 100, fr * 100, tau05, tau))
    return out


def i_limit(b, D, r_hs):
    lo, hi = 5.0, 80.0
    for _ in range(40):
        mid = (lo + hi) / 2
        s = solve(b, mid, D, r_hs)
        lo, hi = (mid, hi) if s["junc"][s["hot"]] <= TJ_MAX else (lo, mid)
    return lo


def main():
    global MUT
    bases = [load(a) for a in sys.argv[1:3]]
    all_lines, result = [], {}
    for mut in (0.0, 3.5):
        MUT = mut
        lines, res = run_cases(bases)
        tag = "model coupling" if not mut else "pair coupling %.1f K/W (FET package report)" % mut
        all_lines.append("== %s" % tag)
        all_lines += lines
        result["model" if not mut else "mut3.5"] = res
    out_path = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                                                   "ThermalLayout2.json")
    step = None
    if len(sys.argv) > 4:      # transient step run(s) of thermal_model.py (step=), replacing the bound
        step = [json.loads([l_ for l_ in open(p_) if l_.startswith("BASIS ")][0][6:])["step"] for p_ in sys.argv[4:]]
        all_lines += step_lines(bases, step)
    json.dump(dict(note="thermal_cases.py on thermal_model.py basis runs (Layout2, Draft6)", summary=all_lines,
                   result=result, step=step), open(out_path, "w"), indent=1)
    print("\n".join(all_lines))


def run_cases(bases):
    lines, cases = [], []
    lines.append("40 C air, 29.4 V, 20 kHz; 2 x NTMFS5C628NL per high side (RthJC 1.3), IPT007N06N low side (0.4);")
    lines.append("via-in-pad; heatsink 2.0 K/W (ASSUMED H1) and 2.5 K/W (conservative, lead). TEMP = NTC copper (probe).")
    for b in bases:
        for r_hs in (2.0, 2.5):
            for I, D in ((35.0, 0.95), (40.0, 0.5), (40.0, 0.95)):
                s = solve(b, I, D, r_hs)
                ntc = list(s["probes"].values())[0] if s["probes"] else float("nan")
                c = dict(drive=b["drive"], r_hs=r_hs, duty=D, I=I, hottest=s["hot"], tj=round(s["junc"][s["hot"]], 1),
                         heatsink=round(s["hs"], 1), ntc=round(ntc, 1), offset=round(s["junc"][s["hot"]] - ntc, 1),
                         watts=round(s["ptot"], 1), hs_die_w=round(s["P"]["hs"], 2),
                         junc={q: round(v, 1) for q, v in sorted(s["junc"].items())})
                cases.append(c)
                lines.append("drive %s, %.1f K/W, %.0f A %2.0f %%: hottest %s Tj %.0f C; heatsink %.0f C; NTC reads %.0f C "
                             "(junction - NTC %.0f K); board %.1f W, %.2f W per HS die"
                             % (b["drive"], r_hs, I, D * 100, s["hot"], c["tj"], c["heatsink"], c["ntc"], c["offset"],
                                c["watts"], c["hs_die_w"]))
    limits = {}
    for b in bases:
        for r_hs in (2.0, 2.5):
            il = i_limit(b, 0.95, r_hs)
            s = solve(b, il, 0.95, r_hs)
            ntc = list(s["probes"].values())[0] if s["probes"] else float("nan")
            limits["%s_%.1f" % (b["drive"], r_hs)] = dict(I=round(il, 1), ntc=round(ntc, 1), hottest=s["hot"])
            lines.append("sustained high duty (95 %%), drive %s, %.1f K/W: hottest Tj = 125 C at %.1f A per wheel "
                         "(NTC then reads %.0f C)" % (b["drive"], r_hs, il, ntc))
    steps = {}
    for b in bases:
        for r_hs in (2.0, 2.5):
            st = step(b, 0.95, r_hs)
            s0 = st["s0"]
            steps["%s_%.1f" % (b["drive"], r_hs)] = dict(tj35=round(s0["junc"][s0["hot"]], 1),
                                                       tj60_2s=round(st["junc"][st["hot"]], 1), hottest=st["hot"],
                                                       hs_die_w60=round(st["P1"]["hs"], 2))
            lines.append("A5 peak, drive %s, %.1f K/W: 35 A 95 %% steady (hottest Tj %.0f C), then 60 A for 2 s: hottest "
                         "%s <= %.0f C (bound: heatsink frozen, full over-heatsink resistance; %.2f W per HS die at 60 A)"
                         % (b["drive"], r_hs, s0["junc"][s0["hot"]], st["hot"], st["junc"][st["hot"]], st["P1"]["hs"]))
    mut = {}
    for b in bases:
        if "mutual" in b:
            m = b["mutual"]
            d = m["die"]
            ranked = sorted(((v - m["hs"], q) for q, v in m["junc"].items() if q != d), reverse=True)
            mut[d] = dict(self_kw=round(m["junc"][d], 2), over_hs_self=round(m["junc"][d] - m["hs"], 2),
                          neighbours={q: round(v, 2) for v, q in ranked[:3]}, hs=round(m["hs"], 2))
            lines.append("1 W in %s alone: its junction +%.2f K/W over air (+%.2f over the heatsink); pair/neighbour "
                         "coupling over the heatsink: %s" % (d, m["junc"][d], m["junc"][d] - m["hs"],
                                                            ", ".join("%s %.2f" % (q, v) for v, q in ranked[:3])))
    return lines, dict(cases=cases, limits=limits, steps=steps, mutual=mut)


if __name__ == "__main__":
    main()
