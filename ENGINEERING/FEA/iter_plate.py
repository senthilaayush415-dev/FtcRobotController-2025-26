import sys, json
sys.path.insert(0, "/home/claude/v2/v4/fea"); import fea, numpy as np
src = open("/home/claude/v2/v4/firefly4.py").read()
exec(src[src.index("# %% CELL 2"):src.index("SHOOT = dict(")].replace('USE_VENDOR_CAD = True', 'USE_VENDOR_CAD = False'))
exec(open("run_fea.py").read().split("R = {}")[1].split('R["side_plate_motor_LC1_operating"]')[0])   # selectors and load cases
G = 10.0*9.81
lc2 = [(motor_face, (0.0, -0.383*G, 0.0), "motor"), (bearing_face, (0.0, -0.15*G, 0.0), "wheel half")]
tag, rib, rim, band = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
import build123d as bd
def make(sign):
    ys = sorted((sign*Y0, sign*Y1))
    s = make_side_plate(sign, lighten=False)
    keep = bd.Pos(-24, ZR1 + band/2)*bd.Rectangle(160, band) if band > 0 else None
    pk = truss_pockets(side_plate_outline(sign), side_plate_nodes(sign), rib=rib, rim=rim, rf=3.0, extra_keep=keep)
    return single(cut_xz(s, pk, *ys))
p = make(1); bd.export_step(p, f"parts/side_plate_motor_{tag}.step")
R = {"volume_mm3": p.volume}
for lc, loads in (("LC1", lc1), ("LC2", lc2)):
    r = fea.run(f"spm_{tag}_{lc}", f"parts/side_plate_motor_{tag}.step", (0, 1, 0), fixed_sp, loads, size=2.2, support_z=flange_bottom, out="results")
    R[lc] = dict(disp=r["max_disp_mm"], p1=r["max_p1_away_MPa"], SF=r["SF_inplane"], SFz=r["SF_interlayer"])
print(tag, json.dumps(R)); json.dump(R, open(f"results/iter_{tag}.json", "w"))
