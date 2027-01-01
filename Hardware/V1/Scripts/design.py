"""Robot main board V1 -- DRAFT design data (source of truth for the schematic).

Every part: ref, lib symbol, value, footprint, LCSC (or "unknown"), DNP flag,
pin -> net map, plus an optional role (the spec's name, e.g. Q_WDT) and note.
build_schematic.py turns this into KiCad sheets.  Net "NC" = no-connect flag.

Spec: Hardware/V1/DesignSpec-V1-Draft.md at 3b02481 (Draft 7 changes 1-20 with assumptions A1-A9 and the drive-port
pinout; Draft 6 changes 1-4, on top of Draft 5 changes 1-6 with 5a, Draft 4 changes 1-13, Draft 3 changes 1-12 and Draft 2 changes 1-17, 6a-6f) (ElectricalTeam lead, 2026-12-22/23).
Pins are Firmware's proposal, pending the Owner.  Part numbers are candidates.
"""

# ---------------------------------------------------------------- footprints
R0603 = "Resistor_SMD:R_0603_1608Metric"
R0402 = "Resistor_SMD:R_0402_1005Metric"
F0603 = "Fuse:Fuse_0603_1608Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
R2010 = "Resistor_SMD:R_2010_5025Metric"
R5W = "Resistor_THT:R_Axial_Power_L20.0mm_W6.4mm_P22.40mm"
R10W = "Resistor_THT:R_Axial_Power_L50.0mm_W9.0mm_P55.88mm"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"
SOT23_6 = "Package_TO_SOT_SMD:SOT-23-6"
TO252 = "Package_TO_SOT_SMD:TO-252-2"
SOD123 = "Diode_SMD:D_SOD-123"
SMA = "Diode_SMD:D_SMA"
SMB = "Diode_SMD:D_SMB"
SMC = "Diode_SMD:D_SMC"
LED0603 = "LED_SMD:LED_0603_1608Metric"
MF2 = "Connector_Molex:Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal"
MF4 = "Connector_Molex:Molex_Micro-Fit_3.0_43650-0400_1x04_P3.00mm_Horizontal"
MF6 = "Connector_Molex:Molex_Micro-Fit_3.0_43650-0600_1x06_P3.00mm_Horizontal"
F1812 = "Fuse:Fuse_1812_4532Metric"
F2512 = "Fuse:Fuse_2512_6332Metric"   # MainBoardOptoInputs 5: F_SAFETY (50 A fault rating)
F2920 = "Fuse:Fuse_2920_7451Metric"   # MainBoardOptoInputs 5-6: F_TRK (2 A hold, 60 V); F_MBUS until 7
F2410 = "RobotBoardV1:Fuse_BelFuse_0679L_2410_6125Metric"   # MainBoardOptoInputs 7: F_MBUS, Bel 0679L (one-time)
HTSOP8 = "Package_SO:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias"
VSSOP8 = "Package_SO:VSSOP-8_2.3x2mm_P0.5mm"
SC70_5 = "Package_TO_SOT_SMD:SOT-353_SC-70-5"      # Draft9: TI DCK / Nexperia GW
SC70_6 = "Package_TO_SOT_SMD:SOT-363_SC-70-6"
DCT8 = "Package_SO:SSOP-8_2.95x2.8mm_P0.65mm"       # Draft9: TI DCT (SM8)
L_BUCK = "Inductor_SMD:L_Bourns_SRN6045TA"
PH = "Connector_PinHeader_2.54mm:PinHeader_%s_P2.54mm_Vertical"
MF8 = "Connector_Molex:Molex_Micro-Fit_3.0_43650-0800_1x08_P3.00mm_Horizontal"
R0805 = "Resistor_SMD:R_0805_2012Metric"
# Draft2 (S4): every FET driven from 3.3 V logic needs Rds(on) guaranteed at Vgs = 2.5 V
LL_NFET = "N-FET 60V SOT-23, Rds(on) spec'd at Vgs 2.5V (TBD)"
SOD323 = "Diode_SMD:D_SOD-323"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
LFPAK33 = "Package_TO_SOT_SMD:LFPAK33"
# Draft3 (4): low-leakage silicon diode for timing-RC resets (no stock KiCad symbol: generic diode + SOD-323)
LOWLEAK = "BAS416 (low-leakage Si, SOD-323)"
# Draft7
TSSOP14 = "Package_SO:TSSOP-14_4.4x5mm_P0.65mm"
TSSOP16 = "Package_SO:TSSOP-16_4.4x5mm_P0.65mm"
TSSOP24 = "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm"
MSOP10 = "Package_SO:MSOP-10_3x3mm_P0.5mm"
MF24 = "Connector_Molex:Molex_Micro-Fit_3.0_43045-2400_2x12_P3.00mm_Horizontal"
SOCK2X20 = "Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical"   # Draft7-Draft12c J1501 (plug-in module)
# H7Main (Wags, 2026-12-26): J1501 is a shrouded, keyed 2x20 box header with ejector latches (DIN 41651), for a keyed,
# latching ribbon to the NUCLEO-H755ZI-Q carrier board. Same 2.54 mm grid, same pin numbers and nets.
BOX2X20 = "Connector_IDC:IDC-Header_2x20_P2.54mm_Latch_Vertical"
MH_M3 = "MountingHole:MountingHole_3.2mm_M3_Pad"

# ---------------------------------------------------------------- build mode
# H7Main (2026-12-26): V1 is built in MODE B (the H7 module runs the motors, the heartbeat and the safety bus; the ESP32
# talks to it over SPI). Every mode-B link is fitted; every mode-A link stays on the board as a DNP footprint, marked
# MODE-A FALLBACK, until Firmware decides whether mode A stays as a fallback (TO AGREE). check_netlist.py reads this.
BUILD_MODE = "B"
FALLBACK = "MODE-A FALLBACK (DNP; the Owner keeps mode A as unfitted links, 2026-12-26). "


def mode_dnp(mode):
    """A link for `mode` ("A" or "B") is fitted only in that build."""
    return mode != BUILD_MODE


# MainBoardNucleo fix 2 (re-check S1): two variants with the same copper. Each has paste only on the two pads in use
# and its origin at the fitted 0603's centre, so the paste stencil and the pick-and-place file match the build mode.
MODELINK_FPS = {"A": "RobotBoardV1:ModeLink_3Pad_0603_FitA", "B": "RobotBoardV1:ModeLink_3Pad_0603_FitB"}
MODELINK_FP = MODELINK_FPS[BUILD_MODE]
LINK3S = []   # MainBoardNucleo fix pass: one physical 3-pad part per A/B pair (see LINK3)


def LINK3(sheet, name, val, a, common, b, role_a, role_b, note=""):
    """MainBoardNucleo fix pass (checker must-fix 3): an A/B mode-link pair as ONE 3-pad footprint, pads 1 (A side),
    2 (common), 3 (B side) in a row at 1.25 mm pitch. A 0603 fits across 1-2 or across 2-3; the two positions overlap
    by 0.35 mm, so both can't be fitted. The part is always fitted; its Fit field says where (the build mode).
    check_netlist.py splits it back into the two logical links (roles role_a / role_b) for the structural rules."""
    ref = part(sheet, "R", "RobotBoardV1:ModeLink3", val, MODELINK_FP, {"1": a, "2": common, "3": b},
               role="LNK3_" + name,
               note=("MODE LINK (3-pad either/or): fit ONE 0603 %s across pads %s. A = pads 1-2 (%s), B = pads 2-3 "
                     "(%s). %s. SILKSCREEN: MODE LINK, CHANGE ONLY WITH POWER OFF"
                     % (val, "1-2 (mode A)" if BUILD_MODE == "A" else "2-3 (mode B)", a, b, note)))
    PARTS[-1]["fit"] = BUILD_MODE
    LINK3S.append(dict(ref=ref, name=name, value=val, a=a, common=common, b=b, role_a=role_a, role_b=role_b,
                       sheet=sheet))
    return ref


def structural_parts():
    """PARTS plus, for each 3-pad link, its two logical halves (refs <ref>/A, <ref>/B; DNP unless fitted). The
    halves carry phys = (ref, pad) so check_netlist.py can read their nets from the netlist."""
    out = list(PARTS)
    for L_ in LINK3S:
        for side, role_, outer, pad in (("A", L_["role_a"], L_["a"], "1"), ("B", L_["role_b"], L_["b"], "3")):
            out.append(dict(sheet=L_["sheet"], ref=L_["ref"] + "/" + side, lib="Device:R", value=L_["value"], fp="",
                            pins={"1": outer, "2": L_["common"]}, lcsc="", dnp=(side != BUILD_MODE), role=role_,
                            note="logical half %s of %s" % (side, L_["ref"]), phys=(L_["ref"], pad)))
    return out


def mode_note(mode, note):
    # MainBoardNucleo (Firmware): every mode link carries the silkscreen rule
    return ((FALLBACK if mode != BUILD_MODE and mode == "A" else "") + note +
            ". SILKSCREEN: MODE LINK, CHANGE ONLY WITH POWER OFF")


# ---------------------------------------------------------------- sheets
# (key, file stem, title)
SHEETS = [
    ("p1", "PowerInput", "1. Pack input and protection"),
    ("p2", "Logic3V3", "2. Always-on 3.3 V, bench power mux, PERIPH switch"),
    ("p3", "UsbProgramming", "3. USB-C programming and bench power"),
    ("p4", "Esp32", "4. ESP32-WROOM-32E and its pins"),
    ("p5", "IoExpander", "5. I/O expanders: TCA9534 0x20 (safety bus), TCA9535 0x22 (ESP32 segment); OLED isolator"),
    ("p6", "Watchdog", "6. Hardware watchdog and H7 NRST stretcher"),
    ("p7", "SafetyChain", "7. Safety chain: latch K1, Start logic, contactor, precharge, SW_24V, bus bleed"),
    ("p8", "ChargeInhibit", "8. Charge port inhibit"),
    ("p9", "Brakes", "9. Brake coil switches"),
    ("p10", "Pump", "10. Sprayer pump switch"),
    ("p11", "Tracker", "11. Tracker supply and header"),
    ("p12", "MotorPorts", "12. 3V3_MOTOR and the MDDS30 fallback TX buffers (to the drive ports)"),
    # Draft7: sheet 13 (STM32) and sheet 14 (power-stage placeholder) removed; keys p13/p14 left unused so the
    # surviving designators keep their numbers
    ("p15", "H7Module", "15. NUCLEO-H755ZI-Q on four Zio sockets, its power switch and the mode links (mode B fitted)"),
    ("p16", "SafetyBus", "16. Safety I2C bus: TCA9535 0x21, ADS7828 0x4A/0x4B, DAC7574 0x4C"),
    ("p17", "DriveEnable", "17. Driver enable (DRV_SLEEP_EN), brake-then-coast hold, short-trip latch, low-bus comparator"),
    ("p18", "DrivePorts", "18. Drive ports (front, rear): Micro-Fit 2x12, gated fan-out, mode jumper"),
    ("p19", "TftProg", "19. TFT header (ESP32 SPI), backlight switch, ESP-Prog header (DNP)"),
    ("p20", "WheelSpeed", "20. Wheel-speed inputs: four sensor ports, per-channel 5 V / 11 V supply, conditioning"),
    ("p21", "NucleoIo", "21. Nucleo power (7.5 V VIN, 5 V) and I/O: CAN-FD, expansion header, bumpers, display, relay board"),
]

PARTS = []
_count = {}


def _ref(prefix, sheet):
    n = int(sheet[1:])
    k = (prefix, n)
    _count[k] = _count.get(k, 0) + 1
    return "%s%d%02d" % (prefix, n, _count[k])


def skip(sheet, prefix, n=1):
    """Burn designators of parts removed since Draft1, so the remaining refs keep their Draft1 numbers."""
    for _ in range(n):
        _ref(prefix, sheet)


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


def CP(s, val, pos, neg, fp="Capacitor_SMD:CP_Elec_10x10.5", **kw):
    return part(s, "C", "Device:C_Polarized", val, fp, {"1": pos, "2": neg}, **kw)


def L(s, val, a, b, fp=L_BUCK, **kw):
    return part(s, "L", "Device:L", val, fp, {"1": a, "2": b}, **kw)


def FUSE(s, val, a, b, fp=F1812, **kw):
    return part(s, "F", "Device:Fuse", val, fp, {"1": a, "2": b}, **kw)


def D(s, val, anode, cathode, fp=SOD123, lib="Device:D_Schottky", **kw):
    return part(s, "D", lib, val, fp, {"1": cathode, "2": anode}, **kw)


def DZ(s, val, anode, cathode, fp=SOD123, **kw):
    """Zener, or a unidirectional TVS drawn with the Zener symbol."""
    return part(s, "D", "Device:D_Zener", val, fp, {"1": cathode, "2": anode}, **kw)


def CLAMP(s, net, **kw):
    """BAT54S Schottky pair: net clamped to 3V3 and GND."""
    return part(s, "D", "Diode:BAT54S", "BAT54S", SOT23, {"1": "GND", "2": "3V3", "3": net}, **kw)


def LED(s, val, anode, cathode, **kw):
    return part(s, "D", "Device:LED", val, LED0603, {"1": cathode, "2": anode}, **kw)


def NFET(s, val, g, d, sr, lib="Transistor_FET:2N7002", fp=SOT23, **kw):
    return part(s, "Q", lib, val, fp, {"1": g, "2": sr, "3": d}, **kw)


def LLFET(s, g, d, sr, **kw):
    """3.3 V-driven N-FET: Rds(on) guaranteed at Vgs 2.5 V (Draft2, S4)."""
    return NFET(s, LL_NFET, g, d, sr, lib="Transistor_FET:Q_NMOS_GSD", **kw)


# MainBoardChargerSW 2 (checker on 4be9720): datasheet limits for the BZT52C zeners, Diodes DS18004
# (Jobs/2026-12-RobotBoard/Datasheets/Diodes-ds18004-BZT52C.pdf, Electrical Characteristics, TA = 25 C):
# type -> (VZ max at IZT 5 mA [V], IR max [A], at VR [V], VZ tempco max at IZT [mV/C]). The datasheet gives IR at
# 25 C only. check_netlist's charger-clamp rule and design_calcs read these.
ZENER_DS18004 = {
    "BZT52C5V1": (5.4, 2.0e-6, 2.0, 1.2), "BZT52C5V6": (6.0, 1.0e-6, 2.0, 2.5), "BZT52C6V2": (6.6, 3.0e-6, 4.0, 3.7),
    "BZT52C6V8": (7.2, 2.0e-6, 4.0, 4.5), "BZT52C8V2": (8.7, 0.7e-6, 5.0, 6.2),
}
# The charger-sense node CHG_INH_N (DZ_CHG's cathode): at most 3V3 max with an open wire; its readers (U802/U803,
# TLV7031) take 7 V at most (TI SLVSE13J 5.1); an open wire stops reading "charger in" once the node leaks more than
# CHG_LEAK_EDGE (design_calcs h7main(), the blind band). Hot = 70 C (the RES range in design_calcs).
CHG_NODE_VMAX, CHG_IN_ABSMAX, CHG_LEAK_EDGE, CHG_HOT_C = 3.4, 7.0, 12.9e-6, 70
CHG_FIXED_LEAK = 3.4 / (10e3 + 10e6 + 1e6)   # R801 -> CHG_INH_RAW -> the CH6 divider (10M + 1M) with the wire open


def ZCLAMP(s, net, val="BZT52C5V6", **kw):
    """Zener to GND: clamps an input that could see 24-29 V through its series resistor.
    Used instead of a BAT54S to 3V3, which would push mA into a buck that can't sink it."""
    return part(s, "D", "Device:D_Zener", val, SOD123, {"1": net, "2": "GND"}, **kw)


def PFET_SOT23(s, val, g, d, sr, **kw):
    return part(s, "Q", "Transistor_FET:Q_PMOS_GSD", val, SOT23, {"1": g, "2": sr, "3": d}, **kw)


def PFET_DPAK(s, val, g, d, sr, **kw):
    # Q_PMOS_GDS: 1=G 2=D 3=S; TO-252-2 pad 2 is the tab (drain)
    return part(s, "Q", "Transistor_FET:Q_PMOS_GDS", val, TO252, {"1": g, "2": d, "3": sr}, **kw)


def CONN(s, n, nets, fp, role, lcsc="unknown", note="", dnp=False):
    return part(s, "J", "Connector_Generic:Conn_01x%02d" % n, role, fp,
                {str(i + 1): net for i, net in enumerate(nets)},
                role=role, lcsc=lcsc, note=note, dnp=dnp)


def LMR36520(s, vin, en, fb, vcc, boot, sw, dnp=False, role=""):
    return part(s, "U", "RobotBoardV1:LMR36520ADDAR", "LMR36520ADDAR", HTSOP8,
                {"1": "GND", "2": vin, "3": en, "4": "NC", "5": fb, "6": vcc,
                 "7": boot, "8": sw, "9": "GND"},
                lcsc="C2879422 (TI LMR36520ADDAR; JLCPCB 318 in stock, 2026-12-23. C1858395 is the FADDAR FPWM "
                     "variant with 0 stock: not this part)", dnp=dnp,
                role=role,
                note="Project symbol copied from KiCad's LMR36510ADDA (same family, HSOIC-8 DDA). Draft7: pin order "
                     "confirmed against TI's LMR36520 datasheet (1 PGND, 2 VIN, 3 EN, 4 PG, 5 FB, 6 VCC, 7 BOOT, 8 SW; "
                     "DatasheetChecks-2026-12-23). Adjustable only, VFB 1 V. Shutdown 5.3 uA typ, no max. "
                     "EN must not exceed VIN + 0.3 V")


# Draft11 (BOM): no ATO holder that fits this footprint and takes 15 A is in stock at JLCPCB (Keystone 3557-2
# C352820: 0, pre-order minimum 11; Littelfuse 178.6164.0002 C207059 fits but is rated 11 A). Hand-fit, like F703, until
# the lead picks: Littelfuse 178.6165.0002 (C207061, 901 in stock, 30 A) needs KiCad's FLR footprint (8 pins) and
# its KiCad description says PCB <= 1.5 mm (ours is 1.6 mm); its drawing was refused (403).
ATO_HOLDER = ("HAND-FIT (Owner-bought Keystone 3557-2 or Littelfuse 01520900Z): no in-stock JLCPCB holder fits this "
              "footprint at 15 A (2026-12-23). Option: C207061 Littelfuse 178.6165.0002 with the FLR footprint")

# ===================================================================== 1. power input
s = "p1"
CONN(s, 2, ["PACK_IN", "GND"], "Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal",
     role="J_PACK", lcsc="C98732",
     note="XT60PW-M, <=15 A board feed, pack side of the e-stop. Check which pad is + on the Amass drawing")
FUSE(s, "15A ATO", "PACK_IN", "PACK_FUSED", fp="Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin",
     lcsc=ATO_HOLDER, role="F_MAIN")
PFET_DPAK(s, "P-FET 60V >=30A low Rds(on) (e.g. SQD50P06-15L, TBD)", "RP_GATE", "PACK_FUSED", "PACK_PROT",
          role="Q_REV", note="Reverse-polarity P-FET (not LM74800: 413 uA Iq)")
R(s, "4.7M", "RP_GATE", "GND", role="R_REV_G", note="(24-15 V)/4.7M = 2-3 uA idle")
DZ(s, "BZT52C15", "RP_GATE", "PACK_PROT", role="DZ_REV", note="Vsg clamp 15 V")
DZ(s, "SMCJ33A (TVS)", "GND", "PACK_PROT", fp=SMC, lcsc="C332239 (check)", role="TVS_PACK")
CP(s, "100uF 63V", "PACK_PROT", "GND", note="Leakage counts in the idle audit")
C(s, "100nF 100V", "PACK_PROT", "GND", fp=C0805)
FUSE(s, "1A", "PACK_PROT", "SAFETY_24V", fp=F2512, role="F_SAFETY",
     note="Feeds the stop loop, K1 and (through CHAIN_K) the contactor coil. A RESETTABLE PTC, 1 A, 60 V. MainBoardOptoInputs 5 "
          "(the lead's call on item 69): C41414038 LUTE 2512L100/60QR in a 2512, placed in F102's spot. Datasheet "
          "(LUTE-2512L-viaLCSC.pdf p.1, p.3): 1.00 A hold, 1.80 A trip at 25 C; 60 V max; 50 A max fault current; trips in "
          "<= 0.5 s at 8 A; R 0.070-0.400 R. Hold derates to 0.54 A at 70 C, 0.50 A at 85 C. Load: contactor coil 0.25 A "
          "(TO VERIFY, ~0.34 A cold at 29.4 V) + K1 ~28 mA cold + ~11 mA of senses = ~0.38 A worst: 1.42x at 70 C, 1.32x at "
          "85 C. Was C56705121 (1812, 10 A fault) after the re-check, and the 30 V C960026 before. check_netlist pins it at "
          ">= 60 V and >= 40 A. BRING-UP (README item 69): step up to the J701-1 short: a current-limited supply first, "
          "then the pack through ~0.5 R (~50 A); a bare pack short could reach ~250 A (loop ~0.11 R, EST), past "
          "the 50 A rating")
CONN(s, 2, ["MOTOR_BUS_IN", "GND"], MF2, role="J_MOTOR_BUS",
     note="Motor supply after the frame contactor: precharge target, sense and bleed only")
FUSE(s, "2A fast 125V", "MOTOR_BUS_IN", "MOTOR_BUS", fp=F2410, role="F_MBUS",
     lcsc="NOT AT LCSC: Bel Fuse 0679L2000-01 (2 A fast-acting, 2410 ceramic, 125 V AC/DC; DigiKey 0679L2000-01). JLC "
          "global sourcing or hand-fit (Owner's purchase)",
     note="MOTOR_BUS_IN is the pack through the contactor (plus regen up to the TVS clamp). MainBoardOptoInputs 7 (the "
          "lead's call on item 72): a ONE-TIME fuse with a high DC breaking capacity, Bel 0679L2000 (was the PTC C49326266, "
          "40 A fault rating: not enough for a board-side short fed by the pack through the closed contactor). Datasheet "
          "(BelFuse-0679L-Series.pdf p.1-2, p.4): 2 A fast-acting, 125 V AC/DC, 300 A DC at 125 V, 10 kA DC at 86 V "
          "(EST: taken to cover 29.4 V); 100 % for >= 4 h, 200 % <= 5 s; 0.035 R, 0.24 V at 2 A; ~1.97 A at 70 C (EST, "
          "curve p.3). Load: the precharge, ~1.01 A for <= 2.21 s (~51 % of rating); steady with the contactor closed "
          "~5 mA (dividers ~0.28 mA, LM2936 + 3V3_MOTOR ~5 mA EST), ~0.11 A bound (LM2936 at 50 mA + a stuck bleed). "
          "A blown F103 needs a replacement (it doesn't reset); with F103 blown, precharge can't reach the motor bus, so "
          "the contactor can't close onto an uncharged bus (it may close onto one still charged, which is harmless); "
          "either way SW_24V and the drivers stay off. Service with F103 blown: the bleed doesn't reach the motor bus "
          "and the weld detection is blind: meter the bus, replace F103 before driving (MainBoardOptoInputs 7b wording). "
          "Footprint from Bel's pad layout (p.4), in the project library. Not at LCSC")
DZ(s, "SMBJ33A (TVS)", "GND", "MOTOR_BUS", fp=SMB, role="TVS_MBUS", note="Builder addition: regen spikes")

# ===================================================================== 2. logic 3.3 V
s = "p2"
LMR36520(s, "PACK_PROT", "PACK_PROT", "BUCK_FB", "BUCK_VCC", "BUCK_BOOT", "BUCK_SW", role="U_BUCK3V3")
C(s, "4.7uF 100V", "PACK_PROT", "GND", fp=C1210)
C(s, "4.7uF 100V", "PACK_PROT", "GND", fp=C1210)
C(s, "220nF 100V X7R", "PACK_PROT", "GND", fp=C1206, note="MainBoardNucleo fix pass (nit N2): TI SNVSBF0C §8.2.1.2.5 asks 220 nF 100 V X7R at VIN")
C(s, "100nF", "BUCK_BOOT", "BUCK_SW")
C(s, "1uF", "BUCK_VCC", "GND")
L(s, "10uH 3A", "BUCK_SW", "3V3_BUCK")
C(s, "22uF 10V", "3V3_BUCK", "GND", fp=C1210)
C(s, "22uF 10V", "3V3_BUCK", "GND", fp=C1210)
R(s, "1M 1%", "3V3_BUCK", "BUCK_FB", note="FB divider sized for idle. Draft7: VFB 1.000 V +-1.5 % confirmed (TI SNVSBF0C), adjustable only: 3.31 V")
R(s, "432k 1%", "BUCK_FB", "GND")
C(s, "2.2pF C0G", "3V3_BUCK", "BUCK_FB", lcsc="TO FIND (0603 C0G 50 V)",
  note="Feed-forward: required with RFBT 1M (kept for idle: this buck is always on). MainBoardNucleo fix pass (checker "
       "N13): TI SNVSBF0C Eq. 9, CFF = VOUT x COUT / (120 x RFBT x sqrt(VREF/VOUT)) = 3.31 x 44u / (120 x 1M x 0.55) "
       "= 2.2 pF (was 22pF TBD). Eq. 9 is a starting point: confirm on the bench (load step)")
part(s, "U", "Power_Management:TPS2116DRL", "TPS2116DRL", "Package_TO_SOT_SMD:SOT-583-8",
     {"1": "GND", "2": "3V3", "3": "3V3_BUCK", "4": "MUX_PR1", "5": "3V3_BUCK", "6": "USB_3V3",
      "7": "3V3", "8": "NC"}, lcsc="C3235557", role="U_MUX",
     note="VIN1 = buck (priority), VIN2 = USB LDO. MODE/PR1 strapping TO VERIFY")
R(s, "1M", "3V3_BUCK", "MUX_PR1")
R(s, "1M", "MUX_PR1", "GND")
CP(s, "470uF 6.3V low-ESR", "3V3", "GND", fp="Capacitor_SMD:CP_Elec_8x10.5",
   note="ESP32 brownouts without big bulk. LEAKAGE: see the idle audit (MLCC bank alternative)")
C(s, "22uF 10V", "3V3", "GND", fp=C1210)
C(s, "100nF", "3V3", "GND")
part(s, "U", "Power_Management:TPS22917DBV", "TPS22917DBVR", SOT23_6,
     {"1": "3V3", "2": "GND", "3": "PERIPH_EN", "4": "PERIPH_CT", "5": "PERIPH_QOD", "6": "3V3_PERIPH"},
     role="U_PERIPH", note="QOD to VOUT through R: rail discharged when off")
R(s, "100R", "PERIPH_QOD", "3V3_PERIPH", note="Quick-output-discharge path (sets the discharge rate)")
C(s, "1nF", "PERIPH_CT", "GND")
C(s, "1uF", "3V3", "GND")
C(s, "1uF", "3V3_PERIPH", "GND")
R(s, "100k", "PERIPH_EN", "GND", note="PERIPH off by default")

# ===================================================================== 3. USB
s = "p3"
part(s, "J", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C 16P",
     "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
     {"A1": "GND", "B1": "GND", "A12": "GND", "B12": "GND", "A4": "USB_VBUS", "A9": "USB_VBUS",
      "B4": "USB_VBUS", "B9": "USB_VBUS", "A5": "USB_CC1", "B5": "USB_CC2", "A6": "USB_DP",
      "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM", "A8": "NC", "B8": "NC", "SH": "GND"},
     role="J_USB")
R(s, "5.1k", "USB_CC1", "GND")
R(s, "5.1k", "USB_CC2", "GND")
part(s, "U", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", SOT23_6,
     {"1": "USB_DP", "6": "USB_DP", "3": "USB_DM", "4": "USB_DM", "2": "GND", "5": "USB_VBUS"},
     role="U_ESD")
part(s, "U", "Regulator_Linear:AP2112K-3.3", "AP2112K-3.3", SOT23_5,
     {"1": "USB_VBUS", "2": "GND", "3": "USB_VBUS", "4": "NC", "5": "USB_3V3"}, role="U_USBLDO",
     note="Bench path, USB only: feeds the CH340C and TPS2116 VIN2")
C(s, "1uF", "USB_VBUS", "GND")
C(s, "1uF", "USB_3V3", "GND")
part(s, "U", "Interface_USB:CH340C", "CH340C", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
     {"1": "GND", "2": "CH_TXD", "3": "CH_RXD", "4": "USB_3V3", "5": "USB_DP", "6": "USB_DM",
      "7": "NC", "8": "NC", "9": "NC", "10": "NC", "11": "NC", "12": "NC", "13": "CH_DTR",
      "14": "CH_RTS", "15": "GND", "16": "USB_3V3"}, lcsc="C84681", role="U_USBSERIAL",
     note="Runs at 3.3 V (VCC = V3) so its TXD is 3.3 V logic; unpowered without USB")
C(s, "100nF", "USB_3V3", "GND")
R(s, "1k", "CH_TXD", "CH_TXD_R", note="Series into the RX buffer")
R(s, "1k", "CH_TXB", "CH_RXD", note="Series from the TX buffer")
part(s, "Q", "Transistor_BJT:MMBT3904", "MMBT3904", SOT23, {"1": "AR_B1", "2": "CH_RTS", "3": "ESP_EN"},
     role="Q_AR_EN", note="Espressif two-transistor auto-reset")
part(s, "Q", "Transistor_BJT:MMBT3904", "MMBT3904", SOT23, {"1": "AR_B2", "2": "CH_DTR", "3": "ESP_IO0"},
     role="Q_AR_IO0")
R(s, "10k", "CH_DTR", "AR_B1")
R(s, "10k", "CH_RTS", "AR_B2")
# Draft2 (S8): no back-feed into an unpowered CH340C
part(s, "U", "74xGxx:74LVC1G125", "SN74LVC1G125DBVR", SOT23_5,
     {"1": "GND", "2": "U0TXD", "3": "GND", "4": "CH_TXB", "5": "USB_3V3"}, role="U_TXBUF_CH",
     note="Powered from USB_3V3 (the CH340C's side): Ioff input, so the ESP32's TX can't feed an unpowered CH340C")
C(s, "100nF", "USB_3V3", "GND")
part(s, "U", "74xGxx:74LVC1G125", "SN74LVC1G125DBVR", SOT23_5,
     {"1": "USB_OE_N", "2": "CH_TXD_R", "3": "GND", "4": "U0RXD", "5": "3V3"}, role="U_RXBUF_CH",
     note="Hi-Z without USB: U0RXD's pull-up no longer feeds the unpowered CH340C's TXD")
C(s, "100nF", "3V3", "GND")
R(s, "100k", "3V3", "USB_OE_N", note="RX buffer off without USB")
LLFET(s, "USB_3V3", "USB_OE_N", "GND", role="Q_USB_OE", note="USB present -> RX buffer on")
R(s, "100k", "USB_3V3", "GND", note="Defines USB_3V3 low (Q_USB_OE gate pull-down)")
# ---------------- Draft3 additions
R(s, "100k", "CH_TXD_R", "GND", role="R_RXBUF_PD",
  note="Draft3 (7): U_RXBUF_CH's input can't float without USB. 33 uA only while USB is in and CH_TXD idles high")
R(s, "100k", "3V3", "U0RXD", role="R_U0RXD_PU",
  note="Draft3 (11): GPIO3 defined in every state, deep sleep included (not an RTC pin). Nothing flows while "
       "U_RXBUF_CH is high-Z or driving high")

# ===================================================================== 4. ESP32
s = "p4"
part(s, "U", "RF_Module:ESP32-WROOM-32E", "ESP32-WROOM-32E-N4", "RF_Module:ESP32-WROOM-32E",
     {"2": "3V3", "[1,15,38,39]": "GND", "3": "ESP_EN",
      "4": "PACK_SENSE",          # GPIO36 / SENSOR_VP
      "5": "START_SENSE",         # GPIO39 / SENSOR_VN
      "6": "WS3_E",               # GPIO34: Draft11 wheel sensor 3 (PCNT); CHARGER_PRESENT moved to U504 P12
      "7": "MOTOR_POWER_SENSE",   # GPIO35
      "8": "PUMP_ON",             # GPIO32
      "9": "ESP33",               # GPIO33: mode A PWM_R (and rear MDDS30 TX); mode B SPI MOSI
      "10": "ESP25",              # GPIO25: mode A PWM_L (and front MDDS30 TX); mode B SPI SCK
      "11": "WS2_E",              # GPIO26: Draft11 wheel sensor 2 (PCNT); MODEM_PWRKEY moved to U504 P11
      "12": "WS1_E",              # GPIO27: Draft11 wheel sensor 1 (PCNT); TRK_PWR_EN moved to U504 P10
      "13": "ESP14",              # GPIO14: Draft11 mode A wheel sensor 4 (LNK_E14_A); mode B SPI CS
      "14": "NC",                 # GPIO12: never used
      "16": "GPIO13_ID",          # GPIO13: spare + board-ID strap
      "17": "NC", "18": "NC", "19": "NC", "20": "NC", "21": "NC", "22": "NC", "32": "NC",
      "23": "TFT_CS_E",           # GPIO15: TFT CS (strap: high at boot is normal; internal pull-up only)
      "24": "TFT_SCK_E",          # GPIO2: TFT SCK (strap: low/floating at boot; 100k pull-down)
      "25": "ESP_IO0", "26": "ESP4",        # GPIO0, GPIO4: mode A heartbeat; mode B SPI MISO
      "27": "MODEM_RX", "28": "MODEM_TX",   # GPIO16, GPIO17
      "29": "TFT_DC_E",           # GPIO5: TFT DC (strap: internal pull-up, no external pull)
      "30": "GPS_TX", "31": "GPS_RX",       # GPIO18, GPIO19
      "33": "SDA", "34": "U0RXD", "35": "U0TXD", "36": "SCL",
      "37": "TFT_MOSI_E"},        # GPIO23: TFT MOSI (A7, A9: BRAKE_RELEASE moved to the TCA9535)
     lcsc="C701341", role="U_ESP32", note="Pins per Firmware's table and the 2026-12-23 agreements, pending the Owner")
C(s, "22uF 10V", "3V3", "GND", fp=C1210)
C(s, "100nF", "3V3", "GND")
R(s, "10k", "3V3", "ESP_EN")
C(s, "1uF", "ESP_EN", "GND")
part(s, "SW", "Switch:SW_Push", "RESET (EN)", "Button_Switch_SMD:SW_SPST_EVQP0",
     {"1": "ESP_EN", "2": "GND"}, role="SW_RESET")
part(s, "SW", "Switch:SW_Push", "BOOT (IO0)", "Button_Switch_SMD:SW_SPST_EVQP0",
     {"1": "ESP_IO0", "2": "GND"}, role="SW_BOOT")
R(s, "10k", "3V3", "ESP_IO0")
CONN(s, 5, ["U0TXD", "U0RXD", "ESP_EN", "ESP_IO0", "GND"], PH % "1x05", role="J_UART0",
     note="TX0, RX0, EN, IO0, GND. NO POWER PIN on purpose")
R(s, "4.7k", "SDA", "3V3", note="ESP32-segment I2C pull-ups on always-on 3V3 (third expander, OLED isolator)")
R(s, "4.7k", "SCL", "3V3")
R(s, "4.7k", "PUMP_ON", "GND", note="Pump off through boot (HIGH = on)")
R(s, "4.7k", "BRAKE_RELEASE", "GND", role="R_BRK_PD",
  note="HIGH = release. Draft8 (S7): BRAKE_RELEASE is TCA9535 P03 (A7). This pull-down holds the brakes only from a "
       "TCA9535 power-on reset until firmware writes P03; the TCA9535 HOLDS P03 through an ESP32 reset, so after an "
       "ESP32 crash the brakes engage when the watchdog drops K1 (<= 0.29 s default jumper, <= 0.59 s open). Firmware: "
       "write U1601's outputs low first on boot")
R(s, "10k", "MODEM_PWRKEY", "GND", note="'Not pressed' ASSUMED LOW: verify the tracker's PWRKEY. Draft11: driven by U504 P11 (was GPIO26)")
R(s, "4.7k", "TRK_PWR_EN", "GND", note="Tracker off by default (U504 is all inputs at power-up). Draft11: driven by U504 P10 (was GPIO27); 4.7k kept, 0.7 mA while on")
skip(s, "R")   # fix pass: R409 (LNK_ID_A) is the A side of R419's 3-pad
part(s, "TP", "Connector:TestPoint", "GPIO13", "TestPoint:TestPoint_Pad_D1.5mm", {"1": "GPIO13_ID"})
CONN(s, 2, ["START_SUP2", "GND"], MF2, role="J_START_SENSE",
     note="Start button's SECOND contact (sense/wake). Builder addition: J_STOP has no spare pins. MainBoardOptoInputs "
          "(2026-12-31, Owner approved): 1 = the opto LED's cathode (U_SS_OPTO), 2 = GND (was START_RAW2)")
R(s, "330R", "3V3", "SS_LED_D", role="R_SS_LED",
  note="MainBoardOptoInputs: U_SS_OPTO's LED series R from always-on 3V3 (was 1k to START_SUP2). ~4.5 mA (3.8-5.5 mA, "
       "EST) only while Start is pressed; 0 parked")
R(s, "10k", "START_RAW2", "GND", role="R_SS_PD",
  note="MainBoardOptoInputs: 10k (was 100k) so the opto's hot dark current (<= ~20 uA EST) lifts START_RAW2 <= 0.2 V. "
       "Dark (no LED current) = LOW = no Start: fails safe")
R(s, "10k", "START_RAW2", "START_SENSE", note="Series at GPIO39 (active high)")
# GPIO35: motor supply after the contactor; ADC, same ratio as GPIO36
R(s, "140k 0.1%", "MOTOR_BUS", "MOTOR_POWER_SENSE", note="/15: 35 V -> 2.33 V")
R(s, "10k 0.1%", "MOTOR_POWER_SENSE", "GND")
CLAMP(s, "MOTOR_POWER_SENSE")
C(s, "100nF", "MOTOR_POWER_SENSE", "GND")
# GPIO36: pack sense, same ratio, divider top switched by a P-FET from PERIPH_EN (spec 2e92382)
PFET_SOT23(s, "P-FET 60V SOT-23 (e.g. ZXMP6A13F)", "PS_G", "PS_TOP", "PACK_PROT", role="Q_PS",
           note="Top-switched divider: a low-side switch would leak ~0.18 mA through the clamp into 3V3")
R(s, "1M", "PS_G", "PACK_PROT")
DZ(s, "BZT52C15", "PS_G", "PACK_PROT")
R(s, "1M", "PS_G", "PS_DRV")
LLFET(s, "PERIPH_EN", "PS_DRV", "GND", role="Q_PS_DRV",
     note="On from PERIPH_EN; gate pull-down is the 100k on PERIPH_EN (sheet 2)")
R(s, "140k 0.1%", "PS_TOP", "PACK_SENSE", note="/15, matched to GPIO35")
R(s, "10k 0.1%", "PACK_SENSE", "GND")
CLAMP(s, "PACK_SENSE")
C(s, "100nF", "PACK_SENSE", "GND")
# ---------------- Draft7 additions
LINK3(s, "ID", "4.7k", "GND", "GPIO13_ID", "3V3", "LNK_ID_A", "LNK_ID_B",
      note="Board-ID / mode strap on GPIO13: A = 4.7k to GND (reads low = mode A), B = 4.7k to 3V3 (reads high = mode "
           "B). Firmware to confirm it reads this alongside its board-ID / RMT-invert use of GPIO13 (FLAGGED)")

# ===================================================================== 5. IO expander + OLED isolator
s = "p5"
part(s, "U", "Interface_Expansion:TCA9534", "TCA9534PWR", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
     {"1": "GND", "2": "GND", "3": "GND", "4": "PERIPH_EN", "5": "ESTOP_SENSE", "6": "K1_SENSE",
      "7": "PF_BOARD_PRESENT_N", "9": "REMOTE_START", "10": "PR_BOARD_PRESENT_N", "11": "SW24_SENSE",
      "12": "K1_COIL_SENSE", "13": "TCA_INT", "14": "SAFE_SCL", "15": "SAFE_SDA", "8": "GND", "16": "3V3"},
     lcsc="C783615 (LCSC 10278 in stock, 2026-12-23)", role="U_EXP",
     note="TCA9534 (not -A), 0x20, ALWAYS-ON 3V3 with every sense into it. Draft7: on the SAFETY bus (mode links). "
          "P0 PERIPH_EN out, P1 stop loop (HIGH = pressed), P2 K1 contact (CHAIN_K), P3 front power board present "
          "(LOW), P4 REMOTE_START out (Draft7 18), P5 rear power board present (LOW), P6 SW_24V on, P7 K1 coil "
          "energised (LOW). VIH 2.31 V at 3.3 V (0.7 VCC), VIL 0.66 V (TI SCPS197D p.5)")
part(s, "TP", "Connector:TestPoint", "TCA_INT", "TestPoint:TestPoint_Pad_D1.5mm", {"1": "TCA_INT"},
     note="INT to a test point only (no free GPIO); open-drain, no pull-up fitted")
C(s, "100nF", "3V3", "GND")
skip(s, "R", 3)   # Draft6 R501/R502 (STM32 NRST/BOOT0 links) and R503 (P3 pull-down): removed in Draft7
R(s, "100k", "REMOTE_START", "GND", role="R_RS_PD",
  note="Draft7 (18): REMOTE_START low at power-up (P4 is an input until firmware writes it). Was TCA_P4's pull-down")
skip(s, "R", 1)   # Draft6 R505 (STM32_OK pull-down): removed
skip(s, "R", 2)   # Draft1 R506/R507 (P6/P7 pull-downs): P6/P7 now carry senses with their own dividers
skip(s, "J")      # Draft1 J501 J_EXP_SPARE: no spare expander pins left
part(s, "U", "74xGxx:74LVC2G66", "SN74LVC2G66DCUR", VSSOP8,
     {"1": "SDA", "2": "ISO_SDA", "7": "3V3_PERIPH", "5": "SCL", "6": "ISO_SCL", "3": "3V3_PERIPH",
      "4": "GND", "8": "3V3"}, role="U_OLED_SW",
     note="Kept because the TCA4307's unpowered pin state isn't confirmed here: remove if it is high-Z unpowered")
C(s, "100nF", "3V3", "GND")
part(s, "U", "RobotBoardV1:TCA4307", "TCA4307", "Package_SO:VSSOP-8_3x3mm_P0.65mm",
     {"1": "3V3_PERIPH", "2": "OLED_SCL", "3": "ISO_SCL", "4": "GND", "5": "NC", "6": "ISO_SDA",
      "7": "OLED_SDA", "8": "3V3_PERIPH"}, role="U_OLED_BUF",
     note="Hot-swap I2C buffer, powered from 3V3_PERIPH. Draft7: pinout confirmed (TI datasheet, DGK: 1 EN, 2 SCLOUT, "
          "3 SCLIN, 4 GND, 5 READY, 6 SDAIN, 7 SDAOUT, 8 VCC). High-Z below UVLO, no leakage figure: U_OLED_SW kept")
C(s, "100nF", "3V3_PERIPH", "GND")
R(s, "4.7k", "OLED_SDA", "3V3_PERIPH")
R(s, "4.7k", "OLED_SCL", "3V3_PERIPH")
CONN(s, 4, ["3V3_PERIPH", "GND", "OLED_SCL", "OLED_SDA"], PH % "1x04", role="J_OLED")
# ---------------- Draft7 (4): third expander, on the ESP32's own I2C segment (SDA/SCL), always-on 3V3
part(s, "U", "Interface_Expansion:TCA9535PWR", "TCA9535PWR", TSSOP24,
     {"1": "NC", "2": "3V3", "3": "GND", "21": "GND", "22": "SCL", "23": "SDA", "24": "3V3", "12": "GND",
      "4": "MODULE_PWR_EN", "5": "NRST_PULL", "6": "U504_P02_SPARE", "7": "TFT_RST_E", "8": "TFT_BL", "9": "PERIPH_OK",
      "10": "PF_ATL", "11": "PR_ATL",
      "13": "TRK_PWR_EN", "14": "MODEM_PWRKEY", "15": "CHARGER_PRESENT", "16": "CHG_WIRE_OK", "17": "CHG_OVR_N",
      "18": "EXP3_P15", "19": "EXP3_P16", "20": "EXP3_P17"},
     lcsc="C130204 (LCSC 13428 in stock, 2026-12-23)", role="U_EXP3",
     note="Draft11: TCA9535 (16 I/O; was a TCA9534) at 0x22 (A1 high, A0/A2 low), so four ESP32 GPIOs could go to "
          "the wheel sensors. No reset pin, no internal pull-ups (TI-TCA9535.pdf p1), so it holds its outputs "
          "through an ESP32 reset. All pins are inputs at power-up: every output has a pull-down. ESP32-owned in "
          "both modes. P00 MODULE_PWR_EN, P01 NRST_PULL, P02 spare (U504_P02_SPARE, R511 pull-down; was H7_BOOT0, renamed 2026-12-30: not wired to BOOT0), P03 TFT_RST_E, P04 TFT_BL, P05 PERIPH_OK, "
          "P06/P07 AT_LIMIT_N front/rear (in), P10 TRK_PWR_EN (out, was GPIO27), P11 MODEM_PWRKEY (out, was GPIO26), "
          "P12 CHARGER_PRESENT (in, was GPIO34), P13 CHG_WIRE_OK (in), P14 CHG_OVR_N (in; ChargerSoftware 2026-12-30: LOW = "
          "JP_CHG_OVR bridged; KEEP P14 AN INPUT, a bridged jumper shorts it to GND), P15-P17 spare. INT not used")
C(s, "100nF", "3V3", "GND")
R(s, "100k", "NRST_PULL", "GND", role="R_NRST_PD", note="Q_NRST gate pull-down: NRST released by default")
R(s, "100k", "U504_P02_SPARE", "GND", role="R_P02_PD", note="U504 P02 is a spare output; this 100k keeps it defined "
  "(low). 2026-12-30 (lead, for Firmware): net renamed from H7_BOOT0. It is NOT wired to the Nucleo's BOOT0, which is on "
  "morpho CN11-7 only and never fitted; U504 P02 and this pull-down are all that is on it")
R(s, "100k", "TFT_RST_E", "GND", note="TFT held in reset until firmware writes P3")
R(s, "10k", "3V3_PERIPH", "PERIPH_OK", role="R_PERIPH_OK",
  note="Draft9 (Firmware): PERIPH_OK on U504 P5 (was a spare's pull-down). H7Main: 10k (was 100k), because PERIPH_OK now "
       "also feeds U_MODBUF4 ch4 (J1501 pin 38). Module off, its LVC input may leak up to 10 uA (Ioff, TI SCES223U p.6, "
       "1G125 figure, used as a proxy: the quad SN74LVC125A's sheet, SCAS290T, has no Ioff row; its inputs are 5.5 V "
       "tolerant, no clamp to VCC) plus U504's 1 uA (IIH, TI SCPS201F p.7). The 10k holds up to ~80 uA of leakage: "
       "HIGH >= 3.06 V at a 3.2 V rail (100k would give 1.91 V, under VIH 2.38 V). design_calcs.py. 3.3 uA, PERIPH on "
       "only. Side effect: PERIPH_OK now reads high from ~2.4 V on 3V3_PERIPH (was ~2.6 V): a rail-present flag, not "
       "a supervisor")
R(s, "100k", "PF_ATL", "GND", role="R_ATLF_PD",
  note="Draft11: AT_LIMIT_N front, expander side: LOW (= at limit, ignored) with PERIPH off, never floating")
R(s, "100k", "PR_ATL", "GND", role="R_ATLR_PD", note="Draft11: AT_LIMIT_N rear, as R_ATLF_PD")

# ---------------- Draft9 additions
R(s, "1M", "PERIPH_OK", "GND", role="R_PERIPH_OK_PD",
  note="Draft9 (Firmware): with R_PERIPH_OK, U504 P5 reads a clean LOW with PERIPH off, HIGH (2.91 V min) with it on. "
       "3 uA from PERIPH only: 0 parked")

# ---------------- Draft11 additions: U504 is a TCA9535; its five spare pins are pulled down
for _n in ("EXP3_P13", "EXP3_P14", "EXP3_P15", "EXP3_P16", "EXP3_P17"):
    if _n == "EXP3_P13":      # H7Main: P13 now reads CHG_WIRE_OK (push-pull comparator, sheet 8): no pull-down
        skip(s, "R")
        continue
    if _n == "EXP3_P14":      # ChargerSoftware (2026-12-30): the same 100k part, now P14's pull-UP (no new part line)
        R(s, "100k", "CHG_OVR_N", "3V3", role="R_CHG_OVR_PU",
          note="ChargerSoftware (Owner, 2026-12-30): U504 P14 (CHG_OVR_N) pull-up, was this pin's 100k pull-down (same "
               "part line). HIGH = no override; LOW = JP_CHG_OVR bridged (its pad 3 to the GND pad). 0 uA unbridged; 33 uA "
               "on always-on 3V3 while bridged (~6 uA from the pack)")
        continue
    R(s, "100k", _n, "GND", note="Draft11: spare U504 pin, pulled down")

# ===================================================================== 6. watchdog
s = "p6"
skip(s, "R")   # MainBoardNucleo fix pass: R601 (R_HB_A) is now the A side of R602's 3-pad
LINK3(s, "HB", "0R", "ESP4", "HEARTBEAT_SEL", "H7_HB", "R_HB_A", "R_HB_B",
      note="Heartbeat source: A = ESP32 GPIO4, B = the H7's M4 (PD11). LNK_E4_B also lands on GPIO4: unfitted in mode A")
C(s, "10nF", "HEARTBEAT_SEL", "WDT_AC", role="C_HB_AC",
  note="AC coupling: a stuck level gives no edges. 6f: 10 nF x R603 100k = 1 ms vs the 10 ms toggle: full-height edges")
R(s, "100k", "WDT_AC", "GND")
R(s, "1k", "WDT_AC", "WDT_B", note="Limits clamp current on falling edges: <= ~2.6 mA for ~10 us (LVC IIK rating -50 mA: check)")
part(s, "U", "74xGxx:74LVC1G123", "SN74LVC1G123DCUR", VSSOP8,
     {"1": "GND", "2": "WDT_B", "3": "3V3", "5": "WDT_OK", "6": "WDT_CX", "7": "WDT_RC",
      "4": "GND", "8": "3V3"}, lcsc="C352969", role="U_WDT",
     note="Retriggerable one-shot. tw = K*Rt*Ct, K 1.0-1.1 (TI SCES586E at 10k/0.1uF). Draft4 (10): Rt <= 200k "
          "(TI's characterised range); K at Cext >= 1 uF not given by TI: measure on the first board")
C(s, "1uF C0G 25V 5%", "WDT_CX", "WDT_RC", fp="Capacitor_SMD:C_1206_3216Metric", role="C_T",
  note="Draft4 (10): 1 of 3 x 1 uF C0G (3 uF; was 1 uF with 499k). 1 uF C0G 1206 availability TO VERIFY; 1210 fallback")
R(s, "165k 1%", "3V3", "WDT_RC", role="R_T", note="Always fitted: ~0.5 s with no jumper (fail-safe). Draft4: 165k (was 499k)")
R(s, "165k 1%", "3V3", "WDT_R250", note="JP 1-2: 165k||165k = 82.5k: ~250 ms (default)")
R(s, "71.5k 1%", "3V3", "WDT_R150", note="JP 2-3: 165k||71.5k = 49.9k: ~150 ms")
CONN(s, 3, ["WDT_R250", "WDT_RC", "WDT_R150"], PH % "1x03", role="JP_WDT",
     note="1-2 = 250 ms (default fit), 2-3 = 150 ms, open = 500 ms")
C(s, "100nF", "3V3", "GND")
R(s, "100k", "WDT_OK", "GND", role="R_WDT_PD", note="Q_WDT gate pull-down")
# ---------------- Draft4 additions
C(s, "1uF C0G 25V 5%", "WDT_CX", "WDT_RC", fp="Capacitor_SMD:C_1206_3216Metric", role="C_T2", note="Draft4 (10): 2 of 3")
C(s, "1uF C0G 25V 5%", "WDT_CX", "WDT_RC", fp="Capacitor_SMD:C_1206_3216Metric", role="C_T3", note="Draft4 (10): 3 of 3")
# ---------------- Draft7 additions
R(s, "100k", "HEARTBEAT_SEL", "GND", role="R_HB_PD",
  note="Draft7 (Firmware): heartbeat net pulled down (H7 side of the links): a loose or unpowered source gives no edges")
# 5: H7 NRST one-shot stretcher. A falling edge on STR_IN (the H7's NRST, mode B link LNK_STR_B) opens the K1 coil
#    path through Q_STR (sheet 7) for 0.24-0.41 s, far longer than K1's 3 ms release time; K1's own latch then holds
#    the stop until Start.
part(s, "U", "74xGxx:74LVC1G123", "SN74LVC1G123DCUR", VSSOP8,
     {"1": "STR_IN", "2": "3V3", "3": "3V3", "5": "STR_Q", "6": "STR_CX", "7": "STR_RC",
      "4": "GND", "8": "3V3"}, lcsc="C352969 (LCSC 2774 in stock, 2026-12-23)", role="U_STR",
     note="Draft7 (5): NRST stretcher. Triggered by ~A falling (Schmitt input, high impedance) with B and ~CLR high. "
          "Draft8: tw = K x 180k x 2.2 uF X7R = 0.29-0.49 s (K at Cext >= 1 uF not given by TI: measure)")
C(s, "2.2uF X7R 10V", "STR_CX", "STR_RC", fp=C0805, role="C_STR")
R(s, "180k 1%", "3V3", "STR_RC", role="R_STR_T",
  note="Draft8 (nit 2): 180k (was 150k): 0.29-0.49 s, inside the 0.3-0.5 s aim. Rt inside TI's range (<= 200k)")
C(s, "100nF", "3V3", "GND")
skip(s, "R")   # fix pass: R611 (LNK_STRPU_A) is the A side of R613's 3-pad
part(s, "U", "74xGxx:74LVC1G14", "SN74LVC1G14DBVR", SOT23_5,
     {"1": "NC", "2": "STR_Q", "3": "GND", "4": "STR_OK", "5": "3V3"}, role="U_STR_INV",
     note="Draft7 (5): STR_OK = NOT STR_Q: Q_STR's gate")
C(s, "100nF", "3V3", "GND")
R(s, "100k", "STR_OK", "GND", role="R_STR_PD", note="Q_STR off if U_STR_INV is unpowered or open: K1 can't energise")
# ---------------- Draft8 additions
LINK3(s, "STRPU", "100k", "3V3", "STR_IN", "MOD_3V3", "LNK_STRPU_A", "LNK_STRPU_B",
      note="NRST stretcher pull-up: A = always-on 3V3 (mode A keeps the stretcher idle), B = MOD_3V3 (mode B: zero "
           "back-feed into a dead Nucleo; Nucleo power-down = one stretch, K1 drops). Both fitted would feed MOD_3V3 "
           "from 3V3: the 3-pad makes that impossible")

# ===================================================================== 7. safety chain
s = "p7"
# Draft2 (S6): GND between STOP_OUT and STOP_RET, and 24 V kept away from ESTOP_SENSE
CONN(s, 8, ["SAFETY_24V", "GND", "STOP_RET", "GND", "ESTOP_SNS_RAW", "GND", "GND", "START_SUP"], MF8,
     role="J_STOP", note="1 STOP_OUT, 2 GND, 3 STOP_RET (loop: motor-line e-stop's AUX NC -> radio-stop NC), 4 GND, "
                         "5-6 ESTOP_SENSE pair (5 = U_ES_OPTO's LED cathode), 7-8 START pair (MainBoardOptoInputs: 7 = "
                         "GND, 8 = U_ST_OPTO's LED cathode; was 7 START_SUP, 8 START_RAW). A 1-2 or 3-4 short trips "
                         "F102 (a resettable PTC; safe); so does the loop's own 24 V on pin 7, or on pin 8 with Start "
                         "pressed. 24 V from any other harness on pin 7 is a short to GND like pins 2, 4 and 6, cleared "
                         "by that source's fuse: tie pin 7 into the GND pour as solidly as 2, 4 and 6. "
                         "Shorting plug = NO EXTERNAL STOP: BENCH ONLY")
# Start -> debounce -> one-shot -> AND(WDT_OK, JP_CHG_AND) -> Q_START. ChargerSoftware (Owner, 2026-12-30): AS BUILT the
# charger doesn't reach the Start AND or K1's coil chain; the lockout is firmware's (CHARGER_PRESENT, then K1_ALLOW / the
# heartbeat). ChargerFallback (Owner via Wags, 2026-12-30): the old hardware gate stays as a documented fallback at no BOM
# cost: Q_CHG and R_CHG_PD are DNP footprints, JP_CHG_Q (bridged) shorts Q_CHG's drain-source, and JP_CHG_AND (bridged
# 1-2) ties U_AND's third input to 3V3. Fallback: cut both bridges, fit Q_CHG + R_CHG_PD, bridge JP_CHG_AND 2-3.
R(s, "330R", "3V3", "ST_LED_D", role="R_ST_LED",
  note="MainBoardOptoInputs (2026-12-31, Owner approved): U_ST_OPTO's LED series R from always-on 3V3 (was 1k to "
       "START_SUP). ~4.5 mA (3.8-5.5 mA, EST) only while Start is pressed; 0 parked")
R(s, "10k", "START_RAW", "GND", role="R_ST_PD",
  note="MainBoardOptoInputs: 10k (was 100k): the opto's hot dark current (<= ~20 uA EST) lifts START_RAW <= 0.2 V, "
       "under U_START's VIL 0.8 V. Dark (no LED current) = LOW = no Start: fails safe. REMOTE_START through R_RS 330R + "
       "D_RS gives ~2.6 V typ, >= 2.20 V worst (design_calcs.py), above VIH 2.0 V")
R(s, "10k", "START_RAW", "START_DB", note="RC debounce ~22 ms")
C(s, "2.2uF", "START_DB", "GND")
part(s, "U", "74xGxx:74LVC1G123", "SN74LVC1G123DCUR", VSSOP8,
     {"1": "GND", "2": "START_DB", "3": "3V3", "5": "START_PULSE", "6": "ST_CX", "7": "ST_RC",
      "4": "GND", "8": "3V3"}, lcsc="C352969", role="U_START",
     note="Edge-triggered one-shot ~50 ms on the press edge (K1 pulls in in ~10 ms). Rt 49.9k is inside TI's range; "
          "K at 1 uF not given by TI: measure on the first board")
C(s, "1uF X7R", "ST_CX", "ST_RC", fp=C0805)
R(s, "49.9k 1%", "3V3", "ST_RC", note="~50 ms with 1 uF (K ~ 1: TO VERIFY)")
C(s, "100nF", "3V3", "GND")
part(s, "U", "74xGxx:74LVC1G11", "SN74LVC1G11DBVR", SOT23_6,
     {"1": "START_PULSE", "3": "WDT_OK", "6": "START_CHG_SEL", "4": "START_GATE", "5": "3V3", "2": "GND"},
     role="U_AND", note="START_PULSE AND WDT_OK AND START_CHG_SEL. ChargerFallback (2026-12-30): the third input goes "
                        "to JP_CHG_AND's centre pad: as built bridged to 3V3 (software-only lockout); fallback, cut that "
                        "and bridge it to CHG_OK_BUF (U_SCHMITT B's copy of CHG_OK), as the old design")
C(s, "100nF", "3V3", "GND")
R(s, "100k", "START_GATE", "GND", role="R_START_PD", note="Gate pull-down")
LLFET(s, "START_GATE", "QST_DRV", "GND", role="Q_START_DRV", note="Level shift 3.3 V -> 24 V")
R(s, "47k", "QST_G", "QST_DRV")
R(s, "100k", "QST_G", "STOP_RET", note="Q_START off by default")
DZ(s, "BZT52C15", "QST_G", "STOP_RET")
PFET_SOT23(s, "P-FET 60V SOT-23 (e.g. ZXMP6A13F)", "QST_G", "K1_COIL_HI", "STOP_RET", role="Q_START",
           note="In parallel with K1 contact A (hold): P-FET high side + N-FET level shift")
part(s, "K", "Relay:G5V-2", "G5V-2 DC24", "Relay_THT:Relay_DPDT_Omron_G5V-2",
     {"1": "K1_COIL_HI", "16": "K1_COIL_LO", "4": "STOP_RET", "8": "K1_HOLD", "6": "NC",
      "13": "STOP_RET", "9": "CHAIN_K", "11": "NC"}, role="K1", ref="K1",
     note="Pole A (4 COM, 8 NO) = self-hold; pole B (13 COM, 9 NO) = CHAIN_K. Draft7 (Omron datasheet): coil 1152 R "
          "+-10 %, 20.8 mA; must operate 18 V, must release 1.2 V, max 28.8 V; operate 7 ms, release 3 ms max; contacts "
          "2 A at 30 VDC; pins as drawn (read from a small drawing: check at layout). Stage 2: a force-guided relay. "
          "Draft8 (B2): pole A's NO (pin 8) feeds the coil through R_K1_HOLD 330R, so the held coil sees 13-22 V, "
          "under its 28.8 V max; pull-in through Q_START still gets the full loop voltage")
D(s, "1N4148W", "K1_COIL_LO", "K1_COIL_HI", lib="Diode:1N4148W", role="D_K1_FLY")
NFET(s, LL_NFET, "WDT_OK", "K1_COIL_LO", "K1_Q2", lib="Transistor_FET:Q_NMOS_GSD", role="Q_WDT")
NFET(s, LL_NFET, "CHG_OK", "K1_Q3", "K1_Q4", lib="Transistor_FET:Q_NMOS_GSD", role="Q_CHG", dnp=True,
     note="ChargerFallback (Owner via Wags, 2026-12-30): DNP. The old hardware charger gate, kept as a footprint; "
          "JP_CHG_Q (bridged) shorts its drain-source as built. FALLBACK: cut JP_CHG_Q, fit this and R_CHG_PD. "
          "H7Main: source to K1_Q4 (Q_K1_ALLOW below it). Gate CHG_OK (3.3 V push-pull, charger detect): conducts only "
          "with the wire supervised as 'no charger'. The Q_WDT / Q_STR 60 V logic-level line, for K1 pull-in margin. "
          "Not a 30 V part (AO3400A): an open FET here sees the pack plus D702's flyback, ~30 V. K1 coil ~20 mA")
R(s, "10M", "CHG_OK", "GND", role="R_CHG_PD", dnp=True,
  note="ChargerFallback: DNP; fit with Q_CHG. Q_CHG gate pull-down, on CHG_OK, the window AND's output")
R(s, "0R", "START_GATE", "EN_PULSE", dnp=True, note="OWNER TO WEIGH: reboot on re-arm (conflicts with the watchdog)")
R(s, "100k", "EN_PULSE", "GND", dnp=True)
NFET(s, LL_NFET, "EN_PULSE", "ESP_EN", "GND", lib="Transistor_FET:Q_NMOS_GSD", dnp=True, role="Q_EN_PULSE")
R(s, "100k", "CHAIN_K", "K1_SENSE", role="R_K1S_TOP")
R(s, "22k", "K1_SENSE", "GND", role="R_K1S_BOT",
  note="Draft3 (2): 22k so a 16 V pack still reads >= 2.79 V worst case (Draft7: TCA VIH 2.31 V at 3.3 V). At 29.4 V the clamp takes "
       "~97 uA into 3V3, only while armed")
CLAMP(s, "K1_SENSE", role="D_K1S_CLAMP", note="Draft2: BAT54S, clamps below GND too (B3)")
# e-stop sense: option A (fitted) = e-stop's second contact on J_STOP 5-6;
# option B (DNP) = divider from STOP_RET when there's no second aux contact
R(s, "330R", "3V3_PERIPH", "ES_LED_D", role="R_ES_LED",
  note="MainBoardOptoInputs (2026-12-31, Owner approved): U_ES_OPTO's LED series R from 3V3_PERIPH (was R_ES_A, 10k "
       "series from ESTOP_SNS_RAW). ~4.5 mA (3.8-5.5 mA, EST) while released; 0 parked (PERIPH off)")
R(s, "10k", "ESTOP_SENSE", "3V3_PERIPH", role="R_ES_PU",
  note="MainBoardOptoInputs: 10k (was 100k) pull-up on the opto's collector: a worst-case hot dark current (~20 uA, "
       "EST) drops 0.2 V, so a press still reads >= 3.1 V against the TCA's VIH 2.31 V. Dark (no LED current) = HIGH = "
       "pressed: fails safe. Draft8: on 3V3_PERIPH, so P1 is valid only with PERIPH on; parked it reads LOW")
C(s, "100nF", "ESTOP_SENSE", "GND")
R(s, "1M", "STOP_RET", "ESTOP_SENSE", dnp=True, role="R_ES_B_TOP",
  note="Option B (no 2nd aux contact): divider from STOP_RET, HIGH = loop closed (inverted vs option A); "
       "remove U_ES_OPTO/R_ES_PU (MainBoardOptoInputs; was R_ES_A/R_ES_PU). Draws ~21 uA idle while the loop is closed")
R(s, "150k", "ESTOP_SENSE", "GND", dnp=True, role="R_ES_B_BOT")
# contactor coil: crisp ~0.5 s delay through a Schmitt stage, instant turn-off (B3, S4)
CONN(s, 4, ["CHAIN_K", "CON_LO", "AUX_SUP", "CON_AUX_RAW"], MF4, role="J_CONTACTOR",
     note="1-2 main contactor coil (0.25 A). 3-4 OPTIONAL contactor AUX contact (NO, closed = contactor closed); "
          "its parts are DNP. Draft7 (16): one LEV100 assumed, TO SIZE after N2 (160 A design point against 100 A "
          "continuous); LEV100 datasheet unread: coil current TO VERIFY")
D(s, "ES1D", "CON_LO", "CON_CL", fp=SMA, lib="Device:D", role="D_CON")
DZ(s, "SMBJ24A (TVS)", "CHAIN_K", "CON_CL", fp=SMB, role="TVS_CON", note="Diode + TVS: fast release")
R(s, "1M 1%", "K_BUF", "TMR_RC", role="R_CON_T",
  note="Draft4 (2, 4): shared precision timer (1M x 2 uF C0G, tau 2 s), read by U_CON_TMR and U_PD_TMR against K_BUF taps")
R(s, "100k", "CON_G", "GND", role="R_CON_PD", note="Q_CON gate pull-down")
C(s, "1uF C0G 25V 5%", "TMR_RC", "GND", fp=C1206, role="C_CON_T", note="Draft4: 1 of 2 x 1 uF C0G (with C_TMR2)")
NFET(s, "DMN10H220L (candidate)", "CON_G", "CON_LO", "GND", lib="Transistor_FET:DMN10H220L", role="Q_CON",
     note="Draft3 (6): 100 V 1.6 A SOT-23, with a 12 V gate from CHAIN_K (Q_CON_LS/Q_CON_HS). Draft7 (17): kept: "
          "its gate is 11.4-12.7 V from DZ_CON_G, never 3.3 V; Diodes DS36720: VGSS 16 V, 220 mOhm max at 10 V. "
          "Vds max ~ CHAIN_K + 0.7 + TVS ~ 65 V. Off at once when K_BUF falls")
CONN(s, 4, ["SAFETY_24V", "CON2_HI", "CON2_HI", "CON2_LO"], MF4, role="J_CONTACTOR2", dnp=True,
     note="OWNER'S CALL. 1-2 via an ADDED e-stop contact block or pilot relay; 3-4 coil. Not from CHAIN_K")
D(s, "ES1D", "CON2_LO", "CON2_CL", fp=SMA, lib="Device:D", dnp=True)
DZ(s, "SMBJ24A (TVS)", "CON2_HI", "CON2_CL", fp=SMB, dnp=True)
NFET(s, "DMN10H220L (candidate)", "CON_G", "CON2_LO", "GND", lib="Transistor_FET:DMN10H220L", dnp=True,
     role="Q_CON2", note="Low side follows the latch so the coil is off while parked. 12 V gate (Draft3)")
# precharge: only inside a ~1 s hardware window after CHAIN_K comes up (B2)
FUSE(s, "1A", "PACK_PROT", "PRE_IN", role="F_PRE",
     note="MainBoardOptoInputs 3 follow-up: on PACK_PROT, so it sees the pack (and the whole pack when tripped): now the "
          "60 V PTC C56705121 LUTE 1812L100/60GRW, as F_SAFETY (was the 30 V C960026; same F1812 footprint). Load: only "
          "the precharge pulse, ~1.0 A peak at 29.4 V through R_PRE 27R, tau 0.23 s (I2t ~0.12 A2s), against 1.00 A hold "
          "at 25 C, 0.58 A at 70 C: the peak passes the hot hold for ~0.13 s; a trip is unlikely (EST: the datasheet "
          "gives no trip curve, only <= 0.30 s at 8 A). A trip stops the precharge, BUS_RDY never comes and the contactor "
          "stays open: fail-safe. On a dead-short bus (1.0 A for the 2.21 s window) it may trip, which helps R_PRE. "
          "BENCH: precharge the full bus at 70 C ambient without a trip")
PFET_DPAK(s, "P-FET 60V >=5A (TBD)", "PRE_G", "PRE_SW", "PRE_IN", role="Q_PRE")
R(s, "100k", "PRE_G", "PRE_IN")
DZ(s, "BZT52C15", "PRE_G", "PRE_IN")
R(s, "47k", "PRE_G", "PRE_DRV")
LLFET(s, "PRE_WIN", "PRE_DRV", "PRE_DRV2", role="Q_PRE_DRV", note="Draft2: on only during the PRE_WIN window")
R(s, "100k", "CHAIN_K", "PRE_ON")
R(s, "47k", "PRE_ON", "GND", role="R_PRE_PD")
R(s, "27R 5W wirewound (e.g. Vishay AC05, TBD)", "PRE_TCO", "PRE_R", fp=R5W, role="R_PRE",
  note="Draft8 (lead): 27R (Draft7 33R, Draft6 47R) for 7.04 mF nominal +20 % on the two power boards: tau 0.23 s, "
       ">= 93.7 % at the 0.63 s contactor minimum, 90 % at 0.53 s. 3.2 J per normal charge. Dead-short bus: 28 W peak, "
       "62 J over the 2.21 s window (pulse rating TO VERIFY: AC05 class ~10x Pn for 5 s, est). TCO_PRE opens if hot")
D(s, "S2M", "PRE_R", "PRE_R2", fp=SMB, lib="Device:D", role="D_PRE",
  note="Draft11: SMB, the package S2M comes in (onsemi S2A-S2M p1); was SMA")
# SW_24V: CHAIN_K AND delay AND contactor-closed (comparator, or the DNP aux contact) (B1)
PFET_DPAK(s, "P-FET 60V >=30A low Rds(on) (e.g. SQD50P06-15L, TBD)", "SW_G", "SW_PRE", "PACK_PROT", role="Q_SW24")
R(s, "100k", "SW_G", "PACK_PROT")
DZ(s, "BZT52C15", "SW_G", "PACK_PROT")
R(s, "47k", "SW_G", "SW_DRV")
NFET(s, "2N7002", "SW_ON_K", "SW_DRV", "SW_DRV2", role="Q_SW_K", note="Drops SW_24V at once if CHAIN_K drops")
LLFET(s, "SW_EN", "SW_DRV2", "GND", role="Q_SW_EN", note="Draft2: from SW_EN (delay AND contactor closed)")
R(s, "100k", "CHAIN_K", "SW_ON_K")
R(s, "47k", "SW_ON_K", "GND", role="R_SWK_PD")
skip(s, "D")       # Draft1 D711 BZT52C18 (MB_Z): replaced by the comparator
skip(s, "R", 2)    # Draft1 R728/R729 (MB_OK divider)
skip(s, "D")       # Draft1 D712 V15P45 blocking diode: replaced by the LM74700 ideal diode
# MOTOR_BUS bleed while CHAIN_K is dead
part(s, "F", "Device:Polyfuse", "PTC 0.2A 60V", F1812,
     {"1": "MOTOR_BUS", "2": "DIS_PTC"}, role="PTC_DIS",
     note="MainBoardOptoInputs 5 (sized; was 0.1 A 35 V TO SIZE): C20608683 LUTE 1812L020/60GR. Datasheet "
          "(LUTE-1812L020-viaLCSC.pdf p.2, p.8): 0.20 A hold, 0.40 A trip, 60 V, 40 A max fault, <= 0.04 s at 8 A, "
          "R 0.35-5 R; 0.12 A at 70 C, 0.10 A at 85 C. Load: the bleed, 29.4 V / 470R = 63 mA, continuous with a welded "
          "contactor or Q726 open: 1.9x at 70 C, 1.6x at 85 C, so a normal or stuck bleed never trips it. Fault fuse only: "
          "R_DIS or Q_DIS shorted puts the bus across it, and it trips (0.40 A trip, fast at 8 A). 0.3 V max drop at 63 mA")
R(s, "470R 5W", "DIS_PTC", "DIS_D", fp=R5W, role="R_DIS",
  note="470R: ~1.8 W at 29.4 V into a welded contactor. Bus falls in ~3 s (depends on the drivers' capacitance; measure)")
NFET(s, "N-FET 60V >=0.5A, Rds(on) spec'd at Vgs 2.5V (TBD)", "DIS_G", "DIS_D", "GND",
     lib="Transistor_FET:Q_NMOS_GSD", role="Q_DIS",
     note="Rds(on) must be guaranteed at Vgs 2.5 V (not a 2N7002-class part)")
R(s, "1M", "3V3", "DIS_G", note="Biased on from always-on 3V3: holds a dead bus at 0 V")
NFET(s, "2N7002", "SW_ON_K", "DIS_G", "KOFF_S", role="Q_DIS_OFF",
     note="CHAIN_K live AND (Draft5 5a) K1 coil on (Q_KOFF in series) turn the bleed off")
# LEDs (nit 13: 15k 0805, ~50 mW at 29.4 V). H7Main (part-type merge): 10k 0.25 W 1206, the R_OPT line: 2.7 mA and
# 86 mW at 29.4 V, a third of its 0.25 W; the LEDs get a little brighter
R(s, "10k 0.25W", "CHAIN_K", "ARM_A", fp=R1206)
LED(s, "ARMED (green)", "ARM_A", "GND", role="LED_ARMED")
R(s, "10k 0.25W", "SAFETY_24V", "TRIP_A", fp=R1206)
LED(s, "TRIPPED (red)", "TRIP_A", "TRIP_K", role="LED_TRIPPED")
LLFET(s, "TRIP_G", "TRIP_K", "GND", role="Q_TRIP")
R(s, "100k", "3V3_PERIPH", "TRIP_G", note="DEVIATION: TRIPPED lit only while awake (idle budget)")
NFET(s, "2N7002", "SW_ON_K", "TRIP_G", "KOFF_S", role="Q_TRIP_OFF", note="K1 closed -> TRIPPED off")

# ---------------- Draft2 additions (new designators continue from Draft1's)
# B3a: CHAIN_K can't swing below ~-0.5 V when the contactor coil lets go
D(s, "Schottky 1A 60V (e.g. SS16, TBD)", "GND", "CHAIN_K", fp=SMA, role="D_CHAINK_NEG",
  note="Carries the contactor coil current (0.25 A) for the few us until Q_CON is off")
# Timing logic, all on always-on 3V3. K_BUF = squared-up CHAIN_K (3.3 V, independent of pack voltage)
part(s, "U", "74xGxx:74LVC2G17", "SN74LVC2G17DBVR", SOT23_6,
     {"1": "K1_SENSE", "6": "K_SCH", "3": "CHG_OK", "4": "CHG_OK_BUF", "2": "GND", "5": "3V3"}, role="U_SCHMITT",
     note="A: K1_SENSE -> K_SCH (K_BUF = K_SCH AND K1_ON AND ARMED_L, via U_KBUF_AND). B: Draft4 (12): CHG_OK -> "
          "CHG_OK_BUF, a clean copy for U_AND. ChargerFallback (2026-12-30): CHG_OK_BUF goes to JP_CHG_AND pad 3 only, "
          "unused as built (the jumper is bridged 1-2 to 3V3); bridge 2-3 for the hardware fallback")
C(s, "100nF", "3V3", "GND")
part(s, "U", "74xGxx:74LVC1G17", "SN74LVC1G17DBVR", SOT23_5,
     {"1": "NC", "2": "SW_RC", "3": "GND", "4": "SW_DLY", "5": "3V3"}, role="U_SW_SCHMITT",
     note="SW_24V delay RC -> SW_DLY")
C(s, "100nF", "3V3", "GND")
part(s, "U", "74xGxx:74LVC2G08", "SN74LVC2G08DCUR", VSSOP8,
     {"1": "K_BUF", "2": "CON_DLY", "7": "CON_PRE", "5": "SW_DLY", "6": "MB_SEL", "3": "SW_EN",
      "4": "GND", "8": "3V3"}, role="U_LOGIC",
     note="A: CON_PRE = K_BUF AND CON_DLY (Draft9: then AND bus-ready, U_CON_AND). B: SW_EN = SW_DLY AND contactor-closed")
C(s, "100nF", "3V3", "GND")
R(s, "100R", "CON_EN", "CON_LSG", role="R_CON_EN", note="Draft3: into the Q_CON level shift (was Q_CON's gate)")
D(s, LOWLEAK, "TMR_RC", "CON_RST", fp=SOD323, lib="Device:D", role="D_CON_RST",
  note="Low-leakage Si. Resets the shared timer through R_CON_RST when K_BUF falls")
# B2: precharge window. Draft4 (10, 11, 12): a C0G ratio timer with its own comparator replaces the '123 (TI
#     characterises Rext only to 200k and gives no K for Cext >= 1 uF). Independent of the shared timer (TMR_RC).
part(s, "U", "Comparator:TLV7031DBV", "TLV7031DBVR", SOT23_5,
     {"5": "PW_VCC", "2": "GND", "3": "PW_RC", "4": "PW_TAP", "1": "PW_END"}, role="U_PRE_WIN",
     note="PW_END rises when PW_RC passes 0.623 x K_BUF: PRE_WIN 1.72/1.95/2.21 s (Draft5). Powered from K_BUF, so PW_END "
          "is 0 whenever CHAIN_K is dead. Push-pull, internal hysteresis (value TO VERIFY)")
C(s, "1uF C0G 25V 5%", "PW_RC", "GND", fp=C1206, role="C_PW_T1", note="Draft4: 1 of 2 x 1 uF C0G")
R(s, "1M 1%", "K_BUF", "PW_RC", role="R_PW_T", note="Draft4: 1M x 2 uF C0G (tau 2 s) from K_BUF")
C(s, "100nF", "PW_VCC", "GND", note="Draft4: U_PRE_WIN supply decoupling (fed from K_BUF through R_PW_VCC)")
R(s, "10M", "PRE_WIN", "GND", role="R_PW_PD", note="Draft4: 10M (was 100k): PRE_WIN is now pulled up by R_PW_PU")
NFET(s, "2N7002", "PRE_ON", "PRE_DRV2", "GND", role="Q_PRE_K", note="Hardware AND with CHAIN_K (gate ~7-9 V)")
D(s, "S2M", "PRE_R2", "MOTOR_BUS", fp=SMB, lib="Device:D", role="D_PRE2",
  note="Draft2: 2nd series diode: precharge alone can't bring the bus within ~1 V of the pack (comparator margin)")
# B1/6e: SW delay starts when the precharge window ends (~1.1 s RC), so SW_24V comes on >= ~1.3 s (typ ~2.2 s) after CHAIN_K
R(s, "100k", "PRE_DONE", "SW_RC", role="R_SW_T",
  note="Charges from PRE_DONE (set only when PRE_WIN has run, ended, and PD_OK was high). Draft4: 100k x 1 uF: "
       "0.04/0.07/0.11 s; CHAIN_K -> SW_24V 1.71/1.97/2.15 s")
C(s, "1uF X7R 25V", "SW_RC", "GND", fp=C0805, role="C_SW_T", note="Draft4: 1 uF (was 4.7 uF): PRE_WIN is now longer")
D(s, LOWLEAK, "SW_RC", "SW_RST", fp=SOD323, lib="Device:D", role="D_SW_RST",
  note="Draft3 (4): low-leakage Si (was BAT54). Dumps the delay through R_SW_RST when PRE_DONE clears (CHAIN_K drop)")
LLFET(s, "PRE_WIN", "SW_RC", "GND", role="Q_SW_HOLD", note="Holds the SW delay at exactly zero while precharge runs")
R(s, "100k", "SW_EN", "GND", note="Gate pull-down")
# B1: contactor-closed comparator: MOTOR_BUS within ~0.5-0.7 V of CHAIN_K (= PACK_PROT less ~50 mV)
part(s, "U", "Comparator:TLV7031DBV", "TLV7031DBVR", SOT23_5,
     {"5": "3V3", "2": "GND", "3": "MB_DIV", "4": "CK_DIV", "1": "CMP_ON"}, role="U_CMP",
     note="Nano-power push-pull comparator (KiCad lib: 315 nA Iq; datasheet TO VERIFY) on always-on 3V3. "
          "Draft3 (1): the ON test only: CMP_ON high when MOTOR_BUS > CHAIN_K - ~0.51 V (25 V). "
          "U_CMP_HOLD (60 %) keeps MB_SEL high once SW_EN is high")
C(s, "100nF", "3V3", "GND")
R(s, "1M 0.1%", "MOTOR_BUS", "MB_DIV", role="R_MB_TOP")
R(s, "64.9k 0.1%", "MB_DIV", "GND", role="R_MB_BOT", note="Draft3 (1): ~1.5 V operating point (was ~2.1 V)")
R(s, "24.3k 0.1%", "CK_DIV", "CK_DIV60", role="R_CK_MID",
  note="Draft3 (1): was R_CMP_HYS (1.65M hysteresis). Now the middle of the CHAIN_K divider: CK_DIV60 = 60.5 % tap")
C(s, "10nF", "MB_DIV", "GND")
R(s, "1M 0.1%", "CHAIN_K", "CK_DIV", role="R_CK_TOP")
R(s, "39.2k 0.1%", "CK_DIV60", "GND", role="R_CK_BOT", note="Draft3 (1): with R_CK_MID, CK_DIV ~1.5 V at 25 V")
C(s, "10nF", "CK_DIV", "GND")
R(s, "0R", "MB_CMP", "MB_SEL", role="R_SEL_CMP", note="Fitted: the comparators decide 'contactor closed'")
R(s, "0R", "CON_AUX", "MB_SEL", dnp=True, role="R_SEL_AUX", note="Option: contactor AUX contact decides instead")
R(s, "10M", "MB_SEL", "GND", role="R_SEL_PD",
  note="Draft3: 10M (was 100k): the comparator's parked state is arbitrary (both inputs at 0 V), so <= 0.33 uA here")
# Optional contactor AUX contact input (all DNP)
R(s, "22k", "CHAIN_K", "AUX_SUP", dnp=True, note="Wetting supply ~1 mA from CHAIN_K: 24 V on the cable is harmless")
R(s, "100k", "CON_AUX_RAW", "CON_AUX", dnp=True)
R(s, "15k", "CON_AUX", "GND", dnp=True)
CLAMP(s, "CON_AUX", dnp=True)
# S7: ideal diode instead of the 15 A Schottky (powered from the SW_24V side: zero current while parked)
part(s, "U", "Power_Management:LM74700", "LM74700-Q1 (DBV)", SOT23_6,
     {"6": "SW_PRE", "4": "SW_24V", "5": "IDL_G", "1": "IDL_CAP", "3": "SW_PRE", "2": "GND"}, role="U_IDEAL",
     note="Ideal-diode controller, anode = SW_PRE. EN tied to ANODE: unpowered while Q_SW24 is off. Draft7 (17): no "
          "CATHODE-to-GND minimum exists, only CATHODE-ANODE -5..75 V: Q_IDEAL's body diode keeps it >= -0.7 V. "
          "V(ANODE) >= 4 V to operate (SW_PRE >= 16 V). External FET VGS rating must be >= 15 V (HYG025N06: TO VERIFY)")
C(s, "220nF 25V X7R", "IDL_CAP", "SW_PRE", fp=C0805, role="C_IDL_VCAP",
  note="VCAP charge-pump cap, VCAP to ANODE (TI LM74700-Q1; 0.1 uF min). Draft8 (nit 5): 220 nF for DC-bias margin")
part(s, "Q", "Transistor_FET:Q_NMOS_SSSGD_AvalancheRated", "HYG025N06LS1C2", "Package_TO_SOT_SMD:TDSON-8-1",
     {"1": "SW_PRE", "2": "SW_PRE", "3": "SW_PRE", "4": "IDL_G", "5": "SW_24V"}, lcsc="C2827231", role="Q_IDEAL",
     note="Source = SW_PRE (anode side), drain = SW_24V. 60 V 2.1 mOhm: ~0.3 W at 12 A")
# S1/S2 helpers on this sheet: ESTOP_SENSE clamp (S6)
# MainBoardOptoInputs (2026-12-31): D720 (DZ_ES, the BZT52C5V1 clamp on ESTOP_SENSE) removed. ESTOP_SENSE is now the
# opto's collector on a 10k pull-up to 3V3_PERIPH, so cable voltage can't reach it. Its designator is burned.
skip(s, "D")
# S3 (8809f35): K1 coil sense ACROSS the coil, opto to P7 (LOW = coil energised)
R(s, "10k 1%", "K1_COIL_HI", "OPT_A", fp=R1206, role="R_OPT",
  note="10k: feeds U_K1_COIL's and (Draft5) U_K1_ON's LEDs in series across the coil. Draft8 (B2): held through "
       "R_K1_HOLD, a 16 V pack gives >= 0.93 mA -> >= 93 uA at a 10 % worst CTR vs 30 uA needed (3.1x). 80 mW max (1206)")
part(s, "U", "Isolator:LTV-817S", "LTV-817S", "Package_DIP:SMDIP-4_W9.53mm", {"1": "OPT_A", "2": "OPT_B",
     "3": "GND", "4": "K1_COIL_SENSE"}, role="U_K1_COIL",
     note="LED across K1's coil (reverse only -0.7 V from the flyback diode; if the flyback ever gets a zener/TVS, add a "
          "diode across the LED). Pins 1 A, 2 K, 3 E, 4 C (standard 817: VERIFY)")
R(s, "100k", "3V3", "K1_COIL_SENSE", note="Pull-up on ALWAYS-ON 3V3 (6a): 33 uA only while K1 is energised")
C(s, "10nF", "K1_COIL_SENSE", "GND")

# ---------------- Draft3 additions (new designators continue from Draft2's)
# 4: reset paths for the two timing RCs, current-limited (a 4.7 uF dump straight into an LVC output is ~60 mA)
R(s, "1k", "CON_RST", "K_BUF", role="R_CON_RST",
  note="Draft6 (2): 1k (was 100R): backup reset only (Q_TMR_RST does it); limits D_CON_RST's dump to ~2.6 mA")
R(s, "100R", "SW_RST", "PRE_DONE", role="R_SW_RST", note="Limits D_SW_RST's dump to ~27 mA; reset in ~2 ms")
# 4: PRE_DONE latch: the SW delay can only start after PRE_WIN has really run and ended.
#    If U_PRE_WIN never fires (or sticks high), PRE_DONE never sets and SW_24V never comes on.
part(s, "U", "74xGxx:74LVC1G175", "SN74LVC1G175DBVR", SOT23_6,
     {"1": "PW_END", "3": "PD_OK", "6": "K_BUF", "4": "PRE_DONE", "2": "GND", "5": "3V3"}, role="U_PRE_DONE",
     note="D flip-flop: clocked by PW_END rising (end of PRE_WIN; a clean comparator edge), D = PD_OK (Draft4 2), "
          "CLR = K_BUF: cleared at once on every CHAIN_K drop. Pins from KiCad's symbol; TI table TO VERIFY")
C(s, "100nF", "3V3", "GND")
LLFET(s, "PW_END", "PRE_WIN", "GND", role="Q_PW_INV",
      note="Draft4: PRE_WIN = K_BUF AND NOT PW_END (pull-up from K_BUF). Drives FET gates only")
R(s, "100k", "K_BUF", "PRE_WIN", role="R_PW_PU", note="Draft4: from K_BUF (was 3V3 -> PRE_WIN_N). 33 uA only after the window")
# 5: thermal cutoff on the precharge resistor (U_PRE_WIN stuck high, or Q_PRE shorted)
part(s, "F", "Device:Fuse", "Thermal cutoff, Tf ~130 C, >= 1 A at 50 VDC (TBD)",
     "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal", {"1": "PRE_SW", "2": "PRE_TCO"}, role="TCO_PRE",
     note="Draft3 (5): axial TCO bonded to R_PRE's body. Opens if R_PRE stays hot (stuck window, shorted Q_PRE, "
          "repeated Starts into a dead bus). Non-resettable; DC rating TO VERIFY")
C(s, "1uF C0G 25V 5%", "PW_RC", "GND", fp=C1206, role="C_PW_T2", note="Draft4: 2nd of 2 x 1 uF C0G")
skip(s, "C")  # Draft3's C_PW_T3, removed in Draft4
# 6: 12 V gate for Q_CON from CHAIN_K (GATE_12V can't be used: it exists only after SW_24V, which needs the contactor)
LLFET(s, "CON_LSG", "CON_PGD", "GND", role="Q_CON_LS", note="Level shift 3.3 V -> CHAIN_K")
R(s, "47k", "CON_PG", "CON_PGD")
R(s, "100k", "CHAIN_K", "CON_PG", note="Q_CON_HS off by default")
DZ(s, "BZT52C15", "CON_PG", "CHAIN_K", note="Q_CON_HS Vgs clamp")
PFET_SOT23(s, "P-FET 60V SOT-23 (e.g. ZXMP6A13F)", "CON_PG", "CON_GH", "CHAIN_K",
     role="Q_CON_HS", note="Draft4 (5): -60 V P-FET (was BSS84 -50 V): CHAIN_K can reach ~53 V at the SMCJ33A clamp. "
                           "Same part as Q_START")
R(s, "10k", "CON_GH", "CON_G", note="~1.7 mA into DZ_CON_G at 29.4 V, 0.4 mA at 16 V")
DZ(s, "BZT52C12", "GND", "CON_G", role="DZ_CON_G", note="Q_CON gate = 12 V")
# 1: hold test at 60 % of CHAIN_K, used only once SW_EN is high:
#    MB_CMP = CMP_ON OR (CMP_HOLD AND SW_EN). A stuck-high CMP_HOLD only loses the turn-off; it can't start SW_24V.
part(s, "U", "Comparator:TLV7031DBV", "TLV7031DBVR", SOT23_5,
     {"5": "3V3", "2": "GND", "3": "MB_DIV", "4": "CK_DIV60", "1": "CMP_HOLD"}, role="U_CMP_HOLD",
     note="Draft3 (1): CMP_HOLD high while MOTOR_BUS > 60.5 % of CHAIN_K (15.1 V at 25 V)")
C(s, "100nF", "3V3", "GND")
part(s, "U", "74xGxx:74LVC1G0832", "SN74LVC1G0832DBVR", SOT23_6,
     {"1": "CMP_HOLD", "3": "SW_EN", "6": "CMP_ON", "4": "MB_CMP", "5": "3V3", "2": "GND"}, role="U_CMP_LOGIC",
     note="Draft3 (1): MB_CMP = (CMP_HOLD AND SW_EN) OR CMP_ON. Pins 1/3 = AND inputs, 6 = OR input (from the KiCad "
          "symbol's graphics; check TI's table)")
C(s, "100nF", "3V3", "GND")
# 8: SW_24V negative clamp (brake coils / wiring inductance pull SW_24V below GND when Q_SW24 opens)
D(s, "ES2D (2A 200V fast Si)", "GND", "SW_24V", fp=SMB, lib="Device:D", role="D_SW24_NEG",
  note="Draft4 (7): silicon fast diode (was SS36 Schottky: mA-class hot leakage at 29 V). Holds SW_24V (LM74700 "
       "CATHODE) above ~-1 V while the brake coils' current and wiring inductance pull it below GND")

# ---------------- Draft4 additions
# 6: CON_LSG pull-down: an open R_CON_EN must not let Q_CON_LS float on
R(s, "100k", "CON_LSG", "GND", role="R_CON_LS_PD", note="Draft4 (6): Q_CON_LS off if R_CON_EN opens")
# 2, 4: precision timer on TMR_RC (R_CON_T 1M x 2 uF C0G from K_BUF), thresholds as fixed fractions of K_BUF
C(s, "1uF C0G 25V 5%", "TMR_RC", "GND", fp=C1206, role="C_TMR2", note="Draft4: 2nd of 2 x 1 uF C0G")
R(s, "2.00M 0.1%", "K_BUF", "TMR_HI", role="R_TMR_A",
  lcsc="C4241878 (Vishay MCT0603MD2004BP500, 25 ppm; 6,350 in stock, 2026-12-23)",
  note="Draft4: K_BUF tap divider (1 uA only while armed). Draft12b: 2.00M (was 1.96M, not stocked at 0.1 %)")
R(s, "825k 0.1%", "TMR_HI", "TMR_LO", role="R_TMR_B", note="TMR_HI = 0.504 x K_BUF (Draft12b: PD_OK 1.24/1.40/1.59 s)")
R(s, "1.21M 0.1%", "TMR_LO", "GND", fp=R0805, role="R_TMR_C",
  lcsc="C2441253 (Viking ARG05BTC1214N, 25 ppm; 4,580 in stock, 2026-12-23)",
  note="TMR_LO = 0.300 x K_BUF. Draft12b: 1.21M 0805 (was 1.18M, not stocked at 0.1 %)")
part(s, "U", "Comparator:TLV7031DBV", "TLV7031DBVR", SOT23_5,
     {"5": "3V3", "2": "GND", "3": "TMR_RC", "4": "TMR_LO", "1": "CON_DLY"}, role="U_CON_TMR",
     note="Draft4 (4): contactor delay 0.63 / 0.71 / 0.76 s (ratio threshold, C0G: no Schmitt spread). "
          "Replaces U_SCHMITT B")
C(s, "100nF", "3V3", "GND")
part(s, "U", "Comparator:TLV7031DBV", "TLV7031DBVR", SOT23_5,
     {"5": "3V3", "2": "GND", "3": "TMR_RC", "4": "TMR_HI", "1": "PD_OK"}, role="U_PD_TMR",
     note="Draft4 (2): PD_OK high only >= 1.25 s after CHAIN_K (worst case, hot leakage). U_PRE_DONE samples it at "
          "PRE_WIN's end, so a short PRE_WIN latches 0 and SW_24V stays off")
C(s, "100nF", "3V3", "GND")
# 10, 11: PRE_WIN timer parts
R(s, "10k", "K_BUF", "PW_VCC", role="R_PW_VCC",
  note="U_PRE_WIN supply from K_BUF. Draft5 (1): 10k (was 100R): tau 1 ms, so U706 comes up after PD_OK has settled "
       "low; input-clamp current on a trip <= 0.33 mA; ~6 mV drop at 0.6 uA Iq (Iq max TO VERIFY)")
R(s, "1.00M 0.1%", "K_BUF", "PW_TAP", role="R_PW_TAP_A", note="PW_TAP = 0.623 x K_BUF")
R(s, "1.5M 0.1%", "PW_TAP", "PW_TAP_M", fp=R0805, role="R_PW_TAP_B",
  lcsc="C865285 (YAGEO RT0805BRD071M5L, 25 ppm; 13,580 in stock, 2026-12-23)",
  note="Draft5: 1.65M (was 1.58M). Draft12b: 1.65M made as this 1.5M + R_PW_TAP_B2 150k in series (no 1.65M stocked at 0.1 %)")
D(s, LOWLEAK, "PW_RC", "PW_RST", fp=SOD323, lib="Device:D", role="D_PW_RST",
  note="Resets the PRE_WIN timer through R_PW_RST when K_BUF falls")
R(s, "1k", "PW_RST", "K_BUF", role="R_PW_RST",
  note="Draft6 (2): 1k (was 100R): backup reset only (Q_PW_RST does it); limits D_PW_RST's dump to ~2.6 mA")

# ---------------- Draft5 additions
# 2: tap filters, so a 3V3 dip (K_BUF dips with it) can't make a timer cross early or chatter
C(s, "10nF C0G", "TMR_HI", "GND", fp=C0805, role="C_TMR_HI", note="Draft5 (2): tap filter (with C_TMR_LO, tau ~6-8 ms)")
C(s, "1nF C0G", "TMR_LO", "GND", fp=C0805, role="C_TMR_LO",
  note="Draft5 (2) tap filter; Draft6 (3): 1 nF (was 10 nF), so the CON_EN pulse at arming is ~0.1 ms")
C(s, "10nF C0G", "PW_TAP", "GND", fp=C0805, role="C_PW_TAP", note="Draft5 (2): tap filter (tau ~6 ms)")
# 3: K1_SENSE filter: contact bounce < ~0.15 ms can't clear PRE_DONE
C(s, "10nF", "K1_SENSE", "GND", role="C_K1S", note="Draft5 (3): with 100k/22k (18k Thevenin): tau 0.18 ms")
# 2 (builder): reset FETs hold both timers at exactly 0 V whenever K_BUF is low. Without them the reset diodes
#   leave ~0.4 V, and with the tap filters the taps would then lag the timers for 1-12 ms at a fast re-arm
#   (PD_OK and CON_DLY falsely high: the N1 race again). See README "Draft5 vs Draft4".
LLFET(s, "K_BUF", "KB_N", "KB_S", role="Q_KB_INV",
      note="Draft5: KB_N = NOT K_BUF. Job 0d (CheckJob0b MUST B1, option c): its source goes to GND through Q_KB_ARM, "
           "so KB_N = NOT (K_BUF AND K1_ON). Draws nothing while parked")
R(s, "100k", "3V3", "KB_N", role="R_KB_PU", note="Draft5: 33 uA only while armed (Q_KB_INV on)")
LLFET(s, "KB_N", "TMR_RC", "GND", role="Q_TMR_RST", note="Draft5: holds the shared timer at 0 V while K_BUF is low")
LLFET(s, "KB_N", "PW_RC", "GND", role="Q_PW_RST", note="Draft5: holds the PRE_WIN timer at 0 V while K_BUF is low")
# 5: K_BUF also needs K1's coil energised (pole-B weld)
part(s, "U", "Isolator:LTV-817S", "LTV-817S", "Package_DIP:SMDIP-4_W9.53mm", {"1": "OPT_B", "2": "K1_COIL_LO",
     "3": "GND", "4": "K1_ON_N"}, role="U_K1_ON",
     note="Draft5 (5): 2nd coil-sense opto, LED in series with U_K1_COIL's (R_OPT): >= 0.93 mA held at a 16 V pack (Draft8). "
          "Dark while parked. Pins 1 A, 2 K, 3 E, 4 C (VERIFY)")
R(s, "100k", "3V3", "K1_ON_N", role="R_K1ON_PU", note="Draft5 (5): 33 uA only while K1 is energised")
C(s, "1nF", "K1_ON_N", "GND", role="C_K1ON", note="Draft5 (5): noise filter, tau 0.1 ms")
part(s, "U", "74xGxx:74LVC1G14", "SN74LVC1G14DBVR", SOT23_5,
     {"1": "NC", "2": "K1_ON_N", "3": "GND", "4": "K1_ON", "5": "3V3"}, role="U_K1ON_INV",
     note="Draft5 (5): Schmitt inverter: K1_ON high = K1 coil energised")
C(s, "100nF", "3V3", "GND")
part(s, "U", "74xGxx:74LVC1G11", "SN74LVC1G11DBVR", SOT23_6,
     {"1": "K_SCH", "3": "K1_ON", "6": "ARMED_L", "4": "K_BUF", "2": "GND", "5": "3V3"}, role="U_KBUF_AND",
     note="K_BUF = CHAIN_K live AND K1 coil energised (Draft5 5) AND armed by a Start press (Draft6 1, ARMED_L). "
          "Draft6: 3-input AND (was 1G08)")
C(s, "100nF", "3V3", "GND")
# 5a: the bleed (and the TRIPPED LED) also follow K1's coil, not only CHAIN_K: with pole B welded and the coil off,
#     K_BUF is low, so Q_KOFF opens the source of Q_DIS_OFF/Q_TRIP_OFF: bleed on, TRIPPED lit (if awake)
LLFET(s, "K_BUF", "KOFF_S", "GND", role="Q_KOFF",
      note="Draft5 (5a): in series with Q_DIS_OFF and Q_TRIP_OFF. Open = bleed on (fail-safe); shorted = Draft4 behaviour")
# ---------------- Draft6 additions
# 1 (W1): Start-set latch. The G5V-2 isn't force-guided: a pole-B weld usually holds pole A closed too, so the coil
#   re-energises (e-stop released, watchdog recovered, charger unplugged) with no Start. ARMED_L is set only while
#   START_GATE is high and cleared whenever K1_ON is low (and so at power-up).
part(s, "U", "74xGxx:74LVC1G14", "SN74LVC1G14DBVR", SOT23_5,
     {"1": "NC", "2": "START_GATE", "3": "GND", "4": "START_GATE_N", "5": "3V3"}, role="U_START_INV",
     note="Draft6 (1): START_GATE_N = NOT START_GATE, for U_ARM's ~PRE")
C(s, "100nF", "3V3", "GND")
part(s, "U", "74xGxx:74AUP1G74", "SN74AUP1G74DCUR", VSSOP8,
     {"1": "GND", "2": "GND", "3": "NC", "4": "GND", "5": "ARMED_L", "6": "K1_ON", "7": "START_GATE_N", "8": "3V3"},
     role="U_ARM",
     note="Draft6 (1): D-FF used as an S-R latch: ~PRE = START_GATE_N sets ARMED_L, ~CLR = K1_ON clears it. Draft7: "
          "TI SN74AUP1G74 datasheet: ~CLR overrides ~PRE, so Q stays L until K1_ON rises (<= ~7 ms), then sets "
          "because ~PRE is still held for the ~50 ms pulse. Inputs max 3.6 V: both are 3.3 V logic. CLK, D low")
C(s, "100nF", "3V3", "GND")
# ---------------- Draft7 additions
# 5: Q_STR, in series in K1's coil path (between Q_WDT and Q_CHG, which is DNP and bridged by JP_CHG_Q as built). The NRST
#    stretcher opens it for 0.24-0.41 s.
#    BUILDER CHANGE: a series FET instead of pulling WDT_OK low (U_WDT's push-pull output would be fought, and a
#    gate in WDT_OK's path would add a part whose stuck-high failure defeats the watchdog).
LLFET(s, "STR_OK", "K1_Q2", "K1_Q3", role="Q_STR",
      note="Draft7 (5): opens the coil path while the NRST stretch runs (mode B). Gate pull-down R_STR_PD: an "
           "unpowered or open driver means K1 can't energise (fail-safe). ~20 mA coil current")
# 18: REMOTE_START (TCA9534 P4) into START_RAW, so it uses the button's debounce, edge-only one-shot and U_AND.
#     A stuck-high line holds START_RAW high like a stuck button: the one-shot fires once only.
R(s, "330R", "REMOTE_START", "RS_D", role="R_RS",
  note="MainBoardOptoInputs check (Should fix 1): 330R (was 1k), so REMOTE_START into R_ST_PD 10k is >= 2.20 V worst "
       "(BAS416 VF 0.9 V max at 1 mA, Nexperia p.3) against U_START's VIH 2.0 V. START_RAW no longer reaches a cable "
       "(it sits behind U_ST_OPTO); a START_RAW short to GND draws ~9.7 mA from P4")
D(s, LOWLEAK, "RS_D", "START_RAW", fp=SOD323, lib="Device:D", role="D_RS",
  note="Draft7 (18): OR into START_RAW. MainBoardOptoInputs: with R_RS 330R and R_ST_PD 10k, P4 high gives ~2.6 V "
       "typ, >= 2.20 V worst; U_START's B threshold is crossed <= ~61 ms after P4 rises (Firmware holds >= 100 ms; "
       "design_calcs.py opto_inputs(), enforced by check_netlist). START_RAW no longer reaches the cable (U_ST_OPTO)")
# 9: the bus bleed waits out the brake-then-coast hold (DRV_HELD, sheet 17)
LLFET(s, "DRV_HELD", "DIS_G", "GND", role="Q_DIS_HOLD",
      note="Draft7 (9): holds the bleed off while DRV_HELD is high (~1 s after a trip). PERIPH off -> DRV_HELD low "
           "-> bleed as Draft6. Shorted: no bleed (firmware sees the bus stay up on GPIO35)")
# 17: LM74700 pin caps (TI LM74700-Q1: ANODE >= 22 nF, CATHODE >= 0.1 uF)
C(s, "220nF 100V X7R", "SW_PRE", "GND", fp=C1206, role="C_IDL_A",
  note="Draft8 (nit 5): LM74700 ANODE cap (>= 22 nF), 220 nF for DC-bias margin at 29 V")
C(s, "220nF 100V X7R", "SW_24V", "GND", fp=C1206, role="C_IDL_K",
  note="Draft8 (nit 5): LM74700 CATHODE cap: 220 nF so it stays >= 0.1 uF under 29 V DC bias")

# ---------------- Draft8 additions (B2)
R(s, "330R 1% 0.5W", "K1_HOLD", "K1_COIL_HI", fp=R2010, role="R_K1_HOLD",
  note="Draft8 (B2): hold resistor, self-hold branch only. 0.17 W max at 29.4 V. Held coil 21.6 V max (29.4 V pack, "
       "cold coil -10 %), 12.2 V min (16 V pack). BENCH: K1 holds at the lowest pack voltage, hot")
# ---------------- Draft9 additions (LEAD CHANGE, D8-S4): bus-ready gate on the contactor
# CON_EN = CON_PRE AND (BUS_RDY OR CON_EN): the contactor may CLOSE only once MOTOR_BUS >= ~85 % of CHAIN_K
# (= PACK_PROT less ~50 mV), and once closed it stays closed for the rest of the arm (no opening under load on a
# sag; the 60.5 % hold test still drops SW_24V). Comparator powered from K_BUF (zero parked), like U_PRE_WIN.
part(s, "U", "Comparator:TLV7031DBV", "TLV7031DBVR", SOT23_5,
     {"5": "RDY_VCC", "2": "GND", "3": "RDY_MB", "4": "RDY_CK", "1": "BUS_RDY"}, role="U_BUS_RDY",
     lcsc="C2869832", note="Draft9 (LEAD CHANGE): BUS_RDY high when MOTOR_BUS > ~85.4 % of CHAIN_K (rising; ~81-82 % "
          "falling at 24 V). Powered from K_BUF through R_RDY_VCC: 0 parked. Inputs rated to 7 V unpowered (TI)")
R(s, "10k", "K_BUF", "RDY_VCC", role="R_RDY_VCC", note="Draft9: as R_PW_VCC: tau 1 ms, < 10 mV drop at 0.9 uA")
C(s, "100nF", "RDY_VCC", "GND", role="C_RDY_VCC")
R(s, "1M 0.1%", "MOTOR_BUS_IN", "RDY_MB", role="R_RDY_MB_TOP",
  note="MainBoardOptoInputs 5: taps MOTOR_BUS_IN (J102 side of F_MBUS), not the board-side MOTOR_BUS that precharge "
       "feeds, so with F103 blown precharge can't raise BUS_RDY and the contactor can't close onto an uncharged bus "
       "(MainBoardOptoInputs 7b wording). Shift vs the old tap: "
       "~85 mA x <= 0.12 R of F103 at the threshold, ~10 mV, ~1 ms later")
R(s, "64.9k 0.1%", "RDY_MB", "GND", role="R_RDY_MB_BOT", note="Draft9: MOTOR_BUS x 0.0609 (as R_MB_TOP/BOT)")
C(s, "10nF", "RDY_MB", "GND")
R(s, "1M 0.1%", "CHAIN_K", "RDY_CK", role="R_RDY_CK_TOP")
R(s, "54.2k 0.1%", "RDY_CK", "GND", fp=R0402, lcsc="C852840 (YAGEO RT0402BRD0754K2L, 25 ppm; 2,599 in stock, 2026-12-23. "
  "Draft12: 0402, as no 0603 0.1 % is stocked and 53.6k 0.1 % 0603 isn't either; a static divider)", role="R_RDY_CK_BOT",
  note="Draft9: CHAIN_K x 0.0514: with R_RDY_HYS the rising threshold is 85.4 % of CHAIN_K")
C(s, "10nF", "RDY_CK", "GND")
R(s, "4.7M", "BUS_RDY", "RDY_MB", role="R_RDY_HYS", note="Draft9: hysteresis, ~0.68 V at the bus")
R(s, "1M", "BUS_RDY", "GND", role="R_RDY_PD", note="Draft9: BUS_RDY low while U_BUS_RDY is unpowered")
part(s, "U", "74xGxx:74LVC1G32", "SN74LVC1G32DBVR", SOT23_5,
     {"1": "BUS_RDY", "2": "CON_EN", "3": "GND", "4": "RDY_OR", "5": "3V3"}, role="U_CON_OR",
     lcsc="C10096", note="Draft9: RDY_OR = BUS_RDY OR CON_EN (holds the contactor once closed)")
C(s, "100nF", "3V3", "GND")
part(s, "U", "74xGxx:74LVC1G11", "SN74LVC1G11DBVR", SOT23_6,
     {"1": "CON_PRE", "3": "RDY_OR", "6": "K1_ON", "2": "GND", "4": "CON_EN", "5": "3V3"}, role="U_CON_AND",
     lcsc="C22046 (LCSC 31965 in stock, 2026-12-23)",
     note="Draft9: CON_EN = CON_PRE AND RDY_OR. CON_PRE low (K_BUF or CON_DLY low) clears it. Draft11: a 1G11 (was "
          "1G08), third input on 3V3. Job 0d (CheckJob0b B.4, option a with c): the third input is K1_ON, so coil-off "
          "clears CON_EN directly as well, even with K_BUF stuck high")
C(s, "100nF", "3V3", "GND")

# ===================================================================== 8. charge inhibit
s = "p8"
CONN(s, 2, ["CHG_INH_RAW", "GND"], MF2, role="J_CHG_INH",
     note="XLR pin 3 and pack negative only. PINOUT TO BE METERED (pin 2 vs 3 disputed)")
R(s, "10k", "CHG_INH_RAW", "CHG_INH_N", note="Draft2: 10k (was 1k) so 29 V on the pin is limited to ~2.4 mA into DZ_CHG")
R(s, "68k", "3V3", "CHG_INH_N",
  note="Draft3 (3): 68k (was 100k). H7Main: with the 68k end-of-line resistor at the XLR socket it now draws ~23 uA "
       "while unplugged (the idle budget counts it) and ~42 uA with a charger in. Its readers are the two TLV7031 "
       "window inputs (2 pA, TI SLVSE13J p.8), so leakage of about 12.9-36 uA (zener, dirt) is the blind band (README)")
C(s, "100nF", "CHG_INH_N", "GND")
part(s, "U", "74xGxx:74LVC1G14", "SN74LVC1G14DBVR", SOT23_5,
     {"1": "NC", "2": "CHG_OK", "3": "GND", "4": "CHG_INV", "5": "3V3"}, role="U_CHG_INV",
     note="Draft4 (12): Schmitt inverter (was 1G04): CHG_INH_N is an RC/zener node. Same pinout")
C(s, "100nF", "3V3", "GND")
R(s, "10k", "CHG_INV", "CHARGER_PRESENT", note="CHARGER_PRESENT, HIGH = charger in: U504 P12 (Draft11, was GPIO34), and the M4 through LNK_CHG_B in mode B. H7Main: note fixed (open item 65)")
CLAMP(s, "CHARGER_PRESENT", role="D_CHG_CLAMP")
ZCLAMP(s, "CHG_INH_N", val="BZT52C6V2", role="DZ_CHG",
       note="Draft2 (S5): protects the inputs on CHG_INH_N (H7Main: U802/U803, which take 7 V at any supply, TI "
            "SLVSE13J §6.4.1) if the XLR pinout puts 29 V here. A zener, not a BAT54S: "
            "a BAT54S would push ~2.5 mA into 3V3, which the buck can't sink. MainBoardChargerSW 2 (checker on "
            "4be9720): BZT52C6V2, was BZT52C5V6. Its leakage pulls an open wire's reading down, and from 12.9 to ~36 uA an "
            "open wire reads 'unplugged' (the blind band). The 5V6's only IR limit is 1 uA at 2 V (Diodes DS18004), "
            "nothing at the node's 3.4 V; the 6V2's is 3 uA at 4 V, which covers 3.4 V (25 C; no hot limit in the "
            "datasheet). VZ <= 6.6 V at 5 mA, +3.7 mV/C max: <= 6.8 V at 70 C, under the TLV7031's 7 V. Same SOD-123")

# ===================================================================== 9. brakes
s = "p9"
FUSE(s, "5A mini blade", "SW_24V", "BRAKE_PWR", fp="Fuse:Fuseholder_Blade_Mini_Keystone_3568", role="F_BRAKE")
for n in range(1, 5):
    R(s, "100R", "BRAKE_G12", "BRAKE%d_G" % n)
    R(s, "100k", "BRAKE%d_G" % n, "GND")
    part(s, "Q", "Transistor_FET:BUK9M120-100EX", "BUK9M120-100EX (candidate)", LFPAK33,
         {"1": "GND", "2": "GND", "3": "GND", "4": "BRAKE%d_G" % n, "5": "BRAKE%d_LO" % n}, role="Q_BRAKE%d" % n,
         note="Draft3 (6): 100 V 11.5 A LFPAK33. Draft7 (17, Nexperia datasheet): VGS +-10 V DC / +-15 V pulsed, "
              "120 mOhm max at 5 V, Vth 1.4/1.7/2.05 V. Gate <= 8.7 V (DZ_BRK_G, DZ_BRK_G2). ~0.15 W at 1 A. "
              "Off whenever SW_24V is off: the coil dumps into its own ES1D + zener")
    CONN(s, 2, ["BRAKE_PWR", "BRAKE%d_LO" % n], MF2, role="J_BRAKE%d" % n)
    D(s, "ES1D", "BRAKE%d_LO" % n, "BRAKE%d_CL" % n, fp=SMA, lib="Device:D")
    DZ(s, "SMAZ24 (24V 1W)", "BRAKE_PWR", "BRAKE%d_CL" % n, fp=SMA)
CONN(s, 2, ["SW24_BUF", "BRK_BYP"], PH % "1x02", role="J_BRAKE_BYPASS",
     note="J905. One shunt = brakes released while SW_24V is on AND no short trip AND the bus is good (Draft8: the "
          "bypass is inside U_BRK_OK's AND, so a short trip brakes even with it fitted, as a chain trip does). "
          "Out = BRAKE_RELEASE (TCA9535 P03, one line for all four brakes) decides")
# ---------------- Draft2 additions
part(s, "U", "74xGxx:74LVC1G32", "SN74LVC1G32DBVR", SOT23_5,
     {"1": "BRAKE_RELEASE", "2": "BRK_BYP", "3": "GND", "4": "BRK_REQ", "5": "3V3"},
     role="U_BRK", note="Draft9 (stock: the 1G3208 is out at LCSC): BRK_REQ = BRAKE_RELEASE OR bypass (J905). "
                        "U_BRK_OK then makes BRAKE_GATE = BRK_REQ AND SW24_BUF AND (SHORT_OK AND BUS_GOOD_BRK)")
C(s, "100nF", "3V3", "GND")
R(s, "1M", "BRK_BYP", "GND", note="Jumper out = no bypass")
# S2: SW_24V sense to TCA9534 P6 (always-on 3V3)
R(s, "100k", "SW_24V", "SW24_SENSE", role="R_SW24S_TOP")
R(s, "22k", "SW24_SENSE", "GND", role="R_SW24S_BOT",
  note="Draft3 (2): 22k: a 16 V pack reads >= 2.79 V worst case; ~97 uA into the clamp at 29.4 V (only while SW_24V is on)")
CLAMP(s, "SW24_SENSE")
C(s, "10nF", "SW24_SENSE", "GND")
# ---------------- Draft3 additions
part(s, "U", "74xGxx:74LVC1G17", "SN74LVC1G17DBVR", SOT23_5,
     {"1": "NC", "2": "SW24_SENSE", "3": "GND", "4": "SW24_BUF", "5": "3V3"}, role="U_SW24_BUF",
     note="Draft3 (2): Schmitt copy of SW24_SENSE for U_BRK's AND input and the bypass jumper (no slow edge into U_BRK)")
C(s, "100nF", "3V3", "GND")
# 6: BRAKE_GATE (3.3 V) -> BRAKE_G12 (GATE_12V, which exists only while SW_24V is on)
LLFET(s, "BRAKE_GATE", "BRK_PG", "GND", role="Q_BRK_LS", note="Level shift 3.3 V -> GATE_12V")
R(s, "100k", "GATE_12V", "BRK_PG", note="Q_BRK_HS off by default; 0.12 mA while the brakes are released")
part(s, "Q", "Transistor_FET:BSS84", "BSS84", SOT23, {"1": "BRK_PG", "2": "GATE_12V", "3": "BRK_HSD"}, role="Q_BRK_HS",
     note="P-FET high side from GATE_12V (<= 12.7 V, so no Vgs clamp needed). Draft4: drain to BRK_HSD")
R(s, "100k", "BRAKE_G12", "GND", role="R_BRK_G12_PD", note="Brake gates off by default")
# ---------------- Draft4 additions
# 5: Q_BRAKE1-4 VGS assumed +-10 V (BUK9 logic level; datasheet TO VERIFY): clamp the gate node to ~8 V
R(s, "4.7k", "BRK_HSD", "BRAKE_G12", role="R_BRK_CLAMP",
  note="Draft4 (5): feeds DZ_BRK_G. <= ~1 mA from GATE_12V while the brakes are released; gates charge in ~15 us")
DZ(s, "BZT52C8V2", "GND", "BRAKE_G12", role="DZ_BRK_G",
   note="Draft4 (5): BRAKE_G12 <= 8.7 V (8.2 V +-5 %), inside the BUK9M120's +-10 V DC (Draft7: confirmed). "
        "Logic-level gates are fully on at ~7.5-8 V")
# ---------------- Draft7 additions
DZ(s, "BZT52C8V2", "GND", "BRAKE_G12", role="DZ_BRK_G2",
   note="Draft7 (17, open item 32): second clamp in parallel, so one zener failing open can't put GATE_12V "
        "(<= 12.7 V) on gates rated +-10 V DC")
# 7: brake senses into the TCA9535 (logged only). Bias from 3V3_PERIPH, the feed pulled to GND when off,
#    a divider and a clamp per input. HIGH = BRAKEn_LO high (coil present, FET off, SW_24V on) or floating
#    (coil open); LOW = FET on, or SW_24V off with the coil connected.
R(s, "10k 0.25W", "BRAKE_PWR", "GND", fp=R1206, role="R_BRK_FEED_PD",
  note="Draft7 (7): feed pulled to GND when SW_24V is off (brake-sense bias returns through it). 2.9 mA, 86 mW at "
       "29.4 V while SW_24V is on")
for n in range(1, 5):
    R(s, "100k", "BRAKE%d_LO" % n, "BRAKE%d_SNS" % n, role="R_BRKS%d_TOP" % n,
      note="Draft7 (7): <= 0.26 mA into D_BRKS clamp at 29.4 V (only while SW_24V is on and that brake is engaged)")
    R(s, "680k", "3V3_PERIPH", "BRAKE%d_SNS" % n, role="R_BRKS%d_BIAS" % n,
      note="Draft7 (7): open-coil bias, awake only. Coil present, SW_24V off: ~0.6 V (low); coil open: >= 2.6 V (high)")
    D(s, LOWLEAK, "BRAKE%d_SNS" % n, "3V3", fp=SOD323, lib="Device:D", role="D_BRKS%d" % n,
      note="Draft7 (7): clamp to 3V3 (<= ~4 V at the TCA9535, abs max 6 V). Low-leakage Si: a Schottky to GND would "
           "leak enough hot to hide an open coil")
    C(s, "1nF", "BRAKE%d_SNS" % n, "GND")
# ---------------- Draft8 additions
# LEAD CHANGE: a short trip (SHORT_TRIP) or a low bus engages the mechanical brakes in hardware, at once, instead of
# waiting for firmware to withhold the heartbeat. The bypass jumper sits inside this AND too.
part(s, "U", "74xGxx:74LVC1G11", "SN74LVC1G11DBVR", SOT23_6,
     {"1": "BRK_REQ", "3": "SW24_BUF", "6": "BRK_SB", "4": "BRAKE_GATE", "5": "3V3", "2": "GND"}, role="U_BRK_OK",
     note="Draft8 (LEAD CHANGE), Draft9 form: BRAKE_GATE = (BRAKE_RELEASE OR J905) AND SW24_BUF AND SHORT_OK AND "
          "BUS_GOOD_BRK, on always-on 3V3. SHORT_OK and BUS_GOOD_BRK come from 3V3_PERIPH parts (1M pull-downs), so the "
          "brakes release only with PERIPH on and the bus >= ~13 V; a short trip engages them at once, a low bus after "
          "~30 ms (D8-S2)")
C(s, "100nF", "3V3", "GND")
# ---------------- Draft9 additions
# D8-S2 (lead): the brakes see a ~30 ms filtered copy of BUS_GOOD (BUS_GOOD_BRK), so a brief sag can't make them
# chatter; the drivers keep the fast BUS_GOOD_FAST.
part(s, "U", "74xGxx:74LVC1G08", "SN74LVC1G08DBVR", SOT23_5,
     {"1": "SHORT_OK", "2": "BUS_GOOD_BRK", "3": "GND", "4": "BRK_SB", "5": "3V3"}, role="U_BRK_SB",
     note="Draft9: BRK_SB = SHORT_OK AND BUS_GOOD_BRK (with U_BRK this replaces the out-of-stock 1G3208)")
C(s, "100nF", "3V3", "GND")
R(s, "27k 1%", "BUS_GOOD_FAST", "BG_RC", role="R_BG_F",
  note="Draft9 (D8-S2): 27k x 1 uF X7R into a Schmitt buffer: engage 17-42 ms (typ 29, Draft10 with R_BG_PD), release 12-30 ms after the bus "
       "is back (design_calcs.py). 27k keeps the buffer's +-5 uA input current to <= 0.14 V")
C(s, "1uF 16V X7R", "BG_RC", "GND", fp=C0805, role="C_BG_F")
part(s, "U", "74xGxx:74LVC1G17", "74LVC1G17W5-7", SOT23_5,
     {"1": "NC", "2": "BG_RC", "3": "GND", "4": "BUS_GOOD_BRK", "5": "3V3_PERIPH"}, role="U_BG_SCH",
     note="Draft9 (D8-S2): Schmitt buffer (Diodes 74LVC1G17W5-7, Ioff, pin-compatible with TI's DBV) on 3V3_PERIPH: "
          "zero parked")
C(s, "100nF", "3V3_PERIPH", "GND")
R(s, "1M", "BUS_GOOD_BRK", "GND", role="R_BGB_PD", note="Draft9: BUS_GOOD_BRK low (brakes on) with PERIPH off")
# ---------------- Draft10 additions
R(s, "1M", "BG_RC", "GND", role="R_BG_PD",
  note="Draft10 (checker nit 1): R_BG_F open now fails with the brakes ON (BG_RC discharges, ~1 s) instead of frozen "
       "at its last state. High level 3.12 V min (VT+ 2.0 V max); timing moves < 1 ms")

# ===================================================================== 10. pump
s = "p10"
FUSE(s, "10A ATO", "SW_24V", "PUMP_PWR", fp="Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin", role="F_PUMP", lcsc=ATO_HOLDER,
     note="Draft2: SW_24V budget <= 12 A = brakes 4 x 1 A + pump <= 8 A (until the pump is known)")
part(s, "J", "Connector_Generic:Conn_01x02", "J_PUMP",
     "Connector_Molex:Molex_Mini-Fit_Jr_5569-02A2_2x01_P4.20mm_Horizontal",
     {"1": "PUMP_PWR", "2": "PUMP_LO"}, role="J_PUMP", note="Mini-Fit Jr 2-pin. ASSUMES A 24 V PUMP")
part(s, "Q", "Transistor_FET:Q_NMOS_SSSGD_AvalancheRated", "HYG025N06LS1C2", "Package_TO_SOT_SMD:TDSON-8-1",
     {"1": "GND", "2": "GND", "3": "GND", "4": "PUMP_G", "5": "PUMP_LO"}, lcsc="C2827231", role="Q_PUMP",
     note="60 V 2.1 mOhm PDFN5x6; land pattern vs TDSON-8-1 TO VERIFY")
part(s, "U", "Driver_FET:UCC27511ADBV", "UCC27511ADBVR", SOT23_6,
     {"1": "GATE_12V", "2": "PUMP_GH", "3": "PUMP_GL", "4": "GND", "5": "GND", "6": "PUMP_ON"},
     role="U_PUMP_DRV", note="3.3 V logic in, 12 V gate drive out (input thresholds VDD-independent: VERIFY)")
R(s, "10R", "PUMP_GH", "PUMP_G")
R(s, "10R", "PUMP_GL", "PUMP_G", note="H7Main (part-type merge): 10R (was 4.7R): pump turn-off a little slower, so a "
  "little more switching loss in Q1001 under the soft-start PWM; OUTH/OUTL drive now symmetric")
R(s, "10k", "PUMP_G", "GND", role="R_PUMP_PD")
R(s, "680R 0.75W", "G12_IN", "GATE_12V", fp=R2010,
  note="Shunt supply: live only while SW_24V is on. Draft4 (9): 680R (was 1.5k): ~4.4 mA at a 16 V pack; "
       "0.40 W at 29.4 V (0.75 W part)")
DZ(s, "SMAZ12 (12V 1W)", "GND", "GATE_12V", fp=SMA)
C(s, "4.7uF 25V", "GATE_12V", "GND", fp=C0805)
C(s, "100nF", "GATE_12V", "GND")
# Draft11: TO-277A has two anode pads and the cathode on the tab (Vishay V10P10 p1). The Draft10 2-pin symbol put
# K on pad 1 and A on pad 2, shorting PUMP_PWR to PUMP_LO through the anode pads and leaving the tab unconnected.
part(s, "D", "RobotBoardV1:V10P10", "V10P10 (10A 100V, TBD)", "Package_TO_SOT_SMD:TO-277A",
     {"1": "PUMP_LO", "2": "PUMP_LO", "3": "PUMP_PWR"}, role="D_PUMP_FW",
     note="Draft11: pads 1, 2 = anode (PUMP_LO), 3 = tab = cathode (PUMP_PWR), per Vishay V10P10 p1")
DZ(s, "SMBJ33A (TVS)", "GND", "PUMP_LO", fp=SMB, role="TVS_PUMP")
# ---------------- Draft4 additions
D(s, "1N4148W", "SW_24V", "G12_IN", lib="Diode:1N4148W", role="D_G12_BLK",
  note="Draft4 (1): GATE_12V's caps can't back-feed SW_24V after a trip, so SW24_SENSE/P6 stay low and the brakes "
       "stay in their zener clamps. <= ~20 mA forward at 29.4 V")

# ===================================================================== 11. tracker
s = "p11"
FUSE(s, "2A", "PACK_PROT", "TRK_FUSED", fp=F2920, role="F_TRK",
     note="MainBoardOptoInputs 6 (re-check of 7732b9b): C49326266 LUTE 2920L200/60GR in a 2920 (was the 30 V C48985875 "
          "1812L300/30GR on PACK_PROT). Datasheet (LUTE-2920L-viaLCSC.pdf): 2.00 A hold, 4.00 A trip, 60 V, 40 A max "
          "fault, <= 4.5 s at 8 A; 1.16 A at 70 C, 0.90 A at 85 C. Load: U_TRK_BUCK at its 2 A output limit, 5 V, "
          "85 % (EST): 0.74 A in at a 16 V pack, 0.40 A at 29.4 V (GSM bursts ~2 A peak average far lower): 1.58x at "
          "70 C, 1.22x at 85 C. No 60 V 1812 on file holds it: the best, 1812L100/60GRW (C56705121), holds 0.58 A at 70 C")
LMR36520(s, "TRK_VIN", "TRK_VIN", "TRK_FB", "TRK_VCC", "TRK_BOOT", "TRK_SW", role="U_TRK_BUCK")
C(s, "4.7uF 100V", "TRK_VIN", "GND", fp=C1210)
C(s, "220nF 100V X7R", "TRK_VIN", "GND", fp=C1206, note="MainBoardNucleo fix pass (nit N2): TI SNVSBF0C §8.2.1.2.5 asks 220 nF 100 V X7R at VIN")
C(s, "100nF", "TRK_BOOT", "TRK_SW")
C(s, "1uF", "TRK_VCC", "GND")
L(s, "15uH 3A", "TRK_SW", "TRK_5V")
C(s, "22uF 10V", "TRK_5V", "GND", fp=C1210)
C(s, "22uF 10V", "TRK_5V", "GND", fp=C1210)
R(s, "100k", "TRK_5V", "TRK_FB", note="MainBoardNucleo fix pass (checker must-fix 2): RFBT 100k, TI's recommended value "
  "(SNVSBF0C §8.2.1.2.2: 1M needs a CFF). TRK_VIN is switched, so the divider costs nothing parked")
R(s, "24.9k 1%", "TRK_FB", "GND", lcsc="TO FIND (UNI-ROYAL 0603WAF2492T5E)",
  note="1 V x (1 + 100k/24.9k) = 5.02 V (Eq. 3; TI's own 5 V example, Table 8-2)")
R(s, "1k", "TRK_PWR_EN", "TRK_ENG",
  note="Draft7: drives Q_TRK_DRV's gate (was the buck's EN, now tied to TRK_VIN). Pulled OFF by R408 (4.7k). Draft11: TRK_PWR_EN is U504 P10 (was GPIO27)")
R(s, "1k", "TRK_5V", "GND", role="R_TRK_BLEED",
  note="Bleed: rail collapses after any reset. H7Main (part-type merge): 0603 (was 1206 0.25 W): 25 mW at 5 V, under 0603's 0.1 W (UniRoyal-0603WAF p.4)")
R(s, "1k", "MODEM_TX_B", "MODEM_TX_O")
R(s, "1k", "MODEM_RX_I", "MODEM_RX")
R(s, "1k", "GPS_TX_B", "GPS_TX_O")
R(s, "1k", "GPS_RX_I", "GPS_RX")
CONN(s, 8, ["TRK_5V", "GND", "MODEM_TX_O", "MODEM_RX_I", "MODEM_PWRKEY", "GPS_TX_O", "GPS_RX_I", "GND"],
     PH % "1x08", role="J_TRACKER", note="Tracker TX levels TO VERIFY (must be <= 3.3 V)")
# ---------------- Draft2 (S8): Ioff buffers powered from the tracker's side, so the ESP32 can't feed an unpowered tracker
part(s, "U", "Regulator_Linear:AP2112K-3.3", "AP2112K-3.3", SOT23_5,
     {"1": "TRK_5V", "2": "GND", "3": "TRK_5V", "4": "NC", "5": "TRK_3V3"}, role="U_TRK_3V3",
     note="Buffer supply: on only while the tracker is on. Draft3 (10): this rail sets the tracker UART level; "
          "change the LDO if the module uses 1.8 or 2.8 V (OPEN)")
C(s, "1uF", "TRK_5V", "GND")
C(s, "1uF", "TRK_3V3", "GND")
for sig in ("MODEM_TX", "GPS_TX"):
    part(s, "U", "74xGxx:74LVC1G125", "SN74LVC1G125DBVR", SOT23_5,
         {"1": "GND", "2": sig, "3": "GND", "4": sig + "_B", "5": "TRK_3V3"}, role="U_%s_BUF" % sig,
         note="Ioff input: unpowered with the tracker, blocks back-feed. Draft3 (10): its supply (TRK_3V3) sets the "
              "UART level the tracker sees: 1.8/2.8/3.3 V OPEN until the module is picked")
    C(s, "100nF", "TRK_3V3", "GND")
# ---------------- Draft7 (17, 20): a load switch ahead of the tracker buck. TI gives the LMR36520's shutdown current
#   as 5.3 uA typ with no max (Draft6 assumed 1 uA); an off P-FET leaks ~0.1 uA. EN now tied to VIN, which also
#   meets "EN <= VIN + 0.3 V" in every state (BUILDER CHANGE).
PFET_DPAK(s, "P-FET 60V >=3A (TBD)", "TRK_PG", "TRK_VIN", "TRK_FUSED", role="Q_TRK",
          note="Draft7: tracker supply switch from TRK_PWR_EN (U504 P10 since Draft11; was GPIO27) via Q_TRK_DRV")
R(s, "100k", "TRK_PG", "TRK_FUSED", note="Q_TRK off by default")
DZ(s, "BZT52C15", "TRK_PG", "TRK_FUSED", note="Vgs clamp 15 V")
R(s, "47k", "TRK_PG", "TRK_DRV")
LLFET(s, "TRK_ENG", "TRK_DRV", "GND", role="Q_TRK_DRV",
      note="Draft7: gate from TRK_PWR_EN (U504 P10 since Draft11) through 1k; R408 4.7k keeps it off at power-up "
           "(U504 has no internal pull-ups)")
R(s, "100k", "TRK_VIN", "GND", role="R_TRK_VIN_BLEED",
  note="Draft7: holds TRK_VIN near 0 V against Q_TRK's off-state leakage (no hiccup starts). 0.29 mA while on. H7Main "
       "(part-type merge): 0603 (was 1206 0.25 W): 8.6 mW and 29.4 V, under 0603's 0.1 W and 75 V (UniRoyal-0603WAF p.4-5)")

# ===================================================================== 12. 3V3_MOTOR, MDDS30 fallback TX buffers
s = "p12"
part(s, "U", "Regulator_Linear:LM2936-3.3", "LM2936MP-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
     {"1": "MOTOR_BUS", "2": "GND", "3": "3V3_MOTOR"}, role="U_3V3_MOTOR",
     note="3V3_MOTOR from MOTOR_BUS (40 V, 60 V transient). H7Main (checker fix 5): output cap >= 22 uF with ESR "
          "0.3-8 ohm (TI SNOSC48O §8.2 p.14 and §8.2.2.2 p.15): two 22 uF MLCCs behind a 1R series resistor")
C(s, "100nF 100V", "MOTOR_BUS", "GND", fp=C0805)
C(s, "22uF 10V", "3V3M_ESR", "GND", fp=C1210,
  note="H7Main (checker fix 5): was 10 uF 0805 straight on 3V3_MOTOR (mOhm ESR: likely to oscillate). With R_3V3M_ESR "
       "1R and its twin: 44 uF nominal, >= 30 uF EST after DC bias (25 V X7R at 3.3 V) and temperature; ESR ~1 ohm, "
       "inside 0.3-8 ohm. TI: an MLCC needs a 0.5-1 ohm series resistor (SNOSC48O §8.2.2.2 p.15)")
skip(s, "R", 6)   # Draft6 R1201-R1206 (MDDS select links and pull-ups): replaced by the mode links (sheet 15)
# Draft7 (8): one INVERTING Ioff buffer per port, from 3V3_MOTOR (dead with the bus), enabled only with the jumper in
# "MDDS30" (MDDS_OE_N, sheet 17). Front port <- PWM_L net (GPIO25 = front MDDS30 TX); rear port <- PWM_R (GPIO33).
# The 4.7k pull-downs hold the inputs low, so an idle or resetting ESP32 gives UART idle-high at the MDDS30.
for side, src in (("F", "PWM_L"), ("R", "PWM_R")):
    part(s, "U", "74xGxx:74LVC1G240", "SN74LVC1G240DBVR", SOT23_5,
         {"1": "MDDS_OE_N", "2": src, "3": "GND", "4": "MDDS_%s_BUF" % side, "5": "3V3_MOTOR"},
         lcsc="C7837 (LCSC 5785 in stock, 2026-12-23)", role="U_MDDS_%s" % side,
         note="Draft7 (8): inverting tri-state buffer (was a 1G125 in Draft6: designator changed job). Ioff: an "
              "unpowered buffer blocks back-feed. Firmware sends inverted serial (RMT invert flag)")
    C(s, "100nF", "3V3_MOTOR", "GND")
    skip(s, "R")  # Draft11: the 10k MDDS_x_BUF -> 3V3_MOTOR idle pull-up is gone: pin 22 has one pull-up. H7Main:
                  # it goes to 3V3_MOTOR (sheet 18), so nothing ties 3V3_MOTOR and 3V3_PERIPH together through pin 22
    skip(s, "J")  # Draft6 J1201/J1202 (HY2.0 MDDS30 ports): the MDDS30 TX now leaves on drive-port pin 22
skip(s, "J")      # Draft6 J1203 J_POWERSTAGE: removed (Draft7 1)
R(s, "330R", "MDDS_F_BUF", "PF_AT_LIM_N", role="R_MDDS_F",
  note="Draft11: 330R (was 100R) to front port pin 22: if the buffer were ever on against a power board's open-drain "
       "AT_LIMIT_N, <= 3.6 V / 330R = 11 mA, inside both drivers' ratings")
R(s, "330R", "MDDS_R_BUF", "PR_AT_LIM_N", role="R_MDDS_R", note="Draft11: 330R to rear port pin 22, as R_MDDS_F")
R(s, "100k", "MDDS_OE_N", "3V3_MOTOR", role="R_MDDS_OE_PU",
  note="Draft7 (8): buffers disabled while U_MDDS_OE (3V3_PERIPH) is unpowered")

# ===================================================================== 15. H7 module socket, power, mode links
s = "p15"
# Module header pinout (set here; the module must match: ASSUMED A4). Odd/even = the two rows.
MODULE_PINS = {
    1: "MOD_VIN", 2: "MOD_VIN", 3: "GND", 4: "GND", 5: "MOD_3V3", 6: "MOD_3V3",
    7: "M_SCK", 8: "M_MISO", 9: "M_MOSI", 10: "M_CS", 11: "M_HB", 12: "GND",
    13: "M_PWM_L", 14: "M_PWM_R", 15: "GND", 16: "M_SDA", 17: "M_SCL", 18: "M_NRST",
    19: "M_BOOT0", 20: "M_STRAP", 21: "M_START", 22: "M_CHG", 23: "M_MB", 24: "M_PACK",
    25: "GND", 26: "M_MODE", 27: "M_RB_L", 28: "M_RB_R", 29: "M_WS1", 30: "M_WS2",
    31: "GND", 32: "M_WS3", 33: "M_WS4", 34: "M_ATL_F", 35: "M_ATL_R", 36: "GND", 37: "NC", 38: "M_PERIPH_OK", 39: "M_K1_ALLOW",
    40: "GND",
}
# MainBoardNucleo (2026-12-26): J1501 and its two standoffs (H1501/H1502) are gone: the Nucleo plugs straight onto
# four Zio sockets (end of this file). MODULE_PINS stays as the logical J1501 pin -> net map (MODULE_TO_ZIO below).
skip(s, "J")
skip(s, "H", 2)
# module power: high-side P-FET switch from PACK_PROT (before the contactor), own fuse, enable from U_EXP3 P0
FUSE(s, "1A", "PACK_PROT", "MOD_FUSED", role="F_MOD")
PFET_SOT23(s, "P-FET -60V >=1.5A SOT-23 (TBD)", "MOD_PG", "MOD_VIN", "MOD_FUSED", role="Q_MOD",
           note="Draft7 (2): module load switch. Parked: off-state leakage only (~0.1 uA typ, est)")
R(s, "100k", "MOD_PG", "MOD_FUSED", note="Q_MOD off by default")
DZ(s, "BZT52C15", "MOD_PG", "MOD_FUSED", note="Vgs clamp 15 V")
R(s, "47k", "MOD_PG", "MOD_DRV")
LLFET(s, "MODULE_PWR_EN", "MOD_DRV", "GND", role="Q_MOD_DRV", note="On from U_EXP3 P0")
R(s, "100k", "MODULE_PWR_EN", "GND", role="R_MODPWR_PD", note="Draft7 (2, 4): module power off by default")
C(s, "1uF 100V", "MOD_VIN", "GND", fp=C1206)
C(s, "10uF", "MOD_3V3", "GND", fp=C0805)
# lines out of the module: series R, then the B links (sheet 6 for the heartbeat)
for net, mnet in (("H7_PWM_L", "M_PWM_L"), ("H7_PWM_R", "M_PWM_R"), ("H7_HB", "M_HB"), ("H7_MISO", "M_MISO"),
                  ("H7_SDA", "M_SDA"), ("H7_SCL", "M_SCL"), ("H7_STRAP", "M_STRAP")):
    R(s, "330R", mnet, net, note="Draft7 (2): series R on every module line")
R(s, "100R", "M_NRST", "H7_NRST", role="R_NRST_S", note="Draft7 (4): NRST line; Q_NRST pulls it low through this")
LLFET(s, "NRST_PULL", "H7_NRST", "GND", role="Q_NRST",
      note="Draft7 (4): H7 NRST is open-drain, low only (never driven high). Gate from U_EXP3 P1, pull-down R_NRST_PD")
skip(s, "R")   # MainBoardNucleo: R1512 (R_BOOT0_S) gone: BOOT0 is on morpho CN11-7 only (UM2408 Table 19), not on a Zio pin
# lines into the module: Ioff buffers powered from MOD_3V3, so an unpowered module is never back-fed, then series R
for i, (a, y) in enumerate((("SCK_E", "SCK_B"), ("MOSI_E", "MOSI_B"), ("CS_E", "CS_B"), ("RBL_E", "RBL_B"))):
    pass
part(s, "U", "74xx:74LVC125", "SN74LVC125APWR", TSSOP14,
     {"1": "GND", "2": "SCK_E", "3": "SCK_B", "4": "GND", "5": "MOSI_E", "6": "MOSI_B",
      "10": "GND", "9": "CS_E", "8": "CS_B", "13": "GND", "12": "RBL_E", "11": "RBL_B", "7": "GND", "14": "MOD_3V3"},
     lcsc="C7813 (LCSC 36095 in stock, 2026-12-23)", role="U_MODBUF1",
     note="Draft7 (2): Ioff buffers into the module, powered from the module's own 3.3 V: unpowered with it")
C(s, "100nF", "MOD_3V3", "GND")
part(s, "U", "74xx:74LVC125", "SN74LVC125APWR", TSSOP14,
     {"1": "GND", "2": "RBR_E", "3": "RBR_B", "4": "GND", "5": "START_E", "6": "START_B",
      "10": "GND", "9": "CHG_E", "8": "CHG_B", "13": "GND", "12": "MODE_E", "11": "MODE_B", "7": "GND", "14": "MOD_3V3"},
     lcsc="C7813 (LCSC 36095 in stock, 2026-12-23)", role="U_MODBUF2")
C(s, "100nF", "MOD_3V3", "GND")
for b_, m_ in (("SCK_B", "M_SCK"), ("MOSI_B", "M_MOSI"), ("CS_B", "M_CS"), ("RBL_B", "M_RB_L"), ("RBR_B", "M_RB_R"),
               ("START_B", "M_START"), ("CHG_B", "M_CHG"), ("MODE_B", "M_MODE"), ("MB_M", "M_MB"), ("PACK_M", "M_PACK")):
    R(s, "330R", b_, m_, note="Draft7 (2): series R on every module line")
# buffer inputs defined in both modes (B links open in mode A)
for n in ("SCK_E", "MOSI_E", "RBL_E", "RBR_E", "START_E", "CHG_E", "MODE_E"):
    if n == "MODE_E":
        R(s, "1M", n, "GND", role="R_MODE_E_PD",
          note="Draft7: buffer input defined while its B link is open. H7Main (checker fix 2): 1M (was 100k): MODE_E's "
               "high comes from 3V3_PERIPH through R1801 10k + R1803 47k, so 100k gave ~1.7-1.85 V with the LVC125A's "
               "5 uA, under VIH 2.0 V. 1M gives >= 2.73 V (design_calcs.py)")
        continue
    if n == "CHG_E":                  # same place in the loop, so it keeps its designator (R1528)
        R(s, "100k", n, "3V3", role="R_CHG_E_PU",
          note="MainBoardMerge5 1c (CheckH7ShimAnswers, board problem 1): a pull-UP to always-on 3V3 (was 100k to "
               "GND). With the charger lockout firmware-only, an open R803 or LNK_CHG_B (R1552) used to read 'no "
               "charger' on PD1, unseen; now it reads 'charger in' and the robot refuses to arm. Charger absent: U801 "
               "low through R803 10k against 100k, CHG_E ~0.30 V (LVC125A VIL 0.8 V). JP801 bridged ties "
               "CHARGER_PRESENT, so CHG_E, to GND: the override still wins. Not MOD_3V3: that back-feeds ~30 uA "
               "(U801 high -> R803 -> R1552 -> here) into an unpowered Nucleo with a charger in; on 3V3 the module-off "
               "load is U1502's Ioff input, <= 10 uA. Costs ~30 uA on always-on 3V3 parked with no charger in mode B "
               "(design_calcs idle). An open U1502 pin-9 joint still floats the input: firmware compares PD1 with P12")
        continue
    R(s, "100k", n, "GND", note="Draft7: buffer input defined while its B link is open (mode A) or the ESP32 resets")
R(s, "1M", "MB_M", "GND", note="Draft7: analog line defined while LNK_MB_B is open")
R(s, "1M", "PACK_M", "GND", note="Draft7: analog line defined while LNK_PACK_B is open")
# ---- the mode links: role LNK_<name>_A (mode A) and LNK_<name>_B (mode B); only BUILD_MODE's are fitted (H7Main:
#      mode B; was mode A). An _A/_B pair on the same node shares a three-pad either/or footprint at layout, so only
#      one can be fitted.
def LNK(name, mode, a, b, val="0R", note=""):
    return R(s, val, a, b, dnp=mode_dnp(mode), role="LNK_%s_%s" % (name, mode),
             note=mode_note(mode, ("Mode %s link. " % mode) + note))
# MainBoardNucleo (Firmware): every mode link's silkscreen says "MODE LINK: CHANGE ONLY WITH POWER OFF" (layout)
skip(s, "R")   # MainBoardNucleo fix pass: the A link is the A side of the 3-pad below
LINK3(s, "PWML", "0R", "ESP25", "PWM_L", "H7_PWM_L", "LNK_PWML_A", "LNK_PWML_B", note="Left PWM / front MDDS30 TX: A = GPIO25, B = PE8")
skip(s, "R")   # MainBoardNucleo fix pass: the A link is the A side of the 3-pad below
LINK3(s, "PWMR", "0R", "ESP33", "PWM_R", "H7_PWM_R", "LNK_PWMR_A", "LNK_PWMR_B", note="Right PWM / rear MDDS30 TX: A = GPIO33, B = PC6")
skip(s, "R")   # MainBoardNucleo fix pass: the A link is the A side of the 3-pad below
LINK3(s, "SDA", "0R", "SDA", "SAFE_SDA", "H7_SDA", "LNK_SDA_A", "LNK_SDA_B", note="Safety-bus SDA master: A = ESP32 GPIO21, B = PB7")
skip(s, "R")   # MainBoardNucleo fix pass: the A link is the A side of the 3-pad below
LINK3(s, "SCL", "0R", "SCL", "SAFE_SCL", "H7_SCL", "LNK_SCL_A", "LNK_SCL_B", note="Safety-bus SCL master: A = ESP32 GPIO22, B = PB6")
skip(s, "R")   # MainBoardNucleo fix pass: the A pull-up is the A side of the 3-pad below
LINK3(s, "SDAPU", "4.7k", "3V3", "SAFE_SDA", "MOD_3V3", "LNK_SDAPU_A", "LNK_SDAPU_B",
      note="Safety-bus SDA pull-up: A = always-on 3V3, B = MOD_3V3 (no back-feed into a dead Nucleo)")
skip(s, "R")
LINK3(s, "SCLPU", "4.7k", "3V3", "SAFE_SCL", "MOD_3V3", "LNK_SCLPU_A", "LNK_SCLPU_B",
      note="Safety-bus SCL pull-up: A = always-on 3V3, B = MOD_3V3")
LNK("E25", "B", "ESP25", "SCK_E", note="GPIO25 = SPI SCK to the H7")
LNK("E33", "B", "ESP33", "MOSI_E", note="GPIO33 = SPI MOSI")
LNK("E4", "B", "H7_MISO", "ESP4", note="H7 MISO -> GPIO4. Three-pad with R_HB_A (sheet 6)")
skip(s, "R")   # fix pass: R1547 (LNK_E14_A) is the A side of R1548's 3-pad
LINK3(s, "E14", "0R", "WS4_E", "ESP14", "CS_E", "LNK_E14_A", "LNK_E14_B",
      note="GPIO14: A = wheel sensor 4 in (Draft11), B = SPI CS out to the H7. FLAG for Firmware: GPIO14 is shared")
LNK("CSPU", "B", "CS_E", "3V3", val="10k",
    note="10k CS pull-up (Firmware) on the ESP32 side of U_MODBUF1, to always-on 3V3: holds CS high through an ESP32 "
         "reset. Not a back-feed path: the Ioff buffer isolates the module")
LNK("MODE", "B", "ONB_SNS", "MODE_E", note="mode sense to the M4")
LNK("START", "B", "START_SENSE", "START_E", note="Start sense to the M4")
LNK("CHG", "B", "CHARGER_PRESENT", "CHG_E", note="charger present to the M4")
LNK("MB", "B", "MOTOR_POWER_SENSE", "MB_M",
    note="bus sense (analog, /15) to the M4: <= 0.25 mA into an unpowered module. Draft8 (nit 4): with the module "
         "off this loads GPIO35 to ~0.5 V: in mode B, weld detection on GPIO35 needs the module powered")
LNK("PACK", "B", "PACK_SENSE", "PACK_M", note="pack sense (analog, /15; only while PERIPH_EN is on) to the M4")
LNK("RBL", "B", "PWM_L", "RBL_E", note="PWM read-back, bridge side of the links (Firmware: loose-pin check)")
LNK("RBR", "B", "PWM_R", "RBR_E")
LNK("STR", "B", "H7_NRST", "STR_IN", note="enables the NRST stretcher (sheet 6)")
LNK("STRAP", "A", "H7_STRAP", "GND", note="the M4's own strap reads low = mode A")
LNK("STRAP", "B", "H7_STRAP", "MOD_3V3", val="10k", note="the M4's strap reads high = mode B")
# ---------------- Draft8 additions
skip(s, "U")   # MainBoardNucleo: U1503 (U_BOOT0_BUF) gone with BOOT0
skip(s, "C")   # and its 100 nF

# ---------------- Draft11 additions: wheel sensors and AT_LIMIT_N into the module (mode B: the H7 counts / caps)
part(s, "U", "74xx:74LVC125", "SN74LVC125APWR", TSSOP14,
     {"1": "GND", "2": "WS1", "3": "WS1_B", "4": "GND", "5": "WS2", "6": "WS2_B",
      "10": "GND", "9": "WS3", "8": "WS3_B", "13": "GND", "12": "WS4", "11": "WS4_B", "7": "GND", "14": "MOD_3V3"},
     lcsc="C7813 (LCSC 36100 in stock, 2026-12-23)", role="U_MODBUF3",
     note="Draft11: the four wheel-sensor Schmitt outputs into the module (mode B: H7 timer inputs), Ioff, MOD_3V3")
C(s, "100nF", "MOD_3V3", "GND")
part(s, "U", "74xx:74LVC125", "SN74LVC125APWR", TSSOP14,
     {"1": "GND", "2": "PF_ATL", "3": "ATLF_B", "4": "GND", "5": "PR_ATL", "6": "ATLR_B",
      "10": "GND", "9": "K_BUF", "8": "KBUF_B", "13": "GND", "12": "PERIPH_OK", "11": "PERIPHOK_B", "7": "GND",
      "14": "MOD_3V3"},
     lcsc="C7813 (LCSC 36100 in stock, 2026-12-23)", role="U_MODBUF4",
     note="Draft11: AT_LIMIT_N front/rear into the module, Ioff, MOD_3V3. Draft12c: channel 3 = K_BUF (chain closed) "
          "to J1501 pin 37, for the H7's TIM1/TIM8 hardware breaks. H7Main (Firmware): channel 4 = PERIPH_OK to J1501 pin 38 "
          "(was spare)")
C(s, "100nF", "MOD_3V3", "GND")
for b_, m_ in (("WS1_B", "M_WS1"), ("WS2_B", "M_WS2"), ("WS3_B", "M_WS3"), ("WS4_B", "M_WS4"),
               ("ATLF_B", "M_ATL_F"), ("ATLR_B", "M_ATL_R")):
    R(s, "330R", b_, m_, note="Draft11: series R on every module line")

# ===================================================================== 16. safety I2C bus
s = "p16"
part(s, "U", "Interface_Expansion:TCA9535PWR", "TCA9535PWR", TSSOP24,
     {"1": "NC", "2": "GND", "3": "GND", "21": "3V3", "22": "SAFE_SCL", "23": "SAFE_SDA", "24": "3V3", "12": "GND",
      "4": "DIR_L", "5": "DIR_R", "6": "DRIVE_EN", "7": "BRAKE_RELEASE", "8": "ONB_N", "9": "MDD_N",
      "10": "PF_NFAULT_N", "11": "PR_NFAULT_N", "13": "SHORT_TRIP", "14": "BUS_GOOD_FAST",
      "15": "PF_REGEN_N", "16": "PR_REGEN_N", "17": "BRAKE1_SNS", "18": "BRAKE2_SNS", "19": "BRAKE3_SNS",
      "20": "BRAKE4_SNS"},
     lcsc="C130204 (LCSC 13428 in stock, 2026-12-23)", role="U_EXP2",
     note="Draft7 (7): 0x21 (A0 high), always-on 3V3, no internal pull-ups, no reset pin. Outputs P00 DIR_L, P01 DIR_R, "
          "P02 DRIVE_EN, P03 BRAKE_RELEASE (all pulled down). Inputs P04 ONB_N, P05 MDD_N, P06/P07 NFAULT front board / rear board "
          "(LOW = fault), P10 SHORT_TRIP (HIGH = latched), P11 BUS_GOOD_FAST (LOW = LOW_BUS), P12/P13 REGEN front/rear "
          "(LOW = regen), P14-P17 BRAKE1-4 sense. All 16 used: no 'at limit' pins. VIH 0.7 VCC, I/O 5.5 V")
C(s, "100nF", "3V3", "GND")
R(s, "100k", "DIR_L", "GND", note="DIR low by default")
R(s, "100k", "DIR_R", "GND")
R(s, "100k", "DRIVE_EN", "GND", role="R_DRIVE_EN_PD", note="DRIVE_EN off by default")
R(s, "1M", "SHORT_TRIP", "GND", note="Defined while sheet 17 (3V3_PERIPH) is off")
R(s, "1M", "BUS_GOOD_FAST", "GND", note="Defined while sheet 17 (3V3_PERIPH) is off")
# ADS7828 #1: ISENSE x4, TEMP x2, charger pin 3, REGEN_I front. Internal 2.5 V reference (or VDD): firmware's choice.
part(s, "U", "Analog_ADC:ADS7828", "ADS7828E/2K5", TSSOP16,
     {"1": "ISF_L_A", "2": "ISF_R_A", "3": "ISR_L_A", "4": "ISR_R_A", "5": "TEMP_F_A", "6": "TEMP_R_A",
      "7": "CHG3_A", "8": "GND", "9": "GND", "10": "ADC1_REF", "11": "GND", "12": "GND", "13": "3V3",
      "14": "SAFE_SCL", "15": "SAFE_SDA", "16": "3V3"},
     lcsc="C701649 (LCSC 2395 in stock, 2026-12-23)", role="U_ADC1",
     note="Draft8 (B1): 0x4A (A1 high, A0 low; was 0x48 = the DAC7574's broadcast address): CH0-3 ISENSE FL/FR/RL/RR, CH4/5 TEMP F/R, CH6 charger pin 3, CH7 spare. Always-on 3V3 (inputs never exceed VDD+0.2 V). Full power-down 0.4 uA typ, 3 uA max "
          "(TI SBAS181C). Draft9: PD1 = 1 (reference on) in every command while awake; PD1-0 = 00 only before deep sleep")
C(s, "100nF", "3V3", "GND")
C(s, "100nF", "ADC1_REF", "GND", note="REFIN/REFOUT bypass (TI typical application)")
part(s, "U", "Analog_ADC:ADS7828", "ADS7828E/2K5", TSSOP16,
     {"1": "REGEN_F_A", "2": "REFS_F_A", "3": "REGEN_R_A", "4": "REFS_R_A", "5": "GND", "6": "GND", "7": "GND", "8": "GND",
      "9": "GND", "10": "ADC2_REF", "11": "GND", "12": "3V3", "13": "3V3", "14": "SAFE_SCL", "15": "SAFE_SDA",
      "16": "3V3"},
     lcsc="C701649 (LCSC 2395 in stock, 2026-12-23)", role="U_ADC2",
     note="Draft8 (B1): 0x4B (A1, A0 high; was 0x49). CH0/CH1 = REGEN_I / REF_SENSE front board, CH2/CH3 = rear board, "
          "matched front ends. Draft9 (lead, Firmware): READ SINGLE-ENDED ONLY and subtract (NOT differential: -IN must stay "
          "within +-0.2 V of GND, TI SBAS181C, and REF_SENSE sits near mid-rail); the two reads are well inside the "
          "203 Hz filter, so a ground shift still cancels. CH4-CH7 spare, tied to GND")
C(s, "100nF", "3V3", "GND")
C(s, "100nF", "ADC2_REF", "GND")
# Draft7 (lead, 2026-12-23, second message): NO clamp diodes to 3V3 on the cable's analog lines. Every line is
# divided so that its 4.8 V worst case (the driver amp's AVDD) lands at <= 2.4 V: below the always-on 3V3, so no
# current ever flows into the rail, and at most a few uA into a dead one. Sized for ~10k of series R at the power
# board (Rs): gain = Rb / (Rs + Rt + Rb).
# ISENSE and REGEN_I: 100k / 100k + 15 nF: 52k Thevenin -> ~200 Hz (spec ~200 Hz). TEMP: 1M / 1M + 100 nF (~3 Hz).
# REF_SENSE (port pin 24, lead 2026-12-23): the same divider and RC as REGEN_I, 0.1 % on both, so REGEN_I - REF_SENSE
# cancels the power board's ground shift with matched gain. Draft8 (lead, power board Draft4): both arrive as matched
# 10.00k sources (no cap on REF_SENSE at the power board), so the two lines here are identical: 100k/100k 0.1 % and
# 15 nF C0G 1 %, same footprint; check_netlist.py checks the match. Cancellation then holds at all frequencies.
for port, side, node in (("PF", "L", "ISF_L_A"), ("PF", "R", "ISF_R_A"), ("PR", "L", "ISR_L_A"), ("PR", "R", "ISR_R_A")):
    R(s, "100k 1%", "%s_ISENSE_%s" % (port, side), node,
      note="Draft7 (12, lead): /2.1 with the power board's 10k: 4.8 V -> 2.29 V. Also the no-board pull-down path")
    R(s, "100k 1%", node, "GND")
    C(s, "15nF C0G", node, "GND", note="~200 Hz with 52k. 25 pF ADC sample cap: 0.17 % kick: read twice")
for src, node, rv, cv in (("PF_TEMP", "TEMP_F_A", "1M 1%", "100nF"), ("PR_TEMP", "TEMP_R_A", "1M 1%", "100nF"),
                          ("PF_REGEN_I", "REGEN_F_A", "100k 0.1%", "15nF C0G 1%"),
                          ("PF_REF_SENSE", "REFS_F_A", "100k 0.1%", "15nF C0G 1%"),
                          ("PR_REGEN_I", "REGEN_R_A", "100k 0.1%", "15nF C0G 1%"),
                          ("PR_REF_SENSE", "REFS_R_A", "100k 0.1%", "15nF C0G 1%")):
    R(s, rv, src, node, note="Draft7 (12, lead): /2 (scale TO MATCH the power board); a 4.8 V fault reads <= 2.4 V")
    R(s, rv, node, "GND")
    C(s, cv, node, "GND")
# charger third pin (CHG_INH_RAW, up to ~29 V): 10M / 820k (29.4 V -> 2.23 V), 0.3 uA parked
R(s, "10M 1%", "CHG_INH_RAW", "CHG3_A", role="R_CHG3_TOP",
  note="Draft7 (12): charger pin 3 analog read. 0.3 uA from 3V3 parked (through R802 + R801)")
R(s, "1M", "CHG3_A", "GND", role="R_CHG3_BOT",
  note="H7Main (part-type merge): 1M (was 820k 1%): x 0.0909. The inhibit line's 0-3.3 V reads 0-0.30 V; a miswired "
       "29.4 V reads 2.67 V: above the ADS7828's 2.5 V full scale (TI SBAS181C) but under its 3.3 V supply, so it just reads "
       "full scale")
C(s, "100nF", "CHG3_A", "GND")
# DAC7574: powers up and resets to zero scale. On 3V3_PERIPH (550 uA when on), behind an I2C switch so the
# unpowered DAC isn't back-fed by the always-on bus. Draft9: outputs x 0.625 (10k / 20k || the power board's 100k): 0-2.15 V
part(s, "U", "RobotBoardV1:DAC7574", "DAC7574IDGSR", MSOP10,
     {"1": "DAC_FL", "2": "DAC_FR", "3": "GND", "4": "DAC_RL", "5": "DAC_RR", "6": "DAC_SCL", "7": "DAC_SDA",
      "8": "3V3_PERIPH", "9": "GND", "10": "GND"},
     lcsc="C181233 (LCSC 2443 in stock, 2026-12-23; $10.07: DAC6574/DAC5574 are pin-compatible)", role="U_DAC",
     note="Draft7 (13): 0x4C. TI SLAS375: power-on reset to zero, outputs 0-VDD, IDD 550/750 uA (normal), "
          "50 nA/1 uA (power-down). Project symbol (no stock KiCad symbol)")
C(s, "100nF", "3V3_PERIPH", "GND")
C(s, "1uF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74LVC2G66", "SN74LVC2G66DCUR", VSSOP8,
     {"1": "SAFE_SDA", "2": "DAC_SDA", "7": "3V3_PERIPH", "5": "SAFE_SCL", "6": "DAC_SCL", "3": "3V3_PERIPH",
      "4": "GND", "8": "3V3"}, role="U_DAC_SW",
     note="Draft7 (13): connects the DAC to the safety bus only while 3V3_PERIPH is up (as U_OLED_SW)")
C(s, "100nF", "3V3", "GND")
skip(s, "R", 2)   # Draft8 (S2): R1628/R1629 (DAC-side 10k pull-ups to 3V3_PERIPH) deleted: they fed a dead module in mode B
for dac, port, side in (("DAC_FL", "PF", "L"), ("DAC_FR", "PF", "R"), ("DAC_RL", "PR", "L"), ("DAC_RR", "PR", "R")):
    R(s, "10k 1%", dac, "%s_VREF_%s" % (port, side), note="Draft9: top leg and series R; x 0.625 with the 20k leg: VREF 0-2.15 V")
    R(s, "20k 1%", "%s_VREF_%s" % (port, side), "GND",
      note="Draft9 (lead, VREF headroom): 20k (was 10k): gain 0.625 with the power board's 100k, 0.618 worst: "
           ">= 78 A at the DRV8701's worst corner. Also the pull-down: VREF 0 V with the DAC unpowered")
    LLFET(s, "BUS_LOW", "%s_VREF_%s" % (port, side), "GND", role="Q_VREF_%s%s" % (port[1], side),
          note="Draft7 (lead): VREF held at 0 V whenever the bus is low (the power board is unpowered)")
part(s, "U", "74xGxx:74LVC1G14", "SN74LVC1G14DBVR", SOT23_5,
     {"1": "NC", "2": "BUS_GOOD_FAST", "3": "GND", "4": "BUS_LOW", "5": "3V3_PERIPH"}, role="U_BUSLOW_INV",
     note="Draft7: BUS_LOW = NOT BUS_GOOD_FAST, for the VREF clamps")
C(s, "100nF", "3V3_PERIPH", "GND")
R(s, "100k", "BUS_LOW", "GND", note="VREF clamps off while 3V3_PERIPH is off (the DAC is off too)")

# ===================================================================== 17. driver enable, hold, short latch, low bus
s = "p17"
# Everything here runs from 3V3_PERIPH: parked it draws nothing, and with PERIPH off every output is low
# (drivers asleep, bleed as Draft6). Firmware already needs PERIPH on to drive.
R(s, "2.7M 1%", "3V3_PERIPH", "VREF09", role="R_REF_TOP", note="Draft7: shared 0.89 V reference")
R(s, "1M 1%", "VREF09", "GND", role="R_REF_BOT")
C(s, "10nF", "VREF09", "GND")
R(s, "100k", "ESTOP_SENSE", "ESOK_IN", role="R_ESOK",
  note="Draft7 (9): ESTOP_SENSE can sit at the 5.1 V zener in a cable fault; U_ESOK (AUP, inputs 4.6 V abs max) "
       "sees it through 100k with D_ESOK to always-on 3V3 (<= 3.9 V, ~15 uA in that fault)")
D(s, LOWLEAK, "ESOK_IN", "3V3", fp=SOD323, lib="Device:D", role="D_ESOK",
  note="Low-leakage Si clamp to always-on 3V3: reverse-biased in normal use, so it can't load P1")
part(s, "U", "74xGxx:74AUP1G14", "SN74AUP1G14DBVR", SOT23_5,
     {"1": "NC", "2": "ESOK_IN", "3": "GND", "4": "ESTOP_OK", "5": "3V3_PERIPH"}, role="U_ESOK",
     note="Draft7 (9): ESTOP_OK = NOT ESTOP_SENSE (option A: HIGH = pressed), the e-stop sense path directly. AUP: "
          "input leakage 0.5 uA max (an LVC input's 5 uA would eat P1's margin) and Ioff. Option B (divider from "
          "STOP_RET, DNP) reads the other way (HIGH = loop closed): it would need a 1G17 here instead (A8)")
C(s, "100nF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74LVC1G11", "SN74LVC1G11DBVR", SOT23_6,
     {"1": "K_BUF", "3": "MB_SEL", "6": "ESTOP_OK", "4": "HOLD_IN", "5": "3V3_PERIPH", "2": "GND"}, role="U_HOLD_AND",
     note="Draft7 (9): HOLD_IN = latched chain AND contactor closed AND e-stop not pressed")
C(s, "100nF", "3V3_PERIPH", "GND")
R(s, "330R", "HOLD_IN", "HOLD_CH", role="R_HOLD_CH", note="Draft7 (9): fast charge (tau 0.33 ms): no added delay up")
D(s, LOWLEAK, "HOLD_CH", "HOLD_RC", fp=SOD323, lib="Device:D", role="D_HOLD")
R(s, "1M 1%", "HOLD_RC", "GND", role="R_HOLD_T", note="Draft7 (9): discharge, tau 1 s")
C(s, "1uF C0G 25V 5%", "HOLD_RC", "GND", fp=C1206, role="C_HOLD_T")
part(s, "U", "Comparator:TLV7031DBV", "TLV7031DBVR", SOT23_5,
     {"5": "3V3_PERIPH", "2": "GND", "3": "HOLD_RC", "4": "VREF09", "1": "DRV_HELD"},
     lcsc="C2869832 (LCSC 78985 in stock, 2026-12-23)", role="U_HOLD_CMP",
     note="Draft7 (9): DRV_HELD stays high 0.91-1.34 s after HOLD_IN falls (design_calcs.py)")
C(s, "100nF", "3V3_PERIPH", "GND")
R(s, "1M", "DRV_HELD", "GND", role="R_HELD_PD", note="Defined while 3V3_PERIPH is off (Q_DIS_HOLD gate)")
part(s, "U", "Comparator:TLV7031DBV", "TLV7031DBVR", SOT23_5,
     {"5": "3V3_PERIPH", "2": "GND", "3": "LB_DIV", "4": "VREF09", "1": "BUS_GOOD_FAST"},
     lcsc="C2869832", role="U_LOWBUS",
     note="Draft7 (11): BUS_GOOD_FAST high above ~13.0 V rising, low below ~12.0 V falling (design_calcs.py). Inputs "
          "rated to 7 V with the supply off (TI SLVSE13J)")
C(s, "100nF", "3V3_PERIPH", "GND")
R(s, "1M 1%", "MOTOR_BUS", "LB_DIV", role="R_LB_TOP")
R(s, "75k 1%", "LB_DIV", "GND", role="R_LB_BOT")
R(s, "3.3M 1%", "BUS_GOOD_FAST", "LB_DIV", role="R_LB_HYS", note="Draft7 (11): ~1 V hysteresis at the bus")
C(s, "10nF", "LB_DIV", "GND")
part(s, "U", "Comparator:TLV7031DBV", "TLV7031DBVR", SOT23_5,
     {"5": "3V3_PERIPH", "2": "GND", "3": "MB5_DIV", "4": "VREF09", "1": "MB_GT5"},
     lcsc="C2869832", role="U_MB5", note="Draft7 (10): MB_GT5 high while MOTOR_BUS > ~4.9 V (latch reset below)")
C(s, "100nF", "3V3_PERIPH", "GND")
R(s, "1M 1%", "MOTOR_BUS", "MB5_DIV", role="R_MB5_TOP")
R(s, "220k 1%", "MB5_DIV", "GND", role="R_MB5_BOT")
C(s, "10nF", "MB5_DIV", "GND")
R(s, "1M", "MB_GT5", "GND", note="Defined while 3V3_PERIPH is off")
part(s, "U", "74xGxx:74LVC1G08", "SN74LVC1G08DBVR", SOT23_5,
     {"1": "K_BUF", "2": "BUS_GOOD_FAST", "3": "GND", "4": "DRV_RUN", "5": "3V3_PERIPH"}, role="U_RUN",
     note="Draft7 (9): DRV_RUN = chain AND bus good: gates every PWM, so a trip brakes at once")
C(s, "100nF", "3V3_PERIPH", "GND")
R(s, "100k", "DRV_RUN", "GND")
part(s, "U", "74xGxx:74LVC1G14", "SN74LVC1G14DBVR", SOT23_5,
     {"1": "NC", "2": "ONB_N", "3": "GND", "4": "ONB", "5": "3V3_PERIPH"}, role="U_JMP",
     note="Draft7 (8): mode jumper bit ONB_N, Schmitt. Draft11 (line merge): a 1G14 (was half a 74LVC2G14 GW); "
          "MDD_N has its own 1G14, U_JMP2")
C(s, "100nF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74LVC1G08", "SN74LVC1G08DBVR", SOT23_5,
     {"1": "ONB", "2": "MDD_N", "3": "GND", "4": "ONB_OK", "5": "3V3_PERIPH"}, role="U_ONB",
     note="Draft7 (8): ONB_OK = jumper in 'On-board' (ONB_N low AND MDD_N high). No jumper or both: dead")
C(s, "100nF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74LVC1G11", "SN74LVC1G11DBVR", SOT23_6,
     {"1": "MDD", "3": "ONB_N", "6": "PF_BOARD_PRESENT_N", "4": "MDDS_EN", "2": "GND", "5": "3V3_PERIPH"},
     role="U_MDDS_OE",
     note="Draft11: MDDS_EN = jumper in 'MDDS30' (MDD high, ONB_N high) AND no front power board (PF_BOARD_PRESENT_N "
          "high). Q_MDDS_OE2 adds 'no rear board'. Was a 1G00 NAND without the board-present interlock")
C(s, "100nF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74LVC1G11", "SN74LVC1G11DBVR", SOT23_6,
     {"1": "DRV_HELD", "3": "DRIVE_EN", "6": "ONB_OK", "4": "EN_A", "5": "3V3_PERIPH", "2": "GND"}, role="U_EN_A",
     note="Draft7 (9): EN_A = held chain/contactor/e-stop AND DRIVE_EN (TCA9535) AND jumper On-board")
C(s, "100nF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74LVC1G11", "SN74LVC1G11DBVR", SOT23_6,
     {"1": "EN_A", "3": "BUS_GOOD_FAST", "6": "SHORT_OK", "4": "DSE_INT", "5": "3V3_PERIPH", "2": "GND"}, role="U_DSE",
     note="Draft7 (9): DRV_SLEEP_EN = EN_A AND NOT LOW_BUS AND NOT SHORT_TRIP. The last two act at once, past the hold")
C(s, "100nF", "3V3_PERIPH", "GND")
R(s, "100k", "DSE_INT", "GND", role="R_DSE_PD", note="Draft7 (9): DRV_SLEEP_EN path pull-down")
# NFAULT blanking: DSE_DLY_N goes low ~3.5-6.5 ms after DRV_SLEEP_EN rises (which needs BUS_GOOD_FAST), high at once
R(s, "68k", "DSE_INT", "DSE_RC", role="R_BLANK")
C(s, "100nF X7R", "DSE_RC", "GND", role="C_BLANK")
D(s, LOWLEAK, "DSE_RC", "DSE_INT", fp=SOD323, lib="Device:D", role="D_BLANK",
  note="Draft7 (10): blanking restarts at once when DRV_SLEEP_EN falls")
part(s, "U", "74xGxx:74LVC1G14", "SN74LVC1G14DBVR", SOT23_5,
     {"1": "NC", "2": "DSE_RC", "3": "GND", "4": "DSE_DLY_N", "5": "3V3_PERIPH"}, role="U_BLANK",
     note="Draft7 (10): DSE_DLY_N low = NFAULT armed")
C(s, "100nF", "3V3_PERIPH", "GND")
for port in ("F", "R"):
    part(s, "U", "74xGxx:74LVC2G17", "SN74LVC2G17DBVR", SOT23_6,
         {"1": "P%s_NFAULT_N" % port, "6": "NF%s_S" % port, "3": "P%s_SHORT_N" % port, "4": "SH%s_S" % port,
          "2": "GND", "5": "3V3_PERIPH"}, role="U_FLT_%s" % port,
         note="Draft7 (10): Schmitt copies of the cable's open-drain flags (10k + 1 nF edges)")
    C(s, "100nF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74LVC1G0832", "SN74LVC1G0832DBVR", SOT23_6,
     {"1": "NFF_S", "3": "NFR_S", "6": "DSE_DLY_N", "4": "NF_OK", "5": "3V3_PERIPH", "2": "GND"}, role="U_NF",
     note="Draft7 (10): NF_OK = (no NFAULT front AND rear) OR blanked. Pins 1/3 AND, 6 OR (TI table, confirmed)")
C(s, "100nF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74LVC1G11", "SN74LVC1G11DBVR", SOT23_6,
     {"1": "SHF_S", "3": "SHR_S", "6": "NF_OK", "4": "TRIP_SET_N", "5": "3V3_PERIPH", "2": "GND"}, role="U_SET",
     note="Draft7 (10): TRIP_SET_N low on any SHORT_N, or any NFAULT_N once armed")
C(s, "100nF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74LVC1G32", "SN74LVC1G32DBVR", SOT23_5,
     {"1": "K_BUF", "2": "DRV_HELD", "3": "GND", "4": "CLR_OR", "5": "3V3_PERIPH"}, role="U_CLR",
     lcsc="C10096", note="Draft7 (10): TRIP_CLR_N = (K_BUF OR DRV_HELD) AND MB_GT5: clears only once motor power is "
          "cut (bus < ~4.9 V, or chain dead and the hold over). Draft9 (stock): the 1G3208 is out, so this 1G32 makes "
          "CLR_OR and U_CLR_AND does the AND")
C(s, "100nF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74AUP1G74", "SN74AUP1G74DCUR", VSSOP8,
     {"1": "GND", "2": "GND", "3": "SHORT_OK", "4": "GND", "5": "SHORT_TRIP", "6": "TRIP_CLR_N", "7": "TRIP_PRE_N",
      "8": "3V3_PERIPH"}, lcsc="C140267 (LCSC 22815 in stock, 2026-12-23)", role="U_TRIP",
     note="Draft7 (10): short-trip latch, S-R from a D-FF. ~CLR overrides ~PRE (TI), but ~CLR is asserted only when "
          "DRV_SLEEP_EN is already low (bus < 12 V, or the hold over). Q = SHORT_TRIP (TCA9535), ~Q = SHORT_OK. "
          "Draft8 (S1): ~PRE = TRIP_SET_N AND POR_OK, so it powers up TRIPPED; a normal power-up clears it (~CLR low "
          "wins: Q low, ~Q high, TI SCES644D table 1). Draft9: POR_OK from a supervisor (U_POR)")
C(s, "100nF", "3V3_PERIPH", "GND")
# ---------------- Draft8 additions
# S1 / Draft9 (D8-S1): power-on window from a voltage supervisor on 3V3_PERIPH. POR_OK is low while PERIPH is below
#     2.79 V and for 12-28 ms after it recovers; it sets the latch (tripped). If motor power is cut (~CLR low) the
#     clear wins (Q low, ~Q high) and the latch ends cleared; if PERIPH comes up or dips mid-drive, it stays tripped
#     until motor power is cut. Any dip below ~2.75 V re-trips, well above where the AUP latch can lose its state.
R(s, "100k", "3V3_PERIPH", "POR_OK", role="R_POR_PU",
  note="Draft9: open-drain pull-up for U_POR (was R_POR, the Draft8 RC's resistor)")
skip(s, "C")   # Draft8 C1724 (C_POR), replaced by the supervisor
skip(s, "D")   # Draft8 D1704 (D_POR), replaced by the supervisor
part(s, "U", "Power_Supervisor:TPS3808DBV", "TPS3808G30DBVR", SOT23_6,
     {"1": "POR_OK", "2": "GND", "3": "3V3_PERIPH", "4": "NC", "5": "3V3_PERIPH", "6": "3V3_PERIPH"}, role="U_POR",
     lcsc="C189211 (LCSC 11371 in stock, 2026-12-23)",
     note="Draft9 (D8-S1, lead): TI TPS3808G30: VIT 2.79 V +-1.5 %, hysteresis 1 %, RESET held 12/20/28 ms after "
          "recovery (CT open), open-drain, active for VDD >= 0.8 V; 2.4 uA typ, on PERIPH: 0 parked. ~MR tied high "
          "(SRC TI SBVS050N)")
C(s, "100nF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74LVC1G08", "SN74LVC1G08DBVR", SOT23_5,
     {"1": "TRIP_SET_N", "2": "POR_OK", "3": "GND", "4": "TRIP_PRE_N", "5": "3V3_PERIPH"}, role="U_PRE_AND",
     note="Draft8 (S1): ~PRE = TRIP_SET_N AND POR_OK")
C(s, "100nF", "3V3_PERIPH", "GND")
skip(s, "D")  # Draft11: D1705 (BAT54) replaced by the open-drain FET pair Q_MDDS_OE1/Q_MDDS_OE2 (end of this sheet)
R(s, "1M", "SHORT_OK", "GND", role="R_SHORTOK_PD",
  note="Draft8 (lead change): SHORT_OK low while 3V3_PERIPH is off, for U_BRK_OK on always-on 3V3")
# ---------------- Draft9 additions
part(s, "U", "74xGxx:74LVC1G08", "SN74LVC1G08DBVR", SOT23_5,
     {"1": "CLR_OR", "2": "MB_GT5", "3": "GND", "4": "TRIP_CLR_N", "5": "3V3_PERIPH"}, role="U_CLR_AND",
     lcsc="C7666", note="Draft9 (stock): TRIP_CLR_N = CLR_OR AND MB_GT5 (with U_CLR, replaces the 1G3208)")
C(s, "100nF", "3V3_PERIPH", "GND")

# ---------------- Draft11 additions
# MDDS_OE_N is pulled low (buffers on) only through two N-FETs in series: Q_MDDS_OE1 from MDDS_EN (jumper MDDS30 AND
# no front board) and Q_MDDS_OE2 from PR_BOARD_PRESENT_N (no rear board). Open-drain: nothing can push 3V3_PERIPH into
# a dead 3V3_MOTOR through R_MDDS_OE_PU (the job the BAT54 did), and the low level is ~0 V (Rds x 33 uA).
LLFET(s, "MDDS_EN", "MDDS_OE_N", "MDDS_OE_S", role="Q_MDDS_OE1",
      note="Draft11: on only with the jumper in MDDS30 and no front power board (U_MDDS_OE)")
LLFET(s, "PR_BOARD_PRESENT_N", "MDDS_OE_S", "GND", role="Q_MDDS_OE2",
      note="Draft11: off while a rear power board pulls PR_BOARD_PRESENT_N low, or with PERIPH off")
R(s, "100k", "MDDS_EN", "GND", role="R_MDDS_EN_PD",
  note="Draft11: Q_MDDS_OE1 off while U_MDDS_OE is unpowered (PERIPH off): buffers disabled")
part(s, "U", "74xGxx:74LVC1G14", "SN74LVC1G14DBVR", SOT23_5,
     {"1": "NC", "2": "MDD_N", "3": "GND", "4": "MDD", "5": "3V3_PERIPH"}, role="U_JMP2",
     note="Draft11 (line merge): mode jumper bit MDD_N, Schmitt (was the second half of the 74LVC2G14 GW)")
C(s, "100nF", "3V3_PERIPH", "GND")

# ===================================================================== 18. drive ports
s = "p18"
# the drive-port table (spec Draft 7; the power board uses the same). Port nets are "PF_<name>" / "PR_<name>".
DRIVE_PORT = {1: "PWM_L", 2: "GND", 3: "PWM_R", 4: "GND", 5: "DIR_L", 6: "DIR_R", 7: "DRV_SLEEP_EN", 8: "GND",
              9: "VREF_L", 10: "VREF_R", 11: "GND", 12: "ISENSE_L", 13: "ISENSE_R", 14: "GND", 15: "TEMP",
              16: "REGEN_I", 17: "GND", 18: "NFAULT_N", 19: "SHORT_N", 20: "REGEN_N", 21: "GND", 22: "AT_LIM_N",
              23: "BOARD_PRESENT_N", 24: "REF_SENSE"}   # pin 24: REF_SENSE (lead + Firmware, 2026-12-23; was GND)
CONN(s, 3, ["ONB_N", "GND", "MDD_N"], PH % "1x03", role="J_MODE",
     note="Draft7 (8): 1-2 = 'On-board', 2-3 = 'MDDS30', none = both dead. CHANGE ONLY WITH POWER OFF. Draft8 (nit 10): "
          "an intermittent shunt coasts the robot with the brakes released until firmware reacts: field units use a "
          "retained (latching) shunt or a solder jumper (layout)")
R(s, "10k", "ONB_N", "3V3_PERIPH", note="Draft7 (8): pulled up from 3V3_PERIPH: nothing parked")
R(s, "10k", "MDD_N", "3V3_PERIPH")
R(s, "47k", "ONB_N", "ONB_SNS", role="R_ONB_SNS", note="Draft7 (Firmware): GPIO14's sense, 47k + 1 nF, link side")
C(s, "1nF", "ONB_SNS", "GND")
R(s, "4.7k", "PWM_L", "GND", role="R_PWML_PD", note="Draft7 (3, 8): bridge side of the links: PWM low = brake/stop")
R(s, "4.7k", "PWM_R", "GND", role="R_PWMR_PD")
for port in ("PF", "PR"):
    X = port[1]
    part(s, "U", "74xGxx:74LVC2G08", "SN74LVC2G08DCUR", VSSOP8,
         {"1": "PWM_L", "2": "DRV_RUN", "7": port + "_PWML_G", "5": "PWM_R", "6": "DRV_RUN", "3": port + "_PWMR_G",
          "4": "GND", "8": "3V3_PERIPH"}, role="U_PWM_" + X,
         note="Draft7 (8, 9): this port's own PWM copies, gated by DRV_RUN (chain AND bus good)")
    C(s, "100nF", "3V3_PERIPH", "GND")
    part(s, "U", "74xGxx:74LVC2G08", "SN74LVC2G08DCUR", VSSOP8,
         {"1": "DIR_L", "2": "BUS_GOOD_FAST", "7": port + "_DIRL_G", "5": "DIR_R", "6": "BUS_GOOD_FAST", "3": port + "_DIRR_G",
          "4": "GND", "8": "3V3_PERIPH"}, role="U_DIR_" + X,
         note="Draft7 (lead): DIR low whenever the bus is low (no current into an unpowered power board)")
    C(s, "100nF", "3V3_PERIPH", "GND")
    part(s, "U", "74xGxx:74LVC1G08", "SN74LVC1G08DBVR", SOT23_5,
         {"1": "DSE_INT", "2": "BUS_GOOD_FAST", "3": "GND", "4": port + "_DSE_G", "5": "3V3_PERIPH"}, role="U_DSE_" + X,
         note="Draft7 (8): this port's own DRV_SLEEP_EN buffer")
    C(s, "100nF", "3V3_PERIPH", "GND")
    for g, n in (("_PWML_G", "_PWM_L"), ("_PWMR_G", "_PWM_R"), ("_DIRL_G", "_DIR_L"), ("_DIRR_G", "_DIR_R"),
                 ("_DSE_G", "_DRV_SLEEP_EN")):
        R(s, "100R", port + g, port + n, note="Draft7 (8): series R on every output")
    R(s, "100k", port + "_DRV_SLEEP_EN", "GND", role="R_%s_DSE_PD" % port,
      note="Draft7 (8): DRV_SLEEP_EN path pull-down (the power board adds 10k)")
    for n in ("NFAULT_N", "SHORT_N", "REGEN_N", "BOARD_PRESENT_N"):
        R(s, "10k", port + "_" + n, "3V3_PERIPH", note="Draft7 (8): open-drain flag pull-up, awake only")
        C(s, "1nF", port + "_" + n, "GND")
    CONN_PINS = {str(k): ("GND" if v == "GND" else port + "_" + v) for k, v in DRIVE_PORT.items()}
    part(s, "J", "Connector_Generic:Conn_02x12_Top_Bottom", "Micro-Fit 3.0 2x12 (43045-2400)", MF24, CONN_PINS,
         role="J_PORT_" + X,
         note="Draft7 (8): %s power board. Molex numbering: row 1 = pins 1-12, row 2 = 13-24, as the power board "
              "(43045-2412 there). Pinout = the spec's drive-port table" % ("FRONT" if X == "F" else "REAR"))

# ---------------- Draft9 additions
R(s, "1M", "ONB_N", "GND", role="R_ONB_PD",
  note="Draft9 (Firmware): with PERIPH off the jumper bits' 10k pull-ups are unpowered: these hold P04/P05 low "
       "(not floating). They still can't show PERIPH is up: use PERIPH_OK (U504 P5)")
R(s, "1M", "MDD_N", "GND", role="R_MDD_PD")

# ---------------- Draft11 additions: pin 22 = AT_LIMIT_N from the power board (open-drain, Ioff-buffered, stretched
# >= ~30 ms: a DRV8701 chopping at its current limit). MDDS_TX drives the same pin only in MDDS30 mode (sheet 12).
for port in ("PF", "PR"):
    R(s, "10k", port + "_AT_LIM_N", "3V3_MOTOR", role="R_%s_ATL_PU" % port,
      note="H7Main (MDDS30 RX safe state, research 2026-12-25): pin-22 pull-up to 3V3_MOTOR (was 3V3_PERIPH). "
           "Live exactly while the motor bus is up, so in MDDS30 mode it holds the MDDS30's RX at UART idle (high) "
           "whenever the MDDS30 is powered, whatever PERIPH, the ESP32 or the buffer does. No path from pin 22 to "
           "3V3_PERIPH. On-board mode: AT_LIMIT_N reads LOW (ignore it) with the bus down (rule 15: gate on PERIPH_OK "
           "and BUS_GOOD_FAST). Place beside R_MDDS_%s." % ("F" if port == "PF" else "R"))
    R(s, "10k", port + "_AT_LIM_N", port + "_ATL", role="R_%s_ATL_S" % port,
      note="Draft11: series R to U504 P06/P07 and the module buffer. With the 100k pull-down there: HIGH = "
           "3.3 x 100/120 = 2.75 V (TCA9535 VIH 2.31 V), LOW <= 0.1 V + drop")
    C(s, "1nF", port + "_ATL", "GND", note="Draft11: 10 us RC against cable spikes; the flag is stretched >= 30 ms")

# ===================================================================== 19. TFT, ESP-Prog
s = "p19"
part(s, "U", "74xx:74LVC125", "SN74LVC125APWR", TSSOP14,
     {"1": "GND", "2": "TFT_SCK_E", "3": "TFT_SCK", "4": "GND", "5": "TFT_MOSI_E", "6": "TFT_MOSI",
      "10": "GND", "9": "TFT_CS_E", "8": "TFT_CS", "13": "GND", "12": "TFT_DC_E", "11": "TFT_DC", "7": "GND",
      "14": "3V3_PERIPH"}, lcsc="C7813 (LCSC 36095 in stock, 2026-12-23)", role="U_TFTBUF",
     note="Draft7 (14): Ioff buffers from 3V3_PERIPH: the ESP32 can't feed an unpowered panel")
C(s, "100nF", "3V3_PERIPH", "GND")
part(s, "U", "74xGxx:74LVC1G125", "SN74LVC1G125DBVR", SOT23_5,
     {"1": "GND", "2": "TFT_RST_E", "3": "GND", "4": "TFT_RST", "5": "3V3_PERIPH"}, role="U_TFTRST",
     note="Draft7 (14): TFT reset from U_EXP3 P3")
C(s, "100nF", "3V3_PERIPH", "GND")
R(s, "100k", "TFT_SCK_E", "GND", role="R_GPIO2_PD",
  note="Draft7 (14): GPIO2 strap: must be low or floating at boot for download mode. Pull-down only")
R(s, "100k", "TFT_MOSI_E", "GND", note="Draft7: GPIO23 defined through reset. GPIO15 and GPIO5: internal pulls only")
R(s, "100k", "TFT_BL", "GND", role="R_BL_PD", note="Backlight off by default")
LLFET(s, "TFT_BL", "BL_PG", "GND", role="Q_BL_DRV")
R(s, "100k", "BL_PG", "3V3_PERIPH")
PFET_SOT23(s, "AO3401A (Rds spec'd at Vgs -2.5 V)", "BL_PG", "TFT_BL_OUT", "3V3_PERIPH", role="Q_BL",
           lcsc="C15127 (LCSC 1127230 in stock, 2026-12-23)",
           note="Draft7 (14): backlight high-side switch from 3V3_PERIPH (panel BL current unknown)")
C(s, "10uF", "3V3_PERIPH", "GND", fp=C0805)
CONN(s, 8, ["3V3_PERIPH", "GND", "TFT_CS", "TFT_RST", "TFT_DC", "TFT_MOSI", "TFT_SCK", "TFT_BL_OUT"], PH % "1x08",
     role="J_TFT", lcsc="TO FIND (1x8 2.54 mm male pin header, vertical)",
     note="Cable only; don't plug the module on: its 40.1 x 67.2 mm board (LCDWiki outline) would cover J1101, J1902 and more. A 9-way F-F cable to the module; at the board end an 8-way housing: pin 9 (MISO) isn't used on J1901, and a 9-way housing would leave only about 0.14 mm to a housing on J1101. Draft7 (14, A9): SPI TFT, mode A. Check the module has no SCK pull-up (GPIO2 strap). 2026-12-30 "
          "(Wags, Owner approved; Firmware agreed): the generic SPI-display order 1 3V3_PERIPH, 2 GND, 3 CS, 4 RST, "
          "5 DC, 6 MOSI, 7 SCK, 8 BL (was 3V3, GND, SCK, MOSI, CS, DC, RST, BL). Pin 9 of that order is NC here, and a "
          "1x9 doesn't fit between J1902 and J1101 without moving one of them (0.66 mm short): the header stays 1x8 "
          "(BUILDER, for the lead to confirm); a 9-pin module's pin 9 (MISO, unused) overhangs toward J1101. Pin 1 is "
          "3.3 V. J1 WARNING: an MSP2202-type module has a J1 link: open = 5 V in, shorted = 3.3 V in. J2105 feeds 5 V, so the module's J1 must be OPEN; J1901 feeds 3.3 V, so J1 must be SHORTED. A module set up for one header must not go on the other: a J1-shorted module on J2105 puts 5 V on its 3.3 V rail (ILI9341, SD card, LEDs). ESP32 side unchanged")
part(s, "J", "Connector_Generic:Conn_02x03_Odd_Even", "ESP-Prog 2x3", PH % "2x03",
     {"1": "ESP_EN", "2": "NC", "3": "U0RXD", "4": "GND", "5": "U0TXD", "6": "ESP_IO0"}, dnp=True, role="J_ESPPROG",
     note="Draft7 (19): Espressif ESP-Prog program header: 1 EN, 2 VDD (NOT connected), 3 TXD (-> U0RXD), 4 GND, "
          "5 RXD (<- U0TXD), 6 IO0. Pinout from Espressif's ESP-Prog guide: TO VERIFY. No ESP32 JTAG. "
          "Don't use it with USB plugged in (U_RXBUF_CH also drives U0RXD)")

# ---------------------------------------------------------------- power flags
# Nets fed only through passive parts (connector, fuse, FET, inductor, bead) get a PWR_FLAG.
# ===================================================================== 20. wheel-speed inputs (Draft11)
# Owner via Wags: four wheel speed sensors reading a tone ring (teeth = a firmware setting). Design rate 1 kHz per
# channel (4.5 m/s, 15 cm wheel, 100 teeth = ~950 Hz). Default sensor: Allegro ATS667LSGTN-T Hall gear-tooth IC at
# 5 V (open-collector, 4-24 V, 12 mA max, ~12 kHz: Allegro-ATS667.pdf p2-p4). Option: an LJ12A3-4-Z/BX inductive
# NPN sensor at ~11 V (link out; 6-36 V, 400 Hz only). Each channel: its own LDO (current limit 51-200 mA and thermal
# shutdown, TI-TPS7A4001.pdf p5), so a cable short drops only that channel. All supplies switch with PERIPH_EN.
s = "p20"
DGN8 = "Package_SO:Texas_DGN0008B_VSSOP-8-1EP_3x3mm_P0.65mm_EP2x3mm_Mask1.88x1.98mm_ThermalVias"
# SENS_VIN: PACK_PROT through a 1 A fuse and a P-FET high-side switch from PERIPH_EN (a copy of Q_PS, sheet 4)
part(s, "F", "Device:Polyfuse", "PTC 1.1A 48V", F1812, {"1": "PACK_PROT", "2": "SENS_FUSED"}, role="F_SENS",
     lcsc="C19723490 (LUTE 1812L110/48QR: 1.1 A hold, 2.2 A trip, 48 V; 34,920 in stock, 2026-12-23; listing figures)",
     note="Draft12 (checker nit 5): a 48 V PTC (was an unspecified 1812 '1A'). Each channel's own PTC now stops a "
          "cable short, so this one is the backstop for SENS_VIN itself")
PFET_SOT23(s, "P-FET 60V SOT-23 (e.g. ZXMP6A13F)", "SV_G", "SENS_VIN", "SENS_FUSED", role="Q_SENS",
           note="Draft11: wheel-sensor supply switch, on with PERIPH_EN: zero parked current")
R(s, "1M", "SV_G", "SENS_FUSED", note="Draft11: Q_SENS off by default")
DZ(s, "BZT52C15", "SV_G", "SENS_FUSED", note="Draft11: Vgs clamp 15 V")
R(s, "1M", "SV_G", "SV_DRV")
LLFET(s, "PERIPH_EN", "SV_DRV", "GND", role="Q_SENS_DRV", note="Draft11: on from PERIPH_EN (100k pull-down, sheet 2)")
C(s, "1uF 100V", "SENS_VIN", "GND", fp=C1206)
for n in (1, 2, 3, 4):
    w = "WS%d" % n
    # per-channel LDO: TPS7A4001 (project uses KiCad's pin-identical TPS7A4101DGN symbol: 1 OUT, 2 FB, 4 GND, 5 EN,
    # 8 IN, 9 pad; 3/6/7 NC, TI-TPS7A4001.pdf p3). EN tied to IN, so EN <= VIN always (p5 abs max).
    part(s, "U", "Regulator_Linear:TPS7A4101DGN", "TPS7A4001DGNR", DGN8,
         {"1": w + "_LDO", "2": w + "_FB", "3": "NC", "4": "GND", "5": "SENS_VIN", "6": "NC", "7": "NC",
          "8": "SENS_VIN", "9": "GND"}, role="U_%s_LDO" % w,
         note="Draft11: sensor %d supply. VOUT = 1.173 V x (1 + R1/20k): 5.16 V with JP_%s_5V fitted (R1 = 68k), "
              "11.0 V with it open (R1 = 168k). ILIM 51-200 mA, thermal shutdown (TI-TPS7A4001.pdf p5)" % (n, w))
    C(s, "100nF 100V", "SENS_VIN", "GND", fp=C0805)
    C(s, "4.7uF 100V", w + "_LDO", "GND", fp=C1210,
      note="Draft11: COUT >= 4.7 uF (TI-TPS7A4001.pdf p1); 100 V part, so little DC-bias loss at 11 V (TO VERIFY)")
    R(s, "100k", w + "_LDO", w + "_FBT", role="R_%s_FB11" % w, note="Draft11: shorted by JP_%s_5V for 5 V" % w)
    part(s, "R", "Device:R", "0R", R0603, {"1": w + "_LDO", "2": w + "_FBT"}, role="JP_%s_5V" % w,
         note="Draft11: FITTED = 5.16 V (Hall IC, the default); REMOVE for 11.0 V (inductive sensor). A wrong "
              "setting is safe: the ATS667 takes 24 V, an inductive sensor just stays off at 5 V")
    R(s, "68k", w + "_FBT", w + "_FB")
    R(s, "20k 1%", w + "_FB", "GND")
    # conditioning: pull-up to the channel's own supply, divider + RC, 5.1 V clamp, Schmitt on 3V3_PERIPH
    R(s, "10k", w + "_SIG", w + "_PWR", role="R_%s_PU" % w,
      note="Draft11: open-collector pull-up to the sensor's own rail (no path into 3V3 or 3V3_PERIPH)")
    R(s, "10k", w + "_SIG", w + "_F", role="R_%s_S" % w,
      note="Draft11: series R; 24 V on the signal pin: (24 - 5.1) / 10k = 1.9 mA into the clamp, 36 mW")
    R(s, "22k", w + "_F", "GND", role="R_%s_D" % w,
      note="Draft11: divider: 5.16 V rail -> 2.70 V high (VT+ max 2.22 V at 3.6 V). Inductive sensor on 11 V: fit 22k for R_%s_S too (its residual can reach 2 V; design_calcs.py)" % w)
    C(s, "1nF", w + "_F", "GND", role="C_%s_F" % w,
      note="Draft11: RC corner 15 kHz (sensor off, 10.5k) / 23 kHz (on, 6.9k): 15x the 1 kHz design rate")
    DZ(s, "BZT52C5V1 (IR at 3.3 V TO VERIFY)", "GND", w + "_F", role="DZ_%s" % w,
       note="Draft11: holds the Schmitt input <= 5.4 V (11 V rail, or 24 V miswired); LVC inputs take 5.5 V")
    part(s, "U", "74xGxx:74LVC1G14", "SN74LVC1G14DBVR", SOT23_5,
         {"1": "NC", "2": w + "_F", "3": "GND", "4": w, "5": "3V3_PERIPH"}, role="U_%s_SCH" % w,
         note="Draft11: Schmitt, 3V3_PERIPH: Ioff, so an unpowered gate neither loads its input nor back-feeds")
    C(s, "100nF", "3V3_PERIPH", "GND")
    R(s, "1k", w, w + "_E", role="R_%s_E" % w, note="Draft11: series R to the ESP32 pin")
    R(s, "100k", w + "_E", "GND", role="R_%s_PD" % w,
      note="Draft11: GPIO side LOW with PERIPH off (Schmitt unpowered), never floating")
    CONN(s, 4, [w + "_PWR", w + "_SIG", "NC", "GND"], MF4, role="J_%s" % w,
         note="Draft11: wheel sensor %d. 1 PWR (5.16 / 11.0 V), 2 SIG (open-collector), 3 spare (second sensor "
              "later), 4 GND. Same order as the ATS667 (1 VCC, 2 VOUT, 3 TEST, 4 GND; Allegro-ATS667.pdf p2)" % n)

# Draft12: the per-channel additions, after the Draft11 loop so every Draft11 designator keeps its part
for n in (1, 2, 3, 4):
    w = "WS%d" % n
    # Draft12 (checker S1, lead): OUT may not rise above IN (TI-TPS7A4001.pdf abs max OUT - IN <= 0.3 V) when PERIPH
    # turns off and SENS_VIN falls faster than the 4.7 uF output: a Schottky dumps it into SENS_VIN
    D(s, "BAT41ZFILM (100V Schottky)", w + "_LDO", "SENS_VIN", role="D_%s_RV" % w,
      lcsc="C222251 (ST BAT41ZFILM: 100 V, IR 0.1 uA at 50 V 25 C, VF ~0.30 V at 0.1 mA: ST-BAT41.pdf p2-p3; 4,327 in stock)",
      note="Draft12: holds OUT <= IN + ~0.3 V at power-down. Reverse-biased ~18-24 V when on: 0.1 uA at 25 C, "
           "20 uA max at 100 C (ST-BAT41.pdf Table 3, VR 50 V; Draft12c), vs ~59 uA of feedback-divider load")
    # Draft12 (checker S2, lead): a PTC per channel between the LDO and the port
    part(s, "F", "Device:Polyfuse", "PTC 30mA hold 36V", F0603, {"1": w + "_LDO", "2": w + "_PWR"},
         role="F_%s" % w,
         lcsc="C3762327 (Littelfuse 0603L003/36YR: Ihold 30 mA, Itrip 90 mA at 20 C, 36 V, 1.0 s max at 0.20 A; "
              "Ihold 23.4 mA at 50 C, 14.8 mA at 85 C: Littelfuse-0603L-viaLCSC.pdf p1-p2; 3,508 in stock)",
         note="Draft12c: carries <= ~7 mA (ZF GS100502: 3 mA typ, 6 mA max supply, ZF-GS1005-GS1007-viaFarnell.pdf "
              "p1, + 1.1 mA pull-up sink) or ~12 mA with the 2.2k fitted: under the 14.8 mA hold at 85 C. Trips "
              "into a cable short when the LDO limits at >= 90 mA. Placed on the LDO's OUT copper so the LDO's own heat "
              "trips it below 90 mA (bench-verify). Tripped it sees <= 11 V")
    R(s, "2.2k", w + "_SIG", w + "_PWR", dnp=True, role="R_%s_PU2" % w,
      note="Draft12 (lead): bench option in parallel with R_%s_PU, for a sensor that wants ~1.8-2.2k (ZF GS100502). "
           "Fit only if the bench needs it, and then fit DZ_%s_PWR too: 24 V on SIG with it fitted pushes "
           "(24 - 11) / 1.8k = 7.2 mA back into %s_PWR, more than the ZF's 6 mA can absorb" % (w, w, w))

# Draft12c (checker nit, lead): a DNP 15 V clamp per port, fitted with the 2.2k bench pull-up
for n in (1, 2, 3, 4):
    w = "WS%d" % n
    DZ("p20", "BZT52C15", "GND", w + "_PWR", dnp=True, role="DZ_%s_PWR" % w,
       lcsc="C177014 (Diodes BZT52C15-7-F, as D101)",
       note="Draft12c: fit with R_%s_PU2 (2.2k), on the 11 V setting only. Holds %s_PWR at ~15 V if 24 V reaches "
            "SIG: LDO FB then sees 15 x 20k / 188k = 1.6 V (< 2 V abs max); up to ~90 mW if the sensor draws nothing. On the 5 V setting it would not "
            "protect FB (15 x 20k / 88k = 3.4 V): don't fit the 2.2k there" % (w, w))
# Draft12c (lead): the chain-closed signal into the module for the H7's TIM1/TIM8 hardware breaks
R("p15", "330R", "KBUF_B", "M_KBUF", role="R_MOD_KBUF",
  note="Draft12c: series R on the module line, like every other (K_BUF via U_MODBUF4 channel 3 to J1501 pin 37)")
for _p in PARTS:
    if _p["role"] == "J_MODULE":
        _p["pins"]["37"] = "M_KBUF"
# H7Main (Firmware, 2026-12-26): PERIPH_OK to the M4 on J1501 pin 38 (U504 stays on the ESP32's I2C)
R("p15", "330R", "PERIPHOK_B", "M_PERIPH_OK", role="R_MOD_PERIPH_OK",
  note="H7Main: series R on the module line, like every other (PERIPH_OK via U_MODBUF4 channel 4 to J1501 pin 38)")
# H7Main (Firmware, 2026-12-26): K1_ALLOW, the M4's dedicated drop-K1 line on J1501 pin 39. A logic-level FET in series
# at the bottom of K1's coil chain (K1_COIL_LO -> Q_WDT -> Q_STR -> Q_CHG -> Q_K1_ALLOW -> GND; ChargerFallback 2026-12-30:
# Q_CHG DNP, bridged by JP_CHG_Q as built) conducts only while the
# M4 actively drives pin 39 high. A 100k pull-down means a floating, broken, reset or unpowered line drops K1. It can
# only open the coil path, never hold K1 in (the coil's only supply is STOP_RET); re-arming still needs a Start edge.
R("p15", "330R", "M_K1_ALLOW", "K1A_H7", role="R_MOD_K1_ALLOW",
  note="H7Main: series R on the module line (out of the module), like every other. MainBoardNucleo: then LNK_KALLOW_B "
       "to the gate")
PROP = "CHARGER DETECT (H7Main; checker 2026-12-26: keep): "
# H7Main (Wags, 2026-12-26): CHARGER DETECT THAT FAILS SAFE (checker 2026-12-26: keep). An end-of-line resistor
# (68k, off-board, in the robot's XLR charge socket, pin 3 to pack negative) makes the inhibit line three-state at
# CHG_INH_N: charger in ~0.4 V, unplugged ~1.8 V (mid), open wire ~3.2 V (R802). A window comparator on always-on
# 3V3 gives CHG_OK = "unplugged and wire intact". ChargerSoftware (Owner, 2026-12-30): as built U801 is CHG_OK's only
# reader that acts (CHARGER_PRESENT, so U504 P12 and M_CHG on J1504.27 / CN9-27, PD1, to firmware); Q_CHG/R_CHG_PD are DNP and U_SCHMITT B's
# CHG_OK_BUF stops at JP_CHG_AND's bridged-away pad (ChargerFallback: the documented hardware fallback). An open
# wire still reads exactly like "charger in" on CHARGER_PRESENT, unless JP_CHG_OVR is bridged.
# CHG_WIRE_OK (LOW = open wire) is the diagnostic bit on U504 P13. Thresholds 0.286 / 0.714 x 3V3 (design_calcs.py).
R("p8", "1M", "3V3", "CHG_VHI", role="R_CHG_W_TOP", note=PROP + "window divider top: CHG_VHI = 0.714 x 3V3")
R("p8", "1.5M 0.1%", "CHG_VHI", "CHG_VLO", fp=R0805, role="R_CHG_W_MID", note=PROP + "window divider middle")
R("p8", "1M", "CHG_VLO", "GND", role="R_CHG_W_BOT", note=PROP + "window divider bottom: CHG_VLO = 0.286 x 3V3")
part("p8", "U", "Comparator:TLV7031DBV", "TLV7031DBVR", SOT23_5,
     {"5": "3V3", "2": "GND", "3": "CHG_INH_N", "4": "CHG_VLO", "1": "CHG_NOT_IN"}, role="U_CHG_WLO",
     note=PROP + "HIGH = above the low threshold = no charger. Always-on 3V3, 335 nA typ (TI SLVSE13J p.8)")
C("p8", "100nF", "3V3", "GND")
part("p8", "U", "Comparator:TLV7031DBV", "TLV7031DBVR", SOT23_5,
     {"5": "3V3", "2": "GND", "3": "CHG_VHI", "4": "CHG_INH_N", "1": "CHG_WIRE_OK"}, role="U_CHG_WHI",
     note=PROP + "HIGH = below the high threshold = inhibit wire and end-of-line resistor intact. Also U504 P13")
C("p8", "100nF", "3V3", "GND")
part("p8", "U", "74xGxx:74LVC1G11", "SN74LVC1G11DBVR", SOT23_6,
     {"1": "CHG_NOT_IN", "3": "CHG_WIRE_OK", "6": "3V3", "2": "GND", "4": "CHG_OK", "5": "3V3"}, role="U_CHG_OK",
     note=PROP + "CHG_OK = no charger AND wire intact. As built read by U801 (firmware's CHARGER_PRESENT); also DNP Q_CHG, "
                 "R_CHG_PD and U_SCHMITT B for the ChargerFallback build")
C("p8", "100nF", "3V3", "GND")
# ChargerSoftware (Owner, 2026-12-30): the charger lockout is firmware-only; this is its zero-cost field override. An OPEN
# 3-pad solder jumper (copper only, no part, no BOM line): pad 1 CHARGER_PRESENT, pad 2 (middle) GND, pad 3 CHG_OVR_N
# (U504 P14, R_CHG_OVR_PU). One solder blob across all three forces CHARGER_PRESENT to "no charger" downstream of U801 and
# R803, so U504 P12 and the M4's copy (LNK_CHG_B -> U1502 -> M_CHG) both read it, and P14 tells firmware. Bridged, U801
# drives 3.3 V / 10k = 0.33 mA into it through R803 (fine). "Override is always override" (Owner): no re-arm refusal.
JP_FP = "Jumper:SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm"
part("p8", "JP", "Jumper:SolderJumper_3_Open", "CHG OVR", JP_FP,
     {"1": "CHARGER_PRESENT", "2": "GND", "3": "CHG_OVR_N"}, role="JP_CHG_OVR",
     lcsc="none (solder jumper: copper only, no part, not in the BOM)",
     note="ChargerSoftware (Owner, 2026-12-30): OPEN; bridge all three pads with one blob for a field override (charger "
          "reads 'no charger', U504 P14 reads LOW). SILKSCREEN beside it: 'CHG OVR: bridge = no charger'. Place near U504 "
          "pins 15-17 (P12, P13, P14) or R803")
PARTS[-1]["nobom"] = True
# Draft12b (lead, S4): the second half of 1.65M, added here so every earlier designator keeps its part
R("p7", "150k 0.1%", "PW_TAP_M", "GND", role="R_PW_TAP_B2",
  lcsc="C326734 (YAGEO RT0603BRD07150KL, 25 ppm; 134,540 in stock, 2026-12-23)",
  note="Draft12b: with R_PW_TAP_B 1.5M = 1.65M 0.1 %: PW_TAP = 0.623 x K_BUF")
# H7Main (checker fix 1): the K1_ALLOW parts sit below the Draft12b line so R778 stays the 150k 0.1 % tap
R("p7", "100k", "K1_ALLOW", "GND", role="R_K1_ALLOW_PD",
  note="H7Main: pull to DROP: an open, unpowered or resetting M4 line turns Q_K1_ALLOW off, so K1 can't hold. If "
       "this part is open the gate may float: not detected (README layer table; firmware proof-test, rule 18)")
NFET("p7", LL_NFET, "K1_ALLOW", "K1_Q4", "GND", lib="Transistor_FET:Q_NMOS_GSD", role="Q_K1_ALLOW",
     note="H7Main: in series in K1's coil path below Q_CHG (ChargerFallback 2026-12-30: drain on K1_Q4; Q_CHG is DNP "
          "and JP_CHG_Q bridges K1_Q3-K1_Q4 as built). Firmware refuses to arm with a charger in by holding this gate low; on only while the M4 drives M_K1_ALLOW high (J1505.33 = Zio CN10-33, PE0; logical J1501 pin 39). 21-28 mA "
          "coil. MainBoardNucleo fix 2 (re-check section 2): the Q_WDT / Q_STR / Q_CHG 60 V logic-level line (was "
          "BSS138, RDS(on) specified only at 4.5 V), RDS(on) guaranteed at VGS 2.5 V with ~3.29 V on the gate. Never the "
          "2N7002 line (C8545, VGS(th) up to 2.5 V) and never a 30 V part")
# ChargerFallback (Owner via Wags, 2026-12-30): two NORMALLY BRIDGED solder jumpers (copper only, no BOM line) make the
# board software-only as fabricated while keeping the old hardware charger gate one cut-and-fit away.
part("p7", "JP", "Jumper:SolderJumper_2_Bridged", "CHG Q BYPASS", "Jumper:SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm",
     {"1": "K1_Q3", "2": "K1_Q4"}, role="JP_CHG_Q",
     lcsc="none (solder jumper: copper only, no part, not in the BOM)",
     note="ChargerFallback: BRIDGED as fabricated: shorts DNP Q_CHG's drain-source, so K1's chain is Q_WDT -> Q_STR -> "
          "Q_K1_ALLOW. FALLBACK: cut the bridge, fit Q_CHG and R_CHG_PD. SILK: 'CUT + FIT Q704 = HW CHG LOCK'. Place "
          "beside Q704")
PARTS[-1]["nobom"] = True
part("p7", "JP", "Jumper:SolderJumper_3_Bridged12", "CHG START SEL", "Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm",
     {"1": "3V3", "2": "START_CHG_SEL", "3": "CHG_OK_BUF"}, role="JP_CHG_AND",
     lcsc="none (solder jumper: copper only, no part, not in the BOM)",
     note="ChargerFallback: BRIDGED 1-2 as fabricated: U_AND's third input on 3V3 (no charger in the Start AND). "
          "FALLBACK: cut 1-2, bridge 2-3 (centre to CHG_OK_BUF, U_SCHMITT B). SILK: '3V3 | AND | CHG'. Place by U702")
PARTS[-1]["nobom"] = True
skip("p7", "R")   # MainBoardNucleo fix pass: R780 (LNK_KALLOW_A) is now the A side of R781's 3-pad
# H7Main (checker fix 5): the rest of U1201's output network, added here so every earlier designator keeps its part
R("p12", "1R", "3V3_MOTOR", "3V3M_ESR", role="R_3V3M_ESR",
  note="H7Main (checker fix 5): series ESR for the LM2936's MLCC output caps, 0.5-1 ohm as TI advises (SNOSC48O "
       "§8.2.2.2 p.15). LCSC code TO FIND (UNI-ROYAL 0603 1 ohm)")
C("p12", "22uF 10V", "3V3M_ESR", "GND", fp=C1210, note="H7Main (checker fix 5): second of the two ESR-damped output caps")
# ======================================================================= MainBoardNucleo (2026-12-26)
for _p in PARTS:   # MainBoardNucleo (Firmware): the silkscreen rule on the mode links not built through mode_note()
    if (_p["role"].startswith(("LNK_", "LNK3_")) or _p["role"] in ("R_HB_A", "R_HB_B")) and "POWER OFF" not in _p["note"]:
        _p["note"] += ". SILKSCREEN: MODE LINK, CHANGE ONLY WITH POWER OFF"
# Zio socket map (UM2408 Rev 6 Table 17 p.38-41; Research/2026-12-26-NucleoPinMap-V2.md, V2.1 + Firmware's agreement;
# V2.2, 2026-12-30: PC11 (CN8-8) = SPI3_MISO, PG6 (CN10-13) = SD card CS, PF11 (CN9-11) free. PC11 was avoided as a
# bootloader push-pull MISO; Firmware agreed 12-30 that the bootloader can't start here, with BOOT0 unwired (morpho
# only) and the option bytes unset. PG6 is free on the Nucleo (UM2408 Table 17 p.41; USB power enable is PD10)).
# V2.3, 2026-12-30 (Owner via Wags, 12:36; Firmware): display DC = PF11 (CN9-11), RST = PC7 (CN7-11, D21). PE4 (CN9-16)
# and PE3 (CN9-22) back to NC: port E is reserved for the M4 and the safety lines. CN9-11 = PF11 through SB40 (on,
# default). SB39 must stay off (default); fitted, it puts PB8 (CAN RX, CN7-2) on CN9-11 against display DC (UM2408 Rev 6, Arduino I2C option).
# V2.4, 2027-01-01 (MainBoardPinSwap; Research/2027-01-01-NucleoBackPowerAndPinRatings.md and its check; WAITS for the
# Owner's yes via Wags and Firmware's agreement): M_PACK and display DC swap. M_PACK = PF11 (CN9-11, FT_a, ADC1_INP2:
# no diode to VDD, RM0399 Rev 5 Fig. 77), so the pack divider can't inject into an unpowered H7; display DC = PB1
# (CN9-7, TT_a; a GPIO output into a module input). CN9-11 = PF11 through SB40 and CN9-7 = PB1, the Zio defaults
# (UM2408 Rev 6 §7.15, Figure 17). SB39 must stay off (default); fitted, it puts PB8 (CAN RX, CN7-2) onto the pack
# divider on CN9-11 (a wrong pack reading on the H7 and the ESP32's GPIO36, and no CAN RX).
# "NC" = socket contact left unconnected on purpose (reason in ZIO_NC).
ZIO = {
    "CN7": {1: "M_PWM_R", 2: "N_CAN_RX", 3: "N_PB15", 4: "N_CAN_TX", 5: "NC", 6: "NC", 7: "N_BUMP2", 8: "GND",
            9: "N_PA15", 10: "M_ATL_R", 11: "N_DISP_RST", 12: "NC", 13: "N_ENC1_B", 14: "NC", 15: "NC", 16: "M_RB_L",
            17: "N_DISP_CS", 18: "M_RB_R", 19: "N_ENC1_A", 20: "NC"},
    "CN8": {1: "NC", 3: "NC", 5: "M_NRST", 7: "MOD_3V3", 9: "NC", 11: "GND", 13: "GND", 15: "NUC_VIN",
            2: "N_PWM3", 4: "N_PWM4", 6: "N_DISP_SCK", 8: "N_SPI3_MISO", 10: "N_UARTB_TX", 12: "N_UARTB_RX", 14: "NC", 16: "NC"},
    "CN9": {1: "N_PWM2", 3: "M_MB", 5: "NC", 7: "N_DISP_DC", 9: "NC", 11: "M_PACK", 13: "NC", 15: "NC", 17: "NC",
            19: "N_I2C4_SCL", 21: "N_I2C4_SDA", 23: "GND", 25: "M_START", 27: "M_CHG", 29: "NC",
            2: "M_PERIPH_OK", 4: "N_UARTA_RX", 6: "N_UARTA_TX", 8: "M_STRAP", 10: "M_MODE", 12: "GND", 14: "N_BUMP1",
            16: "NC", 18: "M_WS4", 20: "M_KBUF", 22: "NC", 24: "M_WS2", 26: "N_PWM1", 28: "M_WS3", 30: "NC"},
    "CN10": {1: "NC", 3: "NC", 5: "GND", 7: "N_DISP_BL", 9: "M_ATL_F", 11: "NC", 13: "N_SD_CS", 15: "N_DISP_MOSI",
             17: "GND", 19: "N_ENC2_B", 21: "N_ENC2_A", 23: "M_HB", 25: "NC", 27: "GND", 29: "M_WS1", 31: "NC",
             33: "M_K1_ALLOW", 2: "NC", 4: "M_KBUF", 6: "M_CS", 8: "M_MOSI", 10: "M_MISO", 12: "N_RELAY_EN",
             14: "M_SCL", 16: "M_SDA", 18: "M_PWM_L", 20: "NC", 22: "GND", 24: "NC", 26: "M_SCK", 28: "NC", 30: "NC",
             32: "N_I2C2_SCL", 34: "N_I2C2_SDA"},
}
ZIO_NC = {
    ("CN7", 5): "PB13 D18: NC by default on the Nucleo (RMII_TXD1)", ("CN7", 6): "AREF: not used",
    ("CN7", 12): "PA6 D12: bootloader push-pull MISO, avoided",
    ("CN7", 14): "PB5 D11: unrouted duplicate (PB5 = encoder 1 B on CN7-13)", ("CN7", 15): "PB3 D23: SWO, avoided",
    ("CN7", 20): "PG9 D8: SMPS enable on the Nucleo, avoided",
    ("CN8", 1): "NC on the Nucleo", ("CN8", 3): "IOREF: not used",
    ("CN8", 9): "5V: a two-way Nucleo rail. NEVER connect it to our rails",
    ("CN8", 14): "PG10 D49: SMPS pin, avoided",
    ("CN8", 16): "PG8 D50: SMPS pin, avoided",
    ("CN9", 5): "PC3_C A2: free", ("CN9", 9): "PC2_C A4 (SB69 on, SB62 off by default; UM2408 Rev 6 Table 16): free",
    ("CN9", 16): "PE4 D57: NC (was display DC): port E is reserved for the M4 and the safety lines (Owner, 12-30)",
    ("CN9", 22): "PE3 D60: NC (was display RST): port E is reserved for the M4 and the safety lines (Owner, 12-30)",
    ("CN9", 13): "PB2 D72: NC by default (PB2 = display MOSI on CN10-15)", ("CN9", 15): "PE9 D71: TT pin, left unrouted",
    ("CN9", 17): "PB5 D70: NC by default", ("CN9", 29): "PB14 D65: red LED, avoided",
    ("CN9", 30): "PD10 D64: NC by default (USB power-switch enable)",
    ("CN10", 1): "VDDA: not used", ("CN10", 3): "AGND: not used (left to the Nucleo)",
    ("CN10", 11): "PA2 A8: NC by default (RMII_MDIO)", ("CN10", 25): "PE2 D31: unrouted duplicate (PE2 = bumper 1 on CN9-14)",
    ("CN10", 31): "PB0 D33: green LED, avoided", ("CN10", 2): "PG12 D7: SMPS power-good, avoided",
    ("CN10", 20): "PE7 D41: free", ("CN10", 24): "PE10 D40: free (V2.1)",
    ("CN10", 28): "PE6 D38: unrouted duplicate (PE6 = K_BUF on CN9-20)", ("CN10", 30): "PE15 D37: free (AT_LIMIT rear stays on PA5)",
}
for _cn, _pins in ZIO.items():
    for _k, _n in _pins.items():
        assert (_n == "NC") == ((_cn, _k) in ZIO_NC), (_cn, _k)
# logical J1501 pin -> (role, pin) of the Zio contact carrying that net (check_netlist uses it)
MODULE_PINS[37] = "M_KBUF"
MODULE_TO_ZIO = {}
for _k, _n in MODULE_PINS.items():
    for _cn, _pins in ZIO.items():
        for _zk, _zn in sorted(_pins.items()):
            if _zn == _n and _n not in ("GND", "NC") and _k not in MODULE_TO_ZIO:
                MODULE_TO_ZIO[_k] = ("J_" + _cn, str(_zk))
_SOCK = {"CN7": (10, "2x10"), "CN8": (8, "2x08"), "CN9": (15, "2x15"), "CN10": (17, "2x17")}
for _cn in ("CN7", "CN8", "CN9", "CN10"):
    _rows, _sz = _SOCK[_cn]
    part("p15", "J", "Connector_Generic:Conn_02x%02d_Odd_Even" % _rows,
         "%s 2.54 mm female socket, THT, 8.5 mm (Nucleo Zio %s)" % (_sz.replace("x0", "x"), _cn),
         "RobotBoardV1:NucleoZio_Socket_%s_P2.54mm" % _sz,   # MainBoardPlacement: KiCad's PinSocket mirrored in x
         {str(k): v for k, v in ZIO[_cn].items()}, role="J_" + _cn,
         lcsc="HAND-FIT: the Owner buys and solders it (placement study option b)",
         note="MainBoardNucleo: the NUCLEO-H755ZI-Q's Zio %s (male pins on its underside) plugs in here. Odd/even = the "
              "two columns as UM2408 Table 17 numbers them, seen from the top. MainBoardPlacement: footprint "
              "RobotBoardV1:NucleoZio_Socket (KiCad's PinSocket mirrored in x, so pad n sits under Zio pin n with the "
              "Nucleo top-up); position from Research/2026-12-28-ZioPositionsFromUM2408.md (measured from UM2408 Fig. 5): "
              "TO CONFIRM against ST's MB1363 CAD or the real Nucleo before ordering. Unused contacts unconnected" % _cn)
# MainBoardPlacement fix pass 2 (checker nit 11): the Nucleo's holes and outline (H1503) are a board-only footprint now,
# like the MH holes and fiducials: build_layout.py adds RobotBoardV1:NucleoH755ZIQ_Holes_M2.5 itself. No symbol, so no
# dummy pin and no parity warning. (Was a MountingHole_Pad symbol with one NC pin.)
R("p15", "100k", "M_CHG", "MOD_3V3", role="R_MCHG_PU",
  note="MainBoardNucleo (pin map, Wags): PD1 pulled to 'charger in' at the Nucleo side of the 330R: an open line reads HIGH")
R("p15", "100k", "M_KBUF", "GND", role="R_MKBUF_PD",
  note="MainBoardNucleo (pin map): PE6/PA8 pulled down at the Nucleo side: an open line means break")
LINK3("p7", "KALLOW", "0R", "3V3", "K1_ALLOW", "K1A_H7", "LNK_KALLOW_A", "LNK_KALLOW_B",
      note="Q_K1_ALLOW's gate: A = a fixed allow level (3V3; mode A drops K1 through the heartbeat and the chain "
           "watchdog only; 33 uA into R779), B = the M4's K1_ALLOW (PE0, CN10-33, through R1568 330R). With no 0R "
           "fitted, R779 holds 'drop'")

# ---------------- sheet 21: Nucleo power and I/O
s = "p21"
# 7.5 V for the Nucleo's VIN (UM2408 Table 5 p.19: 7-11 V, JP2 on 3-4; about 450 mA in at 7-9 V)
LMR36520(s, "MOD_VIN", "MOD_VIN", "NVB_FB", "NVB_VCC", "NVB_BOOT", "NVB_SW", role="U_NUCVIN_BUCK")
C(s, "4.7uF 100V", "MOD_VIN", "GND", fp=C1210)
C(s, "220nF 100V X7R", "MOD_VIN", "GND", fp=C1206, note="Fix pass (nit N2): TI's 220 nF 100 V X7R at VIN")
C(s, "100nF", "NVB_BOOT", "NVB_SW")
C(s, "1uF", "NVB_VCC", "GND")
L(s, "22uH 3A", "NVB_SW", "NUC_VIN", lcsc="TO FIND (Bourns SRN6045TA-220M)",
  note="Fix pass (nit N1): 22 uH (was 15): ripple 0.64 A p-p at 29.4 V in, K = 0.32 (TI 20-40 %). Bourns SRN6045TA-220M: "
       "Isat 3.3 A, Irms 2.3 A (Bourns-SRN6045TA.pdf p.1) >= the 2.8 A low-side limit max (SNVSBF0C p.6)")
C(s, "22uF 10V", "NUC_VIN", "GND", fp=C1210, note="MainBoardNucleo: the '22uF 10V' line is Samsung CL32B226KAJNNNE, 25 V X7R (CODES): fine at 7.7 V")
C(s, "22uF 10V", "NUC_VIN", "GND", fp=C1210)
R(s, "100k", "NUC_VIN", "NVB_FB", role="R_NVB_TOP",
  note="Fix pass (checker must-fix 2): RFBT 100k, TI's recommended value; 1M would need a CFF (SNVSBF0C §8.2.1.2.2)")
R(s, "15k 1%", "NVB_FB", "GND", role="R_NVB_BOT", lcsc="C22809 (UNI-ROYAL 0603WAF1502T5E: TO CONFIRM)",
  note="Fix pass: 1 V x (1 + 100k/15.0k) = 7.67 V (Eq. 3, VREF 1 V); 7.42-7.92 V with 1 % and VFB 0.985-1.015 V")
# 5 V for the display, the relay board and the expansion header
LMR36520(s, "MOD_VIN", "MOD_VIN", "AUX_FB", "AUX_VCC", "AUX_BOOT", "AUX_SW", role="U_5V_BUCK")
C(s, "4.7uF 100V", "MOD_VIN", "GND", fp=C1210)
C(s, "220nF 100V X7R", "MOD_VIN", "GND", fp=C1206, note="Fix pass (nit N2): TI's 220 nF 100 V X7R at VIN")
C(s, "100nF", "AUX_BOOT", "AUX_SW")
C(s, "1uF", "AUX_VCC", "GND")
L(s, "15uH 3A", "AUX_SW", "5V_AUX")
C(s, "22uF 10V", "5V_AUX", "GND", fp=C1210)
C(s, "22uF 10V", "5V_AUX", "GND", fp=C1210)
R(s, "100k", "5V_AUX", "AUX_FB", note="Fix pass (checker must-fix 2): RFBT 100k (SNVSBF0C §8.2.1.2.2)")
R(s, "24.9k 1%", "AUX_FB", "GND", lcsc="TO FIND (UNI-ROYAL 0603WAF2492T5E)",
  note="Fix pass: 1 V x (1 + 100k/24.9k) = 5.02 V, TI's own 5 V example (Table 8-2)")
part(s, "F", "Device:Polyfuse", "PTC 0.5A hold 16V (TO SIZE)", F1812, {"1": "5V_AUX", "2": "5V_EXP"}, role="PTC_5V_EXP",
     note="MainBoardNucleo: expansion-header 5 V. Part TO PICK at the BOM step")
skip(s, "F")   # fix 2 (re-check S2): F2102 (0.1 A PTC after the EXP_3V3 LDO) removed; U_EXP_LDO limits itself
C(s, "10uF", "EXP_3V3", "GND", fp=C0805)
# CAN-FD (MCP2562FD: VIO pin, CAN bus pins high-Z when unpowered; Microchip DS20005284A p.1, §1.6 p.4, §1.7 p.4-5)
part(s, "U", "Interface_CAN_LIN:MCP2562-E-SN", "MCP2562FD-E/SN", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"1": "N_CAN_TX", "2": "GND", "3": "5V_AUX", "4": "N_CAN_RX", "5": "MOD_3V3", "6": "CANL", "7": "CANH", "8": "GND"},
     role="U_CAN", lcsc="TO FIND (MCP2562FD-E/SN)",
     note="MainBoardNucleo: FDCAN1 (PB8 RX, PB9 TX). VDD 5V_AUX, VIO MOD_3V3: RXD is supplied by VIO, so it can't exceed "
          "the Nucleo's 3V3. STBY tied low = normal mode (internal pull-up to VIO would mean standby). 8 Mbps FD")
C(s, "100nF", "5V_AUX", "GND")
C(s, "100nF", "MOD_3V3", "GND")
R(s, "10k", "N_CAN_TX", "MOD_3V3", role="R_CANTX_PU", note="MainBoardNucleo (pin map): recessive while the Nucleo resets")
part(s, "D", "Power_Protection:NUP2105L", "NUP2105L", SOT23, {"1": "CANH", "2": "CANL", "3": "GND"}, role="D_CAN_ESD",
     lcsc="TO FIND", note="MainBoardNucleo: CAN bus ESD")
R(s, "120R", "CANH", "CAN_TERM", role="R_CAN_TERM", note="MainBoardNucleo: 120R termination, in only with J_CANTERM fitted")
CONN(s, 2, ["CAN_TERM", "CANL"], PH % "1x02", role="J_CANTERM", note="MainBoardNucleo: jumper ON = this board terminates the bus")
# expansion inputs: Ioff buffers on MOD_3V3, then 330R; pull-ups on the header side to EXP_3V3
part(s, "U", "74xx:74LVC125", "SN74LVC125APWR", TSSOP14,
     {"1": "GND", "2": "EXP_UARTA_RX", "3": "UARTA_RX_B", "4": "GND", "5": "EXP_UARTB_RX", "6": "UARTB_RX_B",
      "10": "GND", "9": "DISP_MISO", "8": "MISO_B", "13": "GND", "12": "N_UARTA_TX", "11": "UARTA_TX_B", "7": "GND",
      "14": "MOD_3V3"},
     role="U_EXPBUF1", lcsc="C7813 (as U1501)",
     note="MainBoardNucleo: UART A/B RX and the display / SD card MISO (SPI3, PC11; was the touch INT until "
          "2026-12-30) into the Nucleo, Ioff, MOD_3V3 (LVC inputs take 5.5 V). Fix pass (S2): ch4 = UART A TX out (was "
          "spare)")
C(s, "100nF", "MOD_3V3", "GND")
part(s, "U", "74xx:74LVC125", "SN74LVC125APWR", TSSOP14,
     {"1": "GND", "2": "EXP_ENC1_A", "3": "ENC1A_B", "4": "GND", "5": "EXP_ENC1_B", "6": "ENC1B_B",
      "10": "GND", "9": "EXP_ENC2_A", "8": "ENC2A_B", "13": "GND", "12": "EXP_ENC2_B", "11": "ENC2B_B", "7": "GND",
      "14": "MOD_3V3"},
     role="U_EXPBUF2", lcsc="C7813 (as U1501)",
     note="MainBoardNucleo: encoder 1 A/B (TIM3, PB4/PB5) and encoder 2 A/B (TIM4, PD12/PD13), Ioff, MOD_3V3")
C(s, "100nF", "MOD_3V3", "GND")
for b_, n_ in (("UARTA_RX_B", "N_UARTA_RX"), ("UARTB_RX_B", "N_UARTB_RX"), ("MISO_B", "N_SPI3_MISO"),
               ("ENC1A_B", "N_ENC1_A"), ("ENC1B_B", "N_ENC1_B"), ("ENC2A_B", "N_ENC2_A"), ("ENC2B_B", "N_ENC2_B")):
    R(s, "330R", b_, n_, note="MainBoardNucleo: series R on every Nucleo line")
for n_ in ("EXP_UARTA_RX", "EXP_UARTB_RX"):
    R(s, "100k", n_, "EXP_3V3", note="MainBoardNucleo: UART idle high when nothing is plugged in")
for n_ in ("EXP_ENC1_A", "EXP_ENC1_B", "EXP_ENC2_A", "EXP_ENC2_B"):
    R(s, "10k", n_, "EXP_3V3", note="MainBoardNucleo: pull-up for open-collector encoder outputs")
R(s, "100k", "DISP_MISO", "EXP_3V3", role="R_MISO_PU",
  note="2026-12-30: MISO idles high when no display or SD card drives it (the buffer input never floats). Replaces the "
       "touch INT's 10k. To EXP_3V3 unless the lead moves it to MOD_3V3 (open)")
# expansion outputs: 330R; PWM 10k pull-downs at the Nucleo side (pin map V2.1)
for n_, e_ in (("UARTA_TX_B", "EXP_UARTA_TX"), ("UARTB_TX_B", "EXP_UARTB_TX"), ("PWM1_B", "EXP_PWM1"),
               ("PWM2_B", "EXP_PWM2"), ("PWM3_B", "EXP_PWM3"), ("PWM4_B", "EXP_PWM4"), ("N_RELAY_EN", "RELAY_EN_O")):
    R(s, "330R", n_, e_, note="MainBoardNucleo: series R on every Nucleo line. Fix pass (S2): UART TX and PWM leave "
                             "through an Ioff buffer on MOD_3V3 first")
for n_ in ("N_PWM1", "N_PWM2", "N_PWM3", "N_PWM4"):
    R(s, "10k", n_, "GND", role="R_%s_PD" % n_[2:],
      note="MainBoardNucleo (pin map V2.1, fitted): rests low through a reset. PWM 1 (PF7 TIM17) and 2 (PA3 TIM5) are "
           "NOT under the K_BUF break; 3/4 (TIM8) are")
R(s, "100k", "N_RELAY_EN", "GND", role="R_RELAY_EN_PD", note="MainBoardNucleo: PG14 relay enable off at reset")
for n_ in ("N_I2C4_SCL", "N_I2C4_SDA", "N_I2C2_SCL", "N_I2C2_SDA"):
    R(s, "4.7k", n_, "MOD_3V3", note="MainBoardNucleo (pin map): I2C pull-up to the Nucleo's 3V3 only")
for n_ in ("N_DISP_CS", "N_PA15", "N_PB15"):
    R(s, "10k", n_, "MOD_3V3", note="MainBoardNucleo (pin map): display CS idle high (TT pin, no injection) / "
                                     "bootloader pull-ups PA15, PB15 (AN2606: PB15 must not be low)")
for n_ in ("SCK", "MOSI", "CS", "DC", "RST", "BL"):
    R(s, "100R", "N_DISP_" + n_, "DISP_" + n_, note="MainBoardNucleo: series R on every Nucleo line (source termination for SPI)")
R(s, "100R", "N_SD_CS", "SD_CS", role="R_SD_CS",
  note="MainBoardNucleo: series R on every Nucleo line. 2026-12-30: SD card CS from PG6 (was the touch RST)")
# chain OK out: a buffered copy of K_BUF (low when the chain is open or the board is unpowered)
part(s, "U", "74xGxx:74LVC1G125", "SN74LVC1G125DBVR", SOT23_5,
     {"1": "GND", "2": "K_BUF", "3": "GND", "4": "CHAINOK_B", "5": "EXP_3V3"}, role="U_CHAINOK",
     note="MainBoardNucleo: chain-OK copy of K_BUF for the expansion header. Powered from EXP_3V3: with the Nucleo side "
          "off its output is Ioff (high-Z, the 100k holds CHAIN_OK low), so it can't back-feed an unpowered module, and "
          "it adds nothing parked")
C(s, "100nF", "EXP_3V3", "GND")
R(s, "330R", "CHAINOK_B", "CHAIN_OK")
R(s, "100k", "CHAIN_OK", "GND", note="MainBoardNucleo: reads low with this board unpowered")
# bumpers: NC microswitch to GND; HIGH = hit or broken wire. M4 inputs, not a stop (H7Sizing call 3)
for k_, nz in ((1, "N_BUMP1"), (2, "N_BUMP2")):
    CONN(s, 2, ["BUMP%d_IN" % k_, "GND"], MF2, role="J_BUMP%d" % k_,
         note="MainBoardNucleo: bumper %d, NC microswitch to GND. Open (hit, or a broken wire) reads HIGH" % k_)
    R(s, "330R", "MOD_3V3", "BMP%d_LED_D" % k_, role="R_BUMP%d_LED" % k_,
      note="MainBoardOptoInputs (2026-12-31, Owner approved): U_BUMP%d_OPTO's LED series R from MOD_3V3 (was the 10k "
           "pull-up on BUMP%d_IN). ~4.5 mA (3.8-5.5 mA, EST) while not hit; 0 parked (MOD_3V3 off)" % (k_, k_))
    R(s, "10k", nz, "MOD_3V3", role="R_BUMP%d_PU" % k_,
      note="MainBoardOptoInputs: pull-up on the opto's collector (was the 10k series R from BUMP%d_IN). 0.33 mA while "
           "the switch is closed. Dark (no LED current: hit, broken wire, dead or worn opto) = HIGH = hit: fails safe. "
           "With the 100 nF: ~1 ms on the hit edge" % k_)
    C(s, "100nF", nz, "GND")
    # MainBoardOptoInputs: D2102/D2103 (BAT54S on N_BUMPn) removed: N_BUMPn is now the opto's collector and can't
    # leave 0..MOD_3V3. Designators burned.
    skip(s, "D")
# expansion header (2x13), display header (2x7), relay-board connector
part(s, "J", "Connector_Generic:Conn_02x13_Odd_Even", "2x13 2.54 mm box header (expansion)",
     "Connector_IDC:IDC-Header_2x13_P2.54mm_Vertical",
     {"1": "5V_EXP", "2": "EXP_3V3", "3": "GND", "4": "GND", "5": "CANH", "6": "CANL", "7": "GND",
      "8": "EXP_UARTA_TX", "9": "EXP_UARTA_RX", "10": "EXP_UARTB_TX", "11": "EXP_UARTB_RX", "12": "GND",
      "13": "EXP_I2C4_SCL", "14": "EXP_I2C4_SDA", "15": "GND", "16": "EXP_PWM1", "17": "EXP_PWM2", "18": "EXP_PWM3",
      "19": "EXP_PWM4", "20": "GND", "21": "EXP_ENC1_A", "22": "EXP_ENC1_B", "23": "EXP_ENC2_A", "24": "EXP_ENC2_B",
      "25": "CHAIN_OK", "26": "GND"}, role="J_EXP", lcsc="TO FIND (2x13 box header)",
     note="MainBoardNucleo: CAN, 2 UART, I2C4, PWM 1-4, 2 encoders, chain OK, 5 V (PTC) and 3V3 (current-limited LDO). Inputs 5 V-tolerant "
          "(Ioff buffers). I2C4: pull-ups on this board to 3V3; devices must not pull up to 5 V. Fix pass: ESD footprints "
          "(rail-less TVS, DNP until picked) on every signal pin; outputs buffered; I2C4 through 100R")
part(s, "J", "Connector_Generic:Conn_01x09", "1x9 2.54 mm pin header (SPI display)", PH % "1x09",
     {"1": "5V_DISP", "2": "GND", "3": "DISP_CS", "4": "DISP_RST", "5": "DISP_DC", "6": "DISP_MOSI", "7": "DISP_SCK",
      "8": "DISP_BL", "9": "DISP_MISO_L"}, role="J_DISP", lcsc="TO FIND (1x9 2.54 mm header)",
     note="MainBoardNucleo: generic SPI display header (2026-12-30, Wags, Owner approved; was a 2x7 box header with touch "
          "on I2C2). SPI3: SCK PC10, MOSI PB2, MISO PC11 (pin 9, through the 0R link R_MISO_LINK and U_EXPBUF1), CS PA4, "
          "DC PB1 (CN9-7; V2.4, MainBoardPinSwap: was PF11, which now carries M_PACK), RST PC7 (2026-12-30, Owner: port E is reserved for the M4 and the safety lines; were "
          "PE4/PE3), BL PF6 "
          "TIM16. Pin 1 is 5 V in: the module makes its own 3.3 V. Logic is 3.3 V only. BL is a "
          "logic-level enable or PWM (~2.5 mA into the module's transistor), not a backlight supply. J1 WARNING: an MSP2202-type module has a J1 link: open = 5 V in, shorted = 3.3 V in. J2105 feeds 5 V, so the module's J1 must be OPEN; J1901 feeds 3.3 V, so J1 must be SHORTED. A module set up for one header must not go on the other: a J1-shorted module on J2105 puts 5 V on its 3.3 V rail (ILI9341, SD card, LEDs)")
CONN(s, 6, ["5V_RLY", "EXP_3V3", "GND", "N_I2C2_SCL", "N_I2C2_SDA", "RELAY_EN_O"], MF6, role="J_RELAY",
     note="MainBoardNucleo: relay board. 5 V for the coils, 3.3 V logic (a push-pull expander such as MCP23008, not a "
          "PCF8574: carrier README), I2C2, RELAY_EN (PG14, low = off). No brake coils on the relay board")
# ---------------- MainBoardNucleo fix pass (checker 2026-12-26), sheet 21
part(s, "U", "Regulator_Linear:AP2112K-3.3", "AP2112K-3.3", SOT23_5,
     {"1": "5V_AUX", "2": "GND", "3": "5V_AUX", "4": "NC", "5": "EXP_3V3"}, role="U_EXP_LDO",
     note="Fix pass (checker must-fix 1): EXP_3V3's own 3.3 V (was the Nucleo's 3V3 through a PTC, which overloaded the "
          "Nucleo's 450 mA VIN budget and let module power back-feed it). The U_USBLDO / U_TRK_3V3 line. Fix 2 (re-check "
          "S2): no PTC after it. A short on EXP_3V3 folds it back to 50 mA typ (ISHORT at VOUT = 0 V, typical only, no "
          "min/max: Diodes-AP2112.pdf p.1 features and p.8 AP2112-3.3 table): 5 V x 50 mA = 0.25 W, ~46 K rise at 184 "
          "K/W. An overload below a dead short is held by its 600 mA min rating and its +160 C thermal shutdown (p.8). "
          "Budget 100 mA")
C(s, "1uF", "5V_AUX", "GND")
C(s, "1uF", "EXP_3V3", "GND")   # fix 2: was EXP_LDO (the PTC is gone)
part(s, "U", "74xx:74LVC125", "SN74LVC125APWR", TSSOP14,
     {"1": "GND", "2": "N_PWM1", "3": "PWM1_B", "4": "GND", "5": "N_PWM2", "6": "PWM2_B",
      "10": "GND", "9": "N_PWM3", "8": "PWM3_B", "13": "GND", "12": "N_PWM4", "11": "PWM4_B", "7": "GND",
      "14": "MOD_3V3"},
     role="U_EXPBUF3", lcsc="C7813 (as U1501)",
     note="Fix pass (checker S2): PWM 1-4 out through an Ioff buffer on MOD_3V3: a load with its input pulled to 5 V "
          "can't reach an unpowered Nucleo's pins (FT limit 4.0 V at VDD = 0)")
C(s, "100nF", "MOD_3V3", "GND")
part(s, "U", "74xGxx:74LVC1G125", "SN74LVC1G125DBVR", SOT23_5,
     {"1": "GND", "2": "N_UARTB_TX", "3": "GND", "4": "UARTB_TX_B", "5": "MOD_3V3"}, role="U_EXPBUF4",
     note="Fix pass (S2): UART B TX out through an Ioff buffer on MOD_3V3 (UART A TX uses U_EXPBUF1 ch4)")
C(s, "100nF", "MOD_3V3", "GND")
for n_ in ("N_UARTA_TX", "N_UARTB_TX"):
    R(s, "100k", n_, "MOD_3V3", note="Fix pass: TX idle high at the buffer input while the Nucleo resets")
for n_ in ("EXP_UARTA_TX", "EXP_UARTB_TX"):
    R(s, "100k", n_, "EXP_3V3", note="Fix pass: header-side idle high while the buffer is unpowered (Ioff, high-Z)")
for k_ in (1, 2, 3, 4):
    R(s, "100k", "EXP_PWM%d" % k_, "GND", role="R_EXP_PWM%d_PD" % k_,
      note="Fix pass: header-side pull-down, low while the buffer is unpowered (Ioff, high-Z)")
for n_ in ("SCL", "SDA"):
    R(s, "100R", "N_I2C4_" + n_, "EXP_I2C4_" + n_, note="Fix pass (checker must-fix 4): series R on I2C4 (it leaves the "
      "board on the expansion cable). Pull-ups stay on the Nucleo side")
part(s, "F", "Device:Polyfuse", "PTC 0.5A hold 16V (TO SIZE)", F1812, {"1": "5V_AUX", "2": "5V_DISP"}, role="PTC_5V_DISP",
     note="Fix pass (nit N6): the display's 5 V, fused (was straight from 5V_AUX)")
part(s, "F", "Device:Polyfuse", "PTC 0.5A hold 16V (TO SIZE)", F1812, {"1": "5V_AUX", "2": "5V_RLY"}, role="PTC_5V_RLY",
     note="Fix pass (nit N6): the relay board's 5 V, fused, so a relay-cable short doesn't take the display down")
# ESD footprints on every off-board signal line (checker must-fix 4): rail-less bidirectional TVS (no rail pin, so no
# back-feed path), DNP until the part is picked
ESD_LINES = ["EXP_UARTA_TX", "EXP_UARTA_RX", "EXP_UARTB_TX", "EXP_UARTB_RX", "EXP_I2C4_SCL", "EXP_I2C4_SDA",
             "EXP_PWM1", "EXP_PWM2", "EXP_PWM3", "EXP_PWM4", "EXP_ENC1_A", "EXP_ENC1_B", "EXP_ENC2_A", "EXP_ENC2_B",
             "CHAIN_OK",                                                                       # J2104
             "DISP_SCK", "DISP_MOSI", "DISP_CS", "DISP_DC", "DISP_RST", "DISP_BL", "DISP_MISO", "DISP_MISO_L",
             "SD_CS", None,                                         # J2105 and the SD header J2107 (2026-12-30; None:
             "N_I2C2_SCL", "N_I2C2_SDA", "RELAY_EN_O"]              # DISP_TRST's designator burnt); J2106 (I2C2's own)
for n_ in ESD_LINES:
    if n_ is None:
        skip(s, "D")
        continue
    part(s, "D", "Device:D_TVS", "TVS bidir 5V-class SOD-523 (TO PICK)", "Diode_SMD:D_SOD-523", {"1": n_, "2": "GND"},
         dnp=True, lcsc="TO PICK", role="",
         note="Fix pass (checker must-fix 4): ESD footprint at the connector, rail-less (line to GND only). DNP until a "
              "part is picked. Fix 2 (re-check S3): a 5 V-class part, VRWM >= 5 V (the inputs are 5 V-tolerant and a 5 V "
              "device may drive them), capacitance <= ~5 pF for SPI / I2C. CANH/CANL have the NUP2105L")
# 2026-12-30 (Wags, Owner approved; Firmware agreed): SD card header on SPI3, and the display's MISO link
CONN(s, 5, ["SD_CS", "DISP_MOSI", "DISP_MISO", "DISP_SCK", "NC"], PH % "1x05", role="J_SD",
     note="2026-12-30: SD card on SPI3, beside the display header J2105: 1 CS (PG6 through R_SD_CS 100R), 2 MOSI, "
          "3 MISO (into U_EXPBUF1), 4 SCK, 5 NC. 3.3 V logic only. No supply pin: meant for a display module's own SD "
          "socket pins, powered by the module (ASSUMED)")
R(s, "0R", "DISP_MISO_L", "DISP_MISO", role="R_MISO_LINK", lcsc="TO FIND (0R 0603)",
  note="2026-12-30: fitted 0R link between J2105 pin 9 (display MISO) and the shared SPI3 MISO. Lift it if a display "
       "drives MISO while not selected (it would fight the SD card)")

# ---------------- MainBoardOptoInputs (2026-12-31; the Owner said yes through Wags; ElectricalTeam
# Jobs/2026-12-RobotBoard/Research/2026-12-30-OptoInputReview.md with the checker's fixes): the five simple external
# contact inputs go through an LTV-817S-TA1-C (C109227, rank C, already U709/U715). Each channel:
#   rail -> 330R -> BAS416 (reverse guard: 24 V on the cable pin can't reverse the LED past its 6 V VR) -> LED anode;
#   LED cathode = the cable pin; the contact returns to GND; 100 nF at the cable pin (the LED loop isn't ESD protection).
#   Output: 10k (so the opto's hot dark current, <= ~20 uA EST, can't pull it to the unsafe reading).
# Every channel reads its SAFE state with no LED current (dead LED, worn CTR, open wire, unplugged): pressed, no Start,
# hit. NO GALVANIC SEPARATION: the LED loop runs from our rail and returns to our GND (pack negative).
# Pinout (LTV-817S datasheet p.4, read 2026-12-31): 1 anode, 2 cathode, 3 emitter, 4 collector.
OPTO_NOTE = ("MainBoardOptoInputs: LTV-817S-TA1-C (rank C, CTR 200-400 %% at 5 mA). Pins 1 A, 2 K, 3 E, 4 C (datasheet "
             "p.4). %s. Not galvanic isolation: the LED loop is on our rail and GND")
GUARD_NOTE = ("MainBoardOptoInputs: reverse guard in series with %s's LED (75 V): 24 V on the cable pin can't reach the "
              "LED (VR 6 V max) or the rail")
ESD_NOTE = "MainBoardOptoInputs: 100 nF at the cable pin (ESD; the LED, 330R and BAS416 are not ESD protection)"
# --- sheet 4: Start sense (J402), output emitter follower on always-on 3V3 (the wake works parked)
s = "p4"
D(s, LOWLEAK, "SS_LED_D", "SS_LED_A", fp=SOD323, lib="Device:D", role="D_SS_RV", note=GUARD_NOTE % "U_SS_OPTO")
part(s, "U", "Isolator:LTV-817S", "LTV-817S", "Package_DIP:SMDIP-4_W9.53mm",
     {"1": "SS_LED_A", "2": "START_SUP2", "3": "START_RAW2", "4": "3V3"}, role="U_SS_OPTO",
     note=OPTO_NOTE % "Start sense (J402): emitter follower from always-on 3V3 into START_RAW2 (R_SS_PD 10k). Pressed "
                      "= LED on = HIGH, as before. Dark = LOW = no wake")
C(s, "100nF", "START_SUP2", "GND", role="C_SS_ESD", note=ESD_NOTE)
# --- sheet 7: e-stop sense (J701-5, common emitter on 3V3_PERIPH) and Start (J701-8, emitter follower on 3V3)
s = "p7"
D(s, LOWLEAK, "ES_LED_D", "ES_LED_A", fp=SOD323, lib="Device:D", role="D_ES_RV", note=GUARD_NOTE % "U_ES_OPTO")
part(s, "U", "Isolator:LTV-817S", "LTV-817S", "Package_DIP:SMDIP-4_W9.53mm",
     {"1": "ES_LED_A", "2": "ESTOP_SNS_RAW", "3": "GND", "4": "ESTOP_SENSE"}, role="U_ES_OPTO",
     note=OPTO_NOTE % "E-stop sense (J701-5/6): common emitter onto ESTOP_SENSE (R_ES_PU 10k to 3V3_PERIPH). Released "
                      "(NC closed) = LED on = LOW, as before. Dark = HIGH = pressed. UNSAFE, as before: a J701-5 short "
                      "to pin 4 or 6 (GND), or a C-E short here, reads released (the loop still stops K1)")
C(s, "100nF", "ESTOP_SNS_RAW", "GND", role="C_ES_ESD", note=ESD_NOTE)
D(s, LOWLEAK, "ST_LED_D", "ST_LED_A", fp=SOD323, lib="Device:D", role="D_ST_RV", note=GUARD_NOTE % "U_ST_OPTO")
part(s, "U", "Isolator:LTV-817S", "LTV-817S", "Package_DIP:SMDIP-4_W9.53mm",
     {"1": "ST_LED_A", "2": "START_SUP", "3": "START_RAW", "4": "3V3"}, role="U_ST_OPTO",
     note=OPTO_NOTE % "Start (J701-8, return J701-7 GND): emitter follower from always-on 3V3 into START_RAW (R_ST_PD "
                      "10k); D_RS still joins START_RAW on the logic side. Pressed = LED on = HIGH, as before. Dark = "
                      "LOW = no Start. A C-E short here = a stuck Start: U_START's edge trigger allows one attempt")
C(s, "100nF", "START_SUP", "GND", role="C_ST_ESD", note=ESD_NOTE)
# Job 0d (CheckJob0b MUST B1, option c; the lead's decision, 2027-01-01): KB_N must also go high at coil-off, so a
# K_BUF stuck high can't keep both timers charged and CON_EN latched. Added here, last on sheet 7, so every earlier
# designator keeps its number. Q_KB_INV's own 60 V SOT-23 line and the 1M 0603 line: no new BOM line.
LLFET("p7", "K1_ON", "KB_S", "GND", role="Q_KB_ARM",
      note="Job 0d: in series with Q_KB_INV's source. KB_N = NOT (K_BUF AND K1_ON). Shorted: today's behavior "
           "(latent). Open, or its gate open (R_KB_ARM_PD holds it off): KB_N always high, both timers held at 0, so "
           "no contactor, no PRE_WIN end and no SW_24V: it can't drive, safe and obvious")
R("p7", "1M", "K1_ON", "GND", role="R_KB_ARM_PD",
  note="Job 0d: Q_KB_ARM's gate pull-down, beside its gate: an open K1_ON branch reads 'coil off'. 3.3 uA on U_K1ON_INV "
       "while K1 is energised")
# --- sheet 21: bumpers (J2102/J2103 pin 1), common emitter on MOD_3V3
s = "p21"
for k_, nz in ((1, "N_BUMP1"), (2, "N_BUMP2")):
    D(s, LOWLEAK, "BMP%d_LED_D" % k_, "BMP%d_LED_A" % k_, fp=SOD323, lib="Device:D", role="D_BUMP%d_RV" % k_,
      note=GUARD_NOTE % ("U_BUMP%d_OPTO" % k_))
    part(s, "U", "Isolator:LTV-817S", "LTV-817S", "Package_DIP:SMDIP-4_W9.53mm",
         {"1": "BMP%d_LED_A" % k_, "2": "BUMP%d_IN" % k_, "3": "GND", "4": nz}, role="U_BUMP%d_OPTO" % k_,
         note=OPTO_NOTE % ("Bumper %d (J%d-1, NC switch to pin 2 GND): common emitter onto %s (R_BUMP%d_PU 10k to "
                           "MOD_3V3). Not hit = LED on = LOW, as before. Dark = HIGH = hit. UNSAFE, as before: a cable "
                           "short from pin 1 to GND reads not hit" % (k_, 2101 + k_, nz, k_)))
    C(s, "100nF", "BUMP%d_IN" % k_, "GND", role="C_BUMP%d_ESD" % k_, note=ESD_NOTE)
for _p in PARTS:
    if _p["role"] in ("J_WS1", "J_WS2", "J_WS3", "J_WS4"):
        _p["note"] += (". Draft12: mates 43645-0400 (C277618) with 43030-0001 crimps (C259786, tin, 20-24 AWG: "
                       "takes the ZF GS100502's 20 AWG leads; LCSC listing + Molex-43030-viaFarnell.pdf)")
# ---------------- Draft9 (lead, item 5): every logic part matches a part in stock at LCSC (read 2026-12-23 from
# each product-detail page). Value = the part to buy; footprint = its package. Same pinouts as the TI DBV/DCU parts
# they replace (TI's and Nexperia's/Diodes' drawings; recheck at layout).
STOCK = {  # old value -> (new value, footprint or None to keep, LCSC note)
    "SN74AUP1G14DBVR": (None, None, "C2682131 (LCSC 5465 in stock, 2026-12-23)"),
    "SN74AUP1G74DCUR": (None, None, "C140267 (LCSC 22820 in stock, 2026-12-23)"),
    "SN74LVC125APWR": (None, None, "C7813 (LCSC 36100 in stock, 2026-12-23)"),
    "SN74LVC1G00DBVR": (None, None, "C7826 (LCSC 33535 in stock, 2026-12-23)"),
    "SN74LVC1G0832DBVR": (None, None, "C206101 (LCSC 675 in stock, 2026-12-23: low)"),
    "SN74LVC1G08DBVR": (None, None, "C7666 (LCSC 225460 in stock, 2026-12-23)"),
    "SN74LVC1G11DBVR": (None, None, "C22046 (LCSC 31965 in stock, 2026-12-23)"),
    "SN74LVC1G123DCUR": (None, None, "C352969 (LCSC 2769 in stock, 2026-12-23)"),
    "SN74LVC1G125DBVR": ("SN74LVC1G125DCKR", SC70_5, "C7833 (LCSC 16555 in stock, 2026-12-23; DBVR C23654 is 0)"),
    "SN74LVC1G14DBVR": (None, None, "C7835 (LCSC 11940 in stock, 2026-12-23)"),
    "SN74LVC1G175DBVR": (None, None, "C128412 (LCSC 43360 in stock, 2026-12-23)"),
    "SN74LVC1G17DBVR": ("74LVC1G17W5-7", None, "C151394 (Diodes, LCSC 11690 in stock, 2026-12-23; TI C7836 is 0)"),
    "74LVC1G17W5-7": (None, None, "C151394 (Diodes, LCSC 11690 in stock, 2026-12-23)"),
    "SN74LVC1G240DBVR": (None, None, "C7837 (LCSC 5780 in stock, 2026-12-23)"),
    "SN74LVC1G32DBVR": (None, None, "C10096 (LCSC 106000 in stock, 2026-12-23)"),
    "SN74LVC2G08DCUR": (None, None, "C91875 (LCSC 8530 in stock, 2026-12-23)"),
    "SN74LVC2G14DBVR": ("74LVC2G14GW,125", SC70_6, "C6085 (Nexperia, LCSC 18280 in stock, 2026-12-23; TI C12401 is 0)"),
    "SN74LVC2G17DBVR": (None, None, "C10429 (LCSC 55570 in stock, 2026-12-23)"),
    "SN74LVC2G66DCUR": ("SN74LVC2G66DCTR", DCT8, "C2651913 (LCSC 5795 in stock, 2026-12-23; DCUR C181970 is 0)"),
    "TLV7031DBVR": (None, None, "C2869832 (LCSC 78985 in stock, 2026-12-23)"),
    "TPS3808G30DBVR": (None, None, "C189211 (LCSC 11371 in stock, 2026-12-23)"),
}
for _p in PARTS:
    if _p["value"] in STOCK:
        _v, _fp, _l = STOCK[_p["value"]]
        _p["value"] = _v or _p["value"]
        _p["fp"] = _fp or _p["fp"]
        _p["lcsc"] = _l
# JLCPCB audit (2026-12-23): LCSC codes for the common 0603 passives (Basic-library parts where JLCPCB has one; on
# Standard PCBA Basic vs Extended doesn't change the price, fewer unique lines does). Stock read 2026-12-23.
PASSIVE = {
    ("100nF", C0603): "C14663 (Yageo CC0603KRX7R9BB104, 50 V X7R; LCSC 4000 in stock, 2026-12-23: enough for 5 boards)",
    ("10nF", C0603): "C1589 (Samsung CL10B103KB8NNNC, 50 V X7R; LCSC 704050, 2026-12-23)",
    ("1nF", C0603): "C1588 (Samsung CL10B102KB8NNNC, 50 V X7R; LCSC 51100, 2026-12-23)",
    ("0R", R0603): "C21189 (UNI-ROYAL 0603WAF0000T5E; LCSC 10179500, 2026-12-23)",
    ("100R", R0603): "C22775 (UNI-ROYAL 0603WAF1000T5E, 1 %; LCSC 3067700, 2026-12-23)",
    ("330R", R0603): "C23138 (UNI-ROYAL 0603WAF3300T5E, 1 %; LCSC 1398100, 2026-12-23)",
    ("1k", R0603): "C21190 (UNI-ROYAL 0603WAF1001T5E, 1 %; LCSC 5713700, 2026-12-23)",
    ("4.7k", R0603): "C23162 (UNI-ROYAL 0603WAF4701T5E, 1 %; LCSC 9583400, 2026-12-23)",
    ("10k", R0603): "C25804 (UNI-ROYAL 0603WAF1002T5E, 1 %; LCSC 3629000, 2026-12-23)",
    ("27k 1%", R0603): "C22967 (UNI-ROYAL 0603WAF2702T5E, 1 %; LCSC 251900, 2026-12-23)",
    ("47k", R0603): "C25819 (UNI-ROYAL 0603WAF4702T5E, 1 %; LCSC 2073700, 2026-12-23)",
    ("100k", R0603): "C25803 (UNI-ROYAL 0603WAF1003T5E, 1 %; LCSC 7852000, 2026-12-23)",
    ("1M", R0603): "C22935 (UNI-ROYAL 0603WAF1004T5E, 1 %; LCSC 1809200, 2026-12-23)",
    ("1M 1%", R0603): "C22935 (UNI-ROYAL 0603WAF1004T5E, 1 %; LCSC 1809200, 2026-12-23)",
}
for _p in PARTS:
    if _p["lib"] in ("Device:R", "Device:C") and str(_p["lcsc"]) == "unknown" and (_p["value"], _p["fp"]) in PASSIVE:
        _p["lcsc"] = PASSIVE[(_p["value"], _p["fp"])]
# MainBoardNucleo fix 2 (re-check must-fix 2): a 3-pad mode link carries one ordinary 0603, so it takes the 0603
# resistor's code (0R C21189, 4.7k C23162, 100k C25803).
for _p in PARTS:
    if _p["lib"] == "RobotBoardV1:ModeLink3" and str(_p["lcsc"]) == "unknown" and (_p["value"], R0603) in PASSIVE:
        _p["lcsc"] = PASSIVE[(_p["value"], R0603)]
# ---------------- Draft11 (lead, BOM): merge part lines where it changes no function. JLCPCB charges $1.53 per
# unique part line on Standard PCBA (Costing-MinQty-2026-12-23.md), so each merge saves that. Listed in the README.
SOT23_6_ = SOT23_6
MERGE_VALUE = {   # (value, footprint) -> new value: the same part bought under one name
    ("1M 1%", R0603): "1M",            # every plain 0603 resistor here is 1 % (UNI-ROYAL 0603WAF)
    ("100k 1%", R0603): "100k",
    ("10k 1%", R0603): "10k",
    ("10M 1%", R0603): "10M",
    ("1.00M 0.1%", R0603): "1M 0.1%",
    ("100nF X7R", C0603): "100nF",     # C14663 is X7R
    ("1uF X7R", C0805): "1uF X7R 25V",
    ("1uF 16V X7R", C0805): "1uF X7R 25V",
    ("15nF C0G", C0603): "15nF C0G 1%",   # the 1 % part is at least as good
    ("10k 1%", R1206): "10k 0.25W",       # 1206 1 % 0.25 W (C17902)
    ("S2M", SMB): "ES2D (2A 200V fast Si)",   # 200 V fast recovery for a 1 kV standard part: 40 V circuit, same SMB
}
MERGE_FP = {      # (value, footprint) -> (new value, new footprint): a bigger or better part already on the board
    ("ES1D", SMA): ("ES2D (2A 200V fast Si)", SMB),                    # 2 A for 1 A, same 200 V, SMB
    ("4.7uF 25V", C0805): ("4.7uF 100V", C1210),                     # C1001 on GATE_12V
    ("220nF 25V X7R", C0805): ("220nF 100V X7R", C1206),             # C716 LM74700 VCAP
    ("2.2uF", C0603): ("2.2uF X7R 10V", C0805),                      # C701 START_DB (3.3 V)
}
MERGED = []
for _p in PARTS:
    k = (_p["value"], _p["fp"])
    if k in MERGE_VALUE:
        MERGED.append((_p["ref"], k[0], MERGE_VALUE[k])); _p["value"] = MERGE_VALUE[k]
    elif k in MERGE_FP:
        MERGED.append((_p["ref"], k[0], MERGE_FP[k][0])); _p["value"], _p["fp"] = MERGE_FP[k]
    elif _p["lib"] == "Diode:1N4148W":     # D702 K1 flyback (~20 mA), D1004 G12 blocking: BAS416 (75 V, 200 mA)
        MERGED.append((_p["ref"], _p["value"], LOWLEAK))
        _p.update(lib="Device:D", value=LOWLEAK, fp=SOD323)
    # Draft12 (checker S3, lead): the 2N7002 line stays (VGS +-20 V: these gates see 9.4 V, ~17 V at the CHAIN_K clamp)
    elif _p["lib"] == "74xGxx:74LVC1G08":   # AND2 -> 3-input AND with the third input tied to its own VCC
        q = _p["pins"]; MERGED.append((_p["ref"], _p["value"], "SN74LVC1G11DBVR"))
        _p.update(lib="74xGxx:74LVC1G11", value="SN74LVC1G11DBVR", fp=SOT23_6,
                  lcsc="C22046 (LCSC 31965 in stock, 2026-12-23)",
                  pins={"1": q["1"], "3": q["2"], "6": q["5"], "2": "GND", "4": q["4"], "5": q["5"]})
    # Draft12 (checker nit 10, lead decision 7): the three ORs stay SN74LVC1G32 (106,000 in stock; 1G0832 has 675)
    elif _p["lib"] == "74xGxx:74LVC1G17":   # one Schmitt buffer -> channel 1 of a 2G17; 2A tied low, 2Y open
        q = _p["pins"]; MERGED.append((_p["ref"], _p["value"], "SN74LVC2G17DBVR"))
        _p.update(lib="74xGxx:74LVC2G17", value="SN74LVC2G17DBVR", fp=SOT23_6,
                  lcsc="C10429 (LCSC 55570 in stock, 2026-12-23)",
                  pins={"1": q["2"], "6": q["4"], "3": "GND", "4": "NC", "2": "GND", "5": q["5"]})
# ---------------- Draft11 (lead, BOM): LCSC codes for the lines that had none (JLCPCB parts search, stock read
# 2026-12-23 by the team's researcher; Basic where JLCPCB has one). Applied only where a part has no code yet.
SOD123_, SMA_, SMB_ = SOD123, SMA, SMB
CODES = {
    ("2N7002", SOT23): "C8545 (JSCJ 2N7002; Basic; VGS +-20 V, VGS(th) 1.0-2.5 V: JSCJ-2N7002-C8545-viaLCSC.pdf p1-p2)",
    ("1uF", C0603): "C15849 (Samsung CL10A105KB8NNNC, 50 V X5R; Basic)",
    ("22pF (TBD)", C0603): "C1653 (Samsung CL10C220JB8NNNC, C0G; Basic)",
    ("2.2uF X7R 10V", C0805): "C277470 (YAGEO CC0805KKX7R8BB225, 25 V X7R)",
    ("15nF C0G 1%", C0603): "C2169427 (KEMET C0603C153F3GACTU; only 165 in stock: enough for 2 boards)",
    ("100nF 100V", C0805): "C28233 (Samsung CL21B104KCFNNNE, X7R; Basic)",
    ("1uF X7R 25V", C0805): "C28323 (Samsung CL21B105KBFNNNE, 50 V X7R; Basic)",
    ("220nF 100V X7R", C1206): "C113892 (YAGEO CC1206KKX7R0BB224)",
    ("10nF C0G", C0805): "C97905 (Murata GRM2195C1H103JA01D)",
    ("1nF C0G", C0805): "C1791 (Samsung CL21C102JBCNNNC)",
    ("10uF", C0805): "C15850 (Samsung CL21A106KAYNNNE, 25 V X5R; Basic)",
    ("1uF 100V", C1206): "C13832 (Samsung CL31B105KCHNNNE, X7R)",
    ("4.7uF 100V", C1210): "C33546021 (Chinocera HHV1210R7475K101NSVK, X7R; alt. PSA C381466)",
    ("22uF 10V", C1210): "C309062 (Samsung CL32B226KAJNNNE, 25 V X7R)",
    ("100uF 63V", "Capacitor_SMD:CP_Elec_10x10.5"): "C88801 (Rubycon 63SEV100M10X10.5, 85 C)",
    ("470uF 6.3V low-ESR", "Capacitor_SMD:CP_Elec_8x10.5"): "C2163829 (Rubycon 6.3TRV470M8X10.5, 150 mohm)",
    ("4.7M", R0603): "C23163 (UNI-ROYAL 0603WAF4704T5E)", ("432k 1%", R0603): "C23171 (UNI-ROYAL 0603WAF4323T5E)",
    ("5.1k", R0603): "C23186 (UNI-ROYAL 0603WAF5101T5E; Basic)", ("165k 1%", R0603): "C22816 (UNI-ROYAL 0603WAF1653T5E)",
    ("71.5k 1%", R0603): "C23103 (UNI-ROYAL 0603WAF7152T5E)", ("180k 1%", R0603): "C22827 (UNI-ROYAL 0603WAF1803T5E)",
    ("49.9k 1%", R0603): "C23184 (UNI-ROYAL 0603WAF4992T5E; Basic)", ("10M", R0603): "C7250 (UNI-ROYAL 0603WAF1005T5E; Basic)",
    ("22k", R0603): "C31850 (UNI-ROYAL 0603WAF2202T5E; Basic)", ("68k", R0603): "C23231 (UNI-ROYAL 0603WAF6802T5E; Basic)",
    ("680k", R0603): "C25822 (UNI-ROYAL 0603WAF6803T5E)", ("10R", R0603): "C22859 (UNI-ROYAL 0603WAF100JT5E; Basic)",
    ("4.7R", R0603): "C23164 (UNI-ROYAL 0603WAF470KT5E; Basic)", ("249k 1%", R0603): "C22918 (UNI-ROYAL 0603WAF2493T5E)",
    ("820k 1%", R0603): "C141684 (YAGEO RC0603FR-07820KL)", ("20k 1%", R0603): "C4184 (UNI-ROYAL 0603WAF2002T5E; Basic)",
    ("2.7M 1%", R0603): "C26095 (UNI-ROYAL 0603WAF2704T5E)", ("75k 1%", R0603): "C23242 (UNI-ROYAL 0603WAF7502T5E; Basic)",
    ("3.3M 1%", R0603): "C26096 (UNI-ROYAL 0603WAF3304T5E)", ("220k 1%", R0603): "C22961 (UNI-ROYAL 0603WAF2203T5E; Basic)",
    ("140k 0.1%", R0603): "C861125 (YAGEO RT0603BRD07140KL)", ("10k 0.1%", R0603): "C95204 (YAGEO RT0603BRD0710KL)",
    ("1M 0.1%", R0603): "C326730 (YAGEO RT0603BRD071ML)", ("100k 0.1%", R0603): "C122538 (YAGEO RT0603BRD07100KL)",
    ("64.9k 0.1%", R0603): "C861510 (YAGEO RT0603BRD0764K9L)", ("24.3k 0.1%", R0603): "C136968 (YAGEO RT0603BRD0724K3L)",
    ("39.2k 0.1%", R0603): "C861369 (YAGEO RT0603BRD0739K2L)", ("825k 0.1%", R0603): "C47115957 (RESI PTFR0603B825KP9)",
    ("15k", R0805): "C17475 (UNI-ROYAL 0805W8F1502T5E; Basic)", ("10k 0.25W", R1206): "C17902 (UNI-ROYAL 1206W4F1002T5E; Basic)",
    ("1k 0.25W", R1206): "C4410 (UNI-ROYAL 1206W4F1001T5E; Basic)", ("100k 0.25W", R1206): "C17900 (UNI-ROYAL 1206W4F1003T5E; Basic)",
    ("330R 1% 0.5W", R2010): "C421860 (UNI-ROYAL 201007F3300T4E)", ("680R 0.75W", R2010): "C407011 (UNI-ROYAL 201007F6800T4E)",
    ("2A", F1812): "C960026 (BHFUSE BSMD1812-200-30V)", ("3A", F1812): "C48985875 (LUTE 1812L300/30GR)",
    ("1A", F1812): "C56705121 (LUTE 1812L100/60GRW, 1.0 A hold, 60 V)",
    ("1A", F2512): "C41414038 (LUTE 2512L100/60QR, 1.0 A hold, 60 V, 50 A)",
    ("2A", F2920): "C49326266 (LUTE 2920L200/60GR, 2.0 A hold, 60 V, 40 A)",
    ("PTC 0.2A 60V", F1812): "C20608683 (LUTE 1812L020/60GR, 0.2 A hold, 60 V, 40 A)",
    ("ES2D (2A 200V fast Si)", SMB): "C232831 (onsemi ES2D)", ("Schottky 1A 60V (e.g. SS16, TBD)", SMA): "C113257 (onsemi SS16T3G)",
    ("SMAZ24 (24V 1W)", SMA): "C155317 (Diodes SMAZ24-13-F)", ("SMAZ12 (12V 1W)", SMA): "C110523 (Diodes SMAZ12-13-F)",
    ("SMBJ33A (TVS)", SMB): "C435842 (Vishay SMBJ33A-E3/52)", ("SMBJ24A (TVS)", SMB): "C435936 (Vishay SMBJ24A-E3/52)",
    ("BZT52C15", SOD123): "C177014 (Diodes BZT52C15-7-F)", ("BZT52C12", SOD123): "C124196 (Diodes BZT52C12-7-F)",
    ("BZT52C8V2", SOD123): "C2991964 (CJ BZT52C8V2; the Diodes part has 1 in stock)",
    ("BZT52C5V1 (IR at 3.3 V TO VERIFY)", SOD123): "C151588 (Diodes BZT52C5V1-7-F)",
    (LOWLEAK, SOD323): "C89953 (Nexperia BAS416,115)", ("V10P10 (10A 100V, TBD)", "Package_TO_SOT_SMD:TO-277A"): "C50188 (Vishay V10P10-M3/86A)",
    ("BAT54S", SOT23): "C83574 (Diodes BAT54S-7-F)", ("MMBT3904", SOT23): "C20526 (CJ MMBT3904; Basic)",
    ("BSS84", SOT23): "C82079 (onsemi BSS84LT1G)", ("BSS138 (Vth 0.8-1.5 V: TO VERIFY)", SOT23): "C82045 (onsemi BSS138LT1G)",
    ("DMN10H220L (candidate)", SOT23): "C102615 (Diodes DMN10H220L-7)",
    ("P-FET 60V SOT-23 (e.g. ZXMP6A13F)", SOT23): "C3021114 (ZXMP6A13FTA, TECH PUBLIC; Diodes' own C154761 has 6 in stock)",
    ("10uH 3A", L_BUCK): "C2046332 (Bourns SRN6045TA-100M)", ("15uH 3A", L_BUCK): "C1330797 (Bourns SRN6045TA-150M)",
    ("ARMED (green)", LED0603): "C12624 (KENTO KT-0603G)", ("TRIPPED (red)", LED0603): "C2286 (KENTO KT-0603R; Basic)",
    ("LTV-817S", "Package_DIP:SMDIP-4_W9.53mm"): "C109227 (Lite-On LTV-817S-TA1-C; Basic; plain LTV-817S has 0)",
    ("TPS22917DBVR", SOT23_6): "C2681320", ("USBLC6-2SC6", SOT23_6): "C7519", ("LM74700-Q1 (DBV)", SOT23_6): "C2941042",
    ("UCC27511ADBVR", SOT23_6): "C2676982", ("AP2112K-3.3", SOT23_5): "C51118", ("TCA4307", "Package_SO:VSSOP-8_3x3mm_P0.65mm"): "C880333",
    ("LM2936MP-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2"): "C91310 (TI LM2936MP-3.3/NOPB; only 31 in stock)",
    ("G5V-2 DC24", "Relay_THT:Relay_DPDT_Omron_G5V-2"): "C39593", ("TPS7A4001DGNR", DGN8): "C55006 (TI; 3857 in stock)",
    ("RESET (EN)", "Button_Switch_SMD:SW_SPST_EVQP0"): "C713479 (Panasonic EVQP0N02B)",
    ("BOOT (IO0)", "Button_Switch_SMD:SW_SPST_EVQP0"): "C713479 (Panasonic EVQP0N02B)",
    ("USB-C 16P", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"): "C165948 (HRO TYPE-C-31-M-12; the datasheet's LCSC code)",
    ("2x20 2.54 mm socket, gold (H7 module)", SOCK2X20): "C5124634 (BOOMELE 2.54-2*20P, 8.5 mm; gold TO VERIFY)",
    ("2x20 2.54 mm box header, keyed, latching (H7 carrier ribbon)", BOX2X20):
        "unknown (H7Main: a 2x20 2.54 mm box header with ejector latches, DIN 41651; TO FIND, stock to check)",
}
CONN_CODES = {MF4: "C277684 (Molex 436500400)", MF2: "C192562 (Molex 436500200)",
              "Connector_Molex:Molex_Mini-Fit_Jr_5569-02A2_2x01_P4.20mm_Horizontal": "C240832 (Molex 39301020 = 5569-02A2)",
              MF8: "none in stock: Molex 43650-0800 C563854 has 0 (436500816 C17194705: check its hole pattern)"}
for _p in PARTS:
    if str(_p["lcsc"]).startswith("unknown"):
        _c = CODES.get((_p["value"], _p["fp"])) or CONN_CODES.get(_p["fp"])
        if _c:
            _p["lcsc"] = _c
_SAME = {}                    # a merged part takes the code its new line already has
for _p in PARTS:
    if not str(_p["lcsc"]).lower().startswith(("unknown", "tbd", "hand")):
        _SAME.setdefault((_p["value"], _p["fp"]), _p["lcsc"])
for _p in PARTS:
    if str(_p["lcsc"]).startswith("unknown") and (_p["value"], _p["fp"]) in _SAME:
        _p["lcsc"] = _SAME[(_p["value"], _p["fp"])]
# MainBoardNucleo fix 2 (re-check must-fix 2): fitted lines whose LCSC code is still to find (TBD parts, generic headers,
# parts to size). check_netlist.py fails any OTHER fitted part whose code is "unknown", so a part can't lose its code
# unnoticed (as the 11 three-pad links did in the fix pass). Remove a line here when its code is found.
# MainBoardPlacement (placement study): the ports that used to face the old right edge (x 250) now sit mid-board, so
# their cables leave upward: vertical Micro-Fit 3.0, same pins and pad row. Codes for the vertical parts TO FIND.
MF2V = "Connector_Molex:Molex_Micro-Fit_3.0_43650-0215_1x02_P3.00mm_Vertical"
MF4V = "Connector_Molex:Molex_Micro-Fit_3.0_43650-0415_1x04_P3.00mm_Vertical"
for _p in PARTS:
    if _p["role"] in ("J_WS2", "J_WS3", "J_WS4", "J_START_SENSE"):
        _p["fp"] = MF4V if _p["role"] != "J_START_SENSE" else MF2V
        _p["lcsc"] = "unknown (MainBoardPlacement: vertical Molex %s, TO FIND)" % ("43650-0415" if _p["fp"] == MF4V else "43650-0215")
        _p["note"] += (". MainBoardPlacement: VERTICAL Micro-Fit (the old right edge is now mid-board; the cable leaves "
                       "upward). Same mating plug as the horizontal part")
LCSC_TO_FIND = {
    ('J_SD', PH % "1x05"),   # 2026-12-30: SD header beside J2105
    ('J_WS2', MF4V), ('J_WS3', MF4V), ('J_WS4', MF4V), ('J_START_SENSE', MF2V),   # MainBoardPlacement
    ('120R', R0603),
    ('1R', R0603),
    ('1uF C0G 25V 5%', C1206),
    ('27R 5W wirewound (e.g. Vishay AC05, TBD)', R5W),
    ('470R 5W', R5W),
    ('5A mini blade', 'Fuse:Fuseholder_Blade_Mini_Keystone_3568'),
    ('BUK9M120-100EX (candidate)', LFPAK33),
    ('BZT52C6V2', SOD123_),   # MainBoardChargerSW 2: D802, was BZT52C5V6 (also to find)
    ('JP_WDT', 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical'),
    ('J_BRAKE_BYPASS', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'),
    ('J_CANTERM', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical'),
    ('J_MODE', 'Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical'),
    ('J_OLED', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical'),
    ('J_RELAY', MF6),
    ('J_TFT', 'Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical'),
    ('J_TRACKER', 'Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical'),
    ('J_UART0', 'Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical'),
    ("N-FET 60V >=0.5A, Rds(on) spec'd at Vgs 2.5V (TBD)", SOT23),
    ("N-FET 60V SOT-23, Rds(on) spec'd at Vgs 2.5V (TBD)", SOT23),
    ('P-FET -60V >=1.5A SOT-23 (TBD)', SOT23),
    ('P-FET 60V >=30A low Rds(on) (e.g. SQD50P06-15L, TBD)', TO252),
    ('P-FET 60V >=3A (TBD)', TO252),
    ('P-FET 60V >=5A (TBD)', TO252),
    ('PTC 0.5A hold 16V (TO SIZE)', F1812),
    ('Thermal cutoff, Tf ~130 C, >= 1 A at 50 VDC (TBD)', 'Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal'),
}
for _p in PARTS:
    if _p["role"] == "J_PORT_R":
        _p["note"] += (". HARNESS (Draft12c): L means the robot's left on both power boards. The rear board is mounted "
                       "turned 180 deg, so its L terminals sit on the robot's right; the harness crosses: rear L to the "
                       "robot's left rear motor. Motor leads aren't reversed on either side; forward DIR is a per-side "
                       "firmware setting fixed at the first wheels-off test")
    if _p["role"] in ("J_PORT_F", "J_PORT_R"):
        _p["lcsc"] = "C277384 (Molex 430452400, LCSC 686 in stock, 2026-12-23; Wave Soldering at JLCPCB)"

PWR_FLAGS = {
    "p1": ["PACK_IN", "GND", "PACK_PROT", "SAFETY_24V", "MOTOR_BUS"],
    "p2": ["3V3_BUCK"],
    "p3": ["USB_VBUS"],
    "p7": ["SW_PRE", "PW_VCC", "RDY_VCC"],  # PW_VCC: U_PRE_WIN fed from K_BUF (logic output) through R_PW_VCC
    "p10": ["GATE_12V"],
    "p11": ["TRK_VIN", "TRK_5V"],
    "p15": ["MOD_VIN", "MOD_3V3"],   # Draft7: module power through Q_MOD; MOD_3V3 comes from the module itself
    "p20": ["SENS_VIN"],             # Draft11: wheel-sensor supply through Q_SENS
    "p21": ["NUC_VIN", "5V_AUX", "5V_EXP"],   # MainBoardNucleo: from MOD_VIN (bucks). Fix 2: EXP_3V3 is the LDO output itself
}

# ---------------------------------------------------------------- sheet notes
NOTES = {
    "root": [
        "ROBOT MAIN BOARD V1 -- DRAFT, NOT FOR FAB. Generated by Hardware/V1/Scripts/build_schematic.py from Scripts/design.py.",
        "PINS ARE FIRMWARE'S 2026-12-23 PLAN. ASSUMPTIONS A1-A9 ARE PENDING THE OWNER (see the README's table).",
        "ASSUMED A1: split -- this main board plus two identical power boards (front, rear) on locking 24-pin cables.",
        "ASSUMED A2, A3: power-board FETs and heatsink are the power board's (no effect on this board).",
        "MainBoardNucleo (Wags, 2026-12-26): the H7 is a NUCLEO-H755ZI-Q plugged straight onto four Zio sockets (sheet 15); its power and I/O on sheet 21.",
        "ASSUMED A6: the B stop is Firmware's choice: no board effect.",
        "FIRMWARE PRECONDITION (their C1): no driving on V1 until Firmware's 'loss of motor power = B' handling is built and reviewed.",
        "H7Main: A BROKEN CHARGER-INHIBIT WIRE READS AS 'CHARGER IN' on CHARGER_PRESENT: the 68k end-of-line resistor at the XLR socket and the window on sheet 8.",
        "ChargerSoftware (Owner, 2026-12-30): THE CHARGER LOCKOUT IS FIRMWARE-ONLY AS BUILT. The charger signal doesn't reach K1's coil or the Start AND.",
        "  Firmware refuses to arm on CHARGER_PRESENT. JP_CHG_OVR (sheet 8, open solder jumper) forces 'no charger' for a field fix.",
        "  ChargerFallback: the old hardware gate stays as DNP Q_CHG/R_CHG_PD + bridged JP_CHG_Q, JP_CHG_AND (sheet 7). If Firmware's",
        "  lockout fails its bench test: cut both bridges, fit Q704 and R708, bridge JP_CHG_AND to CHG_OK_BUF.",
        "H7Main: MODE B (fitted): the H7 module drives the PWM / MDDS30 serial, the heartbeat and the safety I2C bus; the ESP32 talks to it over SPI.",
        "  Mode A (ESP32 does it all): unfitted 0R links marked MODE-A FALLBACK (the Owner keeps them). 3-pad either/or: never both.",
        "GROUND: one star point at the pack-negative bus bar: this board's PACK- and both power boards' BUS- on one bolt (see sheet 18).",
        "(DNP) = not fitted. TBD / TO SIZE / TO VERIFY values are open items: see Hardware/V1/README.md.",
    ],
    "p4": [
        "PINS PENDING THE OWNER (Firmware's 2026-12-23 plan).",
        "ASSUMED A7: BRAKE_RELEASE moves to the TCA9535 (P03); GPIO23 is TFT MOSI.",
        "ASSUMED A9: TFT on GPIO2 (SCK), GPIO15 (CS), GPIO5 (DC), GPIO23 (MOSI). GPIO12 never used.",
        "GPIO25/33/4/14: mode A = PWM L/R, heartbeat, wheel sensor 4; mode B = SPI SCK/MOSI/MISO/CS to the H7 (links, sheet 15).",
        "Draft11: GPIO27/26/34 = wheel sensors 1-3 (PCNT). TRK_PWR_EN, MODEM_PWRKEY, CHARGER_PRESENT moved to U504 P10-P12.",
        "  CHARGER_PRESENT no longer wakes the ESP32 from deep sleep (it was ext1 on GPIO34): Firmware to decide.",
        "GPIO13: LNK_ID_B (fitted, H7Main) reads high = mode B; LNK_ID_A (DNP, mode-A fallback) reads low = mode A.",
        "J_UART0 has NO POWER PIN on purpose (a USB-serial adapter can't back-feed 5 V).",
        "GPIO35/36: matched /15 dividers, 0.1 %. PACK_SENSE divider is switched on its top (P-FET) from PERIPH_EN.",
        "GPIO35 = motor supply after the contactor: still present ~3.9 s after the bleed starts (to 11.6 V, EST; measure) = welded contactor.",
        "  2026-12-30: allow ~5.2 s worst case (EST): the 1.34 s hold + 470R +5% x 8.45 mF x ln(29.4/11.6) = 3.88 s.",
        "  Coasting wheels can hold the bus up longer (back-EMF through the drivers' body diodes).",
        "P1 (ESTOP_SENSE) is valid only with 3V3_PERIPH on (Draft8: its pull-up moved to PERIPH to save idle current).",
        "MainBoardOptoInputs: Start sense (J402) through U_SS_OPTO (LED from 3V3 via 330R + BAS416, only while pressed);",
        "  J402-2 is GND. Dark opto = no wake. Not galvanic isolation: the LED loop is on our 3V3 and GND.",
    ],
    "p7": [
        "K1 self-holding: STOP_RET -> [Q_START || K1 contact A] -> K1 coil -> Q_WDT -> Q_STR -> [JP_CHG_Q || Q_CHG] -> Q_K1_ALLOW -> GND.",
        "  Start pulse ~50 ms. AS BUILT (ChargerSoftware, Owner 2026-12-30): JP_CHG_Q BRIDGED, Q_CHG and R_CHG_PD DNP; JP_CHG_AND",
        "  bridged 1-2 (U_AND's 3rd input on 3V3). The charger lockout is firmware's: it holds K1_ALLOW low (mode B) with a charger in.",
        "  FALLBACK (if Firmware's lockout fails its bench test): CUT JP_CHG_Q, FIT Q704 + R708, CUT JP_CHG_AND 1-2, BRIDGE 2-3.",
        "LEAD CHANGE (Draft9): CON_EN = CON_PRE AND (BUS_RDY OR CON_EN): the contactor may close only once MOTOR_BUS >= ~85 % of",
        "  CHAIN_K (U_BUS_RDY), then holds for the arm. A failed precharge never closes K-main onto an empty bus.",
        "ASSUMED A8: e-stop as Draft6 (motor-line e-stop with an auxiliary NC contact). ASSUMED A5: 40 A per wheel, 60 A limit.",
        "Draft7: REMOTE_START (TCA9534 P4) joins START_RAW through D_RS: same debounce, edge-only one-shot and AND as the button.",
        "Draft7: Q_STR opens the coil path for 0.24-0.41 s on an H7 NRST falling edge (mode B, sheet 6).",
        "Draft7: Q_DIS_HOLD keeps the bus bleed off for the brake-then-coast hold (DRV_HELD, ~1 s, sheet 17).",
        "CONTACTOR: one LEV100 assumed. TO SIZE after N2 (160 A design point against 100 A continuous). J_CONTACTOR2 stays DNP.",
        "A fault always wins over Start: the Start edge pulse is ANDed with WDT_OK; a press during a fault is spent.",
        "  As built the charger is not a hardware fault here (ChargerSoftware): firmware's K1_ALLOW refuses the arm; U_AND's 3rd input",
        "  is on 3V3 through JP_CHG_AND. In the fallback build it is CHG_OK_BUF again, as the old design.",
        "Stop loop: motor-line e-stop's AUX NC contact -> radio-stop NC. It is upstream of the K1 coil and contact B.",
        "J_STOP shorting plug = NO EXTERNAL STOP: BENCH ONLY. J_STOP has GND between STOP_OUT and STOP_RET.",
        "ESTOP_SENSE: option A (fitted) = e-stop's 2nd contact on J_STOP 5-6; option B (DNP) = divider from STOP_RET.",
        "MainBoardOptoInputs: ESTOP_SENSE and Start go through optos (U_ES_OPTO, U_ST_OPTO): 330R + BAS416 + LED to the",
        "  cable pin, 10k output. J_STOP 7 is GND, 8 the Start LED. A dead opto reads pressed / no Start. No galvanic separation.",
        "K_BUF = CHAIN_K live (K1_SENSE) AND K1's coil energised (U_K1_ON, Draft5) AND ARMED_L (U_ARM, Draft6: set by START_GATE,",
        "cleared whenever K1_ON is low): a welded K1 can't arm, nor re-arm after a trip without a real Start.",
        "SEQUENCE: K_BUF up -> precharge for PRE_WIN (1.72-2.21 s, then OFF whatever happens) -> contactor after 0.63-0.80 s ->",
        "  PRE_WIN ends -> PRE_DONE = PD_OK (independent timer, >= 1.25 s) -> SW delay 0.04-0.11 s -> SW_24V",
        "  (1.76 / 2.02 / 2.33 s after CHAIN_K, min > 1.2 s). Draft10: R_PRE 27R: >= 93.7 % of 8.45 mF at 0.63 s; Draft9 bus-ready gate.",
        "  only while MOTOR_BUS is within ~0.5 V of CHAIN_K (comparator) [or AUX contact, DNP]. Once on, OFF only below ~60 % (25 V).",
        "PRE_WIN too short (timer part open) or never ending: PRE_DONE latches 0 / never sets, so SW_24V never comes on.",
        "Timers: C0G ratio timers read by TLV7031 comparators against taps of K_BUF (no '123 on this chain since Draft4).",
        "CHAIN_K drops or K1's coil drops -> Q_CON, precharge, PRE_DONE and SW_24V off at once; every delay resets fully; D_CHAINK_NEG holds CHAIN_K above ~-0.5 V.",
        "See Exports/RobotBoardV1-Draft7-2026-12-23-SafetyChain.svg for the chain as a circuit (keyed to these designators).",
        "DNP EN-pulse on re-arm: rebooting the ESP32 stops the heartbeat, so K1 drops again. Owner to weigh.",
        "J_CONTACTOR2 (DNP): OWNER'S CALL. Coil via an added e-stop contact block or pilot relay, not CHAIN_K.",
        "Bus bleed: 470R 5W; PTC is a fault fuse only (TO SIZE). Bus falls in ~3 s (drivers' capacitance; measure).",
        "FRAME WIRING (not on this board): a second regen diode goes across the motor-line e-stop.",
        "FIRMWARE PRECONDITION: no driving on V1 until 'loss of motor power = B' firmware is built and reviewed.",
    ],
    "p8": [
        "ChargerSoftware (Owner, 2026-12-30): FIRMWARE-ONLY LOCKOUT AS BUILT. CHG_OK drives U801 -> CHARGER_PRESENT (U504 P12, M4 via LNK_CHG_B),",
        "  plus the fallback's DNP Q_CHG/R_CHG_PD and U_SCHMITT B (CHG_OK_BUF to the bridged-away pad of JP_CHG_AND, sheet 7).",
        "  JP_CHG_OVR (open 3-pad solder jumper, middle pad GND): one blob = CHARGER_PRESENT forced 'no charger' AND U504 P14",
        "  (CHG_OVR_N) reads LOW = override on. SILK: 'CHG OVR: bridge = no charger'. Field fix only, if firmware wrongly reads a charger.",
        "H7Main (checker: keep): a BROKEN INHIBIT WIRE reads as 'CHARGER IN' on CHARGER_PRESENT (firmware won't arm). Needs a 68k",
        "  END-OF-LINE RESISTOR in the robot's XLR charge socket, pin 3 to pack negative. Without it the board reads 'open wire'.",
        "  CHG_INH_N: charger in ~0.4 V / unplugged ~1.8 V / open ~3.2 V; window 0.286-0.714 x 3V3 -> CHG_OK. P13 = CHG_WIRE_OK.",
        "Connector pinout to be metered: XLR pin 2 vs 3 is disputed.",
    ],
    "p9": ["ASSUMED A7: BRAKE_RELEASE is TCA9535 P03 (was GPIO23). HIGH = release (polarity change from today's relay: tell Firmware).",
           "Draft7: two 8.2 V zeners on BRAKE_G12 (one can fail open). Brake senses to TCA9535 P14-P17 (logged only).",
           "LEAD CHANGE (Draft8): BRAKE_GATE also needs SHORT_OK AND the bus good (U_BRK_OK): a short trip engages the brakes in hardware",
           "  at once. Cost: brakes release only with 3V3_PERIPH on and the bus >= ~13 V; the bypass shunt is inside it.",
           "BRAKE_GATE = (BRAKE_RELEASE OR J_BRAKE_BYPASS) AND SW_24V on AND SHORT_OK AND BUS_GOOD_BRK: brakes engage the moment SW_24V",
           "  drops or a short trips, and ~30 ms (17-42) after the bus falls below ~12 V; the bypass can't override any of them.",
           "Draft9 (D8-S2): BUS_GOOD_BRK = BUS_GOOD_FAST through 27k / 1 uF + Schmitt U_BG_SCH: brief sags don't chatter the brakes.",
           "  The drivers keep the fast copy (BUS_GOOD_FAST, also TCA9535 P11). Draft9 (stock): U_BRK 1G32 + U_BRK_SB 1G08 replace the 1G3208.",
           "Draft3: BRAKE_GATE is level-shifted to GATE_12V (BRAKE_G12), which exists only while SW_24V is on.",
           "J_BRAKE_BYPASS: fit its one shunt until Firmware writes brake control.",
           "SW24_SENSE also goes to TCA9534 P6 (firmware sees SW_24V on while not armed = Q_SW24 shorted)."],
    "p10": ["Assumes a 24 V pump. Soft start by firmware PWM."],
    "p11": ["Draft7: Q_TRK switches the tracker buck's input (its shutdown current is 5.3 uA typ, no max); EN tied to VIN."],
    "p12": ["Draft7: J_POWERSTAGE and the HY2.0 MDDS30 ports are gone; the MDDS30 TX leaves on drive-port pin 22 (adapter cable).",
            "Inverting Ioff buffers from 3V3_MOTOR, enabled only with the jumper in 'MDDS30' AND no power board present (sheet 17).",
            "Draft11: pin 22 = AT_LIMIT_N (power board, open-drain) / MDDS_TX (MDDS30 mode only). H7Main: one pull-up, to 3V3_MOTOR",
            "  (sheet 18); 330R from each buffer. With PERIPH off in MDDS30 mode the MDDS30's RX idles high while the bus is up."],
    "p5": ["Draft7: U_EXP (0x20) is on the SAFETY bus (mode links, sheet 15); U_EXP3 (0x22) on the ESP32's own segment.",
           "Address map (Draft8, B1): safety bus 0x20 (U501), 0x21 (TCA9535), 0x4A/0x4B (ADS7828), 0x4C (DAC7574); ESP segment 0x22, OLED 0x3C.",
           "  0x48 is RESERVED: the DAC7574's broadcast address (write only, any A1/A0). NEVER WRITE TO 0x48. No general-call responders.",
           "  In mode A (fallback) the two segments are one bus through LNK_SDA_A/LNK_SCL_A; the map holds for both. Mode B: separate.",
           "Draft9 (Firmware): PERIPH_OK on U504 P5 (100k from 3V3_PERIPH, 1M to GND): LOW with PERIPH off, HIGH with it on.",
           "  Check it before trusting P1 (ESTOP_SENSE) or the jumper bits P04/P05."],
    "p6": ["Draft7: U_STR NRST stretcher (mode B only, LNK_STR_B). 10 nF on NRST on the module; scope a software reset.",
           "Draft8: 0.29-0.49 s. Pull-up: LNK_STRPU_B (MOD_3V3, mode B, fitted) / LNK_STRPU_A (3V3, mode A, DNP): no feed into a dead module.",
           "In mode B, powering the module off (MODULE_PWR_EN low) makes one NRST edge: K1 drops (a dead module = stop).",
           "FIRMWARE RULE (agreed, S4): both cores set WW1RSC = WW2RSC = 1 at every boot and read it back each tick; a 0 blocks",
           "  arming. No CPU-local resets in the field (they don't reach NRST). Bench scope test includes an M4 SYSRESETREQ."],
    "p15": ["MainBoardNucleo (2026-12-26): V1 is built in MODE B: the Nucleo owns the heartbeat, the safety bus and the motor drivers' lines.",
            "LINKS: each A/B pair that shares a line is ONE 3-pad part: R419 (GPIO13 ID strap), R602 (heartbeat), R613 (stretcher",
            "  pull-up), R1533/R1535 (PWM L/R), R1537/R1539 (safety SDA/SCL), R1541/R1543 (their pull-ups), R1548 (GPIO14), R781",
            "  (K1_ALLOW). One 0603 across 1-2 = A or 2-3 = B, never both; the Fit field and footprint (ModeLink_3Pad_0603_FitB in",
            "  this build) say which. Other links: LNK_<name>_B fitted,",
            "  LNK_<name>_A unfitted (the Owner keeps mode A). SILKSCREEN: MODE LINK, CHANGE ONLY WITH POWER OFF.",
            "NUCLEO-H755ZI-Q on its four Zio sockets CN7 (2x10), CN8 (2x8), CN9 (2x15), CN10 (2x17): 2.54 mm THT female, 8.5 mm",
            "  body, hand-soldered by the Owner with the Nucleo plugged in as the jig. Pin map: Research/2026-12-26-NucleoPinMap-V2.md",
            "  (V2.1 + Firmware's agreement). The M_* nets are J1501's old logical interface. Unused socket contacts: unconnected.",
            "POWER: NUC_VIN (~7.7 V, sheet 21) on CN8-15: THE NUCLEO'S JP2 MUST BE ON 3-4 (VIN). MOD_3V3 = the Nucleo's 3V3 (CN8-7).",
            "  NEVER connect CN8-9 (5V) or morpho CN12-8 to our rails (both are two-way). ST-LINK USB: power the robot first.",
            "Every line between this board and the Nucleo has a 100-330R series resistor (I2C2/I2C4 excepted: pull-ups to MOD_3V3",
            "  only); lines into the Nucleo are buffered from MOD_3V3 (Ioff), so a powered board can't back-feed an unpowered",
            "  Nucleo. M_CHG pulled up (open = charger in), M_KBUF down.",
            "H7 NRST (CN8-5): open-drain only (Q_NRST from U_EXP3 P1), never driven high. BOOT0: none (morpho only; Nucleo R36 holds it low).",
            "GPIO14 IS SHARED: wheel sensor 4 in mode A (LNK_E14_A), SPI CS in mode B (the H7 then counts all four).",
            "K_BUF (chain closed: low = break) reaches PE6 (TIM1_BKIN2, CN9-20) and PA8 (TIM8_BKIN2, CN10-4). K1_ALLOW = PE0 (CN10-33).",
            "Accepted gap (Owner): a broken MDDS30 command wire: e-stop only."],
    "p16": ["ASSUMED A1: two power boards (front, rear). ISENSE, TEMP, REGEN_I and REF_SENSE are DIVIDED to <= 2.4 V (4.8 V worst case): NO clamp",
            "  diodes to 3V3, so a power board's live bus (robot pushed while parked) can't push current into this board's 3V3.",
            "ADCs on always-on 3V3. Inputs sized for ~10k series R at the power board: ISENSE/REGEN_I 100k/100k + 15 nF (~200 Hz), TEMP 1M/1M + 100 nF.",
            "REGEN_I: mid-scale = 0 A; read it as REGEN_I - REF_SENSE (U1603 pairs CH0/1 front, CH2/3 rear). Regen flag ~146 A per board.",
            "ADS7828: reference internal 2.5 V (firmware). PD1 = 1 in every command while awake; PD1-0 = 00 only before deep sleep.",
            "ADS7828 U1603: REGEN_I and REF_SENSE are read SINGLE-ENDED and subtracted (never differential: -IN max +-0.2 V from GND).",
            "DAC7574 powers up and resets to zero scale; Draft9: VREF = DAC x 0.625 (10k / 20k with the power board's 100k), 0-2.15 V.",
            "  FIRMWARE CAPS THE DAC CODE (full scale can reach ~121 A at the best DRV8701 corner). VREF is held at 0 V while the bus is low (Q_VREF_x)."],
    "p17": ["DRV_SLEEP_EN = [hold of (K_BUF AND MB_SEL AND ESTOP_OK)] AND DRIVE_EN AND jumper 'On-board' AND NOT LOW_BUS AND NOT SHORT_TRIP.",
            "Draft9 (D8-S1): the trip latch powers up TRIPPED: supervisor U_POR (TPS3808G30, 2.79 V) holds POR_OK low below 2.75-2.83 V",
            "  and 12-28 ms after; any PERIPH dip below that re-trips it. A normal power-up clears it at once: ~CLR wins (Q low, ~Q high).",
            "  If PERIPH comes up or dips mid-drive it stays tripped until motor power is cut.",
            "Draft8 (LEAD CHANGE): SHORT_OK and BUS_GOOD_BRK (filtered) also gate the brakes (sheet 9): a short trip engages them in hardware.",
            "BUS_GOOD_FAST = the fast low-bus output (U_LOWBUS): drivers, U_RUN, TCA9535 P11. The brakes get BUS_GOOD_BRK (~30 ms filter).",
            "The hold (~1 s) acts on the way down only; LOW_BUS and SHORT_TRIP act at once. PWM is gated by K_BUF AND BUS_GOOD_FAST (brake at once).",
            "AFTER A LONG TRIP'S COAST, FIRMWARE WITHHOLDS THE HEARTBEAT -> THE CONTACTOR OPENS. (A SHORT TRIP now engages the brakes at once.)",
            "Trip latch: set by any SHORT_N, or any NFAULT_N once the bus is good and ~5 ms after DRV_SLEEP_EN rises; clears only",
            "  once motor power is cut (MOTOR_BUS < ~4.9 V, or K_BUF low and the hold over). All on 3V3_PERIPH: nothing parked.",
            "3V3_PERIPH MUST BE ON TO DRIVE. With it off every output here is low (drivers asleep, bleed as Draft6)."],
    "p18": ["ASSUMED A1: two identical drive ports. MOLEX NUMBERING: ROW 1 = PINS 1-12, ROW 2 = 13-24, THE SAME AS THE POWER BOARD",
            "  (43045-2412 there). The power board uses the same table, so the cable is pin-for-pin and can't swap.",
            "Every output: own gate per port, 100R series, low whenever the bus is low (DIR, DRV_SLEEP_EN) or the chain is off (PWM);",
            "  VREF is clamped to 0 V by Q_VREF_x. Open-drain flags pulled up to 3V3_PERIPH only (nothing pulls up while parked).",
            "GROUND: ~10 % of the bus current can return through each cable's 7 GND pins unless both boards meet at one point.",
            "  STAR POINT at the pack-negative bus bar: this board's PACK- and both power boards' BUS- on one bolt (lead's pick).",
            "Mode jumper J_MODE: 1-2 On-board, 2-3 MDDS30, none = both dead. CHANGE ONLY WITH POWER OFF.",
            "  Draft9: ONB_N / MDD_N have 1M pull-downs: with PERIPH off they read LOW (not floating). Not a PERIPH test: use PERIPH_OK.",
            "PIN 24 = REF_SENSE (was GND; lead + Firmware 2026-12-23): the power board's INA240 mid-rail ref through ~10k. 7 GND pins.",
            "PIN 22 = AT_LIMIT_N (Draft11): the power board's open-drain 'DRV8701 at its current limit' (>= ~30 ms). 10k to",
            "  3V3_PERIPH, 10k + 1 nF to U504 P06 (front) / P07 (rear) and to the module. FIRMWARE: while it is low, take",
            "  both of that board's wheels at the cap. MDDS_TX drives this pin only in MDDS30 mode.",
            "FIRMWARE CROSS-CHECKS (with Firmware), both LATCHED faults: (1) loose BUS-: a board's wheel currents (ISENSE) over ~20 A",
            "  while its bus current (REGEN_I - REF_SENSE) reads far less, held ~200 ms; (2) dead or sagging power-board rail: TEMP",
            "  outside the NTC's range, or REGEN_I at rest far from mid-scale. REF_SENSE vs this board's GND shows the ground shift."],
    "p20": ["Draft11 (Owner via Wags): four wheel-speed sensors on a tone ring; teeth = a firmware setting. Design rate 1 kHz/channel.",
            "Default sensor: Allegro ATS667LSGTN-T Hall gear-tooth IC (open-collector, 4-24 V, <= 12 mA), 5 V: JP_WSn_5V FITTED.",
            "Inductive NPN (LJ12A3-4-Z/BX class, 6-36 V, ~400 Hz only): REMOVE JP_WSn_5V (11.0 V) and fit 22k for R_WSn_S.",
            "Each channel: own TPS7A4001 LDO (51-200 mA limit, thermal shutdown): a cable short drops only that channel.",
            "SENS_VIN switches with PERIPH_EN (Q_SENS): zero parked current. Firmware ignores the counts while PERIPH is off.",
            "Mode A: GPIO27/26/34/14 (PCNT via the GPIO matrix). Mode B: J1501 29/30/32/33 (H7 timers). Port pin 3 spare."],
    "p21": ["MainBoardNucleo: all of this sheet runs from MOD_VIN (switched pack, U504 P0) and MOD_3V3 (the Nucleo's 3V3): zero parked.",
            "MainBoardOptoInputs: bumpers through U_BUMP1_OPTO / U_BUMP2_OPTO (LED from MOD_3V3 via 330R + BAS416, ~4.5 mA each while",
            "  not hit); N_BUMPn = collector, 10k to MOD_3V3. Dark opto = HIGH = hit. No galvanic separation (our MOD_3V3 and GND).",
            "NUC_VIN: LMR36520, 100k / 15.0k = 7.67 V into the Nucleo's VIN (UM2408 Table 5: 7-11 V, 450 mA at 7-9 V; JP2 on 3-4).",
            "  5V_AUX: LMR36520, 100k / 24.9k = 5.02 V: display (5V_DISP, PTC), relay board (5V_RLY, PTC), expansion (5V_EXP, PTC).",
            "EXP_3V3 (fix 2): its own AP2112K-3.3 on 5V_AUX, no PTC: it folds back to 50 mA typ into a short (Diodes",
            "  AP2112 p.8); budget 100 mA. It never touches MOD_3V3.",
            "BACK-FEED: Nucleo pins see only Ioff buffer outputs (MOD_3V3), 330R/100R series parts and pull-ups to MOD_3V3. Accepted",
            "  (fix 2, re-check N4): ~0.35 mA per I2C line from an externally powered device through our 4.7k pull-ups into MOD_3V3;",
            "  AND, with the Nucleo unplugged or unpowered and MOD_VIN on, modules on our EXP_3V3 can pull Nucleo pins up: I2C2/I2C4",
            "  through 4.7k. And the display module, from its OWN LDO (on 5V_DISP, which is on whenever 5V_AUX is; not EXP_3V3): its",
            "  10k pull-ups R1-R3 are on SD_CS, MOSI and SCK only, so through them and our 100R into SD CS (PG6), MOSI (PB2) and SCK",
            "  (PC10), ~0.3 mA per line. The MSP2202 has NO pull-up on TFT_CS or TFT_RESET: display CS (PA4, not FT) and RST (PC7) can",
            "  only be fed through the panel controller's own pins: to measure. R1 holds SD_CS high through a Nucleo reset (this module).",
            "  Bench: README MainBoardNucleo open item 11.",
            "DISPLAY HEADER J2105 (2026-12-30): a generic SPI display, 1x9: 1 5 V in (5V_DISP, PTC; the module makes its own 3.3 V),",
            "  2 GND, 3 CS, 4 RST, 5 DC, 6 MOSI, 7 SCK, 8 BL, 9 MISO through the 0R link R_MISO_LINK. Logic is 3.3 V only. BL is a",
            "  logic-level enable or PWM (~2.5 mA into the module's transistor), not a backlight supply. SPI3: SCK PC10, MOSI PB2,",
            "  MISO PC11 (through U_EXPBUF1), CS PA4, DC PB1 (CN9-7), RST PC7 (CN7-11), BL PF6. SD HEADER J2107: CS PG6, MOSI,",
            "  MISO, SCK, NC. Port E (PE3/PE4 were RST/DC) is reserved for the M4 and the safety lines (Owner, 12-30).",
            "  CN9-11 = PF11 (M_PACK) through SB40 (on, default). SB39 must stay off (default); fitted, it puts PB8 (CAN RX, CN7-2) onto the pack divider.",
            "  J1 WARNING: J2105 feeds 5 V, so an MSP2202-type module's J1 must be OPEN; J1901 feeds 3.3 V, so J1 must be SHORTED.",
            "  A module set up for one header must not go on the other.",
            "EXPANSION: inputs (UART RX, encoders, SPI3 MISO) AND outputs (UART TX, PWM 1-4) pass Ioff buffers on MOD_3V3, then 330R.",
            "  ESD footprints (rail-less TVS, DNP until picked) on every off-board signal line. I2C4 through 100R.",
            "PWM 1/2 (PF7 TIM17, PA3 TIM5) are NOT under the K_BUF break; PWM 3/4 (TIM8) are. Pull-downs both sides of the buffer.",
            "  Any load on them that can move or hurt takes its power from the switched motor bus (Firmware).",
            "CAN-FD: MCP2562FD, VDD 5V_AUX, VIO MOD_3V3 (RXD can't exceed MOD_3V3), STBY tied low (normal). 120R by jumper J_CANTERM.",
            "BUMPERS: NC switch to GND; pull-up to MOD_3V3, 10k + 100 nF (1 ms closing, 2 ms on a hit), clamp. HIGH = hit or broken wire.",
            "RELAY BOARD: PG14 RELAY_EN (pull-down: off at reset) and I2C2 (the relay board's alone since 2026-12-30). Brakes are on this board, not the relay board."],
    "p19": ["ASSUMED A9: the Owner's 2.5 in SPI TFT. GPIO2 must be low or floating at boot (100k pull-down); GPIO15 high at boot is normal.",
            "J_TFT (2026-12-30): 1 3V3_PERIPH, 2 GND, 3 CS, 4 RST, 5 DC, 6 MOSI, 7 SCK, 8 BL (a 9-pin module's pin 9, MISO, is",
            "  unused and overhangs: no room for a 1x9). Pin 1 is 3.3 V.",
            "J1 WARNING: an MSP2202-type module's J1 link: open = 5 V in, shorted = 3.3 V in. J1901 feeds 3.3 V: J1 SHORTED. J2105 feeds",
            "  5 V: J1 OPEN. A module set up for one header must not go on the other (5 V on a J1-shorted module's 3.3 V rail).",
            "J_ESPPROG (DNP): program only (EN, IO0, UART0). No ESP32 JTAG. Pinout TO VERIFY against Espressif's ESP-Prog guide."],
}
