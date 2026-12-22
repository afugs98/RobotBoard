"""Robot main board V1 -- DRAFT design data (source of truth for the schematic).

Every part: ref, lib symbol, value, footprint, LCSC (or "unknown"), DNP flag,
pin -> net map, plus an optional role (the spec's name, e.g. Q_WDT) and note.
build_schematic.py turns this into KiCad sheets.  Net "NC" = no-connect flag.

Spec: Hardware/V1/DesignSpec-V1-Draft.md at f509cd4 (Draft 6 changes 1-4, on top of Draft 5 changes 1-6 with 5a, Draft 4 changes 1-13, Draft 3 changes 1-12 and Draft 2 changes 1-17, 6a-6f) (ElectricalTeam lead, 2026-12-22).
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
MF8 = "Connector_Molex:Molex_Micro-Fit_3.0_43650-0800_1x08_P3.00mm_Horizontal"
R0805 = "Resistor_SMD:R_0805_2012Metric"
# Draft2 (S4): every FET driven from 3.3 V logic needs Rds(on) guaranteed at Vgs = 2.5 V
LL_NFET = "N-FET 60V SOT-23, Rds(on) spec'd at Vgs 2.5V (TBD)"
SOD323 = "Diode_SMD:D_SOD-323"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
LFPAK33 = "Package_TO_SOT_SMD:LFPAK33"
# Draft3 (4): low-leakage silicon diode for timing-RC resets (no stock KiCad symbol: generic diode + SOD-323)
LOWLEAK = "BAS416 (low-leakage Si, SOD-323)"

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
FUSE(s, "2A", "PACK_PROT", "SAFETY_24V", role="F_SAFETY",
     note="Feeds the stop loop and K1. SMD: NOT field-replaceable (a J_STOP short blows it). Consider a PTC (~0.5-1 A hold)")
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
R(s, "4.7k", "TRK_PWR_EN", "GND", note="Tracker off by default. Draft2: 4.7k vs ~45k internal pull-up = ~0.3 V, under the LMR36520 EN wake threshold (VERIFY); firmware: disable GPIO27 pull-up")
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
LLFET(s, "PERIPH_EN", "PS_DRV", "GND", role="Q_PS_DRV",
     note="On from PERIPH_EN; gate pull-down is the 100k on PERIPH_EN (sheet 2)")
R(s, "140k 0.1%", "PS_TOP", "PACK_SENSE", note="/15, matched to GPIO35")
R(s, "10k 0.1%", "PACK_SENSE", "GND")
CLAMP(s, "PACK_SENSE")
C(s, "100nF", "PACK_SENSE", "GND")

# ===================================================================== 5. IO expander + OLED isolator
s = "p5"
part(s, "U", "Interface_Expansion:TCA9534", "TCA9534PWR", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
     {"1": "GND", "2": "GND", "3": "GND", "4": "PERIPH_EN", "5": "ESTOP_SENSE", "6": "K1_SENSE",
      "7": "TCA_P3", "9": "TCA_P4", "10": "STM32_OK", "11": "SW24_SENSE", "12": "K1_COIL_SENSE",
      "13": "TCA_INT", "14": "SCL", "15": "SDA", "8": "GND", "16": "3V3"},
     lcsc="C783615", role="U_EXP",
     note="TCA9534 (not -A), 0x20, ALWAYS-ON 3V3 with every sense into it. P1 stop loop, P2 K1 contact (CHAIN_K), "
          "P6 SW_24V on, P7 K1 coil energised (LOW = energised)")
part(s, "TP", "Connector:TestPoint", "TCA_INT", "TestPoint:TestPoint_Pad_D1.5mm", {"1": "TCA_INT"},
     note="INT to a test point only (no free GPIO); open-drain, no pull-up fitted")
C(s, "100nF", "3V3", "GND")
R(s, "0R", "TCA_P3", "STM32_NRST", dnp=True, note="Mode B only")
R(s, "0R", "TCA_P4", "STM32_BOOT0", dnp=True, note="Mode B only")
R(s, "100k", "TCA_P3", "GND", note="No floating input (TCA side of the DNP link)")
R(s, "100k", "TCA_P4", "GND", note="No floating input (TCA side of the DNP link)")
R(s, "100k", "STM32_OK", "GND", note="Reads low with the STM32 block absent")
skip(s, "R", 2)   # Draft1 R506/R507 (P6/P7 pull-downs): P6/P7 now carry senses with their own dividers
skip(s, "J")      # Draft1 J501 J_EXP_SPARE: no spare expander pins left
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

# ===================================================================== 7. safety chain
s = "p7"
# Draft2 (S6): GND between STOP_OUT and STOP_RET, and 24 V kept away from ESTOP_SENSE
CONN(s, 8, ["SAFETY_24V", "GND", "STOP_RET", "GND", "ESTOP_SNS_RAW", "GND", "START_SUP", "START_RAW"], MF8,
     role="J_STOP", note="1 STOP_OUT, 2 GND, 3 STOP_RET (loop: motor-line e-stop's AUX NC -> radio-stop NC), 4 GND, "
                         "5-6 ESTOP_SENSE pair, 7-8 START pair. A 1-2 or 3-4 short blows F102 (safe). "
                         "Shorting plug = NO EXTERNAL STOP: BENCH ONLY")
# Start -> debounce -> one-shot -> AND(WDT_OK, CHG_OK) -> Q_START
R(s, "1k", "3V3", "START_SUP", note="Start contact on the 3.3 V side")
R(s, "100k", "START_RAW", "GND")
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
     {"1": "START_PULSE", "3": "WDT_OK", "6": "CHG_OK_BUF", "4": "START_GATE", "5": "3V3", "2": "GND"},
     role="U_AND", note="START_PULSE AND WDT_OK AND CHG_OK (CHG_OK_BUF high = no charger). Draft4 (12): Schmitt copy "
                        "of CHG_INH_N from U_SCHMITT B (standard CMOS inputs)")
C(s, "100nF", "3V3", "GND")
R(s, "100k", "START_GATE", "GND", role="R_START_PD", note="Gate pull-down")
LLFET(s, "START_GATE", "QST_DRV", "GND", role="Q_START_DRV", note="Level shift 3.3 V -> 24 V")
R(s, "47k", "QST_G", "QST_DRV")
R(s, "100k", "QST_G", "STOP_RET", note="Q_START off by default")
DZ(s, "BZT52C15", "QST_G", "STOP_RET")
PFET_SOT23(s, "P-FET 60V SOT-23 (e.g. ZXMP6A13F)", "QST_G", "K1_COIL_HI", "STOP_RET", role="Q_START",
           note="In parallel with K1 contact A (hold): P-FET high side + N-FET level shift")
part(s, "K", "Relay:G5V-2", "G5V-2 DC24", "Relay_THT:Relay_DPDT_Omron_G5V-2",
     {"1": "K1_COIL_HI", "16": "K1_COIL_LO", "4": "STOP_RET", "8": "K1_COIL_HI", "6": "NC",
      "13": "STOP_RET", "9": "CHAIN_K", "11": "NC"}, role="K1", ref="K1",
     note="Pole A (4 COM, 8 NO) = self-hold; pole B (13 COM, 9 NO) = CHAIN_K. Contact rating >= 1 A 30 VDC and NO/NC pins: VERIFY. "
          "Stage 2: a force-guided-contact relay")
D(s, "1N4148W", "K1_COIL_LO", "K1_COIL_HI", lib="Diode:1N4148W", role="D_K1_FLY")
NFET(s, LL_NFET, "WDT_OK", "K1_COIL_LO", "K1_Q2", lib="Transistor_FET:Q_NMOS_GSD", role="Q_WDT")
NFET(s, "BSS138 (Vth 0.8-1.5 V: TO VERIFY)", "CHG_INH_N", "K1_Q2", "GND", lib="Transistor_FET:BSS138", role="Q_CHG",
     note="Draft4 (8): Vth(min) >= 0.7 V, so 0.44 V on CHG_INH_N (charger in) keeps it off. 50 V; K1 coil ~20 mA")
R(s, "10M", "CHG_INH_N", "GND", role="R_CHG_PD", note="Q_CHG gate pull-down. Draft2: 10M so CHG_INH_N sits at ~3.27 V")
R(s, "0R", "START_GATE", "EN_PULSE", dnp=True, note="OWNER TO WEIGH: reboot on re-arm (conflicts with the watchdog)")
R(s, "100k", "EN_PULSE", "GND", dnp=True)
NFET(s, LL_NFET, "EN_PULSE", "ESP_EN", "GND", lib="Transistor_FET:Q_NMOS_GSD", dnp=True, role="Q_EN_PULSE")
R(s, "100k", "CHAIN_K", "K1_SENSE", role="R_K1S_TOP")
R(s, "22k", "K1_SENSE", "GND", role="R_K1S_BOT",
  note="Draft3 (2): 22k so a 16 V pack still reads >= 2.79 V worst case (TCA VIH 2.38 V). At 29.4 V the clamp takes "
       "~97 uA into 3V3, only while armed")
CLAMP(s, "K1_SENSE", role="D_K1S_CLAMP", note="Draft2: BAT54S, clamps below GND too (B3)")
# e-stop sense: option A (fitted) = e-stop's second contact on J_STOP 5-6;
# option B (DNP) = divider from STOP_RET when there's no second aux contact
R(s, "10k", "ESTOP_SNS_RAW", "ESTOP_SENSE", role="R_ES_A", note="Draft2: 10k series (24 V on the cable can't reach P1)")
R(s, "100k", "ESTOP_SENSE", "3V3", role="R_ES_PU",
  note="Draft4 (3): 100k fallback (was 220k; no zener with IR specified at 3.3 V was found), so zener + TCA leakage "
       "up to ~9.6 uA still reads high. 33 uA while the contact sits closed. On ALWAYS-ON 3V3 (6a)")
C(s, "100nF", "ESTOP_SENSE", "GND")
R(s, "1M", "STOP_RET", "ESTOP_SENSE", dnp=True, role="R_ES_B_TOP",
  note="Option B (no 2nd aux contact): divider from STOP_RET, HIGH = loop closed (inverted vs option A); "
       "remove R_ES_A/R_ES_PU. Draws ~21 uA idle while the loop is closed")
R(s, "150k", "ESTOP_SENSE", "GND", dnp=True, role="R_ES_B_BOT")
# contactor coil: crisp ~0.5 s delay through a Schmitt stage, instant turn-off (B3, S4)
CONN(s, 4, ["CHAIN_K", "CON_LO", "AUX_SUP", "CON_AUX_RAW"], MF4, role="J_CONTACTOR",
     note="1-2 main contactor coil (0.25 A). 3-4 OPTIONAL contactor AUX contact (NO, closed = contactor closed); "
          "its parts are DNP")
D(s, "ES1D", "CON_LO", "CON_CL", fp=SMA, lib="Device:D", role="D_CON")
DZ(s, "SMBJ24A (TVS)", "CHAIN_K", "CON_CL", fp=SMB, role="TVS_CON", note="Diode + TVS: fast release")
R(s, "1M 1%", "K_BUF", "TMR_RC", role="R_CON_T",
  note="Draft4 (2, 4): shared precision timer (1M x 2 uF C0G, tau 2 s), read by U_CON_TMR and U_PD_TMR against K_BUF taps")
R(s, "100k", "CON_G", "GND", role="R_CON_PD", note="Q_CON gate pull-down")
C(s, "1uF C0G 25V 5%", "TMR_RC", "GND", fp=C1206, role="C_CON_T", note="Draft4: 1 of 2 x 1 uF C0G (with C_TMR2)")
NFET(s, "DMN10H220L (candidate)", "CON_G", "CON_LO", "GND", lib="Transistor_FET:DMN10H220L", role="Q_CON",
     note="Draft3 (6): 100 V 1.6 A SOT-23 (KiCad lib data), now with a 12 V gate from CHAIN_K (Q_CON_LS/Q_CON_HS), "
          "so no 2.5 V-rated 100 V part is needed. Vds max ~ CHAIN_K + 0.7 + TVS ~ 65 V. Off at once when K_BUF falls")
CONN(s, 4, ["SAFETY_24V", "CON2_HI", "CON2_HI", "CON2_LO"], MF4, role="J_CONTACTOR2", dnp=True,
     note="OWNER'S CALL. 1-2 via an ADDED e-stop contact block or pilot relay; 3-4 coil. Not from CHAIN_K")
D(s, "ES1D", "CON2_LO", "CON2_CL", fp=SMA, lib="Device:D", dnp=True)
DZ(s, "SMBJ24A (TVS)", "CON2_HI", "CON2_CL", fp=SMB, dnp=True)
NFET(s, "DMN10H220L (candidate)", "CON_G", "CON2_LO", "GND", lib="Transistor_FET:DMN10H220L", dnp=True,
     role="Q_CON2", note="Low side follows the latch so the coil is off while parked. 12 V gate (Draft3)")
# precharge: only inside a ~1 s hardware window after CHAIN_K comes up (B2)
FUSE(s, "2A", "PACK_PROT", "PRE_IN", role="F_PRE")
PFET_DPAK(s, "P-FET 60V >=5A (TBD)", "PRE_G", "PRE_SW", "PRE_IN", role="Q_PRE")
R(s, "100k", "PRE_G", "PRE_IN")
DZ(s, "BZT52C15", "PRE_G", "PRE_IN")
R(s, "47k", "PRE_G", "PRE_DRV")
LLFET(s, "PRE_WIN", "PRE_DRV", "PRE_DRV2", role="Q_PRE_DRV", note="Draft2: on only during the PRE_WIN window")
R(s, "100k", "CHAIN_K", "PRE_ON")
R(s, "47k", "PRE_ON", "GND", role="R_PRE_PD")
R(s, "47R 5W wirewound (e.g. Vishay AC05, TBD)", "PRE_TCO", "PRE_R", fp=R5W, role="R_PRE",
  note="Powered only inside PRE_WIN (<= 2.21 s). Worst case (dead-short bus): 16 W x 2.21 s = 36 J per arm. "
       "Pulse rating TO VERIFY (wirewound 5 W parts are typically rated 5-10x for 5 s). TCO_PRE opens if it stays hot")
D(s, "S2M", "PRE_R", "PRE_R2", fp=SMA, lib="Device:D", role="D_PRE")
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
part(s, "F", "Device:Polyfuse", "PTC 0.1A 35V (TO SIZE)", F1812,
     {"1": "MOTOR_BUS", "2": "DIS_PTC"}, role="PTC_DIS",
     note="0.1 A hold, >=35 V. Fault fuse only (welded contactor): must not trip on a normal bleed; check trip time at 50 C")
R(s, "470R 5W", "DIS_PTC", "DIS_D", fp=R5W, role="R_DIS",
  note="470R: ~1.8 W at 29.4 V into a welded contactor. Bus falls in ~3 s (depends on the drivers' capacitance; measure)")
NFET(s, "N-FET 60V >=0.5A, Rds(on) spec'd at Vgs 2.5V (TBD)", "DIS_G", "DIS_D", "GND",
     lib="Transistor_FET:Q_NMOS_GSD", role="Q_DIS",
     note="Rds(on) must be guaranteed at Vgs 2.5 V (not a 2N7002-class part)")
R(s, "1M", "3V3", "DIS_G", note="Biased on from always-on 3V3: holds a dead bus at 0 V")
NFET(s, "2N7002", "SW_ON_K", "DIS_G", "KOFF_S", role="Q_DIS_OFF",
     note="CHAIN_K live AND (Draft5 5a) K1 coil on (Q_KOFF in series) turn the bleed off")
# LEDs (nit 13: 15k 0805, ~50 mW at 29.4 V)
R(s, "15k", "CHAIN_K", "ARM_A", fp=R0805)
LED(s, "ARMED (green)", "ARM_A", "GND", role="LED_ARMED")
R(s, "15k", "SAFETY_24V", "TRIP_A", fp=R0805)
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
     {"1": "K1_SENSE", "6": "K_SCH", "3": "CHG_INH_N", "4": "CHG_OK_BUF", "2": "GND", "5": "3V3"}, role="U_SCHMITT",
     note="A: K1_SENSE -> K_SCH (K_BUF = K_SCH AND K1_ON AND ARMED_L, via U_KBUF_AND). B: Draft4 (12): CHG_INH_N -> CHG_OK_BUF, a clean edge for U_AND (the contactor "
          "delay moved to U_CON_TMR)")
C(s, "100nF", "3V3", "GND")
part(s, "U", "74xGxx:74LVC1G17", "SN74LVC1G17DBVR", SOT23_5,
     {"1": "NC", "2": "SW_RC", "3": "GND", "4": "SW_DLY", "5": "3V3"}, role="U_SW_SCHMITT",
     note="SW_24V delay RC -> SW_DLY")
C(s, "100nF", "3V3", "GND")
part(s, "U", "74xGxx:74LVC2G08", "SN74LVC2G08DCUR", VSSOP8,
     {"1": "K_BUF", "2": "CON_DLY", "7": "CON_EN", "5": "SW_DLY", "6": "MB_SEL", "3": "SW_EN",
      "4": "GND", "8": "3V3"}, role="U_LOGIC",
     note="A: CON_EN = K_BUF AND CON_DLY (Q_CON off at once when CHAIN_K drops). B: SW_EN = SW_DLY AND contactor-closed")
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
D(s, "S2M", "PRE_R2", "MOTOR_BUS", fp=SMA, lib="Device:D", role="D_PRE2",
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
     note="Ideal-diode controller, anode = SW_PRE. EN tied to ANODE: unpowered while Q_SW24 is off. "
          "Draft3 (8): CATHODE's negative abs max TO VERIFY; D_SW24_NEG holds SW_24V above ~-0.5 V")
C(s, "100nF", "IDL_CAP", "SW_PRE", note="VCAP charge-pump cap, VCAP to ANODE (from memory of the datasheet: TO VERIFY)")
part(s, "Q", "Transistor_FET:Q_NMOS_SSSGD_AvalancheRated", "HYG025N06LS1C2", "Package_TO_SOT_SMD:TDSON-8-1",
     {"1": "SW_PRE", "2": "SW_PRE", "3": "SW_PRE", "4": "IDL_G", "5": "SW_24V"}, lcsc="C2827231", role="Q_IDEAL",
     note="Source = SW_PRE (anode side), drain = SW_24V. 60 V 2.1 mOhm: ~0.3 W at 12 A")
# S1/S2 helpers on this sheet: ESTOP_SENSE clamp (S6)
ZCLAMP(s, "ESTOP_SENSE", val="BZT52C5V1 (IR at 3.3 V TO VERIFY)", role="DZ_ES",
       note="Draft3 (3): 5.1 V (Vz <= ~5.4 V at 5 mA) so P1 stays under the TCA9534's ~6 V abs max (was 5.6 V: up to "
            "6.0 V). Needs IR <= ~8.6 uA at 3.3 V, hot, for R_ES_PU 100k: TO VERIFY")
# S3 (8809f35): K1 coil sense ACROSS the coil, opto to P7 (LOW = coil energised)
R(s, "10k 1%", "K1_COIL_HI", "OPT_A", fp=R1206, role="R_OPT",
  note="10k: feeds U_K1_COIL's and (Draft5) U_K1_ON's LEDs in series: 1.26 mA at a 16 V pack -> >= 126 uA at a "
       "10 % worst CTR vs 30 uA needed (4.1x). 80 mW at 29.4 V (1206)")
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
D(s, "ES2D (2A 200V fast Si)", "GND", "SW_24V", fp=SMA, lib="Device:D", role="D_SW24_NEG",
  note="Draft4 (7): silicon fast diode (was SS36 Schottky: mA-class hot leakage at 29 V). Holds SW_24V (LM74700 "
       "CATHODE) above ~-1 V while the brake coils' current and wiring inductance pull it below GND")

# ---------------- Draft4 additions
# 6: CON_LSG pull-down: an open R_CON_EN must not let Q_CON_LS float on
R(s, "100k", "CON_LSG", "GND", role="R_CON_LS_PD", note="Draft4 (6): Q_CON_LS off if R_CON_EN opens")
# 2, 4: precision timer on TMR_RC (R_CON_T 1M x 2 uF C0G from K_BUF), thresholds as fixed fractions of K_BUF
C(s, "1uF C0G 25V 5%", "TMR_RC", "GND", fp=C1206, role="C_TMR2", note="Draft4: 2nd of 2 x 1 uF C0G")
R(s, "1.96M 0.1%", "K_BUF", "TMR_HI", role="R_TMR_A", note="Draft4: K_BUF tap divider (1 uA only while armed)")
R(s, "825k 0.1%", "TMR_HI", "TMR_LO", role="R_TMR_B", note="TMR_HI = 0.506 x K_BUF (PD_OK 1.25/1.41/1.52 s)")
R(s, "1.18M 0.1%", "TMR_LO", "GND", role="R_TMR_C", note="TMR_LO = 0.298 x K_BUF (contactor 0.63/0.71/0.76 s)")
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
R(s, "1.65M 0.1%", "PW_TAP", "GND", role="R_PW_TAP_B", note="Draft5: 1.65M (was 1.58M): PRE_WIN 1.72/1.95/2.21 s")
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
LLFET(s, "K_BUF", "KB_N", "GND", role="Q_KB_INV", note="Draft5: KB_N = NOT K_BUF. Draws nothing while parked")
R(s, "100k", "3V3", "KB_N", role="R_KB_PU", note="Draft5: 33 uA only while armed (Q_KB_INV on)")
LLFET(s, "KB_N", "TMR_RC", "GND", role="Q_TMR_RST", note="Draft5: holds the shared timer at 0 V while K_BUF is low")
LLFET(s, "KB_N", "PW_RC", "GND", role="Q_PW_RST", note="Draft5: holds the PRE_WIN timer at 0 V while K_BUF is low")
# 5: K_BUF also needs K1's coil energised (pole-B weld)
part(s, "U", "Isolator:LTV-817S", "LTV-817S", "Package_DIP:SMDIP-4_W9.53mm", {"1": "OPT_B", "2": "K1_COIL_LO",
     "3": "GND", "4": "K1_ON_N"}, role="U_K1_ON",
     note="Draft5 (5): 2nd coil-sense opto, LED in series with U_K1_COIL's (R_OPT): ~1.26 mA at a 16 V pack. "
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
     note="Draft6 (1): D-FF used as an S-R latch: ~PRE = START_GATE_N sets ARMED_L, ~CLR = K1_ON clears it. At Start "
          "both are low for a few us (Q = H while both are asserted: TI table TO VERIFY), then K1_ON rises while "
          "~PRE is still held for the ~50 ms pulse, so Q stays H. CLK and D tied low. Pins from KiCad's symbol")
C(s, "100nF", "3V3", "GND")

# ===================================================================== 8. charge inhibit
s = "p8"
CONN(s, 2, ["CHG_INH_RAW", "GND"], MF2, role="J_CHG_INH",
     note="XLR pin 3 and pack negative only. PINOUT TO BE METERED (pin 2 vs 3 disputed)")
R(s, "10k", "CHG_INH_RAW", "CHG_INH_N", note="Draft2: 10k (was 1k) so 29 V on the pin is limited to ~2.4 mA into DZ_CHG")
R(s, "68k", "3V3", "CHG_INH_N",
  note="Draft3 (3): 68k (was 100k) so zener + two LVC inputs at datasheet-max leakage (~13.4 uA) still read >= 2.29 V. "
       "49 uA only while a charger is plugged in")
C(s, "100nF", "CHG_INH_N", "GND")
part(s, "U", "74xGxx:74LVC1G14", "SN74LVC1G14DBVR", SOT23_5,
     {"1": "NC", "2": "CHG_INH_N", "3": "GND", "4": "CHG_INV", "5": "3V3"}, role="U_CHG_INV",
     note="Draft4 (12): Schmitt inverter (was 1G04): CHG_INH_N is an RC/zener node. Same pinout")
C(s, "100nF", "3V3", "GND")
R(s, "10k", "CHG_INV", "CHARGER_PRESENT", note="GPIO34 active high = charger in")
CLAMP(s, "CHARGER_PRESENT", role="D_CHG_CLAMP")
ZCLAMP(s, "CHG_INH_N", val="BZT52C5V6 (IR at 3.3 V TO VERIFY)", role="DZ_CHG",
       note="Draft2 (S5): protects U801, U702 and Q_CHG's gate if the XLR pinout puts 29 V here. A zener, not a BAT54S: "
            "a BAT54S would push ~2.5 mA into 3V3, which the buck can't sink")

# ===================================================================== 9. brakes
s = "p9"
FUSE(s, "5A mini blade", "SW_24V", "BRAKE_PWR", fp="Fuse:Fuseholder_Blade_Mini_Keystone_3568", role="F_BRAKE")
for n in range(1, 5):
    R(s, "100R", "BRAKE_G12", "BRAKE%d_G" % n)
    R(s, "100k", "BRAKE%d_G" % n, "GND")
    part(s, "Q", "Transistor_FET:BUK9M120-100EX", "BUK9M120-100EX (candidate)", LFPAK33,
         {"1": "GND", "2": "GND", "3": "GND", "4": "BRAKE%d_G" % n, "5": "BRAKE%d_LO" % n}, role="Q_BRAKE%d" % n,
         note="Draft3 (6): 100 V 11.5 A 119 mOhm LFPAK33 (KiCad lib data), gate now ~12 V from GATE_12V. ~0.15 W at 1 A. "
              "Vds peak ~56 V plus pack transients. Off whenever SW_24V is off: the coil dumps into its own ES1D + zener")
    CONN(s, 2, ["BRAKE_PWR", "BRAKE%d_LO" % n], MF2, role="J_BRAKE%d" % n)
    D(s, "ES1D", "BRAKE%d_LO" % n, "BRAKE%d_CL" % n, fp=SMA, lib="Device:D")
    DZ(s, "SMAZ24 (24V 1W)", "BRAKE_PWR", "BRAKE%d_CL" % n, fp=SMA)
CONN(s, 2, ["SW24_BUF", "BRK_BYP"], PH % "1x02", role="J_BRAKE_BYPASS",
     note="Draft2: one shunt = brakes released whenever SW_24V is on (drives the GATES via U_BRK, no longer shorts the drains). "
          "Out = BRAKE_RELEASE (GPIO23) decides")
# ---------------- Draft2 additions
part(s, "U", "74xGxx:74LVC1G3208", "SN74LVC1G3208DBVR", SOT23_6,
     {"1": "BRAKE_RELEASE", "3": "BRK_BYP", "6": "SW24_BUF", "4": "BRAKE_GATE", "5": "3V3", "2": "GND"},
     role="U_BRK", note="BRAKE_GATE = (BRAKE_RELEASE OR bypass) AND SW_24V-on. Pins 1/3 = OR inputs, 6 = AND input "
                        "(from the KiCad symbol's graphics; check TI's table)")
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
   note="Draft4 (5): BRAKE_G12 <= 8.7 V (8.2 V +-5 %), so the BUK9M120 gates stay inside an assumed +-10 V. "
        "Logic-level gates are fully on at ~7.5-8 V")

# ===================================================================== 10. pump
s = "p10"
FUSE(s, "10A ATO", "SW_24V", "PUMP_PWR", fp="Fuse:Fuseholder_Blade_ATO_Littelfuse_Pudenz_2_Pin", role="F_PUMP",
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
R(s, "4.7R", "PUMP_GL", "PUMP_G")
R(s, "10k", "PUMP_G", "GND", role="R_PUMP_PD")
R(s, "680R 0.75W", "G12_IN", "GATE_12V", fp=R2010,
  note="Shunt supply: live only while SW_24V is on. Draft4 (9): 680R (was 1.5k): ~4.4 mA at a 16 V pack; "
       "0.40 W at 29.4 V (0.75 W part)")
DZ(s, "SMAZ12 (12V 1W)", "GND", "GATE_12V", fp=SMA)
C(s, "4.7uF 25V", "GATE_12V", "GND", fp=C0805)
C(s, "100nF", "GATE_12V", "GND")
D(s, "V10P10 (10A 100V, TBD)", "PUMP_LO", "PUMP_PWR", fp="Package_TO_SOT_SMD:TO-277A", role="D_PUMP_FW")
DZ(s, "SMBJ33A (TVS)", "GND", "PUMP_LO", fp=SMB, role="TVS_PUMP")
# ---------------- Draft4 additions
D(s, "1N4148W", "SW_24V", "G12_IN", lib="Diode:1N4148W", role="D_G12_BLK",
  note="Draft4 (1): GATE_12V's caps can't back-feed SW_24V after a trip, so SW24_SENSE/P6 stay low and the brakes "
       "stay in their zener clamps. <= ~20 mA forward at 29.4 V")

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
    "p7": ["SW_PRE", "PW_VCC"],  # PW_VCC: U_PRE_WIN fed from K_BUF (logic output) through R_PW_VCC
    "p10": ["GATE_12V"],
    "p11": ["TRK_VIN", "TRK_5V"],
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
        "GPIO35 = motor supply after the contactor: still present ~3 s after a trip (depends on the drivers' capacitance; measure) = welded contactor.",
    ],
    "p7": [
        "K1 self-holding: STOP_RET -> [Q_START || K1 contact A] -> K1 coil -> Q_WDT -> Q_CHG -> GND. Start pulse ~50 ms.",
        "A fault always wins over Start: the Start edge pulse is ANDed with WDT_OK and CHG_OK; a press during a fault is spent.",
        "Stop loop: motor-line e-stop's AUX NC contact -> radio-stop NC. It is upstream of the K1 coil and contact B.",
        "J_STOP shorting plug = NO EXTERNAL STOP: BENCH ONLY. J_STOP has GND between STOP_OUT and STOP_RET.",
        "ESTOP_SENSE: option A (fitted) = e-stop's 2nd contact on J_STOP 5-6; option B (DNP) = divider from STOP_RET.",
        "K_BUF = CHAIN_K live (K1_SENSE) AND K1's coil energised (U_K1_ON, Draft5) AND ARMED_L (U_ARM, Draft6: set by START_GATE,",
        "cleared whenever K1_ON is low): a welded K1 can't arm, nor re-arm after a trip without a real Start.",
        "SEQUENCE: K_BUF up -> precharge for PRE_WIN (1.72-2.21 s, then OFF whatever happens) -> contactor after 0.63-0.79 s ->",
        "  PRE_WIN ends -> PRE_DONE = PD_OK (independent timer, >= 1.25 s) -> SW delay 0.04-0.11 s -> SW_24V",
        "  (1.76 / 2.02 / 2.33 s after CHAIN_K, min > 1.2 s)",
        "  only while MOTOR_BUS is within ~0.5 V of CHAIN_K (comparator) [or AUX contact, DNP]. Once on, OFF only below ~60 % (25 V).",
        "PRE_WIN too short (timer part open) or never ending: PRE_DONE latches 0 / never sets, so SW_24V never comes on.",
        "Timers: C0G ratio timers read by TLV7031 comparators against taps of K_BUF (no '123 on this chain since Draft4).",
        "CHAIN_K drops or K1's coil drops -> Q_CON, precharge, PRE_DONE and SW_24V off at once; every delay resets fully; D_CHAINK_NEG holds CHAIN_K above ~-0.5 V.",
        "See Exports/RobotBoardV1-Draft5-2026-12-22-SafetyChain.svg for the chain as a circuit (keyed to these designators).",
        "DNP EN-pulse on re-arm: rebooting the ESP32 stops the heartbeat, so K1 drops again. Owner to weigh.",
        "J_CONTACTOR2 (DNP): OWNER'S CALL. Coil via an added e-stop contact block or pilot relay, not CHAIN_K.",
        "Bus bleed: 470R 5W; PTC is a fault fuse only (TO SIZE). Bus falls in ~3 s (drivers' capacitance; measure).",
        "FRAME WIRING (not on this board): a second regen diode goes across the motor-line e-stop.",
        "FIRMWARE PRECONDITION: no driving on V1 until 'loss of motor power = B' firmware is built and reviewed.",
    ],
    "p8": [
        "A BROKEN INHIBIT WIRE READS AS 'NO CHARGER' (chain allowed).",
        "Connector pinout to be metered: XLR pin 2 vs 3 is disputed.",
    ],
    "p9": ["GPIO23 BRAKE_RELEASE UNCONFIRMED. HIGH = release (polarity change from today's relay: tell Firmware).",
           "BRAKE_GATE = (BRAKE_RELEASE OR J_BRAKE_BYPASS) AND SW_24V on: brakes engage the moment SW_24V drops.",
           "Draft3: BRAKE_GATE is level-shifted to GATE_12V (BRAKE_G12), which exists only while SW_24V is on.",
           "J_BRAKE_BYPASS: fit its one shunt until Firmware writes brake control.",
           "SW24_SENSE also goes to TCA9534 P6 (firmware sees SW_24V on while not armed = Q_SW24 shorted)."],
    "p10": ["Assumes a 24 V pump. Soft start by firmware PWM."],
    "p12": ["J_POWERSTAGE: FUTURE -- NOT CONNECTED."],
    "p13": ["WHOLE BLOCK DNP. Pin choices (USART3/6 TX, SPI4 TFT, TIM4 RC, PE7/PE8) are the builder's: agree with Firmware."],
    "p14": ["MOTOR POWER STAGE -- Owner to pick a path (today's MDDS30s off-board in V1; on-board 4-channel H-bridges in V2)."],
}
