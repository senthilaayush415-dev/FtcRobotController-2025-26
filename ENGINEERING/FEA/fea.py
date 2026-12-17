"""Firefly v0.4 linear-static FEA of printed parts: gmsh (tet10) -> CalculiX 2.21 -> results.
Orthotropic PETG-CF (Bambu TDS: E_xy 2460, E_z 1340 MPa; UTS_xy 59, UTS_z 38 MPa). Layer normal is set per part.
Solid (100 %) material is assumed: real parts have walls + infill, so stresses here are LOWER and stiffness HIGHER than
reality in the core; the allowable is therefore knocked down (see KNOCKDOWN). Not a durability proof."""
import sys, os, json, math, subprocess, numpy as np, gmsh
E_XY, E_Z, NU, UTS_XY, UTS_Z = 2460.0, 1340.0, 0.35, 59.0, 38.0
KNOCKDOWN = 0.4          # infill (~40-50 % gyroid core), notches at holes, layer defects, creep at ~40 C: allowable = 0.4 x UTS
def mesh(step, size, _try=0):
    try:
        return _mesh(step, size)
    except Exception as e:
        if gmsh.isInitialized(): gmsh.finalize()
        if _try >= 2: raise
        print(f"  mesh retry ({e}); size {size*0.75:.2f}", flush=True)
        return mesh(step, size*0.75, _try+1)
def _mesh(step, size):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.occ.importShapes(step); gmsh.model.occ.healShapes(); gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", size); gmsh.option.setNumber("Mesh.CharacteristicLengthMin", size*0.4)
    gmsh.option.setNumber("Mesh.ElementOrder", 2); gmsh.option.setNumber("Mesh.HighOrderOptimize", 1)
    gmsh.model.mesh.generate(3)
    tags, xyz, _ = gmsh.model.mesh.getNodes(); xyz = xyz.reshape(-1, 3)
    et, etags, enodes = gmsh.model.mesh.getElements(3)
    i = list(et).index(11)                                   # 10-node tetrahedron
    conn = np.array(enodes[i], dtype=np.int64).reshape(-1, 10)
    # boundary triangles (for surface plots)
    et2, _, en2 = gmsh.model.mesh.getElements(2)
    tri = np.array(en2[list(et2).index(9)], dtype=np.int64).reshape(-1, 6)[:, :3]
    gmsh.finalize()
    idx = {int(t): k for k, t in enumerate(tags)}
    return np.asarray(tags, dtype=np.int64), xyz, conn, tri, idx
def run(name, step, layer_normal, fixed, loads, size=2.5, support_z=None, out="results"):
    """fixed(xyz)->bool mask (all dof); loads: list of (mask_fn, (Fx,Fy,Fz) N total, label); support_z: mask for uz=0 only"""
    os.makedirs(out, exist_ok=True)
    tags, xyz, conn, tri, idx = mesh(step, size)
    n = len(tags); fx = fixed(xyz)
    inp = [f"*NODE"] + [f"{t},{x:.5f},{y:.5f},{z:.5f}" for t, (x, y, z) in zip(tags, xyz)]
    inp += ["*ELEMENT,TYPE=C3D10,ELSET=EALL"]
    order = [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]                   # gmsh -> CalculiX edge-node order
    inp += [f"{k+1}," + ",".join(str(int(c[o])) for o in order) for k, c in enumerate(conn)]
    nl = np.asarray(layer_normal, float); nl /= np.linalg.norm(nl)
    a = np.cross(nl, [1, 0, 0]) if abs(nl[0]) < 0.9 else np.cross(nl, [0, 1, 0]); a /= np.linalg.norm(a); b = np.cross(nl, a)
    G12 = E_XY/(2*(1+NU)); G13 = 0.5*E_Z/(2*(1+NU))*2
    inp += [f"*ORIENTATION,NAME=OR1,SYSTEM=RECTANGULAR", f"{a[0]},{a[1]},{a[2]},{b[0]},{b[1]},{b[2]}",
            "*MATERIAL,NAME=PETGCF", "*ELASTIC,TYPE=ENGINEERING CONSTANTS",
            f"{E_XY},{E_XY},{E_Z},{NU},{NU},{NU},{G12:.1f},{G13:.1f}", f"{G13:.1f}",
            "*SOLID SECTION,ELSET=EALL,MATERIAL=PETGCF,ORIENTATION=OR1"]
    fixed_ids = tags[fx]
    inp += ["*NSET,NSET=NFIX"] + [",".join(str(int(t)) for t in fixed_ids[i:i+12]) for i in range(0, len(fixed_ids), 12)]
    if support_z is not None:
        sz = tags[support_z(xyz) & ~fx]
        inp += ["*NSET,NSET=NSUP"] + [",".join(str(int(t)) for t in sz[i:i+12]) for i in range(0, len(sz), 12)]
    inp += ["*STEP", "*STATIC", "*BOUNDARY", "NFIX,1,3,0"] + (["NSUP,3,3,0"] if support_z is not None else [])
    inp += ["*CLOAD"]
    rep = []
    for mfn, F, lab in loads:
        m = mfn(xyz) & ~fx; k = int(m.sum()); rep.append((lab, k, F))
        if k == 0: raise RuntimeError(f"load {lab}: no nodes selected")
        for t in tags[m]:
            for d in range(3):
                if F[d]: inp.append(f"{int(t)},{d+1},{F[d]/k:.6e}")
    inp += ["*NODE FILE", "U", "*EL FILE", "S", "*END STEP"]
    open(f"{out}/{name}.inp", "w").write("\n".join(inp))
    subprocess.run(["ccx", "-i", name], cwd=out, check=True, capture_output=True, env={**os.environ, "OMP_NUM_THREADS": "2"})
    U, S = read_frd(f"{out}/{name}.frd", n, tags)
    vm = np.sqrt(0.5*((S[:, 0]-S[:, 1])**2 + (S[:, 1]-S[:, 2])**2 + (S[:, 2]-S[:, 0])**2) + 3*(S[:, 3]**2 + S[:, 4]**2 + S[:, 5]**2))
    p1 = np.array([np.linalg.eigvalsh(np.array([[s[0], s[3], s[5]], [s[3], s[1], s[4]], [s[5], s[4], s[2]]]))[-1] for s in S])
    # stress normal to the layers (interlayer tension)
    snn = np.array([nl @ np.array([[s[0], s[3], s[5]], [s[3], s[1], s[4]], [s[5], s[4], s[2]]]) @ nl for s in S])
    # ignore nodes within 3 mm of constraints/loads (singular there), report both
    near = np.zeros(n, bool)
    sel = fx.copy()
    for mfn, F, lab in loads: sel |= mfn(xyz)
    from scipy.spatial import cKDTree
    d, _ = cKDTree(xyz[sel]).query(xyz); near = d < 3.0
    res = dict(part=name, nodes=n, elements=len(conn), loads=[(l, k, F) for l, k, F in rep],
               max_disp_mm=float(np.linalg.norm(U, axis=1).max()),
               max_vm_MPa=float(vm.max()), max_vm_away_from_BC_MPa=float(vm[~near].max()),
               max_p1_away_MPa=float(p1[~near].max()), max_interlayer_tension_away_MPa=float(max(0.0, snn[~near].max())),
               allow_inplane_MPa=UTS_XY*KNOCKDOWN, allow_interlayer_MPa=UTS_Z*KNOCKDOWN)
    res["SF_inplane"] = res["allow_inplane_MPa"]/max(res["max_p1_away_MPa"], 1e-6)
    res["SF_interlayer"] = res["allow_interlayer_MPa"]/max(res["max_interlayer_tension_away_MPa"], 1e-6)
    np.savez(f"{out}/{name}_field.npz", xyz=xyz, tri=np.vectorize(idx.get)(tri), vm=vm, U=U)
    json.dump(res, open(f"{out}/{name}.json", "w"), indent=1)
    plot(name, xyz, np.vectorize(idx.get)(tri), vm, U, out, res)
    return res
def read_frd(path, n, tags):
    U = np.zeros((n, 3)); S = np.zeros((n, 6)); pos = {int(t): k for k, t in enumerate(tags)}
    blk = None
    for line in open(path):
        if line.startswith(" -4"):
            blk = line.split()[1]
        elif line.startswith(" -1") and blk in ("DISP", "STRESS"):
            nid = int(line[3:13]); vals = [float(line[13+12*i:25+12*i]) for i in range((len(line.rstrip())-13)//12)]
            if nid in pos:
                if blk == "DISP": U[pos[nid]] = vals[:3]
                else: S[pos[nid]] = vals[:6]        # sxx syy szz sxy syz szx
        elif line.startswith(" -3"): blk = None
    S = S[:, [0, 1, 2, 3, 4, 5]]
    return U, S
def plot(name, xyz, tri, vm, U, out, res):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(11, 6)); ax = fig.add_subplot(111, projection="3d")
    sc = 5.0/max(res["max_disp_mm"], 1e-9) if res["max_disp_mm"] > 0 else 0
    v = xyz + U*min(sc, 50)
    c = vm[tri].mean(1); vmax = max(res["max_vm_away_from_BC_MPa"], 1e-6)
    cm = plt.cm.turbo(np.clip(c/vmax, 0, 1))
    ax.add_collection3d(Poly3DCollection(v[tri], facecolors=cm, edgecolor="none"))
    ctr = v.mean(0); r = (v.max(0)-v.min(0)).max()/2
    ax.set_xlim(ctr[0]-r, ctr[0]+r); ax.set_ylim(ctr[1]-r, ctr[1]+r); ax.set_zlim(ctr[2]-r, ctr[2]+r); ax.view_init(18, -60); ax.set_axis_off()
    m = plt.cm.ScalarMappable(cmap="turbo"); m.set_clim(0, vmax); fig.colorbar(m, ax=ax, shrink=0.6, label="von Mises MPa (clipped at max away from BCs)")
    ax.set_title(f"{name}: max |u| {res['max_disp_mm']:.3f} mm (shown x{min(sc,50):.0f}), vM {res['max_vm_away_from_BC_MPa']:.1f} MPa away from BCs")
    plt.savefig(f"{out}/{name}.png", dpi=110, bbox_inches="tight"); plt.close(fig)
