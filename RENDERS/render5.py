"""Firefly CAD-derived presentation pipeline (v0.5).

Every image is tessellated from the same build123d objects that the CAD source exports, so the renders always match
the STEP/STL files. Nothing here is a separate concept model.

usage (off-screen):
    xvfb-run -a python render5.py --src /path/to/firefly5.py --out /path/to/RENDERS_OUT [--full] [--views 1,2,6] [--cache DIR]
--full   uses the full manufacturer detail (vendor STEP via hardware_detail()) for hardware; default = export geometry
         (vendor motors/wheels, simplified hubs/screws) which is much faster.
Views: 1 iso, 2 front, 3 rear, 4 top, 5 side, 6 exploded (numbered + legend), 7 shooter section, 8 transfer section,
       9 bearing/rotation detail, 10 lift detail, 11 gate detail, 12 component gallery, 13 POLLEN, 14 NECTAR,
       15 robot integration, 16 interactive Plotly HTML.
"""
import sys, os, math, json, hashlib, argparse, time
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--src", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--full", action="store_true")
ap.add_argument("--views", default="all")
ap.add_argument("--cache", default=None)
ap.add_argument("--size", default="1600x1100")
A = ap.parse_args()
OUT = os.path.abspath(A.out); os.makedirs(OUT, exist_ok=True)
CACHE = os.path.abspath(A.cache or os.path.join(OUT, "_mesh_cache")); os.makedirs(CACHE, exist_ok=True)
W, H = (int(v) for v in A.size.split("x"))
VIEWS = set(range(1, 17)) if A.views == "all" else {int(v) for v in A.views.split(",")}
SRC = os.path.abspath(A.src)
os.chdir(os.path.dirname(SRC))                       # vendor_cad/ lives next to the source
T_START = time.time()

# ---------------------------------------------------------------- CAD source (cells 2-9 + belt from cell 10)
_src = open(SRC).read()
exec(_src[_src.index("# %% CELL 2"):_src.index("# %% CELL 10")])
if "def make_belt(" in _src:
    _i = _src.index("def make_belt(")
    _j = _src.index("\n", _src.index("return outer - inner", _i)) + 1
    exec(_src[_i:_j])
print(f"CAD built in {time.time()-T_START:.0f} s", flush=True)

import pyvista as pv
pv.OFF_SCREEN = True
pv.global_theme.font.family = "arial"

# ---------------------------------------------------------------- materials
MAT = dict(
    printed=dict(color="#3c4046", specular=0.12, specular_power=8, cap="#e2896b", label="printed PETG-CF"),
    accent=dict(color="#e8711c", specular=0.18, specular_power=10, cap="#f3b27a", label="printed, moving / accent"),
    metal=dict(color="#b8bdc4", specular=0.75, specular_power=45, cap="#7d838b", label="metal hardware"),
    alu=dict(color="#c9cdd2", specular=0.6, specular_power=30, cap="#8d939a", label="aluminium"),
    motor=dict(color="#d9a21b", specular=0.55, specular_power=30, cap="#9c7412", label="goBILDA motor"),
    servo=dict(color="#1d1f22", specular=0.35, specular_power=20, cap="#55585c", label="servo"),
    rubber=dict(color="#5fae35", specular=0.05, specular_power=5, cap="#3f7a22", label="Gecko wheel"),
    belt=dict(color="#202020", specular=0.05, specular_power=5, cap="#444444", label="belt"),
    pollen=dict(color="#f2c230", specular=0.25, specular_power=15, cap="#c99a10", label="POLLEN"),
    nectar=dict(color="#7a46b8", specular=0.25, specular_power=15, cap="#5a2f90", label="NECTAR"),
    robot=dict(color="#7f9bb8", specular=0.0, specular_power=1, cap="#7f9bb8", label="robot (estimate)", opacity=0.18),
)
HW_WORDS = ("shaft", "bearing", "eclip", "hub", "pulley", "screw", "collar", "gobilda", "pinion", "race", "nut",
            "2800", "2802", "2812", "1611", "1908", "2106", "1309", "3417", "3208", "insert", "axle", "roller_brg")
ACCENT_WORDS = ("ramp", "lift_platform", "lift_bar", "gate_slab", "gate_link", "gate_crank", "sync_collar")
def material(name):
    n = name.lower()
    if "pollen" in n: return "pollen"
    if "nectar" in n: return "nectar"
    if "robot" in n or "transfer_exit" in n or "envelope" in n: return "robot"
    if "servo" in n and "bracket" not in n: return "servo"
    if "motor" in n and not any(t in n for t in ("side_plate", "motor_mount", "bracket")) and "turret_pinion" not in n: return "motor"
    if "belt" in n and "cover" not in n: return "belt"
    if ("wheel" in n and not any(t in n for t in ("shaft", "hub"))) or "3613" in n: return "rubber"
    if "pulley" in n or "3417" in n or "motor_mount" in n: return "alu"
    if any(t in n for t in HW_WORDS): return "metal"
    if any(t in n for t in ACCENT_WORDS): return "accent"
    return "printed"

# ---------------------------------------------------------------- tessellation with a disk cache
def _key(name, shape):
    bb = shape.bounding_box()
    try: v = shape.volume
    except Exception: v = 0.0
    s = f"{name}|{v:.2f}|{bb.min.X:.2f},{bb.min.Y:.2f},{bb.min.Z:.2f}|{bb.max.X:.2f},{bb.max.Y:.2f},{bb.max.Z:.2f}"
    return hashlib.sha1(s.encode()).hexdigest()[:16]
def mesh(name, shape):
    path = os.path.join(CACHE, _key(name, shape) + ".vtp")
    if os.path.exists(path): return pv.read(path)
    tol = 0.25 if material(name) in ("metal", "alu", "motor", "servo", "rubber") else 0.08
    try: verts, tris = shape.tessellate(tol, 0.2)
    except Exception: return None
    if not tris: return None
    V = np.array([[p.X, p.Y, p.Z] for p in verts], dtype=float)
    F = np.hstack([np.full((len(tris), 1), 3), np.asarray(tris)]).ravel()
    m = pv.PolyData(V, F).clean().compute_normals(split_vertices=True, feature_angle=35, auto_orient_normals=False)
    m.save(path)
    return m
def edges(name, m):
    """silhouette/feature lines; computed per mesh (no id() cache: ids are reused after garbage collection)"""
    try: return m.extract_feature_edges(feature_angle=35, boundary_edges=True, non_manifold_edges=False, manifold_edges=False)
    except Exception: return None

# ---------------------------------------------------------------- scene helpers
def moved(shape, dx=0.0, dy=0.0, dz=0.0, rz=0.0): return shape.moved(Location((dx, dy, dz), (0, 0, rz)))
def turret_items(ball_name="POLLEN", lift=None, gate_closed=False, with_ball=False, belt=True):
    rot, stat = turret_parts(ball_name, lift=lift, gate_closed=gate_closed, export=True)
    items = [(k, v, "rot") for k, v in rot.items()] + [(k, v, "stat") for k, v in stat.items()]
    if belt and "make_belt" in globals():
        try: items.append(("belt_3412_0445", make_belt(), "rot"))
        except Exception as e: print("belt not drawn:", e)
    if A.full and "hardware_detail" in globals():
        hr, hs = hardware_detail()
        items += [(getattr(c, "label", "hardware") or "hardware", c, "rot") for c in hr]
        items += [(getattr(c, "label", "hardware") or "hardware", c, "stat") for c in hs]
    if with_ball:
        items.append((ball_name, ball(BALLS[ball_name], ball_at_pinch(BALLS[ball_name])), "ball"))
    return items
def section_cap(sl, n, o):
    """fill the cut face: slice segments -> planar polygons (even-odd, so holes stay open) -> earcut triangles"""
    from shapely.geometry import LineString, Polygon
    from shapely.ops import polygonize, unary_union
    import trimesh.creation as tc
    n = np.asarray(n, float); n /= np.linalg.norm(n); o = np.asarray(o, float)
    u = np.cross(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u)
    P = sl.points - o; uv = np.c_[P @ u, P @ w]
    L = sl.lines; segs = []; i = 0
    while i < len(L):
        k = L[i]; ids = L[i+1:i+1+k]; i += k + 1
        for a, b in zip(ids[:-1], ids[1:]): segs.append(LineString([tuple(np.round(uv[a], 4)), tuple(np.round(uv[b], 4))]))
    if not segs: return None
    region = None
    for f in polygonize(unary_union(segs)):
        ext = Polygon(f.exterior)
        region = ext if region is None else region.symmetric_difference(ext)
    if region is None or region.is_empty: return None
    polys = [region] if region.geom_type == "Polygon" else [g for g in getattr(region, "geoms", []) if g.geom_type == "Polygon"]
    V, F, off = [], [], 0
    for pg in polys:
        if pg.area < 1e-3: continue
        try: v2, f2 = tc.triangulate_polygon(pg, engine="earcut")
        except Exception: continue
        V.append(o + np.outer(v2[:, 0], u) + np.outer(v2[:, 1], w)); F.append(np.asarray(f2) + off); off += len(v2)
    if not V: return None
    V = np.vstack(V); F = np.vstack(F)
    return pv.PolyData(V, np.hstack([np.full((len(F), 1), 3), F]).ravel())
def add_part(p, name, m, clip=None, edges_on=True, opacity=None):
    mt = MAT[material(name)]
    op = opacity if opacity is not None else mt.get("opacity", 1.0)
    if clip is not None:
        n, o = clip
        mm = m.copy(); mm.cell_data.clear()
        body = mm.clip(normal=n, origin=o, invert=False)          # keeps the side the normal points to
        if body.n_cells == 0: return
        if body.n_cells < mm.n_cells:                             # this part is cut: fill the cut face
            try:
                sl = mm.slice(normal=n, origin=o)
                if sl.n_points > 2:
                    cap = section_cap(sl, n, o)
                    if cap is not None and cap.n_cells: p.add_mesh(cap, color=mt["cap"], specular=0.05, ambient=0.3, diffuse=0.75)
                    p.add_mesh(sl, color="#15171a", line_width=1.6)
            except Exception as e: print("   cap failed", name, e)
        m = body
    p.add_mesh(m, color=mt["color"], specular=mt["specular"], specular_power=mt["specular_power"], smooth_shading=True,
               ambient=0.18, diffuse=0.85, opacity=op)
    if edges_on and op > 0.5:
        e = edges(name, m)
        if e is not None and e.n_points: p.add_mesh(e, color="#15171a", line_width=1.0, opacity=0.55)
def plotter(size=(W, H)):
    p = pv.Plotter(off_screen=True, window_size=size, lighting="light kit")
    p.set_background("#ffffff", top="#dfe5ec")
    return p
def view(p, kind, zoom=1.0, focus=None):
    vv = {"iso": ((1.0, -1.25, 0.85), (0, 0, 1)), "iso_rear": ((-1.0, 1.2, 0.8), (0, 0, 1)),
          "front": ((0, -1, 0), (0, 0, 1)), "rear": ((0, 1, 0), (0, 0, 1)), "top": ((0, 0, 1), (0, 1, 0)),
          "side": ((1, 0, 0), (0, 0, 1)), "side_l": ((-1, 0, 0), (0, 0, 1)), "iso_low": ((1.0, -1.3, 0.35), (0, 0, 1)),
          "iso_left": ((-1.0, -1.2, 0.7), (0, 0, 1))}[kind]
    p.view_vector(vv[0], viewup=vv[1])
    p.reset_camera()
    if focus is not None:
        p.camera.focal_point = focus
        d = np.asarray(vv[0], float); d /= np.linalg.norm(d)
        dist = np.linalg.norm(np.asarray(p.camera.position) - np.asarray(p.camera.focal_point))
        p.camera.position = tuple(np.asarray(focus) + d*dist)
    p.camera.zoom(zoom)
FOOT_KINDS = ["printed", "accent", "metal", "alu", "motor", "servo", "rubber", "belt"]
def annotate(path, title, sub=None, kinds=FOOT_KINDS):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(path).convert("RGB"); w, h = im.size
    def font(sz, bold=False):
        for f in (("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"), "/usr/share/fonts/truetype/dejavu/" + ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")):
            try: return ImageFont.truetype(f, sz)
            except Exception: pass
        return ImageFont.load_default()
    top, bot = 54, 40
    canvas = Image.new("RGB", (w, h + top + bot), "white"); canvas.paste(im, (0, top))
    d = ImageDraw.Draw(canvas)
    d.rectangle([0, 0, w, top], fill="#24282d"); d.text((18, 14), title, fill="white", font=font(22, True))
    d.rectangle([0, h + top, w, h + top + bot], fill="#f1f3f6")
    x = 18
    for k in kinds or []:
        d.rectangle([x, h + top + 13, x + 14, h + top + 27], fill=MAT[k]["color"], outline="#555")
        t = MAT[k]["label"]; d.text((x + 20, h + top + 12), t, fill="#2a2e33", font=font(14)); x += 34 + int(d.textlength(t, font=font(14)))
    st = sub or f"Firefly - FTC 25756 - rendered from {os.path.basename(SRC)} geometry"
    d.text((w - 18 - d.textlength(st, font=font(13)), h + top + 13), st, fill="#5b6168", font=font(13))
    canvas.save(path)
def finish(p, path, title, sub=None, ssao=True):
    p.enable_anti_aliasing("ssaa")
    if ssao:
        try: p.enable_ssao(radius=12, bias=0.5, kernel_size=64)
        except Exception: pass
    p.screenshot(path); p.close()
    annotate(path, title, sub)
    print("  wrote", os.path.basename(path), f"{time.time()-T_START:.0f} s", flush=True)
def render(items, path, title, kind="iso", zoom=1.0, focus=None, clip=None, keep=None, noclip=(), sub=None, size=(W, H)):
    p = plotter(size)
    for name, shape, grp in items:
        if keep and not any(k in name for k in keep): continue
        m = mesh(name, shape)
        if m is None: continue
        add_part(p, name, m, clip=None if (clip is None or grp in noclip or any(t in name for t in noclip)) else clip)
    view(p, kind, zoom, focus)
    finish(p, path, title, sub)
def legend_strip(p, kinds):
    txt = "   ".join(f"\u25A0 {MAT[k]['label']}" for k in kinds)
    p.add_text(txt, position="lower_left", font_size=8, color="#2a2e33")

# ---------------------------------------------------------------- views
manifest = []
def out(name): f = os.path.join(OUT, name); manifest.append(name); return f
base = turret_items("POLLEN")
if 1 in VIEWS:
    p = plotter()
    for n, s, g in base: add_part(p, n, mesh(n, s))
    view(p, "iso", 1.35); finish(p, out("01_iso_hero.png"), "Firefly turret - isometric (lift down, gate open, ramp at POLLEN)")
for vi, kind, fn, t in ((2, "front", "02_front.png", "front view (-Y)"), (3, "rear", "03_rear.png", "rear view (+Y)"),
                        (4, "top", "04_top.png", "top view"), (5, "side", "05_side.png", "side view (+X)")):
    if vi in VIEWS: render(base, out(fn), f"Firefly turret - {t}", kind, 1.3)

if 6 in VIEWS:   # exploded with numbered balloons
    def _xoffset(n, g):
        if g == "rot":
            if any(t in n for t in ("spacer_ring", "ring_and_inner")): return (0, 0, 40)
            if "rotating_plate" in n: return (0, 0, 80)
            return (0, 0, 170)
        if any(t in n for t in ("mount_rail", "mount_spacer")): return (0, 0, 10) if "spacer" in n else (0, 0, 25)
        if n.startswith("gate"): return (-70, -60, -150)
        if n.startswith("lift"): return (0, 0, -190)
        if "funnel" in n: return (-90, 0, -110)
        if "transfer_frame" in n: return (0, 0, -90)
        if any(t in n for t in ("turret_motor", "pinion", "motor_mount", "guard")): return (40, 0, -30)
        return (0, 0, 0)
    p = plotter((W, H))
    labels, pts, legend, k = [], [], [], 0
    seen = {}
    for n, s, g in base:
        m = mesh(n, s)
        if m is None: continue
        m = m.translate(_xoffset(n, g), inplace=False)
        add_part(p, n, m)
        key = n.split("_x")[0]
        if key in seen: continue
        k += 1; seen[key] = k
        c = np.asarray(m.center); labels.append(str(k)); pts.append(c); legend.append((k, n, MAT[material(n)]["label"]))
    p.add_point_labels(np.asarray(pts), labels, font_size=18, point_size=1, shape="rounded_rect", shape_color="#ffffff",
                       shape_opacity=0.9, text_color="#111111", always_visible=True, show_points=False, margin=2)
    view(p, "iso", 1.3); finish(p, out("06_exploded_numbered.png"), "Exploded assembly - balloon numbers, see 06_exploded_legend.png", ssao=False)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    rows = [[str(a), b, c] for a, b, c in legend]
    hh = 0.26*len(rows) + 1
    fig, ax = plt.subplots(figsize=(8.5, hh)); ax.axis("off")
    tb = ax.table(cellText=rows, colLabels=["#", "part (CAD name = file name)", "material / type"], loc="upper center", cellLoc="left", colWidths=[0.07, 0.6, 0.33])
    tb.auto_set_font_size(False); tb.set_fontsize(8.5); tb.scale(1, 1.15)
    for (r, c), cell in tb.get_celld().items():
        if r == 0: cell.set_facecolor("#2f3338"); cell.get_text().set_color("white")
    ax.set_title("Exploded view legend (numbers match 06_exploded_numbered.png)", fontsize=10)
    plt.savefig(out("06_exploded_legend.png"), dpi=130, bbox_inches="tight"); plt.close(fig)
    json.dump(legend, open(os.path.join(OUT, "06_exploded_legend.json"), "w"), indent=0)

def bbox_center(items, keys):
    pts = []
    for n, s, g in items:
        if any(k in n for k in keys):
            b = s.bounding_box(); pts += [(b.min.X, b.min.Y, b.min.Z), (b.max.X, b.max.Y, b.max.Z)]
    a = np.asarray(pts); return tuple((a.min(0) + a.max(0))/2)
SHOOT_KEYS = ("side_plate", "guard", "brace", "belt", "ramp", "wheel", "shaft", "bearing", "hub", "pulley", "shooter_motor", "eclip", "rotating_plate", "compliant")
if 7 in VIEWS:
    it = [q for q in turret_items("NECTAR", lift=TH_HI, with_ball=True) if q[2] in ("rot", "ball") or "lift_platform" in q[0]]
    render(it, out("07_section_shooter.png"), "Shooter cross-section at y = 0 (NECTAR in the pinch, lift up)", "front", 1.75,
           focus=bbox_center(it, ("side_plate",)), clip=((0, 1, 0), (0, 0.01, 0)), keep=SHOOT_KEYS + ("NECTAR", "lift_platform"), noclip=("ball",))
if 8 in VIEWS:
    it = turret_items("POLLEN", lift=(TH_LO + TH_HI)/2, with_ball=False)
    render(it, out("08_section_transfer.png"), "Transfer cross-section at y = 0: funnel, gate, tube, scissor lift (mid-stroke)", "front", 1.55,
           focus=bbox_center(it, ("transfer_frame", "lift_frame", "funnel")), clip=((0, 1, 0), (0, 0.01, 0)),
           keep=("transfer", "lift_", "gate_", "funnel", "base_plate", "spacer_ring", "rotating_plate", "gobilda_outer_race", "ring_and_inner"))
if 9 in VIEWS:
    render(base, out("09_detail_bearing_rotation.png"), "Rotation interface: base, race / ring, spacer, rotating plate, pinion, turret motor (section y = 0)",
           "front", 1.7, focus=(40, 0, 0), clip=((0, 1, 0), (0, 0.01, 0)),
           keep=("base_plate", "gobilda_outer_race", "ring_and_inner", "spacer_ring", "rotating_plate", "turret_pinion", "turret_motor", "motor_mount", "pinion_guard", "roller", "printed_pinion", "mount_rail", "mount_spacer"))
if 10 in VIEWS:
    it = turret_items("POLLEN", lift=(TH_LO + TH_HI)/2)
    render(it, out("10_detail_lift.png"), "Lift: scissor bars, sync shaft and collars, servo + hub, frame with slot hard stops (mid-stroke)",
           "iso_left", 1.45, focus=bbox_center(it, ("lift_",)), keep=("lift_",))
if 11 in VIEWS:
    it = turret_items("POLLEN", gate_closed=False)
    render(it, out("11_detail_gate.png"), "Gate linkage (open): servo, 1908 hub, crank, link, slab, bracket, funnel",
           "iso_left", 1.5, focus=bbox_center(it, ("gate_",)), keep=("gate", "funnel", "transfer_frame"))
if 12 in VIEWS:   # component gallery: every printed part (from the part dicts, lift bar shown once)
    parts = {**STATIC, **ROT, **SHOOT, **XFER, "floating_ramp": RAMPS["POLLEN"], "lift_platform": make_platform(TH_LO, TH_HI),
             "gate_slab": make_gate(False), "gate_link": make_gate_link(False), "gate_crank": make_gate_crank(False)}
    try: parts["lift_bar"] = bar((0, 0), (LIFT_L, 0), 0, BAR_T)
    except Exception: pass
    parts = {k: v for k, v in parts.items() if material(k) in ("printed", "accent") and not k.startswith("mount_spacer_") or k == "mount_spacer_1"}
    names = sorted(parts); cols = 5; rows_ = math.ceil(len(names)/cols)
    p = pv.Plotter(off_screen=True, shape=(rows_, cols), window_size=(cols*330, rows_*300), lighting="light kit", border=False)
    for i, n in enumerate(names):
        p.subplot(i // cols, i % cols); p.set_background("#ffffff", top="#e6ebf1")
        m = mesh(n, parts[n]); 
        if m is None: continue
        add_part(p, n, m)
        bb = parts[n].bounding_box()
        p.add_text(f"{n}\n{bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm", position="upper_left", font_size=8, color="#1b1e22")
        p.view_vector((1, -1.2, 0.9), viewup=(0, 0, 1)); p.reset_camera(); p.camera.zoom(1.15)
    gp = out("12_component_gallery.png")
    p.enable_anti_aliasing("ssaa"); p.screenshot(gp); p.close()
    annotate(gp, f"Component gallery: all {len(names)} printed part types (bounding box in mm)", kinds=["printed", "accent"])
    print("  wrote 12_component_gallery.png", flush=True)
for vi, bn in ((13, "POLLEN"), (14, "NECTAR")):
    if vi in VIEWS:
        it = turret_items(bn, lift=TH_HI, with_ball=True)
        render(it, out(f"{vi}_config_{bn}.png"), f"{bn} {BALLS[bn]} mm configuration: ramp at its {bn} position, lift at hand-off, piece in the pinch (half section y = 0)",
               "front", 1.55, focus=bbox_center(it, ("side_plate", bn)), clip=((0, 1, 0), (0, 0.01, 0)), noclip=("ball",),
               keep=SHOOT_KEYS + (bn, "lift_platform", "spacer_ring", "gobilda_outer_race", "ring_and_inner"))
if 15 in VIEWS:
    p = plotter()
    rr = make_robot_reference()
    for n, s in rr.items():
        m = mesh("robot_" + n, s)
        if m is not None: add_part(p, "robot_" + n, m)
    for n, s, g in turret_items("POLLEN"):
        m = mesh(n + "@T0", moved(s, dz=T0))
        if m is not None: add_part(p, n, m)
    view(p, "iso", 1.15); finish(p, out("15_robot_integration.png"), "Robot integration: Firefly on the 13 in platform inside the 18 in start box",
                                 sub="robot envelope and transfer exit are ESTIMATES from the team's figures (MEASUREMENT REQUIRED)")
if 16 in VIEWS:
    import plotly.graph_objects as go
    fig = go.Figure(); total = 0
    for n, s, g in base:
        m = mesh(n, s)
        if m is None: continue
        m = m.triangulate().clean()
        try:
            m = m.extract_cells_by_type(pv.CellType.TRIANGLE).extract_surface(algorithm="dataset_surface")
            if m.n_cells > 2500: m = m.decimate(1 - 2500/m.n_cells)
        except Exception: pass
        if m.n_cells == 0: continue
        f = m.faces.reshape(-1, 4)[:, 1:].astype("int32"); V = m.points.astype("float32")
        fig.add_trace(go.Mesh3d(x=V[:, 0], y=V[:, 1], z=V[:, 2], i=f[:, 0], j=f[:, 1], k=f[:, 2], color=MAT[material(n)]["color"],
                                name=n, flatshading=False, hovertemplate=n + "<extra></extra>", showlegend=True,
                                lighting=dict(ambient=0.45, diffuse=0.8, specular=MAT[material(n)]["specular"], roughness=0.6)))
        total += m.n_cells
    fig.update_layout(scene=dict(aspectmode="data", xaxis_visible=False, yaxis_visible=False, zaxis_visible=False, bgcolor="#f4f6f9"),
                      title="Firefly - CAD-derived interactive view (click legend entries to hide parts)", margin=dict(l=0, r=0, t=40, b=0),
                      legend=dict(font=dict(size=10)))
    html = fig.to_html(include_plotlyjs="cdn", full_html=True)
    html = html.replace("<head>", '<head><meta name="viewport" content="width=device-width, initial-scale=1"><title>Firefly interactive turret</title>'
                        '<meta name="claude:search" content="Interactive 3D view of the Firefly FTC turret shooter tessellated from the build123d CAD. Rotate, zoom and click legend entries to hide parts. Engineering CAD viewer.">', 1)
    if not html.lstrip().lower().startswith("<!doctype"): html = "<!DOCTYPE html>\n" + html
    open(out("16_interactive.html"), "w").write(html)
    print(f"  wrote 16_interactive.html ({os.path.getsize(os.path.join(OUT, '16_interactive.html'))/1e6:.1f} MB, {total} triangles)", flush=True)
json.dump(dict(source=SRC, full_detail=A.full, outputs=manifest, seconds=round(time.time()-T_START)), open(os.path.join(OUT, "render_manifest.json"), "w"), indent=1)
print("done", round(time.time()-T_START), "s")
