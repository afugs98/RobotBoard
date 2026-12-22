"""Draft3 worst-case numbers for the README: timing chain, sense thresholds, comparator, clamps.

Run: python3 Scripts/draft3_calcs.py
Every input below is an ESTIMATE from memory (no datasheets were read): see the ASSUMPTIONS block.
Values must match Scripts/design.py; the script prints them so a reviewer can re-derive every table.
"""
from math import log

# ------------------------------------------------------------------ ASSUMPTIONS (TO VERIFY)
V33 = (3.2, 3.3, 3.4)            # always-on 3V3 (min, typ, max)
VT_POS = (1.3, 1.65, 2.0)        # 74LVC1G17/2G17 positive threshold at 3.3 V
K123 = (0.9, 1.0, 1.1)           # 74LVC1G123 tw = K * Rext * Cext
X7R = (0.75, 1.0, 1.10)          # X7R: tolerance + temperature + DC bias together
C0G = (0.95, 1.0, 1.05)
RES = (0.985, 1.0, 1.015)        # 1 % plus 100 ppm/K over -20..+70 C
# leakage into an RC node, A (+ = charges it faster). "real" = what a part does; "dsmax" = every
# datasheet maximum at once (LVC II +-5 uA, hot BAS416 0.1 uA, hot FET IDSS 0.1 uA)
LEAK = {"real": (-0.1e-6, 0.1e-6), "dsmax": (-5.1e-6, 5.2e-6)}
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
    return tuple(K123[i] * R * RES[i] * C * cap_tol[i] for i in range(3))


# ------------------------------------------------------------------ design values (= design.py)
R_DB, C_DB = 10e3, 2.2e-6          # Start debounce (R703/C701)
K1_OPERATE = (0.003, 0.006, 0.010)  # G5V-2 operate time, s (estimate)
R_PW, C_PW = 499e3, 3e-6           # U706 PRE_WIN: 499k, 3 x 1 uF C0G
R_CD, C_CD = 100e3, 4.7e-6         # contactor delay R717/C706 (X7R)
R_SD, C_SD = 100e3, 4.7e-6         # SW delay R738/C712 (X7R), charges from PRE_DONE
CON_PULLIN = 0.05                  # contactor pull-in, s (spec's figure)
SW_TURNON = 0.002                  # Q712 -> Q710 gate -> LM74700, s


def fmt(t):
    return "%.2f / %.2f / %.2f s" % t


def timing():
    print("== Timing (min / typ / max)")
    for case in ("real", "dsmax"):
        db = rc_range(R_DB, C_DB, X7R, case)
        st = tuple(db[i] + K1_OPERATE[i] for i in range(3))
        pw = oneshot(R_PW, C_PW, C0G)
        cd = rc_range(R_CD, C_CD, X7R, case)
        sd = rc_range(R_SD, C_SD, X7R, case)
        tot = tuple(pw[i] + sd[i] + SW_TURNON for i in range(3))
        start_sw = tuple(st[i] + tot[i] for i in range(3))
        print("-- leakage case:", case)
        print("  Start -> CHAIN_K          ", fmt(st))
        print("  PRE_WIN (U706)            ", fmt(pw))
        print("  contactor delay           ", fmt(cd), " +pull-in max %.2f s" % (cd[2] + CON_PULLIN))
        print("  margin: PRE_WIN min - (CD max + pull-in) = %.2f s (need >= 0.20)" % (pw[0] - cd[2] - CON_PULLIN))
        print("  SW delay after PRE_WIN    ", fmt(sd))
        print("  CHAIN_K -> SW_24V         ", fmt(tot), "(need min > 1.2 s)")
        print("  Start -> SW_24V           ", fmt(start_sw), "(Firmware: ~2.5 s)")
        print("  U706 dead: PRE_DONE never sets -> SW_24V never on")
    # energy in R_PRE for the longest window into a shorted bus
    v = 29.4 - 2 * 0.9
    p = v * v / 47.0
    print("  R_PRE: %.1f W peak into a dead bus; %.0f J over the longest window (%.2f s)" % (p, p * pw[2], pw[2]))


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
    print("\n== P7 opto (R_OPT 10k 1 %, LED Vf 1.4 V max, CTR 10 % worst, pull-up 100k, need < 0.4 V)")
    for pack in (16.0, 20.0, 29.4):
        vcoil = pack - DROP_TO_CHAINK - 0.2
        i_led = (vcoil - 1.4) / (10e3 * 1.01)
        i_need = (V33[2] - 0.4) / (100e3 * 0.99)
        print("  pack %4.1f V: LED %.2f mA -> CE >= %.0f uA vs %.0f uA needed (x%.1f); R_OPT %.0f mW"
              % (pack, i_led * 1e3, i_led * 0.1e6, i_need * 1e6, i_led * 0.1 / i_need, (pack - 1.2) ** 2 / 10e3 * 1e3))


def comparator():
    print("\n== Comparators: U_CMP (ON test, + MB_DIV / - CK_DIV) and U_CMP_HOLD (hold test, - CK_DIV60).")
    print("   MB_CMP = CMP_ON OR (CMP_HOLD AND SW_EN). 0.1 % resistors; offset not included (TLV7031 VOS TO VERIFY)")
    Rt, Rb = 1e6, 64.9e3
    Rct, Rmid, Rbot = 1e6, 24.3e3, 39.2e3
    kb = Rb / (Rt + Rb)
    kon = (Rmid + Rbot) / (Rct + Rmid + Rbot)
    koff = Rbot / (Rct + Rmid + Rbot)
    spread = 0.004   # 0.1 % parts: about +-0.2 % per divider ratio, both dividers
    for ck in (16.0, 20.0, 22.0, 25.0, 29.4):
        on = ck * kon / kb
        off = ck * koff / kb
        print("  CHAIN_K %4.1f V: ON above %5.2f V (CHAIN_K %+.2f V, +-%.2f V); hold until below %4.1f V (%.1f %%)"
              % (ck, on, on - ck, on * spread, off, 100 * off / ck))
    print("  1 mV of comparator offset = %.0f mV at the bus" % (1 / kb))


def leak_inputs():
    print("\n== Zener-clamped inputs: pull-up vs leakage (VCC min 3.2 V)")
    # ESTOP_SENSE -> TCA9534 P1 only. Pull-up and VIH share the rail: need I*R <= (1 - 0.7) * VCC
    rpu = 220e3
    allow = (1 - TCA_VIH) * V33[0] / rpu
    print("  ESTOP_SENSE: 220k to 3V3; reads high while leakage <= %.1f uA (VCC 3.2 V); TCA II 1 uA "
          "-> zener IR(3.3 V, hot) must be <= %.1f uA" % (allow * 1e6, allow * 1e6 - 1))
    # CHG_INH_N -> U702, U801 (LVC), Q_CHG gate, R708 10M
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
