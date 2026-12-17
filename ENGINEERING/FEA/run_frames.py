import sys, json, numpy as np
sys.path.insert(0, "/home/claude/v2/v4/fea"); import fea
src = open("/home/claude/v2/v4/firefly4.py").read()
exec(src[src.index("# %% CELL 2"):src.index("SHOOT = dict(")].replace('USE_VENDOR_CAD = True', 'USE_VENDOR_CAD = False'))
mx, mz = MOTOR_XZ; ux, uz = _dir[0]/_n, _dir[1]/_n
def fixed(p): return np.any([np.hypot(p[:, 0]-x, p[:, 1]-y) < 5.0 for x, y in FOOT_H], axis=0) & (p[:, 2] < ZR1 + 6.5)
def flange_bottom(p): return np.abs(p[:, 2] - ZR1) < 0.05
def brg(side):
    return lambda p: (np.abs(np.hypot(p[:, 0]-WC[0], p[:, 2]-WC[1]) - (BRG_OD+BRG_CLR)/2) < 0.15) & (side*p[:, 1] > Y0 + 1.4)
def motor_face(p): return (p[:, 1] > Y1 - 0.05) & (np.hypot(p[:, 0]-mx, p[:, 2]-mz) < 16) & (np.hypot(p[:, 0]-mx, p[:, 2]-mz) > 8)
belt = 2*20.0 + 0.144/(PULLEY_PD_M/2/1000); SQ = 30.0; G = 10*9.81
cases = {
 "LC1_operating": [(brg(1), (belt*ux - SQ*N_[0], 0, belt*uz - SQ*N_[1]), "motor-side bearing: belt + squeeze"),
                   (brg(-1), (-SQ*N_[0], 0, -SQ*N_[1]), "plain-side bearing: squeeze"),
                   (motor_face, (-belt*ux, 0, -belt*uz), "motor: belt reaction")],
 "LC2_side_impact_10g": [(motor_face, (0, -0.383*G, 0), "motor 0.383 kg x 10 g (-y)"),
                         (brg(1), (0, -0.15*G, 0), "wheel assembly half"), (brg(-1), (0, -0.15*G, 0), "wheel assembly half")]}
R = {}
for tag in ("v04_truss", "v03_solid"):
    for lc, loads in cases.items():
        nm = f"shooter_frame_{tag}_{lc}"
        R[nm] = fea.run(nm, f"parts/shooter_frame_{tag}.step", (0, 1, 0), fixed, loads, size=3.2, support_z=flange_bottom, out="results")
        r = R[nm]; print(nm, round(r["max_disp_mm"], 3), round(r["max_p1_away_MPa"], 1), round(r["SF_inplane"], 2), round(r["SF_interlayer"], 2), flush=True)
json.dump(R, open("results/frames_summary.json", "w"), indent=1)
