# MainBoardMerge5, step 3: the hand routes (2027-01-01)

*Board builder, for the ElectricalTeam lead. Branch MainBoardMerge5 from f2429f9, worktree
`/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5`. One commit per job, checks re-run after each.
Coordinates are KiCad mm (board mm + 50) unless marked "board mm". The replay script is
`Hardware/V1/Scripts/hand/run_merge5_step3.sh`; each job's checks are in
`Exports/RobotBoardV1-MainBoardMerge5-Step3-2027-01-01-<job>-*`, the final suite in `...-Step3-2027-01-01-*`.*

## 1. Summary

| Job | Result | Commit |
|---|---|---|
| H1. NUC_VIN with the J1503.15 stub; MOD_3V3's J1503.7 stub | Done | a3067cd |
| CheckZio nits 1, 3, 4, 6 | Done | 5958f4f |
| H2. HOLD_IN | Done, by hand | 04f59b0 |
| H3. The B.Cu lane for the four BRAKEn_SNS | **Held, no board change** (section 4): needs your call | |
| H4. D2115.2's old dangling GND via | Done | 4b5c10a |
| H5. J1503.8, J1503.12, J1504.4 | Done, all three | 0a86f88 |
| Nit 2 (196 vias) | Done (Zio report marker) | with this report |
| Nit 7 (spacing) | **Left**, not cheap (section 6) | |

H3 is held, not failed: the nets can be joined, but only by a 240–250 mm path with 14–20 vias on a 680k node. I
judged that worse than leaving it open, and I think it needs a placement change (section 4). **[Corrected
2027-01-01, CheckStep3 MUST 1: the placement change I suggested is withdrawn; see section 4.]** H3 changed no copper,
so I went on with H5 ("if the earlier jobs went cleanly"). If you read that condition more strictly, H5 is its own
commit (0a86f88) and can be reverted alone.

## 2. Results against f2429f9

Nothing got worse. Every check ran on the final copper.

| | f2429f9 (Zio) | **Step 3** |
|---|---|---|
| DRC errors (clearance, width, silk, …) | 0 | **0** |
| DRC unconnected | 154 | **144** |
| DRC via_dangling / lib_footprint_mismatch | 9 / 19 | **5 / 19** (note 1) |
| DRC schematic parity | 0 | **0** |
| FANOUT, socket pads open of 61 | 5 | **0** |
| Stuck islands (check_routing `--fanout`) | 149 on 101 | **144 on 96** |
| JOINED | 25 | **21**: NUC_VIN, HOLD_IN, N_SPI3_MISO, N_UARTA_RX off; none new |
| PADLESS | 4 | **0** |
| R3 / R5 / ONE / VIP | 0 | **0** |
| WIDTH (77 floored nets) | 0 | **0** |
| Unrouted, straight line (DRC pairs) | 7,751 mm | **7,385 mm** (−366) |
| Tracks / vias (route_stats) | 19,375 mm / 2,420 | **19,882 mm / 2,435** |
| ERC | 1 (U302/U303) | **1**, the same |
| check_netlist | 0 (1,017 parts, 583 nets) | **0** |
| test_pin_rules | 107 of 107 | **107 of 107** |
| safety_diagram | 0 problems | **0 problems** |
| check_placement | PASS | **PASS** |
| test_route_rules / test_r5 / test_ripold | 41 / 12 / 14 | **41 of 41 / 12 of 12 / 14 of 14** |
| test_fixwidths | 3 of 3; 8e4ecd2's code 2 of 3, exit 1 | **3 of 3; 8e4ecd2's code 2 of 3, exit 1**, the same |
| check_ripold, all with `--fanout` | PASS, all 8 | **PASS, all 8** (run10 and Zio with their self-tests, run11, R1, R1b-b, R2c, R2e, R3) |
| Canary (JLCPCB rules) | PASS | **PASS** |

Per job (from each job's check_routing and DRC):

| After | FANOUT | Islands | JOINED | PADLESS | DRC unconnected | via_dangling | Unrouted |
|---|---|---|---|---|---|---|---|
| f2429f9 | 5 | 149 / 101 | 25 | 4 | 154 | 9 | 7,751 mm |
| H1 | 3 | 148 / 100 | 24 | 3 | 151 | 7 | 7,677 mm |
| H2 | 3 | 147 / 99 | 23 | 3 | 150 | 7 | 7,675 mm |
| H4 | 3 | 147 / 99 | 23 | 3 | 150 | 6 | 7,675 mm |
| H5 | 0 | 144 / 96 | 21 | 0 | 144 | 5 | 7,385 mm |

Note 1: the 5 dangling vias left are all socket anchor vias that were already dangling on f2429f9: N_UARTA_RX
(327.825, 119.575), N_UARTB_RX (327.825, 132.225), N_PWM4, N_CAN_RX and N_ENC1_B. H5 joined the N_UARTA_RX and
N_UARTB_RX pads by other copper, so their anchors are now spare; `prune_dangling.py` on those two nets would take
them out. I didn't, to keep the checked board as it is; it's a one-line follow-up. A pre-existing dangling MOD_3V3 stub (9 items, KiCad (292.4–299.8, 132.6), vias at
(296.98, 132.57) and (299.77, 132.57)) is still there: prune_dangling would take it out, but it predates this step,
so I left it and list it here.
**[Corrected 2027-01-01, step 4 job 1]** Both claims were wrong, found in scratch before anything was applied:
- `prune_dangling.py` on N_UARTA_RX would take the whole 35 mm branch, not just the via: the track from the anchor
  runs through J1504.4's pad, and once the via is gone its end looks dangling. J1504.4 would open. Job 1 took the via
  and trimmed the track to inside the pad instead (`Scripts/hand/merge5_step4_uarta.py`). N_UARTB_RX's via went with
  prune_dangling as planned.
- The MOD_3V3 "stub" isn't dangling. Its via at (299.775, 132.575) touches U1505.14's F.Cu track mid-segment, so it's a
  real layer change: the only joint between 31 of MOD_3V3's 39 pads and the other 8. prune_dangling's via test only
  looks at track ends, so it would split the net. It stays.

**Protected copper.** The copper diff against f2429f9 (`...-Step3-2027-01-01-copperdiff.txt`):
8 nets changed; MOTOR_BUS, MOTOR_BUS_IN and TRK_FUSED didn't.

| Net | Out / in | What |
|---|---|---|
| NUC_VIN (floored) | −1 / +129 | H1: the new 0.55 mm path; the old anchor via taken out |
| MOD_3V3 (floored) | 0 / +1 | H1: the J1503.7 stub |
| 3V3_PERIPH (plane net, floored) | −7 / +4 | H2: the diagonal re-laid, same 0.40 mm width, same joins |
| GND (floored) | −2 / 0 | H4: D2115.2's old via and stub |
| HOLD_IN | 0 / +7 | H2 |
| N_SPI3_MISO, N_UARTA_RX, N_UARTB_RX | 0 / +55, +104, +121 | H5 |

No guarded net's copper changed (R5 and ONE pass; K_BUF was routed round, not moved). The three protected nets
with copper out or moved are the ones the jobs named, each within its floor (WIDTH 0).

## 3. The jobs

**H1, NUC_VIN (a3067cd).** `route_board --only=NUC_VIN,MOD_3V3 --fanout`. NUC_VIN joined only at the 1.4 mm class:
every narrower class ran out of its fine-search budget (also at 6M). A path legal at 1.4 mm is legal narrower, so
`narrow.py` draws it at 0.55 mm (floor 0.40 mm, 0.45 A). About 99 mm, 0.6/0.3 mm vias, along KiCad y 150–162. The
old NUC_VIN anchor via, joined only by a 0.2 mm stub, went (`prune_dangling`, NUC_VIN only). MOD_3V3 gained its
J1503.7 stub.
Two heavy jobs of mine overlapped for a few minutes during H1 (a router try and H1's checks). Nothing broke; I kept
to one at a time after that.

**H2, HOLD_IN (04f59b0).** U1702.4 to R1704.1, 2 mm apart, but U1702.4 sat in a pocket closed by 3V3_PERIPH's plane
via and its 0.40 mm F.Cu diagonal to C1710, MOD_VIN's 0.40 mm F.Cu run and via (204.43, 143.57), and K_BUF. The
router found no path, even with a 25 mm window and `--small`.
- Tried first: take the diagonal out and let the router rejoin 3V3_PERIPH. It split a 376-track 3V3_PERIPH tree
  (U503, U1720, C1727 …) off the plane, and the router rejoined it far away with a 0.2 mm neck. Rejected.
- Tried: moving MOD_VIN's via. It can't go west (PACK_PROT's B.Cu band). With its via and the diagonal taken out in
  scratch, HOLD_IN routed, but MOD_VIN rejoined only in the 25 mm window, and 3V3_PERIPH only at a narrower class
  (s2) than its own (s4). Rejected.
- Done: the diagonal is re-laid at the same 0.40 mm, 0.1 mm off its via's center, parallel to K_BUF (0.15 mm,
  the Default clearance; K_BUF is a GUARDED_2L net but 3V3_PERIPH isn't an aggressor) **[Corrected 2027-01-01,
  CheckStep3 MUST 2 and nit 5: drawn at 0.20 mm, not 0.15 mm; and R5 says nothing about a rail beside K_BUF. See
  below.]** and straight down at x 205.55
  to C1710. That opens a lane: HOLD_IN is drawn at 0.15 mm through the 0.47 mm gap between the two vias and round
  MOD_VIN's via (0.155 mm at the closest). MOD_VIN, K_BUF and R1704 didn't move. The copper diff flags 3V3_PERIPH
  as PROTECTED-MOVED: 7 segments out, 4 in, same width, same joins; WIDTH and DRC pass.
- New tool: `rmseg.py` (takes out named segments; saves nothing if one isn't found).

**[Added 2027-01-01, CheckStep3 MUST 2: what a short here does. R5 is a crosstalk rule (fast-edge aggressors
against the guarded nets); it says nothing about a DC rail beside one, so "3V3_PERIPH isn't an aggressor" is not a
safety argument.]**
- **The drawn gap is 0.20 mm, not 0.15 mm** (0.15 mm is the rule minimum). The checker measured 0.203 mm from the new
  diagonal to K_BUF, over about 1.3 mm. The closest 3V3_PERIPH copper to K_BUF anywhere is still the old C1703.1 pad,
  at 0.185 mm. H2 added about 1.3 mm of close running: 3V3_PERIPH track within 0.3 mm of K_BUF went from 2.2 to 3.6 mm
  board-wide, and within 0.5 mm from 7.2 to 8.1 mm.
- **A 3V3_PERIPH-to-K_BUF short fails dangerous, not safe.** K_BUF is U717's push-pull output; a short to a stiff
  rail holds it high whenever PERIPH is on. That defeats the K1-coil weld check (a pole-B weld is no longer caught),
  the Start-press arming (ARMED_L) and the timer resets (KB_N). It keeps the drive-enable and break inputs "armed",
  and it makes M_KBUF and CHAIN_OK report "chain closed".
  - **Latent, not an immediate hazard:** the contactor coil and precharge are fed from CHAIN_K (K1's contact), so an
    e-stop or chain trip still drops the contactor in hardware (README, the U717-stuck-high row).
  - **[Corrected 2027-01-01, CheckStep4Plan MUST 1: this bullet was wrong and the lead was right. See the
    corrected bullet after it.]** ~~**What firmware catches:** the lead asked me to check that the planned-disarm leg proof expects PE6 (K_BUF) to
    fall. The README doesn't say that. The planned-disarm proof (rule 18, K1_ALLOW) watches the coil sense (U501 P7
    K1_COIL_SENSE, or K1_ON), not PE6, and it latches a fault only when the coil sense doesn't fall. What does watch
    PE6 is the **stuck-high check** (checker S-PT-3, mode B): with K1 off, PE6 must read low, or arming is blocked.
    So a stuck-high K_BUF is caught at the next arm, which is refused, not latched as a fault at disarm. This
    ASSUMES 3V3_PERIPH is on during that check; if PERIPH is off then, the short doesn't show.~~
  - **What firmware catches (corrected 2027-01-01; updated the same day with Firmware's check of its code,
    BoardV1Mdds30 fb32fe3).** Sources: `Jobs/2026-12-RobotBoard/Research/2026-12-31-FirmwareSafetyLoopAnswers.md` (short answer 1, answer 3) and fb32fe3.
    **Today, in code:** DisarmPathCheck latches a fault at every planned disarm if PE6 isn't LOW within 10 ms of
    K1_ALLOW low (or the 250 / 400 / 750 ms heartbeat window on that leg), so a stuck-high K_BUF is caught at the
    next planned disarm. **Agreed, in Firmware's build, not yet in code:** checks 1 and 5 all the time, cutting at
    once on a latch (check 5: PE6 HIGH with P7 HIGH; check 1: PE6 HIGH with P2 LOW, gated on M_PACK ≥ 15 V);
    S-PT-3, the 2026-12-23 break proof (clear B2IF on TIM1 and TIM8 with K_BUF low; both must read set again), which
    also catches K_BUF stuck high before arming; and PA-KBUF, a new pre-arm PE6 level check after PERIPH_OK plus
    50 ms, two fresh reads, latched. Pre-arm checks never see a 3V3_MOTOR short. (My first correction called the
    pre-arm level check "S-PT-3"; that name belongs to the break proof.) **Known gaps:** the hardware effect until
    firmware reacts, a welded pole B plus this short, mode A (nothing reads K_BUF), and pack-voltage shorts.
  - **[Corrected 2027-01-01, CheckStep4V2 MUST 1: the bullet above is stale in four places; this one replaces it.]**
    - **Status:** checks 1 and 5 and PA-KBUF are built on Firmware's KBufStuckChecks branch, in review, not merged.
      In code today (fb32fe3): only DisarmPathCheck.
    - **PA-KBUF** runs only when the board isn't armed, the arm sequencer is Idle, there has been no raw PD0 high
      and no REMOTE_START in the last 200 ms, and PERIPH_OK is confirmed plus 50 ms. PE6 HIGH on two fresh reads
      refuses the arm and latches.
    - **Clearing:** PA-KBUF and checks 1 and 5 clear only by a Start, only while PE6 reads LOW. Checks 1 and 5 cut
      at once, each on two fresh reads in a row.
    - **S-PT-3** applies in on-board PWM mode only and refuses the arm; it doesn't latch. It's "n/a" only on a clean
      MDDS30 read; until it's built, on-board PWM mode won't arm. In MDDS30 mode PA-KBUF is the only pre-arm catch:
      a gap. BringUpChecks 13 now scopes K_BUF through 20 Starts and disarms.
  - **[Corrected 2027-01-01, later the same day: Firmware merged the checks.]** Checks 1 and 5 and PA-KBUF are in
    code since BoardV1Mdds30 bdf36b7 (Reviewer approved bf74fac, MergeCheck PASS), not "on KBufStuckChecks, in
    review". Checks 1 and 5: an immediate cut, latched; a Start clears them only while PE6 reads LOW. PA-KBUF as
    above, and while Idle no arm (local or remote) and no heartbeat start until two clean PA-KBUF reads. S-PT-3:
    "n/a" only on a clean MDDS30 read; on-board PWM mode refuses every arm until the TIM1/TIM8 proof lands. Accepted
    residual race: a remote re-arm in the same 10 ms tick as PE6 rising can leave REMOTE_START high for one tick
    before checks 1 and 5 cut. The K1-drop cost is corrected in the README: with CON_EN low, a re-arm loses only
    CON_DLY's minimum time (BUS_RDY still gates it); once CON_EN has latched, it doesn't release at disarm, and the
    next arm closes the contactor without CON_DLY or BUS_RDY.
  - **[Corrected 2027-01-01, CheckJob0b MUST B2: the bullet above is still too kind.]** "With CON_EN low ... BUS_RDY
    still gates it" is wrong: U720 is powered from K_BUF (R771), so with K_BUF stuck it stays powered on a dead
    CHAIN_K and R776 latches BUS_RDY high; in practice CON_EN sets while disarmed and the next arm closes the
    contactor with no CON_DLY and no BUS_RDY. Precharge is dead too (PW_RC never resets, so PRE_WIN stays low), so
    the close is unprecharged (~0.6–1.3 kA for ~1 ms, EST, the checker's), and SW_24V loses its delay (PRE_DONE isn't
    cleared; SW_RC isn't dumped). K_BUF doesn't feed only inputs: it powers U706 and U720 through R763 and R771.
    Mode B: firmware catches it at the first disarm or at idle and holds K1_ALLOW low. **Mode A: nothing catches it;
    the first re-arm after a disarm is a full inrush.** A short at the K_BUF–CON_G spot (0.214 mm at (147.80,
    181.61)) is a second way to the same close. The fix is option (c), a series FET in Q723's source gated by
    K1_ON (job 0d); the README carries the full text. **[Updated 2027-01-01, job 0d: the fix is in.** Q730 and
    R782 in the schematic at 2406cc7 and on the board at ead68d7, with U722.6 on K1_ON as well. The K_BUF–CON_G
    spot is copper, not this latch: it stays on the rail-gap fix list.]
- **HOLD_IN is 0.155 mm from a MOD_VIN via** (pack voltage, 16–29.4 V, Default class) **and 0.163 mm from a
  3V3_PERIPH via.** A short to either forces HOLD_IN high. That sticks DRV_HELD high, so the bus bleed stays off
  (Q728) and the DRV_HELD input to EN_A stays true. A short to MOD_VIN would also kill U1702 and probably U1703 (a
  TLV7031; inputs rated to 7 V). The README's commissioning test for "DRV_HELD stuck high" (open item 49) runs on
  the first board only.
- **Caught by:** a bare-board copper short between these nets would be caught by the fab's electrical test (ASSUMED:
  flying-probe on a multilayer JLCPCB order; not confirmed for this order). Every via is tented both sides. What's
  left is a field short (moisture or contamination on an outdoor robot), a risk already there on f2429f9 at 0.185 mm.
  Step 4 plans a rule keeping rails 0.3 mm from the safety nets.

**H4, D2115.2's GND via (4b5c10a).** The via at (303.825, 99.975) and its 0.40 mm F.Cu stub went. After a refill,
the step-2 via at (304.845, 100.495) lies inside In1's GND fill and D2115.2 reaches it by its own track; the old
spot was outside the fill (checked with the zone filler, not saved).

**H5, the three socket pads (0a86f88).** J1503.8 (N_SPI3_MISO), J1503.12 (N_UARTB_RX) and J1504.4 (N_UARTA_RX),
with their far islands: 6 joins, 13 vias, about 115, 155 and 134 mm of new copper. route_board's A* had run out on
them. `route_dial.py` (new) runs route_board on named nets with only the search swapped: an exact shortest-path
search (Dial's bucket Dijkstra) over the router's own free and via maps and step costs, with no budget. Clearance,
R2, R3, R5, pours, holes, smoothing, widths and the commit are route_board's. Only those three nets changed.
N_SPI3_MISO is the longest-looking of the three for an SPI line (about 115 mm, 9 vias); fine for a slow SPI3, worth
a look if SPI3 runs fast.

## 4. H3, BRAKEn_SNS: held

What I found:
- route_board fails all four at every window, `--small` or not, and at 12M budget for BRAKE1_SNS.
- A flood fill of the router's own maps does reach the far pads, so a legal path exists. With `route_dial.py`,
  BRAKE1_SNS joins: 238 mm with 20 vias at the router's analog costs (B.Cu at 4x), or 251 mm with 14 vias with B.Cu
  at the normal 1.3x (`--lcost=1.0,1.3 --via=8`). Both wander across the board's center (board mm x 105–135, y 64–124)
  because the straight corridor is full. The direct distance is about 150 mm.
- The four nets are the 680k / 100k divider midpoints: R916 (100k, at the brake, board mm (15.8, 7.8)) from
  BRAKE1_LO, with R917 (680k pull-up to 3V3_PERIPH), C904 (1 nF) and D912 at U1601. So the long run is on the
  high-impedance node, about 1,000 mm and 56+ vias for all four. That's the worst side to make long.

**[Corrected 2027-01-01, CheckStep3 MUST 1: this suggestion is withdrawn.** BRAKEn_LO is not "swinging to
BRAKE_PWR": it's a low-impedance Power-class node that flies to about 55 V at brake turn-off (ES2D plus SMAZ24 to
BRAKE_PWR). Moving the 100k resistors would put that on a 150–250 mm wire through logic, with nothing limiting a
short. **The lead's decision:** keep the chain as drawn. The 100k stays at the brake, and the 680k, cap and clamp stay
at U1601. Step 4 gives the four BRAKEn_SNS nets a planned lane: about 180 mm or less, 4 vias or fewer each, R3 kept.
They are not to be routed the 251 mm way now.**]**

~~**My suggestion:** move R916, R918, R920 and R922 from the brake end to beside their filters at U1601 (C904–C907,
D912–D915). Then each BRAKEn_SNS node is a few mm long, and the long run is BRAKEn_LO, the brake's low side (ASSUMED
lower impedance, and swinging to BRAKE_PWR, so it would need 24 V spacing). The 100k would then sit at the clamp
end, which also limits what the long wire can inject. That is a placement change, so it waits for your go; it fits
the placement-spread plan of step 4. If you'd rather have the long high-Z routes now, the replay line is ready:
`route_dial.py <board> BRAKE1_SNS,BRAKE2_SNS,BRAKE3_SNS,BRAKE4_SNS --lcost=1.0,1.3 --via=8 --small --fanout`.~~

## 5. The checker's nits

1. README back-powering item 3: U1503 is gone; the 1G125 list is U304, U305, U1103, U1104, U1902, U2106 and U2109
   (marker [Corrected 2027-01-01, step 3]).
2. Zio report: "added 196 vias" marked [Corrected]: that's the router's counter; the board gained 77 (76 from the
   run, 1 from the GND fix).
3. D801's 4 µA is labeled a typical-curve estimate where it's used as the 85 °C worst case (`design_calcs.py`
   comment and tags, README marker). The numbers are unchanged.
4. The 1b/1c report's "Charger absent" row has a [Corrected] marker: 0.50 V.
5. Accepted by you (the GND hand via); H4 took out the old one.
6. check_routing's FANOUT comment no longer says a rule checks plane reach. `route_board.py --anchors --fanout` now
   stops with an error.
7. Left; see section 6.

## 6. Nit 7, spacing: left

- **PERIPH_OK beside K_BUF.** K_BUF is one straight F.Cu segment (298.625, 135.625)–(294.825, 124.225). PERIPH_OK
  comes up from its via at (297.025, 129.225), which is itself only 0.18 mm from K_BUF, and RBL_B runs on its other
  side. A PERIPH_OK path offset to 0.5 mm hits RBL_B (gap 0) and the GND track at the pad end (0.09 mm). Opening it
  means moving PERIPH_OK's via and re-laying RBL_B too, and RBL_B is already against U-pad rows. Not cheap.
- **PR_ATL beside H7_NRST.** PR_ATL hops to F.Cu between two vias to cross a wide B.Cu track. The upper via
  (223.925, 135.575) sits in a 0.58 mm space between H7_NRST (F.Cu) and that B.Cu track, so 0.20 mm is about the most
  it gets there. More room means moving PR_ATL's crossing elsewhere, through other B.Cu copper. Not cheap.
Both are slow level signals, as the checker says. Neither is an aggressor, so R5 doesn't apply.

## 7. Replay

`sh Scripts/hand/run_merge5_step3.sh <scratch>` rebuilds this board from f2429f9 in scratch, job by job (a last job
as the second argument copies that stage into the worktree). Checked: a full replay from f2429f9 in scratch matches the committed board item for item (`moved.py`: 0 nets with changed copper).

## 8. Still open

- ~~H3 (section 4): your call on moving the four 100k resistors, or routing the long high-Z paths as they are.~~
  **[Corrected 2027-01-01, CheckStep3 MUST 1: decided. The chain stays as drawn; step 4 plans the BRAKEn_SNS lane.]**
- Nit 7: left, as above.
- 144 stuck islands on 96 nets, as before minus the ones above.
- Nothing merged elsewhere.
