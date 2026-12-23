"""Power board V1 Draft1: losses, thresholds, VREF range, gate timing, charge pump, rails.

Run: python3 Hardware/V1/PowerBoard/Scripts/design_calcs.py
Every input is tagged with its source: a datasheet page (files in Jobs/2026-12-RobotBoard/Datasheets/) or
EST (estimate, stated). Values must match design.py; the script prints them so a reviewer can re-derive them.

Loss method: the same as Research/PowerStageDatasheetChecks-2026-12-23.md section 6 (the addendum's appendix D),
re-run with the CSD18540Q5B datasheet's own Qgs and Qg(th) (that note had to assume Qgs2 ~ 5 nC).
"""

# ------------------------------------------------------------------ operating point (ASSUMED A5, report sect. 1)
I_CONT = 40.0          # A per wheel, long spin (ASSUMED A5)
I_LIM = 60.0           # A per wheel, current limit (ASSUMED A5)
F_PWM = 20e3           # Hz (addendum D: stay at 20 kHz)
DUTY = 0.5             # worst-ish case for switching + conduction split (addendum D, notes sect. 6)
V_BUS = (24.0, 29.4)   # V, nominal to full charge (report sect. 3)

# ------------------------------------------------------------------ DRV8701 (TI SLVSCX5B)
I_SRC, I_SNK = 0.150, 0.300   # A, IDRIVE 68k to AVDD (Table 5 p20; typical only, no min/max)
T_DRIVE = 2.5e-6              # s, peak-current window (p8 / p19)
T_DEAD_DIG = 150e-9           # s, digital dead time (p21)
I_VCP = 12e-3                 # A, charge pump capacity at VM > 12 V (p7)
AV = (18.0, 20.0, 22.0)       # V/V, 50 < VSP < 200 mV (p8)
VOFF = (0.0, 0.050, 0.250)    # V, SO offset (p8: typ 50 mV, max 250 mV, no min given -> 0)
VREF_MIN_OP = 0.3             # V (p5 / p8)
AVDD = (4.4, 4.8, 5.2)        # V (p7)
T_OFF, T_BLANK = 25e-6, 2e-6  # s (p8)
I_DRV_SUPPLY = 9.5e-3         # A, VM supply current max (p7, as quoted in the datasheet-check note)

# ------------------------------------------------------------------ FETs
# High side CSD18540Q5B (TI SLPS488B p3)
HS = dict(rds25=2.2e-3, hot=1.5, qg10=(41e-9, 53e-9), qgs=8.8e-9, qgth=6.3e-9, qgd=6.7e-9, qoss=83e-9,
          qrr=145e-9, rthjc=0.8)
# hot factor 1.5 at Tj ~ 125 C: EST (the datasheet gives it only as a curve, not read here)
# Low side IPT007N06N (Infineon Rev 2.3 p4, Diagram 9 p8)
LS = dict(rds25=0.75e-3, hot=1.33, qg10=(216e-9, 287e-9), qg95=(207e-9, 274e-9), qgs=67e-9, qgth=47e-9,
          qgd=39e-9, qoss=227e-9, qrr=144e-9, rthjc=0.4)
VSD = 0.85            # V, body diode at high current (IPT p5: 0.87 typ at 150 A; EST at 40 A)
VPLAT_LS = 4.2        # V (IPT p4)

# ------------------------------------------------------------------ sense parts
R_SHUNT = 1.0e-3      # Bourns CSS2H-2512R-1L00F, 1 mOhm 5 W at 70 C terminal (CSS2H-2512 p1)
P_SHUNT_RATED = 5.0
R_BUS = 1.0e-3 / 3    # three of the same in parallel (design.py p1)
INA_GAIN = 20.0       # INA240A1 (SBOS662C p1, family table)
INA_IB = 90e-6        # A typ input bias (p5)
V3 = (3.284 * 0.98, 3.284, 3.284 * 1.02)  # 3V3_PB: 1.173 V x (1 + 180k/100k); +-2 % EST (VREF 1.161-1.185, p5)
CMP_VOS = 0.008       # TLV7021 input offset 8 mV max, hysteresis 4.2 typ / 14 max mV (SLVSDM5F sect. 6.6, p7)
RTOL = 0.01


def hs_rds():
    return HS["rds25"] * HS["hot"]


def ls_rds():
    return LS["rds25"] * LS["hot"]


def losses(I, V, f=F_PWM, D=DUTY, r_shunt=R_SHUNT):
    """Per-wheel loss breakdown, sign-magnitude PH/EN, slow decay, one high-side FET hard-switched."""
    qsw = (HS["qgs"] - HS["qgth"]) + HS["qgd"]                    # Qgs2 + Qgd = 9.2 nC (datasheet now)
    p_sw = 0.5 * V * I * f * qsw * (1 / I_SRC + 1 / I_SNK)        # in the HS FET
    p_rec = (LS["qrr"] + LS["qoss"]) * V * f                       # LS Qrr + Qoss, dumped in the HS FET
    p_hs_cond = D * I * I * hs_rds()
    p_ls_sw_leg = (1 - D) * I * I * ls_rds()                       # switching leg's LS, synchronous
    p_ls_on_leg = I * I * ls_rds()                                 # other leg's LS, always on
    # dead time per PWM period (EST, constant-current gate model):
    # edge 1, HS off -> LS on: HS gate falls from Qg(th) to 0, + 150 ns, + LS rises to Vth
    t1 = HS["qgth"] / I_SNK + T_DEAD_DIG + LS["qgth"] / I_SRC
    # edge 2, LS off -> HS on: LS channel lets go near its plateau, gate still falls to 0, + 150 ns, + HS to plateau
    t2 = (LS["qgs"] - 0) / I_SNK * (VPLAT_LS / 9.5) + T_DEAD_DIG + (HS["qgs"]) / I_SRC
    p_diode = VSD * I * (t1 + t2) * f                              # in the switching leg's LS
    p_shunt = D * I * I * r_shunt                                  # shunt carries current only while driving
    fets = p_sw + p_rec + p_hs_cond + p_ls_sw_leg + p_ls_on_leg + p_diode
    return dict(sw=p_sw, rec=p_rec, hs_cond=p_hs_cond, ls_sw=p_ls_sw_leg + p_diode, ls_on=p_ls_on_leg,
                diode=p_diode, t_dead=t1 + t2, hs_total=p_sw + p_rec + p_hs_cond, fets=fets, shunt=p_shunt,
                total=fets + p_shunt)


def ichop(vref, av, voff, r=R_SHUNT):
    return (vref - voff) / (av * r)


def main():
    out = []
    p = out.append
    p("== 1. Losses per wheel (EST), mixed bridge, %.0f kHz, %.0f %% duty" % (F_PWM / 1e3, DUTY * 100))
    p("   HS CSD18540Q5B Rds hot %.2f mOhm (2.2 max x 1.5 EST); LS IPT007N06N %.2f mOhm (0.75 x 1.33, Diagram 9)"
      % (hs_rds() * 1e3, ls_rds() * 1e3))
    for I in (I_CONT, I_LIM):
        for V in V_BUS:
            L = losses(I, V)
            p("   %2.0f A %4.1f V: HS sw %.2f + rec %.2f + cond %.2f = %.2f W | LS(sw leg) %.2f (diode %.2f, "
              "dead %.2f us) | LS(on) %.2f | FETs %.2f W | shunt %.2f W | TOTAL %.2f W"
              % (I, V, L["sw"], L["rec"], L["hs_cond"], L["hs_total"], L["ls_sw"], L["diode"], L["t_dead"] * 1e6,
                 L["ls_on"], L["fets"], L["shunt"], L["total"]))
    a = losses(I_CONT, V_BUS[0]); b = losses(I_CONT, V_BUS[1])
    p("   vs addendum appendix D (7.3-7.6 W per wheel incl. a 0.4 W shunt -> 6.9-7.2 W in the FETs):")
    p("   FETs here %.1f-%.1f W. The shunt at 1 mOhm is %.1f W at 50 %% duty (%.1f W at 100 %%), not 0.4 W:"
      % (a["fets"], b["fets"], a["shunt"], I_CONT ** 2 * R_SHUNT))
    p("   the 0.4 W in appendix A/D is the 0.5 mOhm figure carried over. Total %.1f-%.1f W per wheel." %
      (a["total"], b["total"]))
    p("   Hottest FET (HS) %.1f W at 40 A -> junction %.1f K over its case (RthJC 0.8 K/W max, SLPS488B p3)" %
      (b["hs_total"], b["hs_total"] * HS["rthjc"]))
    p("   Per board (2 wheels) at 40 A: %.1f-%.1f W + drivers 1-1.6 W (addendum A) + bus shunt (below)." %
      (2 * a["total"], 2 * b["total"]))
    p("   Shunt %.1f W against its 5 W rating at a 70 C terminal: derate on the hot board (Bourns curve, TO VERIFY)"
      % (I_LIM ** 2 * R_SHUNT))

    p("")
    p("== 2. Current limit (DRV8701 p16 eq.1: I = (VREF - VOFF) / (AV x R))")
    v60 = I_LIM * AV[1] * R_SHUNT + VOFF[1]
    lo, hi = ichop(v60, AV[2], VOFF[2]), ichop(v60, AV[0], VOFF[0])
    p("   VREF for 60 A typ = %.3f V; same VREF gives %.1f-%.1f A worst case (AV 18-22, VOFF 0-250 mV)" % (v60, lo, hi))
    p("   With firmware cancelling VOFF (it reads SO at PWM 0): %.1f-%.1f A" % (I_LIM * 20 / 22, I_LIM * 20 / 18))
    p("   DAC range 0-1.5 V (main spec item 13): max limit %.1f A typ, %.1f A worst high" %
      (ichop(1.5, AV[1], VOFF[1]), ichop(1.5, AV[0], VOFF[0])))
    p("   VREF below %.1f V is outside the operating range (p5): the chopper limits at ~0 A, so 0 V = no drive." %
      VREF_MIN_OP)
    p("   VREF RC 10k x 1 uF = 10 ms (settles to 1 %% in %.0f ms). 100k port-side pull-down loads the DAC "
      "%.0f uA at 1.5 V, no divider error." % (10e3 * 1e-6 * 4.6 * 1e3, 1.5 / 100e3 * 1e6))

    p("")
    p("== 3. Short comparator (one per wheel; threshold shared)")
    th = [v * 10 / (22 + 10) for v in V3]
    th_lo = V3[0] * 10 * (1 - RTOL) / (22 * (1 + RTOL) + 10 * (1 - RTOL)) - CMP_VOS
    th_hi = V3[2] * 10 * (1 + RTOL) / (22 * (1 - RTOL) + 10 * (1 + RTOL)) + CMP_VOS
    so_typ = 2 * th[1]
    p("   SC_TH = 3V3_PB x 10k/(22k+10k) = %.3f V typ; SO is halved (4.7k/4.7k), so SO trip = %.3f V" %
      (th[1], so_typ))
    p("   = %.0f A typ. Worst case (rail +-2 %%, R 1 %%, offset 8 mV, AV, VOFF): %.0f-%.0f A"
      % (ichop(so_typ, AV[1], VOFF[1]), ichop(2 * th_lo * 0.99, AV[2], VOFF[2]), ichop(2 * th_hi * 1.01, AV[0], VOFF[0])))
    p("   Taken alone, the lowest trip (%.0f A) is only %.0f A above the limit's worst-case high (69 A). But the chop"
      % (ichop(2 * th_lo * 0.99, AV[2], VOFF[2]), ichop(2 * th_lo * 0.99, AV[2], VOFF[2]) - ichop(v60, AV[0], VOFF[0])))
    p("   limit and this trip both read the same SO (same AV, same VOFF), so what matters is SO trip / VREF:")
    p("   %.2f-%.2f V against VREF 1.25 V = x%.2f-x%.2f, i.e. the trip is always >= %.0f %% above the chop level."
      % (2 * th_lo * 0.99, 2 * th_hi * 1.01, 2 * th_lo * 0.99 / 1.25, 2 * th_hi * 1.01 / 1.25,
         (2 * th_lo * 0.99 / 1.25 - 1) * 100))
    p("   Filter 2.35k || 100 pF = %.2f us + TLV7021 260 ns (SLVSDM5F p1). The motor-short ratchet adds about 70 A per "
      "2.5 us (datasheet-check note 1.9, EST)." % (2.35e3 * 100e-12 * 1e6))
    p("   SO max swing ~AVDD (4.4-5.2 V): the divider keeps the comparator input <= 2.6 V, inside its 3.3 V "
      "common-mode range; the input itself tolerates 6 V unpowered (p5).")

    p("")
    p("== 4. Bus-current sense and regen flag")
    k = INA_GAIN * R_BUS
    mid = V3[1] / 2
    p("   Shunt 3 x 1 mOhm parallel = %.3f mOhm; INA240A1 20 V/V -> %.2f mV/A; mid = VS/2 = %.3f V"
      % (R_BUS * 1e3, k * 1e3, mid))
    p("   Linear range +-%.0f A (output swing GND+10 mV to VS-0.2 V, SBOS662C p5)" % ((mid - 0.2) / k))
    rg = [v * 10 / (39 + 10) for v in V3]
    i_rg = (mid - rg[1]) / k
    p("   RG_TH = 3V3_PB x 10k/49k = %.3f V -> REGEN_N at %.0f A regen, board total (ratiometric: the rail cancels)"
      % (rg[1], i_rg))
    spread = (RTOL * 2 * rg[1] + CMP_VOS) / k
    p("   Spread from 1 %% resistors and 8 mV offset: about +-%.0f A; shunt 1 %%: +-%.0f A" % (spread, i_rg * 0.01))
    p("   vs the firmware deceleration limit (~60 A per wheel, addendum D): 2 wheels x 60 A = 120 A total; "
      "flag at %.0f A is %.0f %% above it. If the 60 A is per board, lower it (R_RG_TOP 39k -> 22k gives %.0f A)."
      % (i_rg, (i_rg / 120 - 1) * 100, (mid - V3[1] * 10 / 32) / k))
    for I in (80, 160):
        p("   Bus shunt at %3d A: %.2f W total, %.2f W each (rated 5 W)" % (I, I * I * R_BUS, I * I * R_BUS / 3))
    p("   INA240 input bias %.0f uA through ~1 mOhm of Kelvin copper: negligible offset" % (INA_IB * 1e6))

    p("")
    p("== 5. Gate timing (constant-current model, typical charges; DRV8701 150/300 mA)")
    for name, f, q in (("HS CSD18540Q5B", HS, HS["qg10"]), ("LS IPT007N06N", LS, LS["qg95"])):
        p("   %-15s turn-on to ~10 V: %.2f us (max Qg %.2f us), turn-off: %.2f us (%.2f us); tDRIVE 2.5 us: %s"
          % (name, q[0] / I_SRC * 1e6, q[1] / I_SRC * 1e6, q[0] / I_SNK * 1e6, q[1] / I_SNK * 1e6,
             "OK" if q[1] / I_SRC < T_DRIVE else "TOO SLOW"))
    p("   Dead time per PWM period (both edges, EST): %.2f us; the handshake waits for each gate (p19)" %
      (losses(40, 29.4)["t_dead"] * 1e6))

    p("")
    p("== 6. Charge pump (only the high side draws on it; low sides use VGLS from VM, p18)")
    qhs = HS["qg10"]
    for f, label in ((F_PWM, "20 kHz PWM"), (1 / (T_OFF + T_BLANK), "38 kHz max chop rate")):
        p("   %-21s one HS per bridge: %.2f-%.2f mA against 12 mA -> margin x%.0f-x%.0f"
          % (label, qhs[0] * f * 1e3, qhs[1] * f * 1e3, I_VCP / (qhs[1] * f), I_VCP / (qhs[0] * f)))
    p("   TI's rule Qg < 12 mA / 38 kHz = %.0f nC (p29 eq.5): CSD 53 nC max passes with wide margin" %
      (I_VCP / (1 / (T_OFF + T_BLANK)) * 1e9))

    p("")
    p("== 7. Rails and small parts")
    i_vm = I_DRV_SUPPLY + LS["qg95"][0] * F_PWM + 2 * HS["qg10"][0] * F_PWM
    p("   VM current ~%.0f mA (supply 9.5 mA max + LS gate %.1f mA + pump ~2x HS gate) -> 1 ohm drops %.0f mV "
      "(keep VM within a few hundred mV of the bridge rail, datasheet-check 1.10)" %
      (i_vm * 1e3, LS["qg95"][0] * F_PWM * 1e3, i_vm * 1e3))
    p("   VM filter 1 ohm x 9.5 uF = %.1f us. A hard 29 V step would ramp VM at ~%.0f V/us > 2 V/us abs max (p5):"
      " the precharge must make the bus rise slowly (it does: seconds)" % (9.5, 29 / 9.5))
    i_local = 1.8e-3 + 3 * 5e-6 + 10e-6 + 3.3 / 20e3 + 3 * 0.33e-3 + 3.3 / 32e3 + 3.3 / 49e3 + 11.7e-6
    p("   3V3_PB load ~%.1f mA worst (INA240 1.8 mA max, three pull-ups asserted, dividers); LDO dissipation "
      "%.2f W at 29.4 V, %.2f W at a 53 V clamp" % (i_local * 1e3, (29.4 - 3.3) * i_local, (53 - 3.3) * i_local))
    p("   TPS7A4001: 100 V input (SBVS162B p1), VOUT = 1.173 x 2.8 = %.3f V" % (1.173 * 2.8))
    ripple = I_CONT * (DUTY * (1 - DUTY)) ** 0.5
    p("   Bulk ripple per wheel ~I x sqrt(D(1-D)) = %.0f A rms; 6 x EEH-ZU1H221P at ~5.2 A each (report sect. 3, "
      "not re-checked) = 31 A" % ripple)
    c_board = 12 * 220e-6
    p("   Bulk per board %.2f mF (+20 %% tol.), two boards %.2f mF: matches the main spec's 5.3 mF precharge figure"
      % (c_board * 1e3, 2 * c_board * 1e3))
    p("   TVS SMDJ33A: VBR 36.7 V min (> 29.4 V full charge), VC 53.3 V at 56.3 A (Littelfuse p2) -> above the "
      "DRV8701's 47 V. SMDJ30A: 48.4 V at 62 A, still above. TO DECIDE.")
    print("\n".join(out))


if __name__ == "__main__":
    main()
