"""Writes FireflyTurret.java with constants taken from run_info.json of a CAD run, so CAD and code cannot drift."""
import json, sys, math
ri = json.load(open(sys.argv[1])); out = sys.argv[2]
mode = ri["modes"]["BEARING_MODE"]
ratio = 2.75 if mode == "gobilda" else 88/24
TPR_TURRET_MOTOR = 537.7          # goBILDA 5203 19.2:1 encoder counts per output revolution (28 x 19.2) - VERIFY on the product page
TPR_FLY = 28.0                    # 6000 rpm 1:1 motor
L = ri["lift"]
java = f'''package org.firstinspires.ftc.teamcode.firefly;

import com.qualcomm.robotcore.hardware.DcMotor;
import com.qualcomm.robotcore.hardware.DcMotorEx;
import com.qualcomm.robotcore.hardware.HardwareMap;
import com.qualcomm.robotcore.hardware.Servo;
import com.qualcomm.robotcore.util.ElapsedTime;
import com.qualcomm.robotcore.util.Range;

/**
 * Firefly v0.4 turret + shooter + transfer subsystem (FTC 25756 Nano Ninjas).
 * GENERATED from the CAD run ({ri["version"]}, {mode}) by java/gen_java.py - do not edit the constants by hand;
 * change the CAD parameter and regenerate. Values marked VERIFY are not yet measured on the robot.
 * Hardware names must match your Robot Configuration.
 */
public class FireflyTurret {{
    // ---------------- constants from CAD ----------------
    public static final double TURRET_RATIO = {ratio:.4f};                 // turret revolutions per motor revolution^-1 ({'goBILDA 3208 2.75:1' if mode == 'gobilda' else 'printed 88T/24T'})
    public static final double TURRET_TICKS_PER_DEG = {TPR_TURRET_MOTOR*ratio/360:.4f}; // VERIFY encoder CPR
    public static final double HARD_STOP_DEG = {min(ri.get('stops', [168.1, 168.1])) if isinstance(ri.get('stops'), list) else 168.1:.1f};       // printed stop on the left rail (CAD)
    public static final double SOFT_LIMIT_DEG = {ri["soft_limit"]};             // CAD: hard stop - 5 deg
    public static final double HOMING_POWER = 0.15;                         // slow approach to the hard stop
    public static final double LIFT_SERVO_LOW_DEG = {L["th_lo"]:.1f};            // scissor angle, platform flush with the seat floor
    public static final double LIFT_SERVO_HIGH_DEG = {L["th_hi"]:.1f};           // scissor angle at hand-off (hard stop 1.5 deg beyond)
    public static final double LIFT_STROKE_S = 0.35;                         // software ramp: keeps lift acceleration ~4 m/s2 (torque check)
    public static final double GATE_OPEN_DEG = -90.0, GATE_CLOSED_DEG = 90.0;   // crank angle (CAD)
    public static final double SERVO_RANGE_DEG = 300.0;                      // goBILDA 2000 series full PWM range - VERIFY
    public static final double LIFT_SERVO_ZERO = 0.5, GATE_SERVO_ZERO = 0.5; // servo position at the CAD zero angle - SET AT ASSEMBLY
    public static final double FLY_TICKS_PER_REV = {TPR_FLY:.1f};
    public static final double FLY_TO_WHEEL = 16.0 / 24.0;                   // belt 16T -> 24T
    public static final double WHEEL_RPM_MAX_SOFT = 3500.0;                  // NOT a manufacturer rating (none published for the Gecko wheel); raise only after the spin test
    public static final double SPINUP_TOLERANCE = 0.05;

    // ---------------- hardware ----------------
    private final DcMotorEx turret, flywheel;
    private final Servo lift, gate;
    private boolean homed = false;
    private double turretZeroTicks = 0;
    private final ElapsedTime t = new ElapsedTime();

    public FireflyTurret(HardwareMap hw) {{
        turret = hw.get(DcMotorEx.class, "turret");
        flywheel = hw.get(DcMotorEx.class, "flywheel");
        lift = hw.get(Servo.class, "lift");
        gate = hw.get(Servo.class, "gate");
        turret.setZeroPowerBehavior(DcMotor.ZeroPowerBehavior.BRAKE);
        flywheel.setMode(DcMotor.RunMode.RUN_USING_ENCODER);
        setLift(LIFT_SERVO_LOW_DEG); setGate(GATE_OPEN_DEG);
    }}

    // ---- servo angle -> position (linear, about the assembly zero)
    private static double pos(double deg, double zero) {{ return Range.clip(zero + deg / SERVO_RANGE_DEG, 0, 1); }}
    private void setLift(double scissorDeg) {{ lift.setPosition(pos(scissorDeg - LIFT_SERVO_LOW_DEG, LIFT_SERVO_ZERO)); }}
    private void setGate(double crankDeg) {{ gate.setPosition(pos(crankDeg, GATE_SERVO_ZERO)); }}

    /** Homing against the printed hard stop: slow, stall-detected, no extra sensor. Call repeatedly until it returns true. */
    public boolean home() {{
        if (homed) return true;
        turret.setMode(DcMotor.RunMode.RUN_WITHOUT_ENCODER);
        turret.setPower(-HOMING_POWER);
        if (t.milliseconds() > 300 && Math.abs(turret.getVelocity()) < 5) {{      // stalled on the stop
            turret.setPower(0);
            turretZeroTicks = turret.getCurrentPosition() + HARD_STOP_DEG * TURRET_TICKS_PER_DEG;
            homed = true;
        }}
        return homed;
    }}
    public void aim(double turretDeg, double maxPower) {{
        if (!homed) {{ turret.setPower(0); return; }}                           // never drive blind
        double target = Range.clip(turretDeg, -SOFT_LIMIT_DEG, SOFT_LIMIT_DEG);
        double err = target - angleDeg();
        turret.setPower(Range.clip(0.02 * err, -maxPower, maxPower));
    }}
    public double angleDeg() {{ return (turret.getCurrentPosition() - turretZeroTicks) / TURRET_TICKS_PER_DEG; }}

    public void spin(double wheelRpm) {{
        double rpm = Math.min(wheelRpm, WHEEL_RPM_MAX_SOFT);
        flywheel.setVelocity(rpm / FLY_TO_WHEEL / 60.0 * FLY_TICKS_PER_REV);
    }}
    public boolean atSpeed(double wheelRpm) {{
        double rpm = flywheel.getVelocity() / FLY_TICKS_PER_REV * 60.0 * FLY_TO_WHEEL;
        return Math.abs(rpm - Math.min(wheelRpm, WHEEL_RPM_MAX_SOFT)) < SPINUP_TOLERANCE * wheelRpm;
    }}

    // ---- feed state machine: gate closes -> lift rises (ramped) -> wheel takes the piece -> lift returns -> gate opens
    private enum S {{ IDLE, CLOSE_GATE, RISE, HOLD, LOWER, OPEN_GATE }}
    private S s = S.IDLE; private final ElapsedTime st = new ElapsedTime();
    /** Returns true while a shot is in progress. pieceAtGate: from your sensor (not yet in CAD - OPEN item). */
    public boolean feed(boolean request, double wheelRpm, boolean pieceOverSlab) {{
        switch (s) {{
            case IDLE:
                if (request && homed && atSpeed(wheelRpm)) {{ s = S.CLOSE_GATE; st.reset(); }}
                break;
            case CLOSE_GATE:
                if (pieceOverSlab) {{ setGate(GATE_OPEN_DEG); s = S.IDLE; break; }}    // pinch interlock: slab force exceeds 500 N near closing
                setGate(GATE_CLOSED_DEG); if (st.seconds() > 0.25) {{ s = S.RISE; st.reset(); }}
                break;
            case RISE: {{
                double f = Math.min(1.0, st.seconds() / LIFT_STROKE_S);
                double sm = f * f * (3 - 2 * f);                                       // smooth ramp
                setLift(LIFT_SERVO_LOW_DEG + sm * (LIFT_SERVO_HIGH_DEG - LIFT_SERVO_LOW_DEG));
                if (f >= 1.0) {{ s = S.HOLD; st.reset(); }}
                break; }}
            case HOLD: if (st.seconds() > 0.15) {{ s = S.LOWER; st.reset(); }} break;
            case LOWER: {{
                double f = Math.min(1.0, st.seconds() / LIFT_STROKE_S);
                double sm = f * f * (3 - 2 * f);
                setLift(LIFT_SERVO_HIGH_DEG - sm * (LIFT_SERVO_HIGH_DEG - LIFT_SERVO_LOW_DEG));
                if (f >= 1.0) {{ s = S.OPEN_GATE; st.reset(); }}
                break; }}
            case OPEN_GATE: setGate(GATE_OPEN_DEG); if (st.seconds() > 0.25) s = S.IDLE; break;
        }}
        return s != S.IDLE;
    }}
    public void stopAll() {{ turret.setPower(0); flywheel.setPower(0); setLift(LIFT_SERVO_LOW_DEG); }}
}}
'''
open(out, "w").write(java); print("wrote", out)
