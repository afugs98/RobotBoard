"""Robot power board V1 -- DRAFT design data (Draft7: Draft6's paired high sides, ASSUMED H2b, NTC re-bias, AT_LIMIT_N; Draft7 note fixes for Layout3; Draft8 DNP SNSOUT filter) (source of truth for the schematic).

Two identical boards are fitted (front and rear). Each drives one axle's two brushed 24 V wheel
motors (L and R) through two H-bridges (DRV8701E + 4 FETs each).

Every part: ref, lib symbol, value, footprint, LCSC (or "unknown"), DNP flag,
pin -> net map, plus an optional role (a name the README uses) and note.
build_schematic.py turns this into KiCad sheets.  Net "NC" = no-connect flag.

Spec: Hardware/V1/PowerBoard/DesignSpec-PowerBoard-Draft.md at 6dad423 (ElectricalTeam lead, 2026-12-23),
drive-port pinout from Hardware/V1/DesignSpec-V1-Draft.md "Draft 7 changes" (3b02481).
Sources and numbers: see design_calcs.py and the README. Stock: LCSC product API, 2026-12-23.
Draft2 changes are marked "D2"; new parts are appended at the end of each sheet so Draft1 refs stay put.
"""

# ---------------------------------------------------------------- footprints
R0603 = "Resistor_SMD:R_0603_1608Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
R2512 = "Resistor_SMD:R_2512_6332Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
CP_HYB_VP = "PowerBoardV1:CP_HybridG16_VibrationProof"  # D3 LEAD CHANGE (vibration): own land; D4: supportive pads drawn (Panasonic land sheet, size G)
CP_HYB = "Capacitor_SMD:CP_Elec_10x14.3"   # pads cover the ZU G16 terminals (I 3.2, W 1.2, P 4.6 mm, ZU p1); body 16.8 mm tall
SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"
SMC = "Diode_SMD:D_SMC"
SON5X6 = "PowerBoardV1:SON5x6_DualLand_NTMFS5C628NL_CSD18540Q5B"  # Draft6 (ASSUMED H2b): one land that takes both
# onsemi's SO-8FL (CASE 488AA, 98AON14036D soldering footprint, NTMFS5C628NL p6) and TI's Q5B (SLPS488B p9, 7.2):
# their union, drawn in build_schematic.py
TOLL = "Package_TO_SOT_SMD:Infineon_PG-HSOF-8-1"
TSSOP8 = "Package_SO:TSSOP-8_4.4x3mm_P0.65mm"
DGN8 = "PowerBoardV1:TI_DGN0008B_Land"  # D5: TI's land (0.45 mm pins, SBVS162B p22) so 2 oz pads keep 0.2 mm; EP vias at routing
NETTIE = "NetTie:NetTie-2_SMD_Pad0.5mm"
TP = "TestPoint:TestPoint_Pad_D1.5mm"
# D5 LEAD CHANGE (JLCPCB fit): JLCPCB can't fit REDCUBE press-fit terminals, so every bus and motor terminal is a
# bolt-through plated hole with a large pad on every copper layer and a ring of stitching vias (build_schematic.py).
TERM = "PowerBoardV1:BoltTerminal_M5_Plated"     # 5.3 mm plated hole, 12 mm pads
TERM_M6 = "PowerBoardV1:BoltTerminal_M6_Plated"  # 6.4 mm routed plated hole (JLCPCB drills to 6.3 mm), 14 mm pads: BUS+ only
HOLE = "MountingHole:MountingHole_3.2mm_M3"
PORT_FP = "PowerBoardV1:MicroFit3_43045-2412_2x12_JLC2oz"  # D5: KiCad's land, pads 1.5 -> 1.6 mm (JLC PTH ring 0.254 mm on 2 oz)

# ---------------------------------------------------------------- LCSC numbers (checked 2026-12-23)
L_R10K = "C25804"
L_R1K = "C21190"
L_R100K = "C25803"
L_R4K7 = "C23162"
L_R100 = "C22775"
L_R0 = "C21189"
L_R68K = "C23231"
L_R22K = "C31850"
L_R39K = "C23153"
L_R180K = "C22827"
L_R2R2 = "C137327"     # Draft6: 2.2 ohm 1% 1206 Yageo RC1206FR-072R2L (C17947 out of stock 2026-12-23; D2 was 1 ohm C17928)
L_R10R = "C22859"      # D2: 10 ohm 1% 0603, bus-shunt Kelvin averaging
L_R10K_01 = "C95204"   # D2: 10k 0.1% 25 ppm thin film (Yageo RT0603BRD0710KL), REF_SENSE divider
L_R1K2 = "C22765"     # Draft6: 1.2k 1% 0603 (UNI-ROYAL 0603WAF1201T5E), NTC re-bias
L_R5K_01 = "C862232"   # D4: 5k 0.1% 50 ppm thin film (Yageo RT0603BRE075KL), REF_SENSE series R
L_C100N = "C15725"     # 100 nF 100 V X7R 0603
L_C1U = "C15849"       # 1 uF 50 V X5R 0603
L_C10U = "C15850"      # 10 uF 25 V X5R 0805
L_C1N = "C1588"        # 1 nF 50 V X7R 0603
L_C100P = "C14858"     # 100 pF C0G 0603
L_C10N = "C1589"       # 10 nF 50 V X7R 0603
L_C4U7 = "C694475"     # 4.7 uF 100 V X7S 1210 (alt C329955)
L_HYB = "C454279"      # D3 LEAD CHANGE (vibration): EEHZS1H221V, vibration-proof ZS, 8 per wheel
L_HYB_ZU = "C6843593"  # noted alternative: EEH-ZU1H221P (standard, not vibration-proof; 6 per wheel would do)
L_SHUNT = "C4175647"   # CSS2H-2512R-1L00F
L_DRV = "C90964"
L_HS = "C145537"     # Draft6 (ASSUMED H2b): NTMFS5C628NLT1G, 2 per high-side switch
L_HS_ALT = "C86513"  # CSD18540Q5B: the same-land fallback (A4)
L_R2R2_0603 = "C112307"  # Draft6: 2.2 ohm 1% 0603 (Yageo RC0603FR-072R2L), one per high-side die
L_LS = "C122552"
L_CMP = "C2860939"     # TLV7021DBVR
L_INA = "C93965"
L_LDO = "C55006"
L_BUF = "C7829"
L_MONO = "C352969"     # SN74LVC1G123DCUR (Draft6, AT_LIMIT_N stretcher; 2,769 in stock 2026-12-23)
L_INV_OD = "C840103"   # SN74LVC1G06DBVR open-drain inverter, Ioff specified (SCES295AB p6; 4,545 in stock 2026-12-23)
L_C470N = "C1623"      # 470 nF 25 V X7R 0603 (CL10B474KA8NNNC)
DCU8 = "PowerBoardV1:TI_DCU0008A_Land"
L_TVS = "C5267378"     # D2: JKSEMI SMDJ30A (MDD SMDJ30A C2994123 out of stock; Draft1 had MDD SMDJ33A C2994125)
L_NTC = "C406719"
L_PORT = "C503479"

# ---------------------------------------------------------------- sheets
# (key, file stem, title)
SHEETS = [
    ("p1", "BusInput", "1. Bus input: terminals, TVS, ceramics, bus-current sense and regen flag"),
    ("p2", "LocalRail", "2. Local 3.3 V rail, NTC, fault buffer, short threshold"),
    ("p3", "DrivePort", "3. Drive port (Micro-Fit 3.0, 2x12): exactly the main spec's Draft 7 table"),
    ("p4", "WheelL", "4. Left wheel: DRV8701E, H-bridge, shunt, short comparator, bulk"),
    ("p5", "WheelR", "5. Right wheel: DRV8701E, H-bridge, shunt, short comparator, bulk"),
    ("p6", "Mechanical", "6. Mechanical and test points"),
]

PARTS = []
_count = {}


def _ref(prefix, sheet):
    n = int(sheet[1:])
    k = (prefix, n)
    _count[k] = _count.get(k, 0) + 1
    return "%s%d%02d" % (prefix, n, _count[k])


def part(sheet, prefix, lib, value, fp, pins, lcsc="unknown", dnp=False,
         role="", note="", ref=None):
    ref = ref or _ref(prefix, sheet)
    PARTS.append(dict(sheet=sheet, ref=ref, lib=lib, value=value, fp=fp,
                      pins=dict(pins), lcsc=lcsc, dnp=dnp, role=role, note=note))
    return ref


def R(s, val, a, b, fp=R0603, **kw):
    return part(s, "R", "Device:R", val, fp, {"1": a, "2": b}, **kw)


def C(s, val, a, b, fp=C0603, **kw):
    return part(s, "C", "Device:C", val, fp, {"1": a, "2": b}, **kw)


def CP(s, val, pos, neg, fp=CP_HYB, **kw):
    return part(s, "C", "Device:C_Polarized", val, fp, {"1": pos, "2": neg}, **kw)


def DZ(s, val, anode, cathode, fp=SMC, **kw):
    """Unidirectional TVS drawn with the Zener symbol (as on the main board)."""
    return part(s, "D", "Device:D_Zener", val, fp, {"1": cathode, "2": anode}, **kw)


def TIE(s, a, b, **kw):
    """Net tie: a Kelvin sense connection that stays a separate net."""
    return part(s, "NT", "Device:NetTie_2", "NetTie", NETTIE, {"1": a, "2": b}, lcsc="n/a (copper)", **kw)


L_TERM = "n/a (plated hole; bolt, nut and locking washer bought separately)"


def TERMINAL(s, net, role, note, fp=TERM, lcsc=L_TERM):
    return part(s, "J", "Connector_Generic:Conn_01x01", role, fp, {"1": net}, role=role, lcsc=lcsc, note=note)


def CMP(s, out, inp, inn, role, note=""):
    """TLV7021 open-drain comparator, SOT-23-5 (pins per TI SLVSDM5F p3: 1 OUT, 2 VEE, 3 IN+, 4 IN-, 5 VCC).
    KiCad's TLV7041DBV symbol has the same pinout and an open-collector output pin."""
    r = part(s, "U", "Comparator:TLV7041DBV", "TLV7021DBVR", SOT23_5,
             {"1": out, "2": "GND", "3": inp, "4": inn, "5": "3V3_PB"}, lcsc=L_CMP, role=role,
             note="260 ns, open drain to 6 V regardless of VCC, inputs to 6 V regardless of VCC, POR = high-Z "
                  "(TLV7021 SLVSDM5F p1, p5, sect. 7.4). " + note)
    C(s, "100nF 100V", "3V3_PB", "GND", lcsc=L_C100N)
    return r


# ===================================================================== 1. bus input
s = "p1"
TERMINAL(s, "VBUS", "J_BUS+", "BUS+ bolt-through plated hole, M6 (LEAD CHANGE, JLCPCB fit, D5; was REDCUBE M6). M6 so a "
         "reversed bus lead can't be bolted on (its M5 lug won't pass an M6 bolt). M6 bolt, ring lug, Nord-Lock or serrated "
         "washer and nut, torque stripe (B2)", fp=TERM_M6)
TERMINAL(s, "BUS_NEG", "J_BUS-", "BUS- bolt-through plated hole, M5 (LEAD CHANGE, JLCPCB fit, D5; was REDCUBE M5 "
         "7460305). M5 bolt, ring lug, Nord-Lock or serrated washer and nut, torque stripe (B2)")
DZ(s, "SMDJ30A JKSEMI (TVS, 48.4 V clamp at 62 A)", "GND", "VBUS", lcsc=L_TVS, role="TVS_BUS",
   note="D2. JKSEMI SMDJ datasheet (2021-10-21) p2: VR 30 V (above 29.4 V full charge), IR 2 uA at VR, VBR 33.3-36.8 V "
        "at 1 mA, VC 48.4 V max at 62 A (10/1000 us); p1: 3 kW, 8 W steady at TL 75 C. Below the hybrids' 50 V; "
        "ABOVE the DRV8701's 47 V abs max at full pulse current")
DZ(s, "Lower clamp or brake-chopper tap (TO DECIDE)", "GND", "VBUS", dnp=True, role="TVS_LOW", lcsc="TO DECIDE",
   note="DNP footprint. No SMDJ with VR >= 29.4 V clamps under 47 V at full pulse current; a brake chopper "
        "or active clamp is the likely answer")
for _ in range(4):
    C(s, "4.7uF 100V X7S", "VBUS", "GND", fp=C1210, lcsc=L_C4U7, note="Input ceramics at the terminals")
C(s, "100nF 100V", "VBUS", "GND", lcsc=L_C100N)
# bus-current shunt: three 1 mOhm in parallel = 0.333 mOhm (BUILDER CHANGE from a single 0.1-0.25 mOhm part)
for i in range(3):
    R(s, "1m 1% 5W (CSS2H-2512R-1L00F)", "GND", "BUS_NEG", fp=R2512, lcsc=L_SHUNT, role="RS_BUS%d" % (i + 1),
      note="Bus-current shunt in BUS-, 3 in parallel = 0.333 mOhm. Kelvin taps averaged over all three (R_KP/R_KN, D2)")
part(s, "U", "Amplifier_Current:INA240A1PW", "INA240A1PWR (20 V/V)", TSSOP8,
     {"1": "GND", "2": "BSNS_P", "3": "BSNS_N", "4": "GND", "5": "3V3_PB", "6": "GND", "7": "3V3_PB",
      "8": "REGEN_I_LOC"}, lcsc=L_INA, role="U_BUSI",
     note="REF1 to VS, REF2 to GND: output at VS/2 for 0 A (INA240 SBOS662C sect. 8.4.3.2 p14). Drive current "
          "(GND above BUS_NEG) reads above mid, regen below. Pin 1 is NC, tied to GND (p3)")
C(s, "100nF 100V", "3V3_PB", "GND", lcsc=L_C100N)
R(s, "10k 0.1%", "REGEN_I_LOC", "REGEN_I", lcsc=L_R10K_01, role="R_REGEN_I",
  note="D2: 10k (was 1k): limits back-feed into a parked main board's ADC to ~0.1 mA. D4: 0.1 %, so REGEN_I's "
       "source matches REF_SENSE's 10.0k")
CMP(s, "REGEN_LOC", "RG_IN", "RG_TH", role="U_REGEN",
    note="REGEN_LOC (then the U_REGEN_BUF buffer to REGEN_N, D4) low when INA240 output < RG_TH: regen above ~146 A board total (TO SET)")
R(s, "39k 1%", "3V3_PB", "RG_TH", lcsc=L_R39K, role="R_RG_TOP", note="Regen threshold TO SET (design_calcs.py)")
R(s, "10k 1%", "RG_TH", "GND", lcsc=L_R10K, role="R_RG_BOT")
C(s, "100nF 100V", "RG_TH", "GND", lcsc=L_C100N)
# D2 (checker S3): average the Kelvin taps over all three shunts. One 10 ohm per pad, placed AT that pad.
for i in range(3):
    R(s, "10R 1%", "KP%d_PAD" % (i + 1), "BSNS_P", lcsc=L_R10R, role="R_KP%d" % (i + 1),
      note="Kelvin averaging: from RS_BUS%d's board-side pad (net tie NT_KP%d, D4) to BSNS_P" % (i + 1, i + 1))
for i in range(3):
    R(s, "10R 1%", "KN%d_PAD" % (i + 1), "BSNS_N", lcsc=L_R10R, role="R_KN%d" % (i + 1),
      note="Kelvin averaging: from RS_BUS%d's terminal-side pad (net tie NT_KN%d, D4) to BSNS_N" % (i + 1, i + 1))
# D2 (checker nit 4): RC into the regen comparator so INA240 ripple can't make REGEN_N chatter
R(s, "1k", "REGEN_I_LOC", "RG_IN", lcsc=L_R1K, role="R_RG_F", note="Regen comparator input filter, 1k / 10 nF = 10 us")
C(s, "10nF", "RG_IN", "GND", lcsc=L_C10N)
# D2 (lead + Firmware): REF_SENSE on port pin 24 = the INA240's mid-rail reference, so the main board reads
# REGEN_I - REF_SENSE (cancels the board-to-board ground shift) and REF_SENSE alone shows the shift.
R(s, "10k 0.1%", "3V3_PB", "REF_MID", lcsc=L_R10K_01, role="R_REF_TOP",
  note="Copies the INA240's internal VS/2 divider (0.1 % max, SBOS662C p5). Take 3V3_PB at U101 pin 5")
R(s, "10k 0.1%", "REF_MID", "GND", lcsc=L_R10K_01, role="R_REF_BOT", note="Take GND at U101 pin 4 (same point as the INA)")
C(s, "100nF 100V", "REF_MID", "GND", lcsc=L_C100N, dnp=True, role="C_REF_MID",
  note="D4: DNP. Fitted, it makes REF_SENSE a 5k source at PWM frequencies against REGEN_I's 10k. Unfitted, "
       "REF_SENSE is a flat 10.0k source and follows 3V3_PB noise just as the INA240's own VS/2 does")
R(s, "5k 0.1%", "REF_MID", "REF_SENSE", lcsc=L_R5K_01, role="R_REF_S",
  note="D4: series 5.00k + divider 5.00k = 10.00k source, equal to REGEN_I's 10.0k (0.1 % parts; design_calcs §4)")
# D4 (checker R1): a net tie at each bus-shunt pad, so the layout can't join the averaging R to other copper.
for i in range(3):
    TIE(s, "GND", "KP%d_PAD" % (i + 1), role="NT_KP%d" % (i + 1),
        note="Kelvin tap at RS_BUS%d's board-side (GND) pad; R_KP%d sits at this pad" % (i + 1, i + 1))
for i in range(3):
    TIE(s, "BUS_NEG", "KN%d_PAD" % (i + 1), role="NT_KN%d" % (i + 1),
        note="Kelvin tap at RS_BUS%d's terminal-side (BUS_NEG) pad; R_KN%d sits at this pad" % (i + 1, i + 1))
# D4 (lead): REGEN_N leaves through an Ioff-specified open-drain buffer, as NFAULT_N does.
R(s, "10k", "REGEN_LOC", "3V3_PB", lcsc=L_R10K, role="R_REGEN_PU", note="Local pull-up for U_REGEN's open-drain output")
part(s, "U", "74xGxx:74LVC1G07", "SN74LVC1G07DBVR", SOT23_5,
     {"1": "NC", "2": "REGEN_LOC", "3": "GND", "4": "REGEN_N", "5": "3V3_PB"}, lcsc=L_BUF, role="U_REGEN_BUF",
     note="Open-drain, Ioff-specified buffer (SN74LVC1G07 p1, p6). D4: the TLV7021's Ioff is only inferred")
C(s, "100nF 100V", "3V3_PB", "GND", lcsc=L_C100N)

# ===================================================================== 2. local rail
s = "p2"
R(s, "100R", "VBUS", "LDO_IN", lcsc=L_R100, role="R_LDO_IN", note="Small input filter for the LDO")
C(s, "4.7uF 100V X7S", "LDO_IN", "GND", fp=C1210, lcsc=L_C4U7)
part(s, "U", "Regulator_Linear:TPS7A4101DGN", "TPS7A4001DGNR (100 V LDO, adj.)", DGN8,
     {"1": "3V3_PB", "2": "LDO_FB", "3": "NC", "4": "GND", "5": "LDO_IN", "6": "NC", "7": "NC", "8": "LDO_IN",
      "9": "GND"}, lcsc=L_LDO, role="U_LDO",
     note="KiCad's TPS7A4101DGN symbol: same pinout as the TPS7A4001 (TPS7A4001 SBVS162B p3). 100 V input. "
          "EN tied to IN (allowed, p3). VREF 1.173 V typ (p5)")
R(s, "180k 1%", "3V3_PB", "LDO_FB", lcsc=L_R180K, role="R_FB_TOP", note="VOUT = 1.173 x (1 + 180/100) = 3.28 V")
R(s, "100k 1%", "LDO_FB", "GND", lcsc=L_R100K, role="R_FB_BOT", note="11.7 uA, above the 10 uA minimum (p5 note 1)")
C(s, "10nF", "3V3_PB", "LDO_FB", lcsc=L_C10N, note="Feed-forward (CBYP in TI's typical application, p1)")
C(s, "10uF 25V", "3V3_PB", "GND", fp=C0805, lcsc=L_C10U, note="COUT > 4.7 uF required (p3)")
C(s, "100nF 100V", "3V3_PB", "GND", lcsc=L_C100N)
part(s, "TH", "Device:Thermistor_NTC", "NTC 10k B3435 (NTCG163JF103FT1S)", R0603, {"1": "TEMP_LOC", "2": "GND"},
     lcsc=L_NTC, role="TH_FET", note="On the copper beside the hottest high-side FET (Layout2: build_layout.py places it). "
     "B25/85 3435 K per DigiKey listing; TDK datasheet not downloaded (TO VERIFY)")
R(s, "1.2k 1%", "3V3_PB", "TEMP_LOC", lcsc=L_R1K2, role="R_NTC_TOP",
  note="Draft6 (lead, Firmware): re-biased from 10k so 60-120 C reads 2.35-1.12 V (mid-scale, ~21 mV/K at 90 C). "
       "Open NTC -> 3.3 V, shorted NTC -> 0 V: both outside the 0-150 C window (design_calcs section 10)")
C(s, "100nF 100V", "TEMP_LOC", "GND", lcsc=L_C100N)
R(s, "10k", "TEMP_LOC", "TEMP", lcsc=L_R10K, role="R_TEMP",
  note="D2: 10k (was 1k): limits back-feed into a parked main board's ADC")
R(s, "10k", "NFAULT_LOC", "3V3_PB", lcsc=L_R10K, role="R_NFAULT_PU",
  note="Local pull-up for both drivers' nFAULT (>= 10k, DRV8701 p4)")
part(s, "U", "74xGxx:74LVC1G07", "SN74LVC1G07DBVR", SOT23_5,
     {"1": "NC", "2": "NFAULT_LOC", "3": "GND", "4": "NFAULT_N", "5": "3V3_PB"}, lcsc=L_BUF, role="U_NFAULT",
     note="Open-drain, Ioff-specified buffer (SN74LVC1G07 p1, p6): an unpowered power board can't load the main "
          "board's NFAULT_N pull-up. BUILDER ADDITION")
C(s, "100nF 100V", "3V3_PB", "GND", lcsc=L_C100N)
R(s, "22k 1%", "3V3_PB", "SC_TH", lcsc=L_R22K, role="R_SC_TOP", note="Short threshold TO SET: 1.03 V here = 2.05 V on SO")
R(s, "10k 1%", "SC_TH", "GND", lcsc=L_R10K, role="R_SC_BOT")
C(s, "100nF 100V", "SC_TH", "GND", lcsc=L_C100N)
C(s, "10uF 25V", "3V3_PB", "GND", fp=C0805, lcsc=L_C10U,
  note="D2 (checker nit 1): second 10 uF so COUT stays > 4.7 uF after DC-bias loss (TPS7A4001 p3)")
# D4 (lead): both wheels' short comparators wire-OR onto SHORT_LOC, then one Ioff-specified buffer to SHORT_N.
R(s, "10k", "SHORT_LOC", "3V3_PB", lcsc=L_R10K, role="R_SHORT_PU", note="Local pull-up for both U_SHORT outputs")
part(s, "U", "74xGxx:74LVC1G07", "SN74LVC1G07DBVR", SOT23_5,
     {"1": "NC", "2": "SHORT_LOC", "3": "GND", "4": "SHORT_N", "5": "3V3_PB"}, lcsc=L_BUF, role="U_SHORT_BUF",
     note="Open-drain, Ioff-specified buffer (SN74LVC1G07 p1, p6); adds about 4 ns (C7829 listing, 4.2 ns at 3.3 V). D4")
C(s, "100nF 100V", "3V3_PB", "GND", lcsc=L_C100N)
# Draft6 (checker's FET-package review S2, lead): drive-direction bus overcurrent onto the SHORT latch path. It reads
# the same filtered INA240 output as the regen comparator (RG_IN); drive current reads ABOVE mid-scale.
CMP(s, "SHORT_LOC", "OC_TH", "RG_IN", role="U_BUSOC",
    note="Draft6: SHORT_LOC low when the bus current exceeds about 202 A drive (INA240 output > OC_TH). Catches a "
         "phase or heatsink shorted to the board's GND (that current misses both wheel shunts), and both wheels far "
         "over their limit; NOT a motor lead to the battery's BUS- (that current never crosses the bus shunt). "
         "Draft7: OC_TH 3.0 V is only ~0.1 V under the INA240's top swing (VS - 0.2 V). TO SET at the bench")
R(s, "10k 1%", "3V3_PB", "OC_TH", lcsc=L_R10K, role="R_OC_TOP", note="Draft6: OC_TH = 3V3_PB x 100/110 = 2.99 V = ~200 A drive (design_calcs)")
R(s, "100k 1%", "OC_TH", "GND", lcsc=L_R100K, role="R_OC_BOT")
C(s, "100nF 100V", "OC_TH", "GND", lcsc=L_C100N)
# Draft6 (lead, agreed with Firmware): AT_LIMIT_N. During the DRV8701's current-limit chopping (slow decay, both low
# sides on) the motor current recirculates past the wheel shunt, so ISENSE reads low exactly at the limit. Both
# drivers' SNSOUT (open-drain, low while chopping, SLVSCX5B 7.3.4.1) are wire-ORed on SNSOUT; each chop's falling
# edge (re)triggers a monostable, so one 25 us chop (tOFF, p8) holds AT_LIMIT_N low for tw = K x Rext x Cext:
# 100k x 470 nF = 47 ms nominal, >= 30 ms worst case (2026-12-25: K 1.0-1.1, SCES586E p7; R -1 %; C -10 %, -10 % DC
# bias (EST), -15 % X7R class limit, -5 % aging (EST) = 30.4 ms. Draft7, checker S5, said >= ~35 ms with about -8 %
# typical X7R drift at 85 C). Retriggerable: it
# stays low while chopping continues, then ~47 ms more.
part(s, "U", "74xGxx:74LVC1G123", "SN74LVC1G123DCUR", DCU8,
     {"1": "SNSOUT", "2": "3V3_PB", "3": "3V3_PB", "4": "GND", "5": "AT_LIMIT_LOC", "6": "LIM_CX", "7": "LIM_RC",
      "8": "3V3_PB"}, lcsc=L_MONO, role="U_LIM_MONO",
     note="Draft6: retriggerable monostable, Schmitt inputs (SCES586E p1). A = SNSOUT falling edge; B and CLR "
          "held high (p3). Q high for ~47 ms after the last chop. TI DCU land (2 oz spacing)")
R(s, "100k 1%", "3V3_PB", "LIM_RC", lcsc=L_R100K, role="R_LIM_EXT", note="Rext (>= 1k at VCC >= 3 V, SCES586E p5)")
C(s, "470nF 25V", "LIM_RC", "LIM_CX", lcsc=L_C470N, role="C_LIM_EXT",
  note="Cext between Rext/Cext (+) and Cext (SCES586E p13). tw = 100k x 470 nF = 47 ms nominal")
C(s, "100nF 100V", "3V3_PB", "GND", lcsc=L_C100N)
part(s, "U", "74xGxx:74LVC1G06", "SN74LVC1G06DBVR", SOT23_5,
     {"2": "AT_LIMIT_LOC", "3": "GND", "4": "AT_LIMIT_N", "5": "3V3_PB"}, lcsc=L_INV_OD, role="U_LIM_BUF",
     note="Draft6: open-drain INVERTER, Ioff specified (SN74LVC1G06 SCES295AB p1, p6). The '123 has only a Q output "
          "(high = at limit), so the 1G07's inverting twin gives AT_LIMIT_N low = at limit with one part")
C(s, "100nF 100V", "3V3_PB", "GND", lcsc=L_C100N)
# Draft8 (checker's Layout3 review, S3): a DNP filter footprint at U205's A input. SNSOUT is a 40-68 mm open-drain
# net from the two drivers into an edge-triggered input; a spike would falsely hold AT_LIMIT_N for ~47 ms. 1 nF with
# the two 10k pull-ups in parallel (5k) gives tau ~5 us (estimate), well under the 25 us chop (tOFF, SLVSCX5B p8).
# Written last on this sheet so no earlier reference moves. Fit it only if the bench shows false triggers.
C(s, "1nF 50V", "SNSOUT", "GND", lcsc=L_C1N, dnp=True, role="C_LIM_A",
  note="Draft8, checker S3: DNP. Fit only if the bench shows false AT_LIMIT_N triggers. tau ~5 us with the 5k of "
       "pull-ups (estimate) vs the 25 us tOFF (SLVSCX5B p8)")

# ===================================================================== 3. drive port
s = "p3"
PORT = {
    "1": "PWM_L", "2": "GND", "3": "PWM_R", "4": "GND", "5": "DIR_L", "6": "DIR_R", "7": "DRV_SLEEP_EN",
    "8": "GND", "9": "VREF_L", "10": "VREF_R", "11": "GND", "12": "ISENSE_L", "13": "ISENSE_R", "14": "GND",
    "15": "TEMP", "16": "REGEN_I", "17": "GND", "18": "NFAULT_N", "19": "SHORT_N", "20": "REGEN_N", "21": "GND",
    "22": "AT_LIMIT_N",  # Draft6 (lead + Firmware): was NC (MDDS_TX, MDDS30 mode only on the main board)
    "23": "GND",      # BOARD_PRESENT_N: tied to GND on the power board
    "24": "REF_SENSE",  # D2 (lead + Firmware): was GND
}
part(s, "J", "Connector_Generic:Conn_02x12_Top_Bottom", "J_PORT Micro-Fit 3.0 2x12 (43045-2412)", PORT_FP, PORT,
     lcsc=L_PORT, role="J_PORT",
     note="Pin numbers are Molex circuit numbers (row 1 = 1-12, row 2 = 13-24), as KiCad's footprint. The main "
          "board must use the same numbering. Pin 22 AT_LIMIT_N (Draft6; MDDS_TX on the main board in MDDS30 mode only); pin 23 BOARD_PRESENT_N = GND; "
          "pin 24 REF_SENSE (D2, was GND)")
R(s, "1k", "DRV_SLEEP_EN", "SLEEP_IN", lcsc=L_R1K, role="R_SLEEP_S", note="Series R on the port input")
R(s, "10k", "SLEEP_IN", "GND", lcsc=L_R10K, role="R_SLEEP_PD",
  note="10k pull-down: a loose cable = both drivers asleep (plus the DRV8701's internal 64-173k, p7)")


# ===================================================================== 4-5. wheels
HYB_VAL = "220uF 50V hybrid vib-proof (EEHZS1H221V)"
HYB_NOTE = ("LEAD CHANGE (vibration), D3: 8 per wheel, Panasonic ZS vibration-proof (30 G test vs 9.1 G, ZU p4). 3.7 A rms at 100 kHz / "
            "125 C x 0.85 at 20 kHz = 3.15 A each (ZS p2); 8 = 25.2 A against ~20 A rms at 40 A. "
            "Land: Panasonic Hybrid_landP_e.pdf p1, vibration-proof size G, supportive pads drawn (D4); G vs G16 TO CONFIRM")
def wheel(s, X):
    sfx = "_" + X
    n = lambda base: base + sfx  # noqa: E731
    part(s, "U", "PowerBoardV1:DRV8701E", "DRV8701ERGER", "Package_DFN_QFN:"
         "Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm",  # D5: no 0.2 mm EP vias (2 oz ring); vias at routing
         {"1": n("VM"), "2": n("VCP"), "3": n("CPH"), "4": n("CPL"), "5": "GND", "6": n("VREF_F"),
          "7": n("AVDD"), "8": n("DVDD"), "9": "NFAULT_LOC", "10": "SNSOUT", "11": n("SO"),
          "12": n("IDRIVE"), "13": "SLEEP_IN", "14": n("PWM_IN"), "15": n("DIR_IN"), "16": "GND",
          "17": n("GH1"), "18": n("SH1"), "19": n("GL1"), "20": n("SN"), "21": n("SP"), "22": n("GL2"),
          "23": n("SH2"), "24": n("GH2"), "25": "GND"},
         lcsc=L_DRV, role="U_DRV" + sfx,
         note="EN = PWM, PH = DIR, nSLEEP shared. Draft6: SNSOUT wire-ORed with the other driver's, stretched to AT_LIMIT_N (port pin 22)")
    R(s, "2R2 1206", "VBUS", n("VM"), fp=R1206, lcsc=L_R2R2, role="R_VM" + sfx,
      note="D2: 2.2 ohm (was 1 ohm; spec allows 1-2.2). Slows a hard bus step on VM below 2 V/us (p5)")
    C(s, "4.7uF 100V X7S", n("VM"), "GND", fp=C1210, lcsc=L_C4U7,
      note="VM >= 10 uF (DRV8701 p3): three 4.7 uF (third added in D2) so it holds after DC bias")
    C(s, "4.7uF 100V X7S", n("VM"), "GND", fp=C1210, lcsc=L_C4U7)
    C(s, "100nF 100V", n("VM"), "GND", lcsc=L_C100N, note="0.1 uF at the VM pin (p3)")
    C(s, "1uF 50V", n("VCP"), n("VM"), lcsc=L_C1U, note="VCP to VM, 16 V 1 uF min (p3)")
    C(s, "100nF 100V", n("CPH"), n("CPL"), lcsc=L_C100N, note="CPH-CPL 0.1 uF X7R rated for VM (p3)")
    C(s, "1uF 50V", n("AVDD"), "GND", lcsc=L_C1U, note="AVDD 1 uF 6.3 V min (p3)")
    C(s, "1uF 50V", n("DVDD"), "GND", lcsc=L_C1U, note="DVDD 1 uF 6.3 V min (p3)")
    R(s, "68k", n("IDRIVE"), n("AVDD"), lcsc=L_R68K, role="R_IDRIVE" + sfx,
      note="68k to AVDD = 150 mA source / 300 mA sink (DRV8701 Table 5 p20)")
    R(s, "10k", "SNSOUT", "3V3_PB", lcsc=L_R10K, role="R_SNSOUT" + sfx,
      note="Pull-up >= 10k (p4). Draft6: both on the shared SNSOUT (5k total, 0.66 mA, under the 2 mA VOL spec, p6)")
    # port inputs: series R then pull-down at the chip side
    R(s, "1k", "PWM" + sfx, n("PWM_IN"), lcsc=L_R1K, role="R_PWM_S" + sfx, note="Series R on the port input")
    R(s, "10k", n("PWM_IN"), "GND", lcsc=L_R10K, role="R_PWM_PD" + sfx, note="10k pull-down: EN low = brake")
    R(s, "1k", "DIR" + sfx, n("DIR_IN"), lcsc=L_R1K, role="R_DIR_S" + sfx)
    R(s, "10k", n("DIR_IN"), "GND", lcsc=L_R10K, role="R_DIR_PD" + sfx)
    R(s, "100k", "VREF" + sfx, "GND", lcsc=L_R100K, role="R_VREF_PD" + sfx,
      note="Pull-down on the port side, so it adds no divider error to the 10k RC")
    R(s, "10k", "VREF" + sfx, n("VREF_F"), lcsc=L_R10K, role="R_VREF_S" + sfx, note="VREF RC: 10k / 1 uF = 10 ms")
    C(s, "1uF 50V", n("VREF_F"), "GND", lcsc=L_C1U)
    # SO: to the port, and to the short comparator
    R(s, "10k", n("SO"), "ISENSE" + sfx, lcsc=L_R10K, role="R_ISENSE" + sfx,
      note="D2: 10k (was 1k): limits back-feed and a 4.8 V fault level into the main board; it can be the R of the "
           "main board's 200 Hz RC (82 nF there gives ~190 Hz)")
    R(s, "4.7k 1%", n("SO"), n("SC_IN"), lcsc=L_R4K7, role="R_SC_A" + sfx,
      note="Halves SO for the comparator, so its input stays inside its 3.3 V common-mode range")
    R(s, "4.7k 1%", n("SC_IN"), "GND", lcsc=L_R4K7, role="R_SC_B" + sfx)
    C(s, "100pF C0G", n("SC_IN"), "GND", lcsc=L_C100P, note="About 0.24 us filter, TO TUNE on the bench")
    CMP(s, "SHORT_LOC", "SC_TH", n("SC_IN"), role="U_SHORT" + sfx,
        note="SHORT_LOC (then U_SHORT_BUF on sheet 2 to SHORT_N, D4) low when SO/2 > SC_TH: about 100 A typ (TO SET)")
    # bridge
    for leg in ("1", "2"):
        R(s, "2R2", n("GH" + leg), n("GH%sG" % leg), lcsc=L_R2R2_0603, role="R_GH%s%s" % (leg, sfx),
          note="Draft6: 2.2 ohm per die (was a 0 ohm): damps the two paralleled gates against each other (checker N4). "
               "The DRV8701 is a current-source driver: this barely changes the edge rate (IDRIVE does)")
        part(s, "Q", "Transistor_FET:CSD18509Q5B", "NTMFS5C628NL (ASSUMED H2b)", SON5X6,
             {"1": n("SH" + leg), "2": n("SH" + leg), "3": n("SH" + leg), "4": n("GH%sG" % leg), "5": "VBUS"},
             lcsc=L_HS, role="Q_HS%s%s" % (leg, sfx),
             note="High side die 1 of 2 (Draft6, ASSUMED H2b): onsemi NTMFS5C628NL, 60 V 2.4 mOhm max at 10 V, Qg 52 nC, "
                  "RthJC 1.3 K/W (onsemi NTMFS5C628NL p1-2). Fallback on the same land: CSD18540Q5B (C86513). "
                  "Symbol: KiCad CSD18509Q5B (same pinout: S 1-3, G 4, D pad)")
        part(s, "Q", "Transistor_FET:Q_NMOS_GSD", "IPT007N06N (ASSUMED A2)", TOLL,
             {"1": n("GL" + leg), "2": n("LSS"), "3": n("SH" + leg)}, lcsc=L_LS, role="Q_LS%s%s" % (leg, sfx),
             note="Low side, 60 V 0.75 mOhm max (Infineon p4). No series gate resistor (addendum D). "
                  "HSOF-8-1 pads: 1 gate, 2 sources, 3 drain tab")
        C(s, "<=10nF", n("GL" + leg), n("LSS"), dnp=True, role="C_GS%s%s" % (leg, sfx), lcsc="TO SET (DNP)",
          note="DNP gate-source footprint against false turn-on (addendum D)")
        C(s, "4.7uF 100V X7S", "VBUS", "GND", fp=C1210, lcsc=L_C4U7, note="Half-bridge ceramics, at the FETs")
        C(s, "4.7uF 100V X7S", "VBUS", "GND", fp=C1210, lcsc=L_C4U7)
        C(s, "100nF 100V", "VBUS", "GND", lcsc=L_C100N)
    R(s, "1m 1% 5W (CSS2H-2512R-1L00F)", n("LSS"), "GND", fp=R2512, lcsc=L_SHUNT, role="RS" + sfx,
      note="Low-side return shunt into the 20 V/V amplifier (Bourns CSS2H-2512 p1: 1 mOhm, 5 W at 70 C terminal)")
    TIE(s, n("LSS"), n("SPK"), role="NT_SP" + sfx, note="Kelvin tap at the shunt pad (then 0 ohm to SP, D2)")
    TIE(s, "GND", n("SNK"), role="NT_SN" + sfx, note="Kelvin tap at the shunt pad (then 0 ohm to SN, D2)")
    C(s, "1nF", n("SP"), n("SN"), lcsc=L_C1N, note="1 nF across SP-SN, as TIDA-00620 C14 (TIDUAW3 p12)")
    for _ in range(6):
        CP(s, HYB_VAL, "VBUS", "GND", fp=CP_HYB_VP, lcsc=L_HYB, note=HYB_NOTE)
    part(s, "J", "Connector_Generic:Conn_01x01", "J_M+" + sfx, TERM, {"1": n("SH1")}, role="J_MP" + sfx,
         lcsc=L_TERM,
         note="Motor + terminal, bolt-through plated hole M5 (LEAD CHANGE, JLCPCB fit, D5). Red mark (colored, not keyed). A WHEEL WIRED BACKWARDS MAKES A SIDE FIGHT")
    part(s, "J", "Connector_Generic:Conn_01x01", "J_M-" + sfx, TERM, {"1": n("SH2")}, role="J_MN" + sfx,
         lcsc=L_TERM, note="Motor - terminal, bolt-through plated hole M5 (LEAD CHANGE, JLCPCB fit, D5). Black mark (colored, not keyed)")
    # ---- D2 additions (appended so Draft1 refs stay put)
    C(s, "4.7uF 100V X7S", n("VM"), "GND", fp=C1210, lcsc=L_C4U7,
      note="D2 (checker B1): third VM capacitor; 14.1 uF nominal, >= 10 uF after DC bias (DRV8701 p3-4)")
    R(s, "0R", n("SPK"), n("SP"), lcsc=L_R0, role="R_SP" + sfx,
      note="D2 (checker nit 6): 0 ohm footprint in SP, so a small RC can be fitted if the bench shows spikes (SP +-1 V, p5)")
    R(s, "0R", n("SNK"), n("SN"), lcsc=L_R0, role="R_SN" + sfx, note="D2: 0 ohm footprint in SN (as R_SP)")
    for _ in range(2):   # D2 DNP footprints, fitted in D3 (LEAD CHANGE, vibration): 8 per wheel
        CP(s, HYB_VAL, "VBUS", "GND", fp=CP_HYB_VP, lcsc=L_HYB, note=HYB_NOTE)
    # ---- Draft6 additions (ASSUMED H2b, checker's FET-package review S1 and N4), appended so earlier refs stay put
    for leg in ("1", "2"):
        R(s, "2R2", n("GH" + leg), n("GH%sG2" % leg), lcsc=L_R2R2_0603, role="R_GH%s%s_2" % (leg, sfx),
          note="Draft6: die 2's own 2.2 ohm gate resistor; route GH/SH symmetrically to both dies")
        part(s, "Q", "Transistor_FET:CSD18509Q5B", "NTMFS5C628NL (ASSUMED H2b)", SON5X6,
             {"1": n("SH" + leg), "2": n("SH" + leg), "3": n("SH" + leg), "4": n("GH%sG2" % leg), "5": "VBUS"},
             lcsc=L_HS, role="Q_HS%s%s_2" % (leg, sfx),
             note="High side die 2 of 2, in parallel with Q_HS%s%s (Draft6, ASSUMED H2b)" % (leg, sfx))
        R(s, "4.7R 1206 (start)", n("SH" + leg), n("SNB" + leg), fp=R1206, dnp=True, role="R_SNB%s%s" % (leg, sfx),
          lcsc="TO SET (DNP, bench)",
          note="Draft6 (checker S1): DNP RC snubber across the low side (SH to LSS), sized at the bench; start 4.7 ohm "
               "/ 4.7 nF (FET package report). Loss C V^2 f = 0.08 W at 29.4 V, 20 kHz (estimate): 1206")
        C(s, "4.7nF 100V (start)", n("SNB" + leg), n("LSS"), fp=C0805, dnp=True, role="C_SNB%s%s" % (leg, sfx),
          lcsc="TO SET (DNP, bench)", note="Draft6: snubber capacitor, C0G or X7R rated >= 100 V")


wheel("p4", "L")
wheel("p5", "R")

# ===================================================================== 6. mechanical and test points
s = "p6"
for i in range(4):
    part(s, "H", "Mechanical:MountingHole", "M3 corner (no copper within 3 mm)", HOLE, {}, role="H_CORNER%d" % (i + 1), lcsc="n/a (drilled)")
for i in range(2):
    part(s, "H", "Mechanical:MountingHole", "M3 heatsink clamp, inside the 100 x 74 mm heatsink (ASSUMED H1)", HOLE, {},
         role="H_FET%d" % (i + 1), lcsc="n/a (drilled)")
for net in ("3V3_PB", "GND", "SO_L", "SO_R", "SNSOUT", "AT_LIMIT_LOC", "VREF_F_L", "VREF_F_R", "SC_TH", "RG_TH",
            "REGEN_I_LOC", "NFAULT_LOC", "SLEEP_IN", "VBUS", "REF_MID"):
    part(s, "TP", "Connector:TestPoint", "TP " + net, TP, {"1": net}, role="TP_" + net, lcsc="n/a (copper)")
# D5 (layout stage 1, lead): heatsink clamp screws, 4 in all with H_FET1/2 (ASSUMED H1). Layout2: all 4 inside the
# 100 x 74 mm heatsink, >= 4 mm from its edges (checker S1)
for i in range(2):
    part(s, "H", "Mechanical:MountingHole", "M3 heatsink clamp, inside the 100 x 74 mm heatsink (ASSUMED H1)", HOLE, {},
         role="H_FET%d" % (i + 3), lcsc="n/a (drilled)")

# ---------------------------------------------------------------- power flags
# Nets fed only through passive parts (terminals, resistors) get a PWR_FLAG.
PWR_FLAGS = {
    "p1": ["VBUS", "GND", "BUS_NEG"],
    "p2": ["LDO_IN"],
    "p4": ["VM_L"],
    "p5": ["VM_R"],
}

# ---------------------------------------------------------------- sheet notes
NOTES = {
    "root": [
        "ROBOT POWER BOARD V1 -- DRAFT, NOT FOR FAB. Draft8, 2026-12-23 (Draft6: paired high sides ASSUMED H2b, NTC re-bias, snubber and bus-overcurrent additions; Draft8: DNP SNSOUT filter C215; layout: Layout3b placement, stage 2 routing). Generated from Hardware/V1/PowerBoard/Scripts/design.py.",
        "TWO IDENTICAL BOARDS (FRONT, REAR). EACH DRIVES ONE AXLE'S LEFT AND RIGHT WHEELS. LOCKING CABLE TO THE MAIN BOARD.",
        "ASSUMED A1: split (main board + two power boards). ASSUMED H2b (Draft6, pending the Owner): 2 x NTMFS5C628NL per high side (CSD18540Q5B fits the same land), IPT007N06N low side.",
        "ASSUMED A3: bought finned heatsink ~100x100x25 mm under each board. A5 DECIDED (Owner, 2026-12-23): 30-35 A continuous, 60 A peaks <= ~2 s per wheel.",
        "THE DRIVE PORT USES THE MAIN SPEC'S DRAFT 7 TABLE, WITH PIN 24 = REF_SENSE (D2, agreed by the lead with Firmware). A loose cable = both drivers asleep.",
        "Every port input: series R + pull-down. Every open-drain output leaves through an SN74LVC1G07 (Ioff specified); analog outputs through >= 4.7k (about 10k source).",
        "A LOOSE BUS- LEAD SENDS MOTOR CURRENT THROUGH THE SIGNAL CABLE: locking lug hardware + firmware cross-check (README).",
        "(DNP) = not fitted. TO SET / TO DECIDE / TO VERIFY are open items: see Hardware/V1/PowerBoard/README.md.",
    ],
    "p1": [
        "A5 DECIDED: bus sized for 2 x 35 A continuous (2 x 60 A peaks, ~2 s). ASSUMED A1: this is one of two power boards.",
        "KEEPING THE BUS UNDER THE DRIVER'S 47 V NEEDS A MEANS NOT YET CHOSEN (A BRAKE CHOPPER OR ACTIVE CLAMP); TO DECIDE AFTER THE BENCH.",
        "TVS_BUS SMDJ30A (JKSEMI): VR 30 V > 29.4 V; clamps at 48.4 V max at 62 A: below the hybrids' 50 V and the FETs' 60 V, ABOVE the DRV8701's 47 V.",
        "BUS+ IS M6, BUS- IS M5: bolt-through plated holes (LEAD CHANGE, JLCPCB fit, D5). A reversed bus lead can't be bolted on.",
        "BUILDER CHANGE: bus shunt = 3 x 1 mOhm in parallel (0.333 mOhm), in BUS-. Kelvin taps averaged: 10 ohm from every pad (D2), each pad behind a net tie (D4).",
        "REGEN_I: mid-scale (VS/2) = 0 A, 6.67 mV/A, regen below mid. REGEN_N above ~146 A board total: ~20 % over Firmware's 2 x 60 A decel limit (confirmed per wheel). Bench checks the margin.",
        "REF_SENSE (port pin 24) = a copy of the INA240's VS/2 reference: the main board reads REGEN_I - REF_SENSE. Both are 10.0k sources (0.1 % parts, D4).",
        "REGEN_N leaves through an SN74LVC1G07 (Ioff specified), as NFAULT_N does (D4).",
        "A pump-up detect for rolling downhill; firmware's response is to brake.",
    ],
    "p2": [
        "3V3_PB comes from the bus only: it is off whenever the contactor is open. Nothing on the main board's always-on 3V3 feeds it.",
        "IF 3V3_PB DIES WITH THE BUS UP, NFAULT_N / SHORT_N / REGEN_N READ HEALTHY. Firmware: TEMP or REGEN_I or REF_SENSE near 0 V = fault.",
        "SHORT threshold SC_TH: about 100 A equivalent (2.05 V on SO at 1 mOhm x 20 V/V), TO SET; >= 1.56 x the chop level.",
        "NFAULT: both drivers' nFAULT wire-ORed locally, then an Ioff-safe open-drain buffer to NFAULT_N (BUILDER ADDITION).",
        "SHORT: both wheels' comparators and (Draft6) the bus drive-overcurrent comparator U_BUSOC (~200 A, reads RG_IN) wire-ORed on SHORT_LOC, then the same kind of buffer to SHORT_N (D4).",
        "TH_FET sits on the copper beside the hottest high-side FET. Draft6: 1.2k pull-up, so 60-120 C is mid-scale (2.35-1.12 V); open NTC = 3.3 V, short = 0 V.",
    ],
    "p3": [
        "PINOUT = PowerBoard/DrivePortTable.md (copy of the main spec's 'Draft 7 changes' table; Draft6: pin 22 = AT_LIMIT_N). Pin 23 BOARD_PRESENT_N = GND. Pin 24 = REF_SENSE (D2).",
        "Pin numbers are Molex circuit numbers (row 1 = 1-12, row 2 = 13-24). The main board must number its header the same way.",
        "DRV_SLEEP_EN is shared by both drivers: 1k series, 10k pull-down. A loose cable means asleep.",
        "Pins: 1 PWM_L | 2 GND | 3 PWM_R | 4 GND | 5 DIR_L | 6 DIR_R | 7 DRV_SLEEP_EN | 8 GND | 9 VREF_L | 10 VREF_R | 11 GND | 12 ISENSE_L",
        "      13 ISENSE_R | 14 GND | 15 TEMP | 16 REGEN_I | 17 GND | 18 NFAULT_N | 19 SHORT_N | 20 REGEN_N | 21 GND | 22 AT_LIMIT_N | 23 BOARD_PRESENT_N (=GND) | 24 REF_SENSE",
        "Inputs (PWM, DIR, VREF): series R + pull-down on the wheel sheets. Outputs: NFAULT_N, SHORT_N and AT_LIMIT_N (buffers on sheet 2; comparators on sheets 4-5), REGEN_N, REGEN_I, REF_SENSE (sheet 1), TEMP (sheet 2), ISENSE (sheets 4-5).",
        "Analog outputs leave through about 10k: the main board's 200 Hz RC can use it as its R. NOTE FOR V2: pin 1 PWM_L faces 13 ISENSE_R, pin 3 PWM_R faces 15 TEMP.",
    ],
    "p4": [
        "ASSUMED H2b (Draft6): each high side = 2 x NTMFS5C628NL in parallel, 2.2 ohm per gate; IPT007N06N low side (DNP gate-source C, no gate R). DNP RC snubber across each low side (bench).",
        "A5 DECIDED (Owner): 35 A continuous, 60 A peaks ~2 s. VREF 1.25 V = 60 A typ (45-69 A worst case); set by the main board's DAC.",
        "PWM 0 AND SLEEP HOLD THE MOTORS (THE DAC STARTS AT 0 V). VREF = 0 V IS NOT AN OFF SWITCH: 2 us blanking still drives ~7 % of each cycle.",
        "BRIDGE: VBUS - Q401 || Q405 (HS1) - SH1_L = M+ - Q402 (LS1) - LSS_L;  VBUS - Q403 || Q406 (HS2) - SH2_L = M- - Q404 (LS2) - LSS_L;  LSS_L - R415 (1 mOhm) - GND.",
        "A WHEEL WIRED BACKWARDS MAKES A SIDE FIGHT. M+ red, M- black (colored marks; bolt-through M5 terminals can't be keyed).",
        "BUILDER CHANGE: SO is not wired to VREF (it would make the limit track the current). SO goes to ISENSE (10k) and the short comparator.",
        "LEAD CHANGE (vibration): bulk = 8 x EEHZS1H221V vibration-proof hybrids per wheel (own land, Panasonic vibration-proof size G; G vs G16 TO CONFIRM).",
    ],
    "p5": [
        "Same circuit as the left wheel. ASSUMED H2b and A5 DECIDED, as on sheet 4.",
        "PWM 0 AND SLEEP HOLD THE MOTORS (THE DAC STARTS AT 0 V). VREF = 0 V IS NOT AN OFF SWITCH: 2 us blanking still drives ~7 % of each cycle.",
        "BRIDGE: VBUS - Q501 || Q505 (HS1) - SH1_R = M+ - Q502 (LS1) - LSS_R;  VBUS - Q503 || Q506 (HS2) - SH2_R = M- - Q504 (LS2) - LSS_R;  LSS_R - R515 (1 mOhm) - GND.",
        "A WHEEL WIRED BACKWARDS MAKES A SIDE FIGHT. M+ red, M- black (colored marks).",
        "LEAD CHANGE (vibration): bulk = 8 x EEHZS1H221V vibration-proof hybrids per wheel, as sheet 4.",
    ],
    "p6": [
        "ASSUMED A3: board about 100 x 100 mm to match the heatsink. 4 x M3 corners + 2 x M3 beside the FET row, no copper within 3 mm.",
        "FETs on top with thermal vias; heatsink underneath on an insulating gap pad, 0.5 mm, >= 5 W/m.K (Draft7 / Layout3 "
        "spec, checker B1; part TBD). 2 oz outer copper, 4 layers.",
        "GROUND STAR: port GND pins, logic GND and driver GND join power GND at one point, beside the bus shunt's board-side pads.",
    ],
}
