# Revision history
- v0.1: generic goBILDA turret study.
- v0.2: Project Firefly, inch figures, hung turret, floating-ramp frontspin head, servo arm kicker. Superseded.
- v0.3 (2026-12-16): independent-review response.
  * Mounting: printed adapter rails replace the platform plate (no cut); cut mode kept as an option.
  * Transfer: servo arm rejected after full-motion validation; servo scissor lift (vertical) + crank slab gate; ramp float 22 -> 42 mm and new lead-in.
  * Height: pinch -10 mm, guard/brace moved; head top 445 -> 429 mm.
  * Bearing alternative: printed roller ring with 12 small bearings and printed MOD 1.5 gear (BEARING_MODE).
  * Hardware: goBILDA STEP-measured servo, hubs, pulleys; 16T:24T 3417 pulleys with 3412-0445 belt; 1611 bearings with outboard flanges; cut 2106 shaft with E-clip; 1309 hubs.
  * Verification: sphere booleans removed (found unreliable); distance-based and analytic checks; feed simulated at 25 turret angles; every check labelled by basis; open robot-side requirements shown as OPEN.
  * Colab: version detection, smoke test, actionable errors, vendor-CAD fallback.

## v0.4 (2026-12-16/17)
- Source: firefly4.py (from firefly3.py). Two full runs per mode; second runs after fixes.
- Gate: crank + link + slab with all pins along Y; servo bracket added (v0.3 servo was unmounted); wedge slab; 13-position sweep check; pinch force calc.
- Lift: stage-1 REX sync shaft; slider-slot hard stops; hub boss; 1908 hub thickness corrected to 8.0 mm; torque profile incl. ramp cam (FAIL vs continuous guideline kept).
- Side plates: Delaunay-triangulated pockets, FEA-tuned (rib 9 / rim 8 / root band 34), flange gussets lowered under the belt; native Onshape FeatureScript twin.
- Hardware registry + vendor STEP placement; BOM counted from it.
- Belt pitch-path model and clearance; motor slot -6/+3.
- Contact classification; piece-size tolerance study; verification categories.
- Roller mode: motor/flange clash, gate/flange clash, mount centre, tangent holes fixed.
- CalculiX FEA (side plate v0.3 vs v0.4, rail stop hit); PyVista renders; Plotly viewer; Java subsystem generated from CAD.
