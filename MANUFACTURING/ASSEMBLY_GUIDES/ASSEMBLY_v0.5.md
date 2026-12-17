# Firefly v0.5 assembly (goBILDA bearing mode)

Status: **Awaiting physical validation.** This order comes from the CAD and has not been tried on real parts.
Part names match `PRINT/parts/*.stl` and `CAD/parts/*.step`. Screw part numbers match `BOM_hardware_from_registry.csv`.

## 0. Before you start
- Print every part using `print_profiles_gobilda.csv`. Dry PAHT-CF at 80 °C for 12 h before printing it.
- Set the heat-set inserts (34 × M4). Use a soldering iron at the insert maker's temperature, keep the insert square, and let it cool on a flat plate.
- Ream the 8 mm REX bores and bearing seats to size. Test-fit the coupons in `PRINT/coupons` first.
- Do NOT drill the robot. The rail holes (`ROBOT_HOLES`) are placeholders until measurements M3 and M11 come back.

## 1. Stationary stack (bench)
1. Press the REV magnet into the `rotating_plate` stop-tab pocket from below. Add a drop of CA glue and let it cure.
2. Bolt `base_plate` → goBILDA 3208 turret race → `spacer_ring` → `rotating_plate` with M4 × 20 screws and M4 nyloc nuts.
   - The spacer register lip must seat in the ring cut-outs.
   - Torque the screws evenly in a cross pattern.
3. Fit the turret motor (5203 312 rpm) and pinion. Fit `pinion_guard` with M4 × 10 screws from below.
4. Fit the funnel posts and `transfer_funnel`: 2 × M4 × 16 screws up into the base inserts.

## 2. Lift and transfer
1. Bolt `transfer_frame` to the base inserts (`XFER_H`).
2. Assemble `lift_frame` + `lift_bar_x12` + `lift_platform` with the shoulder screws. Every lift pin is along Y.
3. Add the sync shaft (2106 64 mm) and the `lift_sync_collar_x2` set screws.
   - Check that the stroke stops at the slider-slot ends: +1.5° at the top, −1.0° at the bottom.
4. Lift servo 25-2 with 1908 hub. Set the servo to its zero position before fitting the arm.
5. Gate:
   - Fit `gate_servo_bracket` and the 25-3 servo.
   - Fit `gate_crank` to the 1908 hub (4 × M4 × 8).
   - Fit `gate_link` on the M4 shoulder pins, then `gate_slab` in the frame guides.
   - Cycle the gate by hand. It must not bind anywhere between −90° and +90° of crank travel.
6. Colour sensor (REV-31-1557) on the tube pad: 2 × M3 × 8 into the printed holes. The window faces the seat.

## 3. Shooter head
1. Bearings (1611) in `side_plate_motor` and `side_plate_plain`. Shaft (2106 cut to 143 mm) with the Gecko wheels and Sonic hubs.
2. Flywheel motor (6000 rpm) in its slot. HTD belt 445 mm on the 16T/24T pulleys. Tension the belt by sliding the motor (−6/+3 mm), then lock it.
3. Fit `brace_rear` and `brace_top`, then `belt_cover` (2 × M4 × 30) and `shooter_guard`.
4. Fit `floating_ramp` with its spring. Spring rate: pending M12; start soft.
5. Bolt the head feet to `rotating_plate` (`FOOT_H`).

## 4. Mount to the robot
1. Fit the REV magnetic switch (REV-31-1462) in the `mount_rail_right` pod: 2 × M3 × 16 + nuts.
   - Rotate the turret by hand and confirm on the Driver Hub that the switch trips at the stop-tab position.
2. Bolt the rails to the robot platform. Screw length waits on M11.
3. Hang the turret: 4 × M4 × 25 through the base and spacers into the rail inserts.
4. Cable ties: secure the turret harness through the anchors at 165° and 195°. Leave a service loop for ±159° of travel.

## 5. First power-up (FireflyTestOp)
- Run the turret homing alone first, with the hands-off safety check.
- Then lift alone, then gate alone, then flywheel at 50 %. Follow `ENGINEERING/TEST_PLAN.md`.
- Record every VERIFY constant in `FireflyConstants.java`.
