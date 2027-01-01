"""Worst-case numbers for the README (Draft4, extended for Draft7): timing chain, sense thresholds, comparators,
leakage; Draft7 adds precharge for the power boards, the brake-then-coast hold, the NRST stretcher against K1's
release, the low-bus and 5 V comparators, NFAULT blanking, the DAC/ADC scaling and the parked (idle) budget.

Run: python3 Scripts/design_calcs.py      (was draft3_calcs.py)
Inputs marked SRC come from Jobs/2026-12-RobotBoard/Research/DatasheetChecks-2026-12-22.md (TI SCES586E for the
'123, TI's TLV7031 product page); everything else is an ESTIMATE (TO VERIFY).
Values must match Scripts/design.py; the script prints them so a reviewer can re-derive every table.
"""
from math import log, exp

# ------------------------------------------------------------------ ASSUMPTIONS
V33 = (3.2, 3.3, 3.4)            # always-on 3V3 (min, typ, max)
VT_POS = (1.3, 1.65, 2.0)        # 74LVC1G17/2G17 positive threshold (TI-SN74LVC2G17.pdf p5 at 3.0 V: 1.3-2.0 V; typ est)
K123 = (1.0, 1.05, 1.1)          # SRC: tw 1.0-1.1 ms at 10k / 0.1 uF, 3.3 V, -40..125 C. Not given for Cext >= 1 uF
I_RC123 = 0.25e-6                # SRC: Rext/Cext pin II +-0.25 uA max
X7R = (0.75, 1.0, 1.10)          # X7R: tolerance + temperature + DC bias together
C0G = (0.95, 1.0, 1.05)
RES = (0.985, 1.0, 1.015)        # 1 % plus 100 ppm/K over -20..+70 C
CMP_VOS = 0.010                  # TLV7031 offset: SRC 8 mV max at 25 C; +2 mV for temperature (est)
I_BAS416 = 0.1e-6                # BAS416 reverse leakage at ~3 V, hot (est): charges the timers (shortens)
I_FET_RST = 0.1e-6               # Draft5 reset FET off-state leakage at <= 2 V Vds, hot (est): discharges (lengthens)
# leakage into a Schmitt RC node, A (+ = charges it faster). "real" = what a part does; "dsmax" = every
# datasheet maximum at once (LVC II +-5 uA, hot BAS416, hot FET IDSS 0.1 uA). Only the SW RC still has an LVC input.
LEAK = {"real": (-0.1e-6, 0.1e-6), "dsmax": (-5.1e-6, 5.0e-6 + I_BAS416)}
# comparator timers (TMR_RC, PW_RC): BAS416 reverse leakage charges them (+); TLV7031 input bias is pA (est)
TCA_VIH = 0.7                    # TCA9534 VIH = 0.7 x VCC
LVC_VIH = 2.0
DROP_TO_CHAINK = 0.3             # pack -> CHAIN_K / SW_24V at sense current, V (estimate)


def rc_delay(R, C, vt, vsrc, leak):
    vinf = vsrc + leak * R
    return R * C * log(vinf / (vinf - vt))


def rc_range(R, C, cap_tol, leak_case):
    lo, hi = LEAK[leak_case]
    tmin = rc_delay(R * RES[0], C * cap_tol[0], VT_POS[0], V33[2], hi)
    ttyp = rc_delay(R, C, VT_POS[1], V33[1], 0.0)
    tmax = rc_delay(R * RES[2], C * cap_tol[2], VT_POS[2], V33[0], lo)
    return tmin, ttyp, tmax


def oneshot(R, C, cap_tol):
    """tw = K R C. The Rext/Cext pin's leakage I moves the RC's source by I*R; modelled as a change of the
    ln term around an internal threshold at 1 - 1/e of VCC (so the nominal ln term is 1)."""
    out = []
    for i, sgn in ((0, +1), (1, 0), (2, -1)):
        v = V33[1]
        vth = v * (1 - 1 / 2.718281828)
        vp = v + sgn * I_RC123 * R * RES[i]
        f = log(vp / (vp - vth))
        out.append(K123[i] * R * RES[i] * C * cap_tol[i] * f)
    return tuple(out)


def ratio_timer(R, C, k, leak, leak_dis=None):
    """RC from K_BUF read by a comparator against k x K_BUF: t = RC ln(1/(1-k)). Ratio, so K_BUF cancels;
    leakage (+ charges, for the min; leak_dis discharges, for the max) and comparator offset move it.
    The Draft5 10 nF tap filters settle in < 50 ms, long before any crossing (>= 0.6 s): no effect here."""
    if leak_dis is None:
        leak_dis = I_FET_RST
    out = []
    ks = k if isinstance(k, tuple) else (k, k, k)    # Draft12: (min, typ, max) tap ratio from the divider tolerances
    for i, sgn in ((0, +1), (1, 0), (2, -1)):
        k = ks[i]
        v = V33[0]                                   # lowest K_BUF makes leakage and offset count most
        vinf = v + (leak if sgn > 0 else (-leak_dis if sgn < 0 else 0.0)) * R
        vth = k * v - sgn * CMP_VOS if sgn else k * V33[1]
        if sgn == 0:
            vinf, v = V33[1], V33[1]
        out.append(R * RES[i] * C * C0G[i] * log(vinf / (vinf - vth)))
    return tuple(out)


# ------------------------------------------------------------------ design values (= design.py)
R_DB, C_DB = 10e3, 2.2e-6          # Start debounce (R703/C701)
K1_OPERATE = (0.003, 0.006, 0.010)  # G5V-2 operate time, s (estimate)
R_PW, C_PW = 1e6, 2e-6             # PRE_WIN timer R736 / C710 + C719 (C0G), from K_BUF (Draft4: no longer a '123)
PW_A, PW_B = 1.00e6, 1.65e6        # PW_TAP divider. Draft12b: PW_B = 1.5M + 150k in series, both 0.1 % (the worst case
                                   # of two +-0.2 % parts in series is the same +-0.2 % on their sum)
K_PW = PW_B / (PW_A + PW_B)
# Draft12 (checker S4, lead decision 4): the divider tolerances now count. 0.1 % thin film: +-0.2 % over temperature
# (0.1 % + 25 ppm/K, as the bus-ready model); 1 % thick film, 100 ppm/K: +-1.5 % (1 % + 100 ppm/K x 50 K, est).
T01, T1 = 0.002, 0.015
TOL0 = {"PW_A": T01, "PW_B": T01, "TMR_A": T01, "TMR_B": T01, "TMR_C": T01}
TOLNAME = {"PW_B": "1.5M+150k", "TMR_A": "2.00M", "TMR_C": "1.21M"}
# Draft12: all three at 1 % gave 0.084 s < the lead's 0.10 s, so all stay 0.1 % (TOL = TOL0). Draft12b (lead): the
# stocked 0.1 % set, kept only if the margin is >= 0.12 s
TOL = dict(TOL0)
TOL_LABEL = "Draft12b stocked 0.1 % set: R_TMR_A 2.00M, R_TMR_B 825k, R_TMR_C 1.21M, R_PW_TAP_B 1.5M + 150k"


def kdiv(top, bot, tol):
    """(min, typ, max) of sum(bot) / (sum(top) + sum(bot)); top / bot = [(value, tolerance)]."""
    def k(st, sb):
        t = sum(v * (1 + st * e) for v, e in top); b = sum(v * (1 + sb * e) for v, e in bot)
        return b / (t + b)
    return (k(+1, -1), k(0, 0), k(-1, +1))


def tap_ratios(tol):
    pw = kdiv([(PW_A, tol["PW_A"])], [(PW_B, tol["PW_B"])], tol)
    con = kdiv([(TMR_A, tol["TMR_A"]), (TMR_B, tol["TMR_B"])], [(TMR_C, tol["TMR_C"])], tol)
    pd = kdiv([(TMR_A, tol["TMR_A"])], [(TMR_B, tol["TMR_B"]), (TMR_C, tol["TMR_C"])], tol)
    return pw, con, pd
R_WDT, C_WDT = 165e3, 3e-6         # U601 (3 x 1 uF C0G)
R_WDT_JP = {"open": R_WDT, "1-2 (default)": R_WDT / 2, "2-3": 1 / (1 / R_WDT + 1 / 71.5e3)}
R_ST, C_ST = 49.9e3, 1e-6          # U701 Start one-shot (X7R)
R_TMR, C_TMR = 1e6, 2e-6           # shared timer R717 / C706 + C_TMR2 (C0G), from K_BUF
TMR_A, TMR_B, TMR_C = 2.00e6, 825e3, 1.21e6   # Draft12b: 2.00M / 1.21M (were 1.96M / 1.18M: not stocked at 0.1 %)
K_CON = TMR_C / (TMR_A + TMR_B + TMR_C)
K_PD = (TMR_B + TMR_C) / (TMR_A + TMR_B + TMR_C)
R_SD, C_SD = 100e3, 1e-6           # SW delay R738/C712 (1 uF X7R), charges from PRE_DONE
CON_PULLIN = 0.05                  # contactor pull-in, s (spec's figure)
R_PRE = 27.0                       # Draft8: 27R for 7.04 mF +20 % (Draft7 33R, Draft6 47R)
SW_TURNON = 0.002                  # Q712 -> Q710 gate -> LM74700, s


def precharge(cd, pw):
    """Draft8 (lead): the two power boards now hold 7.04 mF of bulk nominal (8 hybrids per wheel); +20 % = 8.45 mF.
    Bus precharge through R_PRE inside PRE_WIN; the contactor closes at cd (min / typ / max)."""
    v = 29.4 - 1.8
    print("\n== Precharge (Draft8): R_PRE %.0fR, pack 29.4 V, two diodes 0.9 V each (est) -> %.1f V to charge" % (R_PRE, v))
    for c in (7.04e-3, 8.45e-3):
        for r in (33.0, R_PRE):
            tau = r * c
            f_min = 1 - exp(-cd[0] / tau)
            f_typ = 1 - exp(-cd[1] / tau)
            print("  C_bus %.2f mF, %.0fR: tau %.3f s; 90 %% at %.2f s; at the contactor (min %.2f s) %.1f %% "
                  "(typ %.1f %%); step at close %.2f V; energy per charge %.2f J in R_PRE (= energy stored)%s" %
                  (c * 1e3, r, tau, tau * log(10), cd[0], 100 * f_min, 100 * f_typ, v * (1 - f_min), 0.5 * c * v * v,
                   "" if r == R_PRE else "  [Draft7 value, for comparison]"))
    p = v * v / R_PRE
    print("  %.0fR into a dead (shorted) bus: %.2f A, %.1f W peak, %.0f J over the longest window (%.2f s)"
          % (R_PRE, v / R_PRE, p, p * pw[2], pw[2]))
    print("  Pulse rating TO VERIFY: a 5 W wirewound (Vishay AC05 class) takes ~10 x Pn for 5 s = 50 W / 250 J (est), "
          "so one dead-short arm (%.0f J) is ~%.0f %% of it. Repeated arms into a short: TCO_PRE (thermal cutoff on "
          "the resistor) opens and stops the next charge. Normal charges are %.1f J: no thermal issue" %
          (p * pw[2], 100 * p * pw[2] / 250, 0.5 * 8.45e-3 * v * v))
    print("  Why 27R: with 33R at 8.45 mF the bus is only %.1f %% charged at the 0.63 s contactor minimum (90 %% "
          "takes %.2f s). 27R gives >= %.1f %%" % (100 * (1 - exp(-cd[0] / (33 * 8.45e-3))), 33 * 8.45e-3 * log(10),
                                                  100 * (1 - exp(-cd[0] / (R_PRE * 8.45e-3)))))


def fmt(t):
    return "%.2f / %.2f / %.2f s" % t


def timing():
    print("== Timing (min / typ / max)")
    _opts = [("all three dividers at 0.1 % (as built)", dict.fromkeys(TOL, T01)),
             ("nominal taps (the Draft11 README's model)", dict.fromkeys(TOL, 0.0)),
             ("all three of 2.00M / 1.21M / 1.5M+150k at 1 %", dict(TOL0, PW_B=T1, TMR_A=T1, TMR_C=T1))]
    for _names in (("PW_B",), ("TMR_A",), ("TMR_C",), ("PW_B", "TMR_A"), ("PW_B", "TMR_C"), ("TMR_A", "TMR_C")):
        _opts.append(("only %s at 1 %%" % " + ".join(TOLNAME[k] for k in _names),
                      dict(TOL0, **{k: T1 for k in _names})))
    for label, tol in _opts:
        if label is None:
            continue
        kp, kc, kd = tap_ratios(tol)
        pw_, cd_, pd_ = (ratio_timer(R_PW, C_PW, kp, I_BAS416), ratio_timer(R_TMR, C_TMR, kc, I_BAS416),
                         ratio_timer(R_TMR, C_TMR, kd, I_BAS416))
        print("  [%s: PRE_WIN %s, contactor %s, PD_OK %s; PRE_WIN min - PD_OK max %.3f s, PRE_WIN min - (contactor max "
              "+ pull-in) %.2f s]" % (label, fmt(pw_), fmt(cd_), fmt(pd_), pw_[0] - pd_[2], pw_[0] - cd_[2] - CON_PULLIN))
    # Draft12 values for comparison (1.96M / 1.18M / 1.65M 0.1 %: not stocked)
    global TMR_A, TMR_C
    _a, _c = TMR_A, TMR_C
    TMR_A, TMR_C = 1.96e6, 1.18e6
    kp2, kc2, kd2 = tap_ratios(TOL0)
    pw2, cd2, pd2 = (ratio_timer(R_PW, C_PW, kp2, I_BAS416), ratio_timer(R_TMR, C_TMR, kc2, I_BAS416),
                     ratio_timer(R_TMR, C_TMR, kd2, I_BAS416))
    TMR_A, TMR_C = _a, _c
    print("  [Draft12 values, 1.96M / 1.18M 0.1 %% (not stocked): contactor %s, PD_OK %s; PRE_WIN min - PD_OK max "
          "%.3f s, PRE_WIN min - (contactor max + pull-in) %.2f s]" % (fmt(cd2), fmt(pd2), pw2[0] - pd2[2],
                                                                   pw2[0] - cd2[2] - CON_PULLIN))
    kp, kc, kd = tap_ratios(TOL)
    pw = ratio_timer(R_PW, C_PW, kp, I_BAS416)
    cd = ratio_timer(R_TMR, C_TMR, kc, I_BAS416)
    pd = ratio_timer(R_TMR, C_TMR, kd, I_BAS416)
    print("  As built: " + TOL_LABEL + " (0.1 %% = +-0.2 %% with TCR; 1 %% thick film = +-1.5 %%). Tap ratios min/typ/max: PRE_WIN %.4f/%.4f/%.4f, contactor %.4f/%.4f/%.4f, "
          "PD_OK %.4f/%.4f/%.4f" % (kp + kc + kd))
    print("  PRE_WIN (U706 comparator, k=%.3f)            %s" % (K_PW, fmt(pw)))
    print("  contactor delay (U_CON_TMR, k=%.3f)          %s  (+ pull-in: max %.2f s)" % (K_CON, fmt(cd), cd[2] + CON_PULLIN))
    print("  PD_OK (U_PD_TMR, k=%.3f)                     %s  (need min >= 1.2 s)" % (K_PD, fmt(pd)))
    print("  margin: PRE_WIN min - (contactor max + pull-in) = %.2f s (need >= 0.20)" % (pw[0] - cd[2] - CON_PULLIN))
    print("  margin: PRE_WIN min - PD_OK max = %.3f s (need > 0, or a good arm latches 0; lead: >= 0.10 s)" % (pw[0] - pd[2]))
    for case in ("real", "dsmax"):
        db = rc_range(R_DB, C_DB, X7R, case)
        st = tuple(db[i] + K1_OPERATE[i] for i in range(3))
        sd = rc_range(R_SD, C_SD, X7R, case)
        tot = tuple(pw[i] + sd[i] + SW_TURNON for i in range(3))
        start_sw = tuple(st[i] + tot[i] for i in range(3))
        print("-- SW RC leakage case:", case)
        print("  Start -> CHAIN_K          ", fmt(st))
        print("  SW delay after PRE_WIN    ", fmt(sd))
        print("  CHAIN_K -> SW_24V         ", fmt(tot), "(need min > 1.2 s)")
        print("  Start -> SW_24V           ", fmt(start_sw), "(Firmware: ~2.5 s)")
    print("  Short PRE_WIN (ends before PD_OK >= %.2f s): PRE_DONE latches 0 -> SW_24V never on" % pd[0])
    print("  U706 dead or stuck high: PRE_DONE never sets -> SW_24V never on")
    precharge(cd, pw)
    print("  sensitivity: reset FET leakage 1 uA instead of %.1f uA -> PRE_WIN max %.2f s, PD_OK max %.2f s"
          % (I_FET_RST * 1e6, ratio_timer(R_PW, C_PW, kp, I_BAS416, 1e-6)[2],
             ratio_timer(R_TMR, C_TMR, kd, I_BAS416, 1e-6)[2]))
    arming()


def arming(c_tap=10e-9, c_lo=1e-9, dt=2e-6, t_end=0.05):
    """Draft5: the first ms after K_BUF rises. Taps (10 nF each) rise with tau ~6-8 ms; the timers rise with
    tau 2 s. A comparator is defined once its tap exceeds its timer node by the offset. Compares a timer that
    starts at 0 V (reset FETs, Draft5) with one left at 0.4 V by the reset diode alone (Draft4, fast re-arm)."""
    print("\n== Arming: time until each tap leads its timer by %.0f mV (10 nF on TMR_HI and PW_TAP, %.0f nF on TMR_LO "
          "(Draft6), K_BUF 3.2 V)" % (CMP_VOS * 1e3, c_lo * 1e9))
    v = V33[0]
    for v0, label in ((0.0, "timers at 0 V (Draft5 reset FETs)"), (0.4, "timers left at 0.4 V (diode reset only)")):
        hi = lo = pt = 0.0
        t, done = 0.0, {}
        while t < t_end and len(done) < 3:
            # TMR chain: K_BUF - A - HI - B - LO - C - GND, 10 nF on HI and LO; PW: K_BUF - A - PT - B - GND
            i_a = (v - hi) / TMR_A
            i_b = (hi - lo) / TMR_B
            i_c = lo / TMR_C
            hi += (i_a - i_b) * dt / c_tap
            lo += (i_b - i_c) * dt / c_lo
            pt += ((v - pt) / PW_A - pt / PW_B) * dt / c_tap
            t += dt
            rc_t = v0 + (v - v0) * (1 - pow(2.718281828, -t / (R_TMR * C_TMR)))
            rc_p = v0 + (v - v0) * (1 - pow(2.718281828, -t / (R_PW * C_PW)))
            for name, tap, node in (("TMR_LO (contactor)", lo, rc_t), ("TMR_HI (PD_OK)", hi, rc_t),
                                    ("PW_TAP (PRE_WIN)", pt, rc_p)):
                if name not in done and tap > node + CMP_VOS:
                    done[name] = t
        print("  " + label + ": " + ", ".join("%s %.2f ms" % (n, done.get(n, t_end) * 1e3) for n in
                                               ("TMR_LO (contactor)", "TMR_HI (PD_OK)", "PW_TAP (PRE_WIN)")))
    print("  U706 is fed through R763 10k x C711 100 nF (tau 1 ms): it reaches its 1.6 V minimum supply ~0.7 ms after "
          "K_BUF rises")
    print("  -> with the reset FETs, PD_OK is defined low before U706 can make a PW_END edge")
    print("\n== '123 one-shots (K %.2f-%.2f, +-%.2f uA Rext/Cext leakage, C0G or X7R)" % (K123[0], K123[2], I_RC123 * 1e6))
    for jp, r in R_WDT_JP.items():
        print("  U601 watchdog, JP %-13s Rt %5.1fk: %s" % (jp, r / 1e3, fmt(oneshot(r, C_WDT, C0G))))
    print("  U701 Start pulse, 49.9k x 1 uF X7R:    %s" % fmt(oneshot(R_ST, C_ST, X7R)))


def divider(v, rt, rb, tol=0.01):
    lo = v * rb * (1 - tol) / (rt * (1 + tol) + rb * (1 - tol))
    nom = v * rb / (rt + rb)
    return lo, nom


def thresholds():
    print("\n== Sense thresholds: node V (worst low with 1 %% resistors, CHAIN_K/SW_24V = pack - %.1f V)" % DROP_TO_CHAINK)
    rt, rb = 100e3, 22e3
    vcc_max = V33[2]
    for pack in (16.0, 20.0, 29.4):
        v = pack - DROP_TO_CHAINK
        lo, nom = divider(v, rt, rb)
        clamp = min(nom, 3.3 + 0.25)
        print("  pack %4.1f V: divider %.2f V nominal, %.2f V worst low (clamped at ~%.2f V)" % (pack, nom, lo, clamp))
        print("      TCA9534 VIH %.2f V (VCC %.1f): margin %+.2f V | LVC VT+ max %.1f V: margin %+.2f V"
              % (TCA_VIH * vcc_max, vcc_max, lo - TCA_VIH * vcc_max, VT_POS[2], lo - VT_POS[2]))
    i_clamp = (29.4 - 3.55) / rt - 3.55 / rb
    print("  clamp current into 3V3 at 29.4 V (armed only): %.0f uA per divider" % (i_clamp * 1e6))
    # P7 opto
    print("\n== P7 opto U709 and (Draft5) U_K1_ON: LEDs in series, R_OPT 10k 1 %, LED Vf 1.4 V max each, "
          "CTR 10 % worst, pull-up 100k, need < 0.4 V")
    for pack in (16.0, 20.0, 29.4):
        vcoil = pack - DROP_TO_CHAINK - 0.2
        i_led = (vcoil - 2 * 1.4) / (10e3 * 1.01)
        i_need = (V33[2] - 0.4) / (100e3 * 0.99)
        print("  pack %4.1f V: LED %.2f mA -> CE >= %.0f uA vs %.0f uA needed (x%.1f); R_OPT %.0f mW"
              % (pack, i_led * 1e3, i_led * 0.1e6, i_need * 1e6, i_led * 0.1 / i_need, (pack - 1.2) ** 2 / 10e3 * 1e3))
    # Job 0d (CheckJob0b MUST B1 option c, and option a): K1_ON (U_K1ON_INV, a 1G14 Schmitt output) now also drives
    # Q_KB_ARM's gate, its 1M pull-down R_KB_ARM_PD, and U_CON_AND's third input
    i_lvc = 5e-6          # LVC input leakage, datasheet max over temperature (the LEAK "dsmax" figure)
    i_igss = 0.1e-6       # logic-level 60 V SOT-23 N-FET gate leakage at 3.3 V (est)
    c_gate = 60e-12       # its gate capacitance plus ~30 mm of track (est)
    i_pd = V33[2] / (1e6 * 0.99)
    i_tot = 3 * i_lvc + i_igss + i_pd    # U_KBUF_AND, U_ARM, U_CON_AND inputs; the gate; the 1M
    print("  Job 0d: K1_ON's load: 3 LVC inputs (%.0f uA max each), Q_KB_ARM's gate (%.1f uA, est, ~%.0f pF), R_KB_ARM_PD "
          "1M (%.1f uA, armed only): %.1f uA worst vs the 1G14's VOH >= VCC - 0.1 V rated at 100 uA (x%.1f). The gate "
          "edge at the 1G14's drive is well under 1 us (est)"
          % (i_lvc * 1e6, i_igss * 1e6, c_gate * 1e12, i_pd * 1e6, i_tot * 1e6, 100e-6 / i_tot))
    print("  Job 0d: parked, K1_ON is low, so R_KB_ARM_PD draws nothing; armed, +%.1f uA on 3V3. KB_N's low, with two "
          "FETs in series (a few ohms, est) under R_KB_PU's 33 uA, moves by well under 1 mV" % (i_pd * 1e6))


def comparator():
    print("\n== Comparators: U_CMP (ON test, + MB_DIV / - CK_DIV) and U_CMP_HOLD (hold test, - CK_DIV60).")
    print("   MB_CMP = CMP_ON OR (CMP_HOLD AND SW_EN). 0.1 %% resistors (first +-), then TLV7031 offset +-%.0f mV (second +-)"
          % (CMP_VOS * 1e3))
    Rt, Rb = 1e6, 64.9e3
    Rct, Rmid, Rbot = 1e6, 24.3e3, 39.2e3
    kb = Rb / (Rt + Rb)
    kon = (Rmid + Rbot) / (Rct + Rmid + Rbot)
    koff = Rbot / (Rct + Rmid + Rbot)
    spread = 0.004   # 0.1 % parts: about +-0.2 % per divider ratio, both dividers
    for ck in (16.0, 20.0, 22.0, 25.0, 29.4):
        on = ck * kon / kb
        off = ck * koff / kb
        print("  CHAIN_K %4.1f V: ON above %5.2f V (CHAIN_K %+.2f V, +-%.2f V, +-%.2f V); hold until below %4.1f V (%.1f %%)"
              % (ck, on, on - ck, on * spread, CMP_VOS / kb, off, 100 * off / ck))
    print("  1 mV of comparator offset = %.0f mV at the bus" % (1 / kb))
    print("  Draft8 (nit 6): TLV7031 VIO +-8 mV max (CMP_VOS %.0f mV used) plus the hysteresis half-band %.1f mV "
          "(VHYS 17 mV max, SRC TI SLVSE13J table 5.7) = +-%.2f V at the bus for U707's ON threshold"
          % (CMP_VOS * 1e3, CMP_HYS * 1e3, (CMP_VOS + CMP_HYS) / kb))


def leak_inputs():
    print("\n== Zener-clamped inputs: pull-up vs leakage (VCC min 3.2 V)")
    # ESTOP_SENSE -> TCA9534 P1 only. Pull-up and VIH share the rail: need I*R <= (1 - 0.7) * VCC
    rpu = 100e3
    allow = (1 - TCA_VIH) * V33[0] / rpu
    print("  ESTOP_SENSE (history, before MainBoardOptoInputs): 100k to 3V3 (Draft4 fallback); read high while leakage "
          "<= %.1f uA (VCC 3.2 V); zener IR(3.3 V, hot) had to be <= %.1f uA. MainBoardOptoInputs: D720 is gone and the "
          "pull-up is 10k on the opto's collector: reads high while leakage <= %.0f uA (opto_inputs())"
          % (allow * 1e6, allow * 1e6 - 1.5, (1 - TCA_VIH) * V33[0] / 10e3 * 1e6))
    # CHG_INH_N: MainBoardChargerSW 2 (checker on 4be9720). The old Draft4 line here summed two LVC inputs at 5 uA
    # max, a zener at 3 uA and R708's 10M to 13.4 uA: none of those LVC readers or R708 is on the node any more (since
    # H7Main the readers are the TLV7031 window inputs; R708 is DNP). It was the stale figure the checker found. The
    # node's leakage now: see h7main() (the open-wire reading and the blind band).


# ------------------------------------------------------------------ Draft7
CMP_HYS = 0.0085                               # SRC: TLV7031 VHYS 17 mV max / 2 (SLVSE13J 5.7)
VREF_K = (1e6, 2.7e6)                          # R_REF_BOT, R_REF_TOP: VREF09 = 3V3_PERIPH x 1/3.7
K1_RELEASE_MAX = 0.003                         # SRC: Omron G5V-2 release time 3 ms max
K1_COIL = (1152 * 0.9, 1152, 1152 * 1.1)       # SRC: G5V-2 DC24 coil 1152 R +-10 %
K1_MUST_OP, K1_VMAX = 18.0, 28.8               # SRC: must operate 75 % (18 V), max 120 % (28.8 V)
VF_BAS416 = (0.45, 0.55, 0.70)                 # BAS416 forward at ~1-3 mA, cold..hot (est)
VT_AUP = (1.3, 1.65, 2.0)                      # 1G14 / LVC Schmitt VT+ at 3.3 V (est, as VT_POS)


def vref09():
    lo = V33[0] * VREF_K[0] * RES[0] / (VREF_K[0] * RES[0] + VREF_K[1] * RES[2])
    nom = V33[1] * VREF_K[0] / sum(VREF_K)
    hi = V33[2] * VREF_K[0] * RES[2] / (VREF_K[0] * RES[2] + VREF_K[1] * RES[0])
    return lo, nom, hi


def vrefheadroom(kv):
    """Draft9 (lead, Firmware's flag): DRV8701 ICHOP = (VREF - VOFF) / (AV x RSENSE) (SRC TI SLVSCX7B 7.3.3); AV 18 /
    20 / 22 V/V, VOFF 50 typ / 250 mV max; VREF input 0.3 V to AVDD, AVDD 4.4-5.2 V. RSENSE 1 mOhm +-1 % (spec)."""
    rs = (0.99e-3, 1.0e-3, 1.01e-3)
    worst = (V33[0] * kv[0] - 0.25) / (22 * rs[2])
    best = V33[2] * kv[2] / (18 * rs[0])
    old = (V33[0] * 0.4687 - 0.25) / (22 * rs[2])
    print("    Full scale at the DRV8701's worst corner (AV 22, VOFF 250 mV, gain %.3f, 3V3_PERIPH %.1f V, RSENSE "
          "1.01 mOhm): %.1f A (target >= 72 A; Draft8's 10k/10k gave %.1f A here)" % (kv[0], V33[0], worst, old))
    print("    Best corner (AV 18, VOFF 0, gain %.3f, %.1f V, 0.99 mOhm): VREF max %.2f V (DRV8701 input max = AVDD, "
          ">= 4.4 V: OK) = %.0f A. That is above the short trip (77-120 A): FIRMWARE CAPS THE DAC CODE so the "
          "highest current it ever asks for is below the trip at the best corner: code_max = 4096 x (Imax x 18 x "
          "0.99 mOhm) / (3.4 V x %.3f), e.g. %d for 60 A. The short comparator still trips regardless" %
          (kv[2], V33[2], V33[2] * kv[2], best, kv[2], int(4096 * 60 * 18 * rs[0] / (V33[2] * kv[2]))))
    print("    Q_VREF_x clamps kept: they pull the lower leg's node to 0 V; the 10k top limits the DAC's current to "
          "%.2f mA (DAC7574 short-circuit limit ~50 mA, est)" % (V33[2] / 10e3 * 1e3))


def draft9():
    """Draft9 (lead decisions after the Draft8 re-check)."""
    print("\n== Draft9")
    # D8-S1 supervisor
    vit = (2.75, 2.79, 2.83)
    hys = (0.0, 0.01, 0.025)
    print("  Trip latch POR (D8-S1): TPS3808G30 on 3V3_PERIPH (SRC TI SBVS050N): falling threshold %.2f / %.2f / %.2f "
          "V; rising %.2f-%.2f V (hysteresis 1 %% typ, 2.5 %% max); POR_OK held low %d / %d / %d ms after PERIPH "
          "recovers (CT open); RESET valid from VDD 0.8 V" % (vit[0], vit[1], vit[2], vit[0] * (1 + hys[1]),
                                                             vit[2] * (1 + hys[2]), 12, 20, 28))
    print("    3V3_PERIPH min %.1f V vs the highest rising threshold %.2f V: %.2f V of margin. The lead asked ~2.9 V; "
          "the G30 (2.79 V) is the nearest stocked option that can't false-trip on a good rail (G33 = 3.07 V +1.5 %% "
          "+ 2.5 %% hysteresis would need 3.2 V: too close)" % (V33[0], vit[2] * 1.025, V33[0] - vit[2] * 1.025))
    print("    Any dip below ~2.75 V re-trips the latch, well above where the AUP1G74 can lose its state (AUP is "
          "specified from 0.8 V, TI). A dip that stays above 2.83 V doesn't re-trip; the latch keeps its state there")
    print("    The window (12-28 ms) is shorter than VREF09's settle (730k x 10 nF, ~34 ms to 1 %): Firmware's")
    print("    'PERIPH on >= 50 ms before arming' rule covers the rest (nit 2). Parked: 0 (on 3V3_PERIPH; 2.4 uA typ, "
          "5 max with PERIPH on, plus 33 uA through R_POR_PU only while POR_OK is low)")
    # D8-S2 brake filter
    VTp, VTm = (1.30, 2.00), (0.80, 1.30)          # Draft12 (nit 6): TI-SN74LVC2G17.pdf p5 at VCC 3.0 V (U905 is half
                                                   # a TI 2G17 since the Draft11 merge; was Diodes DS35124's 1.50-2.00)
    r, c = 27e3 * 1e6 / 1.027e6, 1e-6           # Draft10: R_BG_PD 1M across C_BG_F: Thevenin 26.3k, high = 0.974 x
    k = 1e6 / 1.027e6
    eng = (r * RES[0] * c * X7R[0] * log(k * V33[0] / VTm[1]), r * c * log(k * V33[1] / 1.05),
           r * RES[2] * c * X7R[2] * log(k * V33[2] / VTm[0]))
    rel = (r * RES[0] * c * X7R[0] * log(k * V33[2] / (k * V33[2] - VTp[0])), r * c * log(k * V33[1] / (k * V33[1] - 1.75)),
           r * RES[2] * c * X7R[2] * log(k * V33[0] / (k * V33[0] - VTp[1])))
    print("  Draft10 (nit 1): R_BG_PD 1M from BG_RC to GND: high level %.2f V min (VT+ 2.00 V max); R_BG_F open -> BG_RC "
          "decays through 1M x 1 uF to VT- in %.1f-%.1f s and the brakes engage (was: frozen at the last state)"
          % (k * V33[0], 1e6 * 0.75e-6 * log(k * V33[0] / 1.30), 1e6 * 1.1e-6 * log(k * V33[2] / 0.80)))
    print("  Brake BUS_GOOD filter (D8-S2): 27k x 1 uF X7R into half a TI SN74LVC2G17 (Draft12: VT+ 1.30-2.00 V, VT- "
          "0.80-1.30 V, hysteresis >= 0.40 V at 3.0 V, TI-SN74LVC2G17.pdf p5; at 3.6 V VT+ max ~2.4 V by interpolation "
          "to the 4.5 V row): brakes engage %.0f / %.0f / %.0f ms after BUS_GOOD_FAST falls, may release %.0f / "
          "%.0f / %.0f ms after it rises" % tuple(x * 1e3 for x in eng + rel))
    print("    Input current +-5 uA max x 27k = 0.14 V: inside the hysteresis (>= 0.40 V, TI p5). A sag shorter than ~%.0f ms "
          "can't engage the brakes; the drivers still stop at once (U_RUN on BUS_GOOD_FAST)" % (eng[0] * 1e3 * 0.5))
    print("    Costs: the brakes engage up to %.0f ms later on a real bus loss (the drivers are already off and the "
          "robot coasts that long), release up to %.0f ms later after the bus is back, and one Schmitt + RC + 1M + one "
          "AND. Parked: 0 (buffer on 3V3_PERIPH; U_BRK_SB on 3V3 ~0.1 uA typ)" % (eng[2] * 1e3, rel[2] * 1e3))
    # D8-S4 bus-ready
    rt, rb, rh = 1e6, 64.9e3, 4.7e6
    ckt, ckb = 1e6, 54.2e3
    t01 = (0.998, 1.0, 1.002)       # 0.1 % + 25 ppm/K over the range (est)
    t1 = (0.985, 1.0, 1.015)
    print("  Bus-ready comparator (D8-S4, LEAD CHANGE): TLV7031 on RDY_VCC (K_BUF via 10k: 0 parked). + = MOTOR_BUS x "
          "1M/64.9k (+4.7M from BUS_RDY), - = CHAIN_K x 1M/54.2k. All 0.1 %% but R_RDY_HYS 1 %%; offset +-%.0f mV" % (CMP_VOS * 1e3))

    def th(ck, sgn, rising, voh=V33[1]):
        # sgn +1: the highest threshold (late), -1: the lowest (early)
        hi, lo = (2, 0) if sgn > 0 else (0, 2)
        vm = ck * ckb * t01[hi] / (ckt * t01[lo] + ckb * t01[hi]) + sgn * CMP_VOS
        g = 1 / (rt * t01[lo]) + 1 / (rb * t01[hi]) + 1 / (rh * t1[1])
        if rising:
            return vm * g * rt * t01[lo] if sgn > 0 else vm * g * rt * t01[lo]
        return (vm * g - voh / (rh * t1[1])) * rt * t01[lo]
    print("    %-8s %-30s %-30s" % ("pack", "rising (close allowed) % of CHAIN_K", "falling (before close) %"))
    for pk in (16.0, 24.0, 29.4):
        ck = pk - 0.05
        rr = [th(ck, s_, True) / ck * 100 for s_ in (-1, 0, 1)]
        ff = [th(ck, s_, False) / ck * 100 for s_ in (-1, 0, 1)]
        rr[1] = th(ck, 0, True) / ck * 100
        print("    %4.1f V   %5.1f / %5.1f / %5.1f %%  (%.2f V)     %5.1f / %5.1f / %5.1f %%"
              % (pk, rr[0], rr[1], rr[2], th(ck, 0, True), ff[0], ff[1], ff[2]))
    print("    CHAIN_K = PACK_PROT less K1's contact and trace (~0.05 V, est): ~0.3 % of the threshold. A builder detail: "
          "CHAIN_K is dead when parked, so this divider costs nothing parked (PACK_PROT would cost ~28 uA)")
    print("    Hysteresis only matters before the close: once CON_EN is high it holds itself (U_CON_OR), so a sag "
          "under load can't open the contactor; K_BUF or CON_DLY low clears it at once (as Draft8)")
    # timing: bus = Vf (1 - exp(-t/tau)), Vf = pack - 2 S2M drops at end-of-charge current
    print("    Time from Start to bus-ready (27R 5 %, two S2M at 0.55-0.9 V each at the end of the charge, est):")
    worst_t = 0
    for pk in (16.0, 24.0, 29.4):
        ck = pk - 0.05
        for cb in (7.04e-3, 8.45e-3):
            out = []
            for vd, rr_, sgn in ((0.55, 0.95, -1), (0.75, 1.0, 0), (0.9, 1.05, 1)):
                vf = pk - 2 * vd
                vth = th(ck, sgn, True)
                if vth >= vf:
                    out.append(float("inf"))
                else:
                    out.append(R_PRE * rr_ * cb * log(vf / (vf - vth)))
            worst_t = max(worst_t, out[2])
            ilim = (pk - 1.8 - th(ck, 1, True)) / R_PRE
            print("      %4.1f V, %.2f mF: %.2f / %.2f / %.2f s; a standby bus load above %.0f mA would stop the close "
                  "(worst)" % (pk, cb * 1e3, out[0], out[1], out[2], ilim * 1e3))
    _cd = ratio_timer(R_TMR, C_TMR, tap_ratios(TOL)[1], I_BAS416)      # Draft12b: from the built divider
    _pw = ratio_timer(R_PW, C_PW, tap_ratios(TOL)[0], I_BAS416)
    print("    The contactor closes at max(CON_DLY %.2f-%.2f s, bus-ready) + pull-in 0.05 s: worst %.2f s vs PRE_WIN "
          "min %.2f s: margin %.2f s (need >= 0.20). TO MEASURE: the power boards' standby bus load during precharge "
          "(the 16 V row allows only the mA shown)" % (_cd[0], _cd[2], max(_cd[2], worst_t) + 0.05, _pw[0],
                                                       _pw[0] - max(_cd[2], worst_t) - 0.05))
    t30 = R_PRE * 1.05 * 8.45e-3
    print("    Draft10 firmware checks from K_BUF high (MOTOR_POWER_SENSE vs PACK_SENSE, same /15 ratio): slowest healthy "
          "charge (27R +5 %%, 8.45 mF, 0.9 V diodes) at 16 V: %.0f %% of the pack at 0.3 s (check >= 40 %%); at 1.0 s "
          "%.0f %% on precharge alone, ~100 %% once the contactor has closed (<= 0.90 s) (check >= 85 %%)"
          % (100 * 14.2 / 16 * (1 - exp(-0.3 / t30)), 100 * 14.2 / 16 * (1 - exp(-1.0 / t30))))
    print("    If precharge fails (open R_PRE, F703 open, a shorted bus): BUS_RDY never rises, K-main never closes, "
          "PRE_WIN ends, PRE_DONE latches 0, SW_24V stays off. Firmware's two checks from K_BUF high (0.3 s, 1.0 s) are the backup")
    print("    Parked: 0 (comparator on K_BUF; MOTOR_BUS and CHAIN_K dead). With a welded contactor the 1M divider "
          "draws ~28 uA from the bus, as R_MB_TOP already does. Cost: 1 comparator + 2 gates + 9 passives")
    # Firmware's PERIPH_OK
    # H7Main: R_PERIPH_OK 10k (was 100k): PERIPH_OK also feeds U_MODBUF4 ch4 (J1501 pin 38), whose LVC input may leak
    # 10 uA (Ioff, module off; TI SCES223U p.6, the 74LVC1G125's figure, a proxy: the quad SN74LVC125A's SCAS290T has
    # no Ioff row, its inputs are 5.5 V tolerant with no clamp to VCC) on top of U504's 1 uA (IIH, TI SCPS201F p.7)
    leak = 10e-6 + 1e-6
    for rtop in (10e3, 100e3):
        vh = (V33[0] - rtop * leak) * 1e6 / (1e6 + rtop)
        print("  PERIPH_OK (H7Main): %.0fk from 3V3_PERIPH, 1M to GND, %.0f uA leakage: %.2f V high (VIH 0.7 x %.1f V = "
              "%.2f V)%s" % (rtop / 1e3, leak * 1e6, vh, V33[2], 0.7 * V33[2], "  <- fitted" if rtop == 10e3 else
              "  (Draft9 value: fails with the module buffer)"))
    lmax = ((V33[0] * 1e6 / (1e6 + 10e3)) - 0.7 * V33[2]) / (10e3 * 1e6 / (1e6 + 10e3))
    print("  PERIPH_OK margin (step 2 text fixes): with 10k and 1M the high stays over VIH up to %.0f uA of leakage "
          "(%.0f x the 11 uA used)" % (lmax * 1e6, lmax / leak))
    print("  PERIPH_OK: 0 V with PERIPH off; %.1f uA with PERIPH on (10k + 1M); 0 parked" % (V33[1] / 1.01e6 * 1e6))
    print("  P04/P05 (ONB_N, MDD_N): 10k up from PERIPH, now 1M down: with PERIPH off they read LOW (both 'link fitted') "
          "-> firmware must not read them as a mode until PERIPH_OK is high. With PERIPH on: %.2f V high" % (V33[0] / 1.01))
    # hot-coil pull-in
    print("  K1 pull-in with a hot coil (open item 23): see the K1 pull-in table (fix 2): worst ~22.0 V at a 70 C coil "
          "vs a resting pack of ~23.0 V nearly empty, ~24.4 V at 50 % (EST)")


def draft7():
    print("\n== Draft7: VREF09 = 3V3_PERIPH x 1M / 3.7M: %.3f / %.3f / %.3f V (3V3 %.1f-%.1f V, 1 %% parts)"
          % (vref09() + (V33[0], V33[2])))
    # hold: HOLD_IN (LVC output = 3V3_PERIPH) charges HOLD_RC through 330R + BAS416 (fast), then 1M x 1 uF C0G
    # discharges it to VREF09 when HOLD_IN falls. The ratio cancels most of the rail; the diode drop doesn't.
    vr = vref09()
    t = []
    for i, sgn in ((0, -1), (1, 0), (2, +1)):
        v0 = V33[[0, 1, 2][i]] - VF_BAS416[2 - i]             # short: low rail, big drop
        th = vr[[2, 1, 0][i]] + (-sgn) * (CMP_VOS + CMP_HYS)               # short: high threshold
        if sgn == 0:
            v0, th = V33[1] - VF_BAS416[1], vr[1]
        rc = 1e6 * RES[i] * 1e-6 * C0G[i]
        t.append(rc * log(v0 / th))
    print("  Hold (U_HOLD_CMP): DRV_HELD stays high %.2f / %.2f / %.2f s after HOLD_IN falls (spec ~1 s, >= 0.5 s). "
          "Up: 330R x 1 uF = 0.33 ms (no added delay)" % tuple(t))
    print("    Draft8 (nit 7): HOLD_RC's start and VREF09 share 3V3_PERIPH, so the low-rail/high-threshold corner can't "
          "happen: the real minimum is ~1.0 s (checker's figure); %.2f s is the uncorrelated bound" % t[0])
    print("    leakage: BAS416 ~0.1 uA hot and TLV7031 bias (pA) on 1M: < 0.1 V: < 3 % on the hold")
    # stretcher
    st = oneshot(180e3, 2.2e-6, X7R)
    print("  NRST stretcher U_STR (Draft8: 180k) x 2.2 uF X7R: %s (K1 release <= %.0f ms; must end < 1.2 s; aim 0.3-0.5 s)"
          % (fmt(st), K1_RELEASE_MAX * 1e3))
    print("    margin over K1's release: x%.0f at the minimum. '123 K at Cext >= 1 uF is not given by TI: measure"
          % (st[0] / K1_RELEASE_MAX))
    # low bus: + = LB_DIV (1M / 75k, 3.3M from BUS_GOOD_FAST), - = VREF09
    print("  Low-bus comparator U_LOWBUS (1M / 75k, 3.3M hysteresis from BUS_GOOD_FAST, offset +-%.0f mV):" % ((CMP_VOS + CMP_HYS) * 1e3))
    for label, vout in (("rising (BUS_GOOD_FAST low -> high)", 0.0), ("falling (high -> low)", None)):
        res_ = []
        for i in range(3):
            vth = vr[i] + ((CMP_VOS + CMP_HYS) * (i - 1))
            vo = 0.0 if vout == 0.0 else V33[i]
            rt, rb, rh = 1e6 * RES[2 - i], 75e3 * RES[i], 3.3e6
            # node: (Vbus - v)/rt + (vo - v)/rh = v/rb  ->  Vbus = rt (v/rb + (v - vo)/rh) + v
            res_.append(rt * (vth / rb + (vth - vo) / rh) + vth)
        print("    %-32s %.2f / %.2f / %.2f V at MOTOR_BUS" % (label, res_[0], res_[1], res_[2]))
    mb5 = [vr[i] * (1e6 * RES[2 - i] + 220e3 * RES[i]) / (220e3 * RES[i]) + (CMP_VOS + CMP_HYS) * (i - 1) * 5.5 for i in range(3)]
    print("  Bus > 5 V comparator U_MB5 (1M / 220k): MB_GT5 above %.2f / %.2f / %.2f V (latch clears below)" % tuple(mb5))
    print("    with 3V3_PERIPH off, both dividers feed TLV7031 inputs rated to 7 V unpowered: at 29.4 V, LB_DIV %.2f V, "
          "MB5_DIV %.2f V (SRC TI SLVSE13J)" % (29.4 * 75 / 1075, 29.4 * 220 / 1220))
    # blanking
    bl = [68e3 * RES[i] * 100e-9 * X7R[i] * log(V33[1] / (V33[1] - VT_AUP[i])) for i in range(3)]
    print("  NFAULT blanking (68k x 100 nF X7R into a 1G14): %.1f / %.1f / %.1f ms after DRV_SLEEP_EN rises "
          "(spec ~5 ms); reset at once through D_BLANK" % tuple(x * 1e3 for x in bl))
    # K1
    # K1 pull-in (MainBoardNucleo fix 2, re-check section 2 / N1): pack needed = must-operate at the coil's temperature
    # + ~0.3 V of STOP_RET path + the coil-chain FETs, all on the 60 V logic-level line (LL_NFET). Its part is TBD:
    # assumed <= 3 ohm max at VGS 2.5 V at 25 C (EST, the re-check's assumption), x1.5 hot; gates at ~3.3 V; coil +
    # opto branch ~20 mA. ChargerFallback (Owner via Wags, 2026-12-30): two builds. AS BUILT, Q704 (Q_CHG) is DNP and
    # JP_CHG_Q's copper bridge (a few milliohm, EST) shorts it: THREE FETs (Q703, Q727, Q729). FALLBACK, the bridge is
    # cut and Q704 fitted: FOUR FETs, exactly the old design.
    i_k1 = 0.020
    path = 0.3                                                         # STOP_RET path (re-check, EST)
    alpha = 0.0039                                                     # copper, /K
    mean_pct = {23: 0.62, 60: 0.72, 70: 0.74}                          # Omron-G5V-2.pdf p.2 plot, mean of 10 (read off)
    print("  K1 G5V-2 DC24 coil %.0f-%.0f R, must operate 75 %% = %.0f V at a 23 C coil, max %.1f V (Omron-G5V-2.pdf "
          "p.2). Pack needed to pull in = must-operate + %.1f V STOP_RET path (EST) + the coil-chain FETs (EST ~1 ohm "
          "each typ, <= 3 ohm worst, x1.5 hot):" % (K1_COIL[0], K1_COIL[2], K1_MUST_OP, K1_VMAX, path))
    for build, n_fet in (("AS BUILT (JP_CHG_Q bridged, Q704 DNP): three FETs", 3),
                         ("FALLBACK (JP_CHG_Q cut, Q704 fitted): four FETs, as the old design", 4)):
        fet = (n_fet * 1.0 * i_k1, n_fet * 3.0 * i_k1, n_fet * 4.5 * i_k1)  # typ, worst 25 C, worst hot
        print("   %s: %.2f V typ, %.2f V worst, %.2f V hot worst; ~%.2f V if the pick meets <= 0.5 ohm"
              % (build, fet[0], fet[1], fet[2], n_fet * 0.5 * i_k1))
        print("    %-10s %-34s %-16s %s" % ("coil", "spec-limit relay (75 % scaled)", "typical relay", "re-check (BSS138s)"))
        old = {23: ("18.5 (19.0)", "~15.4"), 60: ("21.6", "~17.7"), 70: ("22.3", "~18.4")}
        worst = 0
        for t_ in (23, 60, 70):
            mo = K1_MUST_OP * (1 + alpha * (t_ - 23))
            spec = mo + path + (fet[1] if t_ == 23 else fet[2])
            typ = 24 * mean_pct[t_] + path + fet[0]
            extra = " (%.1f with hot-worst FETs)" % (mo + path + fet[2]) if t_ == 23 else ""
            print("    %-10s %-34s %-16s %s / %s V" % ("%d C" % t_, "%.1f V%s" % (spec, extra), "~%.1f V" % typ,
                                                        old[t_][0], old[t_][1]))
            worst = max(worst, spec)
        print("    vs the lead-acid RESTING pack (Start is pressed with the motors off; EST): ~23.0 V nearly empty -> %.1f V "
              "margin at worst; ~24.4 V at 50 %% -> %.1f V. Fails safe: no arm, never a false arm"
              % (23.0 - worst, 24.4 - worst))
    print("    coil max %.1f V vs a full pack of 29.4 V (+%.1f V over: FLAG)" % (K1_VMAX, 29.4 - 0.1 - K1_VMAX))
    print("    coil current %.1f mA typ at 24 V; Q_STR adds one LL FET (< 0.1 V) to the coil path" % (24 / 1152 * 1e3))
    # DAC / ADC
    lsb = V33[1] / 4096 / 2
    k = 9.091e3 / 19.091e3
    lsb = V33[1] / 4096 * k
    print("  DAC7574 (VDD = 3V3_PERIPH, x %.3f): VREF 0-%.3f V, %.2f mV/LSB. At 1 mOhm x 20 V/V (20 mV/A, spec): "
          "full scale %.0f A, 60 A = %.2f V, %.3f A/LSB" % (k, V33[1] * k, lsb * 1e3, V33[1] * k / 0.02, 60 * 0.02,
                                                             lsb / 0.02))
    kv = [ (lambda rt, rb: rb / (rt + rb))(10e3 * RES[2 - i], 1 / (1 / (20e3 * RES[i]) + 1 / (100e3 * RES[i]))) for i in range(3)]
    print("    Draft9 (lead, VREF headroom): VREF = DAC x %.3f / %.3f / %.3f (10k top, 20k bottom here (was 10k), with "
          "the power board's 100k pull-down across the lower leg; its 10k / 1 uF RC is high impedance at DC). Full "
          "scale %.2f V typ. Firmware calibrates the VREF/DAC trim per wheel (power board's commissioning list)"
          % (kv[0], kv[1], kv[2], V33[1] * kv[1]))
    vrefheadroom(kv)
    # Draft7 (lead's second message): dividers, no clamps; the power board's series R (Rs ~10k) is in the top leg
    print("  ADS7828 (internal 2.5 V ref), inputs divided, NO clamp diodes (power board series R Rs ~10k, lead):")
    for name, rt, rb, c in (("ISENSE, REGEN_I", 100e3, 100e3, 15e-9), ("TEMP", 1e6, 1e6, 100e-9),
                            ("REF_SENSE", 100e3, 100e3, 15e-9)):
        for rs in ((0.0, 10e3) if name != "REF_SENSE" else (9.7e3, 10e3)):
            g = rb / (rs + rt + rb)
            th = (rs + rt) * rb / (rs + rt + rb)
            print("    %-16s Rs %4.1fk: gain %.3f, 4.8 V -> %.2f V; Thevenin %.0fk x %.0f nF = %.0f Hz; ADC 25 pF kick %.2f %%"
                  % (name, rs / 1e3, g, 4.8 * g, th / 1e3, c * 1e9, 1 / (2 * 3.14159 * th * c), 25e-12 / c * 100))
    g = 100e3 / 210e3
    print("    ISENSE at Rs 10k: 2.5 V ref = %.2f V at the pin = %.0f A at 20 mV/A; 60 A -> %.3f V at the ADC, %.3f A/LSB"
          % (2.5 / g, 2.5 / g / 0.02, 1.2 * g, 2.5 / 4096 / g / 0.02))
    print("    back-feed: every node <= 2.4 V < 3V3 min 3.2 V -> 0 A into the live rail. Dead 3V3 (pack out, bus up): "
          "<= %.0f uA per ISENSE/REGEN_I line, <= %.0f uA per TEMP line, through the ADC's ESD diode (est 0.5 V)"
          % ((4.8 - 0.5) / 110e3 * 1e6, (4.8 - 0.5) / 1.01e6 * 1e6))
    print("    REGEN_I mid-scale (0 A) = the power board's INA240 reference VS/2 = 3.28 V / 2 = %.2f V at the port (its "
          "local rail is 3.28 V, Firmware/power board 2026-12-23), x %.3f = %.2f V at the ADC; REF_SENSE the same. "
          "Firmware's dead-rail window: %.2f V +- 0.25 V. (4.8 V is the fault worst case above, not the rail.) "
          "Regen flag at ~146 A per board: scale TO MATCH" % (3.28 / 2, g, 3.28 / 2 * g, 3.28 / 2 * g))
    g97 = 100e3 / 209.7e3
    print("    REF_SENSE (pin 24): same 100k/100k 0.1 %% + 15 nF as REGEN_I. Draft8 (S6): the power board's Draft3 "
          "sources REF_SENSE through ~9.7k (5k divider Thevenin + 4.7k) vs 10k on REGEN_I: gain %.4f vs %.4f, a "
          "%.2f %% mismatch = %.1f mV at 1.64 V mid-rail (%.1f LSB). Power board Draft4 (1a7b56c): both are now matched "
          "10.00k sources, REF_SENSE with no cap there; rule: equal series R, 1 %% or better (worst %.2f %%), plus "
          "0.2 %% from our 0.1 %% parts"
          % (g97, g, 100 * (g97 / g - 1), 1640 * (g97 - g), 1.64 * (g97 - g) / (2.5 / 4096), 100 * 100e3 * 0.01 * 10e3 / 210e3 ** 2 * 2))
    print("    A 1 V ground shift reads %.3f V on both and cancels in REGEN_I - REF_SENSE. Firmware zeroes the pair at "
          "PWM 0 anyway" % g)
    print("    Draft8 (lead): the two front ends here are identical (100k/100k 0.1 %%, 15 nF C0G 1 %%, same footprints; "
          "check_netlist.py), so with matched 10.00k sources the pair's poles match (%.0f Hz each, within ~1 %%) and "
          "a ground shift cancels at all frequencies, not just DC" % (1 / (2 * 3.14159 * (110e3 * 100e3 / 210e3) * 15e-9)))
    print("    Sampling (Draft9 correction): single-ended only (SD = 1), REGEN_I then REF_SENSE, subtracted in firmware. NOT "
          "differential: the ADS7828's -IN must stay within +-0.2 V of GND (SRC TI SBAS181C) and REF_SENSE sits near "
          "mid-rail. The two reads (~0.1 ms apart at 400 kHz, est) are well inside the 203 Hz filter, so a ground shift "
          "still cancels")
    print("    charger pin 3 (10M / 1M; H7Main, was 820k): 29.4 V -> %.2f V (full scale 2.5 V: reads full scale); "
          "3.3 V open wire -> %.2f V" % (29.4 * 1 / 11, 3.3 * 1 / 11))


R_K1_HOLD = 330.0
K1_COIL_HOT = 1152 * 1.1 * 1.15                # +10 % tolerance, +15 % copper at ~+38 C self-heat + sun (est)
DROP_K1 = 0.3                                  # STOP_RET path + the coil-chain FETs (est, as draft7; ChargerFallback:
#                                                three FETs as built, four in the fallback build, as before)


def k1_hold(vloop, rc):
    """Node K1_COIL_HI with the coil (rc) and the opto branch (R_OPT 10k + two LEDs 2.8 V) fed through R_K1_HOLD."""
    g = 1 / R_K1_HOLD + 1 / rc + 1 / 10.1e3
    v = (vloop / R_K1_HOLD + 2.8 / 10.1e3) / g
    return v, (vloop - v) / R_K1_HOLD


def draft8():
    print("\n== Draft8")
    # B2: K1 hold
    print("  K1 self-hold through R_K1_HOLD 330R (B2). Pull-in through Q_START is unchanged (full loop voltage).")
    for pack, rc, lab in ((29.4, K1_COIL[0], "cold coil -10 %"), (29.4, K1_COIL[1], "nominal coil"),
                          (24.0, K1_COIL[1], "nominal coil"), (16.0, K1_COIL[2], "coil +10 %"),
                          (16.0, K1_COIL_HOT, "HOT coil (+10 %, +15 % copper, est)")):
        v, i = k1_hold(pack - DROP_K1, rc)
        i_led = max(0.0, (v - 2.8) / 10.1e3)
        i_need = (V33[2] - 0.4) / (100e3 * 0.99)
        print("    pack %4.1f V, %-36s %5.0f R: coil %5.2f V (%3.0f %% of 24 V; max %.1f V), %4.1f mA, R %.3f W; "
              "opto LED %.2f mA -> CE >= %.0f uA vs %.0f needed (x%.1f)"
              % (pack, lab, rc, v, 100 * v / 24, K1_VMAX, i * 1e3, i * i * R_K1_HOLD, i_led * 1e3, i_led * 0.1e6,
                 i_need * 1e6, i_led * 0.1 / i_need))
    print("    Hold, 16-29.4 V pack: 12.2-21.6 V at the coil, 9.6-22.7 mA (46-109 % of the rated 20.8 mA; the hot coil at "
          "16 V draws least). The coil never sees more than ~21.6 V held (max 28.8 V). Omron gives must-operate 75 % and "
          "must-release 5 %, no must-hold: BENCH: K1 holds at the lowest pack voltage, with a hot coil")
    print("    Pull-in through Q_START at a full pack: %.1f V on the coil for the Start press only (over the %.1f V max "
          "by %.1f V for ~0.1-1 s; continuous max is the rating's basis, est OK)" % (29.4 - DROP_K1, K1_VMAX, 29.4 - DROP_K1 - K1_VMAX))
    print("    TO VERIFY: the LEV100 contactor coil's maximum against 29.4 V (the contactor sees the full pack)")
    # S1: power-on window
    t = [100e3 * RES[i] * 100e-9 * X7R[i] * log(3.3 / (3.3 - VT_AUP[i])) for i in range(3)]
    print("  Trip latch POR window (S1): 100k x 100 nF X7R into a 1G17: POR_OK low for %.1f / %.1f / %.1f ms after "
          "3V3_PERIPH rises (assumes a rail rise << 1 ms). ~PRE low then = latch TRIPPED at power-up. D_POR resets "
          "the RC when PERIPH drops" % tuple(x * 1e3 for x in t))
    print("    If ~CLR is low too (motor power cut: the normal case) CLR wins for the overlap (TI SCES644D: ~PRE and "
          "~CLR both low = Q low, ~Q high) and the latch ends CLEARED. If motor power is live, it stays TRIPPED until "
          "motor power is cut. [Draft8 RC figures above; Draft9 uses the supervisor: see == Draft9]")
    # lead change: brakes
    print("  Brake AND (LEAD CHANGE): U_BRK_OK 1G11 adds ~5 ns; the brakes now engage on SHORT_TRIP in the latch's "
          "~10 ns plus the gate drive (Q_BRK_LS/HS, ~us) instead of after the firmware coast + heartbeat (>= 1.3 s). "
          "Cost: 1 gate + 1 cap + R_SHORTOK_PD (1M, 3.3 uA while PERIPH is on), and the brakes can't release "
          "with 3V3_PERIPH off or the bus below the low-bus threshold (bypass shunt included)")
    # B1: I2C
    print("  I2C (B1): safety bus 0x20 TCA9534, 0x21 TCA9535, 0x4A / 0x4B ADS7828, 0x4C DAC7574; ESP segment 0x22 "
          "TCA9534, 0x3C OLED (mode A: one bus). DAC7574 broadcast = 0x48 (1001 000, write only, SRC TI DAC7574 "
          "'Broadcast Address Byte'): nothing else sits there. No part answers a general call (DAC7574: 'general "
          "call address are not supported'; TCA953x and ADS7828: no general call in their datasheets)")


def idle():
    """Draft8 (S8): the whole parked budget, redone item by item (not deltas). uA. Columns: typical 25 C, hot ~60 C
    with 5 uA of hot FET leakage, hot with 20 uA, datasheet / class maximum. 3V3 items x 0.19 to the pack."""
    to_pack = 0.19
    from_pack = [
        ("LMR36520 3V3 buck no-load Iq (spec figure; hot/max not read: est flat)", 26, 26, 26, 26),
        ("R101 4.7M reverse-FET gate resistor (Ohm: 25 V / 29.4 V)", 2.6, 3.1, 3.1, 3.1),
        ("C101 100 uF 63 V electrolytic leakage (est; class max 0.01CV)", 2, 3, 3, 63),
        ("SMCJ33A TVS + 25 C FET off-state leakage (est)", 1, 1, 1, 6),
        ("Hot FET leakage Q708 + Q710 in the sun (est; IDSS ~x10 per 25-30 C)", 0, 5, 20, 20),
        ("Q1501/Q1502 + Q1101/Q1102 off (est)", 0.2, 1, 1, 4),
        ("Draft12 (nit 5): Q2001 wheel-sensor switch off, IDSS (Diodes-ZXMP6A13F.pdf p4: 0.5 uA max at 25 C; hot est "
         "x10; TECH PUBLIC part UNCONFIRMED); BAT41 reverse ~0 with SENS_VIN dead", 0.05, 0.5, 2, 5),
        ("Tracker LMR36520: cut off by Q1101 (Draft7)", 0, 0, 0, 0),
    ]
    on3v3 = [
        ("R201/R202 buck FB divider 1M / 432k (Ohm)", 2.3, 2.3, 2.3, 2.3),
        ("R203/R204 TPS2116 PR1 divider (Ohm)", 1.65, 1.65, 1.65, 1.65),
        ("H7Main: R802 68k + R801 10k + the 68k end-of-line resistor at the XLR socket, unplugged (Ohm: 3.3 V / 146k)",
         22.6, 22.6, 22.6, 22.6),
        ("R708 10M on CHG_OK: DNP as built (ChargerFallback, 2026-12-30; 0.33 uA if fitted for the fallback)", 0, 0, 0, 0),
        ("ChargerSoftware: R518 100k CHG_OVR_N pull-up, jumper OPEN (as built; 33 uA if bridged)", 0, 0, 0, 0),
        ("MainBoardMerge5 1c: R1528 100k CHG_E pull-up, mode B, no charger: 3.3 V / (100k + R803 10k) into U801's low "
         "output (Ohm; 0 with a charger in, 33 uA with JP801 bridged; mode A 0, R1552 open)", 30.0, 30.0, 30.0, 30.0),
        ("H7Main: charger window divider R804/R805/R806 1M + 1.5M + 1M (Ohm)", 0.94, 0.94, 0.94, 0.94),
        ("R714 ESTOP pull-up: Draft8 on 3V3_PERIPH (BUILDER CHANGE; was 33 uA with the contact closed)", 0, 0, 0, 0),
        ("D802 zener at <= 3.3 V (est; MainBoardOptoInputs removed D720, which sat at 0 V parked: kept as margin)",
         0.1, 0.5, 0.5, 1),
        ("MainBoardOptoInputs: U_ST_OPTO + U_SS_OPTO dark current, 3V3 to the 10k pull-downs, buttons open (LTV-817S "
         "p.8 100 nA max at 25 C only, NO hot maximum; hot from Fig. 9 x the 25 C max ratio, EST, ~3 uA each; the "
         "max column uses the hot EST)", 0.0, 2, 6, 6),
        ("ESP32 deep sleep (est)", 10, 15, 15, 20),
        ("TPS2116 + TPS22917 off (est)", 2, 3, 3, 5),
        ("TCA9534 x2 U501/U504 standby (TI: 4 max with inputs at the rails)", 2, 3, 3, 8),
        ("TCA9535 U1601 standby (SRC SCPS201F: 0.9 typ, 4 max)", 0.9, 1.5, 1.5, 4),
        ("ADS7828 x2 full power-down (SRC SBAS181C: 0.4 typ, 3 max each)", 0.8, 1.5, 1.5, 6),
        ("LVC/AUP logic on 3V3: 26 gates (Draft6's 15 + U718, U719, U602, U603, U1605, U_BRK_OK, U_SW24_BUF; Draft9 "
         "U_BRK_SB, U_CON_OR, U_CON_AND; H7Main U804) (est)", 2.6, 5.2, 5.2, 260),
        ("TLV7031 x6 U707, U711, U713, U714 + H7Main U802, U803 (SRC SLVSE13J p.8: 335 nA typ, 900 nA max)",
         2.01, 5.4, 5.4, 5.4),
        ("R747 10M MB_SEL pull-down (Ohm, worst)", 0.33, 0.33, 0.33, 0.33),
        ("CHG3 divider 10M + 1M (H7Main; Ohm, at most 3.3 V / 11M)", 0.3, 0.3, 0.3, 0.3),
        ("BAS416 clamps reverse (est)", 0.02, 0.5, 0.5, 0.5),
        ("C209 470 uF polymer leakage (est; class max 0.1CV)", 2, 5, 5, 300),
    ]
    print("\n== Idle (parked), Draft9, whole budget (uA). 3V3 items x %.2f to the pack" % to_pack)
    print("  %-104s %6s %6s %6s %7s" % ("", "typ", "hot5", "hot20", "DSmax"))
    for x in from_pack:
        print("  pack %-99s %6.2f %6.2f %6.2f %7.1f" % x)
    for x in on3v3:
        print("  3V3  %-99s %6.2f %6.2f %6.2f %7.1f" % x)
    tot = []
    for k in (1, 2, 3, 4):
        s3 = sum(x[k] for x in on3v3)
        tot.append((s3, sum(x[k] for x in from_pack) + s3 * to_pack))
    print("  on 3V3: %.1f / %.1f / %.1f / %.0f uA" % tuple(t[0] for t in tot))
    print("  TOTAL from the pack, mode B: %.1f typ, %.1f-%.1f hot, %.0f at datasheet/class max (target < 60)"
          % tuple(t[1] for t in tot))
    print("  PLAINLY: the hot case still tops 60 uA at its upper end (%.1f uA), and only because of the estimated hot "
          "leakage of Q708 + Q710 (20 uA, est). With 5 uA of it, %.1f uA. Fix if the bench shows it: low-IDSS parts for "
          "Q708/Q710 (open item 20). Datasheet maximums exceed 60 uA (C209, C101 and LVC max alone)" % (tot[2][1], tot[1][1]))
    print("  H7Main (2026-12-26): the charger detect that fails safe adds ~24 uA typ on always-on 3V3 parked and "
          "unplugged (22.6 end-of-line path, 0.94 divider, 0.67 comparators, 0.1 gate), ~+4.6 uA from the pack. Was "
          "36.9 typ / 47.9-64.4 hot before H7Main. A 150k end-of-line resistor with a 150k pull-up would halve it, "
          "and halve the leakage tolerance too")
    print("  Mode B adds ~0 now: R611 (LNK_STRPU_A) is not fitted and LNK_STRPU_B pulls up from MOD_3V3 (Draft7 fed "
          "17-28 uA on 3V3 into a dead module's NRST = +3-5 uA from the pack). R1628/R1629 are gone. The other mode-B "
          "links on always-on 3V3 face Ioff inputs (~0 typ, <= 10 uA DS max each)")
    print("  Draft7 was 44 typ, 52-62 hot. Draft8 savings: R714 to PERIPH (-6.3 uA typ from the pack). Draft8 adds: "
          "TLV7031 at 900 nA hot (+0.4), C209 now counted (+0.4 typ), U_BRK_OK (~0). Zero parked: everything on "
          "3V3_PERIPH, 3V3_MOTOR, MOD_3V3")
    print("  Draft9: the supervisor, the brake Schmitt, PERIPH_OK's divider and the ONB/MDD pull-downs are on 3V3_PERIPH; "
          "the bus-ready comparator is on K_BUF and its dividers on MOTOR_BUS / CHAIN_K: all 0 parked. Three new gates "
          "on always-on 3V3 (U_BRK_SB, U_CON_OR, U_CON_AND): +0.3 uA typ on 3V3 (+0.06 uA from the pack); the "
          "1G3208 -> 1G32 swaps change nothing. Idle budget unchanged within rounding")


def layout1():
    """Layout stage 1: copper width for the on-board high-current paths (outer pours)."""
    print("\n== Layout stage 1: outer-pour widths (IPC-2221 formula, TO VERIFY against the IPC-2152 charts) ==")
    print("  IPC-2152's charts aren't on hand. Stand-in: the IPC-2221 external-layer formula "
          "I = 0.048 * dT^0.44 * A^0.725 (A in mil^2), 1 oz = 1.378 mil (35 um, JLC04161H-7628 outer copper). "
          "dT = 20 C rise. IPC-2152 is usually less conservative for outer layers; verify before fab.")
    oz1 = 1.378
    for name, amps, why in (("PACK_IN / PACK_FUSED / PACK_PROT", 15.0, "F101 15 A ATO, design.py"),
                            ("SW_PRE / SW_24V", 12.0, "SW_24V budget <= 12 A, spec"),
                            ("PUMP_PWR / PUMP_LO", 10.0, "F1001 10 A ATO, design.py"),
                            ("BRAKE_PWR", 5.0, "F901 5 A, design.py"),
                            ("precharge / MOTOR_BUS", 2.0, "F701 / F103 2 A, design.py")):
        area = (amps / (0.048 * 20 ** 0.44)) ** (1 / 0.725)
        w = area / oz1 * 0.0254
        area2 = (amps / 2 / (0.048 * 20 ** 0.44)) ** (1 / 0.725)
        w2 = area2 / oz1 * 0.0254
        print("  %-34s %4.0f A (%s): %5.2f mm on one outer layer; %5.2f mm each if F.Cu and B.Cu share it"
              % (name, amps, why, w, w2))
    print("  Layout1 pours, per layer, on both F.Cu and B.Cu (so the 'each' column applies once enough stitching vias "
          "share the current): PACK_IN 8.3 mm, PACK_FUSED 8.3 mm, PACK_PROT 6.6 mm (Q101 pin 3 / D102 strip), "
          "7.0 mm (C101 column) and 4.8 mm (to Q710), SW_24V 5.8 mm corridor, PUMP_PWR >= 6.4 mm. SW_PRE (7.8 mm) "
          "and PUMP_LO (5.4 mm) are on F.Cu only (no room for stitching vias) and meet the one-layer figure. "
          "The rest meet the two-layer figure; PACK_PROT's 6.6, 7.0 and 4.8 mm and SW_24V's 5.8 mm do NOT meet "
          "the one-layer figure, and pad clearances narrow them further. Stage 2: widen them or add vias, then "
          "recheck. BRAKE_PWR and the 2 A paths are tracks in stage 2.")


def draft11():
    """Wheel-speed inputs and AT_LIMIT_N (Draft11). Sources: TI-TPS7A4001.pdf p5 (VREF 1.161-1.185 V, ILIM
    51-200 mA, RθJA 66.7 C/W), TI-SN74LVC1G14.pdf p5 (VT+ max 1.87 V at 3.0 V / 2.74 V at 4.5 V, VT- min 0.84 V at
    3.0 V, hysteresis >= 0.56 V), Allegro-ATS667.pdf p3 (VOUT(sat) <= 0.25 V, ICC <= 12 mA), TI-TCA9535.pdf (VIH 0.7 VCC).
    The LJ12A3 figures are a reseller table (HEYI, via voltiq.ru p1): residual < 2 V, 400 Hz, < 15 mA."""
    import math
    print("\nDraft11: wheel-speed inputs")
    v, d, teeth = 4.5, 0.15, 100                       # Owner via Wags: 10 mph top, >= 15 cm wheel; 100 teeth design
    f = v / (math.pi * d) * teeth
    print("  design rate: %.1f m/s, %.0f cm wheel, %d teeth = %.0f Hz (designed for 1 kHz)" % (v, d * 100, teeth, f))
    f_real = 4.5 / (math.pi * 13 * 0.0254) * 40
    print("  today's 13 in wheel, 40 teeth, 4.5 m/s: %.0f Hz" % f_real)
    for name, r1 in (("5 V (JP fitted, R1 68k)", 68e3), ("11 V (JP open, R1 168k)", 168e3)):
        lo, hi = 1.161 * (1 + r1 / 20e3), 1.185 * (1 + r1 / 20e3)
        print("  LDO %s: %.2f-%.2f V" % (name, lo, hi))
    rpu, rs, rd = 10e3, 10e3, 22e3
    vcc_lo, vcc_hi = 3.0, 3.6                          # 3V3_PERIPH band used for the thresholds
    vtp_max_36 = 1.87 + (2.74 - 1.87) * (vcc_hi - 3.0) / 1.5
    vtm_min_30 = 0.84
    for vs in (5.11, 5.21):
        vhi = vs * rd / (rpu + rs + rd)
        print("  5 V channel, sensor off: node %.2f V vs VT+ max %.2f V (3V3_PERIPH 3.6 V): margin %.2f V"
              % (vhi, vtp_max_36, vhi - vtp_max_36))
    vlo = 0.25 * rd / (rs + rd)
    print("  ATS667 on (Vsat <= 0.25 V): node %.2f V vs VT- min %.2f V: margin %.2f V" % (vlo, vtm_min_30, vtm_min_30 - vlo))
    vlo_lj = 2.0 * rd / (rs + rd)
    print("  LJ12A3 on, residual at its 2 V table maximum: node %.2f V > VT- min %.2f V: FAILS at the table maximum; "
          "works if its residual at ~1 mA is <= %.2f V (bench)" % (vlo_lj, vtm_min_30, vtm_min_30 * (rs + rd) / rd))
    print("  11 V channel, sensor off: unclamped node %.1f V -> held by the 5.1 V zener (<= 5.4 V at 5 mA)"
          % (11.1 * rd / (rpu + rs + rd)))
    r_off = (rpu + rs) * rd / (rpu + rs + rd)
    r_on = rs * rd / (rs + rd)
    for c in (1e-9,):
        print("  RC corner with %.0f nF: %.1f kHz (sensor off, %.1fk) / %.1f kHz (on, %.1fk): %.0fx / %.0fx the 1 kHz "
              "design rate, %.1fx / %.1fx the 5 kHz minimum" % (c * 1e9, 1 / (2 * math.pi * r_off * c) / 1e3, r_off / 1e3,
              1 / (2 * math.pi * r_on * c) / 1e3, r_on / 1e3, 1 / (2 * math.pi * r_off * c) / 1e3,
              1 / (2 * math.pi * r_on * c) / 1e3, 1 / (2 * math.pi * r_off * c) / 5e3, 1 / (2 * math.pi * r_on * c) / 5e3))
        print("  edge delay to the threshold: <= %.0f us against a 500 us half-period at 1 kHz" % (r_off * c * 1e6 * 1.2))
    iz = (24 - 5.1) / rs
    print("  24 V on SIG: %.1f mA into the clamp, %.0f mW in the series R, %.0f mW in the pull-up (5 V setting)"
          % (iz * 1e3, (24 - 5.1) ** 2 / rs * 1e3, (24 - 5.16) ** 2 / rpu * 1e3))
    for vin in (20.0, 29.2):
        for vo, i in ((5.16, 12e-3), (11.0, 15e-3)):
            p = (vin - vo) * i
            print("  LDO at VIN %.1f V, %.2f V out, %.0f mA: %.0f mW, +%.0f C" % (vin, vo, i * 1e3, p * 1e3, p * 66.7))
    print("  cable short: each LDO limits at 51-200 mA and shuts down hot; the other three channels and the board's "
          "rails are unaffected. 4 x 200 mA = 0.8 A worst case on SENS_VIN (F_SENS 1 A)")
    print("\nDraft12: wheel channel protection and sensor options")
    print("  PTC per channel (Littelfuse 0603L003/36YR, Littelfuse-0603L-viaLCSC.pdf p1-p2): Ihold 30 mA / Itrip 90 mA at "
          "20 C; Ihold 23.4 mA at 50 C, 14.8 mA at 85 C; 1.0 s max to trip at 0.20 A; 36 V")
    for lim in (0.051, 0.090, 0.200):
        p = 29.2 * lim
        print("  cable short, LDO limiting at %3.0f mA (TI p5 range 51-200): LDO dissipates %.1f W at 29.2 V in, Tj rise "
              "%.0f C (66.7 C/W); PTC %s" % (lim * 1e3, p, p * 66.7,
              "trips within 1.0 s" if lim >= 0.2 else ("trips (>= Itrip; time not specified below 0.2 A)" if lim >= 0.09
              else "NOT guaranteed to trip electrically: below Itrip 90 mA")))
    print("  -> above ~90 mA the PTC ends the short. In the 51-90 mA band only the LDO's own heat can trip it: the PTC "
          "sits on the LDO's OUT copper, and at 85 C its hold is already 14.8 mA (well under 51 mA). Bench-verify; "
          "firmware backstop (rule 17): dead and low for 2 s -> controlled stop (<= ~1 s) -> PERIPH off (Draft12c)")
    zf = 6e-3 + 11.0 / 10e3                  # Draft12c: ZF supply 6 mA max (ZF-GS1005-GS1007-viaFarnell.pdf p1) + sink
    zf22 = 6e-3 + 11.0 / 1.8e3                #   through the pull-up (10k, or 10k || 2.2k = 1.8k), 11 V setting
    print("  Sensor load vs hold (Draft12c): ZF GS100502 3 mA typ / 6 mA max supply (its 20 mA is output sink) + pull-up "
          "sink = %.1f mA (10k) or %.1f mA (2.2k fitted) vs hold 14.8 mA at 85 C: OK. ATS667 12 mA max (Allegro p3), "
          "LJ12A3 < 15 mA (reseller table)" % (zf * 1e3, zf22 * 1e3))
    print("  OUT-to-IN Schottky (BAT41ZFILM, ST-BAT41.pdf p2-p3): VF ~0.30 V at 0.1 mA, 0.40 V typ at 1 mA, so OUT stays "
          "within ~0.3 V of IN while the 4.7 uF discharges (~0.1-0.3 mA of SENS_VIN load). IR 0.1 uA at 50 V, 25 C; "
          "20 uA max at 100 C (ST Table 3, Draft12c)")
    for vs, label in ((5.16, "5 V setting"), (11.0, "11 V setting")):
        print("  2.2k bench pull-up fitted (10k || 2.2k = 1.80k), 24 V on SIG, %s: %.1f mA back into WSn_PWR "
              "(10k alone: %.1f mA). The sensor must draw more than that, or the rail rises (LDO can't sink; FB abs max "
              "2 V at OUT %.1f V)" % (label, (24 - vs) / 1.8e3 * 1e3, (24 - vs) / 10e3 * 1e3,
                                      2.0 * (1 + (68e3 if vs < 6 else 168e3) / 20e3)))
    vtm = 0.84
    print("  Low level the sensor must reach (Schmitt VT- min %.2f V at 3.0 V, TI-SN74LVC1G14.pdf p5): with the standard "
          "10k series R the signal pin must go below %.2f V; with 22k fitted for R_WSn_S, below %.2f V. MEASURE the "
          "sensor's on-state voltage" % (vtm, vtm * 32 / 22, vtm * 44 / 22))
    print("  ZF on the 11 V setting, 2.2k fitted: high at the Schmitt node = 11.0 x 22k / (1.8k + 10k + 22k) = %.1f V, "
          "held at <= 5.4 V by the zener (Thevenin 11.8k || 22k = 7.7k: (%.1f - 5.1) / 7.7k = %.2f mA)"
          % (11 * 22 / 33.8, 11 * 22 / 33.8, (11 * 22 / 33.8 - 5.1) / (11.8 * 22 / 33.8 * 1e3) * 1e3))

    print("\nDraft11: AT_LIMIT_N")
    th = 20e3 * 100e3 / 120e3
    print("  H7Main: high at U504 from 3V3_MOTOR (LM2936 3.201 V min, TI SNOSC48O p.6): 3.201 x 100k / 120k = %.2f V; "
          "less U1505's 10 uA Ioff (module off) + U504's 1 uA through the %.1fk Thevenin = %.2f V worst, vs VIH "
          "0.7 x 3.4 = %.2f V: margin %.2f V" % (3.201 * 100 / 120, th / 1e3, 3.201 * 100 / 120 - 11e-6 * th, 0.7 * 3.4,
                                                3.201 * 100 / 120 - 11e-6 * th - 0.7 * 3.4))
    print("  RC 10k x 1 nF = 10 us vs the >= 30 ms stretched flag; buffer-vs-open-drain fight current 3.6 V / 330R = "
          "%.1f mA" % (3.6 / 330 * 1e3))
    # 2026-12-25: the stretch itself, on the power board: U205 SN74LVC1G123, tw = K x R212 x C212 (power board
    # design.py). K 1.0-1.1 at 3.3 V (TI SCES586E p7; specified only at 10k / 0.1 uF, EST for 100k / 470 nF).
    # R212 100k 1 %. C212 470 nF 25 V X7R 0603 (CL10B474KA8NNNC): -10 % tolerance, -10 % DC bias at <= 3.3 V (EST),
    # X7R temperature: -8 % typical at 85 C (the power board checker's S5 figure) or -15 % (the X7R class limit),
    # aging -5 % (EST). All documents state the class-limit figure, >= 30 ms.
    tw_nom = 100e3 * 470e-9
    tw_typ_drift = 1.0 * 100e3 * 0.99 * 470e-9 * 0.90 * 0.90 * 0.92
    tw_min = 1.0 * 100e3 * 0.99 * 470e-9 * 0.90 * 0.90 * 0.85 * 0.95
    tw_max = 1.1 * 100e3 * 1.01 * 470e-9 * 1.10
    print("  stretch tw = K x 100k x 470 nF: nominal %.0f ms; %.1f ms with typical X7R drift; %.1f ms at the X7R "
          "class limit with aging -> state >= 30 ms; max ~%.0f ms. Poll U504 every <= 20 ms (rule 14)"
          % (tw_nom * 1e3, tw_typ_drift * 1e3, tw_min * 1e3, tw_max * 1e3))


def h7main():
    """H7Main (2026-12-26): the fail-safe charger detect (checker 2026-12-26: keep). Ratios of the 3V3 rail, so
    the rail tolerance cancels except through leakage. EST: R801/R802/EOL 1 % (UniRoyal 0603WAF class), the EOL
    resistor 68k 1 % off-board, the charger's inhibit contact <= 0.1 V (EST). D802's leakage: see the open-wire lines (MainBoardChargerSW 2)."""
    print("H7Main: charger detect window (CHG_INH_N as a fraction of 3V3)")
    tol, rs, rp, re = 0.01, 10e3, 68e3, 68e3
    thi_t, tmid_t = 1e6, 1.5e6
    # thresholds: 1M (1 %) / 1.5M (0.1 %) / 1M (1 %)
    th = []
    for a, b, c in ((1 - tol, 1 + 0.001, 1 + tol), (1 + tol, 1 - 0.001, 1 - tol)):
        tot = a * 1e6 + b * 1.5e6 + c * 1e6
        th.append(((b * 1.5e6 + c * 1e6) / tot, c * 1e6 / tot))
    vhi = sorted(x[0] for x in th); vlo = sorted(x[1] for x in th)
    print("  thresholds: high %.3f-%.3f, low %.3f-%.3f of 3V3 (+-8 mV offset, 2-17 mV hysteresis: TI SLVSE13J p.8)"
          % (vhi[0], vhi[1], vlo[0], vlo[1]))
    # unplugged: 3V3 - Rp - node - Rs - EOL - GND (node = CHG_INH_N, measured above Rs)
    un = []
    for k1 in (1 - tol, 1 + tol):
        for k2 in (1 - tol, 1 + tol):
            for k3 in (1 - tol, 1 + tol):
                un.append((rs * k2 + re * k3) / (rp * k1 + rs * k2 + re * k3))
    print("  unplugged: %.3f-%.3f (needs to sit between the low max %.3f and the high min %.3f): margins %.3f / %.3f"
          % (min(un), max(un), vlo[1], vhi[0], min(un) - vlo[1], vhi[0] - max(un)))
    cin = max((rs * (1 + tol)) / (rp * (1 - tol) + rs * (1 + tol)) + 0.1 / 3.2 * rp / (rp + rs) for _ in (0,))
    print("  charger in: <= %.3f (low threshold min %.3f): margin %.3f" % (cin, vlo[0], vlo[0] - cin))
    # MainBoardChargerSW 2 (checker on 4be9720): the open-wire reading, with the leakage that's really on the node.
    # D802 BZT52C6V2 (was BZT52C5V6): Diodes DS18004 p.2, TA 25 C, IR <= 3.0 uA at VR 4 V (the 5V6: <= 1.0 uA at
    # 2 V only, no limit at the node's 3.4 V). No hot IR in the datasheet: EST, it doubles every 10 C (TI says so
    # for the TLV7031's inputs, SLVSE13J 6.4.1; for the zener it's the usual junction rule, not a datasheet figure).
    # Fixed: R801 -> CHG_INH_RAW -> the CH6 divider 10M + 1M to GND with the wire open, <= 3.4 V / 11.01M = 0.31 uA.
    # TLV7031 IB 2 pA typ x 2 and C801's insulation (EST <= 1 nA): negligible.
    ir_dz, vr_dz, fixed = 3.0e-6, 4.0, 3.4 / 11.01e6
    for vcc in (3.2, 3.4):
        op = (vcc - (ir_dz + fixed) * rp * (1 + tol)) / vcc
        print("  open wire at %.1f V: >= %.3f with D802 at its 25 C limit (%.1f uA at %.0f V) + %.2f uA fixed (high "
              "threshold max %.3f): margin %.3f" % (vcc, op, ir_dz * 1e6, vr_dz, fixed * 1e6, vhi[1], op - vhi[1]))
    edge = (V33[0] * (1 - vhi[1]) - 0.008 - CMP_HYS) / (rp * (1 + tol))
    print("  blind-band edge: an open wire reads 'unplugged' above %.1f uA on the node (3V3 3.2 V, high threshold max "
          "%.3f, 8 mV offset, %.1f mV half-hysteresis, R802 +1 %%)" % (edge * 1e6, vhi[1], CMP_HYS * 1e3))
    top = (V33[2] * (1 - vlo[0]) + 0.008 + CMP_HYS) / (rp * (1 - tol))
    print("  blind band: from %.1f uA to %.1f uA an open wire can read 'unplugged'; above that it reads 'charger in' "
          "again (3V3 3.4 V, low threshold min %.3f, R802 -1 %%)" % (edge * 1e6, top * 1e6, vlo[0]))
    t_edge = 25 + 10 * log((edge - fixed) / ir_dz) / log(2)
    print("  D802 at its 25 C limit reaches the edge at ~%.0f C if it doubles every 10 C (EST). A typical part leaks "
          "far less (EST), but the datasheet bounds only 25 C: bench-check the open-wire reading hot (README)" % t_edge)
    print("  the old part, BZT52C5V6: no IR limit at 3.4 V in DS18004 (1 uA at 2 V only), so no bound at all")
    vz_hot = 6.6 + 3.7e-3 * (70 - 25)
    print("  D802 clamp with 29.4 V on the pin: <= (29.4 - 5.8) / 9.9k = %.1f mA; VZ <= 6.6 V at 5 mA, <= %.2f V at "
          "70 C (+3.7 mV/C max): under the TLV7031 inputs' 7 V (SLVSE13J 5.1). Back into 3V3 through R802: <= %.0f uA"
          % ((29.4 - 5.8) / 9.9e3 * 1e3, vz_hot, (vz_hot - 3.2) / (68e3 * 0.99) * 1e6))
    print("  idle (always-on 3V3): EOL path 3.3 V / 146k = %.1f uA unplugged (%.0f uA with a charger in), window divider "
          "%.2f uA, 2 x TLV7031 0.67 uA typ (1.8 max), 1G11 ~0.1 uA typ" % (3.3 / 146e3 * 1e6, 3.3 / 78e3 * 1e6, 3.3 / 3.5e6 * 1e6))
    print("  blind band (checker nit 7): a broken wire whose loose end leaks to pack negative through ~17.5k-157k, or "
          "12.9-36 uA of leakage on CHG_INH_N (the band above), reads 'unplugged, wire intact'")
    # MainBoardMerge5 1c (CheckH7ShimAnswers, board problem 1): R1528 100k from CHG_E to always-on 3V3 (was to GND).
    # Charger absent: U801 (LVC1G14) low -> R803 10k -> CHARGER_PRESENT -> R1552 0R -> CHG_E -> R1528 100k -> 3V3.
    # Sources: SN74LVC125A SCAS290T (Rev. Sept 2024, TI) §5.3 VIL 0.8 V at VCC 2.7-3.6 V, 0.7 V at 2.3-2.7 V; §5.5 II
    # +-5 uA (-40..85 C), +-20 uA (to 125 C). TCA9535 SCPS201F §(rec. op.) VIL 0.3 x VCC. SN74LVC1G14 SCES218AA VOL
    # 0.1 V at 100 uA. 3V3 3.2-3.4 V EST; resistors 1 %. Leak = the buffer (II) + U504 P12 (1 uA) + D801. D801 (BAT54S):
    # MainBoardMerge5 step 2 text fixes (checker's re-check of 663aeb3, nit 4): Diodes' typical reverse-current curve
    # (Datasheets/Diodes-BAT54-A-C-S.pdf, Fig. 2) reads ~2 uA at 75 C and 3 V, so ~3-4 uA at 85 C: 4 uA used (was ~1 uA
    # EST). No D801 figure is read at 125 C, so that row counts only the buffer's 20 uA + 1 uA: a lower bound.
    # MainBoardMerge5 step 3 (checker's CheckZio nit 3): D801's 4 uA is a TYPICAL-curve estimate (EST), not a bound;
    # the BAT54S sheet gives a maximum only at 25 C. The 'worst 85 C' rows use it as the best figure on file.
    for tag, v3, vol, r8, r28, leak in (("typ", 3.3, 0.0, 10e3, 100e3, 0.0),
                                         ("worst 85 C, D801 typical-curve EST", 3.4, 0.1, 10.1e3, 99e3, 10e-6),
                                         ("125 C, without D801 (lower bound)", 3.4, 0.1, 10.1e3, 99e3, 21e-6)):
        vlo = vol + (v3 - vol) * r8 / (r8 + r28) + leak * (r8 * r28 / (r8 + r28))
        print("  CHG_E low, charger absent (%s): %.2f V (LVC125A VIL 0.70 V at MOD_3V3 2.3-2.7 V, 0.80 V at >= 2.7 V; "
              "TCA9535 P12 VIL ~0.99 V)" % (tag, vlo))
    vih_p12 = 0.7 * 3.2
    for tag, leak in (("85 C, D801 4 uA typical-curve EST", 10e-6), ("125 C, without D801 (lower bound)", 21e-6)):
        vh = 3.2 - leak * 101e3
        print("  CHG_E high with R803 or R1552 open (%s): >= %.2f V (3V3 3.2 V, 101k, %d uA of leakage). PD1 (LVC125A "
              "VIH 2.0 V): %s. U504 P12 (TCA9535 VIH 0.7 x 3.2 = %.2f V): %s"
              % (tag, vh, round(leak * 1e6), "'charger in', fails safe" if vh >= 2.0 else "NOT assured",
                 vih_p12, "'charger in'" if vh >= vih_p12 else "NOT assured, may read either way"))
    print("  So an open R803 may leave PD1 'charger in' and P12 'no charger'. PD1 alone decides arming in mode B, so the "
          "robot still refuses to arm (fails safe), and Firmware's PD1/P12 disagreement check flags the mismatch. Not "
          "assured at 125 C (a board inside the robot isn't expected near 125 C; 85 C is the design case)")
    print("  JP801 bridged: CHARGER_PRESENT, and CHG_E through R1552 0R, at 0 V: PD1 and P12 read 'no charger' (the "
          "override); R1528 adds 33 uA on 3V3 while bridged. Park: +30 uA on 3V3 with no charger (~+5.7 uA from the "
          "pack), 0 with one in (was 30 uA with one in, into the old pull-down)")
    # checker fix 2: MODE_E high. 3V3_PERIPH -> R1801 10k -> ONB_N (R1826 1M down) -> R1803 47k -> ONB_SNS -> R1550 0R
    # -> MODE_E, pull-down R1529. LVC125A input current +-5 uA (TI SCAS290). EST rail 3.2 V min
    for rpd in (100e3, 1e6):
        v_onb = 3.2 * 1e6 / (1e6 + 10e3)
        rth = (10e3 * 1e6 / 1.01e6) + 47e3
        vh = v_onb * rpd / (rpd + rth) - 5e-6 * (rth * rpd / (rth + rpd))
        print("  MODE_E high with a %s pull-down: >= %.2f V (VIH 2.0 V)" % ("100k" if rpd < 5e5 else "1M", vh))
    # checker fix 5: LM2936 output network
    print("  U1201 LM2936-3.3 output: 2 x 22 uF 25 V X7R 1210 (44 uF nominal; >= 30 uF EST after DC bias at 3.3 V, "
          "-15 %% temperature, -10 %% tolerance) behind R1212 1R: ESR ~1 ohm, inside 0.3-8 ohm (TI SNOSC48O §8.2 p.14, "
          "§8.2.2.2 p.15). A 20 mA load step costs %.0f mV at the 3V3M_ESR node before the loop responds" % (20e-3 * 1 * 1e3))
    # checker nits 10 and 11: ratios Firmware must use
    print("  Mode B /15 dividers: 140k / (10k || 1M) -> 1 / %.2f (R1530/R1531 1M across the 10k 0.1 %% bottoms)"
          % ((140e3 + 10e3 * 1e6 / 1.01e6) / (10e3 * 1e6 / 1.01e6)))
    print("  CHG3 (ADS7828 CH6): 1M / 11M = 1/11 (was 0.82/10.82). Levels with the end-of-line resistor: charger in "
          "~0.03 V, unplugged ~0.16 V, open wire ~0.30 V (EST from the window fractions x 3.3 V / 11)")


def nucleo():
    """MainBoardNucleo (2026-12-26, fix pass after the checker): the Nucleo's power and the new I/O. Loads are EST
    until the display, relay board and expansion modules are chosen. Pack 16.0-29.4 V (checker N3). Buck efficiency
    85 % EST. LMR36520 numbers from TI-LMR36520.pdf (SNVSBF0C): VFB 0.985-1.015 V and ILS-LIMIT 2.8 A max (p.6),
    Eq. 3 (p.18), the 20-40 % ripple band (§8.2.1.2.3)."""
    print("MainBoardNucleo: Nucleo power and I/O (fix pass)")
    for name, top, bot in (("NUC_VIN", 100e3, 15.0e3), ("5V_AUX", 100e3, 24.9e3), ("TRK_5V", 100e3, 24.9e3)):
        nom = 1.0 * (1 + top / bot)
        lo = 0.985 * (1 + top * 0.99 / (bot * 1.01))
        hi = 1.015 * (1 + top * 1.01 / (bot * 0.99))
        print("  %-7s = 1 V x (1 + 100k/%.1fk) = %.2f V nominal, %.2f-%.2f V (1 %% parts, VFB +-1.5 %%); RFBT 100k, no CFF "
              "needed (SNVSBF0C §8.2.1.2.2)" % (name, bot / 1e3, nom, lo, hi))
    print("  NUC_VIN must sit in 7-11 V (UM2408 Table 5 p.19, JP2 on 3-4): OK. 3V3 buck keeps 1M/432k (always on: idle) "
          "with CFF = 3.31 x 44u / (120 x 1M x sqrt(1/3.31)) = %.1f pF (Eq. 9)" % (3.31 * 44e-6 / (120 * 1e6 * (1 / 3.31) ** 0.5) * 1e12))
    nuc_i = 0.45                                        # SRC: UM2408 Table 5 p.19, VIN 7-9 V: 450 mA
    loads5 = [("display, 5V_DISP (EST)", 0.25), ("relay board, 5V_RLY (EST)", 0.30),
              ("expansion 5V_EXP (PTC hold, worst)", 0.50), ("EXP_3V3 LDO (budget)", 0.10), ("CAN VDD (EST)", 0.07)]
    p_nuc = 7.67 * nuc_i
    p_5 = 5.0 * sum(i for _, i in loads5)
    pin = (p_nuc + p_5) / 0.85
    print("  loads: Nucleo %.2f W (450 mA at 7.67 V, UM2408 max); 5V_AUX %.2f W (%s)"
          % (p_nuc, p_5, ", ".join("%s %.2f A" % x for x in loads5)))
    for vin in (16.0, 20.0, 29.4):
        print("  MOD_VIN in at %.1f V: %.2f A worst EST through F_MOD (1 A) and Q_MOD (>= 1.5 A)" % (vin, pin / vin))
    print("  Nucleo VIN budget (UM2408 Table 5: 450 mA at 7-9 V for the whole board, through its LD1117 and ST1L05): our "
          "MOD_3V3 loads are <= ~7 mA worst EST (I2C pull-ups 6 x 4.7k when low 4.2 mA, bumper pull-ups 0.66 mA with "
          "the switches closed, CAN TXD/strap/CS pull-ups ~1 mA, 7 LVC buffers ~uA, MCP2562FD VIO < 1 mA EST). "
          "EXP_3V3 no longer draws on it")
    print("  EXP_3V3: AP2112K-3.3 from 5V_AUX, budget 100 mA: 1.7 V x 0.1 A = 0.17 W, ~31 K rise at 184 K/W (SOT-25, "
          "Diodes-AP2112.pdf); PTC 0.1 A hold after it")
    for L_, l_name in ((22e-6, "NUC_VIN 22 uH"), (15e-6, "5V_AUX 15 uH")):
        vo = 7.67 if "NUC" in l_name else 5.02
        rip = vo * (1 - vo / 29.4) / (L_ * 400e3)
        print("  %s at 400 kHz, 29.4 V in: ripple %.2f A p-p, K = %.2f of 2 A (TI 20-40 %%); Isat: SRN6045TA-220M 3.3 A, "
              "-150M 3.8 A (Bourns-SRN6045TA.pdf) >= ILS-LIMIT 2.8 A max" % (l_name, rip, rip / 2.0))
    print("  bumpers (MainBoardOptoInputs: through optos, see opto_inputs()): 10k pull-up x 100 nF = %.1f ms on the hit "
          "edge; a closed switch costs ~4.5 mA LED + %.2f mA pull-up each from MOD_3V3" % (10e3 * 100e-9 * 1e3, 3.3 / 10e3 * 1e3))
    print("  idle (parked): sheet 21 is all on MOD_VIN / MOD_3V3 / 5V_AUX / EXP_3V3, off while parked = 0. The 3-pad "
          "links change no part's state. Unchanged: 41.5 uA typ, 52.7-69.2 hot from the pack (before MainBoardOptoInputs: see idle())")
    print("  mode A only: the K1_ALLOW 3-pad at A holds Q_K1_ALLOW's gate at 3V3 through R779 100k: %.0f uA on always-on "
          "3V3, ~%.1f uA from the pack at the 3V3 buck's ratio (as R611 in Draft7)" % (3.3 / 100e3 * 1e6, 3.3 / 100e3 * 1e6 * 0.19))

def opto_inputs():
    """MainBoardOptoInputs (2026-12-31): the five opto inputs (ESTOP_SENSE, Start x2, bumpers x2). LTV-817S-TA1-C
    (rank C): Research/2026-12-30-OptoInputReview.md with the checker's fixes, and the check of 01c8447
    (Reports/2026-12-31-CheckOptoInputs.md). BAS416: Datasheets/Nexperia-BAS416-viaLCSC.pdf printed p.3 ("3 / 10"), VF max 0.9 V at
    1 mA, 1.0 V at 10 mA (25 C; no cold maximum given)."""
    rail = (3.2, 3.3, 3.4)
    i_out = rail[1] / 10e3          # what a 10k to 3.3 V needs the opto to sink (or source)
    print("\n== MainBoardOptoInputs: LED current, 330R 1 % from a 3.3 V rail")
    cases = (("optimistic (BAS416 0.75 V EST, LED 1.2 V)", rail[0], 1.2, 0.75, 1.01),
             ("typical (BAS416 0.7 V, LED 1.1 V; EST)", rail[1], 1.1, 0.7, 1.0),
             ("datasheet worst (BAS416 0.95 V at ~4 mA, between p.3's 0.9 V @ 1 mA and 1.0 V @ 10 mA; LED 1.25 V EST)",
              rail[0], 1.25, 0.95, 1.01),
             ("maximum (3.4 V, hot: LED 1.0 V, BAS416 0.6 V; EST)", rail[2], 1.0, 0.6, 0.99))
    led = {}
    for name, v, vf, vd, rt in cases:
        led[name.split()[0]] = (v - vf - vd) / (330 * rt)
        print("  %-110s %.2f mA" % (name, led[name.split()[0]] * 1e3))
    i_w = led["datasheet"]
    rank_c = 2.0 * 0.85 * 0.70 * 0.5     # rank C 200 % x ~0.85 at 3 mA (Fig. 5) x 0.70 at 85 C (Fig. 7) x 0.5 aging
    print("  rank-C floor at the datasheet-worst LED current: 200 %% x 0.85 x 0.70 x 0.5 = %.0f %% -> sinks %.2f mA vs "
          "%.2f mA needed (x%.1f): THIS governs" % (rank_c * 100, rank_c * i_w * 1e3, i_out * 1e3, rank_c * i_w / i_out))
    print("  the board's 10 %% rule: %.2f mA at the datasheet-worst current (x%.2f: NOT met), %.2f mA at the optimistic "
          "minimum (x%.2f). Meets 10 %% only at typical VF; a shortfall reads the safe state"
          % (0.1 * i_w * 1e3, 0.1 * i_w / i_out, 0.1 * led["optimistic"] * 1e3, 0.1 * led["optimistic"] / i_out))
    for leak in (0.1e-6, 20e-6):
        print("  dark current %.1f uA (%s) into 10k: %.3f V -> a HIGH stays >= %.2f V (TCA VIH %.2f V), a LOW <= %.3f V "
              "('123 VIL 0.8 V)" % (leak * 1e6, "25 C max, p.8" if leak < 1e-6 else "hot worst, EST", leak * 10e3,
                                    rail[0] - leak * 10e3, TCA_VIH * rail[2], leak * 10e3))
    # REMOTE_START into START_RAW: U501 P4 -> R_RS 330R -> D_RS (BAS416) -> START_RAW, R_ST_PD 10k; START_RAW -> R703
    # 10k -> START_DB (C701 2.2 uF) -> U701 B. check_netlist.py enforces the worst case from the netlist values.
    for case, v33, vdrop, vd, rrs, rpd, leak, cx in (
            ("typ", 3.3, 0.0, 0.6, 330, 10e3, 0, 1.0),
            ("worst", 3.2, 0.013, 0.9, 330 * 1.015, 10e3 * 0.985, 1e-6, 1.1)):
        v = (v33 - vdrop - vd) * rpd / (rpd + rrs) - leak * 10e3
        tau = (10e3 * RES[2] + rrs * rpd / (rrs + rpd)) * 2.2e-6 * cx
        t = -tau * log(1 - LVC_VIH / v) if v > LVC_VIH else float("inf")
        print("  REMOTE_START %s (R_RS 330R): START_RAW %.2f V (VIH %.1f V), START_DB crosses ~%.0f ms after P4 rises "
              "(tau %.0f ms); Firmware holds >= 100 ms" % (case, v, LVC_VIH, t * 1e3, tau * 1e3))
    print("    worst = 3V3 3.2 V, TCA9534 VOH drop 13 mV (<= 50 ohm, TI p.6), BAS416 0.9 V max (p.3, 1 mA; its current here "
          "is ~0.22 mA, which offsets cold), R_ST_PD -1.5 %, R_RS +1.5 %, U701 1 uA through R703, C701 +10 %. "
          "With the old 1k: ~2.06 V and ~93 ms. check_netlist (re-check of a0b9da1) fails below 2.10 V or past 80 ms")
    print("  running loads: ESTOP_SENSE ~%.1f mA on 3V3_PERIPH while released; each bumper ~%.1f mA LED + %.2f mA pull-up "
          "on MOD_3V3 while not hit (both ~%.1f mA); Start x2 ~%.1f mA + %.2f mA on 3V3 only while pressed"
          % (led["typical"] * 1e3, led["typical"] * 1e3, i_out * 1e3, 2 * (led["typical"] + i_out) * 1e3,
             led["typical"] * 1e3, i_out * 1e3))
    print("  parked: ESTOP and bumpers 0 (3V3_PERIPH, MOD_3V3 off); Start x2 0 unless pressed, plus dark current "
          "(idle(): ~0 typ, ~6 uA hot worst on 3V3 = ~1.1 uA from the pack, EST)")
    print("  parked FAULT (accepted): a held or stuck Start contact, a J701 7-8 short or a shorted C743 / C406 draws "
          "~%.1f mA per contact on 3V3 (~%.1f mA from the pack); before, ~33 uA" % ((led["typical"] + i_out) * 1e3,
                                                                                (led["typical"] + i_out) * 1e3 * 0.19))

def f102_hold():
    """The PTCs that see the pack (re-check of a0b9da1 and the lead's follow-ups, MainBoardOptoInputs 3-5): F102
    (F_SAFETY), F701 (F_PRE), F103 (F_MBUS), F702 (PTC_DIS). Hold at 29.4 V with cold coils, against each datasheet's
    hot derating (Datasheets/LUTE-*.pdf); and the BUS_RDY tap moved to the J102 side of F103. MainBoardOptoInputs 7:
    F103 is a one-time fuse (Bel 0679L2000): its rating against the precharge and the steady load, no PTC hold."""
    print("\n== PTCs on the pack: F102, F701, F103, F702 (MainBoardOptoInputs 3-5) ==")
    v = 29.4
    con = v / (24 / 0.25 * 0.9)        # contactor coil 0.25 A at 24 V (TO VERIFY, LEV100 unread), -10 % cold
    k1 = v / (1152 * 0.9)              # K1 G5V-2 DC24 coil 1152 R (Omron), -10 % cold, pull-in through Q_START
    small = [("R733 10k SAFETY_24V -> TRIP_A LED", (v - 2.0) / 10e3), ("R732 10k CHAIN_K -> ARM_A LED", (v - 2.0) / 10e3),
             ("coil-sense opto string 10k across K1", (v - 2.4) / 10e3), ("CON_GH 10k -> DZ_CON_G", 1.7e-3),
             ("100k / 1M dividers and gate pulls (7)", 5 * v / 100e3 + 2 * v / 1e6)]
    tot = con + k1 + sum(i for _, i in small)
    print(" F102 (F_SAFETY): C41414038 LUTE 2512L100/60QR, 2512 (LUTE-2512L p.1, p.3)")
    print("  contactor coil %.0f mA (0.25 A nominal, TO VERIFY; cold coil at %.1f V)" % (con * 1e3, v))
    print("  K1 coil %.1f mA (cold, %.1f V)" % (k1 * 1e3, v))
    for n, i in small:
        print("  %s %.1f mA" % (n, i * 1e3))
    print("  total %.0f mA worst (precharge is on F_PRE; SW_24V is fed from PACK_PROT by Q_SW24, not this fuse)" % (tot * 1e3))
    for t, ih in ((25, 1.00), (60, 0.69), (70, 0.54), (85, 0.50)):
        print("  hold at %2d C %.2f A (datasheet): margin x%.2f" % (t, ih, ih / tot))
    print("  trip 1.80 A at 25 C; <= 0.5 s at 8 A; 60 V max; 50 A max fault current (was C56705121: 10 A; C960026: 30 V)")
    # F701 (F_PRE, PACK_PROT) and F103 (F_MBUS, the pack through the contactor) carry the precharge current
    i0 = (v - 1.0 - 1.0) / 27.0         # R_PRE 27R, D_PRE S2M + D_PRE2 ES2D ~1 V each at 1 A (EST)
    tau = 0.23                          # R_PRE note: 7.04 mF +20 % of drive capacitance
    print(" precharge through F701 and F103: %.2f A peak at %.1f V, tau %.2f s, I2t %.2f A2s; a dead-short bus: %.2f A "
          "for the 2.21 s window (%.1f A2s)" % (i0, v, tau, i0 ** 2 * tau / 2, i0, i0 ** 2 * 2.21))
    print(" F701 (F_PRE): C56705121 LUTE 1812L100/60GRW: hold 0.58 A at 70 C < the %.2f A peak for ~%.2f s. No trip curve "
          "in its datasheet (<= 0.3 s at 8 A); a trip is unlikely (EST, BENCH at 70 C) and fail-safe: precharge stops, "
          "BUS_RDY never rises, the contactor stays open" % (i0, tau * log(i0 / 0.58)))
    # MainBoardOptoInputs 7 (the lead's call on item 72): F103 is a one-time fuse, Bel 0679L2000 (no PTC hold any more)
    print(" F103 (F_MBUS): Bel 0679L2000-01, 2 A fast-acting, 2410, 125 V AC/DC; 300 A DC at 125 V, 10 kA DC at 86 V "
          "(BelFuse-0679L-Series.pdf p.1-2): 100 % for >= 4 h, 200 % <= 5 s; 0.035 R cold, 0.24 V at 2 A, 0.48 W max; "
          "melting I2t 0.62 A2s (< 10 ms)")
    i70 = 1.97                          # p.3 derating curve, ~98-99 % at 70 C (EST, read off the plot; research note)
    print("  rating at 70 C ~%.2f A (EST, derating curve p.3). Precharge %.2f A for <= 2.21 s = %.1f %% of 2 A, "
          "%.1f %% of %.2f A (no-blow floor: 100 %% for 4 h)" % (i70, i0, i0 / 2 * 100, i0 / i70 * 100, i70))
    # steady current through F103 with the contactor closed: everything on the board-side MOTOR_BUS (design.py)
    loads = [("R413+R414 (GPIO35 / M_MB divider, 150k)", v / 150e3),
             ("R740+R741 (U707/U711 divider, 1.065M)", v / 1.0649e6),
             ("R1707+R1708 (BUS_GOOD_FAST divider, 1.075M)", v / 1.075e6),
             ("R1710+R1711 (MB_GT5 divider, 1.22M)", v / 1.22e6),
             ("D103 SMBJ33A leakage at 29.4 V (< 33 V standoff, ~1 uA class, EST)", 1e-6),
             ("C1201 100 nF", 0.0),
             ("D717 precharge feed (Q_PRE off after PRE_WIN; ~0 with the bus at the pack while it's on)", 0.0),
             ("F702 / R_DIS bleed (off while CHAIN_K is live)", 0.0),
             ("U1201 LM2936 + 3V3_MOTOR (2x 1G240, R1211 100k, R1828/R1830 10k pulled low, Iq; EST)", 5e-3)]
    tot = 0.0
    for lbl, i_ in loads:
        tot += i_
        print("   %-90s %8.3f mA" % (lbl, i_ * 1e3))
    print("  steady with the contactor closed: ~%.1f mA = %.2f %% of 2 A (%.2f %% of %.2f A at 70 C)"
          % (tot * 1e3, tot / 2 * 100, tot / i70 * 100, i70))
    worst = tot - 5e-3 + 50e-3 + v / 470
    print("  bound: LM2936 at its 50 mA rating plus a stuck-on bleed (%.0f mA): ~%.0f mA = %.1f %% of %.2f A"
          % (v / 470 * 1e3, worst * 1e3, worst / i70 * 100, i70))
    print("  regen into D103 (board side, behind F103) is the one transient through it: only with the pack cut off "
          "(contactor open while the wheels drive the bus over ~37 V). A long clamp can blow F103: a service event, "
          "fail-safe (with F103 blown, precharge can't reach the motor bus; SW_24V and the drivers stay off). "
          "Not quantified (the drivers' regen isn't documented)")
    # BUS_RDY tap moved from the board-side MOTOR_BUS to MOTOR_BUS_IN (J102 side of F103)
    for vp in (29.4, 24.0, 16.0):
        vend = vp - 2 * 0.7                       # precharge end value: two diodes at low current (EST 0.7 V each)
        vth = 0.854 * vp                          # U_BUS_RDY rising threshold, 85.4 % of CHAIN_K (~PACK_PROT)
        i_th = (vend - vth) / 27.0
        dv = i_th * 0.035                         # F103 (0679L2000) 0.035 R cold, typ
        t_th = tau * log(vend / (vend - vth)) if vend > vth else float("inf")
        dt = tau * dv / (vend - vth) if vend > vth else float("inf")
        print(" BUS_RDY tap at %.1f V pack: threshold %.2f V, precharge end ~%.2f V, crossed after ~%.2f s; at the "
              "crossing %.0f mA flows, so the J102 side reads <= %.0f mV lower than the old tap: ~%.1f ms later"
              % (vp, vth, vend, t_th, i_th * 1e3, dv * 1e3, dt * 1e3))
    print("  (the contactor's minimum wait is 0.63 s; unchanged by the move)")
    print(" F702 (PTC_DIS): C20608683 LUTE 1812L020/60GR (LUTE-1812L020 p.2, p.8): 0.20 A hold, 0.40 A trip, 60 V, 40 A, "
          "<= 0.04 s at 8 A")
    ib = v / 470
    for t, ih in ((25, 0.20), (70, 0.12), (85, 0.10)):
        print("  hold at %2d C %.2f A against the %.0f mA bleed (continuous with a welded contactor or Q726 open): x%.2f"
              % (t, ih, ib * 1e3, ih / ib))
    print("  R_DIS or Q_DIS shorted: the bus across it, it trips (0.40 A trip)")


def bus_taps():
    """MainBoardOptoInputs 6 (re-check of 7732b9b): F1101's hold on the 60 V 2920, and the numbers behind the
    R740 / R413 analysis (which side of F103 the contactor-closed test and weld detection read). Analysis only."""
    print("\n== F1101 and the bus taps (MainBoardOptoInputs 6) ==")
    print(" F1101 (F_TRK): C49326266 LUTE 2920L200/60GR: 2.00 A hold; 1.16 A at 70 C, 0.90 A at 85 C")
    for vp in (16.0, 24.0, 29.4):
        iin = 2.0 * 5.0 / 0.85 / vp
        print("  U_TRK_BUCK at its 2 A limit, 5 V, 85 %% (EST), %.1f V pack: %.2f A in: x%.2f at 70 C, x%.2f at 85 C"
              % (vp, iin, 1.16 / iin, 0.90 / iin))
    vp = 29.4
    # board-side MOTOR_BUS with F103 open: C1201 (100 nF) + the TVS, x1.5 for margin; resistive loads only (the
    # LM2936 and its load only make it faster)
    c_b = 0.1e-6 * 1.5
    loads = {"R413+R414": 150e3, "R740+R741": 1.0649e6, "R1707+R1708": 1.075e6, "R1710+R1711": 1.22e6}
    r_b = 1 / sum(1 / r for r in loads.values())
    tau_b = r_b * c_b
    v0 = vp - 0.8
    print(" Board side, F103 open, after precharge stops (PRE_WIN's end): %.0f nF (with margin) on %.0f k of dividers: "
          "tau %.1f ms" % (c_b * 1e9, r_b / 1e3, tau_b * 1e3))
    for lbl, vth in (("below U707's lowest ON threshold (CHAIN_K - 1.02 V)", vp - 0.02 - 1.02),
                     ("below U711's 60.5 % hold", 0.605 * (vp - 0.02))):
        print("  from %.1f V %s: %.2f ms" % (v0, lbl, tau_b * log(v0 / vth) * 1e3))
    print("  at the SW delay's 40 ms minimum the board side is at %.2f V: SW_EN can't rise (it needs CMP_ON then)"
          % (v0 * exp(-0.040 / tau_b)))
    print(" Motor side (the drivers' 7.04 mF, +20 % = 8.45 mF), contactor open:")
    print("  F103 intact: the bleed reaches it through F103 (0.02-0.12 R): tau %.2f / %.2f s (470 R, +5 %%), as today"
          % (470 * 7.04e-3, 470 * 1.05 * 8.45e-3))
    r772 = 1.0649e6
    r_mv = 1 / (1 / r772 + 1 / 1.0649e6 + 1 / 150e3)
    print("  F103 open, bleed on the board side: only the taps on MOTOR_BUS_IN (and the drivers' own standby, not "
          "documented) discharge it:")
    print("    R772/R773 alone (today): tau %.0f s (%.1f h); with R740 and R413 moved there too: tau %.0f s (%.0f min)"
          % (r772 * 7.04e-3, r772 * 7.04e-3 / 3600, r_mv * 7.04e-3, r_mv * 7.04e-3 / 60))
    print(" Precharge end vs U707's ON window at %.1f V (two diodes at ~1 mA: 0.40-0.50 V each hot-cold, EST): bus "
          "%.2f-%.2f V below the pack; ON fires above CHAIN_K - 0.18..1.02 V: they overlap, so with the whole bus "
          "precharged and the contactor NOT closed, CMP_ON can read 'closed' (whichever side R740 taps)"
          % (vp, 0.80, 1.00))
    tau_min = 27 * 0.95 * 7.04e-3 * 0.8
    for t in (0.05, 0.06, 0.10):
        print("  healthy precharge, fastest (27 R -5 %%, 7.04 mF -20 %% EST, tau %.3f s): %.0f %% of its end value at "
              "%.0f ms" % (tau_min, (1 - exp(-t / tau_min)) * 100, t * 1e3))
    print("  J102 unplugged or F103 open: the board side alone (~0.15 uF) charges in ~%.0f us, so it reads ~97 %% "
          "at the first poll" % (27 * 0.15e-6 * 5 * 1e6))


if __name__ == "__main__":
    f102_hold()
    bus_taps()
    opto_inputs()
    nucleo()
    h7main()
    draft11()
    layout1()
    timing()
    thresholds()
    comparator()
    leak_inputs()
    draft7()
    draft8()
    draft9()
    idle()
