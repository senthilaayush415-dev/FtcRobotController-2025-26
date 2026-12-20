# Firefly turret: handoff prompt for a new Claude chat

Paste everything below this line into a new chat.

---

You are continuing engineering work on **Project Firefly**, a turret shooter for FTC team 25756 Nano Ninjas. A previous chat got the design to version v0.5. Everything is in a GitHub repo. Start by cloning it and reading the files listed under "Read first". Then continue from "Next work".

## How I want you to work
- Be efficient with tokens without losing accuracy. Answer directly, with no long intros or offers of more help.
- Make reasonable assumptions on minor points. Ask only when the answer changes the result.
- Reuse what the repo already establishes instead of redoing research.
- Say what you haven't verified. Label claims **Confirmed / Tested / Documented / Assumed / Unavailable / Awaiting physical validation**.
- Don't stop after a proposal and don't ask for approval between components. Batch any measurement requests into one list.
- Keep me updated with short progress messages. Commit and push to the repo at milestones, so nothing is lost if usage runs out.

## Hard rules (from my original specs; keep them)
- Never assume you can directly access or control my computer.
- Respect original teams' licensing and attribution.
- Do not invent measurements, mounting-hole patterns or SKU numbers.
- Never fabricate a manufacturer SKU, or claim an approximate model is the original component.
- Use manufacturer STEP files by SKU where they exist, with no placeholders in the manufacturing assembly. If CAD is unavailable, document the missing source and ask before reconstructing it.
- Do not claim files were generated without execution evidence.
- Do not claim the mechanism is physically verified, manufacturing-ready or reliable until our team has built and tested it.
- Never claim an integration works unless you've used it successfully.
- Do not finalize robot mounting with invented dimensions. Do not require cutting our existing robot.
- No purchases, publishing private files, or granting external access without my explicit OK.
- Make a recoverable checkpoint (a git commit) before modifying authoritative CAD.
- Use the mechanism only for FTC game-piece handling and scoring.
- Onshape: every API call uses my allocation (2,500 per cycle). Tell me when you use it, and keep calls few.

## Design requirements
**Game pieces:** POLLEN ≈ 71.1 mm and NECTAR ≈ 91.4 mm. Both must work.

**Mechanism:**
- Frontspin shooting is mandatory.
- Exactly one shooter motor and one turret motor. No dedicated transfer motor.
- Commercial wheel architecture: goBILDA Gecko wheels.
- Modular and removable mounting. FTC-legal under current rules.
- Two bearing modes: the goBILDA 3208-0004-0001 turret (2.75:1, 105 mm ID), or a printed roller bearing.

**Printing:** mostly FDM on a Bambu Lab P2S (256 × 256 × 256 mm, 0.4 mm hardened nozzle).

**Robot estimates, in inches; ALL need measuring:** width 17.25, length 16.285, height 14, mount area 7.28 × 8, platform height 13, transfer exit 8, transfer opening 8.5.

**Robot hardware count:** the robot already has 8 motors and 1 servo.

## Repo and tools
- **Repo:** https://github.com/senthilaayush415-dev/FtcRobotController-2025-26, branch `main`. The repo name is a leftover; it now holds Firefly. Last commit: "v0.5: final runs (goBILDA 98/1/1, roller 110/1/1)…"
- **Structure:**
  - `SOURCE/BUILD123D/firefly5.py`: the authoritative parametric CAD, about 1,400 lines.
  - `SOURCE/BUILD123D/Firefly_v0_5.ipynb`: the Colab version.
  - `SOURCE/FEATURESCRIPT/`: Onshape FeatureScript for the side plate and mount rail, plus their generators.
  - `SOURCE/FTC_JAVA/`: `gen_java.py`, which generates FireflyConstants, FireflyTurret and FireflyTestOp from `run_info.json`.
  - `SOURCE/TOOLS/`
  - `MANUFACTURERS/`: `sku_db.csv` (30 items, 26 with a measured manufacturer STEP), `fetch_sku.py`, `key_specs.md`.
  - `ENGINEERING/`: report, FMEA, measurements, FEA, VERIFICATION, revision history.
  - `MANUFACTURING/`: print profiles, assembly guide.
  - `BOM/`
  - `RENDERS/`: `render5.py`, plus `v0.5/` with 15 views and an interactive HTML.
  - `RESEARCH/RESOURCE_MATRIX.md`
- **Running the CAD:** build123d 0.14 / OCCT, Python 3.13.
  - Command: `python firefly5.py`. Run it in a folder that has `vendor_cad/`; goBILDA STEP files download from `gobilda.com/content/step_files/<SKU>.zip`, REV ones from `revrobotics.com/content/cad/<SKU>.STEP`.
  - Set the mode with `BEARING_MODE = "gobilda"` or `"printed_roller"` near the top. A run takes about 25 min per mode on 2 cores and 7 GB, and prints PASS/FAIL/OPEN checks.
  - Outputs: `firefly_out/` (`CAD/parts` STEP, `PRINT` STL, `ENGINEERING` CSVs, `run_info.json`) and a zip.
  - Run heavy jobs (full runs, FEA, renders) one at a time; running several at once ran out of memory.
- **FEA:** CalculiX 2.21 + gmsh. `ENGINEERING/FEA/fea.py` uses orthotropic PETG-CF.
  - Scripts: `run_fea_v05.py` (rails and rotating plate, v0.4 vs v0.5) and `run_frame_v05.py` (braced frame, not yet run successfully).
- **Renders:** `xvfb-run -a python RENDERS/render5.py --src <firefly5.py copy> --out <dir> [--views …] [--cache dir]`. Needs pyvista, shapely, mapbox_earcut.
- **Onshape:**
  - My Firefly document: did `4022c5b845b7728e8ee738ab`, workspace `c6a559928098d5ea6fbd31a0`, Part Studio `de47b78e974488171f57cbd0`.
  - Feature Studios: "Firefly Features" (`eac038ff57f72c9aabfc3690`, the side plate) and "Firefly Mount Rail" (`d6cb38ed6be9dcbafe94c2fc`; left/right option with the REV switch pocket, tested within 0.5 % of build123d).
  - The previous chat only had a FeatureScript MCP, which can't do assemblies or mates. If you have an Onshape connector with assembly, mate and interference tools, check that it works before relying on it.
- **Not available last time:** SimScale, Bambu Studio automation. The `gh` CLI token was invalid, so pushing used the session's GitHub access.

## Key geometry (turret frame; z = 0 at the race underside; mm)
| Group | Values |
|---|---|
| Heights and frame | T0 = 303.2, ZR0 = 30 (rotating plate bottom), ZR1 = 38 (top), RING_TOP = 20, FLOOR = −100, PLATFORM_Z = 330.2 |
| Bore, tube, transfer | BORE = 105, TUBE_ID = 97, TUBE_WALL = 3, XFER_W = 215.9 |
| Mount area and rails | MOUNT_L = 203.2, MOUNT_W = 184.9, SLOT_HALF = 75.2 |
| Shooter head | Y0 = 53, Y1 = 61, wheel centre WC = (−73.48, 79.75), PINION_X = 96 |
| Turret travel | software limit ±159°, hard stops ±164.4° |

**Hole patterns:**
- RING_H (±64, ±16) and (±16, ±64)
- RACE_H (±68, ±24) and (±24, ±68), confirmed from the 3208 STEP
- FOOT_H (±36, ±68)
- XFER_H (±24, ±66)
- MOUNT_H (±62, ±84)
- ROBOT_HOLES (−64.6, ±82.5) and (118.6, ±82.5): **ASSUMED, must be measured**

**3208 STEP (Documented):** axis Z, z = 0 at the outer-race underside, top at z = 20, outer race square ±72, pinion at (96, 0).

## Sensors (Documented from the REV STEP files and drawings)
- **Home switch:** REV-31-1462 magnetic limit switch.
  - Body 41.5 × 15 × 17 mm, 2 × M3 holes 32 mm apart. Trigger 10 mm from the top face, 5 mm from the side. Magnet Ø6 × 5.
  - Modelled in a pocket in the right mount rail, ears against a 2.25 mm outer wall with countersunk M3 screws.
  - The magnet is in the rotating-plate stop tab at r = 81.7. Home = turret 0°; the modelled gap is 3.5 mm.
- **Piece sensor:** REV-31-1557 Color Sensor V3.
  - 41.5 × 16.8 × 15 mm, M3 holes 32 mm apart, window on the mounting face, 1–10 cm proximity.
  - On a pad of the transfer tube at z = FLOOR + 22: +X in goBILDA mode, +Y in roller mode (the turret motor occupies +X).

## Verified vendor data (`MANUFACTURERS/key_specs.md`)
| Part | SKU | Data |
|---|---|---|
| Turret motor | 5203-2402-0019 | 312 rpm, 24.3 kg·cm stall, 537.7 PPR at the output → 4.107 ticks/° at the turret |
| Flywheel motor | 5203-2402-0001 | 6000 rpm, 28 PPR, $54.99 at goBILDA (the v0.4 BOM had a $85.98 reseller price) |
| Lift servo | 2000-0025-0002 | 21.6 kg·cm, PWM 500–2500 µs, 300° |
| Gate servo | 2000-0025-0003 | page not fetched; PWM range ASSUMED to match the 25-2 |
| Turret | 3208-0004-0001 | $169.99, was sold out |

## Materials (Bambu technical data sheets)
| Material | E X-Y / Z (MPa) | Tensile X-Y / Z (MPa) | Notes |
|---|---|---|---|
| PETG-CF | 2460 / 1340 | 59 / 38 | |
| PAHT-CF | 3860 / 2180 | 88–92 / 47–64 | dry 80 °C for 12 h |
| PETG HF | 1810 / 1540 | 34 / 23 | |

Per-part profiles are in `MANUFACTURING/PRINT_PROFILES/print_profiles_gobilda.csv`. The temperatures there and the mass factor are ASSUMED starting points.

## v0.5 status (Tested in software only)
| Mode | PASS | FAIL | OPEN |
|---|---|---|---|
| goBILDA | 98 | 1: lift servo torque, 25.0 kg·cm peak (guideline 7.1 = 1/3 of stall; 0.9× stall) | 1: double-feed spacing |
| Printed roller | 110 | 1: lift torque, 20.0 kg·cm (1.1× stall) | 1: double-feed spacing |

**FEA, v0.4 → v0.5:**
- Left rail stop hit: SF 8.3 → 3.4 in-plane; deflection 0.069 → 0.118 mm. Lighter but less stiff; still above the SF 2 target.
- Rotating plate, head impact: SF 23 → 21.
- Braced shooter frame: never solved (gmsh tiny-curve error, then out of memory).

**Java:** generated and compiled with javac against FTC SDK 12.0 jars from Maven Central. Never built with Gradle or run on a hub.
- Homing: switch, then stall fallback, with timeouts and a current limit.
- Soft limits ±159°. HOME_SWITCH_DEG = 0.
- Colour-sensor interlock; PIECE_PRESENT_MM needs VERIFY.

## Critical audit finding (read this before touching the ramp)
- **The lip never existed.** In v0.3 and v0.4 the floating ramp's "lead lip" was entirely below the plate-top clip (z = ZR1 + 1.5), so the printed ramp never had it.
- **The old check was wrong.** The v0.4 torque check (11.4 kg·cm) used that missing lip's face normals.
- **Torque method now.** v0.5 computes ramp retraction per mm of lift from the feed simulation of the real, clipped outline (4 mm window, worst case).
- **Cause of the peak.** A NECTAR still held in the 105 mm bore pushes on the ramp's flat underside at about 1.75 mm of retraction per mm of lift. With the 6 N spring that gives 10.5 N of cam force and the 25 kg·cm peak at servo 28.6°.
- **Rejected fix.** A lip hanging into the bore collided with the lift and raised the peak to 54.7 kg·cm, so it was removed. `LEAD_RUN = 0` (v0.4 shape).

## OPEN decision I still need to make (FMEA F2): lift vs ramp spring
- **Conflict:** the spring must hold a POLLEN against the wheel squeeze but give way to a rising NECTAR.
- **A. Soft, low-preload spring:** about 1.3 N or less passes the guideline, if the squeeze reaction is lower (needs M13).
- **B. Reshape the ramp's lower nose:** round it or raise it and move it toward the wheel, so a NECTAR touches only after leaving the bore. This needs a new feed-model study.

Both need measurements M12 (push force through the pinch) and M13 (wheel stiffness). Ask me which way to go if I haven't said.

## Next work, in priority order
1. **Ramp/lift conflict:** prototype option B in CAD, run the feed and torque checks in both modes, and report the numbers. Don't pick the final spring without M12/M13.
2. **Gate redesign:** the housing, guides, wear strips, crank, link and slab are still simple prisms. Keep the pin axes along Y and the kinematics, then re-run the 13-position gate sweep. A previous partial attempt in `/home/claude/work/gate` was never reviewed or finished; ignore it.
3. **Double-feed spacing (OPEN, F27):** a fixed escapement can't handle both sizes in random order. A compliant gate link needs about 2 mm more width. Use M19.
4. **Braced-frame FEA:** `run_frame_v05.py`. Try a coarser mesh, or mesh the parts as separate volumes with conformal interfaces. Otherwise document the limitation.
5. **Dimensioned 2D drawings:** PDF per printed part plus a combined PDF. Only dimension what comes from geometry.
6. **BOM reconciliation:** `BOM/BOM_v0.5.csv` plus a mismatch report, from the run's `BOM_hardware_from_registry.csv` and `sku_db.csv`. Mark unknown prices; don't invent them.
7. Then re-run both modes, regenerate the Java, re-render, update the report, FMEA and revision history, commit and push, and send me the package.

## Measurements still needed from the team (`ENGINEERING/REQUIRED_MEASUREMENTS.md`, M1–M19)
- **Robot mount:** platform and mount area, robot hole pattern and screw length (M1–M4, M11).
- **Shooting:** pinch push force (M12), wheel stiffness (M13).
- **Sensors:** REV switch trigger on the bench (M16–M18).
- **Piece order:** do POLLEN and NECTAR arrive in random order and touching? (M19)
