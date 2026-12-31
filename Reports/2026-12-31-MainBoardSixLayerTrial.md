# Main board on six layers: trial result

*ElectricalTeam board builder, 2026-12-31. V2 after the checker's review (`2026-12-31-CheckSixLayerTrial.md`: OK with fixes). This is an exploratory trial only, and it's not the base board without the Owner's yes. Repo afugs98/RobotBoard, branch `MainBoardSixLayerTrial`, from 4082091.*

## 1. Short answer

Six layers helps a lot but **doesn't finish the board**.

- **Stuck connections:** down from 210 on 131 nets to 73 on 55 nets.
- **Unrouted length (straight line):** down 62 %, from 9,152 mm to 3,456 mm. Without the Zio socket stubs it's down 64 %, from 8,850 to 3,221 mm.
- **DRC:** 0 clearance and 0 parity errors.
- **Rule checks:** every one passes except the three that count unfinished work: ISLANDS, PADLESS and FANOUT.

Two caveats on that gain:
- **"Two thirds" is an upper bound for what the layers alone did.** There's no four-layer control run, meaning the same rip-up, router changes and rounds on four layers. Part of the gain may come from the fresh re-route itself.
- **10 nets that were routed on 4082091 are now stuck.** Three are safety-chain nets: ESTOP_OK, BRK_PG and DRV_RUN (section 4).

Where the 73 stuck connections are, by the checker's count from `stuck.tsv`:

| Area | Stuck |
|---|---|
| Nucleo socket and Nucleo I/O sheets (p15 and p21) | **41** |
| Drive ports (p18) | 10 |
| WS1_FB and WS2_FB inside the WSn_LDO pours | 3 |
| Spread over p16 (the safety I2C bus, 12 by `stuck.txt`), p5, p4, p17 and others | 19 |

If local placement or pour changes are the lever, the Nucleo area comes first.

Not for fab.

## 2. Stackup

JLCPCB's standard six-layer stackup, **JLC06161H-7628**:
- 1.6 mm thick, 1 oz outer copper, 0.5 oz inner.
- Source: https://jlcpcb.com/impedance, read 2026-12-30. It matches the team's saved copy from 2026-12-23 (`Tools/JlcpcbRules/sources/Impedance.txt`, line 829).

| Layer | Use on this board | Thickness (mm) |
|---|---|---|
| F.Cu | signals, parts, outer pours | 0.035 |
| 7628 prepreg | | 0.2104 |
| In1.Cu | GND plane (unchanged) | 0.0152 |
| core | | 0.4 |
| In2.Cu | **new signal layer** (references In1 GND) | 0.0152 |
| 7628 prepreg | | 0.2028 |
| In3.Cu | **new signal layer** (references In4) | 0.0152 |
| core | | 0.4 |
| In4.Cu | 3V3 / 3V3_PERIPH / GND plane (the old In2's three zones, same outlines and priorities) | 0.0152 |
| 7628 prepreg | | 0.2104 |
| B.Cu | signals, outer pours | 0.035 |

- **Total:** the layers add up to 1.554 mm.
- **Dielectric constant (Er):** 4.4 for 7628 prepreg and 4.6 for the core, from the same page (`Impedance.txt` lines 90 and 107). The earlier draft of this report wrongly marked them ASSUMED. The loss tangent, 0.02, isn't on the page and is ASSUMED.
- **Keep-outs that moved:** the two that covered every copper layer now cover all six: the ESP32 antenna keep-out, and the one inside the ESP32-WROOM-32E footprint.
- **Keep-outs that didn't move:** seven In2-only rule areas stayed on In2. They're named "No In2 fill over J1502/J1503/J1504/J1505/J2104/J2105/J1902's pins", and they stop 3V3 slivers forming between pin rows.
  - `make_six_layer.py` moved the In2 zones to In4 but left these on In2, which is now a signal layer where they do nothing.
  - So the In4 plane fills between those pins on the trial board, and In2 carries seven stray pour keep-outs.
  - The effect on the numbers is likely small, since tracks were always allowed there. But R2 now sees plane under the Zio sockets, which slightly favors six layers.
  - A real six-layer board should move the seven to In4. I didn't re-run anything for this.
- **In2 and In3 coupling:** In2 and In3 sit 0.2028 mm apart, closer than either is to its plane (0.4 mm). No rule covers coupling between them.
  - The checker found only crossings of 1.5 mm or less, and no parallel runs.
  - A real six-layer board should add a rule, or route In2 and In3 at right angles.

## 3. JLC rule values and what a six-layer order changes

Every point below is from the team's saved JLC sources in `Tools/JlcpcbRules/`. No prices.

- **No tested six-layer rule values:**
  - The `.kicad_dru` files say "4- and 6-layer", but their canary (`test/RunTest-V3.sh`) builds only four-layer test boards.
  - BoardSetup lists only the four-layer stackup.
  - So no six-layer value has been tested. I used the same rule file unchanged.
- **No saved six-layer page:** `sources/SixLayerPcb.txt` is a saved "can't find that page" error. The six-layer facts here come from the capabilities, impedance and news pages instead.
- **No HASL on six layers:**
  - "FR-4/HDI boards with 6 or more layers ... do not support HASL" (`sources/PcbCapabilities.txt` line 190).
  - The trial board still says `(copper_finish "HAL lead-free")`. Six layers means ENIG or OSP.
  - ENIG costs extra above 30 % of board area (`JlcpcbCapabilities-2026-12-23.md`, XTRA #5). This board has a lot of pour.
  - Economic assembly on six layers looks to be 1.6 mm green ENIG only, 2–30 pieces. The capabilities file marks that as inferred.
- **The stackup must be named on the order:**
  - On four layers, JLC's "No requirement" stackup is the same build as JLC04161H-7628.
  - On six layers it isn't: the "No requirement" build uses 3313 and 2116 prepregs (0.0994 and 0.1164 mm) and 0.55 mm cores (`Impedance.txt` from line 739).
  - So the stackup in section 2 holds only if JLC06161H-7628 is chosen on the order.
- **Vias are filled and capped by default:**
  - On six layers and up, epoxy-filled and capped vias are JLC's default (`PcbCapabilities.txt` lines 405–411; `sources/NewsFreeViaInPad6to20.txt`).
  - The same text says "compatible with via diameters from 0.15 to 0.55 mm".
  - The board has 22 vias at 1.2/0.6 mm and 107 at 0.8/0.4 mm. Whether those can be ordered, filled or left open, **has to be confirmed with JLC**.

## 4. How it was done, and what changed besides layers

1. **Convert** (`Scripts/make_six_layer.py`):
   - copper layers set to 6;
   - the three In2 zones moved to In4;
   - the two all-copper keep-outs extended to six layers;
   - the stackup written in.
   - Section 2 covers the seven keep-outs this step missed.
2. **Rip up signals only** (`Scripts/ripup_signals.py`): 391 signal and high-Z nets, 11,242 tracks and 1,045 vias. These were kept as they were:
   - power copper;
   - the R5 guarded nets;
   - the WSn_PWR nets;
   - every pour and plane.
3. **Router and checks made to take six layers** (commit 398ac32):
   - The router routes signals on F, In2, In3 and B.
   - R2 applies to In3 and B against the In4 split plane.
   - Guarded and Power-class nets are kept off In2 and In3 (the new INNER check).
   - A net that needs more than the floor width may use an inner layer only if its class width carries its current at the IPC-2221 inner rating. Inner layers get no neck allowance.
4. **Route:**
   - run 1, power and safety chain first (`Scripts/route_first_six.txt`);
   - then rounds A, B and C: `--only` re-routes of what failed, plus `route_repair`.
5. **Fixes along the way:**
   - A router-model bug: a plane-net via outside its own region wasn't counted as a void. TFT_SCK_E crossed one on In3, so R2 failed 6 samples. After the fix and a re-route, R2 is 0. The fix applies on four layers too, and it's stricter.
   - `Scripts/test_six_layer.py`, 4 of 4.

**Local power-copper clears (beyond a signal-only rip-up):** to free pad escapes, I cleared short power-net copper near some pads and let the router redo it. Per the checker's geometry diff:
- **GND near Q902 and Q903:** 39 tracks removed. They came back as 35 tracks, all 0.40 mm (the GND floor, no necks), plus 6 new 0.6/0.3 vias, each rated 1.5 A EST against 1 A per pad.
- **WS1–4_LDO near pin 2 of U2001, U2003, U2005 and U2007:** tracks removed, plus 2 vias on WS3_LDO and 1 on WS4_LDO. They came back at 0.55 or 1.0 mm (floor 0.40) with new 0.6/0.3 vias.
- **Result:** both are fully re-joined, with no DRC unconnected item. The other 72 of the 83 power, safety and floored nets are identical to 4082091.

**What six layers did, versus the other changes** (the checker's comparison of `stuck.tsv` against 4082091's):
- **Freed by the local clears, not by layers:**
  - BRAKE2_G and BRAKE3_G, the Q902.4 and Q903.4 gates;
  - WS3_FB and WS4_FB.
  - The same clears would help a four-layer board.
- **Got worse:** 10 nets routed on 4082091 are stuck on the trial board: ADC1_REF, BRK_PG, DIR_R, DRV_RUN, ESTOP_OK, ISO_SCL, MODEM_TX, PF_DIRL_G, SHR_S and WS2_E. **ESTOP_OK, BRK_PG and DRV_RUN are safety-chain nets.**
- **No control:** without a four-layer re-run of this same pipeline, the gain from layers alone can't be separated from the gain from a fresh re-route.

## 5. Numbers, side by side

| | 4082091 | Six-layer trial (b307330) | Source |
|---|---|---|---|
| Stuck connections (ISLANDS) | 210 on 131 nets | **73 on 55 nets** | check_routing exports |
| Zio socket stubs deferred | 61 | 61 | check_routing exports |
| DRC unconnected | 271 | **134** (72 without socket stubs) | drc exports |
| DRC clearance / parity | 0 / 0 | 0 / 0 | drc exports |
| DRC other | 18 via_dangling, 19 lib_footprint_mismatch | the same, on the same 18 nets | drc exports |
| Unrouted length, straight line | 9,152 mm (8,850 without sockets) | **3,456 mm** (3,221 without sockets) | `Scripts/unrouted_length.py` |
| Islands with no pad | 4 | 1 (N_UARTB_RX) | check_routing exports |
| FANOUT problems | 4 | 1 (a stub with no end point) | check_routing exports |
| Vias | 2,186 | 2,242 | route_stats |
| Track length | F 10,001 mm, B 7,506 mm | F 8,800, In2 6,838, In3 3,964, B 2,984 mm | route_stats |
| Run time | not on record here | 8,096 s (2 h 15 min) | route logs |

- **4082091 column:** from the converted board before rip-up, which has the same copper as 4082091. Its files are now on the branch: `check_routing-4082091conv.txt` and `drc-4082091conv.json`. Its numbers equal 4082091's committed `MainBoardRouteSmall2-2026-12-30-*` exports.
- **lib_footprint_issues:** that DRC ran in a scratch folder with no `fp-lib-table` and also shows 16 of them. The committed four-layer DRC shows none.
- **The 18 via_dangling:** the same 18 nets on both boards (16 Nucleo `N_*` nets, plus MOD_3V3 and NUC_VIN). Each is an anchor via waiting for its Zio socket stub.
- **Run time:** run 1 5,205 s, A 333 s, B 2,393 s, C 165 s. The Mac was shared and swapping, at nice 20, so treat these as an upper bound.
- **Via sizes:**

  | | 0.45/0.2 | 0.6/0.2 | 0.6/0.3 | 0.8/0.4 | 1.2/0.6 |
  |---|---|---|---|---|---|
  | 4082091 | 1,765 | 36 | 256 | 107 | 22 |
  | Trial | 1,803 | 36 | 274 | 107 | 22 |

  route_stats prints the 0.45 mm via as "0.5/0.2".

**Stuck nets (73 on 55).** Starred nets were routed on 4082091.
- **Three each:** TEMP_R_A, PERIPH_OK, EXP_PWM1, CK_DIV.
- **Two each:** WS4, WS1_FB, TEMP_F_A, REGEN_R_A, ONB_SNS, DRV_RUN\*, DISP_DC, DISP_BL, CHG_E, BRK_PG\*.
- **One each:** ADC1_REF\*, CS_B, CS_E, DIR_R\*, DISP_MOSI, ESP_IO0, ESTOP_OK\*, EXP_ENC2_A, EXP_ENC2_B, EXP_PWM2, EXP_PWM3, EXP_PWM4, EXP_UARTB_TX, GATE_12V, H7_SCL, ISO_SCL\*, MB_SEL, MODEM_TX\*, MOSI_B, M_KBUF, N_UARTB_RX, PF_ATL, PF_DIRL_G\*, PF_REGEN_N, PR_PWM_L, PR_REGEN_N, RBL_E, RBR_B, SAFE_SDA, SCK_B, SCK_E, SCL, SD_CS, SHR_S\*, U0RXD, U0TXD, WS1, WS2, WS2_E\*, WS2_FB, WS3.

The full list with pads and boxes is in `stuck.tsv`.

**Power and safety nets still open:**
- **GATE_12V:** the R912.1 leg.
- **NUC_VIN:** J1503.15 waits with the socket stubs.
- **Safety-chain nets:**
  - on the route-first list, and stuck on 4082091 too: WS1_FB (2), WS2_FB (1), ONB_SNS (2), SAFE_SDA (1);
  - **new regressions:** ESTOP_OK (1), BRK_PG (2), DRV_RUN (2);
  - also open: M_KBUF (1).

**Closed since 4082091:**
- 3V3_PERIPH, USB_VBUS and PERIPH_EN (was stuck at U501.4);
- GATE_12V's U1001 group;
- the rest of the route-first list.

**Note on GATE_12V:**
- C1002.1, its 100 nF bypass, now reaches U1001.1 (the UCC27511 VDD pin) through two 0.6/0.3 vias and 2.6 mm of 0.20 mm In2 track.
- It passes every rule, but a gate driver's bypass belongs right at its pin.
- This join needs redoing if six layers goes ahead.

## 6. Current-carrying copper

**Same on both boards.** The checker diffed every track and via of the 83 power, guarded, switch-node, plane and floored nets by exact geometry:
- 72 are identical to 4082091.
- The changes are new joins on 3V3, 3V3_PERIPH, USB_VBUS, GATE_12V, NUC_VIN and PERIPH_EN, and the local GND and WSn_LDO clears (section 4).
- No Power-class, BRAKE_PWR, guarded, WSn_PWR or switch-node track is on In2 or In3.
- The team's WIDTH check passes on both boards: no track below the width its current needs, and no via rated below its current.

**PACK_PROT** is identical to 4082091:
- tracks are 1.0 or 2.0 mm, except the two inherited 0.40 mm necks at U201;
- ten 1.2/0.6 vias in five pairs, 6.0 A in parallel per leg, which meets the 4.3 A rule;
- 20 inherited 0.8/0.4 vias, which carry no load current in the measurement.

**Nets that now use inner layers.** All are allowed (none is Power class), and all pass WIDTH:

| Net | Inner layers | Width | Note |
|---|---|---|---|
| WS3_LDO, WS4_LDO | In2 | 1.0 mm | |
| NUC_VIN | In2, In3 | 0.40 mm | rated 0.456 A at 0.5 oz inner against 0.45 A, **1 % margin** |
| PERIPH_EN | In2 | 0.40 mm | |
| GATE_12V | In2, In3 | 0.55 mm, plus one 0.20 mm light leg | WIDTH sizes it at 0.5 A (gate-drive peaks, EST); the checker quotes ≤ 25 mA through R1004; the 0.55 mm track carries 0.57 A, so it passes either way |

**Gaps in the inner-layer width rule.** No track on this board falls into either gap.
1. **The floor gap.** The inner IPC rating applies only when a cut needs more than LIGHT_FLOOR. So a cut that carries real current but needs only the floor gets no inner check.
   - Example: BRAKEn_CL carries 1.0 A on a 0.20 mm floor. A 0.20 mm inner track carries about 0.27 A, yet it would pass WIDTH on In2.
   - The router's `route_to_plane` has the same gap. `route_net` uses the real cut current and is stricter.
2. **Loops.** Loops skip the inner rating.

Fix before a real six-layer board: size inner tracks by `ipc_w_inner(cur)` whenever `cur` is above the light current.

Also, `test_six_layer.py` case 3 re-implements the INNER check rather than running check_routing's. No test covers a neck on an inner layer, a guarded net on In2, or R2 on In3.

### measure_paths.py results: new and unreconciled, so not part of the comparison

`Scripts/measure_paths.py` is new on this branch, and no checker has reviewed it. It finds max flow over the copper graph.

**It disagrees with the team's WIDTH check.** It reports shortfalls that WIDTH, on both boards, doesn't. Part of the gap is that it rates every track at full IPC-2221 with no neck allowance, while the team's rule allows short necks at fine-pitch pads. Its results are the same on both boards, so they say nothing about four layers against six.

| Path | measure_paths says | Status |
|---|---|---|
| BRAKE_PWR, all four brakes | 2.10 A against 5 A, at 0.55 mm F.Cu trunk necks | **Also found, separately, by the 4082091 checker; being fixed on MainBoardRouteSmall** |
| TRK_SW | 1.50 A against 2.5 A EST, at two single 0.6/0.3 vias | **Also found by the 4082091 checker; being fixed on MainBoardRouteSmall** |
| BUCK_SW, NVB_SW, AUX_SW | 1.67 A against 2.5 A EST (0.40 mm) | unconfirmed; may be pad necks the team's rule allows |
| 3V3 and 3V3_BUCK at U202 | 1.01 A against 2 A (0.20 mm at U202) | unconfirmed; pad necks |
| TRK_VIN | 1.67 A against 3 A (0.40 mm) | unconfirmed |

- **Vias at exactly their rating** (in its EST via ratings):
  - the two TRK_SW vias, 1.5 of 1.5 A;
  - one PACK_PROT via to F1101, 3.0 of 3.0 A;
  - the 3V3_PERIPH 0.45/0.20 via at (174.18, 123.57), 1.00 of 1.0 A.
- **No baseline for 3V3_PERIPH:** the run on 4082091 didn't find that net's source ("source not found").
- **Before the Owner hears this:** the unconfirmed rows need their own review, reconciled with WIDTH.
- **Full output:** `measure.txt`; for 4082091, `measure-4082091.txt`.

## 7. Every check result

| Check | Result |
|---|---|
| DRC (`--refill-zones --severity-all --schematic-parity`) | 134 unconnected, 0 clearance, 0 parity, 18 via_dangling, 19 lib_footprint_mismatch |
| check_routing FAILS | ISLANDS 73, PADLESS 1, FANOUT 1 (all unfinished work) |
| R2 (split planes: In3 and B over In4) | 0 (202 samples waived at the net's own vias). The output line still says "In2"; only the label is stale |
| R3 (high-Z 1 mm from Power copper) | 0 |
| R5 (guarded band) | 0 |
| WSn_PWR on F.Cu, no vias | 0 |
| INNER (guarded or Power-class on In2/In3) | 0 |
| ONE (guarded and WSn_PWR nets in one island) | 0 |
| WIDTH (tracks / vias against their current) | 0 / 0 |
| FLOOR / CLASS | 0 missing / 0 misclassified |
| VIP (vias in or touching SMD pads) | 0 (60 thermal-pad vias, allowed) |
| test_route_rules | 26 of 26 |
| test_r5 | 12 of 12 |
| test_six_layer | 4 of 4 |
| JLC canary (`RunTest-V3.sh`) | PASS, on four-layer test boards only |

The checker confirmed that none of the router or check changes loosens anything on four layers.

## 8. Cost

Six layers costs more at JLCPCB than four. I didn't price it, as asked. Section 3 lists what else a six-layer order changes: the finish has to be ENIG (charged above 30 % area) or OSP, and the stackup must be named.

## 9. Verdict

**Six layers doesn't, on its own, finish this board.**

**For it:**
- It clears up to about two thirds of the stuck connections and the unrouted length, with clean DRC and every rule held.
- That two thirds is an upper bound, since there's no four-layer control run.

**Against it, or not settled by it:**
1. **73 stuck connections on 55 nets remain,** including 10 newly stuck nets (three on the safety chain) and the GATE_12V R912.1 leg.
2. **Most of the 73 are in the Nucleo socket and Nucleo I/O sheets** (41). Next come p16, the safety I2C bus (12), then the drive ports, p18 (10), and WS1_FB and WS2_FB in the WSn_LDO pours (3). My view is that most are pad escapes and local crowding rather than a lack of layers. That's a judgment from looking at the examples, not a count on disk.
3. **A six-layer order changes the finish to ENIG or OSP** and needs the stackup named. The 1.2/0.6 and 0.8/0.4 vias need confirming with JLC. The six-layer rule values were never tested.
4. **The known power-copper fixes apply to either board.** That's BRAKE_PWR's trunk necks and TRK_SW's single vias, being fixed on MainBoardRouteSmall. The other measure_paths shortfalls are unconfirmed.

**My read:**
- **Six layers:** still about 55 nets of hand work. It would also need the seven In4 keep-outs moved, the inner-width rule gap closed and the GATE_12V bypass redone.
- **Four layers by hand:** about 131 nets.
- **Either way,** local placement or pour changes around the Nucleo sockets and Nucleo I/O would likely matter as much as the extra layers. The local stub clears that freed four nets would help four layers too.

## Files

All on branch `MainBoardSixLayerTrial`, under `Hardware/V1/`.

- **Board:** `RobotBoardV1.kicad_pcb`.
- **New scripts:** `Scripts/make_six_layer.py`, `ripup_signals.py`, `route_first_six.txt`, `measure_paths.py` (unreviewed), `clear_near.py`, `unrouted_length.py`, `test_six_layer.py`.
- **Changed for six layers:** `route_board.py`, `route_rules.py`, `route_width.py`, `check_routing.py`, `r5_rule.py`.
- **Exports** (prefix `RobotBoardV1-MainBoardSixLayerTrial-2026-12-31-`):
  - final board: `drc.rpt`, `check_routing.txt`, `measure.txt`, `stats.txt`, `stuck.tsv`, `stuck.txt`, `test_route_rules.txt`, `test_six_layer.txt`;
  - run 1: `drc1.rpt`, `check_routing1.txt`, `measure1.txt`, `stats1.txt`, `route1.log`, `test_route_rules1.txt`;
  - the converted 4082091: `check_routing-4082091conv.txt`, `drc-4082091conv.json`, `measure-4082091.txt`.
