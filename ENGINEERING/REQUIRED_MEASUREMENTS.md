# Measurements needed (v0.5) - send together

Nothing permanent should be cut or drilled on the robot from the provisional geometry. The adapter rails bolt into your existing platform holes; until M3/M14 arrive the rail holes are placeholders (ROBOT_HOLES, MEASUREMENT REQUIRED).

| # | What | Why | How | Essential | Affects |
|---|---|---|---|---|---|
| M1 | Floor to top of the mounting platform at the mount area | every turret height | tape, robot on flat floor | Yes | head top (28 mm margin), base, lift |
| M2 | Transfer exit: height of the piece bottom, horizontal position vs the planned turret axis, push or roll, one at a time? | seat floor, funnel, gate gap (31 mm POLLEN / 11 mm NECTAR) | side photo with a ruler | Yes | lift stroke, double feed (OPEN) |
| M3 | Platform plate: removable? bolt-hole pattern, supporting members | adapter rails bolt there | photos with ruler, hole centres | Yes | mount |
| M4 | Free space below the platform down to 3.2 in (81 mm) from the floor, about 226 x 200 mm | base, motor, lift frame, gate crank and servo bracket hang there | photos with ruler | Yes | everything below the platform |
| M5 | Anything taller than 13 in within 150 mm of the turret axis | head sweep R145 | top photo, mark the axis | Yes | keep-out |
| M6 | Where the 14 in robot height comes from | start-height margin | tape | Yes | R102 |
| M7 | Which 2 of the 8 motors Firefly replaces | R503 (currently FAIL) | config list | Yes | legality |
| M8 | Piece diameters (10 each, two axes) and masses | tolerance study used +/-1.5 mm; lift torque used 100 g | calipers, scale | Yes | head entry, torque |
| M9 | Printer, nozzle, filaments | print plan | photo | Important | materials |
| M10 | goBILDA parts already owned | BOM | list | Important | cost |
| M11 (new) | Platform plate thickness and fastener type under the rails | rail-to-robot screw length (BOM line marked OPEN) | calipers | Yes | mount |
| M12 | Force to push a POLLEN and a NECTAR through the pinch by hand (luggage scale on the piece, wheel locked) | ramp spring rate (v0.5 calc passes with a 6 N spring; confirm) | luggage scale | Yes | ramp spring, lift torque |
| M13 (new) | Gecko wheel radial stiffness: force for 3.5 mm compression | squeeze force -> plate and bearing loads (FEA assumed 30 N per side) | luggage scale + calipers | Important | FEA LC1 |
| M14 (new) | Where cables can run from the turret to the hub (path length, anchor points) | cable loop and snag risk | photo | Important | FMEA F10 |
| M15 (new) | Servo PWM range of your 2000-0025-0002/-0003 (programmer or test) | servo angle constants in FireflyTurret.java | servo programmer / sweep test | Yes | lift and gate positions |
| M16 (v0.5) | REV magnetic limit switch: board length/width/thickness, hole pitch, sensor-IC position; trigger distance with the REV magnet edge-on | rail pod fit and home trigger (dims ASSUMED 41.5 x 22.6 x 7, 32 mm pitch) | calipers + test with a ruler | Yes | homing |
| M17 (v0.5) | REV magnet diameter and thickness | stop-tab pocket (ASSUMED 10 x 3) | calipers | Yes | homing |
| M18 (v0.5) | REV Color Sensor V3: outline, hole spacing, sensor window position | tube pad + window (ASSUMED 26 x 26, 16 mm holes) | calipers | Yes | piece detection |
| M19 (v0.5) | Do POLLEN and NECTAR arrive in random order from your intake, and can they touch? | decides whether a compliant gate link (needs ~2 mm width) is required | watch the intake | Yes | double feed (OPEN) |
