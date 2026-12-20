# Prompt: Firefly POLLEN-only frontspin turret shooter

Paste everything below this line into a new chat.

---

You are designing a **turret shooter that shoots only POLLEN** for FTC team 25756 Nano Ninjas (FTC BIOBUZZ season). It is a new, simplified version of our earlier "Project Firefly". Firefly tried to shoot both POLLEN and NECTAR, and supporting both sizes caused its main unsolved problems. **Drop NECTAR completely.** Design every part around one piece size.

## 1. Gather everything first, before designing
1. **Past chats.** Search them for "Firefly", "turret", "POLLEN", "frontspin", "BIOBUZZ", "Nano Ninjas" and "reference". Collect every reference design, link, file, measurement and requirement I gave earlier, including the original v0.1–v0.5 spec documents. Use those requirements unless this prompt changes them.
2. **GitHub repo.** Clone https://github.com/senthilaayush415-dev/FtcRobotController-2025-26 (branch `main`). It holds the full Firefly v0.5 project:
   - `SOURCE/BUILD123D/firefly5.py`: the parametric CAD, with checks, feed simulation and exports.
   - `MANUFACTURERS/sku_db.csv` and `key_specs.md`: verified vendor data and STEP sources.
   - `ENGINEERING/`: reports, FMEA, FEA, verification, `SOURCES.md` with the reference list, and `REQUIRED_MEASUREMENTS.md`.
   - `MANUFACTURING/`: print profiles and assembly guide.
   - `SOURCE/FTC_JAVA/`: Java generator.
   - `SOURCE/FEATURESCRIPT/`: Onshape FeatureScript.
   - `RENDERS/render5.py`
   - `FIREFLY_HANDOFF_PROMPT.md`: the full v0.5 status.

   Reuse its tools, verified data and lessons. Don't redo research that's already there.
3. **My connected apps.** Check which are available: Onshape, GitHub, Google Drive, my computer through the desktop app. Use any that fit. Every Onshape API call uses my allocation (2,500 per cycle), so tell me when you use it.
4. **Game rules.** Look up the current BIOBUZZ competition manual. Confirm the POLLEN size and tolerance and every rule that limits a shooter (size, launching, motors, servos, legal parts). Earlier work used POLLEN ≈ 71.1 mm. Use the manual's value and cite it.

## 2. The reference designs: match them as exactly as possible
Base every part on the reference designs I gave you, and match their geometry as closely as the sources allow. Known references from earlier work, in `ENGINEERING/SOURCES.md`; add any you find in past chats:
- **LILRINO71 BIOBUZZ review:** https://lilrino71.github.io/biobuzz-robot-2026/
- **FTC 17134 GHOSTTT build thread:** https://www.chiefdelphi.com/t/ftc-17134-ghosttt-build-thread-open-alliance-2026-27/523966
- **FTC 14343 Escape Velocity build thread:** https://www.chiefdelphi.com/t/ftc-14343-escape-velocity-biobuzz-build-thread/524080
- **Sz77 bearing-stack turret** (MIT licence; credit Stefan, FRC 5654, FTC 12201): https://github.com/Sz77/ftc-Bearing-Stack-Turret
- **Offset Robotics BIOBUZZ concept:** https://offsetrobotics.com/biobuzz-robot-cad
- **Earlier v0.1 research list:** Crossbotics, Salvadrn, Seattle Solvers, CADBase and others. Find their links in past chats.
- **Commercial parts:** goBILDA and REV official CAD, matched by SKU.

How to match them:
- **Find their published CAD and use it where the licence allows.** For example, Sz77 is MIT: import the original files and keep the attribution. Record each source's licence.
- **Copy proportions where only photos or descriptions exist.** Copy wheel size, compression, hood/ramp geometry and turret layout from what's published. Write down each value you take and where it came from.
- **Ask before copying unlicensed geometry.** If a design's CAD has no licence or forbids reuse, don't copy its geometry. Tell me, and ask before reconstructing it.
- **Use manufacturer STEP files for purchased parts.** Use the exact goBILDA/REV STEP for every bought part, found by SKU and checked against the official product page. Never use a lookalike, an invented SKU or an invented dimension.
- **Make a comparison table:** each part of our design next to the reference it follows, with the values that match and the values that differ and why.

## 3. Requirements
- **What it shoots:** POLLEN only. Frontspin is mandatory.
- **Motors:** one flywheel/shooter motor and one turret motor. No dedicated transfer motor. The robot already has 8 motors and 1 servo, so check that the totals stay within the FTC legal limits.
- **Wheels:** commercial goBILDA Gecko wheels (or the wheel the references use, if it's commercial and legal).
- **Turret:** goBILDA 3208-0004-0001 gear-driven turret (2.75:1, 105 mm ID) by default. Our v0.5 also had a printed roller-bearing option.
- **Mounting:** modular and removable. No cutting the existing robot.
- **Printing:** mostly FDM on a Bambu Lab P2S (256 × 256 × 256 mm, 0.4 mm hardened nozzle). Materials: PETG-CF for structure, PAHT-CF for wear and high-stress parts, PETG HF for low-load parts. Use Bambu's technical-data-sheet values (they're in the repo).
- **Robot estimates (inches; ALL need measuring):** width 17.25, length 16.285, height 14, mount area 7.28 × 8, platform height 13, transfer exit 8, transfer opening 8.5.
- **Sensors:**
  - Home switch: REV-31-1462 magnetic limit switch (body 41.5 × 15 × 17 mm, M3 holes 32 mm apart, trigger 10 mm).
  - Piece sensor: REV-31-1557 Color Sensor V3 (41.5 × 16.8 × 15 mm, M3 holes 32 mm apart). The REV STEP files are at `revrobotics.com/content/cad/<SKU>.STEP`.

## 4. Lessons from Firefly v0.5 (avoid repeating these)
- **The pinch can be fixed now.** With one piece size, use a **fixed or adjustable-by-screw** compression ramp/hood set for POLLEN instead of a spring-floating ramp. That floating ramp caused a lift torque of 25 kg·cm against a 7.1 kg·cm guideline. Choose the compression from the references and the wheel maker's guidance, and make it adjustable in small steps so the team can tune it.
- **Make sure every modelled feature exists in the solid.** v0.3–v0.4 computed torque from a ramp lip that a clip operation had removed. Every simulated surface must exist in the exported part, so check the simulation geometry against the STEP.
- **Simplify the transfer for one size.** Make the gate/escapement hold back exactly one POLLEN, since a fixed escapement is fine for a single size. Size the lift for POLLEN only.
- **Keep the v0.5 parts that worked:** closed-box mount rails, the rotating plate with its home-magnet pocket, the colour-sensor pad, and the Java homing logic (switch → stall fallback, timeouts, current limits).
- **Workspace limits:** 2 cores / 7 GB. Run full CAD runs, FEA and renders one at a time. Commit and push to the repo at each milestone.

## 5. Deliverables
1. Parametric CAD source (build123d, adapted from `firefly5.py`) plus a Colab notebook.
2. Assembly STEP: one with simplified hardware, and one with full vendor detail.
3. STEP and STL for every printed part, and a native Onshape FeatureScript for the key printed parts, tested in Onshape.
4. Verification run with PASS/FAIL/OPEN and the basis of each check:
   - interference at all turret angles and lift positions
   - feed simulation with POLLEN at the size tolerances
   - lift and turret torque
   - fit on the P2S bed
   - fit in the mount area and robot envelope
   - FTC rule checks
5. FEA of the side plates, rails and rotating plate (CalculiX, orthotropic material).
6. BOM by SKU, with manufacturer, URL, CAD source, quantity, price and verification date. Mark unknowns; never invent them.
7. Print profiles per part, and an assembly guide.
8. FTC Java (FTC SDK 12.0 or current), generated from the CAD values, with every unverified constant marked VERIFY. Compile it.
9. Renders: iso, front, side, exploded, sections, POLLEN in the pinch, robot integration. Plus an interactive viewer.
10. FMEA, test plan and revision history.
11. The reference comparison table from section 2.
12. One consolidated list of measurements you need from us.

## 6. Rules
- Don't invent measurements, hole patterns, SKUs or prices. Label every claim Confirmed / Tested / Documented / Assumed / Unavailable / Awaiting physical validation.
- Don't claim files exist without execution evidence. Don't claim anything is physically verified or manufacturing-ready until our team has built and tested it.
- Respect each reference team's licence and attribution.
- No purchases, publishing or external sharing without my OK.
- Use the design only for FTC game-piece handling and scoring.
- Commit a checkpoint before changing existing CAD.
- Be concise. Make reasonable assumptions on minor points and ask only when the answer changes the result. Don't stop for approval between parts. Send me short progress updates and the files as they're ready.
