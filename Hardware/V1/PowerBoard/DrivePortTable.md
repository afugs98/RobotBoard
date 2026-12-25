# Drive port, power board copy (Draft6)

*Board builder, 2026-12-23.* A copy of the drive-port table in `../DesignSpec-V1-Draft.md` ("Draft 7 changes"),
which is the main board's file (read-only here). `Scripts/check_netlist.py` checks the board against **this** copy,
and reports every row where it differs from the main spec.

**The only difference: pin 22** (lead, agreed with Firmware, 2026-12-23). The power board drives AT_LIMIT_N there;
the main spec still says "MDDS_TX ... NC on the power board". **For the lead:** the main spec's pin-22 row needs the
same change (main board builder), and the main board must not drive MDDS_TX into pin 22 unless it is in MDDS30
mode with the adapter cable (no power board on that cable).

**Drive-port pinout (Micro-Fit 3.0, 2×12; "out" = from the main board).** The power-board builder uses this exact table.

| Pin | Net | Dir | Notes |
|---|---|---|---|
| 1 | PWM_L | out | this board's left wheel; 10 k pull-down at the power board |
| 2 | GND | | |
| 3 | PWM_R | out | right wheel; 10 k pull-down at the power board |
| 4 | GND | | |
| 5 | DIR_L | out | pull-down at the power board |
| 6 | DIR_R | out | pull-down at the power board |
| 7 | DRV_SLEEP_EN | out | high = drivers may wake; 10 k pull-down at the power board, so a loose cable = asleep |
| 8 | GND | | |
| 9 | VREF_L | out | analog 0–1.5 V, RC at the power board |
| 10 | VREF_R | out | analog |
| 11 | GND | | |
| 12 | ISENSE_L | in | the driver amp's output, buffered or with series R at the power board |
| 13 | ISENSE_R | in | |
| 14 | GND | | |
| 15 | TEMP | in | NTC divider at the power board (the power board's local rail) |
| 16 | REGEN_I | in | bidirectional bus-current sense, analog, mid-scale = 0 A |
| 17 | GND | | |
| 18 | NFAULT_N | in | open-drain, both drivers wire-ORed; pull-up on the main board to 3V3_PERIPH |
| 19 | SHORT_N | in | open-drain, from the power board's short comparator(s) |
| 20 | REGEN_N | in | open-drain, regen above the threshold (TO SET, clearly above what the decel limit allows) |
| 21 | GND | | |
| 22 | AT_LIMIT_N (power board) / MDDS_TX (MDDS30 mode only) | in | **Draft6 (lead + Firmware, 2026-12-23):** open-drain, low while either driver is chopping at its current limit (both SNSOUT wire-ORed, stretched to >= 30 ms worst case, 47 ms nominal (2026-12-25; Draft7, checker S5, said >= ~35 ms)), through an Ioff-specified SN74LVC1G06; pull-up on the main board. On the main board, MDDS_TX only in MDDS30 fallback mode (adapter cable) |
| 23 | BOARD_PRESENT_N | in | tied to GND on the power board; pull-up on the main board (3V3_PERIPH) |
| 24 | REF_SENSE | in | the power board's INA240 mid-rail reference (VS/2), through about 10 kΩ; the main board reads REGEN_I − REF_SENSE, and REF_SENSE against its own ground shows the ground offset (lead with Firmware, 2026-12-23; was GND) |
