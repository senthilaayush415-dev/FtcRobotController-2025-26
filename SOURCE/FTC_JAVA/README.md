# Firefly FTC Java (v0.5)

`gen_java.py run_info.json generated/` writes three files into package `org.firstinspires.ftc.teamcode.firefly`. The constants come from the CAD run:
- `FireflyConstants.java`
- `FireflyTurret.java`
- `FireflyTestOp.java`

Copy `generated/*.java` into `TeamCode/src/main/java/org/firstinspires/ftc/teamcode/firefly/`.

## Robot Configuration names
| Name | Device | Port |
|---|---|---|
| `turret` | goBILDA 5203-2402-0019 (312 rpm) | motor port with encoder |
| `flywheel` | goBILDA 5203-2402-0001 (6000 rpm) | motor port with encoder |
| `lift` | goBILDA 2000-0025-0002 servo | servo port (configure as Servo) |
| `gate` | goBILDA 2000-0025-0003 servo | servo port |
| `turretHome` | REV-31-1462 Magnetic Limit Switch | digital port (configure as Digital Device). The REV spec says the output is active-low and can come out on pin n or n+1: check which one with the bench test |
| `pieceSensor` | REV-31-1557 Color Sensor V3 | I2C bus (configure as REV Color Sensor V3) |

## Calibration (before any powered test)
1. **Servo range:** confirm the PWM range of your 2000-series servos (500–2500 µs is set in code; VERIFY with a servo programmer or a sweep test) and its angle span `SERVO_RANGE_DEG`.
2. **Lift zero:**
   - Remove the 1908 hub screws.
   - In the bench OpMode, hold LB and move the left stick until the servo sits at the commanded low position.
   - Fit the hub with the platform flush to the seat floor.
   - Record the servo position as `LIFT_SERVO_POS_AT_LOW`.
   - Check the direction: if the lift goes down when commanded up, set `LIFT_SERVO_DIR = -1`.
3. **Gate zero:** do the same with the crank horizontal (crank angle 0) → `GATE_SERVO_POS_AT_ZERO`, `GATE_SERVO_DIR`.
4. **Home switch:**
   - With the turret powered off, rotate it by hand past the magnet and watch `home ... switch=` in telemetry.
   - Set `HOME_SWITCH_DEG` to the measured angle of the trigger point.
5. **Piece sensor:** put a POLLEN and then a NECTAR over the gate slab and read `piece ... mm`. Set `PIECE_PRESENT_MM` between the empty and occupied readings, with margin.
6. **Current limits:** log turret current while aiming normally, then set `TURRET_CURRENT_LIMIT_A` about 30 % above the normal peak. It must stay below the 9.2 A stall current.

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
