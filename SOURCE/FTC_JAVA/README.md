# Firefly FTC Java (v0.5)

`gen_java.py run_info.json generated/` writes three files into package `org.firstinspires.ftc.teamcode.firefly`. The constants come from the CAD run:
- `FireflyConstants.java`
- `FireflyTurret.java`
- `FireflyTestOp.java`

Copy `generated/*.java` into `TeamCode/src/main/java/org/firstinspires/ftc/teamcode/firefly/`.

## Robot Configuration names (Driver Hub → Configure Robot)
| Config name (exact) | Device | Hub port / bus | Configure as | Data source |
|---|---|---|---|---|
| `turret` | goBILDA 5203-2402-0019, 312 rpm, 537.7 PPR | motor port, encoder cable fitted | goBILDA 5202/3/4 series motor | goBILDA spec sheet |
| `flywheel` | goBILDA 5203-2402-0001, 6000 rpm, 28 PPR | motor port, encoder cable fitted | goBILDA 5202/3/4 series motor | goBILDA spec sheet |
| `lift` | goBILDA 2000-0025-0002 (25-2 torque) | servo port | Servo | product page: 500–2500 µs, 300° |
| `gate` | goBILDA 2000-0025-0003 (25-3 speed) | servo port | Servo | **ASSUMED** same as 25-2 (page not fetched) |
| `turretHome` | REV-31-1462 Magnetic Limit Switch | digital port | Digital Device | REV: active-low, 10 mm top / 5 mm side trigger, ~5 mm hysteresis |
| `pieceSensor` | REV-31-1557 Color Sensor V3 | I2C bus (address 0x52, fixed) | REV Color Sensor V3 | REV: proximity 1–10 cm, 3.3 V |

The turret scale is 537.7 counts × 2.75 (turret gear ratio) / 360° = **4.107 counts per turret degree**. If you use the printed roller bearing mode, the ratio is 88/24 instead.

The REV limit switch can output on pin n or n+1 of its digital port. The bench test shows which one it uses.

## VERIFY checklist (fill in, then regenerate)
| Constant | Default in code | Status | How to set it |
|---|---|---|---|
| `TURRET_RATIO` | 2.75 | Documented (3208 page) | Count gear teeth on the delivered turret |
| `HOME_SWITCH_DEG` | 0.0 | Assumed from CAD (magnet under the stop tab, switch in the right rail) | Calibration step 4 |
| `HOME_SWITCH_ACTIVE_LOW` | true | Documented (REV) | Bench: telemetry `switch=` with and without the magnet |
| `HOME_BACKOFF_DEG` | 6.0 | Assumed; must exceed the ~5 mm switch hysteresis (≈3.5° at r 81.7 mm) | Bench homing repeatability, 10 runs |
| `LIFT_PWM_*`, `LIFT_SERVO_RANGE_DEG` | 500/2500 µs, 300° | Documented (goBILDA) | Sweep test |
| `GATE_PWM_*`, `GATE_SERVO_RANGE_DEG` | 500/2500 µs, 300° | **Assumed** | Servo programmer or sweep test |
| `LIFT_SERVO_POS_AT_LOW`, `LIFT_SERVO_DIR` | 0.50, +1 | Set at assembly | Calibration step 2 |
| `GATE_SERVO_POS_AT_ZERO`, `GATE_SERVO_DIR` | 0.50, +1 | Set at assembly | Calibration step 3 |
| `PIECE_PRESENT_MM` | 40 | **Placeholder** | Calibration step 5 |
| `COLOR_SENSOR_GAIN` | 2.0 | Placeholder | Calibration step 5 |
| `POLLEN_HUE_*`, `NECTAR_HUE_*` | NaN (classification returns UNKNOWN) | Not measured | Calibration step 7 |
| `TURRET_CURRENT_LIMIT_A`, `FLYWHEEL_CURRENT_LIMIT_A` | 5 A, 8 A | Assumed (stall is 9.2 A) | Calibration step 6 |
| `WHEEL_RPM_MAX` | 3500 | No manufacturer rating | Spin test T3 |

## Calibration (before any powered test)
1. **Servo range:**
   - The lift servo (25-2) is documented at 500–2500 µs over 300°.
   - The gate servo (25-3) uses the same values, but they are assumed. Confirm them with a servo programmer or a sweep test.
   - Each servo has its own constants (`LIFT_*`, `GATE_*`).
2. **Lift zero:**
   - Remove the 1908 hub screws.
   - In the bench OpMode, hold LB and move the left stick until the servo sits at the commanded low position.
   - Fit the hub with the platform flush to the seat floor.
   - Record the servo position as `LIFT_SERVO_POS_AT_LOW`.
   - Check the direction: if the lift goes down when commanded up, set `LIFT_SERVO_DIR = -1`.
3. **Gate zero:** do the same with the crank horizontal (crank angle 0) → `GATE_SERVO_POS_AT_ZERO`, `GATE_SERVO_DIR`.
4. **Home switch:**
   - With the turret powered off, rotate it by hand past the magnet in the homing direction and watch `home ... switch=` in telemetry.
   - Set `HOME_SWITCH_DEG` to the angle where it turns on.
   - The switch turns off about 5 mm (about 3.5° at the magnet radius) later the other way. Homing always makes its final approach from the same side, so that hysteresis does not move the zero.
5. **Piece sensor:**
   - Log `piece ... mm` with the seat empty, then with a POLLEN, then with a NECTAR.
   - Readings outside 10–100 mm count as "no piece".
   - Set `PIECE_PRESENT_MM` between the empty and occupied readings, with margin.
   - Raise `COLOR_SENSOR_GAIN` if the colour values are dim.
6. **Current limits:** log turret current while aiming normally, then set `TURRET_CURRENT_LIMIT_A` about 30 % above the normal peak. It must stay below the 9.2 A stall current.
7. **Colour classes (optional):**
   - Log `hue` for 10 placements of each piece under match lighting.
   - Set the `*_HUE_MIN/MAX` ranges with no overlap.
   - Until then, `classifyPiece()` returns `UNKNOWN`. No thresholds are invented.

After changing a constant, change it in the CAD parameters or `gen_java.py`, then regenerate.

## Test order (matches ENGINEERING/TEST_PLAN.md)
1. Sensors only (motors unplugged): switch and piece sensor readings.
2. Homing (A):
   - The turret seeks the switch at 0.20 power.
   - If it doesn't see the switch within 6 s, it creeps onto the printed hard stop at 0.12 power and homes on stall.
   - If that fails too, it reports FAULT after 8 s.
   - Homing on the hard stop is reported as a warning, not silently accepted.
3. Aim ±30° steps (d-pad), then check the soft limits at ±163°.
4. Flywheel (X/Y), 2000 rpm first. The software cap is 3500 wheel rpm until spin test T3.
5. Lift and gate jog (LB with the sticks).
6. A full feed cycle (RB): gate closes, lift rises over the 0.35 s ramp, holds, lowers, gate opens. The gate refuses to close when the piece sensor reads a piece over the slab.

## Faults (shown in telemetry, turret power cut)
- **Encoder not moving:** less than 15 counts in 0.3 s while powered above 0.10.
- **Over-current:** above `TURRET_CURRENT_LIMIT_A` for 0.25 s.
- **Angle outside the soft limit:** more than 2° past it.
- **Homing timeouts.**
- **Flywheel over-current:** cuts the flywheel.

B runs the safe stop and clears faults. The safe stop turns the motors off, lowers the lift, then opens the gate.

## Compile check (done in the cloud workspace, 2026-12-17)
- **SDK:** FTC SDK **12.0** (FIRST-Tech-Challenge/FtcRobotController README: *"public FTC SDK for the BIOBUZZ (2026-2027) competition season"*, Version 12.0, 20260907).
- **Classpath:**
  - `RobotCore-12.0.0`, `Hardware-12.0.0` and `FtcCommon-12.0.0` from Maven Central (classes.jar extracted from each AAR);
  - `com.google.android:android:4.1.1.4` as the Android API stub.
- **Command:** `javac -source 8 -target 8 -nowarn -proc:none -cp RobotCore.jar:Hardware.jar:FtcCommon.jar:android.jar -d out generated/*.java` (javac 21.0.13.1)
- **Result:** exit code 0; all three files compiled.

What this did NOT check:
- the Android Gradle build;
- annotation processing (`-proc:none`, so OpMode registration was not checked);
- the API-30 Android stubs the SDK targets (API-16 stubs were used);
- the running robot.

Your local folder `FtcRobotController-2025-26` is the previous season's SDK. Update to 12.0 before building, then press Build in Android Studio. That is the real compile check.
