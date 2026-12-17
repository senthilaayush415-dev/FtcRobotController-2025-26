package org.firstinspires.ftc.teamcode.firefly;

import static org.firstinspires.ftc.teamcode.firefly.FireflyConstants.*;

import com.qualcomm.robotcore.eventloop.opmode.LinearOpMode;
import com.qualcomm.robotcore.eventloop.opmode.TeleOp;

/**
 * Bench test for Firefly, one function at a time (TEST_PLAN order). Run with the turret clear of people.
 * A = start homing      B = safe stop + clear fault
 * dpad left/right = aim -/+ 30 deg (needs homing)
 * X = flywheel 2000 wheel rpm   Y = flywheel off
 * right bumper = one feed cycle (needs homing + flywheel at speed)
 * left stick y (hold left bumper) = jog lift between low/high   right stick x (hold left bumper) = jog gate
 */
@TeleOp(name = "Firefly Bench Test", group = "Firefly")
public class FireflyTestOp extends LinearOpMode {
    @Override
    public void runOpMode() {
        FireflyTurret f = new FireflyTurret(hardwareMap);
        double aim = 0;
        boolean prevL = false, prevR = false;
        telemetry.addLine("Firefly bench test ready");
        telemetry.update();
        waitForStart();
        while (opModeIsActive()) {
            if (gamepad1.a) f.startHoming();
            if (gamepad1.b) { f.stopAll(); f.clearFault(); }
            if (gamepad1.dpad_left && !prevL) aim = Math.max(-SOFT_LIMIT_DEG, aim - 30);
            if (gamepad1.dpad_right && !prevR) aim = Math.min(SOFT_LIMIT_DEG, aim + 30);
            prevL = gamepad1.dpad_left; prevR = gamepad1.dpad_right;
            f.aim(aim, 0.5);
            if (gamepad1.x) f.spin(2000);
            if (gamepad1.y) f.spin(0);
            if (gamepad1.right_bumper) f.requestShot();
            if (gamepad1.left_bumper) {
                double t = (1 - gamepad1.left_stick_y) / 2.0;
                f.setLiftDeg(LIFT_LOW_DEG + t * (LIFT_HIGH_DEG - LIFT_LOW_DEG));
                f.setGateDeg(gamepad1.right_stick_x * GATE_CLOSED_DEG);
            }
            f.update();
            f.report(telemetry);
            telemetry.addData("aim target", "%.0f", aim);
            telemetry.update();
        }
        f.stopAll();
    }
}
