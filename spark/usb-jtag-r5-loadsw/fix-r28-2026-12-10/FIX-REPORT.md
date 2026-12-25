# FIX-REPORT — r5l: R28 relocation to clear the J4 (SODIMM socket) bracket

> **Note (2026-12-26): do not order r5l again.** On the real SW4 the common pins are 3 and 6; the r5l wiring assumes 4 and 5, so the board does not start from 12V in RUN. The re-ordering steps below are a record from 2026-12-10 and must not be followed. The corrected version is [r5n](../../usb-jtag-r5n/README.md) (not built yet; background in [r5m](../../usb-jtag-r5m/README.md)).

Date: 2026-12-10. Board: `tab5-fpga-carrier-r5l` (repo `airpocket-soundman/tab5-tang-primer20k-carrier`,
branch `claude/r5-ovp-switch`, `spark/usb-jtag-r5-loadsw/`).
Problem (JLCPCB DFM, order SMT026120761044_Y42): J4 (DDR3 SODIMM socket XDAP-4042044-20401,
LCSC C22471982) physically interferes with R28 (0603, 499 Ω, LCSC C23065, the HDMI_D2P_C → GND
pull-down); both could not be mounted.

## What was changed (and only this)

The `.kicad_pcb` was edited at the S-expression text level — it was **not** loaded/saved by any
KiCad on this machine (the file is KiCad 10 format, `version 20260206`, `generator_version 10.0`;
this VM has no KiCad binaries at all — no `kicad`, `kicad-cli`, or `pcbnew` — so a downgrading
load/save was impossible and also unnecessary). The header/version fields are byte-identical
to the original.

1. **R28 footprint moved**: only the footprint's `(at …)` changed. Nothing else in the footprint
   (pads, graphics, properties, 3D model) was touched, and no other footprint was moved.
2. **Old stub deleted**: the three 0.127 mm F.Cu segments that fed R28 pin 1 from C12 pin 2
   (`(101.2,11)→(101.2,11.6)`, `(101.2,11.6)→(100.5,12.3)`, `(100.5,12.3)→(100.5,13)`) were removed,
   so no dangling stub remains on the TMDS line. The main HDMI_D2P_C trace (C12.2 → U4 → J5.1)
   is untouched — C12 pin 2 is still reached directly by the 0.2 mm main segment.
3. **New stub added**: two 0.127 mm F.Cu segments on HDMI_D2P_C from the new pin 1, in the same
   style as the original stub (straight + 45°):
   `(104.6, 11.025) → (104.6, 13.475845) → (103.865845, 14.21)`, the last point lying exactly on
   the centerline of the existing HDMI_D2P_C diagonal segment
   `(103.240845, 13.585) → (105.490845, 15.835)`.
4. **Pin 2 (GND) needed no new routing**: the layout already contains a prepared, unpopulated
   GND stub + via at the new location — segment `(104.6, 9.4) → (104.6, 8.5)` and a GND via at
   `(104.6, 8.5)` — identical in form to the GND connections of R28's old position and of R29.
   The pull-down resistors sit on a 1.7 mm grid (x = 101.2 / 102.9 / 104.6 / 106.3, with stub+via
   pairs at every slot); R28 now occupies the previously empty 104.6 slot.
   The old GND stub + via at x = 101.2 were deliberately left in place: with R28 gone they are
   just a GND stitching via with a 0.9 mm stub in open pour area (electrically harmless), and
   removing them would have been a change beyond R28's own routing.

The schematic was not modified — no net or component changes are involved, only placement/routing.

## Positions

| | KiCad coordinates (mm) | JLC CPL coordinates (mm) |
|---|---|---|
| R28 old | (101.2, 10.2), rot 90° | Mid (99.2, 68.8), rot 90 |
| R28 new | **(104.6, 10.2), rot 90°** | **Mid (102.6, 68.8), rot 90** |
| Moved | **+3.4 mm in X, 0 in Y** (3.4 mm total) | +3.4 mm in X |

New pad positions (KiCad): pin 1 (HDMI_D2P_C) at (104.6, 11.025); pin 2 (GND) at (104.6, 9.375) —
the same pin geometry as before, pin 1 south / pin 2 north, rotation unchanged.

Stub length on HDMI_D2P_C: old ≈ 2.29 mm (from C12 pin 2) → new ≈ 3.49 mm (to the D2P_C diagonal).
Slightly longer, still short; it joins the D2P_C trace ~1.2 mm before the U4 branch and stays
≥ 0.16 mm clear of the HDMI_D2N_C trace (the pair's own edge gap in this design is 0.13 mm).

## Clearance to J4

- J4's courtyard polygon at the socket's low-Y end reaches x = 103.24 (the end strip,
  y 4.8–8.35). New R28 courtyard: x 103.87–105.33, y 8.72–11.68 → **0.63 mm** clear of the
  courtyard strip in X (≈ 0.73 mm corner-to-corner).
- Empirical bracket evidence from JLCPCB's own DFM: old R28 (courtyard west edge x = 100.47)
  was flagged; R29 (west edge x = 102.17, same Y band) was **not** flagged. New R28's west edge
  (103.87) is **1.70 mm further east than R29's known-good west edge**, i.e. well past the
  bracket tip under either interpretation of the bracket shape.
- R28 ↔ R29 courtyard gap: 0.24 mm — identical to the original R28↔R29 gap in this design.
- No courtyard overlap with any other footprint (checked against all 161 footprints).

## Verification performed (custom S-expression parser, no KiCad available)

1. **File integrity**: modified file re-parses cleanly (balanced S-expressions); `version` and
   `generator_version` unchanged; footprint count 161 = original; via set byte-identical.
2. **Change isolation**: structural diff original vs fixed shows exactly one footprint `at`
   changed (R28), exactly the 3 old stub segments removed and the 2 new stub segments added;
   all other 3182 segments and all other footprints identical.
3. **Connectivity (geometric union-find over F.Cu pads/segments/vias)**:
   - HDMI_D2P_C forms a single connected group containing C12.2, R28.1 (new position), U4.1,
     U4.10 and J5.1 — R28 pin 1 is on the net, as required.
   - R28 pin 2's connection group is {R28.2, stub (104.6, 9.4)→(104.6, 8.5), via (104.6, 8.5)} —
     structurally identical to the original R28.2 group and to R29.2's group (pad → stub → via →
     GND planes on In1/In2/B).
4. **No foreign copper**: no other-net F.Cu pad, segment or via comes within 0.15 mm of the new
   R28 pads or the new stub segments; the only nearby items are the intended GND stub/via and
   the HDMI pair traces. (The +5V pour trace passing at y = 11.523 is on In2.Cu and is crossed
   by the stub on F.Cu only — no interaction.)
5. **BOM**: `jlc-bom.csv` is byte-identical to the repo version (57 rows / 145 parts, R28 still
   499R / C23065). **CPL**: only R28's row changed (99.2 → 102.6; Y and rotation unchanged),
   using the file's own transform (CPL X = KiCad X − 2, CPL Y = 79 − KiCad Y), cross-checked
   against R29 and the IPC-D-356 file. `placement-corrections.json` and `kicad-position.csv`
   were updated for R28 in the same way (copies included; `previous` in the corrections file
   keeps the pre-fix position).

## NOT regenerated — action required before re-ordering

- **`gerbers.zip` is the ORIGINAL pre-fix export** (with a `README-DO-NOT-FABRICATE.txt` inside).
  It does **not** contain the fix and must not be fabricated from. Gerbers could not be
  regenerated here: there is no KiCad on this VM, and the repo procedure
  (`order/gen/export_order.py → make_order_bom.py → make_cpl.py → check_order.py →
  make_order_profile.py`) requires KiCad 10's Python.
- **Zone refill is mandatory**: the GND zone filled polygons stored in the `.kicad_pcb` still
  reflect the old R28 position. Exporting gerbers without a refill would leave the GND pour
  touching the new pin-1 pad (short). The repo's export pipeline (KiCad 10) refills zones;
  confirm the refill happened before uploading.
- `order-profile.json` (file hashes) was not regenerated for the same reason; the repo pipeline
  recreates it.
- KiCad **DRC was not run** (no KiCad). After opening the fixed file in KiCad 10, run DRC and
  the repo's `verify_design.py` / `check_order.py` before ordering. All checks I could run
  without KiCad pass, but they are geometric/structural, not a substitute for DRC.
- Residual risk: the physical XDAP bracket's exact 3D shape was not available; the new position
  is justified by JLCPCB's flag pattern (R29 clear) plus a 1.7 mm margin beyond it, but a final
  look at JLCPCB's DFM preview after re-upload is still recommended.
