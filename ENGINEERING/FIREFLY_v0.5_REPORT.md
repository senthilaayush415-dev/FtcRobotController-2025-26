# Firefly v0.5: engineering report (2026-12-17)

Labels used below: **Tested** means a software check was run. **Documented** means it comes from a vendor page or STEP file. **Assumed**. **Awaiting physical validation** means nothing has been built yet. None of the results below are physical tests.

## Verification summary (Tested, `ENGINEERING/VERIFICATION/`)
| Mode | PASS | FAIL | OPEN |
|---|---|---|---|
| goBILDA 3208 turret | 98 | 1: lift servo torque, 25.0 kg·cm peak vs 7.1 guideline (0.9× stall) | 1: double-feed spacing |
| Printed roller | 110 | 1: lift servo torque, 20.0 kg·cm peak (1.1× stall) | 1: double-feed spacing |

## v0.4 audit finding: the ramp lead lip never existed
- **What was wrong.** In v0.3 and v0.4 the ramp's lead lip lay entirely below the plate-top clip at z = ZR1 + 1.5, so it was cut off. The printed ramp has no lip.
- **Why it mattered.** The v0.4 torque check (11.4 kg·cm FAIL) worked out the cam ratio from that lip's face normals, so it was checking geometry the part doesn't have. My first v0.5 "fix", sloping the lip back 18 mm, also changed only the calculation.
- **Method now.** The torque check uses ramp retraction per mm of lift from the feed simulation of the real, clipped outline, with a 4 mm moving window and the worst case over all start positions and turret angles.
- **Result.** Peak 25.0 kg·cm at servo 28.6°. The platform top is then at −49 mm, so a NECTAR's top meets the flat underside of the ramp while the NECTAR is still held in the 105 mm bore. The ramp has to retract 1.75 mm per mm of lift, which with a 6 N spring gives 10.5 N of cam force.
- **Rejected alternative.** I tried a lip hanging into the bore. It hit the lift at turret angles −159° to −114°, raised the peak to 54.7 kg·cm and broke POLLEN entry at 4 angles, so I removed it.

## Open design decision: lift vs ramp spring (FMEA F2)
The floating ramp needs one spring force that does two things that pull against each other:
1. Hold a POLLEN against the wheel squeeze, which needs high preload.
2. Let a rising NECTAR push the ramp back, which needs low force.

Options (each needs M12 + M13 measured):
- **A. Soft, low-preload spring.** Spring force below about 1.3 N at the start of retraction brings the peak under 7.1 kg·cm. It only works if the squeeze reaction on a POLLEN is lower than the preload, and that is unknown (M13).
- **B. Reshape the ramp's lower nose.** Round it or move it up and toward the wheel, so a NECTAR first touches it after leaving the bore, where the piece can move sideways instead of forcing the ramp back. This needs a new feed-model study.
- **C. Accept a high lift-servo load.** Peak is 0.9× stall in goBILDA mode, so this is not acceptable.

## Changes from v0.4 by component
- **Base plate:** contoured outline with mount and funnel lobes; Delaunay pocketing; inside the mount area. Roller-mode base is trimmed to the mount area.
- **Spacer ring:** clamp pads with scalloped cut-outs between them; chamfered.
- **Rotating plate:** kidney pockets, register lip, home-magnet pocket (Ø6.2 × 5) and cable-tie anchors at 165° / 195°.
- **Mount rails:** closed box section with bulkheads and a gusseted stop.
  - The right rail has the REV-31-1462 pocket.
  - FEA (Tested): left rail v0.5 SF 3.4 in-plane / 6.4 interlayer, deflection 0.118 mm. v0.4 was SF 8.3, 0.069 mm. The v0.5 rail is lighter but less stiff (FMEA F25).
- **Transfer housing:** revolved tube with filleted flanges and 4 gussets. The REV Color Sensor V3 pad and window are on +X (goBILDA mode) or +Y (roller mode, because the turret motor is at +X).
- **Funnel:** lofted guide with coves and an entry flare. Lift cradle and frame: rounded deck, round posts.
- **Guard and belt cover:** stiffened channel guard; the belt cover is an enclosure that follows the actual belt path.
- **Not redesigned in v0.5:** braces, gate crank, link, slab and servo bracket are still simple prisms (gate redesign not finished). Side plates are as in v0.4 (FEA-tuned).
- **Rotating plate FEA (Tested):** 1.5 kg head (assumed) at 10 g sideways + 3 g down. SF 21 (v0.5) vs 23 (v0.4).
- **Braced shooter-frame FEA:** not completed. The v0.4 attempt ran out of memory in this workspace; the script is at `ENGINEERING/FEA/run_frame_v05.py`.

## Sensors (Documented from the REV STEP files and drawings, `MANUFACTURERS/key_specs.md`)
- **REV-31-1462 limit switch:**
  - Body 41.5 × 15 × 17 mm, 2 × M3 holes 32 mm apart.
  - Trigger 10 mm from the top face (REV page). The modelled gap from switch top to magnet is 3.5 mm.
  - Home = turret 0°. If the switch fails, the Java falls back to stall homing.
  - Mounting: countersunk M3 screws through a 2.25 mm outer wall, nuts in the switch-ear recess. **Assumed fit: test-print it.**
- **REV-31-1557 Color Sensor V3:** 41.5 × 16.8 × 15 mm, M3 holes 32 mm apart, window on the mounting face. 1–10 cm proximity.
- Both REV STEP models are placed in the full-detail assembly.

## Other deliverables in this version
- Print profiles: `MANUFACTURING/PRINT_PROFILES/`
- Assembly guide: `MANUFACTURING/ASSEMBLY_GUIDES/ASSEMBLY_v0.5.md`
- FMEA: 26 rows (`ENGINEERING/FMEA.csv`)
- Measurements: `ENGINEERING/REQUIRED_MEASUREMENTS.md` (M1–M19)
- Part metrics: `ENGINEERING/part_metrics_v04_vs_v05.csv`
- Notebook: `SOURCE/BUILD123D/Firefly_v0_5.ipynb`
- Onshape: native `Firefly Mount Rail` feature (left/right, switch pocket; within 0.5–0.6 % of build123d) and `Firefly Side Plate`
- Java: generated for v0.5, compiles against FTC SDK 12.0 (javac)
- Resource matrix: `RESEARCH/RESOURCE_MATRIX.md`
- SKU database: `MANUFACTURERS/sku_db.csv`, 26 of 30 items with a measured manufacturer STEP

## Not done in v0.5
- Gate redesign
- Braced-frame FEA
- Dimensioned 2D drawings
- BOM reconciliation file (the price corrections are in `MANUFACTURERS/key_specs.md`: 6000 rpm motor $54.99 at goBILDA, not $85.98)
- Hold-back for random piece spacing (F27)
