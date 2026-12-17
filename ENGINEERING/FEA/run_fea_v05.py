"""v0.5 FEA: compare v0.4 vs v0.5 geometry for the redesigned parts, same loads and BCs (CalculiX, orthotropic PETG-CF)."""
import sys, json, numpy as np
sys.path.insert(0, "/home/claude/firefly/ENGINEERING/FEA"); import fea
src = open(sys.argv[1]).read()
exec(src[src.index("# %% CELL 2"):src.index("# %% CELL 4")].replace('USE_VENDOR_CAD = True', 'USE_VENDOR_CAD = False'))
P4, P5, out = sys.argv[2], sys.argv[3], sys.argv[4]
R = {}
z1 = PLATFORM_Z - T0
# --- left rail: rotation-stop hit (2 x 6.5 N m / 89 mm) + turret 3 kg at 3 g; robot holes fixed
rh = [(x, y) for x, y in ROBOT_HOLES if y > 0]
def fixed_rail(p): return np.any([np.hypot(p[:, 0]-x, p[:, 1]-y) < 4.0 for x, y in rh], axis=0)
def stop_face(p): return (np.abs(p[:, 0] - 12.0) < 0.05) & (p[:, 2] > z1 + 0.5) & (p[:, 1] > 86) & (p[:, 1] < 92)
def hangers(p): return np.any([np.hypot(p[:, 0]-x, p[:, 1]-y) < 4.0 for x, y in MOUNT_H if y > 0], axis=0) & (p[:, 2] < z1 - 5)
F_stop = 2.0*6.5/0.089
lc = [(stop_face, (-F_stop, 0.0, 0.0), "stop hit %.0f N" % F_stop), (hangers, (0.0, 0.0, -3.0*9.81*3/2), "turret 3 kg at 3 g, half per rail")]
for tag, P in ((() if "ROT" in sys.argv else (("v04", P4), ("v05", P5)))):
    R[f"rail_left_{tag}"] = fea.run(f"rail_left_{tag}_stop_hit", f"{P}/mount_rail_left.step", (0, 0, 1), fixed_rail, lc, size=2.0, out=out)
# --- rotating plate: head 1.5 kg (assumed) at 10 g sideways + 3 g down, applied at the four side-plate foot holes; ring bolts fixed
def fixed_rot(p): return np.any([np.hypot(p[:, 0]-x, p[:, 1]-y) < 3.0 for x, y in RING_H], axis=0)
def feet(p): return np.any([np.hypot(p[:, 0]-x, p[:, 1]-y) < 3.2 for x, y in FOOT_H], axis=0)
RING_H = [h for s in (-1, 1) for t in (-16, 16) for h in ((s*64, t), (t, s*64))]; FOOT_H = [(a*36.0, b*68.0) for a in (-1, 1) for b in (-1, 1)]
m = 1.5; lcr = [(feet, (0.0, -m*9.81*10, -m*9.81*3), "head 1.5 kg: 10 g sideways + 3 g down at the feet")]
for tag, P in (("v04", P4), ("v05", P5)):
    R[f"rotating_plate_{tag}"] = fea.run(f"rotating_plate_{tag}_head_impact", f"{P}/rotating_plate.step", (0, 0, 1), fixed_rot, lcr, size=2.2, out=out)
json.dump(R, open(f"{out}/fea_v05_summary_{len(sys.argv)}.json", "w"), indent=1)
for k, v in R.items(): print(k, "vol?", "disp %.3f" % v["max_disp_mm"], "p1 %.1f" % v["max_p1_away_MPa"], "SF %.2f/%.2f" % (v["SF_inplane"], v["SF_interlayer"]))
