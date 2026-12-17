# Firefly v0.4 physical validation plan

Nothing in this package is physically verified. Every CAD check, motion model, calculation and FEA result is a prediction until these tests are done. Record results in `test_log.csv` (date, part version, result, photo).

| Test | What | Pass criterion | Validates |
|---|---|---|---|
| T0 | Print coupons: bearing_1611, insert_clearance_slot, servo_ears_16mm_pattern, REX hex (sync collar), gauge ring for each piece | bearing slides in with thumb pressure, hex has <0.2 mm play, both pieces pass the 97 mm gauge ring | bearing/hex/insert fits, contact table |
| T1 | Dry-fit every goBILDA part before inserts: 1908 hub face, 1611 flange direction, belt over pulleys with motor slid in | all parts seat; note orientation | BOM VERIFY lines |
| T2 | Turret homing: 20 homing cycles at 0.15 power | repeatability <0.5 deg; stop shows no whitening | stop FEA, homing code |
| T3 | Flywheel spin-up to 2000, 3000, 3500 wheel rpm with guard on, behind a shield | no wobble growth, no tread separation; then decide on higher speed | F15 |
| T4 | Shoot 20 POLLEN and 20 NECTAR at fixed rpm | exit speed spread <5 % | squeeze, ramp |
| T4a | M12 pinch-force measurement, choose ramp spring | spring allows lift to rise (T5b) AND holds squeeze (T4) | lift-vs-ramp conflict |
| T5 | Gate: 50 cycles with pieces arriving at the measured spacing; pinch interlock test with a soft dummy | no jam, interlock opens the gate | gate model, F1, F14 |
| T5b | Lift: 50 hand-offs each piece, all turret angles every 45 deg | 100 % hand-off, no rubbing marks deeper than polish | head-entry model, tolerance study |
| T5d | Pivot wear: 1000 lift cycles | no binding, servo current within 10 % of start | F5 |
| T6 | Servo heat: 50 shots at 1.5 s cycle, IR thermometer | servo case <60 C | torque calc, duty |
| T7 | Cable: 200 full rotations | no conductor exposure, loop free | F10 |
| T8 | Frame load test: hang 3 kg from the motor mount with the frame bolted to the rotating plate (10 g lateral of the motor is ~3.8 kg) | no crack, deflection logged and compared with the FEA (side-impact case) | FEA validation |
| T9 | Roller ring (if used): 500 rotations under load | play <0.3 mm at the flange | F12, F13 |
