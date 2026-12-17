"""Braced shooter frame (both side plates + braces + guard fused) - side impact, fixed at the four feet.
Coarse mesh (memory-limited workspace): sizes tried 4, 5, 6 mm upward; result is for comparison, not fine stress."""
import sys, json, numpy as np, gmsh
sys.path.insert(0, "/home/claude/firefly/ENGINEERING/FEA"); import fea
from build123d import import_step, export_step
P, out = sys.argv[1], sys.argv[2]
names = ["side_plate_motor", "side_plate_plain", "brace_rear", "brace_top", "shooter_guard"]
f = None
for n in names:
    s = import_step(f"{P}/{n}.step"); f = s if f is None else f.fuse(s, tol=0.01)
f = f.clean(); print("fused solids", len(f.solids()), "valid", f.is_valid, "vol", round(f.volume), flush=True)
step = f"{out}/shooter_frame_v05.step"; export_step(f, step)
def mesh_up(step, size, _try=0):
    try:
        gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setNumber("Geometry.OCCFixSmallEdges", 1); gmsh.option.setNumber("Geometry.OCCFixSmallFaces", 1)
        gmsh.option.setNumber("Geometry.Tolerance", 0.05); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
        gmsh.finalize()
        return fea._mesh(step, size)
    except Exception as e:
        if gmsh.isInitialized(): gmsh.finalize()
        if _try >= 2: raise
        print(f"  mesh retry ({e}); size {size*1.25:.2f}", flush=True); return mesh_up(step, size*1.25, _try+1)
fea.mesh = mesh_up
FOOT_H = [(a*36.0, b*68.0) for a in (-1, 1) for b in (-1, 1)]; ZR1 = 38.0; WC = (-73.48, 79.75)
def fixed(p): return np.any([np.hypot(p[:, 0]-x, p[:, 1]-y) < 5.0 for x, y in FOOT_H], axis=0) & (p[:, 2] < ZR1 + 6.5)
def bearings(p): return np.abs(np.hypot(p[:, 0]-WC[0], p[:, 2]-WC[1]) - 7.1) < 0.6
G = 10*9.81
lc = [(bearings, (0.0, -(0.383 + 0.30)*G, 0.0), "motor + wheel assembly 0.68 kg at 10 g sideways, through the shaft bores (motor-mass path simplified)")]
R = fea.run("shooter_frame_v05_side_impact", step, (0, 1, 0), fixed, lc, size=4.0, out=out)
json.dump(R, open(f"{out}/shooter_frame_v05.json", "w"), indent=1); print({k: R[k] for k in R if not isinstance(R[k], (list, dict))})
