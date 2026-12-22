"""Robot main board V1 -- DRAFT design data (source of truth for the schematic).

Every part: ref, lib symbol, value, footprint, LCSC (or "unknown"), DNP flag,
pin -> net map, plus an optional role (the spec's name, e.g. Q_WDT) and note.
build_schematic.py turns this into KiCad sheets.  Net "NC" = no-connect flag.

Spec: Hardware/V1/DesignSpec-V1-Draft.md at 2e92382 (ElectricalTeam lead, 2026-12-22).
Pins are Firmware's proposal, pending the Owner.  Part numbers are candidates.
"""

# ---------------------------------------------------------------- footprints
R0603 = "Resistor_SMD:R_0603_1608Metric"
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
HTSOP8 = "Package_SO:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias"
VSSOP8 = "Package_SO:VSSOP-8_2.3x2mm_P0.5mm"
L_BUCK = "Inductor_SMD:L_Bourns_SRN6045TA"
PH = "Connector_PinHeader_2.54mm:PinHeader_%s_P2.54mm_Vertical"

# ---------------------------------------------------------------- sheets
# (key, file stem, title)
SHEETS = [
    ("p1", "PowerInput", "1. Pack input and protection"),
    ("p2", "Logic3V3", "2. Always-on 3.3 V, bench power mux, PERIPH switch"),
    ("p3", "UsbProgramming", "3. USB-C programming and bench power"),
    ("p4", "Esp32", "4. ESP32-WROOM-32E and its pins"),
    ("p5", "IoExpander", "5. TCA9534 I/O expander and OLED isolator"),
    ("p6", "Watchdog", "6. Hardware watchdog"),
    ("p7", "SafetyChain", "7. Safety chain: latch K1, Start logic, contactor, precharge, SW_24V, bus bleed"),
    ("p8", "ChargeInhibit", "8. Charge port inhibit"),
    ("p9", "Brakes", "9. Brake coil switches"),
    ("p10", "Pump", "10. Sprayer pump switch"),
    ("p11", "Tracker", "11. Tracker supply and header"),
    ("p12", "MotorPorts", "12. MDDS30 ports, Ioff buffers, select links, V2 header"),
    ("p13", "Stm32", "13. STM32H745ZIT6 block (ALL DNP)"),
    ("p14", "MotorStage", "14. Motor power stage (placeholder)"),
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
    return part(s, "U", "RobotBoardV1:LMR36520ADDAR", "LMR36520ADDAR (PINOUT TO VERIFY)", HTSOP8,
                {"1": "GND", "2": vin, "3": en, "4": "NC", "5": fb, "6": vcc,
                 "7": boot, "8": sw, "9": "GND"},
                lcsc="unknown (C1858395 is the FADDAR FPWM variant: NOT this part)", dnp=dnp,
                role=role,
                note="Project symbol copied from KiCad's LMR36510ADDA (same family, HSOIC-8 DDA). "
                     "Pin order not checked against the LMR36520 datasheet: PINOUT TO VERIFY.")


# ===================================================================== 1. power input
s = "p1"
CONN(s, 2, ["PACK_IN", "GND"], "Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal",
     role="J_PACK", lcsc="C98732",
     note="XT60PW-M, <=15 A board feed, pack side of the e-stop. Check which pad is + on the Amass drawing")
FUSE(s, "15A ATO", "PACK_IN", "PACK_FUSED", fp="Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin",
     lcsc="C352820 (Keystone 3557-2; stock footprint differs: TO VERIFY)", role="F_MAIN")
PFET_DPAK(s, "P-FET 60V >=30A low Rds(on) (e.g. SQD50P06-15L, TBD)", "RP_GATE", "PACK_FUSED", "PACK_PROT",
          role="Q_REV", note="Reverse-polarity P-FET (not LM74800: 413 uA Iq)")
R(s, "4.7M", "RP_GATE", "GND", role="R_REV_G", note="(24-15 V)/4.7M = 2-3 uA idle")
DZ(s, "BZT52C15", "RP_GATE", "PACK_PROT", role="DZ_REV", note="Vsg clamp 15 V")
DZ(s, "SMCJ33A (TVS)", "GND", "PACK_PROT", fp=SMC, lcsc="C332239 (check)", role="TVS_PACK")
CP(s, "100uF 63V", "PACK_PROT", "GND", note="Leakage counts in the idle audit")
C(s, "100nF 100V", "PACK_PROT", "GND", fp=C0805)
FUSE(s, "2A", "PACK_PROT", "SAFETY_24V", role="F_SAFETY", note="Feeds the stop loop and K1")
CONN(s, 2, ["MOTOR_BUS_IN", "GND"], MF2, role="J_MOTOR_BUS",
     note="Motor supply after the frame contactor: precharge target, sense and bleed only")
FUSE(s, "2A", "MOTOR_BUS_IN", "MOTOR_BUS", role="F_MBUS")
DZ(s, "SMBJ33A (TVS)", "GND", "MOTOR_BUS", fp=SMB, role="TVS_MBUS", note="Builder addition: regen spikes")

# ===================================================================== 2. logic 3.3 V
s = "p2"
LMR36520(s, "PACK_PROT", "PACK_PROT", "BUCK_FB", "BUCK_VCC", "BUCK_BOOT", "BUCK_SW", role="U_BUCK3V3")
C(s, "4.7uF 100V", "PACK_PROT", "GND", fp=C1210)
C(s, "4.7uF 100V", "PACK_PROT", "GND", fp=C1210)
C(s, "100nF 100V", "PACK_PROT", "GND", fp=C0805)
C(s, "100nF", "BUCK_BOOT", "BUCK_SW")
C(s, "1uF", "BUCK_VCC", "GND")
L(s, "10uH 3A", "BUCK_SW", "3V3_BUCK")
C(s, "22uF 10V", "3V3_BUCK", "GND", fp=C1210)
C(s, "22uF 10V", "3V3_BUCK", "GND", fp=C1210)
R(s, "1M 1%", "3V3_BUCK", "BUCK_FB", note="FB divider sized for idle (VFB = 1.0 V TO VERIFY)")
R(s, "432k 1%", "BUCK_FB", "GND")
C(s, "22pF (TBD)", "3V3_BUCK", "BUCK_FB", note="Feed-forward, per TI's calculator")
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
R(s, "1k", "CH_TXD", "U0RXD", note="Limits back-feed into an unpowered CH340C")
R(s, "1k", "U0TXD", "CH_RXD", note="Limits back-feed into an unpowered CH340C")
part(s, "Q", "Transistor_BJT:MMBT3904", "MMBT3904", SOT23, {"1": "AR_B1", "2": "CH_RTS", "3": "ESP_EN"},
     role="Q_AR_EN", note="Espressif two-transistor auto-reset")
part(s, "Q", "Transistor_BJT:MMBT3904", "MMBT3904", SOT23, {"1": "AR_B2", "2": "CH_DTR", "3": "ESP_IO0"},
     role="Q_AR_IO0")
R(s, "10k", "CH_DTR", "AR_B1")
R(s, "10k", "CH_RTS", "AR_B2")

# ===================================================================== 4. ESP32
s = "p4"
part(s, "U", "RF_Module:ESP32-WROOM-32E", "ESP32-WROOM-32E-N4", "RF_Module:ESP32-WROOM-32E",
     {"2": "3V3", "[1,15,38,39]": "GND", "3": "ESP_EN",
      "4": "PACK_SENSE",          # GPIO36 / SENSOR_VP
      "5": "START_SENSE",         # GPIO39 / SENSOR_VN
      "6": "CHARGER_PRESENT",     # GPIO34
      "7": "MOTOR_POWER_SENSE",   # GPIO35
      "8": "PUMP_ON",             # GPIO32
      "9": "MDDS_R_TX",           # GPIO33
      "10": "MDDS_F_TX",          # GPIO25
      "11": "MODEM_PWRKEY",       # GPIO26
      "12": "TRK_PWR_EN",         # GPIO27
      "13": "NC", "14": "NC",     # GPIO14, GPIO12: do not use
      "16": "GPIO13_ID",          # GPIO13: spare + board-ID strap
      "17": "NC", "18": "NC", "19": "NC", "20": "NC", "21": "NC", "22": "NC", "32": "NC",
      "23": "NC", "24": "NC",     # GPIO15, GPIO2: strapping
      "25": "ESP_IO0", "26": "HEARTBEAT",   # GPIO0, GPIO4
      "27": "MODEM_RX", "28": "MODEM_TX",   # GPIO16, GPIO17
      "29": "NC",                 # GPIO5: strapping
      "30": "GPS_TX", "31": "GPS_RX",       # GPIO18, GPIO19
      "33": "SDA", "34": "U0RXD", "35": "U0TXD", "36": "SCL",
      "37": "BRAKE_RELEASE"},     # GPIO23: UNCONFIRMED
     lcsc="C701341", role="U_ESP32", note="Pins per Firmware's table, pending the Owner")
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
R(s, "4.7k", "SDA", "3V3", note="I2C pull-ups on always-on 3V3")
R(s, "4.7k", "SCL", "3V3")
R(s, "4.7k", "PUMP_ON", "GND", note="Pump off through boot (HIGH = on)")
R(s, "4.7k", "BRAKE_RELEASE", "GND", note="Brakes held through boot (HIGH = release). GPIO23 UNCONFIRMED")
R(s, "10k", "MODEM_PWRKEY", "GND", note="'Not pressed' ASSUMED LOW: verify the tracker's PWRKEY")
R(s, "10k", "TRK_PWR_EN", "GND", note="Tracker off by default: 10k vs ~45k internal pull-up = 0.6 V")
R(s, "4.7k", "GPIO13_ID", "GND", note="Board-ID strap (V1 reads low)")
part(s, "TP", "Connector:TestPoint", "GPIO13", "TestPoint:TestPoint_Pad_D1.5mm", {"1": "GPIO13_ID"})
CONN(s, 2, ["START_SUP2", "START_RAW2"], MF2, role="J_START_SENSE",
     note="Start button's SECOND contact (sense/wake). Builder addition: J_STOP has no spare pins")
R(s, "1k", "3V3", "START_SUP2", note="Limits a shorted cable")
R(s, "100k", "START_RAW2", "GND")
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
NFET(s, "2N7002", "PERIPH_EN", "PS_DRV", "GND", role="Q_PS_DRV",
     note="On from PERIPH_EN; gate pull-down is the 100k on PERIPH_EN (sheet 2)")
R(s, "140k 0.1%", "PS_TOP", "PACK_SENSE", note="/15, matched to GPIO35")
R(s, "10k 0.1%", "PACK_SENSE", "GND")
CLAMP(s, "PACK_SENSE")
C(s, "100nF", "PACK_SENSE", "GND")

# ===================================================================== 5. IO expander + OLED isolator
s = "p5"
part(s, "U", "Interface_Expansion:TCA9534", "TCA9534PWR", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
     {"1": "GND", "2": "GND", "3": "GND", "4": "PERIPH_EN", "5": "ESTOP_SENSE", "6": "K1_SENSE",
      "7": "TCA_P3", "9": "TCA_P4", "10": "STM32_OK", "11": "EXP_P6", "12": "EXP_P7",
      "13": "TCA_INT", "14": "SCL", "15": "SDA", "8": "GND", "16": "3V3"},
     lcsc="C783615", role="U_EXP",
     note="TCA9534 (not -A), address 0x20, always-on 3V3, board side of the OLED buffer. P1 = stop loop open, P2 = K1 latched")
part(s, "TP", "Connector:TestPoint", "TCA_INT", "TestPoint:TestPoint_Pad_D1.5mm", {"1": "TCA_INT"},
     note="INT to a test point only (no free GPIO); open-drain, no pull-up fitted")
C(s, "100nF", "3V3", "GND")
R(s, "0R", "TCA_P3", "STM32_NRST", dnp=True, note="Mode B only")
R(s, "0R", "TCA_P4", "STM32_BOOT0", dnp=True, note="Mode B only")
R(s, "100k", "TCA_P3", "GND", note="No floating input (TCA side of the DNP link)")
R(s, "100k", "TCA_P4", "GND", note="No floating input (TCA side of the DNP link)")
R(s, "100k", "STM32_OK", "GND", note="Reads low with the STM32 block absent")
R(s, "100k", "EXP_P6", "GND")
R(s, "100k", "EXP_P7", "GND")
CONN(s, 4, ["EXP_P6", "EXP_P7", "3V3", "GND"], PH % "1x04", role="J_EXP_SPARE")
part(s, "U", "74xGxx:74LVC2G66", "SN74LVC2G66DCUR", VSSOP8,
     {"1": "SDA", "2": "ISO_SDA", "7": "3V3_PERIPH", "5": "SCL", "6": "ISO_SCL", "3": "3V3_PERIPH",
      "4": "GND", "8": "3V3"}, role="U_OLED_SW",
     note="Kept because the TCA4307's unpowered pin state isn't confirmed here: remove if it is high-Z unpowered")
C(s, "100nF", "3V3", "GND")
part(s, "U", "RobotBoardV1:TCA4307", "TCA4307 (PINOUT TO VERIFY)", "Package_SO:VSSOP-8_3x3mm_P0.65mm",
     {"1": "3V3_PERIPH", "2": "OLED_SCL", "3": "ISO_SCL", "4": "GND", "5": "NC", "6": "ISO_SDA",
      "7": "OLED_SDA", "8": "3V3_PERIPH"}, role="U_OLED_BUF",
     note="Hot-swap I2C buffer, powered from 3V3_PERIPH. Project symbol: pinout assumed LTC4307-compatible, TO VERIFY")
C(s, "100nF", "3V3_PERIPH", "GND")
R(s, "4.7k", "OLED_SDA", "3V3_PERIPH")
R(s, "4.7k", "OLED_SCL", "3V3_PERIPH")
CONN(s, 4, ["3V3_PERIPH", "GND", "OLED_SCL", "OLED_SDA"], PH % "1x04", role="J_OLED")

# ===================================================================== 6. watchdog
s = "p6"
R(s, "0R", "HEARTBEAT", "HEARTBEAT_SEL", role="R_HB_A", note="Mode A: ESP32 feeds the watchdog")
R(s, "0R", "STM_HEARTBEAT", "HEARTBEAT_SEL", dnp=True, role="R_HB_B", note="Mode B")
C(s, "100nF", "HEARTBEAT_SEL", "WDT_AC", role="C_HB_AC", note="AC coupling: a stuck level gives no edges")
R(s, "100k", "WDT_AC", "GND")
R(s, "1k", "WDT_AC", "WDT_B", note="Limits clamp current on falling edges")
part(s, "U", "74xGxx:74LVC1G123", "SN74LVC1G123DCUR", VSSOP8,
     {"1": "GND", "2": "WDT_B", "3": "3V3", "5": "WDT_OK", "6": "WDT_CX", "7": "WDT_RC",
      "4": "GND", "8": "3V3"}, lcsc="C352969", role="U_WDT",
     note="Retriggerable one-shot. tw ~ K*Rt*Ct: CHECK K and the Rext range in the datasheet")
C(s, "1uF X7R (C0G/film better)", "WDT_CX", "WDT_RC", fp=C0805, role="C_T")
R(s, "499k 1%", "3V3", "WDT_RC", role="R_T", note="Always fitted: ~500 ms with no jumper (fail-safe)")
R(s, "499k 1%", "3V3", "WDT_R250", note="JP 1-2: 499k||499k = 250 ms (default)")
R(s, "215k 1%", "3V3", "WDT_R150", note="JP 2-3: 499k||215k = 150 ms")
CONN(s, 3, ["WDT_R250", "WDT_RC", "WDT_R150"], PH % "1x03", role="JP_WDT",
     note="1-2 = 250 ms (default fit), 2-3 = 150 ms, open = 500 ms")
C(s, "100nF", "3V3", "GND")
R(s, "100k", "WDT_OK", "GND", role="R_WDT_PD", note="Q_WDT gate pull-down")

# ===================================================================== 7. safety chain
s = "p7"
CONN(s, 6, ["SAFETY_24V", "STOP_RET", "ESTOP_SNS_RAW", "GND", "START_SUP", "START_RAW"], MF6,
     role="J_STOP", note="1 STOP_OUT, 2 STOP_RET (loop: motor-line e-stop's AUX NC contact -> radio-stop NC), "
                         "3-4 ESTOP_SENSE pair, 5-6 START pair. Shorting plug = NO EXTERNAL STOP: BENCH ONLY")
# Start -> debounce -> one-shot -> AND(WDT_OK, CHG_OK) -> Q_START
R(s, "1k", "3V3", "START_SUP", note="Start contact on the 3.3 V side")
R(s, "100k", "START_RAW", "GND")
R(s, "10k", "START_RAW", "START_DB", note="RC debounce ~22 ms")
C(s, "2.2uF", "START_DB", "GND")
part(s, "U", "74xGxx:74LVC1G123", "SN74LVC1G123DCUR", VSSOP8,
     {"1": "GND", "2": "START_DB", "3": "3V3", "5": "START_PULSE", "6": "ST_CX", "7": "ST_RC",
      "4": "GND", "8": "3V3"}, lcsc="C352969", role="U_START",
     note="Edge-triggered one-shot ~150 ms on the press edge. Rt/Ct TO VERIFY")
C(s, "1uF X7R", "ST_CX", "ST_RC", fp=C0805)
R(s, "150k 1%", "3V3", "ST_RC")
C(s, "100nF", "3V3", "GND")
part(s, "U", "74xGxx:74LVC1G11", "SN74LVC1G11DBVR", SOT23_6,
     {"1": "START_PULSE", "3": "WDT_OK", "6": "CHG_INH_N", "4": "START_GATE", "5": "3V3", "2": "GND"},
     role="U_AND", note="START_PULSE AND WDT_OK AND CHG_OK (CHG_INH_N high = no charger)")
C(s, "100nF", "3V3", "GND")
R(s, "100k", "START_GATE", "GND", role="R_START_PD", note="Gate pull-down")
NFET(s, "2N7002", "START_GATE", "QST_DRV", "GND", role="Q_START_DRV", note="Level shift 3.3 V -> 24 V")
R(s, "47k", "QST_G", "QST_DRV")
R(s, "100k", "QST_G", "STOP_RET", note="Q_START off by default")
DZ(s, "BZT52C15", "QST_G", "STOP_RET")
PFET_SOT23(s, "P-FET 60V SOT-23 (e.g. ZXMP6A13F)", "QST_G", "K1_COIL_HI", "STOP_RET", role="Q_START",
           note="In parallel with K1 contact A (hold): P-FET high side + N-FET level shift")
part(s, "K", "Relay:G5V-2", "G5V-2 DC24", "Relay_THT:Relay_DPDT_Omron_G5V-2",
     {"1": "K1_COIL_HI", "16": "K1_COIL_LO", "4": "STOP_RET", "8": "K1_COIL_HI", "6": "NC",
      "13": "STOP_RET", "9": "CHAIN_K", "11": "NC"}, role="K1", ref="K1",
     note="Pole A (4 COM, 8 NO) = self-hold; pole B (13 COM, 9 NO) = CHAIN_K. Contact rating >= 1 A 30 VDC and NO/NC pins: VERIFY")
D(s, "1N4148W", "K1_COIL_LO", "K1_COIL_HI", lib="Diode:1N4148W", role="D_K1_FLY")
NFET(s, "2N7002 (or 60 V FET rated at Vgs 2.5 V)", "WDT_OK", "K1_COIL_LO", "K1_Q2", role="Q_WDT")
NFET(s, "2N7002 (or 60 V FET rated at Vgs 2.5 V)", "CHG_INH_N", "K1_Q2", "GND", role="Q_CHG")
R(s, "1M", "CHG_INH_N", "GND", role="R_CHG_PD", note="Q_CHG gate pull-down (with the 100k pull-up: 3.0 V)")
R(s, "0R", "START_GATE", "EN_PULSE", dnp=True, note="OWNER TO WEIGH: reboot on re-arm (conflicts with the watchdog)")
R(s, "100k", "EN_PULSE", "GND", dnp=True)
NFET(s, "2N7002", "EN_PULSE", "ESP_EN", "GND", dnp=True, role="Q_EN_PULSE")
R(s, "100k", "CHAIN_K", "K1_SENSE")
R(s, "15k", "K1_SENSE", "GND")
D(s, "BAT54", "K1_SENSE", "3V3", role="D_K1S_CLAMP")
# e-stop sense: option A (fitted) = e-stop's second contact on J_STOP 3-4;
# option B (DNP) = divider from STOP_RET when there's no second aux contact
R(s, "1k", "ESTOP_SNS_RAW", "ESTOP_SENSE", role="R_ES_A")
R(s, "100k", "ESTOP_SENSE", "3V3_PERIPH", role="R_ES_PU", note="Option A pull-up, only while awake")
C(s, "100nF", "ESTOP_SENSE", "GND")
R(s, "1M", "STOP_RET", "ESTOP_SENSE", dnp=True, role="R_ES_B_TOP",
  note="Option B (no 2nd aux contact): divider from STOP_RET, HIGH = loop closed (inverted vs option A); "
       "remove R_ES_A/R_ES_PU. Draws ~21 uA idle while the loop is closed")
R(s, "150k", "ESTOP_SENSE", "GND", dnp=True, role="R_ES_B_BOT")
# contactor coil, ~0.5 s delay
CONN(s, 2, ["CHAIN_K", "CON_LO"], MF2, role="J_CONTACTOR", note="Main contactor coil (0.25 A)")
D(s, "ES1D", "CON_LO", "CON_CL", fp=SMA, lib="Device:D", role="D_CON")
DZ(s, "SMBJ24A (TVS)", "CHAIN_K", "CON_CL", fp=SMB, role="TVS_CON", note="Diode + TVS: fast release")
R(s, "1M", "CHAIN_K", "CON_G", note="Delay ~0.5 s to Vth (TO TUNE)")
R(s, "220k", "CON_G", "GND", role="R_CON_PD")
C(s, "4.7uF 25V", "CON_G", "GND", fp=C0805)
NFET(s, "N-FET 100V >=1A (TBD)", "CON_G", "CON_LO", "GND", lib="Transistor_FET:Q_NMOS_GSD",
     role="Q_CON", note="100 V: drain sees CHAIN_K + diode + TVS clamp (~70 V)")
# second contactor provision (DNP, OWNER'S CALL)
CONN(s, 4, ["SAFETY_24V", "CON2_HI", "CON2_HI", "CON2_LO"], MF4, role="J_CONTACTOR2", dnp=True,
     note="OWNER'S CALL. 1-2 via an ADDED e-stop contact block or pilot relay; 3-4 coil. Not from CHAIN_K")
D(s, "ES1D", "CON2_LO", "CON2_CL", fp=SMA, lib="Device:D", dnp=True)
DZ(s, "SMBJ24A (TVS)", "CON2_HI", "CON2_CL", fp=SMB, dnp=True)
NFET(s, "N-FET 100V >=1A (TBD)", "CON_G", "CON2_LO", "GND", lib="Transistor_FET:Q_NMOS_GSD", dnp=True,
     role="Q_CON2", note="Low side follows the latch so the coil is off while parked")
# precharge
FUSE(s, "2A", "PACK_PROT", "PRE_IN", role="F_PRE")
PFET_DPAK(s, "P-FET 60V >=5A (TBD)", "PRE_G", "PRE_SW", "PRE_IN", role="Q_PRE")
R(s, "100k", "PRE_G", "PRE_IN")
DZ(s, "BZT52C15", "PRE_G", "PRE_IN")
R(s, "47k", "PRE_G", "PRE_DRV")
NFET(s, "2N7002", "PRE_ON", "PRE_DRV", "GND", role="Q_PRE_DRV")
R(s, "100k", "CHAIN_K", "PRE_ON")
R(s, "47k", "PRE_ON", "GND", role="R_PRE_PD")
R(s, "47R 5W", "PRE_SW", "PRE_R", fp=R5W, role="R_PRE",
  note="On as long as CHAIN_K is live: if the contactor never closes, 0.6 A / 18 W. See open items")
D(s, "S2M", "PRE_R", "MOTOR_BUS", fp=SMA, lib="Device:D", role="D_PRE")
# SW_24V: CHAIN_K live AND MOTOR_BUS > ~20 V
PFET_DPAK(s, "P-FET 60V >=30A low Rds(on) (e.g. SQD50P06-15L, TBD)", "SW_G", "SW_PRE", "PACK_PROT", role="Q_SW24")
R(s, "100k", "SW_G", "PACK_PROT")
DZ(s, "BZT52C15", "SW_G", "PACK_PROT")
R(s, "47k", "SW_G", "SW_DRV")
NFET(s, "2N7002", "SW_ON_K", "SW_DRV", "SW_DRV2", role="Q_SW_K")
NFET(s, "2N7002", "MB_OK", "SW_DRV2", "GND", role="Q_SW_MB")
R(s, "100k", "CHAIN_K", "SW_ON_K")
R(s, "47k", "SW_ON_K", "GND", role="R_SWK_PD")
DZ(s, "BZT52C18", "MB_Z", "MOTOR_BUS", note="MOTOR_BUS > ~20 V (soft: ~19.5-21.6 V over 2N7002 Vth spread)")
R(s, "100k", "MB_Z", "MB_OK")
R(s, "220k", "MB_OK", "GND", role="R_MB_PD")
D(s, "V15P45 (15A 45V, TBD)", "SW_PRE", "SW_24V", fp="Package_TO_SOT_SMD:TO-277A", role="D_SW24",
  note="Blocking diode (MOTOR_BUS can't back-feed SW_24V). ~0.5 V x load: consider an ideal diode")
# MOTOR_BUS bleed while CHAIN_K is dead
part(s, "F", "Device:Polyfuse", "PTC 0.1A hold >=35V (fault fuse only, TO SIZE)", F1812,
     {"1": "MOTOR_BUS", "2": "DIS_PTC"}, role="PTC_DIS",
     note="Fault fuse only (welded contactor): must not trip on a normal bleed; check trip time at 50 C")
R(s, "470R 5W", "DIS_PTC", "DIS_D", fp=R5W, role="R_DIS",
  note="470R: ~1.8 W at 29.4 V into a welded contactor; tau with the MDDS30 bus caps TO CHECK vs the ~1 s rule")
NFET(s, "N-FET 60V >=0.5A, Rds(on) spec'd at Vgs 2.5V (TBD)", "DIS_G", "DIS_D", "GND",
     lib="Transistor_FET:Q_NMOS_GSD", role="Q_DIS",
     note="Rds(on) must be guaranteed at Vgs 2.5 V (not a 2N7002-class part)")
R(s, "1M", "3V3", "DIS_G", note="Biased on from always-on 3V3: holds a dead bus at 0 V")
NFET(s, "2N7002", "SW_ON_K", "DIS_G", "GND", role="Q_DIS_OFF", note="CHAIN_K live turns the bleed off")
# LEDs
R(s, "10k", "CHAIN_K", "ARM_A")
LED(s, "ARMED (green)", "ARM_A", "GND", role="LED_ARMED")
R(s, "10k", "SAFETY_24V", "TRIP_A")
LED(s, "TRIPPED (red)", "TRIP_A", "TRIP_K", role="LED_TRIPPED")
NFET(s, "2N7002", "TRIP_G", "TRIP_K", "GND", role="Q_TRIP")
R(s, "100k", "3V3_PERIPH", "TRIP_G", note="DEVIATION: TRIPPED lit only while awake (idle budget)")
NFET(s, "2N7002", "SW_ON_K", "TRIP_G", "GND", role="Q_TRIP_OFF", note="K1 closed -> TRIPPED off")

# ===================================================================== 8. charge inhibit
s = "p8"
CONN(s, 2, ["CHG_INH_RAW", "GND"], MF2, role="J_CHG_INH",
     note="XLR pin 3 and pack negative only. PINOUT TO BE METERED (pin 2 vs 3 disputed)")
R(s, "1k", "CHG_INH_RAW", "CHG_INH_N")
R(s, "100k", "3V3", "CHG_INH_N", note="33 uA only while a charger is plugged in")
C(s, "100nF", "CHG_INH_N", "GND")
part(s, "U", "74xGxx:74LVC1G04", "SN74LVC1G04DBVR", SOT23_5,
     {"1": "NC", "2": "CHG_INH_N", "3": "GND", "4": "CHG_INV", "5": "3V3"}, role="U_CHG_INV")
C(s, "100nF", "3V3", "GND")
R(s, "10k", "CHG_INV", "CHARGER_PRESENT", note="GPIO34 active high = charger in")
CLAMP(s, "CHARGER_PRESENT", role="D_CHG_CLAMP")

# ===================================================================== 9. brakes
s = "p9"
FUSE(s, "5A mini blade", "SW_24V", "BRAKE_PWR", fp="Fuse:Fuseholder_Blade_Mini_Keystone_3568", role="F_BRAKE")
for n in range(1, 5):
    R(s, "100R", "BRAKE_RELEASE", "BRAKE%d_G" % n)
    R(s, "100k", "BRAKE%d_G" % n, "GND")
    NFET(s, "SI2308A (60V 3A)", "BRAKE%d_G" % n, "BRAKE%d_LO" % n, "GND", lib="Transistor_FET:Q_NMOS_GSD",
         lcsc="C347491", role="Q_BRAKE%d" % n, note="Vds peak ~29.4+0.7+24..26 V = ~56 V: tight on 60 V")
    CONN(s, 2, ["BRAKE_PWR", "BRAKE%d_LO" % n], MF2, role="J_BRAKE%d" % n)
    D(s, "ES1D", "BRAKE%d_LO" % n, "BRAKE%d_CL" % n, fp=SMA, lib="Device:D")
    DZ(s, "SMAZ24 (24V 1W)", "BRAKE_PWR", "BRAKE%d_CL" % n, fp=SMA)
part(s, "J", "Connector_Generic:Conn_02x04_Odd_Even", "J_BRAKE_BYPASS", PH % "2x04",
     {"1": "BRAKE1_LO", "2": "GND", "3": "BRAKE2_LO", "4": "GND", "5": "BRAKE3_LO", "6": "GND",
      "7": "BRAKE4_LO", "8": "GND"}, role="J_BRAKE_BYPASS",
     note="Four shunts = brakes released whenever SW_24V is on. Check shunt rating vs coil current")

# ===================================================================== 10. pump
s = "p10"
FUSE(s, "15A ATO", "SW_24V", "PUMP_PWR", fp="Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin", role="F_PUMP")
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
R(s, "4.7R", "PUMP_GL", "PUMP_G")
R(s, "10k", "PUMP_G", "GND", role="R_PUMP_PD")
R(s, "1.5k 0.75W", "SW_24V", "GATE_12V", fp=R2010, note="Shunt supply: live only while SW_24V is on")
DZ(s, "SMAZ12 (12V 1W)", "GND", "GATE_12V", fp=SMA)
C(s, "4.7uF 25V", "GATE_12V", "GND", fp=C0805)
C(s, "100nF", "GATE_12V", "GND")
D(s, "V10P10 (10A 100V, TBD)", "PUMP_LO", "PUMP_PWR", fp="Package_TO_SOT_SMD:TO-277A", role="D_PUMP_FW")
DZ(s, "SMBJ33A (TVS)", "GND", "PUMP_LO", fp=SMB, role="TVS_PUMP")

# ===================================================================== 11. tracker
s = "p11"
FUSE(s, "3A", "PACK_PROT", "TRK_VIN", role="F_TRK")
LMR36520(s, "TRK_VIN", "TRK_EN", "TRK_FB", "TRK_VCC", "TRK_BOOT", "TRK_SW", role="U_TRK_BUCK")
C(s, "4.7uF 100V", "TRK_VIN", "GND", fp=C1210)
C(s, "100nF 100V", "TRK_VIN", "GND", fp=C0805)
C(s, "100nF", "TRK_BOOT", "TRK_SW")
C(s, "1uF", "TRK_VCC", "GND")
L(s, "15uH 3A", "TRK_SW", "TRK_5V")
C(s, "22uF 10V", "TRK_5V", "GND", fp=C1210)
C(s, "22uF 10V", "TRK_5V", "GND", fp=C1210)
R(s, "1M 1%", "TRK_5V", "TRK_FB")
R(s, "249k 1%", "TRK_FB", "GND")
R(s, "1k", "TRK_PWR_EN", "TRK_EN", note="EN takes 3.3 V logic directly (VERIFY); pulled OFF at GPIO27")
R(s, "1k 0.25W", "TRK_5V", "GND", fp=R1206, role="R_TRK_BLEED", note="Bleed: rail collapses after any reset")
R(s, "1k", "MODEM_TX", "MODEM_TX_O")
R(s, "1k", "MODEM_RX_I", "MODEM_RX")
R(s, "1k", "GPS_TX", "GPS_TX_O")
R(s, "1k", "GPS_RX_I", "GPS_RX")
CONN(s, 8, ["TRK_5V", "GND", "MODEM_TX_O", "MODEM_RX_I", "MODEM_PWRKEY", "GPS_TX_O", "GPS_RX_I", "GND"],
     PH % "1x08", role="J_TRACKER", note="Tracker TX levels TO VERIFY (must be <= 3.3 V)")

# ===================================================================== 12. motor ports
s = "p12"
part(s, "U", "Regulator_Linear:LM2936-3.3", "LM2936MP-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
     {"1": "MOTOR_BUS", "2": "GND", "3": "3V3_MOTOR"}, role="U_3V3_MOTOR",
     note="3V3_MOTOR from MOTOR_BUS (40 V, 60 V transient). Output-cap ESR window TO CHECK")
C(s, "100nF 100V", "MOTOR_BUS", "GND", fp=C0805)
C(s, "10uF", "3V3_MOTOR", "GND", fp=C0805)
R(s, "0R", "MDDS_F_TX", "MDDS_F_SEL", role="R_F_A", note="Mode A (ESP32)")
R(s, "0R", "STM_MDDS_F_TX", "MDDS_F_SEL", dnp=True, role="R_F_B", note="Mode B (STM32)")
R(s, "0R", "MDDS_R_TX", "MDDS_R_SEL", role="R_R_A")
R(s, "0R", "STM_MDDS_R_TX", "MDDS_R_SEL", dnp=True, role="R_R_B")
R(s, "10k", "MDDS_F_SEL", "3V3", note="Idles high while the MCU resets")
R(s, "10k", "MDDS_R_SEL", "3V3")
for side in ("F", "R"):
    part(s, "U", "74xGxx:SN74LVC1G125DBV", "SN74LVC1G125DBVR", SOT23_5,
         {"1": "GND", "2": "MDDS_%s_SEL" % side, "3": "GND", "4": "MDDS_%s_OUT" % side, "5": "3V3_MOTOR"},
         role="U_BUF_%s" % side, note="Ioff inputs: an unpowered buffer blocks back-feed")
    C(s, "100nF", "3V3_MOTOR", "GND")
    R(s, "10k", "MDDS_%s_OUT" % side, "3V3_MOTOR")
    part(s, "J", "Connector_Generic:Conn_01x04", "HY2.0-4P", "Connector:NS-Tech_Grove_1x04_P2mm_Vertical",
         {"1": "NC", "2": "MDDS_%s_OUT" % side, "3": "NC", "4": "GND"}, lcsc="C2845477",
         role="J_MDDS_%s" % side, note="Part is right-angle; stock footprint is vertical Grove: TO VERIFY")
part(s, "J", "Connector_Generic:Conn_02x05_Odd_Even", "FUTURE - not connected", PH % "2x05",
     {str(i): "NC" for i in range(1, 11)}, role="J_POWERSTAGE",
     note="V2 4-channel stage: 4x PWM/DIR, I2C, 3V3, GND, heartbeat-cut enable (13 signals > 10 pins)")

# ===================================================================== 13. STM32 (all DNP)
s = "p13"
FUSE(s, "1A", "PACK_PROT", "STM_VIN", dnp=True)
LMR36520(s, "STM_VIN", "STM_VIN", "STM_FB", "STM_VCC", "STM_BOOT", "STM_SW", dnp=True, role="U_STM_BUCK")
C(s, "4.7uF 100V", "STM_VIN", "GND", fp=C1210, dnp=True)
C(s, "100nF", "STM_BOOT", "STM_SW", dnp=True)
C(s, "1uF", "STM_VCC", "GND", dnp=True)
L(s, "10uH 2A", "STM_SW", "3V3_STM", dnp=True)
C(s, "22uF 10V", "3V3_STM", "GND", fp=C1210, dnp=True)
C(s, "22uF 10V", "3V3_STM", "GND", fp=C1210, dnp=True)
R(s, "1M 1%", "3V3_STM", "STM_FB", dnp=True)
R(s, "432k 1%", "STM_FB", "GND", dnp=True)
VDD = ["7", "13", "19", "32", "42", "56", "71", "79", "92", "106", "119", "129", "144"]
VSS = ["6", "12", "18", "33", "41", "55", "69", "80", "89", "104", "118", "128", "141"]
USED = {
    "8": "3V3_STM",                                     # VBAT = VDD
    "14": "GND", "15": "NC", "16": "GND", "17": "GND",  # LDO mode: SMPS pins to GND, VLXSMPS open
    "68": "STM_VCAP", "103": "STM_VCAP", "140": "STM_VCAP",
    "70": "3V3_STM", "105": "3V3_STM", "143": "3V3_STM",  # VDDLDO
    "90": "3V3_STM", "91": "3V3_STM",                   # VDD50_USB, VDD33_USB (USB reg unused: VERIFY)
    "34": "GND", "35": "STM_VDDA", "36": "STM_VDDA",    # VSSA, VREF+, VDDA
    "142": "3V3_STM",                                   # PDR_ON high
    "135": "STM32_BOOT0", "27": "STM32_NRST",
    "25": "HSE_IN", "26": "HSE_OUT", "10": "LSE_IN", "11": "LSE_OUT",
    "102": "STM_SWDIO", "107": "STM_SWCLK", "130": "STM_SWO",
    "43": "STM_SPI_NSS", "44": "STM_SPI_SCK", "45": "STM_SPI_MISO", "46": "STM_SPI_MOSI",  # SPI1 PA4-7
    "76": "STM_MDDS_F_TX",     # PD8 USART3_TX
    "93": "STM_MDDS_R_TX",     # PC6 USART6_TX
    "57": "STM_HEARTBEAT",     # PE7
    "58": "STM32_OK",          # PE8
    "62": "TFT_SCK", "64": "TFT_MOSI", "61": "TFT_CS",   # SPI4 PE12/PE14/PE11
    "60": "TFT_DC", "65": "TFT_RST", "59": "TFT_BL",     # PE10, PE15, PE9 (TIM1_CH1)
    "82": "RC1", "83": "RC2", "84": "RC3", "85": "RC4",  # PD12-PD15 TIM4 CH1-4
}
stm_pins = {}
for i in range(1, 145):
    k = str(i)
    stm_pins[k] = "3V3_STM" if k in VDD else "GND" if k in VSS else USED.get(k, "NC")
part(s, "U", "MCU_ST_STM32H7:STM32H745ZITx", "STM32H745ZIT6", "Package_QFP:LQFP-144_20x20mm_P0.5mm",
     stm_pins, lcsc="C730193 (JLC 1 / LCSC 0 in stock)", dnp=True, role="U_STM32",
     note="LDO supply mode: firmware must call HAL_PWREx_ConfigSupply(PWR_LDO_SUPPLY)")
for i in range(13):
    C(s, "100nF", "3V3_STM", "GND", dnp=True)
C(s, "4.7uF", "3V3_STM", "GND", fp=C0805, dnp=True, note="VDD bulk")
C(s, "4.7uF", "3V3_STM", "GND", fp=C0805, dnp=True, note="VDDLDO")
C(s, "2.2uF ESR<100mOhm", "STM_VCAP", "GND", lcsc="C23630 (check ESR)", dnp=True)
C(s, "2.2uF ESR<100mOhm", "STM_VCAP", "GND", lcsc="C23630 (check ESR)", dnp=True)
part(s, "FB", "Device:FerriteBead", "600R@100MHz", "Inductor_SMD:L_0603_1608Metric",
     {"1": "3V3_STM", "2": "STM_VDDA"}, lcsc="C141723", dnp=True)
C(s, "1uF", "STM_VDDA", "GND", dnp=True)
C(s, "100nF", "STM_VDDA", "GND", dnp=True)
part(s, "Y", "Device:Crystal_GND24", "25MHz 12pF", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
     {"1": "HSE_IN", "3": "HSE_OUT", "2": "GND", "4": "GND"}, lcsc="C9006", dnp=True)
C(s, "18pF (TO SIZE)", "HSE_IN", "GND", dnp=True)
C(s, "18pF (TO SIZE)", "HSE_OUT", "GND", dnp=True)
part(s, "Y", "Device:Crystal", "32.768kHz 12.5pF", "Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
     {"1": "LSE_IN", "2": "LSE_OUT"}, lcsc="C32346", dnp=True, note="LSE footprint only")
C(s, "15pF (TO SIZE)", "LSE_IN", "GND", dnp=True)
C(s, "15pF (TO SIZE)", "LSE_OUT", "GND", dnp=True)
R(s, "10k", "STM32_BOOT0", "GND", dnp=True)
C(s, "100nF", "STM32_NRST", "GND", dnp=True)
part(s, "J", "Connector:Conn_ARM_JTAG_SWD_10", "SWD 2x5 1.27",
     "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD",
     {"1": "3V3_STM", "2": "STM_SWDIO", "3": "GND", "4": "STM_SWCLK", "5": "GND", "6": "STM_SWO",
      "7": "NC", "8": "NC", "9": "GND", "10": "STM32_NRST"}, lcsc="C2962219", dnp=True, role="J_SWD")
R(s, "0R", "MDDS_F_TX", "STM_SPI_SCK", dnp=True, note="Mode B: GPIO25 -> PA5 SCK")
R(s, "0R", "MDDS_R_TX", "STM_SPI_NSS", dnp=True, note="Mode B: GPIO33 -> PA4 NSS")
R(s, "0R", "HEARTBEAT", "STM_SPI_MOSI", dnp=True, note="Mode B: GPIO4 -> PA7 MOSI")
R(s, "0R", "STM_SPI_MISO", "GPIO13_ID", dnp=True, note="Mode B: PA6 MISO -> GPIO13 (ID pull-down stays)")
R(s, "10k", "MDDS_F_TX", "GND", dnp=True, note="Mode B: SCK idles low")
R(s, "10k", "MDDS_R_TX", "3V3", dnp=True, note="Mode B: NSS idles high")
CONN(s, 8, ["TFT_SCK", "TFT_MOSI", "TFT_CS", "TFT_DC", "TFT_RST", "TFT_BL", "3V3_STM", "GND"], PH % "1x08",
     role="J_TFT", dnp=True, note="SPI TFT (ST7789/ILI9341)")
part(s, "J", "Connector_Generic:Conn_02x03_Odd_Even", "J_RC12", PH % "2x03",
     {"1": "RC1", "2": "RC2", "3": "NC", "4": "NC", "5": "GND", "6": "GND"}, dnp=True, role="J_RC12",
     note="Rows: signal / (no +5 V) / GND")
part(s, "J", "Connector_Generic:Conn_02x03_Odd_Even", "J_RC34", PH % "2x03",
     {"1": "RC3", "2": "RC4", "3": "NC", "4": "NC", "5": "GND", "6": "GND"}, dnp=True, role="J_RC34")

# ---------------------------------------------------------------- power flags
# Nets fed only through passive parts (connector, fuse, FET, inductor, bead) get a PWR_FLAG.
PWR_FLAGS = {
    "p1": ["PACK_IN", "GND", "PACK_PROT", "SAFETY_24V", "MOTOR_BUS"],
    "p2": ["3V3_BUCK"],
    "p3": ["USB_VBUS"],
    "p10": ["GATE_12V"],
    "p11": ["TRK_VIN"],
    "p13": ["3V3_STM", "STM_VDDA", "STM_VIN"],
}

# ---------------------------------------------------------------- sheet notes
NOTES = {
    "root": [
        "ROBOT MAIN BOARD V1 -- DRAFT, NOT FOR FAB. Generated by Hardware/V1/Scripts/build_schematic.py from Scripts/design.py.",
        "PINS ARE FIRMWARE'S PROPOSAL, PENDING THE OWNER'S YES (through Wags).",
        "GPIO23 FOR THE BRAKES (BRAKE_RELEASE, HIGH = release) IS UNCONFIRMED: the Owner was asked tonight. Polarity differs from today's relay.",
        "FIRMWARE PRECONDITION (their C1): no driving on V1 until Firmware's 'loss of motor power = B' handling is built and reviewed.",
        "A BROKEN CHARGER-INHIBIT WIRE READS AS 'NO CHARGER' (CHG_INH_N is pulled up).",
        "Mode A (fitted): ESP32 drives MDDS30 TX x2 and the heartbeat. Mode B (DNP links): the STM32 does. Never both.",
        "(DNP) = not fitted. TBD / TO SIZE / TO VERIFY values are open items: see Hardware/V1/README.md.",
    ],
    "p4": [
        "PINS PENDING THE OWNER. GPIO23 = BRAKE_RELEASE is UNCONFIRMED.",
        "J_UART0 has NO POWER PIN on purpose (a USB-serial adapter can't back-feed 5 V).",
        "GPIO35/36: matched /15 dividers, 0.1 %. PACK_SENSE divider is switched on its top (P-FET) from PERIPH_EN.",
        "GPIO35 = motor supply after the contactor: still present ~1 s after a trip = welded contactor.",
    ],
    "p7": [
        "K1 self-holding: STOP_RET -> [Q_START || K1 contact A] -> K1 coil -> Q_WDT -> Q_CHG -> GND.",
        "A fault always wins over Start: the Start edge pulse is ANDed with WDT_OK and CHG_OK; a press during a fault is spent.",
        "Stop loop: motor-line e-stop's AUX NC contact -> radio-stop NC. It is upstream of the K1 coil and contact B.",
        "J_STOP shorting plug = NO EXTERNAL STOP: BENCH ONLY.",
        "ESTOP_SENSE: option A (fitted) = e-stop's 2nd contact on J_STOP 3-4; option B (DNP) = divider from STOP_RET.",
        "SW_24V is on only while CHAIN_K is live AND MOTOR_BUS > ~20 V.",
        "DNP EN-pulse on re-arm: rebooting the ESP32 stops the heartbeat, so K1 drops again. Owner to weigh.",
        "J_CONTACTOR2 (DNP): OWNER'S CALL. Coil via an added e-stop contact block or pilot relay, not CHAIN_K.",
        "Bus bleed: 470R 5W; PTC is a fault fuse only (TO SIZE).",
        "FRAME WIRING (not on this board): a second regen diode goes across the motor-line e-stop.",
        "FIRMWARE PRECONDITION: no driving on V1 until 'loss of motor power = B' firmware is built and reviewed.",
    ],
    "p8": [
        "A BROKEN INHIBIT WIRE READS AS 'NO CHARGER' (chain allowed).",
        "Connector pinout to be metered: XLR pin 2 vs 3 is disputed.",
    ],
    "p9": ["GPIO23 BRAKE_RELEASE UNCONFIRMED. HIGH = release (polarity change from today's relay: tell Firmware).",
           "J_BRAKE_BYPASS: fit four shunts until Firmware writes brake control."],
    "p10": ["Assumes a 24 V pump. Soft start by firmware PWM."],
    "p12": ["J_POWERSTAGE: FUTURE -- NOT CONNECTED."],
    "p13": ["WHOLE BLOCK DNP. Pin choices (USART3/6 TX, SPI4 TFT, TIM4 RC, PE7/PE8) are the builder's: agree with Firmware."],
    "p14": ["MOTOR POWER STAGE -- Owner to pick a path (today's MDDS30s off-board in V1; on-board 4-channel H-bridges in V2)."],
}
