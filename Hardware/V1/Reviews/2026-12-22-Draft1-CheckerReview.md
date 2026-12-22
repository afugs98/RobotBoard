# Checker's review of Draft1 (commit 55fa086), 2026-12-22

*Independent checker (Opus, high effort), read-only. Recorded verbatim by the lead; the Draft 2 fixes are listed in `DesignSpec-V1-Draft.md`, "Draft 2 changes".*

## Checker's review: RobotBoardV1 Draft1 schematic (commit 55fa086)

**Verdict:** not ready for layout. There are 3 blockers, all on sheet 7. The pins and nets match `design.py` exactly, and most of the safety-chain logic is right. The problems are in how the power parts behave when things switch off.

I read the spec, the README and `Scripts/design.py`. I re-ran ERC and exported a fresh netlist with headless kicad-cli. My netlist parse matched `design.py` (check_netlist: 326 parts, 0 problems). I also rendered sheets 6 and 7. I changed nothing in the repo; `git status` is clean. My scratch files are in /private/tmp/claude-501/s/859286711241/scratchpad/schchk/. All currents, voltages and timings below are my own estimates from the values as drawn, not from datasheets.

### BLOCKERS

**B1. SW_24V (brakes and pump) can come on with no working drive.**
- **Parts:** Q710 Q_SW24, Q712 Q_SW_MB, D710/R728/R729 (MB_OK), precharge Q708/R723/D709; net MOTOR_BUS.
- **What's wrong:** "MOTOR_BUS above about 20 V" is also true during precharge. The precharge path takes the bus to nearly pack voltage. With a guessed ~2000 µF of bus capacitance, it passes 20 V about 0.1–0.2 s after arming. That is before the contactor closes (~0.5 s) and while the MDDS30s are still booting. This is exactly the case the spec says SW_24V must block.
- **Worse case:** if the contactor never closes (coil wire off, Q706 open, coil open), precharge holds the bus at ~25–28 V with the MDDS30s' idle draw. SW_24V then stays on indefinitely. With J_BRAKE_BYPASS fitted (the planned default), the brakes are released, but the drives have at most ~0.6 A through 47 Ω.
- **Scenario:** the robot is armed on a slope, the contactor fails to pull in, the brakes release and the robot rolls.
- **Extra weakness:** the MB_OK zener (BZT52C18) runs at only ~5–35 µA, well below its 5 mA test current, so the threshold is softer and lower than the README's 19.5–21.6 V.
- **Fix:** make "bus up" mean "contactor closed":
  - add a hardware precharge timeout (~1 s after CHAIN_K);
  - enable SW_24V only after that timeout plus the MDDS30 boot time, AND MB_OK;
  - use a real comparator, or a zener biased at mA, for the threshold.

**B2. Precharge resistor overloads on one common fault.**
- **Parts:** R723 47 Ω 5 W, Q708, F701 2 A.
- **What's wrong:** precharge stays on for as long as CHAIN_K is live. If the contactor never closes, or MOTOR_BUS is shorted downstream, R723 takes about 0.63 A, ~18 W, with no end. F701 (2 A) never blows. That is a heat or fire risk in an enclosed robot from a single fault such as an unplugged coil connector.
- **Status:** the README lists it as open item 10. It should be fixed before layout, not left open.
- **Fix:** the same precharge timeout as B1. Optionally add a thermal fuse or PTC sized for R723.

**B3. Contactor turn-off drives CHAIN_K to about −30 to −40 V on every trip.**
- **Parts:** J702 coil, D704 ES1D + D705 SMBJ24A (wired across the coil), Q706 with its gate held by C706 4.7 µF; net CHAIN_K.
- **What happens:** when K1 pole B opens (watchdog or charger trip), Q706 stays on for ~0.5–1 s because of C706. The coil current then freewheels through D704 and D705. CON_LO is held at GND, so CHAIN_K swings to about −(V_TVS + 0.7 V), i.e. −28 to −40 V.
- **Effects:**
  - LED_ARMED (D713) is reverse-biased at up to ~40 V through 10 k. LEDs are typically rated 5 V reverse.
  - K1_SENSE goes to about −5 V and injects into TCA9534 P2. The BAT54 (D703) clamps only to 3V3, not below GND.
  - K1 pole B opens with ~24 + 40 ≈ 64 V across it, while the G5V-2 is rated for 30 V DC. That arcing wears the contacts and raises the weld risk (see S3).
  - In an e-stop trip, the contactor current (~0.25 A) instead freewheels through D702 (1N4148W) and Q703/Q704 until K1 opens.
- **Fix:**
  - add a diode from GND to CHAIN_K so CHAIN_K can't go below about −0.7 V;
  - make Q706 turn off at once when CHAIN_K drops, e.g. a diode from CON_G to CHAIN_K, or a small transistor that discharges CON_G. Then CON_LO flies up into the ES1D/SMBJ24A clamp, so release stays fast. Q706's Vds would be about 65 V, inside its 100 V rating.

### SHOULD-FIX

**S1. On a trip the brakes engage slowly, not "at once".**
- **What happens:** when SW_24V drops while the brake FETs Q901–Q904 are on (BRAKE_RELEASE high, or J_BRAKE_BYPASS fitted), the low ends of the coils stay at GND. The coil current then freewheels through the pump's parts: Q1001's body diode, then D1002, F1001, F901 and back into BRAKE_PWR. That clamps at about 1.5 V, not at the ~24 V of the SMAZ24 zeners.
- **Effect:** a slow, diode-style release. My guess is several times slower than the zener clamp.
- **Fix:** turn the brake FETs off whenever SW_24V is off. For example, make the bypass jumper tie the gates to a signal taken from SW_24V, instead of shorting the drains to GND. Or put a series diode in BRAKE_PWR and add a high-side clamp.

**S2. One FET failure releases the brakes while parked, and nothing sees it.**
- **What happens:** if Q710 (Q_SW24) fails short drain to source, SW_24V is always on. With J_BRAKE_BYPASS fitted, the brakes are released while parked. No signal from SW_24V reaches the ESP32 or the TCA9534.
- **Fix:** add a SW_24V sense divider to a spare TCA9534 input (P6). Consider a second series element in the brake feed.

**S3. K1 and Q_START are single points of failure that nothing detects.**
- **K1 pole B weld (contacts 13 to 9):** CHAIN_K stays live while the stop loop is closed. The watchdog and the charger then can't remove motor power. K1_SENSE reads CHAIN_K, so it can't tell a weld from a normal latch. B3 makes this weld more likely.
- **Q702 (Q_START) shorted, or U702/Q701 stuck on:** K1 re-arms on its own when the e-stop is released, as long as heartbeat and no-charger are present. That means a restart without a Start press.
- **Fix:**
  - sense the coil side too (e.g. K1_COIL_LO, or a contact that follows the coil), so firmware can compare coil and contact;
  - have firmware run a self-test at each arm: hold the heartbeat back and confirm K1 drops;
  - or use a relay with force-guided contacts.

**S4. Gate drive is marginal in several places.**
- **Q703/Q704 (2N7002):** Q703 gets 3.3 V. Q704 gets only 3.0 V, because the 100 k up and the 1 M down (R708) on CHG_INH_N form a divider. The 2N7002's Vth can be as high as 2.5 V, so K1 may not pull in, or may chatter. Fix: use FETs with Rds(on) guaranteed at 2.5 V, and change R708 to about 10 M.
- **Q901–Q904 "SI2308A" (LCSC C347491):** the Vishay Si2308 has a Vth of 1–3 V and is specified at 4.5 V. Driven at 3.3 V it may sit half-on and get hot. I couldn't confirm the LCSC part's datasheet.
- **Q706 contactor delay:** the gate only reaches 4.3 V at 24 V (5.3 V at 29.4 V). With a Vth of 1–3 V, the 0.5 s delay becomes about 0.2–2 s, and the FET ramps through its linear region.
- **Fix for Q706:** a Schmitt or comparator stage (as the README already suggests) and a logic-level FET.

**S5. The charge-inhibit input has no protection, and its pinout is disputed.**
- **Part:** J801 to CHG_INH_N, through only 1 k (R801).
- **What happens:** if the XLR pin 2/3 dispute ends with this pin on charger + or pack +, up to ~29 V reaches:
  - U801 and U702 (abs max 6.5 V);
  - the gate of Q704 (±20 V).
  
  A Q704 that fails short drain to source silently removes the charger interlock.
- **Fix:** about 10 k in series plus a BAT54S clamp, or a zener.

**S6. J_STOP pin order puts the wrong signals next to each other.**
- **Pins 1 and 2 (STOP_OUT, STOP_RET) are adjacent:** a crushed cable that shorts them bypasses the radio stop and the e-stop's auxiliary contact. The e-stop's heavy contact still breaks the motor line.
- **Pin 2 (24 V) sits next to pin 3 (ESTOP_SNS_RAW):** a short there puts 24 V through 1 k into TCA9534 P1, which has no clamp.
- **Fix:** put GND between pins 1 and 2 (a short to GND just blows F102, which is safe), and add a clamp on ESTOP_SENSE.

**S7. Ratings.**
- **Brake FET voltage:** peak Vds is about 56 V on a 60 V part, and higher during pack transients up to the SMCJ33A's ~53 V clamp. Use 80–100 V FETs, or a lower-voltage zener.
- **D712 (V15P45):** about 7.5 W at 15 A in TO-277A, which is not realistic. Use an ideal-diode controller (the README already suggests this).
- **Fuses:** F1001 (15 A) is the same size as the main fuse F101 (15 A), and F901 (5 A) comes on top. Set a load budget for SW_24V below ~12 A.

**S8. Idle-current audit: paths the README misses.**
- **Back-feed into unpowered parts:**
  - U0TXD goes through 1 k (R306) into the unpowered CH340C, which can back-power USB_3V3.
  - MODEM_TX and GPS_TX go through 1 k into an unpowered tracker.
  
  Both draw about mA while the ESP32 is awake and the other side is off. While asleep, it depends on how the pins are left. Fix: buffers with Ioff, or firmware rules for pin states.
- **LVC inputs held at 3.0 V:** CHG_INH_N sits at 3.0 V instead of the rail, so U801 and U702 can draw extra input current. Raising R708 to ~10 M (S4) also fixes this.
- **Power-FET leakage when hot:** Q708 leaks into the bleed, and Q710 into the 12 V zener D1001 through R1004. That is nA at 25 °C but can be tens of µA in the sun.
- **Overall:** the README's ~38 µA typical total is plausible. The buck's 26 µA comes from the spec and has no source. At datasheet maximums, C101, C209 and the extra leakage above can push the total past 60 µA. Measure it on the first board.
- **Correct claim:** the README is right that the bleed-gate bias (R731) draws ~0 µA while parked.

### NITS
- **Start window:** U702 is a level AND during the 150 ms pulse. A fault that clears inside that window (e.g. the charger unplugged within 150 ms of pressing Start) still arms.
- **LED resistors:** R732 and R733 (10 k, 0603) dissipate about 75 mW at 29.4 V.
- **F102:** an SMD 1812 fuse isn't field-replaceable, and a short on J_STOP blows it.
- **Fast re-arm:** re-arming within about 1 s skips the contactor delay, because C706 is still charged.
- **Spec conflict:** block 4 says the bus falls within ~1 s after a trip; block 7 estimates ~3 s. Firmware's weld rule has to use the longer time.
- **Firmware notes:**
  - HEARTBEAT must be toggled by the CPU, not by LEDC/RMT hardware, which keeps running if the CPU hangs;
  - ESTOP_SENSE reads "closed" whenever PERIPH is off;
  - turn off GPIO13's internal pull-up before sleep;
  - check that TRK_EN at ~0.6 V (internal pull-up against 10 k) is below the LMR36520's EN wake threshold.

### Checked and found right
- **Pins:** ESP32-WROOM-32E pin-to-GPIO map; strapping pins (0, 2, 5, 12, 15); input-only pins 34–39 used only as inputs; the active-high wake pins 34 and 39.
- **ICs (against KiCad's symbols):** TCA9534 pins and address 0x20 (non-A part); 74LVC1G123, 1G11, 1G04, 1G125 and 2G66 pins; CH340C; the auto-reset transistors in Espressif's arrangement; USB-C CC resistors.
- **Diodes and FETs:** BAT54S clamp orientation; P-FET source and drain orientation on Q101, Q401, Q702, Q708 and Q710, each with gate-to-source pull plus 15 V clamp.
- **Safety chain:**
  - the e-stop loop is upstream of both K1's coil and pole B;
  - K1's self-hold path;
  - Q703 and Q704 in series, with pull-downs (R608, R708, R705);
  - the Start one-shot fires on the press edge only, and a held Start can't re-arm;
  - precharge comes from PACK_PROT, never through the e-stop contact;
  - the bleed is off while CHAIN_K is live and on otherwise;
  - SW_24V is the AND of CHAIN_K and the bus sense, apart from B1.
- **Watchdog:** AC coupling means stuck high, stuck low or floating all time out. The jumper gives 500 / 250 / 150 ms, and open = 500 ms.
- **Other blocks:** pack-sense high-side switch, with matched ÷15 dividers on 35 and 36; I²C buffer arrangement; all 49 STM32 parts are DNP, and 63 DNP parts total carry `dnp yes` and "(DNP)".
- **ERC:** I re-ran it and got the same 3 errors, 0 warnings. All three are harmless:
  - the CH340C's V3 is tied to VCC to run it at 3.3 V;
  - the STM32's VCAP pins are tied together, and that block is DNP.
  
  But ERC proves little on this drawing: every pin is a labelled stub, so it can't catch topology errors like B1–B3.

### Couldn't verify (no datasheets here)
- **G5V-2 pin roles:** using 8 and 9 as NO matches the KiCad symbol's graphics (6 and 11 are drawn as NC). Still check against Omron's drawing.
- **Pinouts:** LMR36520 and TCA4307; TCA4307 state when unpowered; TPS2116 MODE/PR1 strapping; XT60 polarity.
- **Values and behaviour:** 74LVC1G123 K factor, Rext range and power-up reset; the UCC27511 pinout beyond the KiCad symbol; the C347491 FET spec; STM32H745 SMPS-pin wiring in LDO mode.

### Drafting
The text in the PDF is readable, but the drawing is a grid of parts with a labelled stub on every pin. No circuit is actually drawn. To review sheet 7, I had to rebuild the safety chain from `design.py`; I couldn't follow it on the page. Some text overlaps (e.g. D712 and F702). Before the Owner or Wags review it, sheet 7 needs a hand-drawn circuit, or at least a block diagram. Note: my PNG render cut off the right edge of the sheet, so I didn't look at everything on it.
