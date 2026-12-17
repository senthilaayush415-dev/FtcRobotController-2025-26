package org.firstinspires.ftc.teamcode.firefly;

import static org.firstinspires.ftc.teamcode.firefly.FireflyConstants.*;

import com.qualcomm.robotcore.hardware.DcMotor;
import com.qualcomm.robotcore.hardware.DcMotorEx;
import com.qualcomm.robotcore.hardware.DigitalChannel;
import com.qualcomm.robotcore.hardware.DistanceSensor;
import com.qualcomm.robotcore.hardware.HardwareMap;
import com.qualcomm.robotcore.hardware.PwmControl;
import com.qualcomm.robotcore.hardware.ServoImplEx;
import com.qualcomm.robotcore.util.ElapsedTime;
import com.qualcomm.robotcore.util.Range;

import org.firstinspires.ftc.robotcore.external.Telemetry;
import org.firstinspires.ftc.robotcore.external.navigation.CurrentUnit;
import org.firstinspires.ftc.robotcore.external.navigation.DistanceUnit;

/**
 * Firefly turret + flywheel + lift/gate feeder. Call {@link #update()} once per loop.
 * Software limits are a second line of defence only: the printed hard stops (+/-168.1 deg) and the lift slot
 * ends are the primary travel protection.
 */
public class FireflyTurret {
    public enum HomeState { IDLE, SEEK_SWITCH, BACKOFF, SEEK_STOP, DONE, FAULT }
    public enum FeedState { IDLE, CLOSE_GATE, RISE, HOLD, LOWER, OPEN_GATE }

    private final DcMotorEx turret, flywheel;
    private final ServoImplEx lift, gate;
    private final DigitalChannel home;
    private final DistanceSensor piece;

    private HomeState homeState = HomeState.IDLE;
    private FeedState feedState = FeedState.IDLE;
    private final ElapsedTime homeTimer = new ElapsedTime();
    private final ElapsedTime feedTimer = new ElapsedTime();
    private final ElapsedTime moveTimer = new ElapsedTime();
    private final ElapsedTime currentTimer = new ElapsedTime();
    private int zeroTicks = 0, moveStartTicks = 0, backoffStartTicks = 0;
    private boolean moving = false, overCurrent = false;
    private double turretTargetDeg = 0, turretMaxPower = 0, flyTargetRpm = 0;
    private String fault = "";

    public FireflyTurret(HardwareMap hw) {
        turret = hw.get(DcMotorEx.class, TURRET_MOTOR);
        flywheel = hw.get(DcMotorEx.class, FLYWHEEL_MOTOR);
        lift = hw.get(ServoImplEx.class, LIFT_SERVO);
        gate = hw.get(ServoImplEx.class, GATE_SERVO);
        home = hw.get(DigitalChannel.class, HOME_SWITCH);
        piece = hw.get(DistanceSensor.class, PIECE_SENSOR);   // REV Color Sensor V3 implements DistanceSensor

        home.setMode(DigitalChannel.Mode.INPUT);
        PwmControl.PwmRange range = new PwmControl.PwmRange(SERVO_PWM_MIN_US, SERVO_PWM_MAX_US);
        lift.setPwmRange(range);
        gate.setPwmRange(range);

        turret.setZeroPowerBehavior(DcMotor.ZeroPowerBehavior.BRAKE);
        turret.setMode(DcMotor.RunMode.STOP_AND_RESET_ENCODER);
        turret.setMode(DcMotor.RunMode.RUN_WITHOUT_ENCODER);
        flywheel.setZeroPowerBehavior(DcMotor.ZeroPowerBehavior.FLOAT);
        flywheel.setMode(DcMotor.RunMode.RUN_USING_ENCODER);

        setLiftDeg(LIFT_LOW_DEG);
        setGateDeg(GATE_OPEN_DEG);
    }

    // ------------------------------------------------------------------ servos
    /** maps a mechanism angle to servo position about the calibrated zero */
    private static double servoPos(double deltaDeg, double posAtZero, double dir) {
        return Range.clip(posAtZero + dir * deltaDeg / SERVO_RANGE_DEG, 0.0, 1.0);
    }
    public void setLiftDeg(double scissorDeg) {
        double d = Range.clip(scissorDeg, LIFT_LOW_DEG, LIFT_HIGH_DEG);
        lift.setPosition(servoPos(d - LIFT_LOW_DEG, LIFT_SERVO_POS_AT_LOW, LIFT_SERVO_DIR));
    }
    public void setGateDeg(double crankDeg) {
        double d = Range.clip(crankDeg, GATE_OPEN_DEG, GATE_CLOSED_DEG);
        gate.setPosition(servoPos(d, GATE_SERVO_POS_AT_ZERO, GATE_SERVO_DIR));
    }

    // ------------------------------------------------------------------ sensors
    public boolean homeSwitchActive() { return HOME_SWITCH_ACTIVE_LOW ? !home.getState() : home.getState(); }
    public double pieceDistanceMm() { return piece.getDistance(DistanceUnit.MM); }
    public boolean pieceOverSlab() {
        double d = pieceDistanceMm();
        return !Double.isNaN(d) && d < PIECE_PRESENT_MM && d < PIECE_SENSOR_MAX_VALID_MM;
    }

    // ------------------------------------------------------------------ turret
    public double angleDeg() { return (turret.getCurrentPosition() - zeroTicks) / TURRET_TICKS_PER_DEG; }
    public boolean isHomed() { return homeState == HomeState.DONE; }
    public boolean hasFault() { return homeState == HomeState.FAULT || !fault.isEmpty(); }
    public String faultText() { return fault; }
    public HomeState homeState() { return homeState; }
    public FeedState feedState() { return feedState; }

    /** Starts (or restarts) homing. The timer is reset HERE, when homing begins. */
    public void startHoming() {
        fault = "";
        homeState = HomeState.SEEK_SWITCH;
        homeTimer.reset();
        armMoveCheck();
        if (homeSwitchActive()) {                      // already on the magnet: back off first, then come back
            homeState = HomeState.BACKOFF;
            backoffStartTicks = turret.getCurrentPosition();
        }
    }
    public void aim(double turretDeg, double maxPower) {
        turretTargetDeg = Range.clip(turretDeg, -SOFT_LIMIT_DEG, SOFT_LIMIT_DEG);
        turretMaxPower = Math.abs(maxPower);
    }
    private void setTurretPower(double p) {
        if (Math.abs(p) > MOVE_CHECK_MIN_POWER) { if (!moving) armMoveCheck(); moving = true; }
        else moving = false;
        turret.setPower(p);
    }
    private void armMoveCheck() { moveTimer.reset(); moveStartTicks = turret.getCurrentPosition(); }
    private void faultOut(String why) {
        fault = why; homeState = HomeState.FAULT; turret.setPower(0); moving = false;
    }

    private void updateHoming() {
        switch (homeState) {
            case SEEK_SWITCH:
                if (homeSwitchActive()) { setTurretPower(0); zeroTicks = turret.getCurrentPosition() - (int) Math.round(HOME_SWITCH_DEG * TURRET_TICKS_PER_DEG); homeState = HomeState.DONE; break; }
                if (homeTimer.seconds() > HOME_TIMEOUT_S) {          // switch missing or misaligned: fall back to the hard stop
                    homeState = HomeState.SEEK_STOP; homeTimer.reset(); armMoveCheck(); break;
                }
                setTurretPower(-HOME_SEEK_POWER);
                break;
            case BACKOFF:
                setTurretPower(HOME_BACKOFF_POWER);
                if (Math.abs(turret.getCurrentPosition() - backoffStartTicks) > HOME_BACKOFF_DEG * TURRET_TICKS_PER_DEG && !homeSwitchActive()) {
                    homeState = HomeState.SEEK_SWITCH; homeTimer.reset(); armMoveCheck();
                }
                if (homeTimer.seconds() > HOME_TIMEOUT_S) faultOut("homing: could not back off the switch");
                break;
            case SEEK_STOP:                                        // slow creep onto the printed stop, stall = home
                turret.setPower(-HOME_STALL_POWER);
                if (moveTimer.seconds() > MOVE_CHECK_S) {
                    if (Math.abs(turret.getCurrentPosition() - moveStartTicks) < MOVE_CHECK_MIN_TICKS) {
                        turret.setPower(0);
                        zeroTicks = turret.getCurrentPosition() + (int) Math.round(HARD_STOP_DEG * TURRET_TICKS_PER_DEG);
                        homeState = HomeState.DONE;
                        fault = "homed on HARD STOP (switch not seen) - check switch";
                    } else armMoveCheck();
                }
                if (homeTimer.seconds() > HOME_STALL_TIMEOUT_S) faultOut("homing: no switch and no stall within timeout");
                break;
            default:
                break;
        }
    }

    private void updateTurret() {
        if (homeState != HomeState.DONE) { if (homeState != HomeState.SEEK_SWITCH && homeState != HomeState.BACKOFF && homeState != HomeState.SEEK_STOP) turret.setPower(0); return; }
        double a = angleDeg();
        if (Math.abs(a) > SOFT_LIMIT_DEG + 2.0) { faultOut(String.format("turret outside soft limit: %.1f deg", a)); return; }
        double err = turretTargetDeg - a;
        double p = Range.clip(0.02 * err, -turretMaxPower, turretMaxPower);
        if ((a >= SOFT_LIMIT_DEG && p > 0) || (a <= -SOFT_LIMIT_DEG && p < 0)) p = 0;
        setTurretPower(p);
    }

    private void checkFaults() {
        // movement: powered but encoder not changing -> jam, unplugged encoder or stop hit
        if (moving && homeState != HomeState.SEEK_STOP && moveTimer.seconds() > MOVE_CHECK_S) {
            if (Math.abs(turret.getCurrentPosition() - moveStartTicks) < MOVE_CHECK_MIN_TICKS) faultOut("turret powered but encoder not moving");
            else armMoveCheck();
        }
        // current
        double amps = turret.getCurrent(CurrentUnit.AMPS);
        if (amps > TURRET_CURRENT_LIMIT_A) {
            if (!overCurrent) { overCurrent = true; currentTimer.reset(); }
            else if (currentTimer.seconds() > TURRET_CURRENT_LIMIT_S && homeState != HomeState.SEEK_STOP) faultOut(String.format("turret over current %.1f A", amps));
        } else overCurrent = false;
        if (flywheel.getCurrent(CurrentUnit.AMPS) > FLYWHEEL_CURRENT_LIMIT_A) { flywheel.setPower(0); flyTargetRpm = 0; fault = "flywheel over current"; }
    }

    // ------------------------------------------------------------------ flywheel
    public void spin(double wheelRpm) {
        flyTargetRpm = Range.clip(wheelRpm, 0, WHEEL_RPM_MAX);
        flywheel.setVelocity(flyTargetRpm / FLY_TO_WHEEL / 60.0 * FLY_TICKS_PER_REV);
    }
    public double wheelRpm() { return flywheel.getVelocity() / FLY_TICKS_PER_REV * 60.0 * FLY_TO_WHEEL; }
    public boolean atSpeed() { return flyTargetRpm > 0 && Math.abs(wheelRpm() - flyTargetRpm) < SPINUP_TOLERANCE * flyTargetRpm; }

    // ------------------------------------------------------------------ feeder
    /** request a shot; ignored unless homed, fault-free and the flywheel is at speed */
    public boolean requestShot() {
        if (feedState != FeedState.IDLE || !isHomed() || hasFault() || !atSpeed()) return false;
        feedState = FeedState.CLOSE_GATE; feedTimer.reset(); return true;
    }
    private static double smooth(double f) { return f * f * (3 - 2 * f); }
    private void updateFeed() {
        double f;
        switch (feedState) {
            case CLOSE_GATE:
                if (pieceOverSlab()) { setGateDeg(GATE_OPEN_DEG); feedState = FeedState.IDLE; fault = "gate interlock: piece over slab, close refused"; break; }
                setGateDeg(GATE_CLOSED_DEG);
                if (feedTimer.seconds() > GATE_MOVE_S) { feedState = FeedState.RISE; feedTimer.reset(); }
                break;
            case RISE:
                f = Math.min(1.0, feedTimer.seconds() / LIFT_STROKE_S);
                setLiftDeg(LIFT_LOW_DEG + smooth(f) * (LIFT_HIGH_DEG - LIFT_LOW_DEG));
                if (f >= 1.0) { feedState = FeedState.HOLD; feedTimer.reset(); }
                break;
            case HOLD:
                if (feedTimer.seconds() > 0.15) { feedState = FeedState.LOWER; feedTimer.reset(); }
                break;
            case LOWER:
                f = Math.min(1.0, feedTimer.seconds() / LIFT_STROKE_S);
                setLiftDeg(LIFT_HIGH_DEG - smooth(f) * (LIFT_HIGH_DEG - LIFT_LOW_DEG));
                if (f >= 1.0) { feedState = FeedState.OPEN_GATE; feedTimer.reset(); }
                break;
            case OPEN_GATE:
                setGateDeg(GATE_OPEN_DEG);
                if (feedTimer.seconds() > GATE_MOVE_S) feedState = FeedState.IDLE;
                break;
            default:
                break;
        }
    }

    // ------------------------------------------------------------------ loop
    public void update() {
        updateHoming();
        updateTurret();
        checkFaults();
        updateFeed();
    }
    public void clearFault() { fault = ""; if (homeState == HomeState.FAULT) homeState = HomeState.IDLE; }
    /** safe stop: motors off, lift down, gate open (lift down first so the gate never closes on a raised piece) */
    public void stopAll() {
        turret.setPower(0); flywheel.setPower(0); flyTargetRpm = 0; moving = false;
        setLiftDeg(LIFT_LOW_DEG); setGateDeg(GATE_OPEN_DEG); feedState = FeedState.IDLE;
    }
    public void report(Telemetry t) {
        t.addData("home", "%s switch=%s", homeState, homeSwitchActive());
        t.addData("turret", "%.1f deg -> %.1f  %.2f A", angleDeg(), turretTargetDeg, turret.getCurrent(CurrentUnit.AMPS));
        t.addData("flywheel", "%.0f / %.0f rpm", wheelRpm(), flyTargetRpm);
        t.addData("feed", "%s  piece %.0f mm", feedState, pieceDistanceMm());
        t.addData("FAULT", fault.isEmpty() ? "none" : fault);
    }
}
