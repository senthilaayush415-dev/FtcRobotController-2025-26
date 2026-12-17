import sys, json, math, numpy as np
sys.path.insert(0, "/home/claude/v2/v4/fea"); import fea
src = open("/home/claude/v2/v4/firefly4.py").read()
exec(src[src.index("# %% CELL 2"):src.index("SHOOT = dict(")].replace('USE_VENDOR_CAD = True', 'USE_VENDOR_CAD = False'))
P = sys.argv[1]          # parts folder (STEP)
out = sys.argv[2]
R = {}
mx, mz = MOTOR_XZ; ux, uz = _dir[0]/_n, _dir[1]/_n
# ---- side plate, motor side (printed flat: layer normal = world Y)
feet = [(x, y) for x, y in FOOT_H if y > 0]
def fixed_sp(p): return np.any([np.hypot(p[:, 0]-x, p[:, 1]-y) < 5.0 for x, y in feet], axis=0) & (p[:, 2] < ZR1 + 6.5)
def flange_bottom(p): return np.abs(p[:, 2] - ZR1) < 0.05
def bearing_face(p): return (np.abs(np.hypot(p[:, 0]-WC[0], p[:, 2]-WC[1]) - (BRG_OD+BRG_CLR)/2) < 0.15) & (p[:, 1] > Y0 + 1.4)
def motor_face(p): return (p[:, 1] > Y1 - 0.05) & (np.hypot(p[:, 0]-mx, p[:, 2]-mz) < 16) & (np.hypot(p[:, 0]-mx, p[:, 2]-mz) > 8)
BELT_PRE = 20.0; T_STALL = 0.144; R16 = PULLEY_PD_M/2/1000
belt = 2*BELT_PRE + T_STALL/R16                       # shaft load along the belt line (tight + slack), N
SQ = 30.0                                              # squeeze reaction per plate, N (assumed; wheel stiffness unknown)
lc1 = [(bearing_face, (belt*ux - SQ*N_[0], 0.0, belt*uz - SQ*N_[1]), "wheel shaft: belt %.0f N toward motor + squeeze %.0f N" % (belt, SQ)),
       (motor_face, (-belt*ux, 0.0, -belt*uz), "motor: belt reaction %.0f N" % belt)]
R["side_plate_motor_LC1_operating"] = fea.run("side_plate_motor_LC1_operating", f"{P}/side_plate_motor.step", (0, 1, 0), fixed_sp, lc1, size=2.2, support_z=flange_bottom, out=out)
G = 10.0*9.81
lc2 = [(motor_face, (0.0, -0.383*G, 0.0), "motor 0.383 kg at 10 g sideways (no help from braces assumed)"),
       (bearing_face, (0.0, -0.15*G, 0.0), "wheel half assembly 0.15 kg at 10 g sideways")]
R["side_plate_motor_LC2_side_impact"] = fea.run("side_plate_motor_LC2_side_impact", f"{P}/side_plate_motor.step", (0, 1, 0), fixed_sp, lc2, size=2.2, support_z=flange_bottom, out=out)
# ---- left mount rail with the rotation stop (printed upside down: layer normal = world Z)
z1 = PLATFORM_Z - T0
rh = [(x, y) for x, y in ROBOT_HOLES if y > 0]
def fixed_rail(p): return np.any([np.hypot(p[:, 0]-x, p[:, 1]-y) < 4.0 for x, y in rh], axis=0)
def stop_face(p): return (np.abs(p[:, 0] - 12.0) < 0.05) & (p[:, 2] > z1 + 0.5) & (p[:, 1] > 86) & (p[:, 1] < 92)
def hangers(p): return np.any([np.hypot(p[:, 0]-x, p[:, 1]-y) < 4.0 for x, y in MOUNT_H if y > 0], axis=0) & (p[:, 2] < z1 - 5)
TQ = 6.5; r_hit = 89.0; F_stop = 2.0*TQ/(r_hit/1000)    # turret motor stall torque at the stop, x2 impact factor
m_turret = 3.0
lc3 = [(stop_face, (-F_stop, 0.0, 0.0), "rotation stop: 2 x 6.5 N m / 89 mm = %.0f N" % F_stop),
       (hangers, (0.0, 0.0, -m_turret*9.81*3/2), "turret 3.0 kg (assumed) at 3 g, half per rail")]
R["mount_rail_left_LC3_stop_hit"] = fea.run("mount_rail_left_LC3_stop_hit", f"{P}/mount_rail_left.step", (0, 0, 1), fixed_rail, lc3, size=2.0, out=out)
R["side_plate_motor_v03solid_LC1_operating"] = fea.run("side_plate_motor_v03solid_LC1_operating", f"{P}/side_plate_motor_v03_solid.step", (0, 1, 0), fixed_sp, lc1, size=2.2, support_z=flange_bottom, out=out)
R["side_plate_motor_v03solid_LC2_side_impact"] = fea.run("side_plate_motor_v03solid_LC2_side_impact", f"{P}/side_plate_motor_v03_solid.step", (0, 1, 0), fixed_sp, lc2, size=2.2, support_z=flange_bottom, out=out)
json.dump(R, open(f"{out}/fea_summary.json", "w"), indent=1)
for k, v in R.items(): print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items() if a not in ("loads",)})
