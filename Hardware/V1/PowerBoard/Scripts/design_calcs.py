"""Power board V1 Draft6: losses, thresholds, VREF range, gate timing, charge pump, rails, NTC curve, heat.

Run: python3 Hardware/V1/PowerBoard/Scripts/design_calcs.py
Every input is tagged with its source: a datasheet page (files in Jobs/2026-12-RobotBoard/Datasheets/) or
EST (estimate, stated). Values must match design.py; the script prints them so a reviewer can re-derive them.

Loss method: the same as Research/PowerStageDatasheetChecks-2026-12-23.md section 6 (the addendum's appendix D),
re-run with the CSD18540Q5B datasheet's own Qgs and Qg(th) (that note had to assume Qgs2 ~ 5 nC).
Draft2 (after the checker review): VM 2.2 ohm + 3 x 4.7 uF, SMDJ30A, hybrid ripple from Panasonic's datasheet, 10k
analog outputs and REF_SENSE, protection layers (section 8), addendum comparison corrected.
Draft3 (lead decisions): bulk = 8 x EEHZS1H221V vibration-proof per wheel; regen threshold basis confirmed.
Draft4 (checker re-check + lead): REF_SENSE source matched to REGEN_I (10.00k), with the residual; the VM filter's
bus-rise limit (N1); SHORT_N and REGEN_N buffered (two more pull-ups and buffers on 3V3_PB).
Draft5 / Layout1: section 9, copper widths and rise per IPC-2221 (proxy for IPC-2152), terminals, heat path.
Draft6 / Layout2 (ASSUMED H2b, pending the Owner): each high side is TWO NTMFS5C628NL in parallel (N_HS); the
CSD18540Q5B stays as the same-land fallback (HS_ALT). Section 10: the TEMP NTC curve (1.2k re-bias). Section 11: the
bus drive-overcurrent comparator. Section 12: the Layout2 thermal model results (ThermalLayout2.json).
"""
import math

# ------------------------------------------------------------------ operating point (A5 DECIDED, Owner, 2026-12-23)
I_CONT = 35.0          # A per wheel continuous (Owner: about 30-35 A; design point 35 A at 95 % duty, 40 C air)
I_LIM = 60.0           # A per wheel peak, for up to about 2 s (Owner); also the current limit (VREF)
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
# High side, Draft6 (ASSUMED H2b): onsemi NTMFS5C628NL, N_HS in parallel per switch. RDS(on) 2.4 mOhm max / 2.0 typ at
# 10 V, Qg(tot) 52 nC typ (no max given), Qg(th) 6.0, Qgs 12, Qgd 4.5 nC, Qrr 60 nC (onsemi NTMFS5C628NL p2), RthJC
# 1.3 K/W (p1). hot 1.61 at 125 C: the FET package report's reading of the normalised RDS(on) curve (p3, EST).
# Qoss 50 nC: EST (the report's; the datasheet gives Coss only). Qg max: none given, typ x 1.25 used (EST).
N_HS = 2
HS = dict(rds25=2.4e-3, rds_typ=2.0e-3, hot=1.61, qg10=(52e-9, 65e-9), qgs=12e-9, qgth=6.0e-9, qgd=4.5e-9,
          qoss=50e-9, qrr=60e-9, rthjc=1.3, name="NTMFS5C628NL")
# The same-land fallback (A4): CSD18540Q5B (TI SLPS488B p3); hot 1.5 at Tj ~ 125 C EST
HS_ALT = dict(rds25=2.2e-3, rds_typ=1.8e-3, hot=1.5, qg10=(41e-9, 53e-9), qgs=8.8e-9, qgth=6.3e-9, qgd=6.7e-9,
              qoss=83e-9, qrr=145e-9, rthjc=0.8, name="CSD18540Q5B")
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
VREF_MAX = 2.15      # V, main board VREF gain 0.625 (0.618-0.632) on its DAC: about 2.15 V max (lead, 2026-12-23)


def hs_rds():
    """One die, hot."""
    return HS["rds25"] * HS["hot"]


def ls_rds():
    return LS["rds25"] * LS["hot"]


def losses(I, V, f=F_PWM, D=DUTY, r_shunt=R_SHUNT, qgs2=None):
    """Per-wheel loss breakdown, sign-magnitude PH/EN, slow decay, one high-side SWITCH (N_HS dies) hard-switched.
    Paralleled dies: the driver moves N_HS x the switching charge at the same IDRIVE, so the transition and the total
    switching loss double (shared by the dies); conduction is N_HS x (I / N_HS)^2 R (the FET package report, sect. 2)."""
    qgs2 = HS["qgs"] - HS["qgth"] if qgs2 is None else qgs2       # NTMFS: 12 - 6 = 6 nC (p2)
    qsw = N_HS * (qgs2 + HS["qgd"])                                # 2 x 10.5 nC
    p_sw = 0.5 * V * I * f * qsw * (1 / I_SRC + 1 / I_SNK)        # in the HS dies
    p_rec = (LS["qrr"] + LS["qoss"]) * V * f                       # LS Qrr + Qoss, dumped in the HS dies
    p_hs_cond = D * I * I * hs_rds() / N_HS
    p_ls_sw_leg = (1 - D) * I * I * ls_rds()                       # switching leg's LS, synchronous
    p_ls_on_leg = I * I * ls_rds()                                 # other leg's LS, always on
    # dead time per PWM period (EST, constant-current gate model):
    # edge 1, HS off -> LS on: HS gate falls from Qg(th) to 0, + 150 ns, + LS rises to Vth
    t1 = N_HS * HS["qgth"] / I_SNK + T_DEAD_DIG + LS["qgth"] / I_SRC
    # edge 2, LS off -> HS on: LS channel lets go near its plateau, gate still falls to 0, + 150 ns, + HS to plateau
    t2 = (LS["qgs"] - 0) / I_SNK * (VPLAT_LS / 9.5) + T_DEAD_DIG + N_HS * HS["qgs"] / I_SRC
    p_diode = VSD * I * (t1 + t2) * f                              # in the switching leg's LS
    p_shunt = D * I * I * r_shunt                                  # shunt carries current only while driving
    fets = p_sw + p_rec + p_hs_cond + p_ls_sw_leg + p_ls_on_leg + p_diode
    return dict(sw=p_sw, rec=p_rec, hs_cond=p_hs_cond, ls_sw=p_ls_sw_leg + p_diode, ls_on=p_ls_on_leg,
                diode=p_diode, t_dead=t1 + t2, hs_total=p_sw + p_rec + p_hs_cond,
                hs_die=(p_sw + p_rec + p_hs_cond) / N_HS, fets=fets, shunt=p_shunt,
                total=fets + p_shunt)


def ichop(vref, av, voff, r=R_SHUNT):
    return (vref - voff) / (av * r)


def main():
    out = []
    p = out.append
    p("== 1. Losses per wheel (EST), mixed bridge, %.0f kHz, %.0f %% duty" % (F_PWM / 1e3, DUTY * 100))
    p("   HS %d x %s, each Rds hot %.2f mOhm (%.1f max x %.2f EST); LS IPT007N06N %.2f mOhm (0.75 x 1.33, Diagram 9)"
      % (N_HS, HS["name"], hs_rds() * 1e3, HS["rds25"] * 1e3, HS["hot"], ls_rds() * 1e3))
    p("   HS figures below are per SWITCH (both dies); each die takes half.")
    for I in (I_CONT, I_LIM):
        for V in V_BUS:
            L = losses(I, V)
            p("   %2.0f A %4.1f V: HS sw %.2f + rec %.2f + cond %.2f = %.2f W | LS(sw leg) %.2f (diode %.2f, "
              "dead %.2f us) | LS(on) %.2f | FETs %.2f W | shunt %.2f W | TOTAL %.2f W"
              % (I, V, L["sw"], L["rec"], L["hs_cond"], L["hs_total"], L["ls_sw"], L["diode"], L["t_dead"] * 1e6,
                 L["ls_on"], L["fets"], L["shunt"], L["total"]))
    a = losses(I_CONT, V_BUS[0]); b = losses(I_CONT, V_BUS[1])
    p("   Draft5's single CSD18540Q5B gave 7.2-7.5 W per wheel here; paired NTMFS: %.1f-%.1f W (more switching loss,"
      % (a["total"], b["total"]))
    p("   twice the charge at the same IDRIVE; less conduction loss per die). The FET package report's model iterates")
    p("   RDS(on) with each die's temperature; this section uses a fixed hot factor.")
    for D_ in (0.5, 0.95):
        L_ = losses(I_CONT, V_BUS[1], D=D_)
        p("   %2.0f %% duty, %.0f A, 29.4 V: each HS die %.2f W -> %.1f K over its case (RthJC %.1f K/W, p1); LS(on) %.2f W"
          % (D_ * 100, I_CONT, L_["hs_die"], L_["hs_die"] * HS["rthjc"], HS["rthjc"], L_["ls_on"]))
    i_bus = 2 * DUTY * I_CONT    # board bus current: each wheel draws D x I from the bus (caps are board-side)
    p("   Per board (2 wheels) at %.0f A: %.1f-%.1f W + drivers 1-1.6 W (addendum A) + bus shunt %.2f W at a %.0f A bus"
      % (I_CONT, 2 * a["total"], 2 * b["total"], i_bus ** 2 * R_BUS, i_bus))
    p("   (%.1f W at an 80 A bus) = %.1f-%.1f W." % (80 ** 2 * R_BUS, 2 * a["total"] + 1.0 + i_bus ** 2 * R_BUS,
                                                  2 * b["total"] + 1.6 + i_bus ** 2 * R_BUS))
    p("   Wheel shunt at 60 A: %.1f W at 100 %% duty (%.1f W at 50 %%). Bourns derating (CSS2H-2512 p3, read by eye):"
      % (I_LIM ** 2 * R_SHUNT, DUTY * I_LIM ** 2 * R_SHUNT))
    for tt in (70, 100, 130):
        p("     terminal %3d C -> %.1f W allowed (100 %% at 70 C falling linearly to 0 at ~170 C)" %
          (tt, P_SHUNT_RATED * max(0.0, min(1.0, (170 - tt) / 100))))
    p("   So 60 A at full duty with a 100 C terminal is marginal (3.6 W vs 3.5 W), for seconds only; the 5-second")
    p("   overload test is 5 x rated power for 5 s (p1). At %.0f A (%.1f W full duty) there's margin up to ~%.0f C."
      % (I_CONT, I_CONT ** 2 * R_SHUNT, 170 - 100 * I_CONT ** 2 * R_SHUNT / P_SHUNT_RATED))
    p("   A5 (Owner): 60 A peaks last up to about 2 s, so the 60 A shunt case is a 2 s event, inside the 5 s test.")

    p("")
    p("== 2. Current limit (DRV8701 p16 eq.1: I = (VREF - VOFF) / (AV x R))")
    v60 = I_LIM * AV[1] * R_SHUNT + VOFF[1]
    lo, hi = ichop(v60, AV[2], VOFF[2]), ichop(v60, AV[0], VOFF[0])
    p("   VREF for 60 A typ = %.3f V; same VREF gives %.1f-%.1f A worst case (AV 18-22, VOFF 0-250 mV)" % (v60, lo, hi))
    p("   With firmware cancelling VOFF (it reads SO at PWM 0): %.1f-%.1f A" % (I_LIM * 20 / 22, I_LIM * 20 / 18))
    p("   VREF max ~%.2f V (main board gain 0.625, lead 2026-12-23): uncapped chop level %.0f A typ, %.0f-%.0f A"
      % (VREF_MAX, ichop(VREF_MAX, AV[1], VOFF[1]), ichop(VREF_MAX, AV[2], VOFF[2]), ichop(VREF_MAX, AV[0], VOFF[0])))
    p("   (AV, VOFF spread only; the lead's figures with the main board's VREF tolerance: ~78 A worst, ~121 A best).")
    p("   Firmware caps each wheel at a calibrated 60 A: VREF = 60 A x AV x R + VOFF = %.2f-%.2f V across parts."
      % (I_LIM * AV[0] * R_SHUNT + VOFF[0], I_LIM * AV[2] * R_SHUNT + VOFF[2]))
    p("   VREF below %.1f V is outside the operating range (p5). VREF = 0 V is NOT an off switch: after each enable"
      % VREF_MIN_OP)
    p("   the driver ignores SP for tBLANK = 2 us (p8, p16), then chops off for tOFF = 25 us, so with EN high it still")
    p("   drives about %.0f %% of the time (2 / 27 us). PWM 0 and sleep are what hold the motors." %
      (100 * T_BLANK / (T_BLANK + T_OFF)))
    p("   VREF RC 10k x 1 uF = 10 ms (settles to 1 %% in %.0f ms). 100k port-side pull-down loads the DAC "
      "%.0f uA at %.2f V, no divider error." % (10e3 * 1e-6 * 4.6 * 1e3, VREF_MAX / 100e3 * 1e6, VREF_MAX))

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
    p("   limit and this trip both read the same SO (same AV, same VOFF), so what matters is SO trip against VREF:")
    vcap = I_LIM * AV[2] * R_SHUNT + VOFF[2]
    p("   SO trip %.2f-%.2f V. At firmware's calibrated 60 A cap VREF is at most %.2f V, so the trip is >= x%.2f the"
      % (2 * th_lo * 0.99, 2 * th_hi * 1.01, vcap, 2 * th_lo * 0.99 / vcap))
    p("   chop level: at least %.0f A against 60 A. Uncapped, VREF can reach %.2f V, ABOVE the lowest trip (%.2f V):"
      % (ichop(2 * th_lo * 0.99, AV[2], VOFF[2]), VREF_MAX, 2 * th_lo * 0.99))
    p("   SHORT_N would then fire in ordinary chopping. So the firmware cap is required, not just a margin: keep VREF")
    p("   <= %.2f V (the 60 A calibration); above ~%.2f V (20 %% under the lowest trip) the margin is gone."
      % (vcap, 2 * th_lo * 0.99 / 1.2))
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
    p("   vs the firmware deceleration limit: ~60 A PER WHEEL (Firmware confirmed via the lead, 2026-12-23), so 120 A")
    p("   per board; the flag at %.0f A is %.0f %% above it. The bench checks the margin once REGEN_I is calibrated."
      % (i_rg, (i_rg / 120 - 1) * 100))
    for I in (80, 160):
        p("   Bus shunt at %3d A: %.2f W total, %.2f W each (rated 5 W)" % (I, I * I * R_BUS, I * I * R_BUS / 3))
    p("   Kelvin taps averaged (D2): three 10 ohm per input = 3.3 ohm; INA240 bias %.0f uA -> %.2f mV common to both"
      % (INA_IB * 1e6, INA_IB * 10 / 3 * 1e3))
    p("   inputs; a 1 %% mismatch is %.1f uV = %.3f A. Copper to each pad now averages instead of one resistor's share."
      % (INA_IB * 10 / 3 * 0.01 * 1e6, INA_IB * 10 / 3 * 0.01 / R_BUS))
    p("   Regen comparator input RC 1k / 10 nF = 10 us (D2): INA240 ripple can't make REGEN_N chatter.")
    p("   REF_SENSE (port pin 24, D2): 10k/10k 0.1 %% from 3V3_PB at the INA's VS pin = %.3f V, against the INA240's"
      % mid)
    p("   own VS/2 (divider accuracy 0.1 %% max, SBOS662C p5). Mismatch <= %.1f mV = %.2f A; firmware zeroes it at PWM 0."
      % ((0.001 + 0.001) * mid * 1e3, (0.002 * mid) / k))
    p("   The main board reads REGEN_I - REF_SENSE: a ground shift between the boards appears on both and cancels.")
    p("   ADS7828 leakage +-1 uA (SBAS181C p3) through 10k -> up to %.0f mV each, %.1f A, mostly common to both;"
      % (1e-6 * 10e3 * 1e3, 1e-6 * 10e3 / k))
    p("   static, so the zero calibration at PWM 0 removes it (checker: essential, not optional).")
    # D4 (lead): REF_SENSE's source impedance equal to REGEN_I's, so the main board's dividers scale both alike
    rs = 10e3
    tol = 10e3 * 0.001 + 5e3 * 0.001 + 5e3 * 0.001          # R104; 10k||10k Thevenin; 5k series (all 0.1 %)
    dT = 50                                                 # EST: +-50 K from 25 C on the board
    drift = 10e3 * 25e-6 * dT + 5e3 * 25e-6 * dT + 5e3 * 50e-6 * dT   # C95204 25 ppm, C862232 50 ppm (LCSC listings)
    p("   Source match (D4): REGEN_I = R104 10.0k 0.1 %; REF_SENSE = R116 5.00k 0.1 % + R114||R115 (10k 0.1 %) "
      "5.00k = 10.00k.")
    p("     Nominal mismatch 0 ohm (Draft3: 9.7k vs 10k, -300 ohm). Tolerance worst case +-%.0f ohm (R104 +-10, "
      "Thevenin +-5, series +-5);" % tol)
    p("     tempco over +-%d K (EST) +-%.0f ohm worst case (25/25/50 ppm, opposite drift; thin films of one family "
      "usually track). Total +-%.0f ohm = +-%.2f %%." % (dT, drift, tol + drift, (tol + drift) / rs * 100))
    p("     The INA240's closed-loop output impedance adds to REGEN_I's side; small at DC (EST, no DC figure in SBOS662C).")
    p("     Effect: if the main board loads each line with R_L to its ground, the gain is R_L/(R_S+R_L); a mismatch dR")
    p("     changes it by dR/(R_S+R_L), so a ground shift Vg leaves Vg x dR/(R_S+R_L) in REGEN_I - REF_SENSE:")
    for rl in (10e3, 100e3):
        for vg, what in ((0.055, "normal share, checker's high figure"), (0.3, "BUS- lifted at 80 A")):
            e_new = vg * (tol + drift) / (rs + rl)
            e_old = vg * 300 / (rs + rl)
            p("       R_L %3.0fk, Vg %3.0f mV (%s): %.2f mV = %.3f A (Draft3's 300 ohm: %.2f mV = %.2f A)"
              % (rl / 1e3, vg * 1e3, what, e_new * 1e3, e_new / k, e_old * 1e3, e_old / k))
    p("     With no R_L (a plain RC into the ADC) the gain is 1 at DC and the mismatch drops out. The 1.64 V common")
    p("     level times the tolerance part is static (zeroed at PWM 0); the drift part changes slowly with temperature.")
    p("   C110 (REF_MID) is DNP (D4): fitted, REF_SENSE is a 5k source at PWM frequencies against REGEN_I's 10k.")

    p("")
    p("== 5. Gate timing (constant-current model, typical charges; DRV8701 150/300 mA)")
    for name, f, q in (("HS %d x %s" % (N_HS, HS["name"][:8]), HS, tuple(N_HS * x for x in HS["qg10"])),
                       ("LS IPT007N06N", LS, LS["qg95"])):
        p("   %-15s turn-on to ~10 V: %.2f us (max Qg %.2f us), turn-off: %.2f us (%.2f us); tDRIVE 2.5 us: %s"
          % (name, q[0] / I_SRC * 1e6, q[1] / I_SRC * 1e6, q[0] / I_SNK * 1e6, q[1] / I_SNK * 1e6,
             "OK" if q[1] / I_SRC < T_DRIVE else "TOO SLOW"))
    p("   Dead time per PWM period (both edges, EST): %.2f us; the handshake waits for each gate (p19)" %
      (losses(40, 29.4)["t_dead"] * 1e6))

    p("")
    p("== 6. Charge pump (only the high side draws on it; low sides use VGLS from VM, p18)")
    qhs = tuple(N_HS * x for x in HS["qg10"])          # both dies of a switch
    for f, label in ((F_PWM, "20 kHz PWM"), (1 / (T_OFF + T_BLANK), "38 kHz max chop rate")):
        p("   %-21s one HS per bridge: %.2f-%.2f mA against 12 mA -> margin x%.0f-x%.0f"
          % (label, qhs[0] * f * 1e3, qhs[1] * f * 1e3, I_VCP / (qhs[1] * f), I_VCP / (qhs[0] * f)))
    p("   Pump capacity: I_VCP %.0f mA at VM > 12 V (DRV8701 p7) against Qg x f above (checker N6: no page rule cited)."
      % (I_VCP * 1e3))

    p("")
    p("== 7. Rails and small parts")
    i_vm = I_DRV_SUPPLY + LS["qg95"][0] * F_PWM + 2 * N_HS * HS["qg10"][0] * F_PWM
    p("   VM current ~%.0f mA (supply 9.5 mA max + LS gate %.1f mA + pump ~2x HS gate); keep VM within a few hundred"
      " mV of the bridge rail (datasheet-check 1.10)" % (i_vm * 1e3, LS["qg95"][0] * F_PWM * 1e3))
    # D2 (checker B1): 2.2 ohm and 3 x 4.7 uF (+ 0.1 uF) on VM
    r_vm, c_nom = 2.2, 3 * 4.7e-6 + 0.1e-6
    for frac, label in ((1.0, "nominal"), (0.7, "-30 % DC bias, EST"), (0.5, "-50 % DC bias, EST")):
        tau = r_vm * c_nom * frac
        p("   VM %s: C %.1f uF, tau %.0f us -> a hard 29.4 V step ramps VM at %.2f V/us (abs max 2 V/us, p5): %s"
          % (label, c_nom * frac * 1e6, tau * 1e6, 29.4 / (tau * 1e6), "OK" if 29.4 / (tau * 1e6) < 2 else "OVER"))
    # D4 (checker N1): VM lags the bus by (rise rate x tau); SHx <= VM + 1.2 V continuous (DRV8701 p5)
    tau_n = r_vm * c_nom
    p("   Bus rise limit (N1): VM lags a rising bus by rate x tau. SHx <= VM + 1.2 V continuous (p5; VM + 2 V for "
      "10 us pulses)")
    p("     needs the bus to rise slower than 1.2 V / %.0f us = %.0f V/ms nominal (%.0f V/ms at +10 %% C, EST) while a "
      "high side is on." % (tau_n * 1e6, 1.2 / tau_n / 1e3, 1.2 / (tau_n * 1.1) / 1e3))
    p("     Losing the battery during heavy regen: %.0f A into %.2f mF per board rises at %.0f V/ms. Rare (contactor "
      "diode, brake-on-trip);" % (140, 16 * 220e-6 * 1e3, 140 / (16 * 220e-6) / 1e3))
    p("     bench: scope VM against VBUS during the regen test. If it fails, 1.5 ohm trades it against the ramp limit.")
    p("   VM capacitance: 14.1 uF nominal against the '0.1 uF + 10 uF minimum rated for VM' (p3); after DC bias at")
    p("   24-29 V about 7-10 uF (EST; TDK's curve for C3225X7S2A475K not fetched). The precharge (seconds) is the")
    p("   real protection; the RC covers a hard step. VM drop at %.0f mA: %.0f mV." % (i_vm * 1e3, i_vm * r_vm * 1e3))
    i_local = 1.8e-3 + 3 * 5e-6 + 10e-6 + 3.3 / 20e3 + 3 * 0.33e-3 + 3.3 / 32e3 + 3.3 / 49e3 + 11.7e-6
    i_local += 3.3 / 20e3          # D2: REF_SENSE divider
    i_local += 2 * 0.33e-3 + 2 * 10e-6   # D4: REGEN_LOC and SHORT_LOC pull-ups asserted, 2 more LVC1G07 (ICC 10 uA, p6)
    p("   3V3_PB load ~%.1f mA worst (INA240 1.8 mA max, five pull-ups asserted, dividers); LDO dissipation "
      "%.2f W at 29.4 V, %.2f W at a 48.4 V clamp" % (i_local * 1e3, (29.4 - 3.3) * i_local, (48.4 - 3.3) * i_local))
    p("   COUT: 2 x 10 uF 25 V X5R 0805 (D2); even at -50 % DC bias each, 10 uF > 4.7 uF (SBVS162B p3).")
    p("   TPS7A4001: 100 V input (SBVS162B p1), VOUT = 1.173 x 2.8 = %.3f V" % (1.173 * 2.8))
    ripple = I_CONT * (DUTY * (1 - DUTY)) ** 0.5
    zu = 5.2 * 0.85; zs = 3.7 * 0.85
    n_zs = 8
    p("   Bulk ripple per wheel ~I x sqrt(D(1-D)) = %.0f A rms at %.0f A, %.0f A rms at 60 A (fundamental at 20 kHz)."
      % (ripple, I_CONT, I_LIM * 0.5))
    p("   D3 LEAD CHANGE (vibration): EEHZS1H221V, vibration-proof (test: 30 G vs 9.1 G standard, ZU p4;")
    p("   the ZS sheet does not repeat the table; its supportive terminals are drawn on ZS p1).")
    p("   3.7 A rms at 100 kHz / 125 C (2.6 A at 135 C), x 0.85 at 20-30 kHz (Panasonic ZS p2) = %.2f A each;"
      % zs)
    p("   %d per wheel = %.1f A: x%.2f margin at %.0f A; %.0f %% over at 60 A (2 s peaks, A5). ESR 13 mOhm each (p2)."
      % (n_zs, n_zs * zs, n_zs * zs / ripple, I_CONT, (I_LIM * 0.5 / (n_zs * zs) - 1) * 100))
    p("   Noted alternative EEH-ZU1H221P (standard, not vibration-proof): 5.2 x 0.85 = %.2f A each (ZU p2); 6 would do"
      % zu)
    p("   (%.1f A). Ceramics take almost none of the ripple at 20 kHz (2 x 4.7 uF = %.1f ohm vs 10-13 mOhm ESR)."
      % (6 * zu, 1 / (2 * 3.1416 * F_PWM * 9.4e-6)))
    p("   Stock for 10 boards: %d needed against 1,250 (C454279, 2026-12-23)." % (2 * n_zs * 10))
    p("   Board area (EST): the G16 vibration-proof part is 10.3 mm square at the base, 11 mm across the terminals and")
    p("   16.8 mm tall (ZS p1). At ~12 x 12 mm each with spacing, 16 per board take ~%.0f cm2, ~%.0f %% of a 100 x 100 mm"
      % (16 * 1.44, 16 * 1.44))
    p("   board (Draft2: 12, ~17 %), all on top (the heatsink is underneath).")
    p("   ZS (and ZU) surge voltage = rated x 1.25 = 62.5 V at 15-35 C (Panasonic ZS p1, ZU p1); rated 50 V.")
    c_board = 16 * 220e-6
    p("   Bulk per board %.2f mF (+20 %% tol.), two boards %.2f mF. THE MAIN SPEC'S PRECHARGE IS SIZED FOR 5.3 mF:"
      % (c_board * 1e3, 2 * c_board * 1e3))
    p("   x%.2f, so the precharge time constant grows by that much and its resistor takes %.1f J instead of %.1f J"
      % (2 * c_board / 5.28e-3, 0.5 * 2 * c_board * 29.4 ** 2, 0.5 * 5.28e-3 * 29.4 ** 2))
    p("   per charge to 29.4 V (1/2 C V^2; +20 %% tolerance: %.1f J). Main-board builder to re-check." %
      (0.5 * 2 * c_board * 1.2 * 29.4 ** 2))
    vbr_max, vc, ipp = 36.8, 48.4, 62.0       # JKSEMI SMDJ30A, p2
    i47 = (47 - vbr_max) / ((vc - vbr_max) / ipp)
    p("   TVS (D2) JKSEMI SMDJ30A: VR 30 V > 29.4 V full charge (IR 2 uA at 30 V), VBR 33.3-36.8 V, VC 48.4 V max")
    p("   at 62 A (JKSEMI SMDJ p2). Against the limits: hybrids 50 V rated (surge 62.5 V): under, at full pulse current.")
    p("   DRV8701 VM 47 V abs max (p5): OVER at full pulse current. Straight-line estimate from VBR max to VC: under")
    p("   47 V up to about %.0f A of clamp current (EST). FETs 60 V: under. SMDJ28A would clamp at 45.4 V (66.1 A) but"
      % i47)
    p("   its VR 28 V is below 29.4 V: not fitted. Steady power 8 W at TL 75 C (p1): no TVS absorbs sustained")
    p("   pump-up; a brake chopper or firmware braking on REGEN_N does. Lower clamp means: TO DECIDE.")

    p("")
    p("== 8. Protection layers (thresholds; the README's table says what each catches)")
    for name, r_lo, r_hi in (("HS VDS OCP, 2 x NTMFS", HS["rds_typ"] / N_HS, HS["rds25"] * HS["hot"] / N_HS),
                             ("(fallback 2 x CSD18540)", HS_ALT["rds_typ"] / N_HS, HS_ALT["rds25"] * HS_ALT["hot"] / N_HS),
                             ("(Draft5: 1 x CSD18540)", HS_ALT["rds_typ"], HS_ALT["rds25"] * HS_ALT["hot"]),
                             ("LS VDS OCP, IPT007N06N", 0.66e-3, LS["rds25"] * LS["hot"])):
        p("   %-26s 0.8-1.0 V (p8) / %.2f-%.2f mOhm = %.0f-%.0f A, after tOCP 4.5 us; retry 3 ms; pulls nFAULT"
          % (name, r_lo * 1e3, r_hi * 1e3, 0.8 / r_hi, 1.0 / r_lo))
    p("     (low ends: typical at 25 C, NTMFS 2.0 mOhm p2, CSD 1.8 mOhm SLPS488B p3, IPT 0.66 mOhm Infineon p4;")
    p("     high ends: max x hot factor, EST). Paired high sides halve the VDS monitor's sensitivity (checker S2):")
    p("     a motor lead shorted to BUS- is seen only there, and only at the currents above.")
    p("   SP OCP                     0.8-1.0 V on 1 mOhm = 800-1000 A (p8)")
    p("   Sleep after nSLEEP low: tSLEEP up to 100 us (p7); wake tWAKE 1 ms")
    p("   Back-feed into a parked main board (D2, 10k outputs): TEMP/REGEN_I/REF_SENSE at ~1.6 V -> <= %.2f mA each;"
      % (1.64 / 10e3 * 1e3))
    p("   ISENSE at a 4.8 V fault level -> <= %.2f mA (was %.1f mA through 1k)." % (4.8 / 10e3 * 1e3, 4.8 / 1e3 * 1e3))
    p("   ISENSE filter: with 10k here, the main board's 200 Hz RC needs only its C: 82 nF -> %.0f Hz (C alone; any R"
      % (1 / (2 * 3.1416 * 10e3 * 82e-9)))
    p("   there adds). ADS7828 sample cap 25 pF vs 82 nF: %.3f %% kickback (SBAS181C p3)." % (25e-12 / 82e-9 * 100))
    section9(p)
    section10(p)
    section11(p)
    section12(p)
    print("\n".join(out))


# ------------------------------------------------------------------ 9. layout stage 1 copper and heat path
CU_OZ_UM = 35.0        # um of copper per oz (EST: the usual 1 oz = 35 um; finished thickness not quoted)
K_CU = 385.0           # W/m.K, copper (EST, handbook value)
PLATING = 0.018        # mm hole-wall copper, 18 um average (JlcpcbCapabilities-2026-12-23.md 1.4, CAP)
BOARD_T = 1.6          # mm (lead decision 1)
GAP_PAD = (1.0, 3.0)   # mm, W/m.K: the addendum's HeatPath gap pad (ASSUMED H1); unused here. Layout3 spec: 0.5 mm, >= 5
R_HEATSINK = 2.0       # K/W, whole board (ASSUMED H1)
# Narrowest copper cross-section on each high-current path, measured from the zone coordinates in build_layout.py
# (Layout1): (layer, width mm, oz). Phase nodes: per wheel. Bus: per board. Layout2 moved the FET columns: these are
# Layout1's necks, to be re-measured with the routing (stage 2); they stay as the reference until then.
PATHS = {
    "SH1 (LS1 tab + HS1 source -> M+), at the corner hole's keep-out, y 80.6":
        [("top", 11.2, 2), ("bottom", 6.3, 2)],
    "SH2 (LS2 tab + HS2 source -> M-), at the clamp hole's keep-out, y 66-67.6":
        [("top", 9.7, 2), ("bottom", 9.6, 2)],
    "VBUS (BUS+ terminal -> In2 plane and top pours), neck at y 74-80":
        [("top", 10.6, 2), ("bottom", 14.2, 2), ("In2", 14.2, 1)],
    "BUS- (BUS- terminal -> the three shunts), neck at y 74.6-77":
        [("top", 10.8, 2), ("bottom", 10.8, 2), ("In1", 10.8, 1), ("In2", 10.8, 1)],
}


def ipc_amps_area(area_mil2, dT, internal=False):
    """IPC-2221 (sect. 6.2, fig. 6-4 curve fit): I = k dT^0.44 A^0.725, A in mil^2; k 0.048 outer, 0.024 inner.
    IPC-2221's charts stop at 35 A and 400 mil, so above that this is an extrapolation. IPC-2152 (the replacement,
    which mostly allows MORE current for the same rise) is not in our document set: this is the conservative proxy."""
    return (0.024 if internal else 0.048) * dT ** 0.44 * area_mil2 ** 0.725


def ipc2221_amps(width_mm, oz, dT, internal):
    return ipc_amps_area(width_mm / 0.0254 * oz * CU_OZ_UM / 25.4, dT, internal)


def ipc2221_width(I, oz, dT, internal=False):
    k = 0.024 if internal else 0.048
    return (I / (k * dT ** 0.44)) ** (1 / 0.725) / (oz * CU_OZ_UM / 25.4) * 0.0254


def rise_for(I, layers):
    """Rise at which the parallel layers carry I between them (bisection on the IPC-2221 fit)."""
    lo, hi = 0.1, 1000.0
    for _ in range(60):
        mid = (lo + hi) / 2
        cap = sum(ipc2221_amps(w, oz, mid, lay.startswith("In")) for lay, w, oz in layers)
        lo, hi = (mid, hi) if cap < I else (lo, mid)
    return hi


def section9(p):
    import json
    import math
    import os
    p("")
    p("== 9. Layout stage 1: copper widths and rise (IPC-2221 as a conservative proxy for IPC-2152), heat path")
    p("   Copper 2 oz outer / 1 oz inner (lead decision 1), %.0f um per oz (EST). One 2 oz OUTER pour, width needed:"
      % CU_OZ_UM)
    for I in (40, 60, 80, 160):
        p("     %3d A: dT 20 C %5.1f mm | dT 30 C %5.1f mm | dT 45 C %5.1f mm"
          % (I, ipc2221_width(I, 2, 20), ipc2221_width(I, 2, 30), ipc2221_width(I, 2, 45)))
    p("   No single outer pour carries these at a modest rise, so every path below uses both outer layers (plus the")
    p("   inner planes where they share the net), as pours, not traces.")
    p("   Narrowest cross-section on each path (from build_layout.py's zone coordinates) and the rise there:")
    cases = {"SH1": (35, 60), "SH2": (35, 60), "VBUS": (70, 120, 160), "BUS-": (70, 120, 160)}
    for name, layers in PATHS.items():
        key = name.split()[0]
        p("     %s" % name)
        p("       layers: %s" % ", ".join("%s %.1f mm %d oz" % (lay, w, oz) for lay, w, oz in layers))
        p("       " + " | ".join("%d A: dT %.0f C" % (I, rise_for(I, layers)) for I in cases[key]))
    p("   Reading it: these are steady-state rises for a long trace of the neck's width; each neck is a few mm long")
    p("   inside a wider pour, so the real rise there is lower (EST). A5 DECIDED (Owner): 35 A continuous and 60 A")
    p("   peaks for ~2 s per wheel, so the bus sees ~70 A continuous and ~120 A for ~2 s (160 A was the earlier")
    p("   terminal peak). The necks' copper settles in well under a second, the board around them in ~1-3 s (EST),")
    p("   so a 2 s peak reaches most of its steady rise: 120 A is the case to watch (~53 C over the board). Widths are")
    p("   Layout1's necks (Layout2 kept them; re-measure at stage 2). Stage 2 must not cut these pours with tracks.")

    p("   Bolt terminals (plated holes, lead change): the lug clamps the TOP pad and the nut + locking washer the")
    p("   BOTTOM pad, so each outer layer takes current straight from the hardware. Stitching vias and the plated")
    p("   barrel carry only the inner planes' share:")
    for name, hole, pad, nv, vh in (("M5 (BUS-, motors)", 5.3, 12.0, 12, 0.4), ("M6 (BUS+)", 6.4, 14.0, 16, 0.4)):
        barrel = math.pi * hole * PLATING
        via_b = math.pi * vh * PLATING
        i_v = ipc_amps_area(via_b / 0.0254 ** 2, 30)
        i_b = ipc_amps_area(barrel / 0.0254 ** 2, 30)
        p("     %-18s pad %4.1f mm, edge %.0f mm per outer layer; barrel %.2f mm^2 (~%.0f A at dT 30, EST);"
          % (name, pad, math.pi * pad, barrel, i_b))
        p("     %-18s %d stitching vias (%.1f mm hole) ~%.1f A each at dT 30 -> ~%.0f A to the inner planes (EST)"
          % ("", nv, vh, i_v, nv * i_v))
    for k, (i, o) in {"NL5": (5.3, 9.1), "NL6": (6.4, 10.8)}.items():
        p("     Nord-Lock %s contact annulus %.0f mm^2 (OD %.1f mm EST, hole %.1f mm)"
          % (k, math.pi / 4 * (o * o - i * i), o, i))

    p("   Heat path: Draft6 replaces Layout1's per-pad estimate (RthJC + spreading + vias + gap pad) with the")
    p("   board model: section 12 (the checker's Layout3 runs; the Layout2 runs for the record).")


# ------------------------------------------------------------------ 10. TEMP: NTC curve (Draft6 re-bias)
NTC_R25, NTC_B = 10e3, 3435.0     # NTCG163JF103FT1S: 10k, B25/85 3435 K (TDK part listing via DigiKey; TO VERIFY on
                                  # TDK's datasheet, not in our set). Beta model: EST between the B points.
R_NTC_TOP = 1.2e3                 # Draft6 pull-up (design.py R_NTC_TOP, LCSC C22765)
R_TEMP_OUT = 10e3                 # series R to the port (R205)
MB_DIV = (1e6, 1e6)               # main board TEMP input: 1M / 1M divider + 100 nF (main board's design data)
ADC_REF, ADC_BITS = 2.5, 12       # ADS7828 internal reference (TI-ADS7828.pdf p1)


def ntc_r(tc):
    return NTC_R25 * math.exp(NTC_B * (1 / (tc + 273.15) - 1 / 298.15))


def temp_point(tc, v3=3.284):
    rn = ntc_r(tc)
    v_loc = v3 * rn / (R_NTC_TOP + rn)
    r_src = R_TEMP_OUT + R_NTC_TOP * rn / (R_NTC_TOP + rn)
    v_port = v_loc * (MB_DIV[0] + MB_DIV[1]) / (MB_DIV[0] + MB_DIV[1] + r_src)
    v_adc = v_port * MB_DIV[1] / (MB_DIV[0] + MB_DIV[1])
    return rn, v_loc, v_port, v_adc, v_adc / ADC_REF * 2 ** ADC_BITS


def section10(p):
    p("")
    p("== 10. TEMP: NTC beside the hottest high-side die, 1.2k pull-up from 3V3_PB (Draft6 re-bias)")
    p("   NTC %.0fk B %.0f (TO VERIFY); TEMP_LOC = 3V3_PB x Rntc / (1.2k + Rntc); port through 10k into the main board's"
      % (NTC_R25 / 1e3, NTC_B))
    p("   1M/1M divider (gain ~0.498); ADS7828 2.5 V ref, 12 bit (0.61 mV/count). 3V3_PB 3.284 V nominal.")
    p("    T C   Rntc ohm  TEMP_LOC V  port V   ADC V   counts  slope mV/K (port)")
    for tc in range(20, 151, 10):
        rn, vl, vp, va, n = temp_point(tc)
        sl = (temp_point(tc - 1)[2] - temp_point(tc + 1)[2]) / 2 * 1e3
        p("   %4d %9.0f %10.3f %8.3f %7.3f %8.0f %8.1f" % (tc, rn, vl, vp, va, n, sl))
    rn60, rn120 = temp_point(60), temp_point(120)
    p("   60-120 C spans %.2f-%.2f V at the port: mid-scale (Draft5's 10k pull-up put 100 C at ~0.3 V)."
      % (rn120[2], rn60[2]))
    p("   Faults: NTC open -> TEMP_LOC = 3V3_PB (port ~%.2f V, above 0 C's %.2f V); NTC shorted -> 0 V (below 150 C's"
      % (3.284 * 2e6 / (2e6 + R_TEMP_OUT + R_NTC_TOP), temp_point(0)[2]))
    p("   %.2f V); 3V3_PB dead -> 0 V too." % temp_point(150)[2])
    v3 = 3.284
    p("   As a fraction of 3V3_PB (firmware can divide by 2 x REF_SENSE, which is 3V3_PB / 2): 150 C %.3f, 0 C %.3f,"
      % (temp_point(150)[1] / v3, temp_point(0)[1] / v3))
    p("   -20 C %.3f, open %.3f, short 0. Valid window 0-150 C = %.2f-%.2f; open > 0.98 and short < 0.05 sit clearly"
      % (temp_point(-20)[1] / v3, 1.0, temp_point(150)[1] / v3, temp_point(0)[1] / v3))
    p("   outside it. Below about -10 C a cold board and an open NTC read alike: firmware treats 'above 0.98' as")
    p("   'sensor open or very cold', never as safe-to-run-hot (TO AGREE with Firmware).")
    p("   Ratiometric error: TEMP_LOC scales with 3V3_PB (+-2 % EST) but the ADC reference doesn't: +-2 % of reading,")
    p("   about +-%.1f K at 100 C. Self-heating: %.1f mW at 100 C (EST ~1-2 K on a bare 0603; less on copper)."
      % (0.02 * temp_point(100)[2] / ((temp_point(99)[2] - temp_point(101)[2]) / 2), 1e3 * temp_point(100)[1] ** 2 / ntc_r(100)))


# ------------------------------------------------------------------ 11. bus drive-overcurrent comparator (Draft6)
def section11(p):
    p("")
    p("== 11. Bus drive overcurrent (U_BUSOC, Draft6, checker's FET-package S2): TLV7021 on RG_IN into SHORT_LOC")
    v3 = V3[1]
    for r_top, r_bot, lab in ((10e3, 100e3, "nominal"), (10.1e3, 99e3, "low (1 % parts)"), (9.9e3, 101e3, "high")):
        th = v3 * r_bot / (r_top + r_bot)
        i_trip = (th - v3 / 2) / (INA_GAIN * R_BUS)
        p("   OC_TH %s: %.3f V -> trip at %.0f A drive (INA240 output = VS/2 + 20 x I x 0.333 mOhm; ratiometric)"
          % (lab, th, i_trip))
    p("   + comparator offset 8 mV max (SLVSDM5F p7) = +-%.1f A; INA240 gain error 0.20 %% max (SBOS662C p5)." %
      (CMP_VOS / (INA_GAIN * R_BUS)))
    p("   Headroom: the INA240 swings to VS - 0.2 V max (SBOS662C p5) = %.0f A: the trip sits below saturation." %
      ((v3 - 0.2 - v3 / 2) / (INA_GAIN * R_BUS)))
    p("   Filter: RG_IN 1k / 10 nF = 10 us (shared with the regen flag) + 260 ns comparator + buffer.")
    p("   Above Firmware's 160 A x ~2 s bus peaks (S5) with ~40 A margin. It catches high-side faults returning")
    p("   through the board's GND that miss both wheel shunts; it can't see a motor lead shorted to the battery's BUS-")
    p("   (that current never crosses the bus shunt): only the drivers' VDS monitor does (section 8).")


# ------------------------------------------------------------------ 12. Layout2 thermal model results
def section12(p):
    import json
    import os
    p("")
    p("== 12. Heat (board model: Scripts/thermal_model.py; thermal_cases.py)")
    # Draft8 (checker's Layout3 review, S1): the checker ran the cases on the Layout3 copper; the builder ran no model
    p("   LAYOUT3 (the checker's runs on the Layout3 copper, Layout3 review 2026-12-23; not run by the builder):")
    p("   gap pad 0.5 mm, 5 W/m.K; 40 C air, 95 % duty, 29.4 V, 20 kHz, 0.5 mm grid. 35 A steady, then 60 A x 2 s:")
    p("     case                          35 A, 2.0 K/W  peak, 2.0 K/W  35 A, 2.5 K/W  peak, 2.5 K/W  rise in 2 s")
    for row in (("hs2 50/50 (Q503)", 95.8, 126.8, 104.5, 135.5, 31.0),
                ("hs1 50/50 (Q501)", 95.6, 126.9, 104.3, 135.6, 31.3),
                ("hs2 55/45 (Q503/Q403, hottest)", 98.3, 134.9, 107.0, 143.6, 36.6)):
        p("     %-30s %7.1f C      %7.1f C      %7.1f C      %7.1f C      %5.1f K" % row)
    p("   Worst case 143.6 C (55/45 on 2.5 K/W): 6.4 K under 150 C. If the bench takes margin away, the 1.0 mm board")
    p("   is the bigger lever (-9 to -10 K at the peak, checker's Layout2-geometry estimate).")
    p("   Offset, junction over the NTC, 35 A / 95 %, 2.0 K/W: hs1 19.2 K; hs2 23.7 K (50/50), 26.0 K (55/45).")
    p("   Right wheel alone (NTC on the left): about 24-25 K, about 27 K at 55/45 (checker's estimate, not a run).")
    p("   Firmware's 30 K x (I/35) covers them, ~3 K to spare. Decay after a peak: 12 K x exp(-t/0.28 s) +")
    p("   19 K x exp(-t/1.44 s) (Layout2-geometry run), so tau 1.6 s errs safe. Peak gate: 105 + 36.6 = 141.6 C.")
    p("")
    p("   LAYOUT2 (the builder's runs on the Layout2 copper, kept for the record; superseded by the table above):")
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ThermalLayout2.json")
    if not os.path.exists(path):
        p("   ThermalLayout2.json missing: run thermal_model.py (basis=1) and thermal_cases.py.")
        return
    # Layout3 (checker S1): the "pair coupling 3.5 K/W" block is dropped. On Layout2 the model's own pair coupling is
    # 1.5 K/W, so those rows double-counted; the heatsink bracket (2.0 / 2.5 K/W) is the spread that's left.
    skip = False
    for line in json.load(open(path))["summary"]:
        if line.startswith("== "):
            skip = line.startswith("== pair coupling 3.5")
        if skip or line.strip().startswith("pair 3.5"):
            continue
        if line.startswith("A5 peak") or line.strip().startswith("model coupling"):
            line += "  [Layout2 copper: superseded by Layout3 above]"
        p("   " + line)
    p("   The Layout2 runs used a 1 mm, 3 W/m.K gap pad. The checker's own Layout2 run of the 60 A x 2 s peak:")
    p("   155-157 C on 2.0 K/W, about 164 C on 2.5 K/W (Layout2 review). Layout3 (above) is the current answer.")

if __name__ == "__main__":
    main()
