"""Worst-case numbers for the README (Draft4): timing chain, sense thresholds, comparators, leakage.

Run: python3 Scripts/design_calcs.py      (was draft3_calcs.py)
Inputs marked SRC come from Jobs/2026-12-RobotBoard/Research/DatasheetChecks-2026-12-22.md (TI SCES586E for the
'123, TI's TLV7031 product page); everything else is an ESTIMATE (TO VERIFY).
Values must match Scripts/design.py; the script prints them so a reviewer can re-derive every table.
"""
from math import log

# ------------------------------------------------------------------ ASSUMPTIONS
V33 = (3.2, 3.3, 3.4)            # always-on 3V3 (min, typ, max)
VT_POS = (1.3, 1.65, 2.0)        # 74LVC1G17/2G17 positive threshold at 3.3 V (est)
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
    for i, sgn in ((0, +1), (1, 0), (2, -1)):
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
PW_A, PW_B = 1.00e6, 1.65e6        # PW_TAP divider
K_PW = PW_B / (PW_A + PW_B)
R_WDT, C_WDT = 165e3, 3e-6         # U601 (3 x 1 uF C0G)
R_WDT_JP = {"open": R_WDT, "1-2 (default)": R_WDT / 2, "2-3": 1 / (1 / R_WDT + 1 / 71.5e3)}
R_ST, C_ST = 49.9e3, 1e-6          # U701 Start one-shot (X7R)
R_TMR, C_TMR = 1e6, 2e-6           # shared timer R717 / C706 + C_TMR2 (C0G), from K_BUF
TMR_A, TMR_B, TMR_C = 1.96e6, 825e3, 1.18e6
K_CON = TMR_C / (TMR_A + TMR_B + TMR_C)
K_PD = (TMR_B + TMR_C) / (TMR_A + TMR_B + TMR_C)
R_SD, C_SD = 100e3, 1e-6           # SW delay R738/C712 (1 uF X7R), charges from PRE_DONE
CON_PULLIN = 0.05                  # contactor pull-in, s (spec's figure)
SW_TURNON = 0.002                  # Q712 -> Q710 gate -> LM74700, s


def fmt(t):
    return "%.2f / %.2f / %.2f s" % t


def timing():
    print("== Timing (min / typ / max)")
    pw = ratio_timer(R_PW, C_PW, K_PW, I_BAS416)
    cd = ratio_timer(R_TMR, C_TMR, K_CON, I_BAS416)
    pd = ratio_timer(R_TMR, C_TMR, K_PD, I_BAS416)
    print("  PRE_WIN (U706 comparator, k=%.3f)            %s" % (K_PW, fmt(pw)))
    print("  contactor delay (U_CON_TMR, k=%.3f)          %s  (+ pull-in: max %.2f s)" % (K_CON, fmt(cd), cd[2] + CON_PULLIN))
    print("  PD_OK (U_PD_TMR, k=%.3f)                     %s  (need min >= 1.2 s)" % (K_PD, fmt(pd)))
    print("  margin: PRE_WIN min - (contactor max + pull-in) = %.2f s (need >= 0.20)" % (pw[0] - cd[2] - CON_PULLIN))
    print("  margin: PRE_WIN min - PD_OK max = %.2f s (need > 0, or a good arm latches 0)" % (pw[0] - pd[2]))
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
    v = 29.4 - 2 * 0.9
    p = v * v / 47.0
    print("  R_PRE: %.1f W peak into a dead bus; %.0f J over the longest window (%.2f s)" % (p, p * pw[2], pw[2]))
    print("  sensitivity: reset FET leakage 1 uA instead of %.1f uA -> PRE_WIN max %.2f s, PD_OK max %.2f s"
          % (I_FET_RST * 1e6, ratio_timer(R_PW, C_PW, K_PW, I_BAS416, 1e-6)[2],
             ratio_timer(R_TMR, C_TMR, K_PD, I_BAS416, 1e-6)[2]))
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


def leak_inputs():
    print("\n== Zener-clamped inputs: pull-up vs leakage (VCC min 3.2 V)")
    # ESTOP_SENSE -> TCA9534 P1 only. Pull-up and VIH share the rail: need I*R <= (1 - 0.7) * VCC
    rpu = 100e3
    allow = (1 - TCA_VIH) * V33[0] / rpu
    print("  ESTOP_SENSE: 100k to 3V3 (Draft4 fallback); reads high while leakage <= %.1f uA (VCC 3.2 V); TCA II 1 uA "
          "-> zener IR(3.3 V, hot) must be <= %.1f uA" % (allow * 1e6, allow * 1e6 - 1))
    # CHG_INH_N -> U703B, U801 (LVC Schmitt inputs), Q_CHG gate, R708 10M
    rpu = 68e3
    for case, lvc, z in (("real", 0.1e-6, 1e-6), ("dsmax", 5e-6, 3e-6)):
        ileak = 2 * lvc + z + 0.1e-6 + V33[0] / 10e6
        print("  CHG_INH_N (%s): 68k, leakage %.1f uA -> %.2f V high (LVC VIH 2.0 V); charger in: %.2f V low (VIL 0.8 V)"
              % (case, ileak * 1e6, V33[0] - ileak * rpu, V33[2] * 10e3 / (10e3 + rpu)))


if __name__ == "__main__":
    timing()
    thresholds()
    comparator()
    leak_inputs()
